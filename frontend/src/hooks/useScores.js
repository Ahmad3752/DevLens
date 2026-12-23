import { useCallback, useEffect, useRef, useState } from "react";

import { fetchScores } from "../api.mjs";

const EMPTY = { state: "idle", result: null, error: "" };

export function useScores(jobStatus) {
  const [scores, setScores] = useState(EMPTY);
  const latestRequest = useRef(0);
  const completedId = jobStatus?.status === "complete" ? jobStatus.candidate_id : "";

  const load = useCallback(async (candidateId) => {
    latestRequest.current += 1;
    const request = latestRequest.current;
    // A newer upload or retry makes this reply stale.
    const settle = (next) => {
      if (request === latestRequest.current) setScores(next);
    };

    settle({ ...EMPTY, state: "loading" });
    try {
      settle({ ...EMPTY, state: "success", result: await fetchScores(candidateId) });
    } catch (err) {
      settle({ ...EMPTY, state: "error", error: err.message || "Scores could not be loaded." });
    }
  }, []);

  const reset = useCallback(() => {
    latestRequest.current += 1;
    setScores(EMPTY);
  }, []);

  useEffect(() => {
    if (completedId) load(completedId);
  }, [completedId, load]);

  return { ...scores, reset, retry: () => load(completedId) };
}
