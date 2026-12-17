# StarNest — Architecture Documentation

## 1. Explicit Assessment Requirements vs. Adopted Engineering Decisions

To keep the project transparent during assessment review, StarNest strictly separates **mandatory assessment requirements** from **proposed engineering choices**:

| Aspect | Explicit Assessment Requirement | Adopted Engineering Decision |
| :--- | :--- | :--- |
| **Core Generation** | Function taking `environment` and `difficulty` (`1`–`5`); `"desert"` + `3` must include `"rescue the stranded rover"` and `"level 3 challenges"` (`FR-01`) | Dynamic rule-based template engine (`generate_mission_brief`) with deterministic constraint enforcement and randomized phrasing variation (deterministic when seeded) |
| **Optional GenAI Enhancement** | Not mandated by functional requirements (assessment portal categorizes under AI/ML & GenAI) | Optional server-side Gemini Developer API polish (`?mode=genai`) with output guardrails and automatic fallback (`M06.1`–`M06.2`) |
| **REST Endpoints** | `POST /generate-brief` (`FR-02`) and `GET /last-briefs` (`FR-04`) | `POST /generate-brief` returns JSON `{environment, difficulty, mission_brief}` + `X-StarNest-Generation-Mode` header; `GET /last-briefs` returns a JSON array of up to 5 strings, newest first |
| **Difficulty & Type Rules** | Integer difficulty levels between `1` and `5` (`FR-03`) | Strict integer check rejecting booleans (`true`/`false`), fractional numbers (`2.5`, `3.0`), numeric strings (`"3"`), and out-of-range values with `HTTP 400` |
| **Error Status Code** | Invalid or empty input must return `HTTP 400` (`FR-03`, `FR-05`) | Custom `@application.exception_handler(RequestValidationError)` overriding FastAPI's default `HTTP 422` to return structured `ErrorResponse` JSON with `HTTP 400` |
| **History Storage** | Simple in-memory store for latest 5 successful briefs (`FR-04`) | `MissionHistory` wrapping `collections.deque(maxlen=5)` and `threading.Lock`, returning newest-first list snapshots |
| **Web Interface** | Proposed project enhancement (`FR-07`), not mandatory | Pure HTML/CSS/vanilla JS served on the same origin by FastAPI (`GET /` and `/static`) |
| **Environment Catalog** | Must include `"desert"` (`FR-01`) and `"ice field"` (`FR-02`) | Canonical allow-list of five environments: `"desert"`, `"ice field"`, `"volcanic terrain"`, `"rocky terrain"`, and `"alien forest"` |

---

## 2. System Architecture & End-to-End Flow

```mermaid
flowchart TD
    A["User Input / Frontend UI (frontend/index.html, styles.css, app.js)"] -->|"POST /generate-brief?mode=standard or genai"| B["FastAPI App (app/main.py)"]
    B -->|"RequestValidationError -> HTTP 400"| C["ErrorResponse JSON (History untouched)"]
    B -->|"MissionBriefRequest (mode='before' strict validation)"| D["Mission Orchestrator (app/services/mission_orchestrator.py)"]
    D -->|"1. Generate rule-based baseline once"| E["Rule-Based Baseline (app/services/generator.py + mission_catalog.py)"]
    E -->|"mode='standard'"| I["Final MissionBriefResponse"]
    E -->|"mode='genai'"| R{"GenAIConfig.is_ready?"}
    R -->|"No -> mode='fallback'"| REUSE["Reuse Original Baseline Brief"]
    R -->|"Yes"| F["Async Gemini Client (app/services/llm_enhancer.py)"]
    F -->|"HTTPS POST + x-goog-api-key inside asyncio.timeout"| G["Gemini Developer API"]
    G -->|"Timeout / HTTP Error / Blocked / MAX_TOKENS"| REUSE
    G -->|"Candidate text"| H["Output Guardrails (validate_enhanced_brief)"]
    H -->|"Pass -> mode='genai'"| I
    H -->|"Fail -> mode='fallback'"| REUSE
    REUSE --> I
    I -->|"2. history.add(response.mission_brief)"| J["MissionHistory deque(maxlen=5) + threading.Lock"]
    I -->|"3. HTTP 200 + X-StarNest-Generation-Mode"| A
    A -->|"GET /last-briefs -> newest-first JSON array"| B
```

