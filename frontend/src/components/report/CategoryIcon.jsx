import {
  BarChart3,
  BookOpen,
  Briefcase,
  Circle,
  Code2,
  FileSearch,
  FileText,
  Layers3,
  Radar,
  Wrench,
} from "lucide-react";

const ICONS = {
  overview: BarChart3,
  role_fit: Radar,
  technical_skill: Code2,
  project_work: Layers3,
  professional_experience: Briefcase,
  engineering_practices: Wrench,
  education_certifications: BookOpen,
  research: FileSearch,
  cv_quality: FileText,
};

export default function CategoryIcon({ name, size = 18 }) {
  const Icon = ICONS[name] || Circle;
  return <Icon size={size} />;
}
