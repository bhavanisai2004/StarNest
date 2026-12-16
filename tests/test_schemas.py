"""Unit tests for StarNest Pydantic request and response schemas (M02)."""

import pytest
from app.schemas import ErrorResponse, MissionBriefRequest, MissionBriefResponse
from pydantic import ValidationError

CANONICAL_ENVIRONMENTS = (
    "desert",
    "ice field",
    "volcanic terrain",
    "rocky terrain",
    "alien forest",
)

DIFFICULTY_LEVELS = (1, 2, 3, 4, 5)


@pytest.mark.parametrize("environment", CANONICAL_ENVIRONMENTS)
def test_schema_accepts_all_supported_environments(environment: str) -> None:
    """Every canonical environment is accepted by MissionBriefRequest."""
    req = MissionBriefRequest(environment=environment, difficulty=3)
    assert req.environment == environment
    assert req.difficulty == 3


@pytest.mark.parametrize("difficulty", DIFFICULTY_LEVELS)
def test_schema_accepts_all_valid_difficulty_levels(difficulty: int) -> None:
    """All integer difficulty levels 1 through 5 are accepted."""
    req = MissionBriefRequest(environment="desert", difficulty=difficulty)
    assert req.difficulty == difficulty


@pytest.mark.parametrize("environment", CANONICAL_ENVIRONMENTS)
@pytest.mark.parametrize("difficulty", DIFFICULTY_LEVELS)
def test_schema_accepts_all_25_valid_combinations(environment: str, difficulty: int) -> None:
    """All 25 valid (environment, difficulty) pairs validate cleanly."""
    req = MissionBriefRequest(environment=environment, difficulty=difficulty)
    assert req.environment == environment
    assert req.difficulty == difficulty


@pytest.mark.parametrize(
    ("raw_env", "expected_env"),
    [
        ("  desert  ", "desert"),
        ("DESERT", "desert"),
        ("  IcE FiElD\t", "ice field"),
        ("Volcanic Terrain", "volcanic terrain"),
        ("  ROCKY TERRAIN ", "rocky terrain"),
        ("Alien Forest", "alien forest"),
    ],
)
def test_schema_normalizes_whitespace_and_case(raw_env: str, expected_env: str) -> None:
    """Environment whitespace and mixed casing normalize to the canonical form."""
    req = MissionBriefRequest(environment=raw_env, difficulty=2)
    assert req.environment == expected_env


@pytest.mark.parametrize(
    "invalid_environment",
    [
        "unknown",
        "ocean",
        "",
        "   ",
        "\n\t",
        None,
        123,
        True,
        ["desert"],
        {"name": "desert"},
    ],
)
def test_schema_rejects_invalid_environments(invalid_environment: object) -> None:
    """Unsupported, empty, whitespace-only, null, and non-string environments fail."""
    with pytest.raises(ValidationError):
        MissionBriefRequest(environment=invalid_environment, difficulty=3)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "invalid_difficulty",
    [
        0,
        6,
        -1,
        100,
        True,
        False,
        2.5,
        3.0,
        "3",
        "high",
        "",
        "   ",
        None,
        [3],
        {"level": 3},
    ],
)
def test_schema_rejects_invalid_difficulties(invalid_difficulty: object) -> None:
    """Out-of-range, boolean, float, string, null, array, and object difficulties fail."""
    with pytest.raises(ValidationError):
        MissionBriefRequest(environment="desert", difficulty=invalid_difficulty)  # type: ignore[arg-type]


def test_schema_rejects_missing_fields() -> None:
    """Missing environment, missing difficulty, or empty payload fail validation."""
    with pytest.raises(ValidationError):
        MissionBriefRequest(difficulty=3)  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        MissionBriefRequest(environment="desert")  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        MissionBriefRequest()  # type: ignore[call-arg]


def test_schema_rejects_unexpected_extra_fields() -> None:
    """Unexpected extra fields are explicitly forbidden."""
    with pytest.raises(ValidationError):
        MissionBriefRequest(environment="desert", difficulty=3, extra_field="unexpected")  # type: ignore[call-arg]


def test_response_schema_valid_and_error_schema_valid() -> None:
    """MissionBriefResponse and ErrorResponse serialize expected fields cleanly."""
    resp = MissionBriefResponse(
        environment="ice field",
        difficulty=2,
        mission_brief="Deployment order for ice field under level 2 challenges.",
    )
    assert resp.environment == "ice field"
    assert resp.difficulty == 2
    assert "ice field" in resp.mission_brief

    err = ErrorResponse(
        error="INVALID_INPUT",
        message="Please provide a supported environment and an integer difficulty between 1 and 5.",
        details=[],
    )
    assert err.error == "INVALID_INPUT"
