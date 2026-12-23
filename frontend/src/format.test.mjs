import assert from "node:assert/strict";
import test from "node:test";

import {
  candidateInitials,
  formatJobDate,
  formatJobLocation,
  formatJobType,
  formatRole,
  formatSalary,
  formatScore,
  truncateText,
} from "./format.mjs";

test("scores drop a trailing zero", () => {
  assert.equal(formatScore(72), "72");
  assert.equal(formatScore(72.04), "72");
  assert.equal(formatScore(72.35), "72.3");
  assert.equal(formatScore(undefined), "0");
});

test("role names keep their abbreviations", () => {
  assert.equal(formatRole("ai_ml"), "AI/ML");
  assert.equal(formatRole("qa_automation"), "QA Automation");
  assert.equal(formatRole(""), "Selected Role");
});

test("initials come from the candidate's own name", () => {
  assert.equal(candidateInitials("sana iqbal malik"), "SI");
  assert.equal(candidateInitials("Candidate"), "C");
  assert.equal(candidateInitials(""), "");
});

test("long text is cut to the requested length", () => {
  assert.equal(truncateText("short", 10), "short");
  assert.equal(truncateText("a".repeat(20), 10), "aaaaaaa...");
});

test("job facts are readable when fields are missing", () => {
  assert.equal(formatJobLocation({}), "Pakistan");
  assert.equal(formatJobType({ employment_type: "full_time", experience_level: "unknown" }), "Full Time");
  assert.equal(formatJobType({ is_internship: true }), "Internship");
  assert.equal(formatSalary({}), "Salary not listed");
  assert.equal(formatSalary({ salary_min: 100, salary_max: 200, salary_period: "month" }), "PKR 100 - 200 / month");
  assert.equal(formatJobDate("not a date"), "Freshness unknown");
});
