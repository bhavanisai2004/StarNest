# StarNest — Application Security Review (M08 Final)

**Date:** 2026-12-17
**Scope:** `app/`, `frontend/`, `tests/`, `pyproject.toml`, `.gitignore`, `.env.example`, and full Git commit history (`git log -p --all`).

---

## 1. Verified Security Controls

| Control Area | Implementation Details | Actual Verification Evidence | Status |
| :--- | :--- | :--- | :--- |
| **Server-Side Input Validation** | `MissionBriefRequest` (`app/schemas.py`) sets `ConfigDict(extra="forbid")` and validates both inputs in `mode="before"` before Pydantic coercion. | `tests/test_schemas.py` (69 tests) & `tests/test_api.py` confirm `HTTP 400` on unknown/empty/malformed/extra-field requests | **Verified** |
| **Allow-Listed Environments** | `validate_environment` (`app/services/generator.py`) trims/lowercases and accepts only the 5 keys in immutable `ENVIRONMENT_CATALOG`. | `test_invalid_environment_raises_value_error` & `test_api_invalid_edge_case_payloads_return_400` | **Verified** |
| **Strict Difficulty Validation** | `validate_difficulty` explicitly rejects `bool` (`isinstance(difficulty, bool)`), `float`, strings, `None`, and ints outside `1`–`5`. | `test_invalid_difficulty_raises_value_error` & `test_schema_rejects_invalid_difficulties` | **Verified** |
| **Environment-Variable Credential Management** | `GEMINI_API_KEY` is read strictly from server-side `os.environ` (`app/config.py`) without hardcoding a 39-character length check (supporting both traditional and newer Google key formats) and sent solely via the `x-goog-api-key` HTTP header. `.env*` files are excluded in `.gitignore`; `.env.example` is sanitized. | `tests/test_llm_enhancer.py` verifies key is present only in `x-goog-api-key` header and absent from URL, logs (`caplog`), and responses | **Verified** *(Pending explicit candidate confirmation that any previously exposed key has been revoked/replaced)* |
| **Fixed Provider Endpoint** | Gemini URL uses hardcoded `_GEMINI_ENDPOINT_TEMPLATE` (`https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`) with `GEMINI_MODEL` validated against `^[a-zA-Z0-9._-]+$`. | `test_genai_invalid_model_format_rejected` rejects `../secret`, spaces, `?key=x`, and slashes | **Verified** |
| **No Frontend API Key Exposure** | Browser UI never asks for, stores, logs, or transmits API keys; server handles all Gemini calls. | `frontend/index.html` & `frontend/app.js` inspection (`0` key/credential references) | **Verified** |
| **Safe `textContent` DOM Rendering** | All mission briefs, metadata badges, history entries, and error alerts render strictly via `textContent` and `document.createElement` (zero `innerHTML` or `eval`). | `test_static_js_is_accessible_and_uses_safe_same_origin_patterns` & source scan (`0` matches) | **Verified** |
| **Bounded Provider Requests** | `enhance_mission_brief` runs a single attempt (zero retries) inside `asyncio.timeout(min(timeout_seconds, 8.5))` with a `65,536`-byte response cap and closes aborted streams. | `test_enhance_mission_brief_enforces_strict_deadline_on_delayed_headers` & `..._closes_slow_trickle_stream` | **Verified** |
| **Safe Categorical Fallback & Error Hygiene** | `validate_environment` does not reflect raw input; `request_validation_exception_handler` omits stack traces/paths/`ctx`; provider failures expose only fixed categorical strings (e.g., `provider_rate_limited`). Internal `RuntimeError` preserves `HTTP 500`. | `test_api_error_safety_does_not_reflect_large_input_or_internals` & `test_unexpected_internal_error_is_not_converted_to_http_400` | **Verified** |
| **Static File Path Containment** | `GET /` serves `frontend/index.html` via `FileResponse`; `/static` mounts `frontend/` via `StaticFiles` relative to `app/main.py` with no `CORSMiddleware`. | `test_static_serving_does_not_expose_unrelated_repo_files` (`404` on `/static/../pyproject.toml`, `/app/main.py`, `/docs/REQUIREMENTS.md`) | **Verified** |
| **Git Secret Scanning** | Automated scan across all tracked repository files and complete `git log -p --all` diff history for traditional Google API keys (`AIza...`), newer authorization key/token formats, private keys, and Bearer tokens. | `44` tracked files + full `git log -p --all` returned `[]` (zero matches) | **Verified** |

---

## 2. Dependency Integrity & Vulnerability Auditing

- **Dependency Integrity (`pip check`):** `No broken requirements found.` (verified in `C:\StarNest\.venv`).
- **Dependency Vulnerability Audit (`pip-audit 2.10.1`):**
  - **Execution Method:** Installed `pip-audit 2.10.1` inside an isolated temporary virtual environment (`%TEMP%\starnest_audit_venv`, deleted after scan) and audited the exact frozen package list exported from `C:\StarNest\.venv`.
  - **Scope:** All runtime and dev packages in `.venv` (`fastapi==0.168.1`, `httpx==0.29.0`, `pydantic==2.14.4`, `pydantic_core==2.50.5`, `starlette==1.10.0`, `uvicorn==0.58.0`, `pytest==9.2.0`, `pytest-cov==7.1.0`, `ruff==0.17.7`, and all transitive dependencies).
  - **Findings:** **`No known vulnerabilities found`** (`pip-audit exit: 0`).
- **Honest Security Disclaimer:** No static scan or dependency audit proves an application is completely vulnerability-free for all future threats. `pip-audit` reflects PyPI advisories known at scan time and should be re-run before any production deployment beyond this local assessment.
