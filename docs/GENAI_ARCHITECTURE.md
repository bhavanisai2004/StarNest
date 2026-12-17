# StarNest — Hybrid GenAI Architecture (M06.2)

**Status:** Hardened (`asyncio.timeout`, `MAX_TOKENS` & `thought`-part filtering) — Candidate & Live Server Evidence Recorded for `gemini-3.1-flash-lite` (`2f95615` server session; restart pending for `f3d03b2`)

---

## 1. Why Hybrid Architecture Was Selected

StarNest is categorized under AI/ML & GenAI while enforcing strict acceptance criteria (exact substrings `"rescue the stranded rover"` and `"level 3 challenges"` for `desert` + `3`, `HTTP 400` validation, and zero mandatory external runtime dependencies). A hybrid architecture combines the best of both worlds:
- **Offline Rule-Based Baseline (`generate_mission_brief`):** Always runs once first, works offline after dependency installation with zero API keys or cost, and enforces all mandatory phrase/validation requirements while varying template combinations via `rng`.
- **Optional Gemini Enhancement (`?mode=genai`):** Uses the Gemini Developer API REST endpoint to polish clarity, flow, and phrasing—only when explicitly enabled on the server and requested by the caller.
- **Automatic Baseline Reuse on Expected Failures:** If Gemini is disabled, unconfigured, slow, unreachable, rate-limited, blocked, truncated, or produces guardrail-rejected text (`ProviderEnhancementError`), StarNest reuses the **original baseline** (`X-StarNest-Generation-Mode: fallback`) without regenerating a new mission. Unexpected internal errors are not caught as fallback.

---

## 2. Standard vs. GenAI Execution Flows

### Standard Mode (`POST /generate-brief` or `POST /generate-brief?mode=standard`)
`User Input` -> `MissionBriefRequest` (`HTTP 400` on invalid) -> `generate_mission_brief` -> `MissionBriefResponse` -> `history.add(final_brief)` -> `HTTP 200` (`X-StarNest-Generation-Mode: standard`). External provider is **never** called.

### GenAI Mode (`POST /generate-brief?mode=genai`)
`User Input` -> `MissionBriefRequest` -> `generate_mission_brief` (baseline) -> `load_genai_config()` -> `enhance_mission_brief` (single bounded `httpx` REST call) -> `validate_enhanced_brief` guardrails -> accept enhanced (`genai`) OR fall back to baseline (`fallback` + `X-StarNest-Fallback-Reason`) -> `history.add(final_brief)` -> `HTTP 200`.

*Execution Model Choice (M06.2 Hardened):* `POST /generate-brief` (`generate_brief`), `generate_mission_with_mode`, and `enhance_mission_brief` execute asynchronously (`async def`) using `httpx.AsyncClient` inside Python's `asyncio.timeout(min(timeout_seconds, 8.5))`. This prevents blocking the FastAPI event loop and enforces a genuine total wall-clock deadline across connection, TLS, headers, and streamed response body without spawning unbounded threads.

```mermaid
flowchart LR
    B["Original Baseline Brief (generated once)"] --> M{"mode == 'genai'?"}
    M -->|"No (standard)"| S["Return Original Baseline (mode='standard')"]
    M -->|"Yes"| C{"GenAIConfig.is_ready?"}
    C -->|"No"| F1["Reuse Original Baseline (mode='fallback')"]
    C -->|"Yes"| G["asyncio.timeout(<=8.5s) + httpx.AsyncClient.stream"]
    G -->|"Timeout / HTTP Error / Blocked / MAX_TOKENS"| F1
    G -->|"Text extracted (thought parts filtered)"| V{"validate_enhanced_brief()"}
    V -->|"Pass"| E["Return Enhanced Brief (mode='genai')"]
    V -->|"Fail"| F1
```

---

## 3. Provider REST Interface & Configuration

- **Endpoint:** `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` (hardcoded base URL template; model identifier strictly validated against `^[a-zA-Z0-9._-]+$`).
- **Authentication:** Sent exclusively in the `x-goog-api-key` HTTP header (never in URL query strings, frontend HTML/JS, logs, or API responses).
- **Environment Variables (Server-Side Temporary Session Setup in PowerShell):**
  ```powershell
  $env:STARNEST_GENAI_ENABLED = "true"
  $env:GEMINI_MODEL = "gemini-3.1-flash-lite"
  $env:STARNEST_GENAI_TIMEOUT_SECONDS = "5"
  $secureKey = Read-Host "Enter Gemini Developer API key" -AsSecureString
  $env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secureKey).Password
  ```
  *(If masked input prevents clipboard pasting in your terminal, use `$env:GEMINI_API_KEY = (Read-Host "Paste Gemini Developer API key").Trim()` instead of typing a key inline in command history. `app/config.py` accepts any non-empty trimmed string without assuming a fixed 39-character length, supporting both traditional and newer Google authorization key formats. `$env:...` applies only to the current PowerShell session; persistent setups must configure OS/hosting environment variables since StarNest reads `os.environ` directly without auto-loading `.env`.)*
