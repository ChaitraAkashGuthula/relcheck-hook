import unittest

from relcheck_hook.scorer import score_response


class TestScorer(unittest.TestCase):
    def test_strong_match_scores_high(self) -> None:
        report = score_response(
            request="Add Redis caching to API",
            response="Added Redis caching to API endpoints with TTL expiry.",
            diff_stat="src/redis_cache.py | 42 ++++++++++",
        )
        self.assertGreaterEqual(report.overall, 72)
        self.assertEqual(report.drift, "low")
        self.assertIsNone(report.warning)
        self.assertEqual(report.diff_files, ["src/redis_cache.py"])

    def test_off_topic_triggers_warning_and_tip(self) -> None:
        report = score_response(
            request="Fix auth login bug in api/auth.py",
            response="Updated CSS grid spacing in dashboard.css",
            diff_stat="dashboard.css | 12 ++++++------",
            warn_below=50,
        )
        self.assertLess(report.overall, 50)
        self.assertEqual(report.drift, "high")
        self.assertIsNotNone(report.warning)
        self.assertIsNotNone(report.suggestion)
        self.assertEqual(report.code_match, 0)

    def test_no_diff_keeps_code_match_none(self) -> None:
        report = score_response(
            request="Explain binary search",
            response="Binary search divides a sorted array in half each step.",
        )
        self.assertIsNone(report.code_match)
        self.assertEqual(report.diff_files, [])


if __name__ == "__main__":
    unittest.main()
