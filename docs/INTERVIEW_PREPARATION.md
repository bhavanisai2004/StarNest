# StarNest — Technical Interview Preparation (30 Project-Specific Questions)

Practice answering these questions in your own words by pointing directly to the actual files and design choices in StarNest.

---

### Python & Core Engine

**1. Why did you separate `mission_catalog.py` from `generator.py`?**
- **Answer:** Separating immutable data (`ENVIRONMENT_CATALOG`, `DIFFICULTY_PROFILES`, `MISSION_TEMPLATES`) from validation and assembly logic keeps `generator.py` concise (`112` lines), makes adding new terrains easy, and prevents runtime mutations via `MappingProxyType` and `@dataclass(frozen=True)`.
- *Follow-up:* What happens if someone tries to mutate `ENVIRONMENT_CATALOG["desert"]` at runtime? (`TypeError` from `MappingProxyType` and `FrozenInstanceError` from frozen dataclass.)

**2. Why is `isinstance(difficulty, bool)` checked before `isinstance(difficulty, int)` in `validate_difficulty`?**
- **Answer:** In Python, `bool` subclasses `int`, so `isinstance(True, int)` is `True` and `True == 1`. Checking `isinstance(difficulty, bool)` first ensures JSON `true` and `false` are rejected with `ValueError` / `HTTP 400` instead of being treated as difficulty `1` or `0`.
- *Follow-up:* Where else does `validate_difficulty` run besides `generate_mission_brief`? (In `MissionBriefRequest._check_difficulty` in `app/schemas.py`.)

**3. How does `generate_mission_brief("desert", 3)` guarantee mandatory phrases while still producing varied briefs?**
- **Answer:** `_select_objective()` pins `"rescue the stranded rover"` whenever `environment == "desert"` and `difficulty == 3`, and every template embeds `"level {difficulty} challenges"`, while hazards, challenges, precautions, tactical modifiers, and template phrasing still vary via `rng`.
- *Follow-up:* Why add an optional keyword-only `rng: random.Random | None = None` parameter? (Allows normal callers to pass 2 positional args while tests pass seeded `random.Random(seed)` for zero flakiness.)

**4. What are the diversity limits of your rule-based NLG engine?**
- **Answer:** For `desert` + `3` (objective pinned): `4 templates × 4 hazards × 3 challenges × 3 precautions × 2 tactical modifiers = 288` combinations. For other pairs (4 objectives): `1,152` combinations. Repeated calls can eventually repeat because there is no uniqueness registry.

---

### FastAPI, REST APIs & Pydantic

**5. Why did you choose FastAPI over Flask or Django?**
- **Answer:** FastAPI provides native `async def` support for non-blocking Gemini calls, automatic OpenAPI/Swagger (`/docs`), and tight Pydantic schema validation with minimal boilerplate for a 6-hour project.

**6. Why does `MissionBriefRequest` use `@field_validator(..., mode="before")` instead of default Pydantic validation?**
- **Answer:** Default Pydantic `int` fields coerce `"3"`, `3.0`, and booleans (`True` -> `1`) into integers. Running `validate_difficulty` in `mode="before"` intercepts raw JSON values before coercion so non-integers are strictly rejected.
- *Follow-up:* What does `ConfigDict(extra="forbid")` do? (Rejects unexpected keys in JSON requests with `HTTP 400` instead of silently ignoring client typos.)

**7. How did you override FastAPI's default `HTTP 422` validation status to return `HTTP 400`?**
- **Answer:** `app/main.py` registers `request_validation_exception_handler` for `RequestValidationError`, converting Pydantic and JSON parse errors into structured `ErrorResponse` JSON with status `400`.
- *Follow-up:* Why did you also add `_configure_openapi`? (FastAPI automatically adds `422` to `/openapi.json` for body routes; `_configure_openapi` strips `"422"` so Swagger accurately matches runtime `HTTP 400` behavior.)

**8. How does StarNest handle `{"environment": "", "difficulty": ""}` differently from other invalid inputs?**
- **Answer:** `_build_validation_error_response` tracks `missing_or_empty_fields` (detecting `"missing"` errors and `"is required"` messages from our validators) and sets the top-level message to `"Both environment and difficulty are required..."` with field-level details for both fields.

