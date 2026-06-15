from __future__ import annotations

import unittest

from app.services.dashboard import build_dashboard_overview


class DashboardTests(unittest.TestCase):
    def test_build_dashboard_overview(self) -> None:
        runs = [
            {
                "role_id": "backend_engineer",
                "results": [
                    {"score": 85, "decision": "Shortlist", "missing_must_have": ["docker"]},
                    {"score": 62, "decision": "Review", "missing_must_have": ["api"]},
                ],
            },
            {
                "role_id": "backend_engineer",
                "results": [
                    {"score": 40, "decision": "Reject", "missing_must_have": ["python", "sql"]},
                ],
            },
        ]
        result = build_dashboard_overview(runs)
        self.assertEqual(result.total_runs, 2)
        self.assertEqual(result.total_candidates, 3)
        self.assertEqual(result.decision_breakdown.shortlisted, 1)
        self.assertEqual(result.decision_breakdown.review, 1)
        self.assertEqual(result.decision_breakdown.rejected, 1)
        self.assertTrue(result.by_role)


if __name__ == "__main__":
    unittest.main()
