import unittest
from datetime import date, timedelta

import pandas as pd

from analytics_core import comparable, compare, display, estimate


class AnalysisTests(unittest.TestCase):
    def test_long_run_has_one_vote(self):
        rows = pd.DataFrame({"run": [1] * 100 + [2, 3, 4, 5],
                             "pace": [300] * 100 + [330, 340, 350, 360]})
        self.assertEqual(estimate(rows, "pace"), (340, 5))

    def test_missing_and_sparse(self):
        rows = pd.DataFrame({"run": range(5), "pace": [300, 310, 320, 330, None]})
        self.assertEqual(estimate(rows, "pace"), (None, 4))

    def test_adjacent_windows(self):
        end = date(2025, 6, 30)
        rows = pd.DataFrame({"run": range(12), "hr": range(120, 132),
                             "day": [end - timedelta(days=i) for i in range(-1, 11)]})
        self.assertEqual(compare(rows, "hr", end, 5), ((128, 5), (123, 5)))

    def test_segment_boundaries(self):
        rows = pd.DataFrame({"minute": range(18), "run": 1, "stable": True,
                             "grade": -1.0, "hr": 137, "pace": 345})
        rows.loc[11, "grade"] = None
        rows.loc[12, "stable"] = False
        rows.loc[13, "hr"] = 138
        self.assertEqual(comparable(rows, "hr", 135, 1).minute.tolist(), [10, 14])
        self.assertEqual(comparable(rows, "pace", 340, 1).minute.tolist(), [10, 13, 14])

    def test_rounding(self):
        self.assertEqual(display(359.9, "pace"), "6:00")
        self.assertEqual(display(None, "hr"), "—")


class PortfolioExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from analytics_core import demo_data
        cls.data = demo_data()

    def result(self, metric, target, outcome):
        rows = comparable(self.data, metric, target, 1)
        return compare(rows, outcome, self.data.day.max(), 30)

    def test_pace_example(self):
        (old, n1), (new, n2) = self.result("hr", 135, "pace")
        self.assertEqual((n1, n2), (15, 12))
        self.assertEqual((display(old, "pace"), display(new, "pace")), ("5:40", "5:28"))
        self.assertAlmostEqual(new - old, -12.2, places=1)

    def test_heart_rate_example(self):
        self.assertEqual(self.result("pace", 345, "hr"), ((134, 13), (129.5, 8)))

    def test_empty_example(self):
        self.assertEqual(self.result("hr", 160, "pace"), ((None, 0), (None, 0)))
