import { useEffect, useState } from "react";

import { fetchStatus, startUpload } from "../api.mjs";
import {
  DEFAULT_STAGES,
  LOST_RUN_MESSAGE,
  isRunning,
  lostRunStatus,
  pollStatus,
  uploadFailedStatus,
  uploadingStatus,
} from "../pipeline.mjs";

export function usePipeline() {
  const [jobStatus, setJobStatus] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [pollError, setPollError] = useState("");

  const running = isRunning(jobStatus);
  const candidateId = jobStatus?.candidate_id;

  useEffect(() => {
    if (!candidateId || !running) return undefined;
    return pollStatus(() => fetchStatus(candidateId), {
      onStatus(status) {
        setPollError("");
        if (status.status === "not_found") {
          setJobStatus(lostRunStatus);
          setError(LOST_RUN_MESSAGE);
          return;
        }
        setJobStatus(status);
        if (status.status === "error") setError(status.error_message || "CV scoring failed.");
      },
      onError(err) {
        setPollError(err.message || "Could not read pipeline status.");
      },
    });
  }, [candidateId, running]);

  async function start(file, role) {
    setError("");
    setPollError("");
    setSubmitting(true);
    setJobStatus(uploadingStatus());
    try {
      setJobStatus(await startUpload(file, role));
    } catch (err) {
      const message = err.message || "CV upload failed.";
      setJobStatus(uploadFailedStatus(message));
      setError(message);
    } finally {
      setSubmitting(false);
    }
  }

  return {
    jobStatus,
    stages: jobStatus?.stages?.length ? jobStatus.stages : DEFAULT_STAGES,
    submitting,
    isProcessing: Boolean(candidateId && running),
    error: error || pollError,
    setError,
    start,
  };
}
