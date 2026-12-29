import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from analytics_core import demo_data
from demo_client import fetch_summary, query, run_audit, run_demo
from fit_source import Batch
from test_fit import fixture
from mcp_demo import compare_runs


class ToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_protocol(self):
        normal, empty = await run_demo()
        self.assertEqual(normal["source"], "synthetic")
        self.assertEqual(normal["delta"], -12.2)
        self.assertEqual(normal["status"], "ok")
        self.assertEqual(empty["status"], "insufficient")
        self.assertIsNone(empty["delta"])

    def test_pace_units(self):
        result = compare_runs(Batch(demo_data(), "synthetic"), "pace", 345)
        self.assertEqual(result["outcome_unit"], "bpm")
        self.assertEqual(result["delta"], -4.5)

    def test_invalid_target(self):
        with self.assertRaises(ValueError):
            compare_runs(Batch(demo_data(), "synthetic"), "hr", 345)

    async def test_published_audit(self):
        results = await run_audit()
        self.assertEqual([x["selected_minutes"] for x in results], [2583, 3570, 4237])
        for item in results:
            self.assertEqual(item["source"], "local_fit_audit_snapshot")
            self.assertEqual(item["selected_runs"], 133)
            self.assertNotIn("previous", item)

    async def test_fit_to_protocol(self):
        with TemporaryDirectory() as folder:
            for index in range(10):
                day = index if index < 5 else index + 30
                path = Path(folder) / f"private-{index}.fit"
                path.write_bytes(fixture(1100000000 + day * 86400))
            result, = await query(["--fit-dir", folder], "compare_runs",
                                  [{"metric": "hr", "target": 135}])
            self.assertEqual(result["source"], "local_fit")
            self.assertEqual(result["previous"]["runs"], 5)
            self.assertEqual(result["current"]["runs"], 5)
            self.assertEqual(result["status"], "small_sample")
            self.assertEqual(result["delta"], 0)
            self.assertNotIn("private-", str(result))

    async def test_real_comparison(self):
        report, = await fetch_summary()
        self.assertEqual(report["source"], "local_dashboard_snapshot")
        self.assertEqual(report["runs_per_group"], 7)
        self.assertEqual(report["change_percent"], {"distance_km": 7.8, "trimp": -0.1})
        self.assertLess(report["current"]["mean_rpe"], report["previous"]["mean_rpe"])
