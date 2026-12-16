"""API integration tests for GET /last-briefs and POST /generate-brief history (M04)."""

import itertools
import random
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.generator import generate_mission_brief


@pytest.fixture()
def history_client() -> TestClient:
    """Create an isolated FastAPI TestClient instance for each history test."""
    return TestClient(create_app())


def _install_seeded_generator(monkeypatch: pytest.MonkeyPatch, start: int = 1) -> None:
    """Patch app.main.generate_mission_brief with deterministic sequential seeds."""
    seeds = itertools.count(start)

    def _seeded(environment: str, difficulty: int) -> str:
        return generate_mission_brief(
            environment,
            difficulty,
            rng=random.Random(next(seeds)),
        )

    monkeypatch.setattr("app.main.generate_mission_brief", _seeded)


# TH-01 — Empty history
def test_api_empty_history_returns_empty_list(history_client: TestClient) -> None:
    """GET /last-briefs returns HTTP 200 and [] before any mission is generated."""
    response = history_client.get("/last-briefs")
    assert response.status_code == 200
    assert response.json() == []


# TH-02 — Single mission
def test_api_single_generated_mission_appears_in_history(
    history_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One successful POST /generate-brief adds that exact description to GET /last-briefs."""
    _install_seeded_generator(monkeypatch)
    post_resp = history_client.post(
        "/generate-brief",
        json={"environment": "desert", "difficulty": 3},
    )
    assert post_resp.status_code == 200
    expected_brief = post_resp.json()["mission_brief"]

    hist_resp = history_client.get("/last-briefs")
    assert hist_resp.status_code == 200
    assert hist_resp.json() == [expected_brief]


# TH-03, TH-04, TH-05 — Five missions, sixth-mission eviction, newest-first ordering
def test_api_history_retains_latest_five_newest_first_and_evicts_oldest(
    history_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """After 5 missions, all 5 appear newest first; a 6th evicts the oldest."""
    _install_seeded_generator(monkeypatch)
    inputs = [
        ("desert", 3),
        ("ice field", 2),
        ("volcanic terrain", 5),
        ("rocky terrain", 1),
        ("alien forest", 4),
        ("desert", 1),
    ]
    generated: list[str] = []

    for env, diff in inputs[:5]:
        resp = history_client.post(
            "/generate-brief",
            json={"environment": env, "difficulty": diff},
        )
        assert resp.status_code == 200
        generated.append(resp.json()["mission_brief"])

    five_resp = history_client.get("/last-briefs")
    assert five_resp.status_code == 200
    assert five_resp.json() == list(reversed(generated))
    assert len(five_resp.json()) == 5

    sixth_resp = history_client.post(
        "/generate-brief",
        json={"environment": inputs[5][0], "difficulty": inputs[5][1]},
    )
    assert sixth_resp.status_code == 200
    generated.append(sixth_resp.json()["mission_brief"])

    six_resp = history_client.get("/last-briefs")
    assert six_resp.status_code == 200
    assert six_resp.json() == list(reversed(generated[1:]))
    assert len(six_resp.json()) == 5
    assert generated[0] not in six_resp.json()


# TH-06, TH-07, TH-08 — Invalid, empty, and malformed requests do not alter history
def test_api_invalid_empty_and_malformed_requests_do_not_modify_history(
    history_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """HTTP 400 validation and JSON parse errors never enter history."""
    _install_seeded_generator(monkeypatch)
    valid_resp = history_client.post(
        "/generate-brief",
        json={"environment": "ice field", "difficulty": 2},
    )
    assert valid_resp.status_code == 200
    saved_brief = valid_resp.json()["mission_brief"]

    bad_env_diff = history_client.post(
        "/generate-brief",
        json={"environment": "unknown", "difficulty": 6},
    )
    assert bad_env_diff.status_code == 400

    empty_req = history_client.post(
        "/generate-brief",
        json={"environment": "", "difficulty": ""},
    )
    assert empty_req.status_code == 400

    malformed_req = history_client.post(
        "/generate-brief",
        content=b"{bad json",
        headers={"Content-Type": "application/json"},
    )
    assert malformed_req.status_code == 400

    hist_resp = history_client.get("/last-briefs")
    assert hist_resp.status_code == 200
    assert hist_resp.json() == [saved_brief]


# TH-09 — Failed generation does not enter history
def test_api_failed_generation_does_not_record_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unexpected generator RuntimeError returns HTTP 500 and leaves history unchanged."""
    client = TestClient(create_app(), raise_server_exceptions=False)
    seed_resp = client.post(
        "/generate-brief",
        json={"environment": "rocky terrain", "difficulty": 1},
    )
    assert seed_resp.status_code == 200
    initial_brief = seed_resp.json()["mission_brief"]

    def _fail(_environment: str, _difficulty: int) -> str:
        raise RuntimeError("Simulated generator crash")

    monkeypatch.setattr("app.main.generate_mission_brief", _fail)

    fail_resp = client.post(
        "/generate-brief",
        json={"environment": "desert", "difficulty": 3},
    )
    assert fail_resp.status_code == 500

    hist_resp = client.get("/last-briefs")
    assert hist_resp.status_code == 200
    assert hist_resp.json() == [initial_brief]


# TH-11 — Application instance isolation
def test_api_separate_app_instances_have_isolated_histories() -> None:
    """Two create_app() instances maintain completely independent mission histories."""
    client_a = TestClient(create_app())
    client_b = TestClient(create_app())

    resp_a = client_a.post(
        "/generate-brief",
        json={"environment": "desert", "difficulty": 3},
    )
    assert resp_a.status_code == 200

    assert len(client_a.get("/last-briefs").json()) == 1
    assert client_b.get("/last-briefs").json() == []


# TH-12 — Concurrent API requests
def test_api_concurrent_requests_preserve_bounded_history() -> None:
    """Concurrent POST /generate-brief requests never corrupt history or exceed 5 items."""
    client = TestClient(create_app())
    worker_count = 8
    barrier = threading.Barrier(worker_count)
    environments = (
        "desert",
        "ice field",
        "volcanic terrain",
        "rocky terrain",
        "alien forest",
    )

    def _call(idx: int) -> str:
        barrier.wait()
        resp = client.post(
            "/generate-brief",
            json={
                "environment": environments[idx % len(environments)],
                "difficulty": (idx % 5) + 1,
            },
        )
        assert resp.status_code == 200
        return str(resp.json()["mission_brief"])

    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        returned_briefs = set(pool.map(_call, range(worker_count)))

    hist_resp = client.get("/last-briefs")
    assert hist_resp.status_code == 200
    history_items = hist_resp.json()
    assert len(history_items) == 5
    assert all(isinstance(item, str) and item in returned_briefs for item in history_items)


# TH-13 — Repeated mission descriptions preserved via API
def test_api_repeated_descriptions_are_both_recorded(
    history_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Identical mission briefs from valid POST requests are each stored in history."""
    fixed_brief = generate_mission_brief("desert", 3, rng=random.Random(1))
    monkeypatch.setattr(
        "app.main.generate_mission_brief",
        lambda _env, _diff: fixed_brief,
    )

    first = history_client.post(
        "/generate-brief",
        json={"environment": "desert", "difficulty": 3},
    )
    second = history_client.post(
        "/generate-brief",
        json={"environment": "desert", "difficulty": 3},
    )
    assert first.status_code == 200
    assert second.status_code == 200

    hist_resp = history_client.get("/last-briefs")
    assert hist_resp.status_code == 200
    assert hist_resp.json() == [fixed_brief, fixed_brief]


# TH-15 — OpenAPI specification for GET /last-briefs
def test_openapi_documents_last_briefs_array_of_strings(history_client: TestClient) -> None:
    """OpenAPI schema defines GET /last-briefs returning an array of strings."""
    spec = history_client.get("/openapi.json").json()
    assert "/last-briefs" in spec["paths"]
    get_op = spec["paths"]["/last-briefs"]["get"]
    responses = get_op["responses"]
    assert "200" in responses
    assert "422" not in responses

    schema = responses["200"]["content"]["application/json"]["schema"]
    assert schema["type"] == "array"
    assert schema["items"]["type"] == "string"
