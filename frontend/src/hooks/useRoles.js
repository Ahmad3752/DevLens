import { useEffect, useState } from "react";

import { fetchRoles } from "../api.mjs";

const FALLBACK_ROLES = [
  ["backend", "Backend Developer"],
  ["frontend", "Frontend Developer"],
  ["full_stack", "Full Stack Developer"],
  ["mobile", "Mobile Developer"],
  ["ai_ml", "AI/ML Engineer"],
  ["devops", "DevOps Engineer"],
  ["data_engineer", "Data Engineer"],
  ["data_scientist", "Data Scientist"],
  ["qa_automation", "QA Automation Engineer"],
];

export function useRoles() {
  const [roles, setRoles] = useState(FALLBACK_ROLES);

  useEffect(() => {
    fetchRoles()
      .then((loaded) => {
        if (loaded.length) setRoles(loaded);
      })
      .catch(() => {}); // The built-in list stays in place.
  }, []);

  return roles;
}
