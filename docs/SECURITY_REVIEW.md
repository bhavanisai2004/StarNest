# StarNest — Application Security Review (M06)

**Date:** 2026-12-17
**Scope:** `app/`, `frontend/`, `tests/`, `pyproject.toml`, `.gitignore`, and tracked repository history.

---

## 1. Security Verification Checklist

| Area | Control Implemented | Verification Evidence | Status |
| :--- | :--- | :--- | :--- |
| **Strict Server-Side Validation** | `MissionBriefRequest` validates with `mode="before"` shared helpers (`validate_environment`, `validate_difficulty`), rejecting booleans, floats, strings, nulls, empty strings, and `extra="forbid"`. | `tests/test_schemas.py` (69 tests) & `tests/test_api.py` | **Verified** |
| **Safe DOM Rendering (XSS Prevention)** | `frontend/app.js` renders all mission briefs, badges, history items, and error messages strictly with `textContent` and `document.createElement`. | `test_static_js_is_accessible_and_uses_safe_same_origin_patterns` & source scan (`0` matches for `innerHTML`) | **Verified** |
| **No Unsafe Execution (`eval` / Dynamic JS)** | Zero `eval`, `Function()`, or inline event attributes in `frontend/index.html` or `frontend/app.js`. | Source scan (`Security pattern match count: 0`) | **Verified** |
| **Credential & Secret Isolation (M06.1)** | `GEMINI_API_KEY` read strictly from server-side `os.environ` (`app/config.py`); sent only via `x-goog-api-key` header (never URL query, frontend HTML/JS, logs, or API error responses). `.env.example` sanitized; `.env*` gitignored. | `test_enhance_mission_brief_succeeds_with_mocked_gemini_transport`, `test_enhance_mission_brief_maps_provider_failures_safely`, `test_api_genai_mode_success_stores_enhanced_brief_once` (`caplog` secret checks) | **Verified** |
| **Untrusted LLM Guardrails & Host Allow-List (M06.1)** | Gemini endpoint hardcoded (`generativelanguage.googleapis.com`); model ID validated (`^[a-zA-Z0-9._-]+$`); LLM output treated as untrusted text and checked by `validate_enhanced_brief` + rendered via `textContent`. | `tests/test_llm_enhancer.py` (`validate_enhanced_brief` & invalid model tests) | **Verified** |
| **Safe Error Hygiene & Input Reflection** | `validate_environment` avoids reflecting arbitrary user input strings; `_build_validation_error_response` omits stack traces, filesystem paths, and Pydantic `ctx`/`input`. | `test_api_error_safety_does_not_reflect_large_input_or_internals` (`1500`-char input not reflected) | **Verified** |
| **Malformed JSON & HTTP 500 Semantics** | Malformed/non-object JSON returns structured `HTTP 400`; unexpected `RuntimeError` preserves `HTTP 500` rather than masquerading as `HTTP 400`. | `test_api_malformed_or_non_object_body_returns_400`, `test_unexpected_internal_error_is_not_converted_to_http_400` | **Verified** |
| **Static File Serving Containment** | `GET /` serves `frontend/index.html` via `FileResponse`; `/static` mounts `frontend/` via `StaticFiles` resolved relative to `app/main.py`. | `test_static_serving_does_not_expose_unrelated_repo_files` (`404` on `/static/../pyproject.toml`, `/app/main.py`, `/docs/REQUIREMENTS.md`) | **Verified** |
| **Zero External Tracking / CDNs / Broad CORS** | No external fonts, scripts, analytics, or `CORSMiddleware` added; same-origin serving only. | `test_root_serves_starnest_html` (`https://`/`http://` absent) & source scan | **Verified** |

---

## 2. Dependency Integrity vs. Vulnerability Auditing

- **Dependency Integrity (`pip check`):** `No broken requirements found.` (verified in both `C:\StarNest\.venv` and clean temporary venv).
- **Dependency Vulnerability Auditing (`pip-audit`):** **Not performed.** `pip-audit` is not installed in `C:\StarNest\.venv`.
- **Important Caveat:** Passing `pip check` confirms compatible package metadata/dependency resolution only—it does **not** prove the absence of known security vulnerabilities (CVEs) in installed third-party packages. Before any production deployment beyond this local assessment, run `pip-audit` inside the project environment.
