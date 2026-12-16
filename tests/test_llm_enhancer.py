"""Unit tests for GenAI configuration, prompt engineering, guardrails, and Gemini client."""

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator

import httpx
import pytest

from app.config import load_genai_config
from app.services.llm_enhancer import (
    ProviderEnhancementError,
    build_enhancement_prompt,
    enhance_mission_brief,
    validate_enhanced_brief,
)


# ---------------------------------------------------------------------------
# Configuration tests
# ---------------------------------------------------------------------------
def test_genai_disabled_by_default() -> None:
    """GenAI is disabled by default when no environment variables are set."""
    cfg = load_genai_config({})
    assert cfg.enabled is False
    assert cfg.api_key == ""
    assert cfg.model == ""
    assert cfg.timeout_seconds == 5.0
    assert cfg.is_ready is False
    assert cfg.config_issue == "genai_disabled"


def test_genai_invalid_enabled_flag_rejected() -> None:
    """Invalid boolean flag value marks configuration invalid cleanly."""
    cfg = load_genai_config({"STARNEST_GENAI_ENABLED": "maybe"})
    assert cfg.enabled is False
    assert cfg.is_ready is False
    assert cfg.config_issue == "invalid_configuration"


def test_genai_enabled_missing_api_key() -> None:
    """Enabled GenAI without GEMINI_API_KEY reports missing_credentials cleanly."""
    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_MODEL": "gemini-2.5-flash",
        }
    )
    assert cfg.enabled is True
    assert cfg.is_ready is False
    assert cfg.config_issue == "missing_credentials"


def test_genai_enabled_missing_model() -> None:
    """Enabled GenAI without GEMINI_MODEL reports missing_model cleanly."""
    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "test-secret-key",
        }
    )
    assert cfg.enabled is True
    assert cfg.is_ready is False
    assert cfg.config_issue == "missing_model"


@pytest.mark.parametrize(
    "bad_model",
    ["bad model", "../secret", "gemini?key=x", "gemini/2.5/flash"],
)
def test_genai_invalid_model_format_rejected(bad_model: str) -> None:
    """Unsafe or malformed model identifiers mark configuration invalid."""
    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "test-secret-key",
            "GEMINI_MODEL": bad_model,
        }
    )
    assert cfg.is_ready is False
    assert cfg.config_issue == "invalid_configuration"


@pytest.mark.parametrize("bad_timeout", ["0", "-2", "abc", "12", "nan", "inf"])
def test_genai_invalid_timeout_rejected(bad_timeout: str) -> None:
    """Non-numeric, non-positive, or excessive timeouts mark configuration invalid."""
    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "test-secret-key",
            "GEMINI_MODEL": "gemini-2.5-flash",
            "STARNEST_GENAI_TIMEOUT_SECONDS": bad_timeout,
        }
    )
    assert cfg.is_ready is False
    assert cfg.config_issue == "invalid_configuration"


def test_genai_valid_configuration() -> None:
    """Valid GenAI settings parse into a ready configuration."""
    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "test-secret-key",
            "GEMINI_MODEL": "models/gemini-2.5-flash",
            "STARNEST_GENAI_TIMEOUT_SECONDS": "4.5",
        }
    )
    assert cfg.enabled is True
    assert cfg.api_key == "test-secret-key"
    assert cfg.model == "gemini-2.5-flash"
    assert cfg.timeout_seconds == 4.5
    assert cfg.is_ready is True
    assert cfg.config_issue is None


# ---------------------------------------------------------------------------
# Prompt engineering tests
# ---------------------------------------------------------------------------
def test_prompt_includes_constraints_and_desert_level_3_requirement() -> None:
    """Prompt embeds environment, difficulty, baseline brief, and exact constraints."""
    baseline = (
        "Expedition dispatch to the desert sector: primary objective is to rescue the "
        "stranded rover while confronting level 3 challenges."
    )
    system_prompt, user_prompt = build_enhancement_prompt("desert", 3, baseline)

    assert "StarNest" in system_prompt
    assert "plain text" in system_prompt.lower()
    assert "desert" in user_prompt
    assert "3" in user_prompt
    assert "rescue the stranded rover" in user_prompt
    assert "level 3 challenges" in user_prompt
    assert baseline in user_prompt


