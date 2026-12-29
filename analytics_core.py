"""Estimate running performance from comparable one-minute segments."""

from datetime import date, timedelta
from statistics import median
from random import Random

import pandas as pd

MIN_RUNS = 5


def demo_data(seed=42):
    """Simulate 72 runs with different lengths, terrain and effort."""
    rng = Random(seed)
    rows = []
    for run in range(72):
        day = date(2025, 1, 1) + timedelta(days=2 * run)
        effort = rng.uniform(126, 146)
        offset = rng.gauss(0, 7)
        for minute in range(rng.randint(35, 85)):
            grade = rng.gauss(0, 1.4)
            hr = round(effort + rng.gauss(0, 4))
            # Deliberately inject a trend to exercise period comparisons.
            pace = 350 - 2.4 * (hr - 135) - 0.23 * run + 5 * grade
            pace += offset + rng.gauss(0, 4)
            rows.append((day, run, minute, hr, pace, grade, rng.random() > 0.08))
    return pd.DataFrame(rows, columns=[
        "day", "run", "minute", "hr", "pace", "grade", "stable"
    ])


def comparable(data, metric, target, slope):
    tolerance = {"hr": 2, "pace": 5}[metric]
    valid = data.dropna().copy()
    elapsed = valid["minute"]
    last = data.groupby("run")["minute"].transform("max").loc[valid.index]
    return valid.loc[
        valid["stable"] & (elapsed >= 10) & (elapsed <= last - 3)
        & (valid["grade"].abs() <= slope)
        & ((valid[metric] - target).abs() <= tolerance)
    ]


def estimate(rows, outcome):
    per_run = rows.groupby("run")[outcome].median().dropna()
    n = len(per_run)
    return (median(per_run) if n >= MIN_RUNS else None), n


def compare(rows, outcome, end, days):
    split = end - timedelta(days=days)
    start = split - timedelta(days=days)
    previous = rows[rows.day.between(start, split, inclusive="right")]
    current = rows[rows.day.between(split, end, inclusive="right")]
    return estimate(previous, outcome), estimate(current, outcome)


def display(value, metric):
    if value is None:
        return "—"
    if metric == "hr":
        return f"{value:.1f}"
    minutes, seconds = divmod(round(value), 60)
    return f"{minutes}:{seconds:02d}"
