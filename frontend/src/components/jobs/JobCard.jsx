import { Briefcase, ExternalLink, MapPin, Tags } from "lucide-react";

import { formatJobDate, formatJobLocation, formatJobType, formatSalary } from "../../format.mjs";

export default function JobCard({ job }) {
  return (
    <article className="job-result-card">
      <div className="job-result-main">
        <div className="job-title-row">
          <div>
            <h3>{job.title}</h3>
            <p>{job.company}</p>
          </div>
        </div>

        <div className="job-meta-row">
          <span><MapPin size={15} /> {formatJobLocation(job)}</span>
          <span><Briefcase size={15} /> {formatJobType(job)}</span>
          <span><Tags size={15} /> {job.platform || "source"}</span>
        </div>

        <div className="job-foot-row">
          <span>{formatSalary(job)}</span>
          <span>{formatJobDate(job.posted_at || job.scraped_at)}</span>
        </div>
      </div>

      <aside className="job-result-side">
        {job.url && (
          <a className="score-button score-button-primary job-apply-link" href={job.url} target="_blank" rel="noreferrer">
            <ExternalLink size={17} /> Open
          </a>
        )}
      </aside>
    </article>
  );
}
