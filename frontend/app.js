(() => {
  const REQUEST_TIMEOUT_MS = 10000;
  const MAX_HISTORY_DISPLAY = 5;

  const form = document.getElementById("mission-form");
  const generateBtn = document.getElementById("generate-btn");
  const formError = document.getElementById("form-error");

  const connectionBadge = document.getElementById("connection-badge");
  const connectionText = document.getElementById("connection-text");

  const resultEmpty = document.getElementById("result-empty");
  const resultContent = document.getElementById("result-content");
  const resultEnvironment = document.getElementById("result-environment");
  const resultDifficulty = document.getElementById("result-difficulty");
  const resultMode = document.getElementById("result-mode");
  const fallbackNote = document.getElementById("fallback-note");
  const resultBrief = document.getElementById("result-brief");
  const copyBtn = document.getElementById("copy-btn");
  const copyStatus = document.getElementById("copy-status");

  const historyCount = document.getElementById("history-count");
  const historyError = document.getElementById("history-error");
  const historyEmpty = document.getElementById("history-empty");
  const historyList = document.getElementById("history-list");
  const refreshHistoryBtn = document.getElementById("refresh-history-btn");

  let isSubmitting = false;
  let activeBriefText = "";

  async function fetchJson(url, options = {}) {
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

    try {
      const response = await window.fetch(url, {
        ...options,
        signal: controller.signal,
      });

      let payload = null;
      try {
        payload = await response.json();
      } catch {
        payload = null;
      }

      return { response, payload };
    } finally {
      window.clearTimeout(timeoutId);
    }
  }

  function showFormError(message) {
    formError.textContent = message;
    formError.hidden = false;
  }

  function clearFormError() {
    formError.textContent = "";
    formError.hidden = true;
  }

  function setConnectionStatus(state, label) {
    connectionBadge.classList.remove("status-checking", "status-online", "status-offline");
    connectionBadge.classList.add(`status-${state}`);
    connectionText.textContent = label;
  }

  async function checkBackendHealth() {
    try {
      const { response, payload } = await fetchJson("/health", { method: "GET" });
      if (response.ok && payload && payload.status === "ok") {
        setConnectionStatus("online", "Backend Online");
        return;
      }
      setConnectionStatus("offline", "Backend Unavailable");
    } catch {
      setConnectionStatus("offline", "Backend Offline");
    }
  }

  function formatApiError(response, payload) {
    if (response.status === 400 && payload && typeof payload.message === "string") {
      if (Array.isArray(payload.details) && payload.details.length > 0) {
        const detailText = payload.details
          .map((item) => (item && typeof item.message === "string" ? item.message : ""))
          .filter(Boolean)
          .join(" ");
        return detailText ? `${payload.message} ${detailText}` : payload.message;
      }
      return payload.message;
    }

    if (response.status >= 500) {
      return "The mission generator encountered a temporary server error. Please try again.";
    }

    return "Unable to process the mission request right now. Please try again.";
  }

  function formatGenerationMode(modeHeader) {
    if (modeHeader === "genai") {
      return { label: "Gemini enhanced", isFallback: false };
    }
    if (modeHeader === "fallback") {
      return { label: "Offline fallback", isFallback: true };
    }
    return { label: "Rule-based generated", isFallback: false };
  }

  function renderMissionResult(data, modeHeader, fallbackReason) {
    activeBriefText = data.mission_brief;
    resultEnvironment.textContent = data.environment;
    resultDifficulty.textContent = `Difficulty Level ${data.difficulty}`;

    const modeMeta = formatGenerationMode(modeHeader);
    resultMode.textContent = modeMeta.label;
    resultMode.classList.toggle("meta-badge-fallback", modeMeta.isFallback);

    if (modeMeta.isFallback) {
      const reasonSuffix = fallbackReason ? ` (${fallbackReason.replace(/_/g, " ")})` : "";
      fallbackNote.textContent =
        `Gemini enhancement unavailable${reasonSuffix}; served verified rule-based brief.`;
      fallbackNote.hidden = false;
    } else {
      fallbackNote.textContent = "";
      fallbackNote.hidden = true;
    }

    resultBrief.textContent = data.mission_brief;

    resultEmpty.hidden = true;
    resultContent.hidden = false;
    copyBtn.disabled = false;
    copyStatus.textContent = "";
  }

  function renderHistory(items) {
    historyError.textContent = "";
    historyError.hidden = true;

    while (historyList.firstChild) {
      historyList.removeChild(historyList.firstChild);
    }

    const validItems = items.filter((entry) => typeof entry === "string" && entry.trim().length > 0);
    historyCount.textContent = `${validItems.length} / ${MAX_HISTORY_DISPLAY}`;

    if (validItems.length === 0) {
      historyList.hidden = true;
      historyEmpty.hidden = false;
      return;
    }

    validItems.forEach((brief) => {
      const li = document.createElement("li");
      li.className = "history-item";
      li.textContent = brief;
      historyList.appendChild(li);
    });

    historyEmpty.hidden = true;
    historyList.hidden = false;
  }

  async function loadHistory() {
    refreshHistoryBtn.disabled = true;
    try {
      const { response, payload } = await fetchJson("/last-briefs", { method: "GET" });
      if (!response.ok || !Array.isArray(payload)) {
        throw new Error("Invalid history response");
      }
      renderHistory(payload);
    } catch {
      historyError.textContent =
        "Unable to load recent mission history from the backend. Click Refresh to retry.";
      historyError.hidden = false;
    } finally {
      refreshHistoryBtn.disabled = false;
    }
  }

  function getSelectedRadioValue(name) {
    const selected = form.querySelector(`input[name="${name}"]:checked`);
    return selected ? selected.value : "";
  }

  function setSubmittingState(submitting) {
    isSubmitting = submitting;
    generateBtn.disabled = submitting;
    generateBtn.setAttribute("aria-busy", submitting ? "true" : "false");
    generateBtn.textContent = submitting ? "Generating Brief..." : "Generate Mission Brief";
  }

  async function handleFormSubmit(event) {
    event.preventDefault();
    if (isSubmitting) {
      return;
    }

    clearFormError();
    copyStatus.textContent = "";

    const environment = getSelectedRadioValue("environment");
    const rawDifficulty = getSelectedRadioValue("difficulty");
    const selectedMode = getSelectedRadioValue("mode") === "genai" ? "genai" : "standard";

    if (!environment && !rawDifficulty) {
      showFormError("Please select both a planetary environment and a difficulty level (1–5).");
      return;
    }
    if (!environment) {
      showFormError("Please select a planetary environment before generating a mission brief.");
      return;
    }
    if (!rawDifficulty) {
      showFormError("Please select a difficulty level (1–5) before generating a mission brief.");
      return;
    }

    const difficulty = Number.parseInt(rawDifficulty, 10);
    if (!Number.isInteger(difficulty) || difficulty < 1 || difficulty > 5) {
      showFormError("Difficulty must be an integer between 1 and 5.");
      return;
    }

    setSubmittingState(true);

    try {
      const endpoint = `/generate-brief?mode=${encodeURIComponent(selectedMode)}`;
      const { response, payload } = await fetchJson(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ environment, difficulty }),
      });

      if (!response.ok) {
        showFormError(formatApiError(response, payload));
        return;
      }

      if (
        !payload ||
        typeof payload.environment !== "string" ||
        !Number.isInteger(payload.difficulty) ||
        typeof payload.mission_brief !== "string" ||
        !payload.mission_brief.trim()
      ) {
        showFormError("Received an unexpected response format from the backend.");
        return;
      }

      const modeHeader = response.headers.get("X-StarNest-Generation-Mode");
      const fallbackReason = response.headers.get("X-StarNest-Fallback-Reason");
      renderMissionResult(payload, modeHeader, fallbackReason);
      setConnectionStatus("online", "Backend Online");
      await loadHistory();
    } catch (error) {
      if (error && error.name === "AbortError") {
        showFormError("The request timed out while waiting for the mission generator.");
      } else {
        showFormError(
          "Could not reach the StarNest backend. Ensure the server is running and try again."
        );
        setConnectionStatus("offline", "Backend Offline");
      }
    } finally {
      setSubmittingState(false);
    }
  }

  async function handleCopyBrief() {
    if (!activeBriefText) {
      return;
    }

    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        await navigator.clipboard.writeText(activeBriefText);
        copyStatus.textContent = "Mission brief copied to clipboard.";
        return;
      } catch {
        // Fall back to legacy selection copy if clipboard permission fails.
      }
    }

    const tempArea = document.createElement("textarea");
    tempArea.value = activeBriefText;
    tempArea.setAttribute("readonly", "");
    tempArea.style.position = "fixed";
    tempArea.style.opacity = "0";
    document.body.appendChild(tempArea);
    tempArea.select();

    try {
      const copied = document.execCommand("copy");
      copyStatus.textContent = copied
        ? "Mission brief copied to clipboard."
        : "Automatic copy is unavailable in this browser. Please select and copy the brief text manually.";
    } catch {
      copyStatus.textContent =
        "Automatic copy is unavailable in this browser. Please select and copy the brief text manually.";
    } finally {
      document.body.removeChild(tempArea);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    form.addEventListener("submit", handleFormSubmit);
    form.addEventListener("change", clearFormError);
    copyBtn.addEventListener("click", handleCopyBrief);
    refreshHistoryBtn.addEventListener("click", loadHistory);

    checkBackendHealth();
    loadHistory();
  });
})();
