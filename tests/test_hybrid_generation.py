"""Integration tests for hybrid GenAI orchestration, API compatibility, and fallback."""

import asyncio
import logging

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import load_genai_config
from app.main import create_app
from app.services.llm_enhancer import ProviderEnhancementError
from app.services.mission_orchestrator import generate_mission_with_mode


def test_orchestrator_standard_mode_never_calls_enhancer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Standard mode returns offline rule-based brief without invoking Gemini."""

    async def _unexpected_call(**_kwargs: object) -> str:
        raise AssertionError("Standard mode must not call enhance_mission_brief")

    monkeypatch.setattr("app.services.mission_orchestrator.enhance_mission_brief", _unexpected_call)

    result = asyncio.run(generate_mission_with_mode("desert", 3, mode="standard"))
    assert result.generation_mode == "standard"
    assert result.fallback_reason is None
    assert "rescue the stranded rover" in result.mission_brief
    assert "level 3 challenges" in result.mission_brief


def test_orchestrator_genai_mode_falls_back_when_disabled() -> None:
    """GenAI mode returns baseline fallback when STARNEST_GENAI_ENABLED is false."""
    cfg = load_genai_config({})
    result = asyncio.run(generate_mission_with_mode("desert", 3, mode="genai", config=cfg))

    assert result.generation_mode == "fallback"
    assert result.fallback_reason == "genai_disabled"
    assert "rescue the stranded rover" in result.mission_brief
    assert "level 3 challenges" in result.mission_brief


def test_orchestrator_genai_mode_uses_valid_enhanced_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GenAI mode returns enhanced brief when provider and guardrails succeed."""
    enhanced_text = (
        "StarNest directs an urgent desert sortie to rescue the stranded rover while "
        "overcoming level 3 challenges across blinding silica dust storms."
    )

    async def _enhanced(**_kwargs: object) -> str:
        return enhanced_text

    monkeypatch.setattr("app.services.mission_orchestrator.enhance_mission_brief", _enhanced)
    cfg = load_genai_config(
        {
            "STARNEST_GENAI_ENABLED": "true",
            "GEMINI_API_KEY": "secret-key",
            "GEMINI_MODEL": "gemini-3.1-flash-lite",
        }
    )

    result = asyncio.run(generate_mission_with_mode("desert", 3, mode="genai", config=cfg))
    assert result.generation_mode == "genai"
    assert result.fallback_reason is None
    assert result.mission_brief == enhanced_text


def test_orchestrator_propagates_unexpected_internal_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Internal generator bugs propagate instead of being masked as provider fallback."""

    def _broken_generator(_env: str, _diff: int) -> str:
        raise RuntimeError("Unexpected bug in generator")

    monkeypatch.setattr(
        "app.services.mission_orchestrator.generate_mission_brief",
        _broken_generator,
    )
    cfg = load_genai_config({})

    with pytest.raises(RuntimeError, match="Unexpected bug in generator"):
        asyncio.run(generate_mission_with_mode("desert", 3, mode="genai", config=cfg))


def test_api_default_and_standard_mode_preserve_existing_contract() -> None:
    """Default POST /generate-brief and ?mode=standard set standard header and store once."""
    client = TestClient(create_app())

    r_default = client.post("/generate-brief", json={"environment": "desert", "difficulty": 3})
    assert r_default.status_code == 200
    assert r_default.headers["X-StarNest-Generation-Mode"] == "standard"
    assert set(r_default.json().keys()) == {"environment", "difficulty", "mission_brief"}
    assert "rescue the stranded rover" in r_default.json()["mission_brief"]
    assert "level 3 challenges" in r_default.json()["mission_brief"]

    r_std = client.post(
        "/generate-brief?mode=standard",
        json={"environment": "ice field", "difficulty": 2},
    )
    assert r_std.status_code == 200
    assert r_std.headers["X-StarNest-Generation-Mode"] == "standard"

    hist = client.get("/last-briefs").json()
    assert hist == [r_std.json()["mission_brief"], r_default.json()["mission_brief"]]


def test_api_invalid_mode_returns_http_400_and_never_calls_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Invalid query mode returns HTTP 400 and skips provider and history."""

    async def _unexpected(**_kwargs: object) -> str:
        raise AssertionError("Provider must not run on invalid query mode")

    monkeypatch.setattr("app.services.mission_orchestrator.enhance_mission_brief", _unexpected)

    client = TestClient(create_app())
    response = client.post(
        "/generate-brief?mode=invalid",
        json={"environment": "desert", "difficulty": 3},
    )
    assert response.status_code == 400
    assert response.json()["error"] == "INVALID_INPUT"
    assert client.get("/last-briefs").json() == []


