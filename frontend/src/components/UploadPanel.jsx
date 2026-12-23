import { AlertTriangle, Loader2, Radar, UploadCloud } from "lucide-react";

export default function UploadPanel({
  file,
  setFile,
  role,
  setRole,
  roles,
  onSubmit,
  submitting,
  isProcessing,
  error,
  candidateId,
}) {
  const busy = submitting || isProcessing;
  return (
    <aside className="upload-panel">
      <p className="eyebrow">Developer CV intelligence</p>
      <h1>Role-aware scoring with live agent context.</h1>
      <p className="lede">
        Upload a PDF CV and DevLens will extract evidence, score every category, and explain the result in candidate-readable language.
      </p>

      <form onSubmit={onSubmit} className="form">
        <label className="field-label" htmlFor="target-role">Target role</label>
        <select id="target-role" value={role} onChange={(event) => setRole(event.target.value)} disabled={busy}>
          {roles.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select>

        <label className={`dropzone ${file ? "ready" : ""}`}>
          <UploadCloud size={32} />
          <span>{file ? file.name : "Choose PDF CV"}</span>
          <small>{file ? "Ready for scoring" : "PDF only"}</small>
          <input type="file" accept="application/pdf" onChange={(event) => setFile(event.target.files?.[0] || null)} disabled={busy} />
        </label>

        <button disabled={busy} className="primary">
          {busy ? <Loader2 className="spin" size={18} /> : <Radar size={18} />}
          {submitting ? "Uploading..." : isProcessing ? "Agents running..." : "Score CV"}
        </button>
      </form>

      {candidateId && (
        <div className="job-card">
          <span>Candidate ID</span>
          <strong>{candidateId}</strong>
        </div>
      )}

      {error && <div className="error" role="alert"><AlertTriangle size={18} /> {error}</div>}
    </aside>
  );
}
