import { useMemo } from "react";
import { AlertTriangle, BarChart3, ChevronDown, FileSearch, Loader2, Radar } from "lucide-react";

import { formatScore } from "../format.mjs";
import { normalizeWorkspace, scoreBand } from "../workspaceUtils.mjs";

export default function ResultsSurface({ scores, status, stages, onOpenReport }) {
  if (scores.result) return <ResultsHero result={scores.result} onOpenReport={onOpenReport} />;
  if (status === "complete") return <ScoresLoadingPanel state={scores.state} error={scores.error} onRetry={scores.retry} />;
  return <WaitingPanel stages={stages} status={status} />;
}

function WaitingPanel({ stages, status }) {
  if (status === "error") {
    const failed = stages.find((stage) => stage.status === "error");
    return (
      <div className="empty-state error-state">
        <AlertTriangle size={44} />
        <h2>{failed?.label || "Pipeline stopped"}</h2>
        <p>{failed?.message || "The scoring pipeline reported an error."}</p>
      </div>
    );
  }

  const active = stages.find((stage) => stage.status === "in_progress");
  const completed = stages.filter((stage) => stage.status === "completed").length;
  return (
    <div className="empty-state">
      {active ? <Loader2 className="spin" size={46} /> : <FileSearch size={48} />}
      <h2>{active?.key === "scoring" ? "Scoring is running." : active ? active.label : "Your scoring workspace is ready."}</h2>
      <p>{active ? active.message : "Upload a CV to begin."}</p>
      <ProgressMeter label="Pipeline progress" percent={(completed / stages.length) * 100} />
    </div>
  );
}

function ScoresLoadingPanel({ state, error, onRetry }) {
  if (state === "error") {
    return (
      <div className="empty-state error-state">
        <AlertTriangle size={44} />
        <h2>Scores are not visible yet.</h2>
        <p>{error || "The pipeline completed, but the score response could not be loaded after three attempts."}</p>
        <button className="primary retry-button" type="button" onClick={onRetry}>
          <Radar size={18} /> Retry loading scores
        </button>
      </div>
    );
  }

  return (
    <div className="empty-state">
      <Loader2 className="spin" size={46} />
      <h2>Preparing the results card.</h2>
      <p>The pipeline is complete. DevLens is loading the detailed score response.</p>
      <ProgressMeter label="Loading scores" percent={100} />
    </div>
  );
}

function ProgressMeter({ label, percent }) {
  return (
    <div className="progress-meter" role="progressbar" aria-label={label} aria-valuenow={Math.round(percent)} aria-valuemin={0} aria-valuemax={100}>
      <span style={{ width: `${percent}%` }} />
    </div>
  );
}

function ResultsHero({ result, onOpenReport }) {
  const workspace = useMemo(() => normalizeWorkspace(result), [result]);
  return (
    <div className="results-wrap">
      <section className="post-result-hero animate-in">
        <div className="hero-identity">
          <div>
            <p className="eyebrow">Results ready</p>
            <h2>{workspace.candidateName}</h2>
          </div>
          <span>{workspace.targetRole}</span>
        </div>

        <div className="hero-divider" />

        <div className="hero-score-grid">
          <ScoreStat label="Role Fit" score={workspace.roleFitScore} caption={workspace.roleMatchLabel} />
        </div>

        {workspace.overallSummary && <p className="hero-summary">{workspace.overallSummary}</p>}

        <button className="primary view-scores" type="button" onClick={onOpenReport}>
          <BarChart3 size={18} /> View Detailed Scores <ChevronDown size={18} />
        </button>
      </section>
    </div>
  );
}

function ScoreStat({ label, score, caption }) {
  return (
    <div className={`score-stat ${scoreBand(score).className}`}>
      <span>{label}</span>
      <strong>{formatScore(score)} <small>/ 100</small></strong>
      <p><i />{caption}</p>
    </div>
  );
}
