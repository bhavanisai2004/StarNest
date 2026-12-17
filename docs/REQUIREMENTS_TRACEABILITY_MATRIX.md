# StarNest — Requirements Traceability Matrix (M08)

This matrix separates **Official Assessment Requirements (`FR-01`–`FR-06`)**, **Proposed Enhancements (`FR-07`, `ENH-01`)**, and **Non-Functional Requirements (`NFR-01`–`NFR-06`)** with actual implementation files, tests, verification evidence, and acceptance status.

## 1. Official Assessment Requirements

| Req ID | Source Requirement | Priority | Implementation File(s) | Automated Test(s) | Actual Verification Evidence | Acceptance Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-01** | Mission brief generation function accepting `environment` and `difficulty`; `"desert"` + `3` must contain `"rescue the stranded rover"` and `"level 3 challenges"` | `MUST` | `app/services/generator.py` (`generate_mission_brief`), `app/services/mission_catalog.py` | `tests/test_mission_generator.py` (`TG-01`–`TG-11`, 116 tests) | `116/116` unit tests passed across all 25 pairs, 25 seeded Desert L3 variations, normalization, and `ValueError` validation (`100%` coverage on `generator.py` & `mission_catalog.py`) | **ACCEPTED** |
| **FR-02** | `POST /generate-brief` REST endpoint returning mission description relevant to `environment` and `difficulty` (e.g., `"ice field"`, `2`) | `MUST` | `app/main.py`, `app/schemas.py`, `app/services/mission_orchestrator.py` | `tests/test_api.py` (`API-01`–`API-04`, `API-08`) | `TestClient` + live Uvicorn verification returning `HTTP 200` with `{environment, difficulty, mission_brief}` and `X-StarNest-Generation-Mode: standard` | **ACCEPTED** |
| **FR-03** | Input validation accepting only predefined environments and integer `1`–`5`; `{"environment": "unknown", "difficulty": 6}` returns `HTTP 400` (not `422`) | `MUST` | `app/schemas.py` (`MissionBriefRequest`), `app/services/generator.py`, `app/main.py` (`request_validation_exception_handler`) | `tests/test_schemas.py` (69 tests), `tests/test_error_handling.py` (29 tests), `tests/test_api.py` (`API-05`, `API-07`, `API-10`) | Verified `HTTP 400` (never `422`) for unknown environments, booleans, floats, strings, nulls, extra fields, and invalid `?mode`; OpenAPI omits `422` | **ACCEPTED** |
| **FR-04** | Store successful briefs in simple in-memory structure; `GET /last-briefs` retrieves latest 5 mission descriptions | `SHOULD` | `app/services/history.py` (`MissionHistory` with `deque(maxlen=5)`), `app/main.py` | `tests/test_history.py` (7 tests), `tests/test_history_api.py` (9 tests) | Verified `[]` when empty, 5-item retention newest first, 6th-item eviction, thread-safe concurrency, snapshot safety, error isolation, and candidate UI confirmation | **ACCEPTED** |
| **FR-05** | Empty input handling: `{"environment": "", "difficulty": ""}` returns `HTTP 400` indicating both fields are required; no crash | `SHOULD` | `app/schemas.py`, `app/services/generator.py`, `app/main.py` | `tests/test_api.py` (`API-06`, `API-07`), `tests/test_error_handling.py` | Verified `HTTP 400` with user-friendly message stating both `environment` and `difficulty` are required; zero `HTTP 500` crashes | **ACCEPTED** |
| **FR-06** | `README.md` with setup, execution, API examples, and testing instructions | `COULD` | `README.md`, `pyproject.toml`, `.env.example` | Clean-install reproducibility verification (`%TEMP%\starnest_m08_repro` on Python `3.14.6`, `pip 26.1.2`) | Verified portable `python -m venv .venv`, `pip install --group dev` (`pip >= 25.1`), `pytest` (`365` tests), `ruff`, and `pip check` reproduce setup cleanly | **ACCEPTED** |

---

## 2. Proposed Enhancements (Beyond Mandatory Assessment Scope)

| Enhancement ID | Feature Description | Priority | Implementation File(s) | Automated Test(s) | Actual Verification Evidence | Acceptance Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-07** | Lightweight, responsive, space-themed web UI served on same origin | `ENHANCEMENT` | `frontend/index.html`, `frontend/styles.css`, `frontend/app.js`, `app/main.py` (`GET /`, `/static`) | `tests/test_frontend.py` (11 tests) | Automated serving, static path containment, `textContent` safety, M06 baseline headless Chrome/Edge screenshots (`1280x800`, `1440x900`, `768x1024`, `480x844`), and candidate UI confirmation of load, Desert/Ice, history, and GenAI execution; 7 interactive checks (`Copy Brief`, `Refresh History`, required-field alert, keyboard nav, `390x844` mobile, console, network failure + prior-result preservation) remain `NOT_VERIFIED` | **PARTIAL** *(Core flows verified; 7 manual UI checks remain `NOT_VERIFIED`)* |
| **ENH-01** | Optional Gemini Developer API enhancement (`?mode=genai`, `gemini-3.1-flash-lite`) with prompt engineering, guardrails, `asyncio.timeout`, and automatic fallback *(not a mandatory requirement)* | `ENHANCEMENT` | `app/config.py`, `app/services/llm_enhancer.py`, `app/services/mission_orchestrator.py`, `app/main.py` | `tests/test_llm_enhancer.py` (46 tests), `tests/test_hybrid_generation.py` (12 tests) | Mocked async HTTPX transport, deadline/trickle cancellation, guardrails, fallback, and port `8001` fallback passed; candidate confirmed post-hardening live checks with `gemini-3.1-flash-lite` | **ACCEPTED** *(Automated + candidate-confirmed live check)* |

---

## 3. Non-Functional Requirements Traceability

| Req ID | Category | Implementation File(s) | Verification Evidence | Acceptance Status |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-01** | Offline reliability & rule-based baseline | `app/services/generator.py`, `app/services/mission_orchestrator.py` | `365/365` offline pytest passes + live `standard`/`fallback` server checks after setup with zero API keys (seeded determinism + constraint enforcement) | **ACCEPTED** |
| **NFR-02** | Stability on malformed payloads | `app/main.py`, `app/schemas.py` | Malformed JSON/empty/non-object payloads return `HTTP 400`; internal `RuntimeError` preserves `HTTP 500` | **ACCEPTED** |
| **NFR-03** | Bounded $O(1)$ memory & concurrency | `app/services/history.py` | `deque(maxlen=5)` + `threading.Lock` verified via concurrent `ThreadPoolExecutor` unit & API tests | **ACCEPTED** |
| **NFR-04** | Clean code & Ruff compliance | `app/`, `tests/`, `pyproject.toml` | `ruff check .` (`All checks passed!`) & `ruff format --check .` (`32 files already formatted`) | **ACCEPTED** |
| **NFR-05** | Automated tests & coverage | `tests/` | `365 passed, 0 failed, 0 skipped`; `99%` backend Python statement + branch coverage (does not measure frontend JS) | **ACCEPTED** |
| **NFR-06** | Security & credential hygiene | `app/config.py`, `app/services/llm_enhancer.py`, `frontend/app.js`, `.gitignore` | `44` tracked files + `git log -p --all` (`0` secrets), prior `pip-audit 2.10.1` (`0` known CVEs at scan time), `textContent` rendering, `404` static containment | **ACCEPTED** *(Exposed key revocation pending candidate confirmation)* |
