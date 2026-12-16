"""Dynamic rule-based space mission brief generation engine."""

import random

from app.services.mission_catalog import (
    DIFFICULTY_PROFILES,
    ENVIRONMENT_CATALOG,
    MAX_DIFFICULTY,
    MIN_DIFFICULTY,
    MISSION_TEMPLATES,
    REQUIRED_DESERT_L3_OBJECTIVE,
    SUPPORTED_ENVIRONMENTS,
)


def validate_environment(environment: object) -> str:
    """Validate and normalize a planetary environment name."""
    if not isinstance(environment, str):
        raise ValueError("Environment must be a non-empty string.")

    normalized = environment.strip().lower()
    if not normalized:
        raise ValueError("Environment is required and cannot be empty.")

    if normalized not in ENVIRONMENT_CATALOG:
        supported = ", ".join(SUPPORTED_ENVIRONMENTS)
        raise ValueError(
            f"Unsupported environment '{environment.strip()}'. Choose from: {supported}."
        )

    return normalized


def validate_difficulty(difficulty: object) -> int:
    """Validate strict integer mission difficulty between 1 and 5 inclusive."""
    if isinstance(difficulty, bool) or not isinstance(difficulty, int):
        if difficulty is None or (isinstance(difficulty, str) and not difficulty.strip()):
            raise ValueError(
                f"Difficulty is required and must be an integer between "
                f"{MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
            )
        raise ValueError(
            f"Difficulty must be an integer between {MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
        )

    if not (MIN_DIFFICULTY <= difficulty <= MAX_DIFFICULTY):
        raise ValueError(
            f"Difficulty must be an integer between {MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
        )

    return difficulty


def _select_objective(
    environment: str,
    difficulty: int,
    objectives: tuple[str, ...],
    rng: random.Random,
) -> str:
    """Select an environment mission objective, preserving mandatory constraints."""
    if environment == "desert" and difficulty == 3:
        return REQUIRED_DESERT_L3_OBJECTIVE
    return rng.choice(objectives)


def generate_mission_brief(
    environment: str,
    difficulty: int,
    *,
    rng: random.Random | None = None,
) -> str:
    """Generate a dynamic mission brief for a supported environment and difficulty (1-5).

    Args:
        environment: Target planetary environment name (case-insensitive).
        difficulty: Strict integer mission difficulty between 1 and 5 inclusive.
        rng: Optional seeded ``random.Random`` instance for deterministic testing.

    Returns:
        A formatted mission brief string tailored to the environment and difficulty.

    Raises:
        ValueError: If ``environment`` is unsupported/empty or ``difficulty`` is invalid.
    """
    normalized_env = validate_environment(environment)
    validated_difficulty = validate_difficulty(difficulty)
    active_rng = rng if rng is not None else random.Random()

    env_profile = ENVIRONMENT_CATALOG[normalized_env]
    diff_profile = DIFFICULTY_PROFILES[validated_difficulty]

    objective = _select_objective(
        normalized_env,
        validated_difficulty,
        env_profile.objectives,
        active_rng,
    )
    hazard = active_rng.choice(env_profile.hazards)
    env_challenge = active_rng.choice(env_profile.challenges)
    precaution = active_rng.choice(env_profile.precautions)
    tactical_modifier = active_rng.choice(diff_profile.tactical_modifiers)
    template = active_rng.choice(MISSION_TEMPLATES)

    return template.format(
        environment=normalized_env,
        objective=objective,
        difficulty=validated_difficulty,
        difficulty_label=diff_profile.label,
        operational_pressure=diff_profile.operational_pressure,
        hazard=hazard,
        env_challenge=env_challenge,
        tactical_modifier=tactical_modifier,
        precaution=precaution,
    )
