import { scoreBand } from "../../workspaceUtils.mjs";

export default function ScoreBandBadge({ score, label }) {
  return <span className={`score-band-badge ${scoreBand(score).className}`}>{label}</span>;
}