# ---------------------------------------------------------------------------
# Output guardrail tests
# ---------------------------------------------------------------------------
def test_guardrails_accept_valid_enhanced_brief() -> None:
    """Well-formed output preserving constraints passes guardrails."""
    enhanced = (
        "StarNest commands an urgent desert deployment to rescue the stranded rover while "
        "navigating level 3 challenges across blinding silica dust storms. Teams must preserve "
        "rover coolant pressure and deploy reflective markers before peak thermal load."
    )
    validated = validate_enhanced_brief(enhanced, "desert", 3)
    assert validated == enhanced


@pytest.mark.parametrize(
    "bad_output",
    [
        123,
        "",
        "   ",
        "Too short for desert level 3 challenges to rescue the stranded rover.",
        "desert level 3 challenges rescue the stranded rover " + ("x" * 920),
        (
            "StarNest commands an urgent desert deployment to collect soil cores while "
            "navigating level 3 challenges across blinding silica dust storms and high heat."
        ),
        (
            "StarNest commands an urgent desert deployment to rescue the stranded rover "
            "amid severe silica dust storms, extreme thermal spikes, and dune sinkholes."
        ),
        (
            "StarNest commands an urgent tundra deployment to rescue the stranded rover while "
            "navigating level 3 challenges across blinding silica dust storms and high heat."
        ),
        (
            "StarNest commands an urgent desert deployment to rescue the stranded rover while "
            "confronting level 3 challenges and level 4 challenges in blinding dust storms."
        ),
        (
            "StarNest commands an urgent desert and ice field deployment to rescue the stranded "
            "rover while navigating level 3 challenges across blinding silica dust storms."
        ),
        (
            "StarNest commands an urgent desert deployment to rescue the stranded rover while "
            "navigating level 3 challenges amid {hazard} and extreme thermal spikes."
        ),
        (
            "```text\nStarNest desert mission to rescue the stranded rover under "
            "level 3 challenges with thermal shielding.\n```"
        ),
        (
            "<p>StarNest desert mission to rescue the stranded rover under "
            "level 3 challenges with triple-sealed dust filters.</p>"
        ),
        (
            "As an AI, I cannot generate a desert mission to rescue the stranded rover "
            "under level 3 challenges right now."
        ),
    ],
)
def test_guardrails_reject_unsafe_or_noncompliant_outputs(bad_output: object) -> None:
    """Guardrails reject missing phrases, conflicts, markup, placeholders, and refusals."""
    with pytest.raises(ProviderEnhancementError) as exc_info:
        validate_enhanced_brief(bad_output, "desert", 3)
    assert exc_info.value.reason == "guardrail_rejected"


# ---------------------------------------------------------------------------
# Provider async HTTPX transport, deadline & fallback tests
# ---------------------------------------------------------------------------
def test_enhance_mission_brief_succeeds_with_mocked_gemini_transport() -> None:
    """Valid Gemini REST response succeeds, strips thought parts, and hides key from URL."""
    captured: dict[str, object] = {"calls": 0}
    part_one = "Command orders a swift desert sortie to rescue the stranded rover"
    part_two = "while managing level 3 challenges across silica dust storms. Carry dust filters."

    async def _handler(request: httpx.Request) -> httpx.Response:
        captured["calls"] = int(captured["calls"]) + 1
        captured["url"] = str(request.url)
        captured["api_key_header"] = request.headers.get("x-goog-api-key")
        captured["payload"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "Internal reasoning should be ignored", "thought": True},
                                {"inlineData": {"mimeType": "text/plain", "data": "abc"}},
                                {"text": part_one},
                                {"text": part_two},
                            ]
                        },
                        "finishReason": "STOP",
                    }
                ]
            },
        )

    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "super-secret-api-key",
            "GEMINI_MODEL": "gemini-3.1-flash-lite",
            "STARNEST_GENAI_TIMEOUT_SECONDS": "5",
        }
    )

    result = asyncio.run(
        enhance_mission_brief(
            environment="desert",
            difficulty=3,
            baseline_brief="Baseline desert rescue the stranded rover level 3 challenges.",
            config=cfg,
            transport=httpx.MockTransport(_handler),
        )
    )

    assert result == f"{part_one} {part_two}"
    assert "Internal reasoning" not in result
    assert captured["calls"] == 1
    assert captured["url"] == (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-3.1-flash-lite:generateContent"
    )
    assert "super-secret-api-key" not in str(captured["url"])
    assert captured["api_key_header"] == "super-secret-api-key"


