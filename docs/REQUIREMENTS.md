# StarNest — Requirements Specification

## 1. Project Background

StarNest is an independent hiring assessment project built for **AidenAI's AI/ML Freshers (0–1) Build Round**. It represents a mission-planning assistant for a fictional space exploration company that prepares planetary expedition briefs based on mission terrain (**environment**) and hazard rating (**difficulty**).

The project is scoped as a focused, time-boxed (~6 hours total effort) engineering exercise emphasizing correctness, clean modular architecture, predictable API behavior, automated testing, clear documentation, and honest AI usage disclosure.

## 2. Problem Statement

Mission planners at a space exploration company need a fast, consistent way to draft planetary expedition briefs tailored to specific planetary terrains and difficulty tiers (1 to 5). Manual drafting is repetitive and inconsistent, while unvalidated inputs or brittle external dependencies can cause mission-planning tools to fail unpredictably.

StarNest solves this by providing:
1. A deterministic-core mission brief generator that guarantees readable, varied, domain-relevant briefs containing required mission constraints.
2. A validated HTTP REST API (`POST /generate-brief`, `GET /last-briefs`) that enforces strict input rules with clear `HTTP 400` error responses and retains recent mission history in memory.
3. A lightweight, optional web interface for interactive mission planning.

## 3. Target Users

| User Persona | Need | Primary Interaction |
| :--- | :--- | :--- |
| **Fictional Mission Planner / Flight Director** | Quickly generate varied, terrain-appropriate mission briefs at difficulty levels 1–5 and review recent drafts | Web UI (`FR-07`) or REST API (`FR-02`, `FR-04`) |
| **Technical Assessor / Code Reviewer** | Verify exact functional requirements, error handling (`HTTP 400`), test coverage, code quality, and clear technical explanations | Automated test suite, `curl`/HTTP requests, README, docs, and demo |

## 4. Functional Requirements

### FR-01 — Mission Brief Generation (`MUST`)
- Implement a mission brief generation function accepting `environment` and `difficulty`.
- Generated descriptions must be relevant to the environment and difficulty, varied, readable, and suitable for fictional mission planning.
- **Exact Acceptance Criterion:** Given `environment = "desert"` and `difficulty = 3`, the returned description **must contain both**:
  - `"rescue the stranded rover"`
  - `"level 3 challenges"`

### FR-02 — REST API (`MUST`)
- Implement `POST /generate-brief` accepting a JSON payload with `environment` and `difficulty`.
- Example valid request:
  ```json
  {
    "environment": "ice field",
    "difficulty": 2
  }
  ```
- **Acceptance Criterion:** Returns `HTTP 200` with a JSON response containing a mission description relevant to the selected environment (`"ice field"`) and difficulty (`2`).

### FR-03 — Input Validation (`MUST`)
- Accept only predefined environments and integer difficulty levels between `1` and `5` (inclusive).
- Reject non-integer difficulties (e.g., floats, booleans, strings that are not valid integers, out-of-range integers like `0` or `6`) and unsupported environments.
- Example invalid request:
  ```json
  {
    "environment": "unknown",
    "difficulty": 6
  }
  ```
- **Acceptance Criterion:** Returns **`HTTP 400`** with a meaningful invalid-input error message. FastAPI's default `HTTP 422` validation status code **must not** be returned in violation of this requirement.

### FR-04 — Mission History (`SHOULD`)
- Store successful mission briefs using a simple in-memory data structure (e.g., `collections.deque(maxlen=5)`).
- Failed/invalid requests must **not** be added to history.
- Implement `GET /last-briefs` to retrieve up to the latest five generated mission descriptions.

### FR-05 — Empty Input Handling (`SHOULD`)
- Gracefully handle missing, whitespace-only, or empty inputs without crashing.
- Example empty request:
  ```json
  {
    "environment": "",
    "difficulty": ""
  }
  ```
- **Acceptance Criterion:** Returns **`HTTP 400`** with a user-friendly message indicating that both fields are required. The application must remain stable and never return an unhandled `HTTP 500`.

### FR-06 — Documentation (`COULD`)
- Provide a comprehensive `README.md` containing setup instructions, execution commands, example API requests and responses, and testing instructions.

