import { Fragment } from "react";
import { ChevronDown } from "lucide-react";

import { formatDetail, titleize } from "../../format.mjs";

const CARD_FIELDS = new Set(["title", "subtitle", "body", "badges", "meta", "details"]);

export default function EvidenceCards({ items }) {
  if (!items.length) return <p className="muted">No extracted CV content was returned for this category.</p>;
  return (
    <div className="content-card-grid">
      {items.map((item, index) => (
        <details className="content-card stagger-card" key={`${item.title}-${index}`} open={index === 0} style={{ "--delay": `${index * 50}ms` }}>
          <summary>
            <div>
              <strong>{item.title}</strong>
              {item.subtitle && <span>{item.subtitle}</span>}
            </div>
            <ChevronDown size={18} />
          </summary>
          {item.body && <p>{item.body}</p>}
          {!!item.badges?.length && (
            <div className="badge-row">{item.badges.map((badge, badgeIndex) => <span key={`${badge}-${badgeIndex}`}>{badge}</span>)}</div>
          )}
          {!!item.meta?.length && (
            <ul className="meta-list">{item.meta.map((meta, metaIndex) => <li key={`${meta}-${metaIndex}`}>{meta}</li>)}</ul>
          )}
          <DetailTable details={item.details || item} />
        </details>
      ))}
    </div>
  );
}

function DetailTable({ details }) {
  const entries = Object.entries(details).filter(([key, value]) => {
    if (CARD_FIELDS.has(key)) return false;
    if (value === null || value === undefined || value === false || value === "") return false;
    return !(Array.isArray(value) && value.length === 0);
  });
  if (!entries.length) return null;
  return (
    <dl className="detail-table">
      {entries.map(([key, value]) => (
        <Fragment key={key}>
          <dt>{titleize(key)}</dt>
          <dd>{formatDetail(value)}</dd>
        </Fragment>
      ))}
    </dl>
  );
}
