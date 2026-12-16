# StarNest — AI-Powered Space Mission Brief Generator

StarNest is a lightweight web service and mission-planning interface for a fictional space exploration company. Given a planetary **environment** and a **difficulty level (1–5)**, it generates varied, readable expedition mission briefs and tracks recent mission history.

> **Current Milestone:** `M00 — Requirement Analysis, Architecture and Project Foundation`
>
> Application code, REST endpoints, frontend UI, and automated tests are **pending** upcoming milestones (`M01+`).

## Project Status

| Milestone | Scope | Status |
| :--- | :--- | :--- |
| **M00** | Requirement analysis, architecture, and project foundation | In Progress (Foundation) |
| **M01** | Mission generation engine (`generate_mission_brief`) | Pending |
| **M02** | FastAPI REST API, validation (`HTTP 400`), and in-memory history | Pending |
| **M03** | Automated test suite (`pytest`, `httpx`, `pytest-cov`, `ruff`) | Pending |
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
│       └── __init__.py
├── frontend/
├── tests/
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

Once `M01+` dependencies are installed in future milestones:

```powershell
pip install -e ".[dev]"
```

## Planned API & Usage (Pending Implementation in M01–M02)

- **Supported Environments:** `desert`, `ice field`, `volcanic terrain`, `rocky terrain`, `alien forest`
- **Difficulty Range:** Strict integer `1`–`5` (booleans, fractional numbers, unsupported environments, and empty values return `HTTP 400`)
- `POST /generate-brief` — Returns JSON object `{ "environment", "difficulty", "mission_brief" }`.
- `GET /last-briefs` — Returns a JSON array of up to 5 recent mission descriptions, newest first.

*(Detailed API examples, execution commands, and test commands will be finalized once endpoints and tests are implemented in M01–M03.)*