def test_enhance_mission_brief_rejects_unready_config() -> None:
    """Unready GenAIConfig fails immediately without opening transport."""
    cfg = load_genai_config({})
    with pytest.raises(ProviderEnhancementError) as exc_info:
        asyncio.run(
            enhance_mission_brief(
                environment="desert",
                difficulty=3,
                baseline_brief="Baseline desert rescue the stranded rover level 3 challenges.",
                config=cfg,
            )
        )
    assert exc_info.value.reason == "genai_disabled"


@pytest.mark.parametrize(
    ("status_code", "json_body", "expected_reason"),
    [
        (400, {"error": {"message": "bad request"}}, "provider_request_rejected"),
        (401, {"error": {"message": "bad key"}}, "provider_auth_error"),
        (403, {"error": {"message": "denied"}}, "provider_permission_error"),
        (404, {"error": {"message": "missing model"}}, "provider_model_unavailable"),
        (429, {"error": {"message": "quota"}}, "provider_rate_limited"),
        (500, {"error": {"message": "internal"}}, "provider_unavailable"),
        (503, {"error": {"message": "down"}}, "provider_unavailable"),
        (200, {"promptFeedback": {"blockReason": "SAFETY"}}, "provider_blocked"),
        (
            200,
            {"candidates": [{"finishReason": "SAFETY", "content": {"parts": []}}]},
            "provider_blocked",
        ),
        (
            200,
            {"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": [{"text": "x"}]}}]},
            "provider_truncated",
        ),
        (200, ["not-a-dict"], "provider_invalid_response"),
        (200, {"candidates": []}, "provider_invalid_response"),
        (200, {"candidates": ["malformed"]}, "provider_invalid_response"),
        (200, {"candidates": [{}]}, "provider_invalid_response"),
        (200, {"candidates": [{"content": {}}]}, "provider_invalid_response"),
        (
            200,
            {"candidates": [{"content": {"parts": [{"text": "   "}]}}]},
            "provider_invalid_response",
        ),
        (200, {"unexpected": "shape"}, "provider_invalid_response"),
    ],
)
def test_enhance_mission_brief_maps_provider_failures_safely(
    status_code: int,
    json_body: object,
    expected_reason: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Provider HTTP errors and blocked/truncated/malformed responses fail safely."""
    secret = "gemini-secret-never-leak"

    async def _handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=json_body)

    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": secret,
            "GEMINI_MODEL": "gemini-3.1-flash-lite",
            "STARNEST_GENAI_TIMEOUT_SECONDS": "5",
        }
    )

    with caplog.at_level(logging.DEBUG):
        with pytest.raises(ProviderEnhancementError) as exc_info:
            asyncio.run(
                enhance_mission_brief(
                    environment="desert",
                    difficulty=3,
                    baseline_brief="Baseline desert rescue the stranded rover level 3 challenges.",
                    config=cfg,
                    transport=httpx.MockTransport(_handler),
                )
            )

    assert exc_info.value.reason == expected_reason
    assert secret not in str(exc_info.value)
    assert secret not in caplog.text


@pytest.mark.parametrize(
    ("exc_to_raise", "expected_reason"),
    [
        (httpx.ConnectError("DNS failure"), "provider_connection_error"),
        (httpx.ReadTimeout("timed out"), "provider_timeout"),
    ],
)
def test_enhance_mission_brief_handles_network_exceptions_without_retries(
    exc_to_raise: Exception,
    expected_reason: str,
) -> None:
    """Network errors fail in a single bounded attempt without retries."""
    attempts = 0

    async def _handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise exc_to_raise

    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "secret-key",
            "GEMINI_MODEL": "gemini-3.1-flash-lite",
            "STARNEST_GENAI_TIMEOUT_SECONDS": "5",
        }
    )

    with pytest.raises(ProviderEnhancementError) as exc_info:
        asyncio.run(
            enhance_mission_brief(
                environment="ice field",
                difficulty=2,
                baseline_brief="Baseline ice field brief with level 2 challenges.",
                config=cfg,
                transport=httpx.MockTransport(_handler),
            )
        )

    assert attempts == 1
    assert exc_info.value.reason == expected_reason


def test_enhance_mission_brief_rejects_malformed_json_response() -> None:
    """Non-JSON provider payloads raise safe provider_invalid_response error."""

    async def _handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-valid-json")

    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "secret-key",
            "GEMINI_MODEL": "gemini-3.1-flash-lite",
        }
    )

    with pytest.raises(ProviderEnhancementError) as exc_info:
        asyncio.run(
            enhance_mission_brief(
                environment="ice field",
                difficulty=2,
                baseline_brief="Baseline ice field brief with level 2 challenges.",
                config=cfg,
                transport=httpx.MockTransport(_handler),
            )
        )
    assert exc_info.value.reason == "provider_invalid_response"


def test_enhance_mission_brief_enforces_strict_deadline_on_delayed_headers() -> None:
    """Delayed connect/header wait is cancelled strictly at configured timeout."""

    async def _slow_headers(_request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.5)
        return httpx.Response(200, json={"candidates": []})

    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "secret-key",
            "GEMINI_MODEL": "gemini-3.1-flash-lite",
            "STARNEST_GENAI_TIMEOUT_SECONDS": "0.08",
        }
    )

    t0 = time.monotonic()
    with pytest.raises(ProviderEnhancementError) as exc_info:
        asyncio.run(
            enhance_mission_brief(
                environment="ice field",
                difficulty=2,
                baseline_brief="Baseline ice field brief with level 2 challenges.",
                config=cfg,
                transport=httpx.MockTransport(_slow_headers),
            )
        )
    elapsed = time.monotonic() - t0
    assert exc_info.value.reason == "provider_timeout"
    assert elapsed < 0.35


def test_enhance_mission_brief_enforces_strict_deadline_and_closes_slow_trickle_stream() -> None:
    """Slow trickle response body is cancelled by asyncio.timeout and closes the stream."""
    stream_state = {"closed": False}

    class _TrickleStream(httpx.AsyncByteStream):
        async def __aiter__(self) -> AsyncIterator[bytes]:
            for _ in range(20):
                yield b" "
                await asyncio.sleep(0.03)

        async def aclose(self) -> None:
            stream_state["closed"] = True

    async def _trickle_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_TrickleStream())

    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "secret-key",
            "GEMINI_MODEL": "gemini-3.1-flash-lite",
            "STARNEST_GENAI_TIMEOUT_SECONDS": "0.09",
        }
    )

    t0 = time.monotonic()
    with pytest.raises(ProviderEnhancementError) as exc_info:
        asyncio.run(
            enhance_mission_brief(
                environment="ice field",
                difficulty=2,
                baseline_brief="Baseline ice field brief with level 2 challenges.",
                config=cfg,
                transport=httpx.MockTransport(_trickle_handler),
            )
        )
    elapsed = time.monotonic() - t0
    assert exc_info.value.reason == "provider_timeout"
    assert elapsed < 0.35
    assert stream_state["closed"] is True


def test_enhance_mission_brief_rejects_oversized_provider_response() -> None:
    """Provider responses exceeding MAX_RESPONSE_BYTES fail safely."""

    async def _handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"x" * 70_000)

    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "secret-key",
            "GEMINI_MODEL": "gemini-3.1-flash-lite",
        }
    )

    with pytest.raises(ProviderEnhancementError) as exc_info:
        asyncio.run(
            enhance_mission_brief(
                environment="ice field",
                difficulty=2,
                baseline_brief="Baseline ice field brief with level 2 challenges.",
                config=cfg,
                transport=httpx.MockTransport(_handler),
            )
        )
    assert exc_info.value.reason == "provider_invalid_response"
