# StarNest — Architecture Documentation

## 1. Explicit Assessment Requirements vs. Proposed Engineering Decisions

To keep the project transparent during assessment review, the design strictly separates **mandatory assessment requirements** from **proposed engineering choices**:

| Aspect | Explicit Assessment Requirement | Adopted Engineering Decision |
| :--- | :--- | :--- |
| **Core Generation** | Function taking `environment` and `difficulty` (`1`–`5`); `"desert"` + `3` must include `"rescue the stranded rover"` and `"level 3 challenges"` (`FR-01`) | Dynamic rule-based template engine (`Option A`) as the reliable offline baseline, preserving an optional GenAI integration boundary (`Option C`) for later evaluation |
| **REST Endpoints** | `POST /generate-brief` (`FR-02`) and `GET /last-briefs` (`FR-04`) | `POST /generate-brief` returns JSON object `{environment, difficulty, mission_brief}`; `GET /last-briefs` returns a JSON array of up to 5 mission descriptions, newest first |
| **Difficulty & Type Rules** | Integer difficulty levels between `1` and `5` (`FR-03`) | Strict integer check rejecting booleans (`true`/`false`), fractional numbers (`2.5`, `3.0`), unsupported types, and out-of-range values with `HTTP 400` |
| **Error Status Code** | Invalid or empty input must return `HTTP 400` (`FR-03`, `FR-05`) | Override FastAPI's default `HTTP 422` `RequestValidationError` handler to return structured `HTTP 400` JSON responses for all invalid/empty input scenarios |
| **History Storage** | Simple in-memory store for latest 5 successful briefs (`FR-04`) | `collections.deque(maxlen=5)` encapsulated in a small service module, returning newest-first entries |
| **Web Interface** | Proposed project enhancement (`FR-07`), not mandatory | Lightweight vanilla HTML/CSS/JS served statically by FastAPI (`frontend/`) |
| **Environment Catalog** | Must include `"desert"` (`FR-01`) and `"ice field"` (`FR-02`) | Canonical allow-list of five environments: `"desert"`, `"ice field"`, `"volcanic terrain"`, `"rocky terrain"`, and `"alien forest"` |

---

## 2. System Overview

StarNest is a single-process Python web application built with **FastAPI** and served by **Uvicorn**. It follows a simple three-layer structure appropriate for a 6-hour assessment:

1. **Presentation / HTTP Layer (`app/main.py`, `app/schemas.py`, `frontend/`):**
   - Exposes `POST /generate-brief` and `GET /last-briefs`.
   - Validates and normalizes incoming JSON payloads, enforces `HTTP 400` on validation errors, and optionally serves static frontend files (`FR-07`).
2. **Service Layer (`app/services/`):**
   - **Mission Generator:** Composes mission briefs from environment-specific scenarios, difficulty-calibrated hazards, operational objectives, and planetary conditions.
   - **Mission History Store:** Maintains the most recent 5 successful mission records in an in-memory bounded queue.
3. **Configuration & Domain Data (`app/`):**
   - Holds the canonical allow-list of planetary environments, difficulty descriptors (`1`–`5`), and required mission constraints.

---

## 3. Component Responsibilities

