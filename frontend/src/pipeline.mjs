export const DEFAULT_STAGES = [
  { key: "cv_upload", label: "CV Upload", status: "idle", message: "Waiting for CV upload." },
  { key: "extraction", label: "Extraction Agent", status: "idle", message: "Waiting for extraction agent." },
  { key: "scoring", label: "Scoring Agent", status: "idle", message: "Waiting to score all categories." },
  { key: "summarizer", label: "Summarizer Agent", status: "idle", message: "Waiting to prepare the final summary." },
  { key: "results_ready", label: "Results Ready", status: "idle", message: "Waiting for final results." },
];

export const LOST_RUN_MESSAGE = "This scoring run is no longer available, most likely because the server restarted. Please upload the CV again.";

const MAX_UPLOAD_MB = 10;

export function isRunning(jobStatus) {
  return ["queued", "processing"].includes(jobStatus?.status);
}

export function validateFile(file) {
  if (!file) return "Please choose a PDF CV first.";
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) return `The PDF is larger than the ${MAX_UPLOAD_MB} MB limit.`;
  return "";
}

export function uploadingStatus() {
  return withUploadStage("processing", { status: "in_progress", message: "Receiving CV upload." });
}

export function uploadFailedStatus(message) {
  return withUploadStage("error", { status: "error", message });
}

function withUploadStage(status, change) {
  return {
    status,
    stages: DEFAULT_STAGES.map((stage) => (stage.key === "cv_upload" ? { ...stage, ...change } : stage)),
  };
}

// The server forgets a run when its disk is wiped by a restart, so polling would never see it finish.
export function lostRunStatus(previous) {
  const stages = previous?.stages?.length ? previous.stages : DEFAULT_STAGES;
  const stopped = stages.find((stage) => stage.status !== "completed")?.key;
  return {
    ...previous,
    status: "error",
    error_message: LOST_RUN_MESSAGE,
    stages: stages.map((stage) => (stage.key === stopped ? { ...stage, status: "error", message: LOST_RUN_MESSAGE } : stage)),
  };
}

// Each request starts only after the previous one settled, so a slow reply cannot overwrite a newer one.
export function pollStatus(fetchStatus, { onStatus, onError, intervalMs = 1000 }) {
  let stopped = false;
  let timer;

  async function tick() {
    try {
      const status = await fetchStatus();
      if (!stopped) onStatus(status);
    } catch (err) {
      if (!stopped) onError(err);
    }
    if (!stopped) timer = setTimeout(tick, intervalMs);
  }

  tick();
  return () => {
    stopped = true;
    clearTimeout(timer);
  };
}
