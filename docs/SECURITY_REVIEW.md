# StarNest — Application Security Review (M06.2)

**Date:** 2026-12-17
**Scope:** `app/`, `frontend/`, `tests/`, `pyproject.toml`, `.gitignore`, `.env.example`, and full Git commit history (`41` tracked files + `git log -p --all`).

---

## 1. Security Verification Checklist

| Area | Control Implemented | Verification Evidence | Status |
| :--- | :--- | :--- | :--- |
| **Strict Server-Side Validation** | `MissionBriefRequest` validates with `mode="before"` shared helpers (`validate_environment`, `validate_difficulty`), rejecting booleans, floats, strings, nulls, empty strings, and `extra="forbid"`. | `tests/test_schemas.py` (69 tests) & `tests/test_api.py` | **Verified** |
| **Safe DOM Rendering (XSS Prevention)** | `frontend/app.js` renders all mission briefs, badges, history items, and error messages strictly with `textContent` and `document.createElement`. | `test_static_js_is_accessible_and_uses_safe_same_origin_patterns` & source scan (`0` matches for `innerHTML`) | **Verified** |
| **No Unsafe Execution (`eval` / Dynamic JS)** | Zero `eval`, `Function()`, or inline event attributes in `frontend/index.html` or `frontend/app.js`. | Source scan (`Security pattern match count: 0`) | **Verified** |
| **Credential & Secret Isolation (M06.1–M06.2)** | `GEMINI_API_KEY` read strictly from server-side `os.environ` (`app/config.py`); sent only via `x-goog-api-key` header (never URL query, frontend HTML/JS, logs, or API error responses). `.env.example` sanitized; `.env*` gitignored. | Safe regex scan across all `41` tracked files and `git log -p --all` returned `[]` matches (`google_api_key`, `private_key`, `bearer_token`); `caplog` secret checks in `tests/` | **Verified** *(Candidate key revocation/replacement confirmed by candidate)* |
| **Untrusted LLM Guardrails & Host Allow-List (M06.1–M06.2)** | Gemini endpoint hardcoded (`generativelanguage.googleapis.com`); model ID validated (`^[a-zA-Z0-9._-]+$`); `asyncio.timeout(min(timeout_seconds, 8.5))` + `65,536`-byte cap; `MAX_TOKENS` & `thought` parts filtered; output rendered via `textContent`. | `tests/test_llm_enhancer.py` (`validate_enhanced_brief`, async delayed header/trickle cancellation, `MAX_TOKENS`, invalid model tests) | **Verified** |
| **Safe Error Hygiene & Input Reflection** | `validate_environment` avoids reflecting arbitrary user input strings; `_build_validation_error_response` omits stack traces, filesystem paths, and Pydantic `ctx`/`input`. | `test_api_error_safety_does_not_reflect_large_input_or_internals` (`1500`-char input not reflected) | **Verified** |
| **Malformed JSON & HTTP 500 Semantics** | Malformed/non-object JSON returns structured `HTTP 400`; unexpected `RuntimeError` preserves `HTTP 500` rather than masquerading as `HTTP 400`. | `test_api_malformed_or_non_object_body_returns_400`, `test_unexpected_internal_error_is_not_converted_to_http_400` | **Verified** |
| **Static File Serving Containment** | `GET /` serves `frontend/index.html` via `FileResponse`; `/static` mounts `frontend/` via `StaticFiles` resolved relative to `app/main.py`. | `test_static_serving_does_not_expose_unrelated_repo_files` (`404` on `/static/../pyproject.toml`, `/app/main.py`, `/docs/REQUIREMENTS.md`) | **Verified** |
| **Zero External Tracking / CDNs / Broad CORS** | No external fonts, scripts, analytics, or `CORSMiddleware` added; same-origin serving only. | `test_root_serves_starnest_html` (`https://`/`http://` absent) & source scan | **Verified** |

---

## 2. Dependency Integrity & Vulnerability Auditing

- **Dependency Integrity (`pip check`):** `No broken requirements found.` (verified in `C:\StarNest\.venv`).
- **Dependency Vulnerability Auditing (`pip-audit 2.10.1`):** Executed in an isolated temporary virtual environment (`%TEMP%\starnest_audit_venv`, deleted cleanly afterwards) against the exact frozen package list exported from `C:\StarNest\.venv`.
  - **Result:** **`No known vulnerabilities found`** (`pip-audit exit: 0`).
  - **Audit Scope & Limitations:** Audits PyPI advisory database entries known at scan time for the exact installed `.venv` dependency versions (`fastapi 0.168.1`, `httpx 0.29.0`, `pydantic 2.14.4`, `uvicorn 0.58.0`, `starlette 1.10.0`, `pytest 9.2.0`, `ruff 0.17.7`, and transitive dependencies). Passing `pip-audit` reflects known advisories at scan time and should be re-run periodically.
