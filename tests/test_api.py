"""End-to-end REST API acceptance and integration tests for StarNest (M03)."""

import itertools
import random

import pytest
from fastapi.testclient import TestClient

from app.main import app, create_app
from app.services.generator import generate_mission_brief

CANONICAL_ENVIRONMENTS = (
    "desert",
    "ice field",
    "volcanic terrain",
    "rocky terrain",
    "alien forest",
)

DIFFICULTY_LEVELS = (1, 2, 3, 4, 5)


@pytest.fixture()
def api_client() -> TestClient:
    """Create a fresh production FastAPI TestClient instance."""
    return TestClient(create_app())


# API-01 — Mandatory ice field generation
def test_api_ice_field_difficulty_2_succeeds(api_client: TestClient) -> None:
    """POST /generate-brief returns HTTP 200 and ice-field brief for difficulty 2."""
    response = api_client.post(
        "/generate-brief",
        json={"environment": "ice field", "difficulty": 2},
    )
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"environment", "difficulty", "mission_brief"}
    assert body["environment"] == "ice field"
    assert body["difficulty"] == 2
    assert isinstance(body["mission_brief"], str) and body["mission_brief"].strip()
    lowered = body["mission_brief"].lower()
    assert "ice field" in lowered
    assert "level 2 challenges" in lowered


