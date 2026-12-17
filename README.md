# StarNest — AI-Powered Space Mission Brief Generator

StarNest is a lightweight planetary mission planning service and Mission Control web dashboard built for a fictional space exploration company. Given a supported **planetary environment** and an integer **difficulty level (1–5)**, StarNest generates varied, readable expedition briefs and retains the latest five successful mission descriptions in memory.

> **Offline Guarantee:** All mandatory functionality (`generate_mission_brief`, `POST /generate-brief`, strict `HTTP 400` input validation, `GET /last-briefs`, and the Mission Control UI) works **100% offline with zero API keys or external services required**. Optional **Gemini Developer API** enhancement (`?mode=genai`, verified with `gemini-3.1-flash-lite`) is disabled by default and automatically falls back to the verified deterministic brief on any failure.

---

## Problem Statement & Solution Overview

### Problem Statement
Mission planners need a fast, dependable way to draft planetary expedition briefs tailored to terrain hazards and difficulty tiers (`1`–`5`). Purely manual drafting is repetitive, while purely LLM-driven tools risk failing strict phrase constraints, breaking offline setups, leaking API keys, or returning unpredictable errors when external APIs fail.

### Solution Overview
StarNest uses a **hybrid architecture with a deterministic core**:
1. **Validated Rule-Based Engine (`standard` mode, default):** Guarantees domain-relevant, varied mission briefs and mandatory phrases (including `"rescue the stranded rover"` and `"level 3 challenges"` for `desert` + `3`) with zero external dependencies.
2. **Strict API Contract & Error Handling:** Uses Pydantic `mode="before"` validation and a custom FastAPI `RequestValidationError` handler to return structured **`HTTP 400`** errors (never `HTTP 422`) for invalid, empty, boolean, float, or malformed payloads.
3. **Optional Gemini Enhancement (`?mode=genai`):** Sends a bounded, asynchronous request (`httpx.AsyncClient` inside `asyncio.timeout`) to polish phrasing, validates output against strict guardrails, and falls back seamlessly to the rule-based brief if disabled, unconfigured, slow, or non-compliant.
4. **Bounded Mission History (`GET /last-briefs`):** Stores up to the five latest successful briefs newest-first using a thread-safe `collections.deque(maxlen=5)`.

---

## Key Features

- **5 Planetary Environments:** `desert`, `ice field`, `volcanic terrain`, `rocky terrain`, and `alien forest` (trimmed and case-normalized).
- **Strict Difficulty Levels (1–5):** Accepts only integers `1`–`5`; explicitly rejects booleans (`true`/`false`), floats (`3.0`, `2.5`), numeric strings (`"3"`), and extra fields with `HTTP 400`.
- **Mandatory Acceptance Compliance:** `desert` + `3` guarantees `"rescue the stranded rover"` and `"level 3 challenges"` in both standard and GenAI-enhanced outputs.
- **Hybrid GenAI Mode & Automatic Fallback:** Optional server-side Gemini Developer API polish via `?mode=genai`, reporting actual execution mode (`standard`, `genai`, or `fallback`) via `X-StarNest-Generation-Mode`.
- **Thread-Safe Mission History:** `GET /last-briefs` returns a JSON array of up to 5 mission descriptions, newest first; invalid or failed requests never enter history.
- **Responsive Space-Themed UI:** Offline pure HTML/CSS/vanilla JS console served on the same origin (`GET /`) with `textContent`-safe DOM rendering, inline SVG terrain icons, copy-to-clipboard support, and Standard/GenAI mode selection.

---

## Application Screenshots

*(Captured at desktop, tablet, and mobile viewports against the running FastAPI server; the `Generation Mode` Standard/GenAI selector added in M06.1 integrates directly into the Mission Configuration card shown below.)*

| Initial Empty Console (`1280x800`) | Populated History (`1280x800`) |
| :---: | :---: |
| ![StarNest Initial Dashboard](docs/screenshots/initial_dashboard_1280x800.png) | ![StarNest Populated Dashboard](docs/screenshots/desktop_1280x800.png) |

| Tablet Layout (`768x1024`) | Mobile Layout (`480x844`) |
| :---: | :---: |
| ![StarNest Tablet Layout](docs/screenshots/tablet_768x1024.png) | ![StarNest Mobile Layout](docs/screenshots/mobile_480x844.png) |

---

## System & Hybrid GenAI Architecture