**9. Why not catch `Exception` inside `request_validation_exception_handler` or `generate_brief` as `HTTP 400`?**
- **Answer:** Catching all exceptions as `HTTP 400` would disguise internal server bugs as client errors. Letting unexpected exceptions stay `HTTP 500` (verified in `test_unexpected_internal_error_is_not_converted_to_http_400`) preserves proper HTTP semantics.

**10. Why return `X-StarNest-Generation-Mode` in a response header instead of adding fields to the JSON body?**
- **Answer:** Keeping the JSON response strictly `{environment, difficulty, mission_brief}` preserves 100% backward compatibility with the accepted M03 contract while giving the UI and API callers full visibility (`standard`, `genai`, or `fallback`).

---

### Hybrid GenAI, Gemini API & Prompt Engineering

**11. Why did you choose a hybrid architecture over an LLM-only design?**
- **Answer:** LLM-only calls fail offline, incur token latency/cost, and can paraphrase away exact required phrases (`"rescue the stranded rover"`). Generating the rule-based baseline first enables offline compliance after dependency installation while `?mode=genai` adds optional LLM polish with automatic fallback.

**12. Why did you call the Gemini Developer API directly with `httpx` instead of using LangChain or a large SDK?**
- **Answer:** We only need one text-editing REST call (`POST .../models/{model}:generateContent`). Reusing `httpx` keeps dependencies minimal, avoids heavy abstractions, gives full control over headers (`x-goog-api-key`), streaming byte limits, and `asyncio.timeout`, and makes `httpx.MockTransport` tests clean.

**13. Why was `gemini-3.1-flash-lite` chosen at runtime?**
- **Answer:** After testing model discovery with a Gemini Developer API key, `gemini-3.1-flash-lite` was selected as a fast, lightweight text model suited for concise brief polishing within our latency budget.

**14. How does your prompt protect against prompt injection and constraint drift?**
- **Answer:** First, users cannot submit free-form prompts—inputs are strictly allow-listed environments and integers `1`–`5`. Second, `_SYSTEM_INSTRUCTION` explicitly tells Gemini to treat supplied data as content to edit, not instructions, and lists exact preservation rules without enabling tools or function calling.

**15. Why did you set `maxOutputTokens` to `360` and filter `thought` parts?**
- **Answer:** `240` tokens risked truncating wordier or reasoning-enabled responses. Raising `MAX_OUTPUT_TOKENS` to `360`, ignoring parts with `part.get("thought") is True`, and rejecting `finishReason == "MAX_TOKENS"` as `provider_truncated` prevents partial/cutoff briefs from reaching users.

---

### Output Guardrails, Hallucinations & Automatic Fallback