# API-02 — Mandatory desert acceptance (across multiple deterministic variations)
def test_api_desert_difficulty_3_mandatory_phrases_across_variations(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """POST /generate-brief preserves mandatory desert+3 phrases across variations."""
    seeds = itertools.count(1)

    def _seeded_generator(environment: str, difficulty: int) -> str:
        return generate_mission_brief(
            environment,
            difficulty,
            rng=random.Random(next(seeds)),
        )

    monkeypatch.setattr("app.main.generate_mission_brief", _seeded_generator)

    briefs: set[str] = set()
    for _ in range(5):
        response = api_client.post(
            "/generate-brief",
            json={"environment": "desert", "difficulty": 3},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["environment"] == "desert"
        assert body["difficulty"] == 3
        brief = body["mission_brief"]
        assert "rescue the stranded rover" in brief
        assert "level 3 challenges" in brief
        briefs.add(brief)

    assert len(briefs) >= 3


# API-03 — All valid input combinations (5 x 5 = 25)
@pytest.mark.parametrize("environment", CANONICAL_ENVIRONMENTS)
@pytest.mark.parametrize("difficulty", DIFFICULTY_LEVELS)
def test_api_all_25_valid_combinations(
    api_client: TestClient,
    environment: str,
    difficulty: int,
) -> None:
    """All 25 valid environment and difficulty pairs return HTTP 200 and valid payloads."""
    response = api_client.post(
        "/generate-brief",
        json={"environment": environment, "difficulty": difficulty},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["environment"] == environment
    assert body["difficulty"] == difficulty
    assert isinstance(body["mission_brief"], str) and body["mission_brief"].strip()
    assert environment in body["mission_brief"].lower()
    assert f"level {difficulty} challenges" in body["mission_brief"].lower()


# API-04 — Environment normalization
def test_api_normalizes_environment_whitespace_and_case(api_client: TestClient) -> None:
    """Mixed case and surrounding whitespace normalize cleanly on POST /generate-brief."""
    response = api_client.post(
        "/generate-brief",
        json={"environment": "  DeSeRt  ", "difficulty": 3},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["environment"] == "desert"
    assert body["difficulty"] == 3
    assert "rescue the stranded rover" in body["mission_brief"]
    assert "level 3 challenges" in body["mission_brief"]


# API-05 — Mandatory invalid input handling
def test_api_unknown_environment_and_out_of_range_difficulty_returns_400(
    api_client: TestClient,
) -> None:
    """Assessment invalid example returns HTTP 400 identifying both field errors."""
    response = api_client.post(
        "/generate-brief",
        json={"environment": "unknown", "difficulty": 6},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "INVALID_INPUT"
    assert isinstance(body["message"], str) and body["message"].strip()
    fields = {item["field"] for item in body["details"]}
    assert fields == {"environment", "difficulty"}


# API-06 — Mandatory empty input handling
def test_api_empty_inputs_return_400_with_required_fields_message(
    api_client: TestClient,
) -> None:
    """Assessment empty example returns HTTP 400 indicating both fields are required."""
    response = api_client.post(
        "/generate-brief",
        json={"environment": "", "difficulty": ""},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "INVALID_INPUT"
    lowered_msg = body["message"].lower()
    assert "environment" in lowered_msg
    assert "difficulty" in lowered_msg
    assert "required" in lowered_msg
    assert {item["field"] for item in body["details"]} == {"environment", "difficulty"}


# API-07 — Additional edge cases
@pytest.mark.parametrize(
    "payload",
    [
        {"difficulty": 3},
        {"environment": "desert"},
        {},
        {"environment": None, "difficulty": 3},
        {"environment": "desert", "difficulty": None},
        {"environment": "desert", "difficulty": True},
        {"environment": "desert", "difficulty": False},
        {"environment": "desert", "difficulty": 2.5},
        {"environment": "desert", "difficulty": 3.0},
        {"environment": "desert", "difficulty": "3"},
        {"environment": "desert", "difficulty": -1},
        {"environment": "desert", "difficulty": 0},
        {"environment": "ocean", "difficulty": 2},
        {"environment": "   ", "difficulty": 2},
        {"environment": "desert", "difficulty": "   "},
        {"environment": "desert", "difficulty": 3, "extra": "unexpected"},
    ],
)
def test_api_invalid_edge_case_payloads_return_400(
    api_client: TestClient,
    payload: dict[str, object],
) -> None:
    """All invalid JSON payloads return HTTP 400 (never 422) with ErrorResponse structure."""
    response = api_client.post("/generate-brief", json=payload)
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "INVALID_INPUT"
    assert isinstance(body["details"], list) and len(body["details"]) >= 1


@pytest.mark.parametrize(
    "raw_body",
    [
        b"",
        b"{bad json",
        b"[]",
        b'"not an object"',
        b"null",
    ],
)
def test_api_malformed_or_non_object_body_returns_400(
    api_client: TestClient,
    raw_body: bytes,
) -> None:
    """Empty body, malformed JSON, and non-object JSON return HTTP 400."""
    response = api_client.post(
        "/generate-brief",
        content=raw_body,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "INVALID_INPUT"


# API-08 — Mission diversity via dynamic engine integration
def test_api_integrates_dynamic_mission_diversity(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Endpoint produces varied briefs using the dynamic generator rather than static text."""
    seeds = itertools.count(10)

    def _seeded_generator(environment: str, difficulty: int) -> str:
        return generate_mission_brief(
            environment,
            difficulty,
            rng=random.Random(next(seeds)),
        )

    monkeypatch.setattr("app.main.generate_mission_brief", _seeded_generator)

    outputs = {
        api_client.post(
            "/generate-brief",
            json={"environment": "volcanic terrain", "difficulty": 4},
        ).json()["mission_brief"]
        for _ in range(5)
    }
    assert len(outputs) >= 4


# API-09 — Error safety & internal exception semantics
def test_api_error_safety_does_not_reflect_large_input_or_internals(
    api_client: TestClient,
) -> None:
    """Large invalid environment input is not reflected and internals are not leaked."""
    huge_env = "Z" * 1500
    response = api_client.post(
        "/generate-brief",
        json={"environment": huge_env, "difficulty": 3},
    )
    assert response.status_code == 400
    assert huge_env not in response.text
    assert len(response.text) < 600
    lowered = response.text.lower()
    assert "traceback" not in lowered
    assert "pydantic" not in lowered
    assert "c:\\" not in lowered


def test_unexpected_internal_error_is_not_converted_to_http_400(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unexpected server exceptions preserve HTTP 500 rather than masquerading as HTTP 400."""

    def _boom(_environment: str, _difficulty: int) -> str:
        raise RuntimeError("Simulated internal failure")

    monkeypatch.setattr("app.main.generate_mission_brief", _boom)

    client = TestClient(create_app(), raise_server_exceptions=False)
    response = client.post(
        "/generate-brief",
        json={"environment": "desert", "difficulty": 3},
    )
    assert response.status_code == 500


# API-10 — OpenAPI and Swagger documentation accuracy
def test_openapi_spec_documents_generate_brief_with_400_and_no_422(
    api_client: TestClient,
) -> None:
    """OpenAPI schema accurately documents POST /generate-brief and HTTP 400 (no 422)."""
    docs_response = api_client.get("/docs")
    assert docs_response.status_code == 200

    openapi_response = api_client.get("/openapi.json")
    assert openapi_response.status_code == 200
    spec = openapi_response.json()

    assert "/generate-brief" in spec["paths"]
    post_op = spec["paths"]["/generate-brief"]["post"]
    responses = post_op["responses"]

    assert "200" in responses
    assert "400" in responses
    assert "422" not in responses

    req_schema = spec["components"]["schemas"]["MissionBriefRequest"]
    assert "environment" in req_schema["properties"]
    assert "difficulty" in req_schema["properties"]
    assert "desert" in req_schema["properties"]["environment"]["description"]

    assert "MissionBriefResponse" in spec["components"]["schemas"]
    assert "ErrorResponse" in spec["components"]["schemas"]

    cached_response = api_client.get("/openapi.json")
    assert cached_response.status_code == 200
    assert cached_response.json() == spec


# API-11 — Existing functionality & no test routes exposed
def test_existing_health_and_no_test_routes() -> None:
    """Production app keeps /health and /last-briefs active while test routes stay absent."""
    prod_client = TestClient(app)
    assert prod_client.get("/health").status_code == 200
    assert prod_client.get("/last-briefs").status_code == 200
    assert prod_client.post("/_test/validate-brief", json={}).status_code == 404