### Sequence Diagram (Mission Generation Request)

```mermaid
sequenceDiagram
    actor User
    participant UI as "Frontend (app.js)"
    participant API as "FastAPI (app/main.py)"
    participant Val as "Pydantic (schemas.py)"
    participant Orch as "Orchestrator (mission_orchestrator.py)"
    participant Gen as "Rule Engine (generator.py)"
    participant LLM as "Gemini Enhancer (llm_enhancer.py)"
    participant Hist as "MissionHistory (history.py)"

    User->>UI: Select environment, difficulty (1-5), mode & click Generate
    UI->>API: POST /generate-brief?mode=standard or genai
    API->>Val: Parse & validate MissionBriefRequest
    alt Invalid JSON, empty fields, bool, float, or bad mode
        Val-->>API: RequestValidationError
        API-->>UI: HTTP 400 ErrorResponse (history untouched)
    else Valid Request
        API->>Orch: await generate_mission_with_mode(env, diff, mode)
        Orch->>Gen: generate_mission_brief(env, diff) once
        Gen-->>Orch: Original baseline_brief
        opt mode == "genai" and GenAIConfig.is_ready
            Orch->>LLM: await enhance_mission_brief(...) under asyncio.timeout
            alt Provider succeeds & validate_enhanced_brief passes
                LLM-->>Orch: enhanced_brief (mode="genai")
            else ProviderEnhancementError (timeout / HTTP error / blocked / guardrail fail)
                LLM-->>Orch: Reuse original baseline_brief (mode="fallback")
            end
        end
        Orch-->>API: MissionGenerationResult
        API->>Hist: history.add(result.mission_brief)
        API-->>UI: HTTP 200 {environment, difficulty, mission_brief} + X-StarNest-Generation-Mode
        UI->>API: GET /last-briefs
        API->>Hist: history.get_recent()
        Hist-->>API: Snapshot list (max 5, newest first)
        API-->>UI: HTTP 200 [...]
    end
```

---

## 3. Module Responsibilities

