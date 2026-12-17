# StarNest — Candidate Project Learning Guide

This guide explains the complete StarNest codebase in plain, beginner-friendly language using real code excerpts from your repository so you can understand and explain every component confidently.

---

## 1. What StarNest Is
StarNest is a web application and REST API for a fictional space exploration company (**STARNEST — Planetary Mission Control**). Given a planetary terrain (**environment**) and a hazard rating (**difficulty `1`–`5`**), it generates a tailored expedition mission brief and displays the five most recent mission briefs.

## 2. What Problem It Solves
Writing planetary mission briefs manually is repetitive and inconsistent. Relying *only* on an external LLM can fail offline, leak API keys, or break exact requirement checks (like requiring `"rescue the stranded rover"` and `"level 3 challenges"`). StarNest solves both problems using a **hybrid architecture**: a reliable offline rule-based core paired with optional Gemini enhancement and automatic fallback.

## 3. How the User Interacts With It
Users can interact with StarNest in two ways:
- **Mission Control Web UI (`http://127.0.0.1:8000/`):** Select one of 5 planetary environments, difficulty `1`–`5`, and generation mode (`Standard` or `GenAI`), click **Generate Mission Brief**, copy the result, or inspect the latest 5 briefs.
- **REST API / Swagger UI (`http://127.0.0.1:8000/docs`):** Send JSON requests directly to `POST /generate-brief` (optionally `?mode=genai`) and fetch history from `GET /last-briefs`.

## 4. What Happens After Clicking "Generate Mission Brief"
1. `frontend/app.js` prevents double-clicks (`isSubmitting = true`), reads your selected radio cards, converts difficulty using `Number.parseInt(rawDifficulty, 10)`, and sends `POST /generate-brief?mode=standard|genai` via `fetch()` with a 10-second `AbortController` timeout.
2. `app/main.py` validates the JSON body with `MissionBriefRequest` (`app/schemas.py`). Invalid inputs immediately return `HTTP 400`.
3. `generate_mission_with_mode` (`app/services/mission_orchestrator.py`) **always** calls `generate_mission_brief` first to build the verified rule-based brief.
4. If `mode == "genai"` and server-side Gemini config is ready, `enhance_mission_brief` (`app/services/llm_enhancer.py`) asks Gemini to polish the brief within a strict `asyncio.timeout`, then checks `validate_enhanced_brief` guardrails. If anything fails, it falls back to step 3's brief.
5. `history.add(result.mission_brief)` saves the final string in `MissionHistory` (`app/services/history.py`).
6. FastAPI returns `HTTP 200` with `{environment, difficulty, mission_brief}` and header `X-StarNest-Generation-Mode` (`standard`, `genai`, or `fallback`).
7. `frontend/app.js` renders the brief using `textContent` and calls `GET /last-briefs` to refresh history.

