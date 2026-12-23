import { Fragment } from "react";
import { AlertTriangle, CheckCircle2, Circle, Loader2 } from "lucide-react";

export default function PipelineTracker({ stages, status }) {
  return (
    <section className={`pipeline-shell ${status}`}>
      <div className="pipeline-track">
        {stages.map((stage, index) => (
          <Fragment key={stage.key}>
            <div className={`pipeline-node ${stage.status}`}>
              <div className="node-icon"><StageIcon status={stage.status} /></div>
              <div className="node-copy">
                <strong>{stage.label}</strong>
                <span>{stage.message}</span>
              </div>
            </div>
            {index < stages.length - 1 && <div className={`pipeline-connector ${stage.status}`} />}
          </Fragment>
        ))}
      </div>
    </section>
  );
}

function StageIcon({ status }) {
  if (status === "completed") return <CheckCircle2 size={19} />;
  if (status === "in_progress") return <Loader2 className="spin" size={19} />;
  if (status === "error") return <AlertTriangle size={19} />;
  return <Circle size={15} />;
}
