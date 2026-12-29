"""Published totals from one local Garmin Coach FIT audit, not live telemetry."""

# Each row is an independent pass over the same stable windows.
GRADE_COUNTS = {1: (2583, 133), 1.5: (3570, 133), 2: (4237, 133)}


def audit_summary(slope=1):
    """Report only measured thresholds. No interpolation or access to private files."""
    windows, runs = GRADE_COUNTS[slope]
    return {
        "source": "local_fit_audit_snapshot",
        "running_files": 135,
        "decoded_files": 135,
        "read_errors": 0,
        "distance_km": 1576.6,
        "record_messages": 117500,
        "stable_minutes": 6485,
        "minutes_without_grade": 97,
        "max_grade_percent": slope,
        "selected_minutes": windows,
        "selected_runs": runs,
        "extra_minutes_vs_one_percent": windows - GRADE_COUNTS[1][0],
    }


def run_summary():
    """Two consecutive groups from the local dashboard, rounded as displayed."""
    previous = dict(distance_km=87.16, trimp=1522.82, mean_rpe=3.86)
    current = dict(distance_km=93.92, trimp=1521.22, mean_rpe=3.14)
    return {
        "source": "local_dashboard_snapshot",
        "runs_per_group": 7,
        "previous": previous,
        "current": current,
        "change_percent": {
            key: round(100 * (current[key] / previous[key] - 1), 1)
            for key in ("distance_km", "trimp")
        },
    }
