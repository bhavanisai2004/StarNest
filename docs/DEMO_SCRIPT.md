# StarNest — Assessment Demonstration Script (7–9 Minutes)

**Format:** Live narrated webcam demonstration (under 10 minutes & under 250 MB)
**Target Length:** ~8 minutes total (including a focused 1.5–2 minute main code walkthrough)

> **Security Rule Before Recording:** Never run `echo $env:GEMINI_API_KEY` or display `.env` / PowerShell commands containing your real API key on screen! Start the server in a clean terminal *before* starting the screen recording (or export env vars off-camera).

---

## Pre-Recording Setup (Off-Camera)

1. In PowerShell inside `C:\StarNest`, configure Gemini env vars safely (with your rotated valid key via prompted input so it stays out of PowerShell history) and start the server cleanly:
   ```powershell
   $env:STARNEST_GENAI_ENABLED = "true"
   $env:GEMINI_MODEL = "gemini-3.1-flash-lite"
   $env:STARNEST_GENAI_TIMEOUT_SECONDS = "5"
   $secureKey = Read-Host "Enter Gemini Developer API key" -AsSecureString
   $env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secureKey).Password
   .\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
   ```
   *(If masked input prevents clipboard pasting in your terminal, use `$env:GEMINI_API_KEY = (Read-Host "Paste Gemini Developer API key").Trim()` and run `Clear-Host` before recording.)*
2. Open browser tabs:
   - Tab 1: `http://127.0.0.1:8000/` (StarNest Mission Control UI)
   - Tab 2: `http://127.0.0.1:8000/docs` (Swagger UI)
   - Tab 3: Your public GitHub repository page (showing `README.md`)
3. Open IDE with these exact 5 files ready in tabs:
   - `app/services/generator.py`
   - `app/schemas.py`
   - `app/services/mission_orchestrator.py`
   - `app/services/llm_enhancer.py`
   - `app/main.py`

---

## Timed Walkthrough Script

### 1. Introduction & Problem Statement (0:00 – 0:50)
- **Say:** "Hi, I'm [Your Name], and this is **StarNest**, my submission for AidenAI's AI/ML Freshers Build Round. StarNest generates planetary expedition mission briefs from an environment and a difficulty level from 1 to 5."
- **Say:** "The core engineering challenge was balancing GenAI relevance with deterministic acceptance rules and offline reliability—so I built a hybrid architecture where a fast, verified rule-based engine always runs first, and optional Gemini enhancement polishes the brief behind strict guardrails and automatic fallback."

### 2. Live Application Walkthrough — Standard & GenAI Modes (0:50 – 3:15)
- **Show `http://127.0.0.1:8000/`:**
  - Point out the `Backend Online` indicator (`GET /health`) and empty `0 / 5` history.
- **Standard Desert Level 3 (AC-01):**
  - Select **Desert**, Difficulty **3**, Mode **Standard**, click **Generate Mission Brief**.
  - Point out `"rescue the stranded rover"`, `"level 3 challenges"`, and the `Rule-based generated` badge (`1 / 5` history).
- **Live Gemini Ice Field Level 2 (AC-02 + Hybrid GenAI):**
  - Select **Ice Field**, Difficulty **2**, Mode **GenAI**, click **Generate Mission Brief**.
  - Point out the `Gemini enhanced` badge (`gemini-3.1-flash-lite`), relevant ice-field content, `"level 2 challenges"`, and `2 / 5` newest-first history.
  - *(Backup plan if Gemini falls back during recording:)* Point calmly to the `Offline fallback` badge and amber notice explaining the reason—highlight that automatic fallback worked live without crashing or losing the mandatory phrases!
- **Copy Brief & Five-Entry Eviction (AC-04):**
  - Click **Copy Brief** to show `"Mission brief copied to clipboard."`
  - Quickly generate 4 more missions (mixing environments/difficulties) until history reaches `5 / 5`, then generate a 6th and point out that the oldest mission was evicted and the newest sits at the top.

### 3. Swagger API & HTTP 400 Validation Demo (3:15 – 4:30)
- **Switch to `http://127.0.0.1:8000/docs`:**
  - Expand `POST /generate-brief` -> point out that OpenAPI documents `200` and **`400`** (no `422`), plus `?mode` query param and `X-StarNest-Generation-Mode` header.
  - Click **Try it out** and send `{"environment": "unknown", "difficulty": 6}` -> show **`HTTP 400`** with field-level `ErrorResponse`.
  - Send `{"environment": "", "difficulty": ""}` -> show **`HTTP 400`** `"Both environment and difficulty are required..."`.
  - Briefly execute `GET /last-briefs` -> show the JSON array of 5 strings, newest first.

### 4. Main Code Walkthrough (4:30 – 6:30) *(Target: 1.5–2 Minutes)*
- **Open `app/services/generator.py`:** Show `validate_environment`, `validate_difficulty` (pointing out the `isinstance(difficulty, bool)` trap), and `_select_objective` enforcing `"rescue the stranded rover"` for `desert` + `3`.
- **Open `app/schemas.py`:** Show `MissionBriefRequest` with `ConfigDict(extra="forbid")` and `mode="before"` validators reusing the shared helpers so Pydantic doesn't coerce `"3"`, `3.0`, or `True`.
- **Open `app/services/mission_orchestrator.py`:** Show `generate_mission_with_mode` generating the baseline first, optionally awaiting `enhance_mission_brief`, and catching `ProviderEnhancementError` for automatic fallback.
- **Open `app/services/llm_enhancer.py`:** Briefly point out `asyncio.timeout(min(timeout_seconds, 8.5))` wrapping `httpx.AsyncClient.stream`, `x-goog-api-key` header auth, and `validate_enhanced_brief` guardrails.
- **Open `app/main.py`:** Show `request_validation_exception_handler` converting `RequestValidationError` to `HTTP 400`, `create_app()` creating an isolated `MissionHistory` (`deque(maxlen=5)` + `threading.Lock`), and thin `POST /generate-brief` & `GET /last-briefs` routes.

### 5. Automated Testing, Security & AI Disclosure (6:30 – 8:00)
- **Switch to a clean terminal tab** (no secrets visible) and run:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing -q
  ```
  - Highlight **`365 passed, 0 failed, 0 skipped`** and **`99%` backend coverage**.
  - Mention `ruff check .` clean, prior `pip-audit 2.10.1` (`No known vulnerabilities found` at scan time), and `0` secrets across `44` tracked files + full Git history.
- **AI Usage Disclosure & Limitations:**
  - State honestly: "I used ChatGPT for planning/review guidance and AntiGravity as an AI coding assistant for implementation, tests, and documentation, while Gemini `3.1-flash-lite` runs optionally at runtime. All tests, security scans, and live verification were executed in this repository."
  - Mention key limitations briefly: in-memory history resets on restart, keyword guardrails cannot guarantee full semantic accuracy, and template combinations are finite.
- **Switch briefly to GitHub README tab** and wrap up: "Everything is documented in the repository README and `docs/` folder. Thank you for reviewing StarNest!"
