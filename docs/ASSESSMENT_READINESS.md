# StarNest — Assessment Readiness & GenAI Architecture Evaluation (M06)

**Date:** 2026-12-17
**Current Readiness Classification:** `CONDITIONAL_READINESS` *(Code, backend verification, security review, and headless layout verification complete; candidate manual interactive browser walkthrough, recorded webcam demo video, and GitHub push remain pending.)*

---

## 1. Official Evaluation Criteria Readiness Matrix

| Criterion (Weight) | Actual Evidence | Verification Performed | Remaining Gap | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| **Requirement coverage (26%)** | `FR-01`–`FR-06` implemented; `FR-07` UI implemented (`app/services/`, `app/schemas.py`, `app/main.py`, `frontend/`, `README.md`) | `297` automated tests + live Uvicorn verification of `AC-01`–`AC-06` | Interactive browser click confirmation of `FR-07` (`NOT_VERIFIED` via MCP) | Complete the 5-step manual browser checklist |
| **Technical explanation (18%)** | `docs/ARCHITECTURE.md`, `docs/DEVELOPMENT_LOG.md`, `docs/ASSESSMENT_READINESS.md` | Documented `HTTP 400` override, `mode="before"` validation, `deque(maxlen=5)`, and NLG trade-offs | Candidate personal walkthrough rehearsal | Review beginner explanations & Q&A before recording demo |
| **Code quality & architecture (16%)** | Modular separation (`mission_catalog.py`, `generator.py`, `history.py`, `schemas.py`, `main.py`, separated `frontend/` files) | `ruff check .` (`All checks passed!`), `ruff format --check .` (`20 files already formatted`), code review | None identified in backend/frontend scope | Keep structure clean; avoid overengineering |
| **Code walkthrough (10%)** | Concise functions with docstrings and type hints; single-file generator and thin FastAPI routes | Verified readable module boundaries in `app/main.py` and `app/services/` | 1–2 minute recorded webcam walkthrough video not yet filmed | Rehearse walking through `generator.py`, `schemas.py`, `history.py`, and `main.py` |
| **Testing (9%)** | `tests/` suite (`297 passed`, `98%` backend statement+branch coverage, RED/GREEN TDD evidence, clean-install repro) | `pytest --cov=app --cov-branch`, temp-venv reproducibility run | Interactive JS click/clipboard/network-failure tests not automated | Execute manual interactive browser checklist |
| **Security & correctness (7%)** | Strict validation (`bool`/`float`/extra-field rejection), `textContent` rendering, zero secrets, static containment | `docs/SECURITY_REVIEW.md`, `Select-String` scan, `test_api_error_safety_*`, `test_static_serving_*` | `pip-audit` CVE scan not run (not installed in `.venv`) | Note `pip-audit` limitation honestly or run `pip-audit` if desired |
| **Documentation & README (5%)** | `README.md` + `docs/` (`REQUIREMENTS.md`, `ARCHITECTURE.md`, `FINAL_TEST_REPORT.md`, `SECURITY_REVIEW.md`, `AI_USAGE_LOG.md`) | Commands and URLs tested against local workspace | Candidate human review sign-off pending in `AI_USAGE_LOG.md` | Candidate reviews docs, updates human review status, and verifies README end-to-end |
| **Git hygiene (5%)** | Clean `main` branch with incremental TDD/feat/fix/docs commits | `git status` clean, `git diff --cached --check` clean on every commit | Remote GitHub repository not created/pushed yet | Create public GitHub repo and push `main` after final review |
| **UX & polish (4%)** | Refined dark space-themed bento dashboard, inline SVG terrain icons, desktop/tablet/mobile responsive layout | Headless Chrome/Edge renders (`1280x800`, `1440x900`, `768x1024`, `480x844`) | `390px` interactive mobile viewport & hover/copy feedback not interactively clicked | Check `390x844` in browser DevTools during manual walkthrough |

---

## 2. GenAI Architecture Assessment (M06-I)

StarNest is categorized under AI/ML & GenAI, while its current implementation uses **dynamic rule-based natural language generation (NLG)**—**not an LLM**.

| Evaluation Dimension | Option A: Current Offline Template Engine | Option B: LLM-Only Generation | Option C: Hybrid (Deterministic Core + Optional LLM Polish) |
| :--- | :--- | :--- | :--- |
| **Assessment relevance** | Moderate (classic structured NLG; honest if explained clearly) | High (directly uses an LLM) | High (demonstrates GenAI + deterministic guardrails) |
| **Generation diversity** | Finite combinatorial (`288` for `desert/3`; `1,152` others) | Very High | Very High when enabled; `288`/`1,152` offline fallback |
| **Reliability** | **100% deterministic & offline** | Fails on network/rate-limit outages | **100% reliable** via automatic deterministic fallback |
| **Exact acceptance criteria (`AC-01`)** | **100% guaranteed** | Risky (LLM may paraphrase away exact strings) | **100% guaranteed** (deterministic verification + fallback) |
| **API key management** | None required | Mandatory key/secrets risk | Optional env var (`STARNEST_LLM_API_KEY`); never required |
| **Cost** | \$0 | Per-request token cost | \$0 default |
| **Testing complexity** | Very Low (`297` fast offline tests) | High (flaky/mock-heavy) | Low-Medium (core tested offline; adapter mocked) |
| **External dependency failures** | None | Hard failure on timeout/quota | Non-fatal (gracefully falls back to Option A) |
| **Candidate explainability** | **Excellent** (line-by-line in 1–2 min) | Opaque prompt/API behavior | Very Good (explain deterministic baseline + extension hook) |
| **Submission deadline fit** | **Ready immediately** | Risky within 6h time-box | Only safe if strictly optional & deferred/isolated |

### Recommendation
- **Final Recommendation for Submission:** Retain the **verified offline dynamic rule-based engine (`Option A`)** as the complete, zero-risk core for this six-hour assessment, and be completely transparent in the README and demo video that it uses rule-based NLG rather than an LLM.
- **Separately Scoped Optional Hybrid Proposal (If Authorized Later as M07):**
  1. Add an optional disabled-by-default adapter `app/services/llm_enhancer.py` gated behind an explicit environment variable (e.g., `STARNEST_ENABLE_LLM=true` + API key).
  2. Pass the deterministic `generate_mission_brief(...)` output as ground truth to optionally polish phrasing, then verify required phrases (`"rescue the stranded rover"`, `"level 3 challenges"`) are preserved; on any failure, timeout, or missing phrase, fall back immediately to the deterministic brief.
  3. Test with mocked HTTP responses only so offline `pytest` never depends on live API calls.