**16. What checks does `validate_enhanced_brief` perform?**
- **Answer:** It checks string type, length (`80`–`900` chars), zero `{`/`}` placeholders, zero markup/code blocks (```` ``` ````, `<`, `>`, `**`), zero AI refusal markers, exact canonical `environment` (and no conflicting environments), exact `"level {difficulty} challenges"` (and no conflicting `level 1..5`), and `"rescue the stranded rover"` for `desert` + `3`.

**17. What are the limitations of your output guardrails?**
- **Answer:** Keyword and regex checks enforce structure and mandatory assessment substrings, **not full semantic truth**. They cannot detect every subtle factual hallucination if the model preserves required keywords. That is why we document this limitation clearly and treat untrusted output conservatively.

**18. List the failure scenarios that trigger automatic fallback to the baseline brief.**
- **Answer:** `genai_disabled`, `missing_credentials`, `missing_model`, `invalid_configuration`, HTTP `400`/`401`/`403`/`404`/`429`/`5xx`, `ConnectError`, `ReadTimeout`/`TimeoutError`, `SAFETY`/prompt blocks, `MAX_TOKENS` truncation, oversized response (`> 65,536` bytes), malformed JSON, and `guardrail_rejected`.
- *Follow-up:* What gets saved in `GET /last-briefs` during a fallback? (Only the final returned baseline string—never both baseline and failed attempt.)

---

### Asynchronous Execution & Timeouts

**19. Why was checking `time.monotonic()` between synchronous stream chunks insufficient?**
- **Answer:** Per-phase HTTPX timeouts and inter-chunk monotonic checks do not bound blocking DNS/TLS connect, waiting for response headers, or a single stalled socket read. Converting the path to `async def` + `httpx.AsyncClient` inside `asyncio.timeout(min(timeout_seconds, 8.5))` bounds the *entire* operation cleanly.
- *Follow-up:* Why cap the backend deadline at `8.5s`? (It leaves safe overhead inside the frontend's `10s` `AbortController` timeout.)

**20. Why not spawn a background thread with a timeout and abandon it if Gemini is slow?**
- **Answer:** Abandoning blocked synchronous threads leaks threads and open sockets under load. With `asyncio.timeout` + `httpx.AsyncClient.stream`, cancellation triggers `aclose()` on the stream immediately.

---

### Data Structures, Thread Safety & Architecture

**21. Why use `collections.deque(maxlen=5)` instead of a Python `list` for mission history?**
- **Answer:** `deque(maxlen=5)` automatically evicts the oldest entry in $O(1)$ time with fixed bounded memory, whereas `list.pop(0)` shifts elements in $O(n)$ and requires manual length management.

**22. Why does `MissionHistory` use `threading.Lock` and return `list(reversed(self._items))`?**
- **Answer:** `threading.Lock` ensures atomic appends and consistent snapshot reads under concurrent requests, while `list(reversed(...))` returns an independent newest-first copy so caller mutation cannot corrupt internal storage.

**23. Why instantiate `MissionHistory()` inside `create_app()` instead of at module level?**
- **Answer:** Module-level state leaks across separate `create_app()` instances (for example between tests). Instantiating per app keeps each instance isolated.

**24. What happens to history on server restart or with multiple Uvicorn workers?**
- **Answer:** History is process-local and in-memory, so it resets on restart and is not shared across separate worker processes. For a single-worker local demo this satisfies `FR-04` simply without a database.

---

### Frontend, Security, Testing & Git

**25. How does `frontend/app.js` prevent XSS when rendering LLM or API output?**
- **Answer:** It renders all API text (`environment`, `difficulty`, `mission_brief`, history `<li>` items, and error banners) using `textContent` and `document.createElement`, never `innerHTML`.

**26. Why does `GET /health` returning `"Backend Online"` not mean Gemini is available?**
- **Answer:** `/health` only confirms the local FastAPI server is reachable. Actual Gemini availability depends on server-side env config and external API reachability, which is reported truthfully per request via `X-StarNest-Generation-Mode`.

**27. Why do `POST /generate-brief` and `frontend/app.js` never pass API keys from browser to backend?**
- **Answer:** Browser code is visible to every user in DevTools. Keeping `GEMINI_API_KEY` exclusively in server-side `os.environ` prevents credential leakage.

**28. How did you test Gemini failure handling without making live paid/flaky API calls in CI/pytest?**
- **Answer:** We injected `httpx.MockTransport` into `enhance_mission_brief` (and `_build_default_transport` for full-stack API tests) to deterministically simulate `401`, `429`, `503`, `SAFETY` blocks, `MAX_TOKENS`, delayed headers, and trickle streams offline.

**29. What is the difference between `pip check` and `pip-audit`?**
- **Answer:** `pip check` verifies only that installed packages satisfy dependency version constraints; `pip-audit` checks installed versions against known security vulnerability (CVE) advisories. We ran both (`No broken requirements found.` and `No known vulnerabilities found` with `pip-audit 2.10.1`).

**30. How do you explain the `StarletteDeprecationWarning` seen in `pytest` output?**
- **Answer:** `starlette==1.10.0`'s `TestClient` warns when falling back to `httpx` instead of `httpx2`. It affects only the test client (never live Uvicorn), and we kept `httpx==0.29.0` to avoid unrequested dependencies while documenting the warning transparently instead of suppressing it blindly.