```mermaid
flowchart LR
    UI["Frontend UI (frontend/)"] -->|"POST /generate-brief?mode=standard|genai"| API["FastAPI App (app/main.py)"]
    API -->|"Validate JSON & query mode"| VAL["Pydantic Schemas (app/schemas.py)"]
    VAL -->|"Invalid -> HTTP 400"| ERR["ErrorResponse (JSON)"]
    VAL -->|"Valid"| ORCH["Mission Orchestrator (mission_orchestrator.py)"]
    ORCH -->|"Always generate first"| GEN["Rule-Based Generator (generator.py + mission_catalog.py)"]
    ORCH -->|"If mode=genai & ready"| GEM["Async Gemini Client (llm_enhancer.py)"]
    GEM -->|"Pass validate_enhanced_brief"| FINAL["Final Mission Brief"]
    GEM -->|"Disabled / Error / Timeout / Guardrail Fail"| GEN
    GEN --> FINAL
    FINAL -->|"Record on success"| HIST["MissionHistory deque(maxlen=5)"]
    FINAL -->|"HTTP 200 + X-StarNest-Generation-Mode"| UI
```

### How Hybrid GenAI Works
1. **Baseline First:** `generate_mission_brief(environment, difficulty)` always runs first in memory.
2. **Optional Async Polish:** Only when `?mode=genai` is requested **and** `STARNEST_GENAI_ENABLED=true`, `GEMINI_API_KEY`, and `GEMINI_MODEL` are configured on the server does StarNest call `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` via `httpx.AsyncClient` with `x-goog-api-key` header authentication.
3. **Bounded Deadline:** Requests execute inside `asyncio.timeout(min(timeout_seconds, 8.5))` with a `65,536`-byte cap and single attempt (no retries).
4. **Output Guardrails & Automatic Fallback:** `validate_enhanced_brief` verifies plain-text length (`80`–`900` chars), exact environment and `"level N challenges"` preservation, `"rescue the stranded rover"` for `desert` + `3`, and absence of HTML/markdown/placeholders/refusals. Any failure silently falls back to the verified baseline (`X-StarNest-Generation-Mode: fallback`).

For deep architectural details, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/GENAI_ARCHITECTURE.md](docs/GENAI_ARCHITECTURE.md).

---

## Technology Stack

- **Language & Runtime:** Python `3.14.6` (`requires-python >= 3.11`)
- **Web Framework & Validation:** FastAPI `0.168.1`, Pydantic `2.14.4`, Uvicorn `0.58.0`
- **HTTP Client (GenAI & API Testing):** HTTPX `0.29.0` *(engineering choice)*
- **Testing & Code Quality:** Pytest `9.2.0`, Pytest-cov `7.1.0`, Ruff `0.17.7`
- **Frontend:** HTML5, CSS3, vanilla JavaScript (zero Node.js build tools or external CDNs)
- **State:** Process-local in-memory `collections.deque(maxlen=5)` with `threading.Lock`

---

## Project Folder Structure

```text
StarNest/
├── app/
│   ├── __init__.py
│   ├── config.py                     # Server-side GenAI config loader & validation
│   ├── main.py                       # FastAPI factory, routes, HTTP 400 handler, static serving
│   ├── schemas.py                    # Pydantic request, response, & error models
│   └── services/
│       ├── __init__.py
│       ├── generator.py              # Core rule-based brief generator & shared validators
│       ├── history.py                # Thread-safe bounded MissionHistory (deque maxlen=5)
│       ├── llm_enhancer.py           # Async Gemini REST client, prompt builder, & guardrails
│       ├── mission_catalog.py        # Immutable environment, difficulty, & template catalog
│       └── mission_orchestrator.py   # Hybrid standard / genai / fallback orchestrator
├── frontend/
│   ├── index.html                    # Semantic Mission Control UI
│   ├── styles.css                    # Responsive space-themed CSS + SVG styling
│   └── app.js                        # Same-origin fetch integration & textContent rendering
├── tests/                            # 365 automated unit, schema, API, history, frontend & GenAI tests
├── docs/                             # Requirements, architecture, security, test & candidate guides
├── .env.example                      # Sanitized server-side GenAI env template
├── .gitignore
├── pyproject.toml
└── README.md
```

---

## Prerequisites & Installation

### Prerequisites
- Python `>= 3.11` (verified on Python `3.14.6` on Windows)
- `pip` and `git`

### Virtual Environment & Dependency Setup (Windows PowerShell)

