import { AlertTriangle, Briefcase, Loader2, RefreshCw } from "lucide-react";

import { formatRole } from "../../format.mjs";
import { useCandidateJobs } from "../../hooks/useCandidateJobs.js";
import JobCard from "./JobCard.jsx";

export default function RelevantJobs({ candidateId, targetRole }) {
  const { jobsState, refresh } = useCandidateJobs(candidateId);
  const scrapingUnavailable = jobsState.metadata?.availability === "scraping_unavailable";

  return (
    <section className="jobs-dashboard">
      <header className="jobs-hero">
        <div>
          <p className="eyebrow">Relevant Jobs</p>
          <h2>{formatRole(targetRole)} roles</h2>
          <p>
            {scrapingUnavailable
              ? "Scraping not available yet"
              : jobsState.status === "success"
                ? `${jobsState.jobs.length} active role${jobsState.jobs.length === 1 ? "" : "s"} found`
                : "Active roles from Supabase"}
          </p>
        </div>
        <div className="jobs-hero-actions">
          {jobsState.cacheStatus && !scrapingUnavailable && <span className="cache-chip">Cache {jobsState.cacheStatus}</span>}
          {!scrapingUnavailable && (
            <button className="score-button score-button-muted" type="button" onClick={refresh}>
              <RefreshCw size={18} /> Refresh
            </button>
          )}
        </div>
      </header>

      <JobsResult state={jobsState} onRetry={refresh} />
    </section>
  );
}

function JobsResult({ state, onRetry }) {
  if (state.status === "loading" || state.status === "idle") {
    return (
      <section className="score-panel jobs-state-panel">
        <Loader2 className="spin" size={34} />
        <h3>Loading relevant jobs</h3>
        <p>Checking active Supabase jobs for the selected CV role.</p>
      </section>
    );
  }

  if (state.status === "error") {
    return (
      <section className="score-panel jobs-state-panel error-state">
        <AlertTriangle size={34} />
        <h3>Jobs are not available right now</h3>
        <p>{state.error}</p>
        <button className="score-button score-button-primary" type="button" onClick={onRetry}>
          <RefreshCw size={18} /> Retry
        </button>
      </section>
    );
  }

  if (state.metadata?.availability === "scraping_unavailable") {
    const supportedRoles = Array.isArray(state.metadata.supported_roles) ? state.metadata.supported_roles : [];
    return (
      <section className="score-panel jobs-state-panel jobs-unavailable-panel">
        <Briefcase size={34} />
        <h3>Data Scientist jobs are not being scraped yet</h3>
        <p>{state.metadata.message || "Try another scraped role. Data Scientist job scraping will be added soon."}</p>
        {!!supportedRoles.length && (
          <div className="jobs-role-suggestions" aria-label="Scraped job roles">
            {supportedRoles.map((role) => (
              <span key={role.key || role.label}>{role.label || formatRole(role.key)}</span>
            ))}
          </div>
        )}
      </section>
    );
  }

  if (!state.jobs.length) {
    return (
      <section className="score-panel jobs-state-panel">
        <Briefcase size={34} />
        <h3>No matching active jobs</h3>
        <p>No active roles were returned for this CV role.</p>
      </section>
    );
  }

  return (
    <div className="jobs-list">
      {state.jobs.map((job) => <JobCard key={job.id || job.url} job={job} />)}
    </div>
  );
}
