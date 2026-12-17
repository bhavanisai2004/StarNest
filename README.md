# StarNest — AI-Powered Space Mission Brief Generator

StarNest is a lightweight planetary mission planning service and Mission Control web dashboard built for a fictional space exploration company. Given a supported **planetary environment** and an integer **difficulty level (1–5)**, StarNest generates varied, readable expedition briefs and retains the latest five successful mission descriptions in memory.

> **Offline Operation:** After initial dependency installation, all mandatory functionality (`generate_mission_brief`, `POST /generate-brief`, strict `HTTP 400` input validation, `GET /last-briefs`, and the Mission Control UI) operates offline with zero API keys or external services required. Optional **Gemini Developer API** enhancement (`?mode=genai`, verified with `gemini-3.1-flash-lite`) is disabled by default and automatically falls back to the originally generated rule-based baseline on expected provider or guardrail failures.

---

## Problem Statement & Solution Overview

### Problem Statement
Mission planners need a fast, dependable way to draft planetary expedition briefs tailored to terrain hazards and difficulty tiers (`1`–`5`). Purely manual drafting is repetitive, while purely LLM-driven tools risk failing strict phrase constraints, breaking offline setups, leaking API keys, or returning unpredictable errors when external APIs fail.

### Solution Overview
StarNest uses a **hybrid architecture with a rule-based core**:
1. **Validated Rule-Based Engine (`standard` mode, default):** Enforces domain-relevant mission briefs and mandatory phrases (including `"rescue the stranded rover"` and `"level 3 challenges"` for `desert` + `3`) with randomized template/pool variation (deterministic when seeded via `rng`) and zero external runtime dependencies.
2. **Strict API Contract & Error Handling:** Uses Pydantic `mode="before"` validation and a custom FastAPI `RequestValidationError` handler to return structured **`HTTP 400`** errors (never `HTTP 422`) for invalid, empty, boolean, float, or malformed payloads, while preserving `HTTP 500` for unexpected internal bugs.
3. **Optional Gemini Enhancement (`?mode=genai`):** Sends a bounded, asynchronous request (`httpx.AsyncClient` inside `asyncio.timeout`) to polish phrasing, validates output against structural and keyword guardrails, and falls back to the original baseline brief if disabled, unconfigured, or rejected by provider/guardrail checks (`ProviderEnhancementError`).
4. **Process-Local Bounded Mission History (`GET /last-briefs`):** Stores up to the five latest successful briefs newest-first per worker process using a thread-safe `collections.deque(maxlen=5)` (resets on server restart).

---

## Key Features

- **5 Planetary Environments:** `desert`, `ice field`, `volcanic terrain`, `rocky terrain`, and `alien forest` (trimmed and case-normalized).
- **Strict Difficulty Levels (1–5):** Accepts only integers `1`–`5`; explicitly rejects booleans (`true`/`false`), floats (`3.0`, `2.5`), numeric strings (`"3"`), and extra fields with `HTTP 400`.
- **Mandatory Acceptance Compliance:** `desert` + `3` enforces `"rescue the stranded rover"` and `"level 3 challenges"` in both standard and accepted GenAI-enhanced outputs.
- **Hybrid GenAI Mode & Automatic Fallback:** Optional server-side Gemini Developer API polish via `?mode=genai`, reporting actual execution mode (`standard`, `genai`, or `fallback`) via `X-StarNest-Generation-Mode`.
- **Thread-Safe Mission History:** `GET /last-briefs` returns a JSON array of up to 5 mission descriptions, newest first; invalid or failed requests never enter history.
- **Responsive Space-Themed UI:** Pure HTML/CSS/vanilla JS console served on the same origin (`GET /`, zero external CDNs or Node.js build tools) with `textContent`-safe DOM rendering, inline SVG terrain icons, copy-to-clipboard support, and Standard/GenAI mode selection.

---

## Application Screenshots

