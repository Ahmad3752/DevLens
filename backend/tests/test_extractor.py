import json
import time
import unittest
from unittest.mock import patch

from app.schemas.cv import CandidateProfile
from app.services import extractor
from app.services.scoring.modules import engineering_practices, professional_experience


def extract(text: str) -> CandidateProfile:
    return extractor.deterministic_extract(text, "backend")


class HeuristicExtractionTests(unittest.TestCase):
    def test_seniority_words_are_matched_whole(self):
        cases = {
            "International Business Corp": None,
            "Internal tools": None,
            "Leadership award": None,
            "Backend Intern": "intern",
            "Summer internship": "intern",
            "Internee, Software Team": "intern",
            "Interned at Example Ltd": "intern",
            "Senior Engineer": "senior",
            "Tech Lead": "senior",
            "Team Leader": "senior",
        }
        for line, expected in cases.items():
            with self.subTest(line=line):
                self.assertEqual(extract(f"Sana Malik\n{line}").seniority_level, expected)

    def test_unrelated_words_earn_no_score(self):
        profile = CandidateProfile(target_role="backend", raw_cv_text="International digital marketing")

        version_control = engineering_practices(profile, 15).sub_scores["version_control"]
        self.assertEqual(version_control["score"], 0)
        self.assertEqual(professional_experience(profile, 20).sub_scores["duration"]["score"], 0)

        with_git = CandidateProfile(target_role="backend", raw_cv_text="Uses Git daily")
        self.assertEqual(engineering_practices(with_git, 15).sub_scores["version_control"]["score"], 0.62)

    def test_skill_at_the_end_of_a_sentence_is_found(self):
        text = "Built with Next.js and Docker. Also Node.js. By A. R. Khan"

        self.assertEqual(extractor._find_terms(text, ["Next.js", "Docker", "Node.js", "R"]), ["Next.js", "Docker", "Node.js"])
        self.assertEqual(extractor._find_terms("Docker.io", ["Docker"]), [])

    def test_current_job_does_not_make_a_graduate_a_student(self):
        employed = "Sana Malik\nExperience\nEngineer\nJan 2015 - Present\nEducation\nBS Computer Science, 2010 - 2014"
        studying = "Sana Malik\nEducation\nBS Computer Science, 2023 - Present"

        self.assertEqual(extract(employed).career_stage, "senior")
        self.assertEqual(extract(studying).career_stage, "student")

    def test_impossible_year_does_not_abort_extraction(self):
        self.assertEqual(extract("Sana Malik\nExperience\nEngineer\nMay 0000 - Jun 2020").total_experience_months, 0)

    def test_long_text_without_an_email_is_handled_quickly(self):
        started = time.perf_counter()
        extract("Sana Malik\n" + "a" * 100_000)

        self.assertLess(time.perf_counter() - started, 5)


class LlmExtractionTests(unittest.TestCase):
    CV = "Sana Malik\nPython developer\n" + "filler " * 4000

    def test_llm_is_not_asked_to_repeat_the_cv(self):
        baseline = extract(self.CV)
        reply = extractor.ExtractedProfile(name="Sana Malik", programming_languages=["Python"])

        with patch("app.services.extractor.invoke_model_openrouter_first", return_value=reply) as invoke:
            profile = extractor.llm_extract(self.CV, "backend", baseline)

        prompt, schema = invoke.call_args.args
        self.assertNotIn("raw_cv_text", schema.model_fields)
        self.assertNotIn("raw_cv_text", prompt)
        self.assertLess(len(prompt), extractor.MAX_PROMPT_CV_CHARS + 5000)
        self.assertEqual(profile.raw_cv_text, self.CV)
        self.assertEqual(profile.target_role, "backend")
        self.assertEqual(profile.programming_languages, ["Python"])
        self.assertEqual(profile.raw_extraction_json["name"], "Sana Malik")

    def test_failure_falls_back_without_leaking_the_reason(self):
        with patch("app.services.extractor.invoke_model_openrouter_first", side_effect=RuntimeError("SECRET")):
            profile = extractor.extract_profile("Sana Malik\nPython", "backend")

        self.assertIn(extractor.EXTRACTION_FALLBACK_WARNING, profile.extraction_warnings)
        self.assertNotIn("SECRET", json.dumps(profile.model_dump()))


if __name__ == "__main__":
    unittest.main()