| Module | Responsibility |
| :--- | :--- |
| [app/main.py](file:///c:/StarNest/app/main.py) | `create_app()` factory creating isolated `MissionHistory`, registering custom `HTTP 400` `RequestValidationError` handler, stripping `422` from OpenAPI (`_configure_openapi`), exposing `/health`, `POST /generate-brief`, `GET /last-briefs`, `GET /`, and `/static`. |
| [app/schemas.py](file:///c:/StarNest/app/schemas.py) | `MissionBriefRequest` (`extra="forbid"`, `mode="before"` strict validators), `MissionBriefResponse`, `ValidationErrorDetail`, and `ErrorResponse`. |
| [app/config.py](file:///c:/StarNest/app/config.py) | Server-side `GenAIConfig` loader (`load_genai_config`) disabled by default; validates boolean flag, non-empty key, model regex (`^[a-zA-Z0-9._-]+$`), and finite timeout in `(0, 10]`. |
| [app/services/mission_catalog.py](file:///c:/StarNest/app/services/mission_catalog.py) | Immutable (`MappingProxyType`, frozen `@dataclass`, `tuple`) catalog of the 5 environments, 5 difficulty profiles, and 4 dynamic sentence templates. |
| [app/services/generator.py](file:///c:/StarNest/app/services/generator.py) | `generate_mission_brief(environment, difficulty, *, rng=None)` plus shared `validate_environment` and `validate_difficulty` helpers. Enforces `"rescue the stranded rover"` and `"level 3 challenges"` for `("desert", 3)`. |
| [app/services/mission_orchestrator.py](file:///c:/StarNest/app/services/mission_orchestrator.py) | Coordinates baseline generation, optional Gemini enhancement, and automatic fallback into `MissionGenerationResult`. |
| [app/services/llm_enhancer.py](file:///c:/StarNest/app/services/llm_enhancer.py) | Builds editing prompts (`build_enhancement_prompt`), executes bounded `httpx.AsyncClient.stream` requests inside `asyncio.timeout`, strips `thought` parts, rejects `MAX_TOKENS`, and runs `validate_enhanced_brief` guardrails. |
| [app/services/history.py](file:///c:/StarNest/app/services/history.py) | `MissionHistory` wrapping `collections.deque(maxlen=5)` and `threading.Lock`, providing `add()` and newest-first snapshot `get_recent()`. |
| [frontend/index.html](file:///c:/StarNest/frontend/index.html) | Accessible semantic dashboard (`STARNEST — Planetary Mission Control`, `"Plan your next expedition."`), inline SVG terrain icons, difficulty/mode controls, result card, and history panel. |
| [frontend/styles.css](file:///c:/StarNest/frontend/styles.css) | Offline deep-navy/space-black CSS theme, responsive grid breakpoints (`960px`, `560px`), visible `:focus-visible` indicators, and `prefers-reduced-motion` support. |
| [frontend/app.js](file:///c:/StarNest/frontend/app.js) | Same-origin `fetch()` calls with 10s `AbortController` timeouts, `Number.parseInt` integer conversion, duplicate-submit guard, `textContent`-only rendering, and clipboard fallback. |

---

## 4. Key Architectural Decisions & Rationale

1. **Why FastAPI was selected:** FastAPI combines clean Python type annotations, automatic OpenAPI/Swagger generation (`/docs`, `/openapi.json`), native `async def` support for non-blocking Gemini calls, and first-class Pydantic integration without heavyweight boilerplate.
2. **Why Pydantic `mode="before"` validation is necessary:** By default, Pydantic coerces `"3"`, `3.0`, and `True` (`bool` is a subclass of `int` in Python) into integer `3` or `1`. Running `validate_difficulty` in `mode="before"` enforces strict JSON integer semantics (`1`–`5`) and shares one source of truth with `generate_mission_brief`. `ConfigDict(extra="forbid")` rejects unexpected client keys cleanly.
3. **Why FastAPI's default `HTTP 422` was overridden:** Official requirements `FR-03` and `FR-05` mandate `HTTP 400`. Intercepting `RequestValidationError` converts schema and JSON decode errors into `HTTP 400` `ErrorResponse` JSON without masking `HTTP 500` server bugs, while `_configure_openapi` removes auto-generated `422` entries so Swagger matches runtime behavior.
4. **Why the rule-based baseline is generated first & why hybrid architecture was selected:** Generating `generate_mission_brief` once first enables offline operation after dependency installation (`$0` default cost) and deterministic `FR-01` acceptance-phrase compliance even when external APIs are disabled, down, or rate-limited, while `?mode=genai` demonstrates principled GenAI engineering with guardrails and automatic reuse of the original baseline on `ProviderEnhancementError` (without hiding unexpected internal bugs).
5. **Why `gemini-3.1-flash-lite` was selected:** Candidate discovered accessible models using their Gemini Developer API key and selected `gemini-3.1-flash-lite` as a lightweight, fast text generation model appropriate for short mission-brief editing under tight latency budgets.
6. **Why asynchronous HTTPX (`httpx.AsyncClient`) + `asyncio.timeout` is used:** Synchronous streaming checks only bound time between chunks and can block during connection or response-header waits. Wrapping `httpx.AsyncClient.stream(...)` inside `asyncio.timeout(min(timeout_seconds, 8.5))` enforces a strict total wall-clock deadline across connect, headers, and body without blocking FastAPI's event loop or leaking background threads.
7. **How output guardrails work & why keyword checks have limitations:** `validate_enhanced_brief` verifies length (`80`–`900`), canonical environment, exact `"level N challenges"`, `"rescue the stranded rover"` (for `desert` + `3`), and absence of markup/placeholders/refusals/conflicting levels. However, keyword and regex checks **cannot guarantee full semantic accuracy or eliminate subtle hallucinations**; questionable outputs are safely discarded in favor of the baseline.
8. **Why `deque(maxlen=5)` and `threading.Lock` were selected & why history resets on restart:** `collections.deque(maxlen=5)` automatically evicts the oldest entry in $O(1)$ time with bounded memory. `threading.Lock` protects atomic writes and newest-first list snapshots (`list(reversed(self._items))`) across concurrent requests. Each `create_app()` call instantiates its own `MissionHistory` in process-local memory (zero database/Redis setup), so history resets on server restart as expected for a single-worker assessment demo.
9. **Why unnecessary frameworks were avoided:** No LangChain, RAG, vector databases, React/Node build toolchains, authentication, or ORMs were added because none are needed for a ~6-hour assessment, keeping every file readable, fast (`365` tests in `~3s`), and easy to walk through in 1–2 minutes.
