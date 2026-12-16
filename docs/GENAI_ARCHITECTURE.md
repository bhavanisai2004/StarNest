# StarNest — Hybrid GenAI Architecture (M06.1)

**Status:** Implemented & Mock/Fallback Verified (`LIVE_GEMINI_VERIFICATION_PENDING`)

---

## 1. Why Hybrid Architecture Was Selected

StarNest is categorized under AI/ML & GenAI while enforcing strict deterministic acceptance criteria (exact substrings `"rescue the stranded rover"` and `"level 3 challenges"` for `desert` + `3`, `HTTP 400` validation, and zero mandatory external dependencies). A hybrid architecture combines the best of both worlds:
- **Deterministic Offline Baseline (`generate_mission_brief`):** Always runs first, runs 100% offline with zero API keys or cost, and guarantees all official functional requirements.
- **Optional Gemini Enhancement (`?mode=genai`):** Uses the Gemini Developer API REST endpoint to polish clarity, flow, and phrasing—only when explicitly enabled on the server and requested by the caller.
- **Automatic Rule-Based Fallback:** If Gemini is disabled, unconfigured, slow, unreachable, rate-limited, blocked, or produces non-compliant text, StarNest returns the verified deterministic baseline seamlessly (`X-StarNest-Generation-Mode: fallback`).

---

## 2. Standard vs. GenAI Execution Flows

### Standard Mode (`POST /generate-brief` or `POST /generate-brief?mode=standard`)
`User Input` -> `MissionBriefRequest` (`HTTP 400` on invalid) -> `generate_mission_brief` -> `MissionBriefResponse` -> `history.add(final_brief)` -> `HTTP 200` (`X-StarNest-Generation-Mode: standard`). External provider is **never** called.

### GenAI Mode (`POST /generate-brief?mode=genai`)
`User Input` -> `MissionBriefRequest` -> `generate_mission_brief` (baseline) -> `load_genai_config()` -> `enhance_mission_brief` (single bounded `httpx` REST call) -> `validate_enhanced_brief` guardrails -> accept enhanced (`genai`) OR fall back to baseline (`fallback` + `X-StarNest-Fallback-Reason`) -> `history.add(final_brief)` -> `HTTP 200`.

*Execution Model Choice:* All FastAPI route handlers (`generate_brief`) remain synchronous `def` endpoints executed by Starlette's AnyIO worker threadpool, using synchronous `httpx.Client.stream(...)` so the asyncio event loop is not blocked while keeping testability and implementation simple.

---

## 3. Provider REST Interface & Configuration

- **Endpoint:** `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` (hardcoded base URL template; model identifier strictly validated against `^[a-zA-Z0-9._-]+$`).
- **Authentication:** Sent exclusively in the `x-goog-api-key` HTTP header (never in URL query strings, frontend HTML/JS, logs, or API responses).
- **Environment Variables (Server-Side Only):**
  ```powershell
  $env:STARNEST_GENAI_ENABLED = "true"
  $env:GEMINI_API_KEY = "<your-gemini-developer-api-key>"
  $env:GEMINI_MODEL = "<verified-model-id>"   # e.g., gemini-2.5-flash once verified with your key
  $env:STARNEST_GENAI_TIMEOUT_SECONDS = "5"
  ```
- **Model Verification Status:** **Pending (`LIVE_GEMINI_VERIFICATION_PENDING`)**. No live `GEMINI_API_KEY` was available in the workspace environment during M06.1, so live model listing (`models.list`) and live `generateContent` latency/status remain to be verified once the candidate supplies a key.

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

- **Genuine Wall-Clock Deadline:** Uses `time.monotonic() + min(timeout_seconds, 9.0)` checked across `client.stream(...)` chunk reads (with `65,536`-byte cap and single attempt / zero retries), guaranteeing the backend finishes strictly within the frontend's 10-second `AbortController` timeout.
- **Cost & Quota:** Default mode (`standard`) incurs **\$0** external cost and works **100% offline**. GenAI calls occur only when `STARNEST_GENAI_ENABLED=true` and `?mode=genai` is explicitly selected, with `maxOutputTokens: 240` capping token usage per request.
- **API & History Compatibility:** `MissionBriefResponse` JSON body (`{environment, difficulty, mission_brief}`) is unchanged. Generation mode is communicated via `X-StarNest-Generation-Mode` (`standard`, `genai`, `fallback`) and optional `X-StarNest-Fallback-Reason`. `GET /last-briefs` stores only the single final mission description returned.