def test_api_invalid_body_with_genai_mode_never_calls_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Invalid request payloads fail with HTTP 400 before calling Gemini."""

    async def _unexpected(**_kwargs: object) -> str:
        raise AssertionError("Provider must not run on invalid request body")

    monkeypatch.setattr("app.services.mission_orchestrator.enhance_mission_brief", _unexpected)

    client = TestClient(create_app())
    response = client.post(
        "/generate-brief?mode=genai",
        json={"environment": "unknown", "difficulty": 6},
    )
    assert response.status_code == 400
    assert client.get("/last-briefs").json() == []


def test_api_genai_mode_success_stores_enhanced_brief_once(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Successful ?mode=genai sets genai header, returns enhanced text, and stores it once."""
    secret = "gemini-secret-token-value"
    enhanced_text = (
        "Command authorizes a rapid desert deployment to rescue the stranded rover while "
        "navigating level 3 challenges amid blinding silica dust storms and high heat."
    )

    async def _enhanced(**_kwargs: object) -> str:
        return enhanced_text

    monkeypatch.setenv("STARNEST_GENAI_ENABLED", "true")
    monkeypatch.setenv("GEMINI_API_KEY", secret)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    monkeypatch.setattr("app.services.mission_orchestrator.enhance_mission_brief", _enhanced)

    client = TestClient(create_app())
    with caplog.at_level(logging.DEBUG):
        response = client.post(
            "/generate-brief?mode=genai",
            json={"environment": "desert", "difficulty": 3},
        )

    assert response.status_code == 200
    assert response.headers["X-StarNest-Generation-Mode"] == "genai"
    assert "X-StarNest-Fallback-Reason" not in response.headers
    assert response.json() == {
        "environment": "desert",
        "difficulty": 3,
        "mission_brief": enhanced_text,
    }
    assert client.get("/last-briefs").json() == [enhanced_text]
    assert secret not in response.text
    assert secret not in caplog.text


def test_api_genai_mode_fallback_on_provider_error_stores_baseline_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Provider failure falls back to baseline brief, sets fallback header, and stores once."""
    monkeypatch.setenv("STARNEST_GENAI_ENABLED", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

    async def _fail(**_kwargs: object) -> str:
        raise ProviderEnhancementError("provider_rate_limited", "Rate limit exceeded")

    monkeypatch.setattr("app.services.mission_orchestrator.enhance_mission_brief", _fail)

    client = TestClient(create_app())
    response = client.post(
        "/generate-brief?mode=genai",
        json={"environment": "desert", "difficulty": 3},
    )

    assert response.status_code == 200
    assert response.headers["X-StarNest-Generation-Mode"] == "fallback"
    assert response.headers["X-StarNest-Fallback-Reason"] == "provider_rate_limited"
    brief = response.json()["mission_brief"]
    assert "rescue the stranded rover" in brief
    assert "level 3 challenges" in brief
    assert client.get("/last-briefs").json() == [brief]


def test_api_history_retains_five_across_mixed_modes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """History keeps latest 5 newest-first across standard, genai, and fallback calls."""
    monkeypatch.setenv("STARNEST_GENAI_ENABLED", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

    client = TestClient(create_app())

    # 1. Standard
    r1 = client.post(
        "/generate-brief?mode=standard",
        json={"environment": "desert", "difficulty": 1},
    )
    # 2. GenAI success
    enhanced_ice = (
        "Command orders an ice field sortie to map sub-glacial fissures under "
        "level 2 challenges with cryo-gale gear and heated suit joints."
    )

    async def _enhanced_ice(**_kwargs: object) -> str:
        return enhanced_ice

    monkeypatch.setattr("app.services.mission_orchestrator.enhance_mission_brief", _enhanced_ice)
    r2 = client.post(
        "/generate-brief?mode=genai",
        json={"environment": "ice field", "difficulty": 2},
    )

    # 3. Fallback
    async def _timeout(**_kwargs: object) -> str:
        raise ProviderEnhancementError("provider_timeout", "Request timed out")

    monkeypatch.setattr("app.services.mission_orchestrator.enhance_mission_brief", _timeout)
    r3 = client.post(
        "/generate-brief?mode=genai",
        json={"environment": "volcanic terrain", "difficulty": 5},
    )

    # 4, 5, 6. Standard (6th evicts r1)
    r4 = client.post("/generate-brief", json={"environment": "rocky terrain", "difficulty": 1})
    r5 = client.post("/generate-brief", json={"environment": "alien forest", "difficulty": 4})
    r6 = client.post("/generate-brief", json={"environment": "desert", "difficulty": 3})

    expected_order = [
        r6.json()["mission_brief"],
        r5.json()["mission_brief"],
        r4.json()["mission_brief"],
        r3.json()["mission_brief"],
        r2.json()["mission_brief"],
    ]
    assert r1.json()["mission_brief"] not in expected_order
    assert client.get("/last-briefs").json() == expected_order


def test_openapi_documents_mode_query_param_and_generation_header() -> None:
    """OpenAPI schema accurately documents ?mode parameter and X-StarNest-Generation-Mode."""
    client = TestClient(create_app())
    spec = client.get("/openapi.json").json()
    post_op = spec["paths"]["/generate-brief"]["post"]

    params = {p["name"]: p for p in post_op.get("parameters", [])}
    assert "mode" in params
    assert params["mode"]["in"] == "query"

    resp_headers = post_op["responses"]["200"].get("headers", {})
    assert "X-StarNest-Generation-Mode" in resp_headers


def test_httpx_mock_transport_end_to_end_via_client_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify full stack without monkeypatching enhance_mission_brief directly."""
    secret = "end-to-end-secret-key"
    monkeypatch.setenv("STARNEST_GENAI_ENABLED", "true")
    monkeypatch.setenv("GEMINI_API_KEY", secret)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

    async def _handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": {"message": "Service unavailable"}})

    monkeypatch.setattr(
        "app.services.llm_enhancer._build_default_transport",
        lambda: httpx.MockTransport(_handler),
    )

    client = TestClient(create_app())
    response = client.post(
        "/generate-brief?mode=genai",
        json={"environment": "desert", "difficulty": 3},
    )
    assert response.status_code == 200
    assert response.headers["X-StarNest-Generation-Mode"] == "fallback"
    assert response.headers["X-StarNest-Fallback-Reason"] == "provider_unavailable"
    assert secret not in response.text
