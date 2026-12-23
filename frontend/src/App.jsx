import { useState } from "react";
import { BrainCircuit, Sparkles } from "lucide-react";

import PipelineTracker from "./components/PipelineTracker.jsx";
import ResultsSurface from "./components/ResultsSurface.jsx";
import UploadPanel from "./components/UploadPanel.jsx";
import ScoringDashboard from "./components/report/ScoringDashboard.jsx";
import { usePipeline } from "./hooks/usePipeline.js";
import { useRoles } from "./hooks/useRoles.js";
import { useScores } from "./hooks/useScores.js";
import { validateFile } from "./pipeline.mjs";

export default function App() {
  const roles = useRoles();
  const pipeline = usePipeline();
  const scores = useScores(pipeline.jobStatus);
  const [file, setFile] = useState(null);
  const [role, setRole] = useState("ai_ml");
  const [reportOpen, setReportOpen] = useState(false);

  function submit(event) {
    event.preventDefault();
    const problem = validateFile(file);
    if (problem) {
      pipeline.setError(problem);
      return;
    }
    scores.reset();
    pipeline.start(file, role);
  }

  if (scores.result && reportOpen) {
    return <ScoringDashboard result={scores.result} onBack={() => setReportOpen(false)} />;
  }

  return (
    <main className="app-frame">
      <section className="shell">
        <header className="topbar">
          <div className="brand"><BrainCircuit size={25} /> DevLens</div>
          <div className="status-pill"><Sparkles size={16} /> Agent CV scoring</div>
        </header>

        <PipelineTracker stages={pipeline.stages} status={pipeline.jobStatus?.status || "idle"} />

        <div className="workspace-grid">
          <UploadPanel
            file={file}
            setFile={setFile}
            role={role}
            setRole={setRole}
            roles={roles}
            onSubmit={submit}
            submitting={pipeline.submitting}
            isProcessing={pipeline.isProcessing}
            error={pipeline.error}
            candidateId={pipeline.jobStatus?.candidate_id}
          />

          <section className="dashboard-surface">
            <ResultsSurface
              scores={scores}
              status={pipeline.jobStatus?.status}
              stages={pipeline.stages}
              onOpenReport={() => setReportOpen(true)}
            />
          </section>
        </div>
      </section>
    </main>
  );
}
