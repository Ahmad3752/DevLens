const API_URL = import.meta.env?.VITE_API_URL || (import.meta.env?.DEV ? "http://127.0.0.1:8000" : "");
const JOB_RESULT_LIMIT = 50;
const SCORE_ATTEMPTS = 3;

async function requestJson(path, fallbackMessage, init) {
  const response = await fetch(`${API_URL}${path}`, init);
  // Hosting proxies answer with HTML error pages while the server is starting or down.
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    throw new Error(typeof data?.detail === "string" ? data.detail : fallbackMessage);
  }
  return data;
}

export async function fetchRoles() {
  const data = await requestJson("/roles", "Could not load roles");
  return Array.isArray(data.roles) ? data.roles.map((item) => [item.key, item.label]) : [];
}

export function startUpload(file, role) {
  const body = new FormData();
  body.append("file", file);
  body.append("target_role", role);
  return requestJson("/candidates/upload/start", "Upload failed", { method: "POST", body });
}

export function fetchStatus(candidateId) {
  return requestJson(`/candidates/${candidateId}/status`, "Status request failed");
}

export async function fetchScores(candidateId, wait = delay) {
  let lastError = null;
  for (let attempt = 1; attempt <= SCORE_ATTEMPTS; attempt += 1) {
    try {
      return await requestJson(`/candidates/${candidateId}/scores`, "Could not load scores");
    } catch (err) {
      lastError = err;
      if (attempt < SCORE_ATTEMPTS) await wait(350 * (2 ** (attempt - 1)));
    }
  }
  throw new Error(`${lastError?.message || "Could not load scores"} Try again from the results panel.`);
}

export function fetchJobs(candidateId) {
  return requestJson(`/candidates/${candidateId}/jobs?limit=${JOB_RESULT_LIMIT}`, "Could not load relevant jobs.");
}

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
