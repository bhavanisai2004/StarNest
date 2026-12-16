# StarNest — AI-Powered Space Mission Brief Generator

StarNest is a lightweight web service and mission-planning interface for a fictional space exploration company. Given a planetary **environment** and a **difficulty level (1–5)**, it generates varied, readable expedition mission briefs and tracks recent mission history.

> **Current Milestone:** `M01 — Mission Generation Engine` (`app/services/mission_catalog.py`, `app/services/generator.py`, and `tests/test_mission_generator.py` implemented and verified).
>
> REST endpoints (`M02`), frontend UI (`M04`), and full API tests remain **pending**.

## Project Status

| Milestone | Scope | Status |
| :--- | :--- | :--- |
| **M00** | Requirement analysis, architecture, and project foundation | Accepted (`bbb72b9`) |
| **M01** | Mission generation engine (`generate_mission_brief`) & unit tests | Implemented & Verified |
| **M02** | FastAPI REST API, validation (`HTTP 400`), and in-memory history | Pending |
| **M03** | API integration test suite (`httpx`, `pytest-cov`, `ruff`) | Pending |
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
│   └── services/
│       ├── __init__.py
│       ├── mission_catalog.py
│       └── generator.py
├── frontend/
├── tests/
│   └── test_mission_generator.py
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

Install M01 development/testing tools (`pytest`, `pytest-cov`, `ruff`) and run unit tests:

```powershell
.\.venv\Scripts\python.exe -m pip install --group m01
.\.venv\Scripts\python.exe -m pytest --cov=app.services --cov-branch --cov-report=term-missing
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```

*(Full runtime dependencies such as FastAPI and Uvicorn will be installed in `M02` via `pip install -e ".[dev]"`.)*

## Planned API & Usage (Pending Implementation in M01–M02)

- **Supported Environments:** `desert`, `ice field`, `volcanic terrain`, `rocky terrain`, `alien forest`
- **Difficulty Range:** Strict integer `1`–`5` (booleans, fractional numbers, unsupported environments, and empty values return `HTTP 400`)
- `POST /generate-brief` — Returns JSON object `{ "environment", "difficulty", "mission_brief" }`.
- `GET /last-briefs` — Returns a JSON array of up to 5 recent mission descriptions, newest first.

*(Detailed API examples, execution commands, and test commands will be finalized once endpoints and tests are implemented in M01–M03.)*
