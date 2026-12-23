import { AlertTriangle, CheckCircle2, ChevronDown, FileText, Gauge, Lightbulb, Trophy } from "lucide-react";

import { clampScore, formatDetail, formatScore, truncateText } from "../../format.mjs";
import { evidenceItemsForCategory, moduleNormalizedScore, moduleScoreLabel, scoreBand } from "../../workspaceUtils.mjs";
import EvidenceCards from "./EvidenceCards.jsx";
import ScoreBandBadge from "./ScoreBandBadge.jsx";
import SubScores from "./SubScores.jsx";

export default function ScoreCategory({ category }) {
  const score = moduleNormalizedScore(category);
  const band = scoreBand(score);
  return (
    <section className="score-category-report">
      <header className={`score-category-report-hero ${band.className}`}>
        <ScoreRing score={score} />
        <div>
          <p className="eyebrow">Module Analysis</p>
          <div className="score-category-titleline">
            <h2>{category.name}</h2>
            <div className="score-module-score-badge">
              <span>Module score</span>
              <strong>{moduleScoreLabel(category)}</strong>
            </div>
          </div>
          <div className="score-category-badges">
            <ScoreBandBadge score={score} label={category.grade_label || band.label} />
          </div>
          <p>{category.verdict_sentence || category.score_narrative || "Module evidence was scored from the extracted CV content."}</p>
        </div>
      </header>

      <div className="score-category-grid">
        <div className="score-stack">
          <section className="score-panel">
            <div className="score-panel-title"><Gauge size={19} /> Sub-Scores</div>
            <SubScores subScores={category.sub_scores} />
          </section>

          <section className={`score-panel score-master-narrative ${band.className}`}>
            <div className="score-panel-title"><Trophy size={19} /> Score Narrative</div>
            <p>{category.score_narrative || category.verdict_sentence || "No score narrative was returned for this section."}</p>
          </section>
        </div>

        <div className="score-stack score-wide-stack">
          <section className="score-panel">
            <div className="score-panel-title"><FileText size={19} /> Extracted CV Evidence</div>
            <EvidenceCards items={evidenceItemsForCategory(category)} />
          </section>

          <div className="score-two-column">
            <section className="score-panel score-disclosure-panel good">
              <div className="score-panel-title"><CheckCircle2 size={19} /> Strengths Found</div>
              <DisclosureList items={category.evidence} empty="No strengths were returned for this category." />
            </section>
            <section className="score-panel score-disclosure-panel bad">
              <div className="score-panel-title"><AlertTriangle size={19} /> Missing Evidence</div>
              <DisclosureList items={category.missing_evidence} empty="No missing evidence was returned for this category." />
            </section>
          </div>

          <section className="score-panel score-disclosure-panel warn">
            <div className="score-panel-title"><Lightbulb size={19} /> Recommendations</div>
            <DisclosureList items={category.recommendations} empty="No recommendations were returned for this category." />
          </section>
        </div>
      </div>
    </section>
  );
}

function ScoreRing({ score }) {
  const value = clampScore(score);
  const ringClass = value <= 40 ? "ring-low" : value <= 69 ? "ring-mid" : "ring-high";
  return (
    <div className={`score-ring-meter ${ringClass}`} style={{ "--score-angle": `${value * 3.6}deg` }}>
      <strong>{formatScore(score)}</strong>
      <span>/100</span>
    </div>
  );
}

function DisclosureList({ items, empty }) {
  if (!items.length) return <p className="muted">{empty}</p>;
  return (
    <div className="score-disclosure-list">
      {items.slice(0, 6).map((item, index) => {
        const text = formatDetail(item);
        return (
          <details className="score-disclosure" key={`${text}-${index}`} open={index === 0}>
            <summary>
              <span>{truncateText(text, 86)}</span>
              <ChevronDown size={17} />
            </summary>
            <p>{text}</p>
          </details>
        );
      })}
    </div>
  );
}