```powershell
# 1. Create and activate project-local virtual environment
C:\Python314\python.exe -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install runtime and development dependencies from pyproject.toml
.\.venv\Scripts\python.exe -m pip install --group dev
```

---

## Running the Application

### Standard Mode (Default — Offline, No API Key Required)

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

- **Mission Control Web UI:** `http://127.0.0.1:8000/`
- **Swagger Interactive API Docs:** `http://127.0.0.1:8000/docs`
- **OpenAPI Specification:** `http://127.0.0.1:8000/openapi.json`
- **Health Endpoint:** `http://127.0.0.1:8000/health`

### Optional Gemini GenAI Configuration (Server-Side Only)

Copy `.env.example` as a reference and export variables in your PowerShell session before starting Uvicorn (never commit `.env` or share real keys):

```powershell
$env:STARNEST_GENAI_ENABLED = "true"
$env:GEMINI_API_KEY = "<your-gemini-developer-api-key>"
$env:GEMINI_MODEL = "gemini-3.1-flash-lite"
$env:STARNEST_GENAI_TIMEOUT_SECONDS = "5"

.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

If `STARNEST_GENAI_ENABLED` is `false` (default) or credentials are omitted, selecting **GenAI** or calling `?mode=genai` automatically returns the rule-based brief with `X-StarNest-Generation-Mode: fallback`.

---

## API Endpoint Documentation

- **Supported `environment` values:** `desert`, `ice field`, `volcanic terrain`, `rocky terrain`, `alien forest`
- **Valid `difficulty` values:** Strict integer `1`–`5`

### 1. `POST /generate-brief`

Optional query parameter: `?mode=standard` (default) or `?mode=genai`.
Response headers:
- `X-StarNest-Generation-Mode`: `standard` | `genai` | `fallback`
- `X-StarNest-Fallback-Reason`: present when mode is `fallback` (e.g., `genai_disabled`, `provider_timeout`, `guardrail_rejected`)

**Valid Request (`ice field`, difficulty `2`):**

```json
{
  "environment": "ice field",
  "difficulty": 2
}
```

**Success Response (`HTTP 200`):**

```json
{
  "environment": "ice field",
  "difficulty": 2,
  "mission_brief": "Deployment order — ice field zone: the expedition team will extract deep-core cryosphere samples under level 2 challenges (guarded expedition) driven by moderate sensor interference and localized terrain shifts..."
}
```

**PowerShell Examples (`Invoke-WebRequest` / `Invoke-RestMethod`):**

```powershell
# Standard Desert Level 3
Invoke-RestMethod -Uri "http://127.0.0.1:8000/generate-brief" -Method Post -ContentType "application/json" -Body '{"environment": "desert", "difficulty": 3}'

# Optional GenAI Ice Field Level 2 (inspecting response header)
$resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/generate-brief?mode=genai" -Method Post -ContentType "application/json" -Body '{"environment": "ice field", "difficulty": 2}'
$resp.Headers["X-StarNest-Generation-Mode"]
$resp.Content
```

**Invalid Input Request (`HTTP 400`, not `422`):**

```json
{
  "environment": "unknown",
  "difficulty": 6
}
```

```json
{
  "error": "INVALID_INPUT",
  "message": "Please provide a supported environment and an integer difficulty between 1 and 5.",
  "details": [
    {
      "field": "environment",
      "message": "Unsupported environment. Choose from: desert, ice field, volcanic terrain, rocky terrain, alien forest."
    },
    {
      "field": "difficulty",
      "message": "Difficulty must be an integer between 1 and 5."
    }
  ]
}
```

**Empty Input Request (`HTTP 400`):**

```json
{
  "environment": "",
  "difficulty": ""
}
```

```json
{
  "error": "INVALID_INPUT",
  "message": "Both environment and difficulty are required. Please provide a supported environment and an integer difficulty between 1 and 5.",
  "details": [
    {"field": "environment", "message": "Environment is required and cannot be empty."},
    {"field": "difficulty", "message": "Difficulty is required and must be an integer between 1 and 5."}
  ]
}
```

### 2. `GET /last-briefs`

Returns a JSON array of up to **5** mission description strings, ordered **newest first**.
- Returns `[]` when no missions have been generated yet.
- Invalid (`HTTP 400`) or failed (`HTTP 500`) requests never enter history.
- When a 6th valid brief is generated, the oldest entry is evicted in $O(1)$ time.

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/last-briefs" -Method Get
```

### 3. `GET /health`

