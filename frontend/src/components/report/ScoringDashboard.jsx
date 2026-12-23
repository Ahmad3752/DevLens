import { useMemo, useState } from "react";
import { ArrowLeft, BrainCircuit, Briefcase } from "lucide-react";

import { candidateInitials, formatRole } from "../../format.mjs";
import { buildScoreReportTabs, normalizeWorkspace } from "../../workspaceUtils.mjs";
import RelevantJobs from "../jobs/RelevantJobs.jsx";
import CategoryIcon from "./CategoryIcon.jsx";
import ScoreCategory from "./ScoreCategory.jsx";
import ScoreOverview from "./ScoreOverview.jsx";

export default function ScoringDashboard({ result, onBack }) {
  const workspace = useMemo(() => normalizeWorkspace(result), [result]);
  const [activeTab, setActiveTab] = useState("overview");
  const category = workspace.categories.find((item) => item.key === activeTab);

  return (
    <main className="score-dashboard">
      <ScoreTopbar workspace={workspace} activeTab={activeTab} setActiveTab={setActiveTab} onBack={onBack} />
      <section className="score-main">
        <ScoreTabBar tabs={buildScoreReportTabs(workspace.categories)} activeTab={activeTab} setActiveTab={setActiveTab} />
        <div className="score-content-stage" key={activeTab}>
          {activeTab === "relevant_jobs" ? (
            <RelevantJobs candidateId={result.candidate_id} targetRole={workspace.targetRole} />
          ) : category ? (
            <ScoreCategory category={category} />
          ) : (
            <ScoreOverview workspace={workspace} onSelectCategory={setActiveTab} />
          )}
        </div>
      </section>
    </main>
  );
}

function ScoreTopbar({ workspace, activeTab, setActiveTab, onBack }) {
  return (
    <header className="score-topbar">
      <div className="score-brand">
        <BrainCircuit size={25} />
        <strong>DevLens</strong>
      </div>
      <div className="score-candidate-chip">
        <div>
          <strong>{workspace.candidateName}</strong>
          <span>{formatRole(workspace.targetRole)}</span>
        </div>
        <b>{candidateInitials(workspace.candidateName)}</b>
      </div>
      <div className="score-topbar-actions">
        <button
          className={`score-button score-button-jobs ${activeTab === "relevant_jobs" ? "active" : ""}`}
          type="button"
          onClick={() => setActiveTab("relevant_jobs")}
        >
          <Briefcase size={18} /> Relevant Jobs
        </button>
        <button className="score-button score-button-primary" type="button" onClick={onBack}>
          <ArrowLeft size={18} /> Back to Upload
        </button>
      </div>
    </header>
  );
}

function ScoreTabBar({ tabs, activeTab, setActiveTab }) {
  return (
    <nav className="score-tabbar" aria-label="Score report sections">
      {tabs.filter((tab) => tab.key !== "relevant_jobs").map((tab) => (
        <button
          key={tab.key}
          className={`score-tab ${tab.key === activeTab ? "active" : ""}`}
          type="button"
          aria-current={tab.key === activeTab ? "true" : undefined}
          onClick={() => setActiveTab(tab.key)}
        >
          <CategoryIcon name={tab.key} size={17} />
          <span>{tab.name}</span>
        </button>
      ))}
    </nav>
  );
}
