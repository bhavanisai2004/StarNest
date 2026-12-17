# StarNest — AI Usage Disclosure Log (M07 Final)

This log provides complete, honest disclosure of all AI assistance used during StarNest's development and runtime operation, in compliance with the AidenAI hiring assessment guidelines.

> **Key Distinction:** **ChatGPT** and **AntiGravity** were used as *development-time AI assistants*. The **Gemini Developer API (`gemini-3.1-flash-lite`)** is an optional *runtime application component* (`?mode=genai`, disabled by default) inside StarNest itself.

---

## 1. AI Tools & Runtime Components

| Tool / Component | Role | Contributions & Activities | Candidate Actions & Verification | Remaining Unverified / Pending |
| :--- | :--- | :--- | :--- | :--- |
| **ChatGPT** *(Development Assistant)* | Planning & review guidance | - Requirement breakdown (`FR-01`–`FR-07`, `NFR-01`–`NFR-06`)<br>- Architecture evaluation (Rule-based vs. LLM-only vs. Hybrid)<br>- Milestone prompt structuring & review guidance | Candidate used outputs to steer milestones and review deliverables | Candidate final sign-off of all documentation before video recording |
| **AntiGravity** *(Development Assistant — Gemini 4 Hydrogen (High))* | Code, tests & documentation | - Environment/baseline checks & `.venv` setup (`M00`)<br>- TDD test suites (`tests/`, `365` tests) (`M01`–`M06.2`)<br>- Backend modules (`app/services/`, `app/schemas.py`, `app/config.py`, `app/main.py`) (`M01`–`M06.2`)<br>- Frontend UI (`frontend/index.html`, `styles.css`, `app.js`) (`M05`–`M06.1`)<br>- Security scans (`pip-audit`, Git secret scan), live local server probes, and all `docs/` guides (`M06`–`M07`) | Candidate configured repo-local Git identity, ran local Uvicorn server sessions, configured Gemini Developer API credentials locally, discovered & selected `gemini-3.1-flash-lite`, visually verified UI flows, and confirmed post-hardening live checks | Candidate final code/doc walkthrough rehearsal, remaining 7 manual UI checks (`FINAL_TEST_REPORT.md`), GitHub push, and webcam demo video |
| **Gemini Developer API (`gemini-3.1-flash-lite`)** *(Optional Runtime Component)* | Optional runtime NLG polish | - Polishes baseline mission descriptions via `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent` when `STARNEST_GENAI_ENABLED=true` and `?mode=genai` | Candidate configured key & model in PowerShell; UI screenshot confirmed `Gemini enhanced` Desert L3; pre-hardening live probe recorded `ice field/2` `1844.2 ms`; candidate confirmed post-hardening live checks after `f3d03b2` | No live API key stored in repo; standard offline mode requires zero API calls |

---

## 2. Candidate Execution & Verification Summary

- **Personally Executed by Candidate:** Local Git identity setup, running StarNest in local PowerShell, setting up Gemini Developer API credentials and selecting `gemini-3.1-flash-lite`, testing Standard Desert L3 / Ice Field L2 / 5-entry history, testing GenAI Desert L3 in the browser, and confirming post-hardening live checks after IDE reinstall.
- **Not Claimed as Candidate-Written From Scratch:** Core Python backend modules, test suites, frontend files, and documentation were drafted and refined with AntiGravity under candidate direction and milestone prompts, with full transparency recorded here.
- **Human Review Status:** **Partial** — Core user flows and live Gemini execution confirmed by candidate; final full-documentation read-through and 7 remaining interactive browser checks (`Copy Brief`, `Refresh`, keyboard nav, unselected form alert, network error, prior-result preservation, `390x844` mobile check) pending before recording.
