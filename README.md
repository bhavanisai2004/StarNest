# StarNest — AI-Powered Space Mission Brief Generator

StarNest is a lightweight web service and mission-planning interface for a fictional space exploration company. Given a planetary **environment** and a **difficulty level (1–5)**, it generates varied, readable expedition mission briefs and tracks recent mission history.

> **Current Milestone:** `M02 — Input Validation and Error Handling` (`app/schemas.py`, `app/main.py` FastAPI/HTTP 400 foundation, `tests/test_schemas.py`, and `tests/test_error_handling.py` implemented and verified).
>
> Production endpoints (`POST /generate-brief`, `GET /last-briefs` in `M03`) and frontend UI (`M04`) remain **pending**.

## Project Status

| Milestone | Scope | Status |
| :--- | :--- | :--- |
| **M00** | Requirement analysis, architecture, and project foundation | Accepted (`bbb72b9`) |
| **M01** | Mission generation engine (`generate_mission_brief`) & unit tests | Accepted (`584c895`) |
| **M02** | Strict Pydantic schemas, FastAPI foundation, `HTTP 400` handler | Implemented & Verified (`GET /health` live; REST endpoints pending `M03`) |
| **M03** | REST API (`POST /generate-brief`, `GET /last-briefs`) & history | Pending |
| **M04** | Lightweight space-themed web UI (`frontend/`) | Pending |

## Planned Technology Stack

- **Backend:** Python 3.14, FastAPI, Pydantic, Uvicorn
- **Testing & Quality:** Pytest, HTTPX, Pytest-cov, Ruff
- **Frontend:** HTML, CSS, and vanilla JavaScript
- **State:** In-memory `collections.deque(maxlen=5)`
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
│       └── generator.py
├── frontend/
├── tests/
│   ├── test_error_handling.py
│   ├── test_mission_generator.py
│   └── test_schemas.py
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

## Documentation

- [Requirements Specification](docs/REQUIREMENTS.md)
- [Requirements Traceability Matrix](docs/REQUIREMENTS_TRACEABILITY_MATRIX.md)
- [Architecture Decision & Design](docs/ARCHITECTURE.md)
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

Check FastAPI health endpoint locally (`GET /health`):

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

## Planned API & Usage (Pending Implementation in M01–M02)

- **Supported Environments:** `desert`, `ice field`, `volcanic terrain`, `rocky terrain`, `alien forest`
- **Difficulty Range:** Strict integer `1`–`5` (booleans, fractional numbers, unsupported environments, and empty values return `HTTP 400`)
- `POST /generate-brief` — Returns JSON object `{ "environment", "difficulty", "mission_brief" }`.
- `GET /last-briefs` — Returns a JSON array of up to 5 recent mission descriptions, newest first.

*(Detailed API examples, execution commands, and test commands will be finalized once endpoints and tests are implemented in M01–M03.)*
