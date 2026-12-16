"""Unit tests for StarNest mission generation engine (M01)."""

import random

import pytest

from app.services.generator import generate_mission_brief

CANONICAL_ENVIRONMENTS = (
    "desert",
    "ice field",
    "volcanic terrain",
    "rocky terrain",
    "alien forest",
)

DIFFICULTY_LEVELS = (1, 2, 3, 4, 5)


# TG-01 — Mandatory desert acceptance criterion
def test_desert_difficulty_3_always_contains_required_phrases() -> None:
    """Every variation for ('desert', 3) must contain both mandatory phrases."""
    for seed in range(25):
        brief = generate_mission_brief("desert", 3, rng=random.Random(seed))
        assert isinstance(brief, str)
        assert brief.strip()
        assert "rescue the stranded rover" in brief
        assert "level 3 challenges" in brief


# TG-02 — All supported environments
@pytest.mark.parametrize("environment", CANONICAL_ENVIRONMENTS)
def test_all_supported_environments_succeed(environment: str) -> None:
    """Every canonical environment produces a valid non-empty mission brief."""
    brief = generate_mission_brief(environment, 2, rng=random.Random(42))
    assert isinstance(brief, str)
    assert brief.strip()
    assert environment in brief.lower()


def test_environment_normalization_handles_case_and_whitespace() -> None:
    """Leading/trailing whitespace and mixed casing normalize to the canonical environment."""
    brief = generate_mission_brief("  DeSeRt  ", 3, rng=random.Random(7))
    assert "desert" in brief.lower()
    assert "rescue the stranded rover" in brief
    assert "level 3 challenges" in brief


# TG-03 — All difficulty levels
@pytest.mark.parametrize("difficulty", DIFFICULTY_LEVELS)
def test_all_difficulty_levels_succeed(difficulty: int) -> None:
    """All integer difficulties 1 through 5 generate valid briefs."""
    brief = generate_mission_brief("ice field", difficulty, rng=random.Random(10))
    assert isinstance(brief, str)
    assert f"level {difficulty} challenges" in brief


# TG-04 — Full environment and difficulty matrix (5 x 5 = 25 combinations)
@pytest.mark.parametrize("environment", CANONICAL_ENVIRONMENTS)
@pytest.mark.parametrize("difficulty", DIFFICULTY_LEVELS)
def test_full_environment_difficulty_matrix(environment: str, difficulty: int) -> None:
    """Every valid (environment, difficulty) combination produces a meaningful brief."""
    brief = generate_mission_brief(environment, difficulty, rng=random.Random(99))
    assert isinstance(brief, str)
    assert len(brief.strip()) > 0
    assert environment in brief.lower()
    assert f"level {difficulty} challenges" in brief


# TG-05 — Environmental relevance
@pytest.mark.parametrize(
    ("environment", "expected_keywords"),
    [
        ("desert", ("dune", "dust", "thermal", "solar", "sand", "rover")),
        ("ice field", ("ice", "glacial", "cryo", "permafrost", "snow", "sub-zero")),
        ("volcanic terrain", ("volcanic", "lava", "magma", "ash", "sulfur", "basalt")),
        ("rocky terrain", ("rocky", "canyon", "cliff", "boulder", "scree", "ridge")),
        ("alien forest", ("alien forest", "canopy", "spore", "flora", "vine", "root")),
    ],
)
def test_environmental_relevance(environment: str, expected_keywords: tuple[str, ...]) -> None:
    """Generated briefs reference the selected environment and domain-appropriate vocabulary."""
    brief = generate_mission_brief(environment, 2, rng=random.Random(12))
    lowered = brief.lower()
    assert environment in lowered
    assert any(keyword in lowered for keyword in expected_keywords)