*(Baseline UI screenshots captured during M06 against the running FastAPI server at desktop, tablet, and mobile `480x844` viewports **before** the M06.1 `Generation Mode` selector and `Gemini enhanced` / `Offline fallback` badge were added. Updated M06.1+ UI screenshots and `390x844` captures were not added because interactive Chrome DevTools automation was unavailable in the headless Windows environment; see [docs/FINAL_TEST_REPORT.md](docs/FINAL_TEST_REPORT.md).)*

| M06 Baseline — Initial Console (`1280x800`) | M06 Baseline — Populated History (`1280x800`) |
| :---: | :---: |
| ![StarNest Initial Dashboard (M06 baseline)](docs/screenshots/initial_dashboard_1280x800.png) | ![StarNest Populated Dashboard (M06 baseline)](docs/screenshots/desktop_1280x800.png) |

| M06 Baseline — Tablet Layout (`768x1024`) | M06 Baseline — Mobile Layout (`480x844`) |
| :---: | :---: |
| ![StarNest Tablet Layout (M06 baseline)](docs/screenshots/tablet_768x1024.png) | ![StarNest Mobile Layout (M06 baseline)](docs/screenshots/mobile_480x844.png) |

*(Additional M06 desktop capture available at [docs/screenshots/desktop_1440x900.png](docs/screenshots/desktop_1440x900.png).)*

---

## System & Hybrid GenAI Architecture

```mermaid
flowchart LR
    UI["User Input / Frontend UI (frontend/)"] -->|"POST /generate-brief?mode=standard or genai"| API["FastAPI App (app/main.py)"]
    API -->|"Validate JSON & query mode"| VAL["Pydantic Validation (app/schemas.py)"]
    VAL -->|"Invalid -> HTTP 400"| ERR["ErrorResponse JSON (History untouched)"]
    VAL -->|"Valid"| ORCH["Mission Orchestrator (mission_orchestrator.py)"]
    ORCH -->|"1. Generate baseline once"| BASE["Rule-Based Baseline (generator.py + mission_catalog.py)"]
    BASE -->|"mode=standard"| FINAL["Final Mission Brief"]
    BASE -->|"mode=genai"| READY{"GenAI enabled & valid config?"}
    READY -->|"No -> fallback"| REUSE["Reuse Original Baseline Brief"]
    READY -->|"Yes"| GEM["Async Gemini Client (llm_enhancer.py)"]
    GEM -->|"Provider error / timeout / blocked"| REUSE
    GEM -->|"Candidate text"| GUARD{"Output Guardrails (validate_enhanced_brief)"}
    GUARD -->|"Pass -> mode=genai"| FINAL
    GUARD -->|"Fail -> fallback"| REUSE
    REUSE --> FINAL
    FINAL -->|"2. Store final brief"| HIST["MissionHistory deque(maxlen=5)"]
    FINAL -->|"3. HTTP 200 + X-StarNest-Generation-Mode"| UI
```

### How Hybrid GenAI Works
1. **Baseline Generated Once:** `generate_mission_brief(environment, difficulty)` always runs once first in memory to produce the verified rule-based baseline.
2. **Standard vs. Optional Async Polish:** In default `standard` mode, the baseline is returned directly without any external call. Only when `?mode=genai` is requested **and** `STARNEST_GENAI_ENABLED=true`, `GEMINI_API_KEY`, and `GEMINI_MODEL` are validly configured on the server does StarNest call `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` via `httpx.AsyncClient` with `x-goog-api-key` header authentication.
3. **Bounded Deadline:** Requests execute inside `asyncio.timeout(min(timeout_seconds, 8.5))` with a `65,536`-byte cap and single attempt (no retries).
4. **Output Guardrails & Baseline Reuse:** `validate_enhanced_brief` verifies plain-text length (`80`–`900` chars), exact environment and `"level N challenges"` preservation, `"rescue the stranded rover"` for `desert` + `3`, and absence of HTML/markdown/placeholders/refusals. On any expected `ProviderEnhancementError` (disabled, unconfigured, network/timeout, blocked/truncated, or guardrail rejection), StarNest reuses the **original baseline brief** generated in Step 1 (`X-StarNest-Generation-Mode: fallback`) without re-running generation. Unexpected programming errors are not masked as fallback.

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

