"""Orchestration layer combining deterministic rule-based briefs with optional GenAI polish."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from app.config import GenAIConfig, load_genai_config
from app.services.generator import generate_mission_brief
from app.services.llm_enhancer import ProviderEnhancementError, enhance_mission_brief

GenerationMode = Literal["standard", "genai"]
ActualGenerationMode = Literal["standard", "genai", "fallback"]


@dataclass(frozen=True)
class MissionGenerationResult:
    """Result of mission brief generation including actual execution mode metadata."""

    mission_brief: str
    generation_mode: ActualGenerationMode
    fallback_reason: str | None = None


async def generate_mission_with_mode(
    environment: str,
    difficulty: int,
    *,
    mode: GenerationMode = "standard",
    config: GenAIConfig | None = None,
    baseline_generator: Callable[[str, int], str] | None = None,
) -> MissionGenerationResult:
    """Generate a validated baseline brief and optionally enhance it with Gemini.

    Always produces the verified rule-based baseline first and falls back to it
    automatically if GenAI is disabled, unconfigured, unavailable, or rejected by
    output guardrails.
    """
    generator_fn = baseline_generator if baseline_generator is not None else generate_mission_brief
    baseline_brief = generator_fn(environment, difficulty)

    if mode == "standard":
        return MissionGenerationResult(
            mission_brief=baseline_brief,
            generation_mode="standard",
        )

    active_config = config if config is not None else load_genai_config()
    if not active_config.is_ready:
        return MissionGenerationResult(
            mission_brief=baseline_brief,
            generation_mode="fallback",
            fallback_reason=active_config.config_issue or "invalid_configuration",
        )

    try:
        enhanced_brief = await enhance_mission_brief(
            environment=environment,
            difficulty=difficulty,
            baseline_brief=baseline_brief,
            config=active_config,
        )
    except ProviderEnhancementError as exc:
        return MissionGenerationResult(
            mission_brief=baseline_brief,
            generation_mode="fallback",
            fallback_reason=exc.reason,
        )

    return MissionGenerationResult(
        mission_brief=enhanced_brief,
        generation_mode="genai",
    )