# TG-06 — Difficulty relevance (both label and substantive challenge escalation)
def test_difficulty_changes_substantive_content_beyond_number() -> None:
    """Different difficulty levels alter tactical/challenge phrasing beyond the level integer."""
    brief_level_1 = generate_mission_brief("volcanic terrain", 1, rng=random.Random(5))
    brief_level_5 = generate_mission_brief("volcanic terrain", 5, rng=random.Random(5))

    assert "level 1 challenges" in brief_level_1
    assert "level 5 challenges" in brief_level_5

    # Removing the level numbers must still yield meaningfully different text
    normalized_1 = brief_level_1.replace("level 1 challenges", "level N challenges")
    normalized_5 = brief_level_5.replace("level 5 challenges", "level N challenges")
    assert normalized_1 != normalized_5
    assert "routine reconnaissance" in brief_level_1.lower()
    assert "extreme survival deployment" in brief_level_5.lower()


# TG-07 — Mission diversity (seeded, deterministic, non-flaky)
def test_mission_diversity_for_same_inputs() -> None:
    """Multiple distinct briefs can be generated for the same (environment, difficulty) pair."""
    variations = {
        generate_mission_brief("desert", 3, rng=random.Random(seed)) for seed in range(15)
    }
    assert len(variations) >= 4
    for brief in variations:
        assert "rescue the stranded rover" in brief
        assert "level 3 challenges" in brief


# TG-08 — Invalid environments
@pytest.mark.parametrize(
    "invalid_environment",
    [
        "unknown",
        "ocean",
        "",
        "   ",
        "\t\n",
        None,
        123,
        ["desert"],
    ],
)
def test_invalid_environment_raises_value_error(invalid_environment: object) -> None:
    """Unsupported, empty, or non-string environments raise ValueError."""
    with pytest.raises(ValueError):
        generate_mission_brief(invalid_environment, 3)  # type: ignore[arg-type]


# TG-09 — Invalid difficulty (including Python bool trap)
@pytest.mark.parametrize(
    "invalid_difficulty",
    [
        0,
        6,
        -1,
        100,
        2.5,
        3.0,
        "3",
        "high",
        "",
        "   ",
        None,
        True,
        False,
    ],
)
def test_invalid_difficulty_raises_value_error(invalid_difficulty: object) -> None:
    """Out-of-range, non-integer, empty, or boolean difficulties raise ValueError."""
    with pytest.raises(ValueError):
        generate_mission_brief("desert", invalid_difficulty)  # type: ignore[arg-type]


# TG-10 — Output quality
@pytest.mark.parametrize("environment", CANONICAL_ENVIRONMENTS)
@pytest.mark.parametrize("difficulty", DIFFICULTY_LEVELS)
def test_output_quality_constraints(environment: str, difficulty: int) -> None:
    """Generated briefs are well-formed, free of unresolved placeholders, and bounded in length."""
    for seed in (1, 7, 21):
        brief = generate_mission_brief(environment, difficulty, rng=random.Random(seed))
        assert brief.strip() == brief
        assert "{" not in brief
        assert "}" not in brief
        assert "none" not in brief.lower()
        assert " a extreme " not in brief.lower()
        assert 120 <= len(brief) <= 800


# TG-11 — Reproducibility
@pytest.mark.parametrize("environment", CANONICAL_ENVIRONMENTS)
@pytest.mark.parametrize("difficulty", DIFFICULTY_LEVELS)
def test_equivalent_seeded_rng_is_reproducible(environment: str, difficulty: int) -> None:
    """Two independent Random instances with the same seed produce identical outputs."""
    first = generate_mission_brief(environment, difficulty, rng=random.Random(1234))
    second = generate_mission_brief(environment, difficulty, rng=random.Random(1234))
    assert first == second


def test_default_rng_works_with_two_positional_arguments() -> None:
    """Required two-argument signature generate_mission_brief(environment, difficulty) works."""
    brief = generate_mission_brief("alien forest", 4)
    assert isinstance(brief, str)
    assert "alien forest" in brief.lower()
    assert "level 4 challenges" in brief
