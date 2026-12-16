"""HTTP integration tests for StarNest HTTP 400 validation error handling (M02)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app, create_app
from app.schemas import MissionBriefRequest


@pytest.fixture()
def validation_client() -> TestClient:
    """Create an isolated FastAPI app instance with a test-only validation route."""
    test_app = create_app()

    @test_app.post("/_test/validate-brief")
    def _validate_brief(payload: MissionBriefRequest) -> dict[str, object]:
        return {
            "environment": payload.environment,
            "difficulty": payload.difficulty,
        }

    return TestClient(test_app)


def test_production_app_health_and_no_test_or_business_routes() -> None:
    """Production app exposes health check without test-only or unimplemented routes."""
    prod_client = TestClient(app)

    health = prod_client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    assert prod_client.post("/_test/validate-brief", json={}).status_code == 404
    assert prod_client.post("/generate-brief", json={}).status_code == 400
    assert prod_client.get("/last-briefs").status_code == 404


def test_http_accepts_valid_request_with_normalization(validation_client: TestClient) -> None:
    """Valid payloads succeed and return normalized environment and integer difficulty."""
    response = validation_client.post(
        "/_test/validate-brief",
        json={"environment": "  DeSeRt ", "difficulty": 3},
    )
    assert response.status_code == 200
    assert response.json() == {"environment": "desert", "difficulty": 3}


@pytest.mark.parametrize(
    "payload",
    [
        {"environment": "unknown", "difficulty": 6},
        {"environment": "ocean", "difficulty": 2},
        {"environment": "   ", "difficulty": 3},
        {"environment": None, "difficulty": 3},
        {"environment": 123, "difficulty": 3},
        {"environment": ["desert"], "difficulty": 3},
        {"environment": "desert", "difficulty": 0},
        {"environment": "desert", "difficulty": 6},
        {"environment": "desert", "difficulty": -2},
        {"environment": "desert", "difficulty": True},
        {"environment": "desert", "difficulty": False},
        {"environment": "desert", "difficulty": 2.5},
        {"environment": "desert", "difficulty": 3.0},
        {"environment": "desert", "difficulty": "3"},
        {"environment": "desert", "difficulty": None},
        {"environment": "desert", "difficulty": [3]},
        {"environment": "desert", "difficulty": {"value": 3}},
        {"environment": "desert"},
        {"difficulty": 3},
        {},
        {"environment": "desert", "difficulty": 3, "unexpected": "extra"},
    ],
)
def test_http_invalid_inputs_return_400_instead_of_422(
    validation_client: TestClient,
    payload: dict[str, object],
) -> None:
    """All invalid input payloads return HTTP 400 (never 422) with structured JSON."""
    response = validation_client.post("/_test/validate-brief", json=payload)
    assert response.status_code == 400

    body = response.json()
    assert body["error"] == "INVALID_INPUT"
    assert isinstance(body["message"], str) and body["message"].strip()
    assert isinstance(body["details"], list) and len(body["details"]) >= 1
    for detail in body["details"]:
        assert isinstance(detail["field"], str) and detail["field"]
        assert isinstance(detail["message"], str) and detail["message"]


def test_http_empty_inputs_return_400_with_both_fields_required_message(
    validation_client: TestClient,
) -> None:
    """Assessment empty-input case returns HTTP 400 saying both fields are required."""
    response = validation_client.post(
        "/_test/validate-brief",
        json={"environment": "", "difficulty": ""},
    )
    assert response.status_code == 400

    body = response.json()
    assert body["error"] == "INVALID_INPUT"
    assert "environment" in body["message"].lower()
    assert "difficulty" in body["message"].lower()
    assert "required" in body["message"].lower()
    fields = {item["field"] for item in body["details"]}
    assert fields == {"environment", "difficulty"}


@pytest.mark.parametrize(
    "raw_content",
    [
        b"",
        b"{bad json",
        b"[]",
        b'"just a string"',
        b"null",
    ],
)
def test_http_malformed_or_empty_body_returns_400_safely(
    validation_client: TestClient,
    raw_content: bytes,
) -> None:
    """Empty body, malformed JSON, and non-object JSON return HTTP 400 without leaking internals."""
    response = validation_client.post(
        "/_test/validate-brief",
        content=raw_content,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 400

    body = response.json()
    assert body["error"] == "INVALID_INPUT"
    assert isinstance(body["message"], str) and body["message"].strip()
    assert isinstance(body["details"], list) and len(body["details"]) >= 1

    serialized = response.text.lower()
    assert "traceback" not in serialized
    assert "pydantic" not in serialized
    assert "c:\\" not in serialized