- **`app/schemas.py` (Implemented M02):** Defines `MissionBriefRequest`, `MissionBriefResponse`, `ValidationErrorDetail`, and `ErrorResponse`. Uses `ConfigDict(extra="forbid")` to reject unexpected extra fields as an explicit security/correctness decision, and `mode="before"` validators delegating directly to `validate_environment` and `validate_difficulty` so Pydantic cannot silently coerce `"3"`, `3.0`, or `bool` values.
- **`app/services/mission_catalog.py` (Implemented M01):** Stores immutable (`MappingProxyType`, frozen dataclasses, tuples) profiles for the five canonical environments, difficulty tiers `1`–`5`, and dynamic mission templates (`MISSION_TEMPLATES`).
- **`app/services/generator.py` (Implemented M01, Shared Validation M02):** Pure Python mission brief generator (`generate_mission_brief(environment, difficulty, *, rng=None)`) and shared validation helpers (`validate_environment`, `validate_difficulty`) ensuring identical validation behavior across service calls and FastAPI endpoints.
- **`app/services/history.py` (Implemented M04):** Thread-safe, process-local in-memory store (`MissionHistory`) backed by `collections.deque(maxlen=5)` and `threading.Lock`, exposing `add(mission_brief)` and `get_recent()` returning newest-first independent list snapshots (`FR-04`).
- **`app/config.py` (Implemented M06.1):** Server-side `GenAIConfig` loader (`STARNEST_GENAI_ENABLED`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `STARNEST_GENAI_TIMEOUT_SECONDS`) disabled by default with strict model-ID and timeout validation.
- **`app/services/llm_enhancer.py` (Implemented M06.1):** Optional Gemini Developer API `generateContent` REST client using `httpx` with `x-goog-api-key` header auth, prompt engineering, output guardrails, and genuine wall-clock deadline.
- **`app/services/mission_orchestrator.py` (Implemented M06.1):** Generates the verified baseline brief first, invokes Gemini only when `mode="genai"` and configured, and falls back automatically to the baseline on any provider or guardrail failure.
- **`app/main.py` (Implemented M02–M06.1):** `create_app()` initializes FastAPI metadata, instantiates an isolated `MissionHistory`, handles `HTTP 400` validation errors, customizes OpenAPI (`HTTP 400`, `?mode` parameter, `X-StarNest-Generation-Mode` header), exposes `/health`, `POST /generate-brief`, `GET /last-briefs`, and serves `frontend/` via `GET /` and `/static`.
- **`frontend/` (Implemented M05):**
  - `frontend/index.html`: Accessible semantic structure (`STARNEST — Planetary Mission Control`, `"Plan your next expedition."`), environment/difficulty radio-card controls, mission brief output card, and history panel.
  - `frontend/styles.css`: Offline deep-navy/space-black CSS theme with subtle blue/violet accents, CSS starfield/orbit visuals, visible `:focus-visible` outlines, and responsive breakpoints (`900px`, `560px`).
  - `frontend/app.js`: Same-origin `fetch()` integration (`/health`, `/generate-brief`, `/last-briefs`) with `AbortController` 10s timeouts, integer conversion (`Number.parseInt(..., 10)`), duplicate-submission prevention, `textContent`-only DOM rendering (zero `innerHTML`), clipboard copy fallback, and non-destructive error handling.

---

## 4. Core Request & Data Flows

### 4.1 Frontend-to-Backend Request Flow
1. On `DOMContentLoaded`, `frontend/app.js` checks `GET /health` (`Backend Online` only if `200` and `status === "ok"`) and loads initial history via `GET /last-briefs`.
2. User selects a planetary environment and difficulty (`1`–`5`) and submits `#mission-form`.
3. `app.js` guards against duplicate submissions (`isSubmitting`), validates missing selections cleanly, converts difficulty via `Number.parseInt(rawDifficulty, 10)`, disables the button (`"Generating Brief..."`), and sends a relative same-origin `POST /generate-brief` JSON request with a 10-second `AbortController` timeout.
4. On `HTTP 200`, `app.js` validates the payload shape, renders `environment`, `difficulty`, and `mission_brief` exclusively via `textContent` (preventing HTML injection), and refreshes the recent history panel via `GET /last-briefs`.
5. On `HTTP 400`, `HTTP 500`, timeout, or network failure, `app.js` shows a user-friendly alert while preserving any previously displayed valid mission brief and restoring button state in `finally`.

### 4.2 Validation Flow (Preventing FastAPI's Default `HTTP 422`)
FastAPI normally returns `HTTP 422 Unprocessable Entity` when Pydantic request validation fails (for example, when `"difficulty": ""` or `"difficulty": 6` fails type/range validation). Because **FR-03** and **FR-05** explicitly require **`HTTP 400`**:

1. Incoming request body reaches FastAPI.
2. **Malformed JSON or Schema Type/Constraint Error:** FastAPI raises `RequestValidationError`.
3. A registered `@app.exception_handler(RequestValidationError)` intercepts the error before FastAPI emits `422`.
4. The handler inspects the failure:
   - If both `environment` and `difficulty` are empty/missing (matching `FR-05`), it returns `HTTP 400` with a clear message stating that both `environment` and `difficulty` are required.
   - Otherwise (unknown environment, non-integer difficulty, boolean passed as int, out-of-range difficulty like `6`, etc.), it returns `HTTP 400` listing the valid expectations (predefined environments and integer difficulty `1`–`5`).
5. **Pre-validation & strict type rules:** `environment` strings are trimmed and lowercased before checking against the five allowed environments (`"desert"`, `"ice field"`, `"volcanic terrain"`, `"rocky terrain"`, `"alien forest"`). For `difficulty`, strict integer validation explicitly rejects booleans (`True`/`False`, since `isinstance(True, int)` is `True` in Python), fractional numbers (`float` values like `2.5` or `3.0`), empty strings, and out-of-range integers outside `1`–`5`—all returning `HTTP 400`.

