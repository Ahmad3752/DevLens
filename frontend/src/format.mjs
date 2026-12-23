export function clampScore(value) {
  return Math.max(0, Math.min(100, Number(value || 0)));
}

export function formatScore(value) {
  const number = Number(value || 0);
  return Number.isInteger(number) ? String(number) : number.toFixed(1).replace(/\.0$/, "");
}

export function formatScoreFixed(value, digits = 1) {
  return Number(value || 0).toFixed(digits);
}

export function titleize(value) {
  return String(value).replace(/_/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

export function truncateText(value, maxLength) {
  const text = String(value || "").trim();
  if (text.length <= maxLength) return text;
  return `${text.slice(0, Math.max(0, maxLength - 3)).trim()}...`;
}

export function formatDetail(value) {
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object" && value !== null) return JSON.stringify(value);
  return String(value);
}

export function formatRole(role) {
  const value = String(role || "").trim();
  if (!value) return "Selected Role";
  return titleize(value)
    .replace(/\bAi Ml\b/g, "AI/ML")
    .replace(/\bQa\b/g, "QA")
    .replace(/\bCv\b/g, "CV");
}

export function candidateInitials(name) {
  return String(name || "").trim().split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0].toUpperCase()).join("");
}

export function formatJobLocation(job) {
  return job.city || job.location_raw || job.country || "Pakistan";
}

export function formatJobType(job) {
  const parts = [job.employment_type, job.experience_level, job.workplace_type]
    .filter((value) => value && value !== "unknown")
    .map(titleize);
  if (job.is_internship && !parts.some((part) => part.toLowerCase().includes("intern"))) {
    parts.unshift("Internship");
  }
  return parts.length ? parts.join(" / ") : "Job";
}

export function formatSalary(job) {
  if (job.salary_raw) return job.salary_raw;
  if (job.salary_min || job.salary_max) {
    const currency = job.salary_currency || "PKR";
    const range = [job.salary_min, job.salary_max].filter(Boolean).map((value) => Number(value).toLocaleString()).join(" - ");
    const period = job.salary_period && job.salary_period !== "unknown" ? ` / ${job.salary_period}` : "";
    return `${currency} ${range}${period}`;
  }
  return "Salary not listed";
}

export function formatJobDate(value) {
  if (!value) return "Freshness unknown";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Freshness unknown";
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}
