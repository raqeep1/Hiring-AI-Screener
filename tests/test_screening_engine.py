from __future__ import annotations

import unittest

from app.core.config import Settings
from app.schemas import CandidateInput
from app.services.profiles import get_profile
from app.services.screening_engine import ScreeningEngine


class ScreeningEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        settings = Settings(
            app_name="Hiring AI Screener",
            export_dir="data/exports",
            analytics_path="data/screening_runs.json",
            max_upload_size_mb=8,
            shortlist_threshold=75,
            review_threshold=55,
        )
        self.engine = ScreeningEngine(settings=settings)

    def test_candidate_with_required_skills_gets_shortlisted(self) -> None:
        profile = get_profile("backend_engineer")
        candidate = CandidateInput(
            name="Ahmed",
            resume_text=(
                "Backend engineer with 4 years experience in Python, SQL, API design and Git. "
                "Built services using Docker, FastAPI, AWS and Redis."
            ),
        )
        result = self.engine.evaluate(profile, candidate, required_years=2, job_description="")
        self.assertEqual(result.decision, "Shortlist")
        self.assertGreaterEqual(result.score, 75)
        self.assertIn("python", result.matched_skills)

    def test_candidate_with_missing_must_skills_is_rejected(self) -> None:
        profile = get_profile("devops_engineer")
        candidate = CandidateInput(
            name="Lina",
            resume_text=(
                "Graphic designer with 1 year experience in branding and illustration. "
                "Works with Adobe tools and social media content."
            ),
        )
        result = self.engine.evaluate(profile, candidate, required_years=3, job_description="")
        self.assertEqual(result.decision, "Reject")
        self.assertTrue(result.missing_must_have)

    def test_review_band_when_profile_is_partial_match(self) -> None:
        profile = get_profile("frontend_engineer")
        candidate = CandidateInput(
            name="Nour",
            resume_text=(
                "Frontend developer with 2 years experience in JavaScript, HTML, CSS and Git. "
                "Worked on React projects."
            ),
        )
        result = self.engine.evaluate(profile, candidate, required_years=4, job_description="")
        self.assertIn(result.decision, {"Review", "Shortlist"})
        self.assertGreater(result.score, 50)


if __name__ == "__main__":
    unittest.main()