### 4.3 Mission Generation Flow
1. Validated `(environment, difficulty)` pair is passed to `generate_mission_brief(environment, difficulty)`.
2. The generator looks up the environment's domain profile across the five supported terrains (`desert`, `ice field`, `volcanic terrain`, `rocky terrain`, `alien forest`).
3. For the required deterministic rule (`"desert"` + `3`), the generator guarantees `"rescue the stranded rover"` and `"level 3 challenges"` appear naturally in the brief every time.
4. Varied phrasing templates (openers, tactical conditions, extraction protocols, and difficulty-scaled `"level {difficulty} challenges"` markers) combine to produce readable, non-monotonous mission briefs.
5. `POST /generate-brief` returns a JSON object containing `environment`, `difficulty`, and `mission_brief`.
6. The service interface stays cleanly decoupled so an optional GenAI/LLM enhancement boundary (`Option C`) can be evaluated later without modifying API validation or breaking offline reliability.

### 4.4 Mission History Lifecycle & Architectural Rationale
1. **Isolated Per-App Initialization:** Each `create_app()` call constructs its own `MissionHistory()` instance (no module-level global mutable history shared across independent app instances).
2. **Why `collections.deque(maxlen=5)`:** Provides $O(1)$ append with automatic eviction of the oldest item once capacity `5` is exceeded, avoiding manual list slicing or external database/Redis infrastructure.
3. **Success-Only Recording:** `POST /generate-brief` constructs and validates `MissionBriefResponse` first, then calls `history.add(response.mission_brief)`. Invalid (`HTTP 400`) requests and failed generations (`HTTP 500`) never enter history; repeated identical valid mission descriptions are preserved as distinct entries.
4. **Newest-First Snapshots & Thread Safety:** `get_recent()` acquires `threading.Lock` and returns `list(reversed(self._items))`, guaranteeing newest-first ordering, safe concurrent access across threaded requests, and an independent list copy so caller mutation cannot affect internal state.
5. **Process-Local Limitation:** History is in-memory within a single Python worker process (intended for local single-worker assessment runs). It does not persist across server restarts and is not shared across multiple worker processes.

### 4.5 Error Handling Summary
- **Structured HTTP 400 Contract (`ErrorResponse`):**
  ```json
  {
    "error": "INVALID_INPUT",
    "message": "Please provide a supported environment and an integer difficulty between 1 and 5.",
    "details": [
      {"field": "environment", "message": "..."},
      {"field": "difficulty", "message": "..."}
    ]
  }
  ```
- **Why Strict `mode="before"` Validation Is Necessary:** By default, Pydantic coerces `"3"` or `3.0` to `3` and treats `bool` as `int`. Running `validate_difficulty` in `mode="before"` preserves strict JSON integer semantics (`1`–`5`) and guarantees parity with `generate_mission_brief`.
- **Safe Error Hygiene:** `validate_environment` avoids reflecting arbitrary user input strings into `ErrorResponse` payloads so oversized or malformed input strings cannot bloat or pollute HTTP 400 responses.
- **OpenAPI Accuracy (`_configure_openapi`):** Strips FastAPI's auto-injected `422` response entries from the generated OpenAPI document so `/docs` and `/openapi.json` accurately reflect runtime `HTTP 400` validation behavior.

---

## 5. Folder Structure

```text
StarNest/
├── app/
│   ├── __init__.py
│   ├── config.py                  # (Implemented M06.1) Server-side GenAI config & strict validation
│   ├── main.py                    # (Implemented M02–M06.1) FastAPI app, ?mode, headers, HTTP 400, / & /static
│   ├── schemas.py                 # (Implemented M02–M03) Pydantic models, OpenAPI examples, & strict validators
│   └── services/
│       ├── __init__.py
│       ├── mission_catalog.py     # (Implemented M01) Immutable environments, difficulties, templates
│       ├── generator.py           # (Implemented M01) Mission brief generation engine & validators
│       ├── history.py             # (Implemented M04) Thread-safe deque(maxlen=5) MissionHistory store
│       ├── llm_enhancer.py        # (Implemented M06.1) Gemini REST client, prompt, & output guardrails
│       └── mission_orchestrator.py # (Implemented M06.1) Hybrid standard/genai/fallback orchestrator
├── frontend/                      # (Implemented M05–M06.1) Offline HTML/CSS/JS Mission Control UI
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── tests/
│   ├── test_api.py                # (Implemented M03) REST API acceptance & OpenAPI tests
│   ├── test_frontend.py           # (Implemented M05) Same-origin serving, mode & static security tests
│   ├── test_history.py            # (Implemented M04) MissionHistory unit tests
│   ├── test_history_api.py        # (Implemented M04) GET /last-briefs integration tests
│   ├── test_hybrid_generation.py  # (Implemented M06.1) Hybrid orchestration, fallback & header tests
│   ├── test_llm_enhancer.py       # (Implemented M06.1) Config, prompt, guardrails & MockTransport tests
│   ├── test_mission_generator.py  # (Implemented M01) 116 pytest unit tests
│   ├── test_schemas.py            # (Implemented M02) 69 Pydantic schema unit tests
│   └── test_error_handling.py     # (Implemented M02) 29 FastAPI HTTP 400 & health tests
├── docs/
│   ├── REQUIREMENTS.md
│   ├── REQUIREMENTS_TRACEABILITY_MATRIX.md
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT_LOG.md
│   └── AI_USAGE_LOG.md
├── .gitignore
├── README.md
└── pyproject.toml
```

