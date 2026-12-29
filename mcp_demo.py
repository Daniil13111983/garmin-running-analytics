"""Read-only stdio server. The operator selects one source before launch."""
import argparse
from typing import Literal

from mcp.server.fastmcp import FastMCP

from analytics_core import MIN_RUNS, comparable, compare, demo_data
from archive_audit import audit_summary, run_summary
from fit_source import Batch, load_directory


def compare_runs(batch, metric, target, days=30, slope=1):
    allowed = range(120, 161, 5) if metric == "hr" else range(300, 391, 15)
    if target not in allowed:
        raise ValueError(f"Allowed {metric} targets: {list(allowed)}")
    rows = comparable(batch.data, metric, target, slope)
    end = batch.data.day.max()
    outcome = "pace" if metric == "hr" else "hr"
    (old, n1), (new, n2) = compare(rows, outcome, end, days)
    count = min(n1, n2)
    status = "insufficient" if count < MIN_RUNS else "small_sample" if count < 8 else "ok"
    return {
        "source": batch.source,
        "skipped_files": batch.skipped,
        "end": end.isoformat(),
        "days_per_period": days,
        "max_grade_percent": slope,
        "fixed_metric": metric,
        "target": target,
        "outcome_unit": "seconds/km" if outcome == "pace" else "bpm",
        "previous": {"runs": n1, "median": old},
        "current": {"runs": n2, "median": new},
        "delta": round(new - old, 1) if status != "insufficient" else None,
        "status": status,
    }


def build_server(batch=None):
    server = FastMCP("Garmin Coach Analytics")
    if batch is None:
        @server.tool()
        def get_run_summary() -> dict:
            """Compare two consecutive groups of seven runs in a fixed snapshot.
            Distance and heart-rate load (TRIMP) are totals. RPE is mean self-rated
            effort on a 1–10 scale. No individual runs or live data are available.
            """
            return run_summary()

        @server.tool()
        def get_fit_audit(slope: Literal[1, 1.5, 2] = 1) -> dict:
            """Return the published historical audit at a measured grade limit.
            Compare runs and minutes. This snapshot cannot answer individual health queries.
            """
            return audit_summary(slope)
    else:
        @server.tool(name="compare_runs")
        def compare_tool(
            metric: Literal["hr", "pace"],
            target: int,
            days: Literal[30, 45, 60] = 30,
            slope: Literal[1, 1.5, 2] = 1,
        ) -> dict:
            """Compare adjacent periods. Report the source and both run counts.
            Fix hr at 120..160 bpm in steps of 5 or pace at 300..390 seconds/km
            in steps of 15. Slope is the maximum absolute grade in percent.
            Flag small_sample. If insufficient, do not infer a trend.
            """
            return compare_runs(batch, metric, target, days, slope)
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--fit-dir")
    group.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    batch = None
    if args.fit_dir is not None:
        batch = load_directory(args.fit_dir)
    elif args.demo:
        batch = Batch(demo_data(), "synthetic")
    build_server(batch).run(transport="stdio")