### FR-07 — User Interface (`PROJECT ENHANCEMENT`)
- Provide a lightweight, responsive, space-themed web interface served cleanly or consuming the REST API, supporting:
  - Environment selection
  - Difficulty selection (1–5)
  - Generated mission brief display
  - Recent mission history display (up to 5 briefs)
- *Note:* Explicit project enhancement, not a mandatory assessment requirement.

## 5. Non-Functional Requirements

| ID | Category | Requirement |
| :--- | :--- | :--- |
| **NFR-01** | **Correctness & Determinism** | Mandatory acceptance criteria (`FR-01` through `FR-05`) must behave predictably and pass offline after dependency installation without external API flakiness. |
| **NFR-02** | **Reliability & Stability** | Malformed JSON, wrong types, empty strings, or null fields must return structured `HTTP 400` errors and never crash the server. |
| **NFR-03** | **Performance** | API endpoints should respond locally in under 50 ms for deterministic generation; history lookup must be $O(1)$ bounded memory (max 5 items). |
| **NFR-04** | **Maintainability** | Clear separation of concerns across validation schemas, generation service, history storage, and HTTP routes; linted with Ruff. |
| **NFR-05** | **Testability** | Unit and API integration tests runnable via `pytest` with coverage reporting via `pytest-cov`. |
| **NFR-06** | **Security Hygiene** | No hardcoded secrets or API keys, strict input allow-listing for environments, safe HTML rendering (no XSS when displaying mission text in UI). |
| **NFR-07** | **Simplicity** | Proportionate to a ~6-hour assessment; zero unnecessary enterprise frameworks or external databases. |

## 6. Scope Exclusions

The following items are explicitly **out of scope**:
- User authentication, authorization, or session management
- Persistent databases (SQLite, PostgreSQL, Redis, etc.) or ORMs
- Heavy frontend build toolchains or SPA frameworks (React, Next.js, Vue, Tailwind CLI)
- Mandatory dependence on external LLM APIs, cloud services, or paid quotas
- Downloading model weights or large external datasets
- Container orchestration, CI/CD pipelines, or microservice splitting

## 7. Proposed Enhancements (Engineering Decisions Beyond Mandatory Scope)

1. **Lightweight Space-Themed Web UI (`FR-07`):** Pure HTML, CSS, and vanilla JavaScript served via FastAPI static files or root route so assessors can test visually in addition to REST calls.
2. **Optional Hybrid LLM Polish (`C` Architecture Option — Deferred Decision):** Keeping the service boundary clean so an optional external LLM rewriter could be plugged in later via an environment variable, while always falling back to the verified deterministic generator. *(Not implemented in M00; mandatory features never depend on an LLM.)*

## 8. Assumptions and Unresolved Decisions

### Assumptions
- Because `collections.deque(maxlen=5)` is in-memory, mission history resets when the server restarts (expected under `FR-04`).
- Environment matching normalizes leading/trailing whitespace and casing (e.g., `"Desert"` or `" desert "` -> `"desert"`) while still rejecting empty strings and unknown values with `HTTP 400`.

### Finalized M00 Engineering Decisions (Resolving Initial Ambiguities)
1. **Supported Environments:** Canonical set of five environments — `"desert"`, `"ice field"`, `"volcanic terrain"`, `"rocky terrain"`, and `"alien forest"` (preserving the required `"desert"` and `"ice field"`).
2. **Difficulty Validation Rule:** Strict integer between `1` and `5` inclusive; explicitly rejects booleans (`true`/`false`), fractional numbers (`2.5`, `3.0` as float), non-numeric strings, out-of-range integers, and empty/null inputs with `HTTP 400`.
3. **API Response Contracts:**
   - `POST /generate-brief` returns a JSON object containing `environment`, `difficulty`, and `mission_brief`.
   - `GET /last-briefs` returns a JSON array containing up to five mission descriptions, ordered newest first.
4. **Generation Baseline & Extension Boundary:** Dynamic rule-based template engine as the reliable offline baseline (`Option A`), preserving an optional GenAI integration boundary (`Option C`) for later evaluation without external runtime dependencies.
5. **Git Author Identity:** Candidate configured repository-local `git config user.name` and `user.email`.
