import { ChevronDown } from "lucide-react";

import { titleize } from "../../format.mjs";
import { clampSubScoreForDisplay, scoreBand } from "../../workspaceUtils.mjs";

export default function SubScores({ subScores }) {
  const entries = Object.entries(subScores);
  if (!entries.length) return <p className="muted">No sub-score breakdown was returned for this category.</p>;
  return (
    <div className="subscore-list">
      {entries.map(([key, value]) => <SubScore key={key} name={key} value={value} />)}
    </div>
  );
}

function SubScore({ name, value }) {
  const { data, max, percent, scoreLabel } = clampSubScoreForDisplay(name, value);
  return (
    <details className={`subscore ${scoreBand(percent).className}`}>
      <summary>
        <strong>{titleize(name)}{" \u2014 "}{scoreLabel}</strong>
        <ChevronDown size={18} />
      </summary>
      <div className="subscore-body">
        {data.reasoning && <p>{data.reasoning}</p>}
        {max > 0 && <i><b style={{ width: `${percent}%` }} /></i>}
      </div>
    </details>
  );
}