Returns `{"status": "ok"}` (`HTTP 200`) to verify FastAPI server reachability.

---

## Automated Testing & Verified Results

```powershell
# Run full test suite with backend statement & branch coverage
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing -q

# Run Ruff linting and formatting checks
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .

# Verify dependency integrity
.\.venv\Scripts\python.exe -m pip check
```

- **Automated Test Results:** **`365 passed, 0 failed, 0 skipped`** (`1` documented non-blocking `StarletteDeprecationWarning` in `TestClient` only; zero runtime impact).
- **Backend Coverage:** **`99%`** combined statement and branch coverage across `app/` (`405` statements, `142` branches). *(Python coverage does not measure frontend JavaScript.)*
- **Lint & Format:** `ruff check .` (`All checks passed!`) and `ruff format --check .` (`29 files already formatted`).
- **Vulnerability Audit:** `pip-audit 2.10.1` run in an isolated temporary venv found **`No known vulnerabilities found`**.

---

## Security & Credential Handling

- **Server-Side Secrets Only:** `GEMINI_API_KEY` is read strictly from `os.environ` (`app/config.py`) and sent only in the `x-goog-api-key` header—never in URLs, frontend HTML/JS, logs, or API error payloads.
- **No Tracked Secrets:** Regex scan across all tracked repository files and full `git log -p --all` history confirmed `0` secret matches. `.env*` files are excluded by `.gitignore`.
- **XSS & Path-Traversal Prevention:** Frontend renders all API responses and errors using `textContent` (never `innerHTML`). Static serving is scoped strictly to `frontend/` (`404` for `/static/../pyproject.toml` and source/doc paths).

See [docs/SECURITY_REVIEW.md](docs/SECURITY_REVIEW.md) for the complete review.

---

## Known Limitations

- **Process-Local History:** In-memory `deque(maxlen=5)` is designed for a single-worker demo; history resets on server restart and is not shared across multiple worker processes.
- **Finite Rule-Based Combinations:** Template generation supports `288` variations for `("desert", 3)` and `1,152` for other valid pairs; repeated calls can eventually repeat phrasing.
- **Keyword/Structural Guardrails:** Guardrails enforce mandatory phrases, formatting, and non-conflicting difficulty/environment markers, but cannot guarantee complete semantic verification of LLM prose.
- **Manual Interactive Checks:** Automated Python/headless layout checks passed; candidate confirmation of post-hardening live checks and certain interactive browser controls is tracked in [docs/FINAL_TEST_REPORT.md](docs/FINAL_TEST_REPORT.md).

---

## AI Development Assistance Disclosure

Per assessment transparency guidelines:
- **ChatGPT** assisted with requirement breakdown, architecture evaluation, milestone prompt structuring, and report review guidance.
- **AntiGravity** assisted with environment verification, TDD test creation, Python/FastAPI and frontend implementation, security hardening, and documentation.
- **Gemini Developer API (`gemini-3.1-flash-lite`)** is an optional runtime application component (`?mode=genai`), completely distinct from development tooling.

Full details are recorded in [docs/AI_USAGE_LOG.md](docs/AI_USAGE_LOG.md).

---

## Project Documentation Index

- [Requirements Specification](docs/REQUIREMENTS.md)
- [Requirements Traceability Matrix](docs/REQUIREMENTS_TRACEABILITY_MATRIX.md)
- [Architecture Documentation](docs/ARCHITECTURE.md)
- [Hybrid GenAI Architecture](docs/GENAI_ARCHITECTURE.md)
- [Final Test Report](docs/FINAL_TEST_REPORT.md)
- [Security Review](docs/SECURITY_REVIEW.md)
- [Assessment Readiness](docs/ASSESSMENT_READINESS.md)
- [Candidate Project Guide](docs/CANDIDATE_PROJECT_GUIDE.md)
- [Technical Interview Preparation (30 Q&A)](docs/INTERVIEW_PREPARATION.md)
- [Demonstration Script](docs/DEMO_SCRIPT.md)
- [Development Log](docs/DEVELOPMENT_LOG.md)
- [AI Usage Log](docs/AI_USAGE_LOG.md)

---

## Future Enhancement Possibilities

- Persistent history storage (e.g., SQLite) across server restarts if multi-session history becomes a requirement.
- Automated Playwright end-to-end browser UI tests covering JavaScript click, clipboard, and network-error interactions.
- Semantic similarity or LLM-as-judge evaluation for GenAI-polished outputs alongside existing deterministic guardrails.
