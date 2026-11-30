/**
 * Resumed AI - API client.
 *
 * One function per backend endpoint. All errors throw ApiError so
 * the caller has a single way to handle failures.
 */
const API_BASE = "http://127.0.0.1:8000";
class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}
async function _parseError(response) {
  let code = "unknown";
  let message = `HTTP ${response.status}`;
  try {
    const body = await response.json();
    if (body && body.error) {
      code = body.error.code || code;
      message = body.error.message || message;
    } else if (body && body.detail) {
      message = typeof body.detail === "string"
        ? body.detail
        : JSON.stringify(body.detail);
    }
  } catch (_) {
    // Not JSON - leave defaults
  }
  return new ApiError(response.status, code, message);
}
async function _jsonRequest(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    throw await _parseError(response);
  }
  return response.json();
}
/**
 * POST /api/v1/resumes/upload
 * @param {File} file
 * @returns {Promise<{resume_id: string, file_type: string, size_bytes: number, text_preview: string, text_length: number, char_count: number}>}
 */
async function uploadResume(file) {
  const form = new FormData();
  form.append("file", file);
  return _jsonRequest(`${API_BASE}/api/v1/resumes/upload`, {
    method: "POST",
    body: form,
  });
}
/**
 * POST /api/v1/analysis
 * @param {string} resumeId
 * @param {string} jdText
 * @returns {Promise<{report: object, resume: object, jd: object}>}
 */
async function analyzeResume(resumeId, jdText) {
  return _jsonRequest(`${API_BASE}/api/v1/analysis`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ resume_id: resumeId, jd_text: jdText }),
  });
}
/**
 * GET /api/v1/templates
 * @returns {Promise<Array<{id: string, name: string, description: string}>>}
 */
async function listTemplates() {
  return _jsonRequest(`${API_BASE}/api/v1/templates`, { method: "GET" });
}
/**
 * POST /api/v1/optimize
 * @param {string} resumeId
 * @param {string} jdText
 * @param {string} templateId
 * @returns {Promise<object>} the OptimizeResponse
 */
async function optimizeResume(resumeId, jdText, templateId) {
  return _jsonRequest(`${API_BASE}/api/v1/optimize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      resume_id: resumeId,
      jd_text: jdText,
      template_id: templateId,
    }),
  });
}
/**
 * Build the download URL for the optimized resume.
 * @param {string} resumeId
 * @param {"pdf"|"docx"} format
 * @returns {string}
 */
function downloadUrl(resumeId, format) {
  return `${API_BASE}/api/v1/download/${encodeURIComponent(resumeId)}?format=${format}`;
}
/**
 * GET /health - check if the backend is running.
 * @returns {Promise<{status: string}>}
 */
async function healthCheck() {
  return _jsonRequest(`${API_BASE}/health`, { method: "GET" });
}