## Prerequisites & First-Time Installation

### Prerequisites
- **Python:** `requires-python = ">=3.11"` in `pyproject.toml`. **Verified on Python `3.14.6` on Windows.** *(Earlier Python `3.11`–`3.13` versions and Linux/macOS have not been independently tested in this repository.)*
- **`pip >= 25.1`:** Required inside the virtual environment for PEP 735 `--group dev` installation support.
- **`git`** (optional, for cloning).

### First-Time Developer Setup (Windows PowerShell)

Run the following portable commands from the repository root (`StarNest/`) for a first-time setup:

```powershell
# 1. Create and activate a project-local virtual environment (uses Python >= 3.11 on PATH)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Ensure pip >= 25.1 inside .venv (required for --group dev)
.\.venv\Scripts\python.exe -m pip install --upgrade "pip>=25.1"

# 3. Install pinned runtime and development dependencies from pyproject.toml
.\.venv\Scripts\python.exe -m pip install --group dev
```

> **Why `--group dev` without `.`?** In general, PEP 735 `--group` does *not* automatically install `[project.dependencies]`. In StarNest's `pyproject.toml`, `[dependency-groups].dev` explicitly lists **both** the pinned runtime packages (`fastapi==0.168.1`, `httpx==0.29.0`, `pydantic==2.14.4`, `uvicorn==0.58.0`) **and** the development/test tools (`pytest==9.2.0`, `pytest-cov==7.1.0`, `ruff==0.17.7`), and the app runs directly from the repository root rather than being built as an installed wheel (no `[build-system]` package-discovery section is configured).
>
> *Note for multi-Python Windows hosts:* If `python` on `PATH` points to an older Python or another project's virtual environment, replace `python` in Step 1 with `py -3.14 -m venv .venv` (or the desired Python `>= 3.11` launcher).

---

## Running the Application

### Standard Mode (Default — Offline After Setup, No API Key Required)

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

- **Mission Control Web UI:** `http://127.0.0.1:8000/`
- **Swagger Interactive API Docs:** `http://127.0.0.1:8000/docs`
- **OpenAPI Specification:** `http://127.0.0.1:8000/openapi.json`
- **Health Endpoint:** `http://127.0.0.1:8000/health`

### Optional Gemini GenAI Configuration (Server-Side Only)

GenAI enhancement is **optional and disabled by default** (`STARNEST_GENAI_ENABLED=false`). Standard mode works completely offline after dependencies are installed.

- **Security Rule:** Never store real API keys in source code, never commit `.env` files (`.env*` is ignored in `.gitignore`; `.env.example` is a sanitized template), and **never pass a real `GEMINI_API_KEY` inline in a PowerShell command** (inline assignments are saved to PowerShell command history).
- **Key Format Compatibility:** `app/config.py` accepts any non-empty trimmed `GEMINI_API_KEY` string without hardcoding a 39-character length or prefix check, supporting both traditional `AIza...` keys and newer Google authorization key formats.
- **Verified Model:** `gemini-3.1-flash-lite`.

#### Temporary Session Configuration (Current PowerShell Window Only)

Environment variables set via `$env:...` apply **only to the current PowerShell session** and disappear when the window closes. Use a prompted input so your key is not recorded in PowerShell history:

