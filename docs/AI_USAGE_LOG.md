# StarNest — AI Usage Disclosure Log (M08 Final)

This log provides complete, honest disclosure of all AI assistance used during StarNest's development and runtime operation, in compliance with the AidenAI hiring assessment guidelines.

> **Key Distinction:** **ChatGPT** and **AntiGravity** were used as *development-time AI assistants*. The **Gemini Developer API (`gemini-3.1-flash-lite`)** is an optional *runtime application component* (`?mode=genai`, disabled by default) inside StarNest itself.

---

## 1. AI Tools & Runtime Components

| Tool / Component | Role | Contributions & Activities | Candidate Actions & Verification | Remaining Unverified / Pending |
| :--- | :--- | :--- | :--- | :--- |
| **ChatGPT** *(Development Assistant)* | Planning & review guidance | - Requirement breakdown (`FR-01`–`FR-07`, `NFR-01`–`NFR-06`)<br>- Architecture evaluation (Rule-based vs. LLM-only vs. Hybrid)<br>- Milestone prompt structuring & report review guidance | Candidate used outputs to steer milestones and completed final review of deliverables | None for repository acceptance (candidate demo video recording & GitHub push follow) |
| **AntiGravity** *(Development Assistant)* | Implementation, debugging, tests, security & docs | - Environment/baseline checks & `.venv` setup (`M00`)<br>- TDD test suites (`tests/`, `365` tests) (`M01`–`M06.2`)<br>- Backend modules (`app/services/`, `app/schemas.py`, `app/config.py`, `app/main.py`) (`M01`–`M06.2`)<br>- Frontend UI (`frontend/index.html`, `styles.css`, `app.js`) (`M05`–`M06.1`)<br>- Security scans (`pip-audit`, Git secret scan), clean-install verification, live local server probes, and `README.md` / `docs/` authoring & M08 review (`M06`–`M08`) | Candidate configured repo-local Git identity, ran local Uvicorn server sessions, configured Gemini Developer API credentials locally, discovered & selected `gemini-3.1-flash-lite`, confirmed revocation of previously exposed Gemini API keys, passed all 7 interactive browser checks (`FINAL_TEST_REPORT.md`), confirmed post-hardening live checks, and completed final README & AI disclosure review | External submission steps only: GitHub push & webcam demo video |
| **Gemini Developer API (`gemini-3.1-flash-lite`)** *(Optional Runtime Component)* | Optional runtime NLG polish | - Polishes baseline mission descriptions via `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent` when `STARNEST_GENAI_ENABLED=true` and `?mode=genai` | Candidate configured key & model in PowerShell; UI execution confirmed `Gemini enhanced` Desert L3; pre-hardening probe recorded `ice field/2` `1844.2 ms`; candidate confirmed post-hardening live checks after `f3d03b2` | No live API key stored in repo; standard mode requires zero API keys or external calls after setup |

---

## 2. Candidate Execution & Verification Summary

- **Personally Executed by Candidate:** Local Git identity setup, running StarNest in local PowerShell, setting up Gemini Developer API credentials and selecting `gemini-3.1-flash-lite`, revoking previously exposed Gemini API keys, testing Standard Desert L3 / Ice Field L2 / 5-entry history, testing GenAI Desert L3 in the browser, passing all 7 interactive browser checks (`Copy Brief`, `Refresh History`, required-field validation, keyboard navigation, `390x844` mobile responsiveness, browser console verification, and network failure handling with previous-result preservation), confirming post-hardening live checks, running the regression suite (`365 passed`), and reviewing the final `README.md` and AI usage disclosure.
- **Not Claimed as Candidate-Written From Scratch:** Core Python backend modules, test suites, frontend files, and documentation were drafted and refined with AntiGravity under candidate direction and milestone prompts, with full transparency recorded here.
- **Human Review Status:** **Completed** — Candidate confirmed final review of `README.md` and AI usage disclosure, revocation of previously exposed Gemini API keys, post-hardening live Gemini checks, and all 7 interactive browser checks. Ready for GitHub push and webcam demo recording.