## 5. How Environment and Difficulty Affect Generation
In [app/services/mission_catalog.py](file:///c:/StarNest/app/services/mission_catalog.py), `ENVIRONMENT_CATALOG` maps each of the 5 environments (`desert`, `ice field`, `volcanic terrain`, `rocky terrain`, `alien forest`) to specific objectives, hazards, challenges, and precautions. `DIFFICULTY_PROFILES` maps levels `1`–`5` to escalating labels (`"routine reconnaissance"` at `1` up to `"extreme survival deployment"` at `5`), operational pressures, and tactical modifiers—plus the required `"level {difficulty} challenges"` phrase.

## 6. How Rule-Based NLG Works
In [app/services/generator.py](file:///c:/StarNest/app/services/generator.py), `generate_mission_brief` picks one item from each pool and fills one of four `MISSION_TEMPLATES`, pinning `"rescue the stranded rover"` for `("desert", 3)`:

```python
# app/services/generator.py (lines 52-61)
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
```

Passing an optional keyword-only `rng=random.Random(seed)` keeps tests 100% reproducible while letting production calls vary naturally.

## 7. How Gemini Enhances a Mission
When `STARNEST_GENAI_ENABLED=true`, `GEMINI_API_KEY`, and `GEMINI_MODEL` (`gemini-3.1-flash-lite`) are configured in PowerShell and `?mode=genai` is requested, [app/services/llm_enhancer.py](file:///c:/StarNest/app/services/llm_enhancer.py) sends an async HTTPS `POST` to:
`https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`
using `x-goog-api-key` header authentication and `httpx.AsyncClient.stream(...)`.

## 8. How Prompt Engineering Works
`build_enhancement_prompt` ([app/services/llm_enhancer.py](file:///c:/StarNest/app/services/llm_enhancer.py#L48-L75)) separates the trusted `_SYSTEM_INSTRUCTION` (telling Gemini to act as a mission briefing editor and return plain text only) from the structured `user_prompt` containing only the validated `environment`, integer `difficulty`, required phrases, and the baseline brief—never arbitrary user-written prompts.

## 9. How Output Guardrails Work
`validate_enhanced_brief` ([app/services/llm_enhancer.py](file:///c:/StarNest/app/services/llm_enhancer.py#L78-L145)) treats every LLM reply as untrusted text and checks:
- Character length within `80`–`900` characters (`MIN_ENHANCED_LENGTH`, `MAX_ENHANCED_LENGTH`).
- No `{` or `}` placeholders, no code blocks/HTML/markdown (```` ``` ````, `<`, `>`, `**`), and no refusal phrases (`"as an ai"`, `"i cannot"`, etc.).
- Presence of the canonical `environment` (and absence of conflicting environments).
- Exact lowercase `"level {difficulty} challenges"` (and no conflicting `level 1..5`).
- Exact lowercase `"rescue the stranded rover"` when `environment == "desert"` and `difficulty == 3`.

Also, `_extract_candidate_text` ignores internal reasoning parts (`part.get("thought") is True`) and rejects truncated replies (`finishReason == "MAX_TOKENS"`).

## 10. How Automatic Fallback Works
In [app/services/mission_orchestrator.py](file:///c:/StarNest/app/services/mission_orchestrator.py#L55-L67):

```python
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
```

Notice we catch **only** `ProviderEnhancementError` (never `Exception`), so real programming bugs still surface instead of hiding silently.

## 11. How FastAPI Endpoints Work
In [app/main.py](file:///c:/StarNest/app/main.py), `create_app()` wires:
- `GET /` -> `index.html` (`FileResponse`) and `/static` -> `StaticFiles(directory=frontend_dir)`
- `GET /health` -> `{"status": "ok"}`
- `POST /generate-brief` -> calls `generate_mission_with_mode`, records `history.add(result.mission_brief)`, sets `X-StarNest-Generation-Mode`
- `GET /last-briefs` -> returns `history.get_recent()`
- `_configure_openapi(application)` -> strips FastAPI's auto-added `422` schema entry so Swagger accurately shows `200` and `400`.

## 12. How Pydantic Validates Requests
In [app/schemas.py](file:///c:/StarNest/app/schemas.py#L11-L50):

```python
class MissionBriefRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", ...)
    environment: str = Field(...)
    difficulty: int = Field(..., ge=MIN_DIFFICULTY, le=MAX_DIFFICULTY, ...)

    @field_validator("environment", mode="before")
    @classmethod
    def _check_environment(cls, value: object) -> str:
        return validate_environment(value)

    @field_validator("difficulty", mode="before")
    @classmethod
    def _check_difficulty(cls, value: object) -> int:
        return validate_difficulty(value)
```

Using `mode="before"` stops Pydantic from turning `"3"`, `3.0`, or `True` into `3`/`1`, and `@application.exception_handler(RequestValidationError)` in `app/main.py` converts FastAPI's default `HTTP 422` into structured `HTTP 400` `ErrorResponse` JSON.

## 13. How the Last Five Missions Are Stored
In [app/services/history.py](file:///c:/StarNest/app/services/history.py):

```python
class MissionHistory:
    def __init__(self) -> None:
        self._items: deque[str] = deque(maxlen=MAX_HISTORY_ITEMS)
        self._lock = threading.Lock()

    def add(self, mission_brief: str) -> None:
        with self._lock:
            self._items.append(mission_brief)

    def get_recent(self) -> list[str]:
        with self._lock:
            return list(reversed(self._items))
```

`deque(maxlen=5)` drops the oldest item automatically in $O(1)$ time, `threading.Lock` protects concurrent access, and `list(reversed(...))` returns a newest-first copy so caller edits never affect internal state.

## 14. How Frontend and Backend Communicate
`frontend/app.js` uses relative same-origin paths (`/health`, `/generate-brief?mode=...`, `/last-briefs`) with zero hardcoded `localhost` ports and zero external CDNs. All text returned by the backend is inserted using `.textContent` (never `.innerHTML`) to prevent XSS.

## 15. How Asynchronous Execution Works
`generate_brief`, `generate_mission_with_mode`, and `enhance_mission_brief` are `async def` functions. When calling Gemini, `async with asyncio.timeout(total_budget):` wraps `httpx.AsyncClient.stream(...)`. If Gemini stalls during DNS/connect, header wait, or body streaming, Python cancels the coroutine cleanly at `min(config.timeout_seconds, 8.5)` seconds—staying inside the frontend's 10-second `AbortController` timeout.

## 16. How Automated Tests Verify Functionality
The `tests/` folder contains **365 tests** across 9 files covering:
- `test_mission_generator.py` (rule-based generation, all 25 combos, Desert L3 phrases, diversity, `ValueError` checks)
- `test_schemas.py` & `test_error_handling.py` (strict Pydantic validation, `HTTP 400` vs `422`, malformed JSON)
- `test_api.py` (all REST API contracts, error safety, OpenAPI accuracy)
- `test_history.py` & `test_history_api.py` (retention, eviction, newest-first order, concurrency, per-app isolation)
- `test_frontend.py` (HTML/CSS/JS serving, no `innerHTML`, path-traversal `404`)
- `test_llm_enhancer.py` & `test_hybrid_generation.py` (mocked async `httpx.MockTransport`, strict deadline cancellation, guardrails, fallback, headers)

## 17. How API Credentials Are Protected
`GEMINI_API_KEY` lives only in server environment variables (`app/config.py`), is sent only in the `x-goog-api-key` header (never in URLs), is never returned in API/error JSON or logs, and `.env*` files are blocked by `.gitignore`.

## 18. Important Engineering Decisions
- **Deterministic baseline first + optional GenAI:** Guarantees offline reliability and exact acceptance tests.
- **`mode="before"` + `extra="forbid"`:** Eliminates subtle Python/Pydantic coercion bugs (`True` -> `1`, `3.0` -> `3`, `"3"` -> `3`).
- **`RequestValidationError` -> `HTTP 400`:** Complies strictly with assessment rules while preserving `HTTP 500` for unexpected bugs.
- **No heavy frameworks:** Pure FastAPI + stdlib + vanilla HTML/CSS/JS keeps code clean, fast, and easy to explain.

## 19. Project Limitations
- In-memory `MissionHistory` resets when the server restarts and works per worker process.
- Template generation has finite combinations (`288` for `desert/3`; `1,152` for other valid pairs).
- Keyword/regex guardrails enforce structure and required phrases, not deep semantic verification of LLM prose.

## 20. Potential Future Improvements
- Add optional persistent storage (SQLite) for multi-session history.
- Add automated Playwright browser tests for full interactive JS verification.
- Add semantic evaluation checks on LLM outputs alongside deterministic guardrails.
