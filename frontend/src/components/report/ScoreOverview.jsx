import { Gauge, Layers3, Radar } from "lucide-react";

import { formatRole, formatScore, formatScoreFixed } from "../../format.mjs";
import { moduleNormalizedScore, moduleScoreLabel, scoreBand } from "../../workspaceUtils.mjs";
import CategoryIcon from "./CategoryIcon.jsx";
import ScoreBandBadge from "./ScoreBandBadge.jsx";

export default function ScoreOverview({ workspace, onSelectCategory }) {
  return (
    <section className="score-overview">
      <section className="score-summary-grid score-overview-summary">
        <RoleFitCard workspace={workspace} />
        <TotalScoreCard workspace={workspace} />
      </section>

      <section className="score-category-summary">
        <div className="score-panel-title"><Layers3 size={19} /> Quick Module Breakdown</div>
        <div className="score-module-pill-grid">
          {workspace.categories.map((category) => (
            <button
              className={`score-module-pill ${scoreBand(moduleNormalizedScore(category)).className}`}
              key={category.key}
              type="button"
              onClick={() => onSelectCategory(category.key)}
            >
              <CategoryIcon name={category.key} size={17} />
              <span>{category.name}</span>
              <strong>{moduleScoreLabel(category)}</strong>
            </button>
          ))}
        </div>
      </section>
    </section>
  );
}

function RoleFitCard({ workspace }) {
  const label = roleFitLabel(workspace.roleFitScore);
  return (
    <article className={`score-summary-card score-role-fit-card ${scoreBand(workspace.roleFitScore).className}`}>
      <div className="score-card-label">
        <span>Role Fit</span>
        <Radar size={22} />
      </div>
      <div className="score-metric-value">
        <strong>{formatScore(workspace.roleFitScore)}</strong>
        <span>/100</span>
      </div>
      <ScoreBandBadge score={workspace.roleFitScore} label={label} />
      <h3>{label} for selected role</h3>
      <p>
        Role fit score: <b>{formatScore(workspace.roleFitScore)}/100</b> - This score reflects alignment with the selected{" "}
        {formatRole(workspace.targetRole)} based on extracted skills, projects, and role evidence.
      </p>
    </article>
  );
}

function roleFitLabel(score) {
  if (score >= 70) return "Strong match";
  if (score >= 41) return "Developing match";
  return "Needs support";
}

function TotalScoreCard({ workspace }) {
  return (
    <article className={`score-summary-card score-total-score-card ${scoreBand(workspace.rawTotalScore).className}`}>
      <div className="score-card-label">
        <span>Total Score</span>
        <Gauge size={22} />
      </div>
      <div className="score-metric-value">
        <strong>{formatScoreFixed(workspace.rawTotalScore, 1)}</strong>
        <span>/100</span>
      </div>
      <ScoreBandBadge score={workspace.rawTotalScore} label="Raw module total" />
      <p>
        Sum of all module scores divided by total possible points across CV Quality, Education,
        Engineering Practices, Professional Experience, Project & Work Evidence, Research,
        Role-Specific Fit, and Technical Skill Match.
      </p>
    </article>
  );
}