```powershell
$env:STARNEST_GENAI_ENABLED = "true"
$env:GEMINI_MODEL = "gemini-3.1-flash-lite"
$env:STARNEST_GENAI_TIMEOUT_SECONDS = "5"

# Prompt securely without echoing or writing the key to PowerShell command history
$secureKey = Read-Host "Enter Gemini Developer API key" -AsSecureString
$env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secureKey).Password

.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

*Clipboard paste note:* Some Windows terminals do not allow pasting into masked `Read-Host -AsSecureString` prompts. If pasting fails in your terminal, use a non-masked prompt (`$env:GEMINI_API_KEY = (Read-Host "Paste Gemini Developer API key").Trim()`) and run `Clear-Host` before screen sharing—`Read-Host` input is still excluded from PSReadLine command history.

#### Persistent / Permanent Application Configuration

StarNest reads `os.environ` directly (`app/config.py`) and does **not** auto-load `.env` files at runtime. For persistent deployments outside a temporary terminal session, configure the four variables from `.env.example` in your OS/user environment settings or hosting platform secret manager (or inject them via your process runner from an untracked local `.env` file).

If `STARNEST_GENAI_ENABLED` is `false` (default) or credentials/model are omitted, selecting **GenAI** or calling `?mode=genai` automatically reuses the original rule-based baseline with `X-StarNest-Generation-Mode: fallback`.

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
- **Backend Coverage:** **`99%`** combined statement and branch coverage across backend Python modules in `app/` (`405` statements, `142` branches). *(Python coverage measures backend Python code only and does not measure `frontend/app.js` JavaScript execution.)*
- **Lint & Format:** `ruff check .` (`All checks passed!`) and `ruff format --check .` (`32 files already formatted`).
- **Dependency Integrity & Vulnerability Audit:** `pip check` passed (`No broken requirements found.`). A prior `pip-audit 2.10.1` run in an isolated temporary venv against the exported `.venv` dependency list found **`No known vulnerabilities found`** at the time of that scan *(reflecting PyPI advisories known then, not a guarantee against future CVEs)*.

---

## Security & Credential Handling

- **Server-Side Secrets Only:** `GEMINI_API_KEY` is read strictly from `os.environ` (`app/config.py`) and sent only in the `x-goog-api-key` header—never in URLs, frontend HTML/JS, logs, or API error payloads.
- **No Tracked Secrets:** Regex scan across all tracked repository files and full `git log -p --all` history confirmed `0` secret matches. `.env*` files are excluded by `.gitignore`.
- **XSS & Path-Traversal Prevention:** Frontend renders all API responses and errors using `textContent` (never `innerHTML`). Static serving is scoped strictly to `frontend/` (`404` for `/static/../pyproject.toml` and source/doc paths).
- **Scope Caveat:** These controls mitigate common secret-leakage, XSS, and input-validation risks, but do not claim a complete absence of all possible security vulnerabilities.

See [docs/SECURITY_REVIEW.md](docs/SECURITY_REVIEW.md) for the complete review.

---

## Known Limitations

- **Process-Local History:** In-memory `deque(maxlen=5)` is designed for a single-worker demo; history resets on server restart and is not shared across multiple worker processes.
- **Finite Rule-Based Combinations:** Template generation uses randomized selection across `288` combinations for `("desert", 3)` and `1,152` for other valid pairs (deterministic only when an explicit `rng` seed is supplied); unique descriptions across repeated calls are not guaranteed.
- **Keyword/Structural Guardrails:** Prompt rules and `validate_enhanced_brief` mitigate drift and enforce mandatory phrases, formatting, and non-conflicting difficulty/environment markers, but cannot eliminate all subtle LLM hallucinations or provide complete semantic verification.
- **Frontend & Manual Interactive Checks:** Automated Python/headless layout checks passed (without JavaScript code coverage); the 7 interactive browser checks and revocation of previously exposed Gemini API keys are recorded as candidate-confirmed in [docs/FINAL_TEST_REPORT.md](docs/FINAL_TEST_REPORT.md) and [docs/SECURITY_REVIEW.md](docs/SECURITY_REVIEW.md).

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
