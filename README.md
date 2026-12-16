# StarNest — AI-Powered Space Mission Brief Generator

StarNest is a lightweight web service and mission-planning interface for a fictional space exploration company. Given a planetary **environment** and a **difficulty level (1–5)**, it generates varied, readable expedition mission briefs and tracks recent mission history.

> **Current Milestone:** `M06 — Premium Quality Refinement, Final Testing and Security Verification` (`297` automated Python tests passing, `98%` backend branch+statement coverage, clean-install reproducibility verified, security review complete, and refined side-by-side Mission Control UI with inline SVG terrain icons).

## Project Status

| Milestone | Scope | Status |
| :--- | :--- | :--- |
| **M00** | Requirement analysis, architecture, and project foundation | Accepted (`bbb72b9`) |
| **M01** | Mission generation engine (`generate_mission_brief`) & unit tests | Accepted (`584c895`) |
| **M02** | Strict Pydantic schemas, FastAPI foundation, `HTTP 400` handler | Accepted (`a51842c`) |
| **M03** | REST API (`POST /generate-brief`) & OpenAPI documentation | Accepted (`5256cb7`) |
| **M04** | In-memory mission history (`GET /last-briefs`) | Accepted (`32a926d`) |
| **M05** | Lightweight space-themed web UI (`frontend/`) & same-origin serving | Conditionally Accepted (`4941dc0`) |
| **M06** | Quality refinement, security audit, reproducibility & readiness | Implemented & Verified *(headless & backend gates passed; manual interactive browser checklist ready)* |

## Chosen Technology Stack

- **Backend:** Python 3.14, FastAPI, Pydantic, Uvicorn
- **Testing & Quality:** Pytest, HTTPX *(engineering choice for API testing)*, Pytest-cov, Ruff
- **Frontend:** Pure HTML5, CSS3, and vanilla JavaScript (offline, zero build tools or external CDNs)
- **State:** Process-local in-memory `collections.deque(maxlen=5)`
- **Version Control:** Git and GitHub

## Repository Structure

```text
StarNest/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── schemas.py
│   └── services/
│       ├── __init__.py
│       ├── mission_catalog.py
│       ├── generator.py
│       └── history.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── tests/
│   ├── test_api.py
│   ├── test_error_handling.py
│   ├── test_frontend.py
│   ├── test_history.py
│   ├── test_history_api.py
│   ├── test_mission_generator.py
│   └── test_schemas.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── ASSESSMENT_READINESS.md
│   ├── DEVELOPMENT_LOG.md
│   ├── FINAL_TEST_REPORT.md
│   ├── REQUIREMENTS.md
│   ├── REQUIREMENTS_TRACEABILITY_MATRIX.md
│   ├── SECURITY_REVIEW.md
│   └── screenshots/
├── .gitignore
├── README.md
└── pyproject.toml
```

## Documentation

- [Requirements Specification](docs/REQUIREMENTS.md)
- [Requirements Traceability Matrix](docs/REQUIREMENTS_TRACEABILITY_MATRIX.md)
- [Architecture Decision & Design](docs/ARCHITECTURE.md)
- [Final Test Report](docs/FINAL_TEST_REPORT.md)
- [Security Review](docs/SECURITY_REVIEW.md)
- [Assessment Readiness & GenAI Evaluation](docs/ASSESSMENT_READINESS.md)
- [Development Log](docs/DEVELOPMENT_LOG.md)
- [AI Usage Log](docs/AI_USAGE_LOG.md)

## Setup Instructions (Foundation Environment)

Create and activate the project-local virtual environment (Windows PowerShell):

```powershell
# Using Python 3.14
C:\Python314\python.exe -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install project dependencies (`dev` dependency group) and run unit/validation tests:

```powershell
.\.venv\Scripts\python.exe -m pip install --group dev
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```

Start the StarNest API server locally (Windows PowerShell):

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

- **Web Interface (Frontend):** `http://127.0.0.1:8000/`
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **OpenAPI Schema:** `http://127.0.0.1:8000/openapi.json`
- **Health Check:** `GET http://127.0.0.1:8000/health`

## Frontend Mission Control Interface

Served directly by FastAPI on the same origin (`GET /` and `/static/*`):
- **Offline & Zero Dependencies:** Pure HTML, CSS, and vanilla JS with CSS-generated orbital/starfield visuals.
- **Mission Configuration:** Select any of the 5 canonical environments and strict integer difficulty `1`–`5` (`Number.parseInt(..., 10)`).
- **Safe Rendering & Copy:** API responses and error messages are rendered exclusively with `textContent` (no `innerHTML`), and the **Copy Brief** button includes a clipboard fallback.
- **Session History & Connectivity:** Uses `GET /health` for live status (`Backend Online` only when verified) and `GET /last-briefs` for process-local history (`0 / 5`–`5 / 5`, newest first; resets on server restart).

## API Reference & Examples

*Note: StarNest uses a deterministic dynamic rule-based natural language generation engine (offline core, not an implemented LLM service).*

- **Supported Environments:** `desert`, `ice field`, `volcanic terrain`, `rocky terrain`, `alien forest`
- **Difficulty Range:** Strict integer `1`–`5` (booleans, fractional numbers, strings, unsupported environments, and empty values return `HTTP 400`)

### `POST /generate-brief` (Implemented)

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
  "mission_brief": "StarNest planetary tasking for ice field: execute a guarded expedition sortie to restore an iced-over orbital uplink dish, prepared for level 2 challenges involving moderate sensor interference and localized terrain shifts..."
}
```

**PowerShell Example (`Invoke-RestMethod`):**

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/generate-brief" -Method Post -ContentType "application/json" -Body '{"environment": "desert", "difficulty": 3}'
```

**Invalid / Empty Request (`HTTP 400`):**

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

### `GET /last-briefs` (Implemented)

Returns a JSON array of up to the **five most recently generated mission descriptions**, ordered **newest first**.

- **Storage Behavior:** Uses a process-local, thread-safe in-memory `collections.deque(maxlen=5)`. Intended for single-worker local demo execution; history resets on server restart and is not shared across separate worker processes.
- **Empty History (`HTTP 200`):** `[]`
- **Populated History (`HTTP 200`):**

```json
[
  "Most recently generated mission description...",
  "Previous mission description..."
]
```

**PowerShell Example (`Invoke-RestMethod`):**

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/last-briefs" -Method Get
```
