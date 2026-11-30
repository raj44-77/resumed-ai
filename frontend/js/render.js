/**
 * Resumed AI - DOM rendering functions.
 *
 * Each function takes a piece of data and updates the DOM. No fetch,
 * no business logic - just rendering. The caller (app.js) decides
 * when to render what.
 */
const SCREENS = ["screen-upload", "screen-analysis", "screen-result"];
/**
 * Show one screen, hide the others.
 * @param {string} screenId - one of SCREENS
 */
function showScreen(screenId) {
  for (const id of SCREENS) {
    const el = document.getElementById(id);
    if (el) {
      el.classList.toggle("active", id === screenId);
    }
  }
  window.scrollTo({ top: 0, behavior: "smooth" });
}
/**
 * Set a status message under a button.
 * @param {string} elementId
 * @param {string} message
 * @param {"info"|"success"|"error"} [kind]
 */
function setStatus(elementId, message, kind = "info") {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.textContent = message || "";
  el.classList.remove("status-info", "status-success", "status-error");
  if (message) {
    el.classList.add(`status-${kind}`);
  }
}
/**
 * Show a global error banner.
 * @param {string} message
 */
function showError(message) {
  const el = document.getElementById("global-error");
  if (!el) return;
  el.textContent = message;
  el.classList.remove("hidden");
}
/**
 * Hide the global error banner.
 */
function hideError() {
  const el = document.getElementById("global-error");
  if (!el) return;
  el.classList.add("hidden");
}
/**
 * Render the analysis report (screen 2).
 * @param {object} analysisResponse - {report, resume, jd}
 */
function renderAnalysis(analysisResponse) {
  const report = analysisResponse.report;
  // Score
  const scoreEl = document.getElementById("analysis-score");
  if (scoreEl) {
    scoreEl.textContent = String(report.overall_score);
    scoreEl.classList.remove("score-low", "score-mid", "score-high");
    if (report.overall_score >= 75) scoreEl.classList.add("score-high");
    else if (report.overall_score >= 50) scoreEl.classList.add("score-mid");
    else scoreEl.classList.add("score-low");
  }
  // Bullet lists
  _renderList("analysis-strengths", report.strengths);
  _renderList("analysis-weaknesses", report.weaknesses);
  _renderList("analysis-recommendations", report.recommendations);
  // Skill chips
  _renderChips("analysis-matched", report.matched_skills, "chip-matched");
  _renderChips("analysis-missing", report.missing_skills, "chip-missing");
}
/**
 * Render the template picker.
 * @param {Array<{id: string, name: string, description: string}>} templates
 * @param {string} [selectedId]
 */
function renderTemplatePicker(templates, selectedId) {
  const container = document.getElementById("template-list");
  if (!container) return;
  container.innerHTML = "";
  for (const tpl of templates) {
    const label = document.createElement("label");
    label.className = "template-option";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = "template";
    input.value = tpl.id;
    if (tpl.id === (selectedId || "classic_ats")) {
      input.checked = true;
    }
    const content = document.createElement("div");
    content.className = "template-content";
    const name = document.createElement("div");
    name.className = "template-name";
    name.textContent = tpl.name;
    const desc = document.createElement("div");
    desc.className = "template-desc";
    desc.textContent = tpl.description;
    content.appendChild(name);
    content.appendChild(desc);
    label.appendChild(input);
    label.appendChild(content);
    container.appendChild(label);
  }
}
/**
 * Get the currently selected template id.
 * @returns {string}
 */
function getSelectedTemplate() {
  const checked = document.querySelector('input[name="template"]:checked');
  return checked ? checked.value : "classic_ats";
}
/**
 * Render the optimized result (screen 3).
 * @param {object} optimizeResponse - the OptimizeResponse from the API
 */
function renderResult(optimizeResponse) {
  const ev = optimizeResponse.evidence;
  // Evidence counts
  const total = document.getElementById("evidence-total");
  const supported = document.getElementById("evidence-supported");
  const unsupported = document.getElementById("evidence-unsupported");
  if (total) total.textContent = String(ev.total_claims);
  if (supported) supported.textContent = String(ev.supported);
  if (unsupported) unsupported.textContent = String(ev.unsupported);
  // Verdict
  const verdict = document.getElementById("evidence-verdict");
  if (verdict) {
    verdict.textContent = ev.passed
      ? "All claims verified against your original resume."
      : `${ev.unsupported} claim(s) could not be verified. The resume was not modified to include them.`;
    verdict.classList.remove("verdict-ok", "verdict-warn");
    verdict.classList.add(ev.passed ? "verdict-ok" : "verdict-warn");
  }
  // Retry info
  const retry = document.getElementById("retry-info");
  if (retry) {
    if (optimizeResponse.retry_count > 1) {
      retry.textContent = `The optimizer was run ${optimizeResponse.retry_count} times to remove unsupported claims.`;
    } else {
      retry.textContent = "Optimized on the first attempt with no corrections needed.";
    }
  }
  // Preview - inject the template HTML directly
  const preview = document.getElementById("result-preview");
  if (preview) {
    preview.innerHTML = optimizeResponse.template_html || "";
  }
  // Download buttons
  _renderDownloadButtons(optimizeResponse);
}
/**
 * Render the list of available download formats.
 * @param {object} optimizeResponse
 */
function _renderDownloadButtons(optimizeResponse) {
  const container = document.getElementById("download-buttons");
  if (!container) return;
  container.innerHTML = "";
  const formats = optimizeResponse.download_formats || ["pdf"];
  for (const fmt of formats) {
    const url = downloadUrl(optimizeResponse.template.id, fmt); // placeholder - replaced below
  }
  // Build the URLs from the current resume id stored on the container
  const resumeId = container.dataset.resumeId || "";
  for (const fmt of formats) {
    const a = document.createElement("a");
    a.className = "download-button";
    a.href = downloadUrl(resumeId, fmt);
    a.textContent = `Download ${fmt.toUpperCase()}`;
    a.target = "_blank";
    a.rel = "noopener";
    container.appendChild(a);
  }
}
/**
 * Tell the render layer which resume id is current (for download links).
 * @param {string} resumeId
 */
function setCurrentResumeId(resumeId) {
  const container = document.getElementById("download-buttons");
  if (container) container.dataset.resumeId = resumeId;
}
// ---------------------------------------------------------------------------
// Internal helpers
// ---------------------------------------------------------------------------
function _renderList(elementId, items) {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.innerHTML = "";
  if (!items || items.length === 0) {
    const li = document.createElement("li");
    li.className = "muted";
    li.textContent = "(none)";
    el.appendChild(li);
    return;
  }
  for (const item of items) {
    const li = document.createElement("li");
    li.textContent = item;
    el.appendChild(li);
  }
}
function _renderChips(elementId, items, cssClass) {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.innerHTML = "";
  if (!items || items.length === 0) {
    const span = document.createElement("span");
    span.className = "muted";
    span.textContent = "(none)";
    el.appendChild(span);
    return;
  }
  for (const item of items) {
    const span = document.createElement("span");
    span.className = `chip ${cssClass}`;
    span.textContent = item;
    el.appendChild(span);
  }
}