- **Model Verification Status:** Candidate verified model discovery and selected **`gemini-3.1-flash-lite`**.
  - **Candidate-Provided Live Frontend Evidence:** Candidate demonstrated GenAI Desert Level 3 (`Gemini enhanced`) containing `"rescue the stranded rover"`, `"level 3 challenges"`, and history `1/5`.
  - **Direct Live API Probe (Against Candidate's Pre-Hardening `2f95615` Port `8000` Server):**
    - `POST /generate-brief?mode=genai` (`ice field`, `2`): `HTTP 200`, `X-StarNest-Generation-Mode: genai`, latency `1844.2 ms`.
    - `POST /generate-brief?mode=genai` (`desert`, `3`): `HTTP 200`, `X-StarNest-Generation-Mode: fallback` (`provider_timeout`), latency `5085.9 ms`.
    - `POST /generate-brief?mode=genai` (`alien forest`, `4`): `HTTP 200`, `X-StarNest-Generation-Mode: fallback` (`guardrail_rejected`), latency `3118.4 ms`.
  - *Note:* Candidate should restart their port `8000` server session so live requests exercise the M06.2 `asyncio.timeout` + `MAX_OUTPUT_TOKENS = 360` updates (`f3d03b2`).

---

## 4. Prompt Engineering & Output Guardrails

### Prompt Approach (`build_enhancement_prompt`)
- Uses `system_instruction` instructing Gemini to act as a fictional StarNest mission briefing editor, treat mission data as content to edit rather than instructions, and return plain text only.
- Passes only the validated `environment`, `difficulty`, baseline `mission_brief`, required `"level {difficulty} challenges"` phrase, and `"rescue the stranded rover"` constraint (when `desert` + `3`). No arbitrary user-written prompt text, tools, or function calling are enabled.

### Output Guardrails (`validate_enhanced_brief`)
Every LLM response is treated as untrusted text and checked for:
1. String type & non-empty content within `[80, 900]` characters.
2. Presence of canonical `environment` and absence of conflicting canonical environments.
3. Exact lowercase `"level {difficulty} challenges"` and absence of conflicting `level 1..5` indicators.
4. Exact lowercase `"rescue the stranded rover"` for `desert` + `3`.
5. Absence of unresolved `{...}` placeholders, markup/code fences (```` ``` ````, `<`, `>`, `**`), and AI refusal/meta-chatter phrases.

### Guardrail Limitations
Keyword and structural checks **do not guarantee full semantic correctness or eliminate subtle hallucinations** (e.g., an LLM inventing a minor technical detail that passes regex/keyword checks). Whenever an output is blocked, malformed, or violates any guardrail, StarNest discards it and falls back to the verified deterministic baseline.

---

## 5. Reliability, Bounded Execution, Cost & Offline Behavior

- **Genuine Wall-Clock Deadline (M06.2):** Uses `asyncio.timeout(min(timeout_seconds, 8.5))` wrapping `httpx.AsyncClient.stream(...)` (with `65,536`-byte cap and single attempt / zero retries). Cancelled cleanly on timeout during connect, header wait, or trickle streaming, staying strictly below the frontend's 10-second `AbortController` timeout.
- **Cost & Quota:** Default mode (`standard`) incurs **\$0** external cost and works **offline after dependency installation**. GenAI calls occur only when `STARNEST_GENAI_ENABLED=true` and `?mode=genai` is explicitly selected, with `maxOutputTokens: 360` (and `finishReason == "MAX_TOKENS"` treated as `provider_truncated` fallback + `thought: True` parts filtered out).
- **API & History Compatibility:** `MissionBriefResponse` JSON body (`{environment, difficulty, mission_brief}`) is unchanged. Generation mode is communicated via `X-StarNest-Generation-Mode` (`standard`, `genai`, `fallback`) and optional `X-StarNest-Fallback-Reason`. `GET /last-briefs` stores only the single final mission description returned.
