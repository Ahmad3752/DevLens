import { useEffect, useState } from "react";

import { fetchJobs } from "../api.mjs";

const EMPTY = { status: "idle", jobs: [], error: "", cacheStatus: "", metadata: null };

export function useCandidateJobs(candidateId) {
  const [jobsState, setJobsState] = useState(EMPTY);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    if (!candidateId) return undefined;
    let cancelled = false;

    async function loadJobs() {
      setJobsState((current) => ({ ...current, status: "loading", error: "" }));
      try {
        const data = await fetchJobs(candidateId);
        if (cancelled) return;
        setJobsState({
          status: "success",
          jobs: Array.isArray(data.jobs) ? data.jobs : [],
          error: "",
          cacheStatus: data.cache_status || "",
          metadata: data.metadata || null,
        });
      } catch (err) {
        if (!cancelled) setJobsState({ ...EMPTY, status: "error", error: err.message || "Could not load relevant jobs." });
      }
    }

    loadJobs();
    return () => {
      cancelled = true;
    };
  }, [candidateId, refreshKey]);

  return { jobsState, refresh: () => setRefreshKey((value) => value + 1) };
}
