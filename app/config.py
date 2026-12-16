"""Server-side configuration loader for optional Gemini mission enhancement."""

import math
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_GENAI_TIMEOUT_SECONDS: float = 5.0
MAX_GENAI_TIMEOUT_SECONDS: float = 10.0

_TRUTHY_VALUES = frozenset({"true", "1", "yes", "on"})
_FALSY_VALUES = frozenset({"false", "0", "no", "off", ""})
_SAFE_MODEL_PATTERN = re.compile(r"^[a-zA-Z0-9._-]+$")


@dataclass(frozen=True)
class GenAIConfig:
    """Immutable server-side configuration for optional Gemini enhancement."""

    enabled: bool
    api_key: str
    model: str
    timeout_seconds: float
    config_issue: str | None = None

    @property
    def is_ready(self) -> bool:
        """Return True only when GenAI is enabled and fully valid."""
        return self.enabled and self.config_issue is None


def _parse_bool(raw_value: str) -> tuple[bool, bool]:
    """Parse an environment boolean flag, returning (parsed_value, is_valid)."""
    normalized = raw_value.strip().lower()
    if normalized in _TRUTHY_VALUES:
        return True, True
    if normalized in _FALSY_VALUES:
        return False, True
    return False, False


def _parse_timeout(raw_value: str | None) -> tuple[float, bool]:
    """Parse timeout seconds, ensuring finite value within (0, 10]."""
    if raw_value is None or not raw_value.strip():
        return DEFAULT_GENAI_TIMEOUT_SECONDS, True
    try:
        parsed = float(raw_value.strip())
    except ValueError:
        return DEFAULT_GENAI_TIMEOUT_SECONDS, False

    if not math.isfinite(parsed) or parsed <= 0 or parsed > MAX_GENAI_TIMEOUT_SECONDS:
        return DEFAULT_GENAI_TIMEOUT_SECONDS, False
    return parsed, True


def _normalize_model(raw_model: str) -> tuple[str, bool]:
    """Normalize optional 'models/' prefix and validate safe model identifier characters."""
    cleaned = raw_model.strip()
    if cleaned.startswith("models/"):
        cleaned = cleaned[len("models/") :]
    if not cleaned:
        return "", True
    if not _SAFE_MODEL_PATTERN.fullmatch(cleaned):
        return "", False
    return cleaned, True


def load_genai_config(env: Mapping[str, str] | None = None) -> GenAIConfig:
    """Load and validate server-side GenAI settings from environment variables."""
    source = os.environ if env is None else env

    enabled, enabled_valid = _parse_bool(source.get("STARNEST_GENAI_ENABLED", "false"))
    api_key = source.get("GEMINI_API_KEY", "").strip()
    model, model_valid = _normalize_model(source.get("GEMINI_MODEL", ""))
    timeout_seconds, timeout_valid = _parse_timeout(source.get("STARNEST_GENAI_TIMEOUT_SECONDS"))

    if not enabled_valid:
        return GenAIConfig(
            enabled=False,
            api_key="",
            model="",
            timeout_seconds=timeout_seconds,
            config_issue="invalid_configuration",
        )

    if not enabled:
        return GenAIConfig(
            enabled=False,
            api_key="",
            model=model,
            timeout_seconds=timeout_seconds,
            config_issue="genai_disabled",
        )

    if not api_key:
        return GenAIConfig(
            enabled=True,
            api_key="",
            model=model,
            timeout_seconds=timeout_seconds,
            config_issue="missing_credentials",
        )

    if not model_valid or not timeout_valid:
        return GenAIConfig(
            enabled=True,
            api_key=api_key,
            model=model,
            timeout_seconds=timeout_seconds,
            config_issue="invalid_configuration",
        )

    if not model:
        return GenAIConfig(
            enabled=True,
            api_key=api_key,
            model="",
            timeout_seconds=timeout_seconds,
            config_issue="missing_model",
        )

    return GenAIConfig(
        enabled=True,
        api_key=api_key,
        model=model,
        timeout_seconds=timeout_seconds,
        config_issue=None,
    )