---

## 6. Mission Generation Architecture Evaluation

Because the assessment categorizes StarNest as "AI-powered" while mandating deterministic acceptance criteria (`FR-01` exact substrings) and reliable offline testing, three generation architectures were evaluated:

| Criterion | Option A: Dynamic Rule-Based Templates | Option B: LLM-Only Generation | Option C: Hybrid (Deterministic Core + Optional LLM Polish) |
| :--- | :--- | :--- | :--- |
| **Requirement coverage** | **High** — Guarantees exact substrings (`"rescue the stranded rover"`, `"level 3 challenges"`) and valid `1`–`5` framing every time. | **Medium/Risky** — LLMs can paraphrase away exact required phrases unless heavily constrained or post-checked. | **High** — Deterministic core guarantees all required facts and fallback; optional LLM only enriches phrasing if enabled. |
| **Generation diversity** | **Medium-High** — Combinatorial slots (mission objectives, terrain hazards, comms/weather conditions, tactical notes) create dozens of varied briefs per input. | **Very High** — Unconstrained natural-language variety. | **Very High** when LLM is enabled; **Medium-High** in deterministic fallback mode. |
| **Predictable acceptance-test behavior** | **Excellent** — 100% reproducible assertions with zero flakiness. | **Poor** — Non-deterministic outputs break exact substring assertions intermittently. | **Excellent** — Tests target the deterministic core directly (or mock the optional LLM), ensuring 100% pass reliability. |
| **Setup complexity** | **Very Low** — Zero API keys, zero extra SDKs, works immediately after `pip install`. | **High** — Requires API keys, billing/quota, provider SDKs, prompt engineering, and retry logic. | **Low-Medium** — Core works out-of-the-box; optional LLM activated only when an explicit API key/flag is configured. |
| **External API costs** | **\$0** | **Ongoing** — Requires paid or rate-limited API tokens on every request/test. | **\$0 default** — Optional cost only if user explicitly opts into LLM mode. |
| **Offline operation** | **100% Offline** | **Fails Offline** (unless local weights are downloaded, violating simplicity/footprint). | **100% Offline** in default mode; graceful fallback if offline or API fails. |
| **Testing reliability** | **100% Reliable** | **Flaky / Slow** — Network latency, rate limits, and stochastic outputs. | **100% Reliable** — Core tests run offline; optional adapter tested with mocks. |
| **GenAI relevance** | **Low-Medium** — Classic structured NLG (Natural Language Generation) rather than neural GenAI, though cleanly framed as a deterministic NLG engine. | **High** — Directly uses an LLM, but at the cost of reliability and testability. | **High** — Demonstrates principled AI engineering: deterministic guardrails + structured prompting + graceful fallback without fragile API coupling. |
| **Explainability during demo** | **Excellent** — Easy to walk through in 1–2 minutes line-by-line during the recorded code walkthrough. | **Medium** — Much of the "logic" lives inside an opaque prompt and external API call. | **Very Good** — Easy to explain the deterministic baseline first, then show the clean extension boundary. |

### Finalized Architecture Decision (Adopted in M00 Closure)

- **Adopted Baseline (`M01`–`M03`): Option A (Dynamic Rule-Based Template Engine)** with a clean, isolated service boundary preserving **Option C (Optional GenAI/LLM Enhancement)** for later evaluation.
- **Why this fits a 6-hour assessment best:**
  1. **Zero external failure modes:** Mandatory features (`FR-01` through `FR-05`) run 100% offline with zero API keys, zero external latency, and zero risk of failing an automated grading script due to rate limits or missing credentials.
  2. **Guaranteed acceptance compliance:** Exact substrings (`"rescue the stranded rover"`, `"level 3 challenges"`) are structurally enforced rather than hoped for from a stochastic model.
  3. **Clean GenAI story without over-engineering:** During the demo, we can honestly explain why deterministic NLG with combinatorial variation was chosen as the reliable core, and how the isolated `services/generator.py` boundary allows plugging in an optional LLM enhancement (`Option C`) later without changing API routes, validation, or tests.
  4. **Clear 1–2 minute code walkthrough:** Every line of mission generation logic lives in-repo and is easy for a junior engineer to explain clearly on camera.

*(Per M00 rules, no LLM SDK or external model is installed or integrated during M00.)*
