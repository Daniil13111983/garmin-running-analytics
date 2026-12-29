"""Local adapter for standalone, single-session running FIT exports."""
from dataclasses import dataclass
from datetime import timezone
from math import isfinite
from pathlib import Path

import fitdecode
import numpy as np
import pandas as pd


@dataclass
class Batch:
    data: pd.DataFrame
    source: str
    skipped: int = 0


def _number(message, *fields):
    for name in fields:
        value = message.get_value(name, fallback=None)
        if isinstance(value, (int, float)) and isfinite(value):
            return value
    return np.nan


def read_run(path):
    records, pauses, sports = [], [], []
    stopped = None
    with fitdecode.FitReader(path, check_crc=fitdecode.CrcCheck.RAISE) as reader:
        for msg in reader:
            if not isinstance(msg, fitdecode.FitDataMessage):
                continue
            get = msg.get_value
            if msg.name == "session":
                sports.append(get("sport", fallback=None))
            if msg.name not in ("event", "record"):
                continue
            stamp = get("timestamp", fallback=None)
            if stamp is None:
                continue
            t = stamp.replace(tzinfo=timezone.utc).timestamp()
            if msg.name == "event":
                if get("event", fallback=None) == "timer":
                    kind = str(get("event_type", fallback=""))
                    if kind.startswith("stop") and stopped is None:
                        stopped = t
                    elif kind == "start" and stopped is not None:
                        pauses.append((stopped, t))
                        stopped = None
                continue
            records.append((t, _number(msg, "heart_rate"),
                            _number(msg, "enhanced_speed", "speed"),
                            _number(msg, "enhanced_altitude", "altitude")))
    if sports != ["running"] or len(records) < 2:
        raise ValueError("Expected one running session with timed records")
    if stopped is not None:
        pauses.append((stopped, float("inf")))
    return minute_rows(np.asarray(records, dtype=float), pauses)


def minute_rows(records, pauses):
    time, hr, speed, altitude = records.T
    if np.any(np.diff(time) <= 0) or not 60 <= time[-1] - time[0] <= 86400:
        raise ValueError("Unsupported recording duration or timestamps")
    start = int(time[0])
    day = pd.Timestamp(start, unit="s", tz="UTC").date()
    rows = []
    # Keep rejected minutes so trimming uses the original timeline.
    for minute in range(int((time[-1] - start) // 60)):
        a = start + minute * 60
        b = a + 60
        rows.append((day, start, minute, np.nan, np.nan, np.nan, False))
        if any(left < b and right > a for left, right in pauses):
            continue
        lo = time.searchsorted(a, side="right") - 1
        hi = time.searchsorted(b, side="left")
        idx = np.arange(lo, hi)
        dt = time[idx + 1] - time[idx]
        if (dt > 10).any() or (speed[lo:hi + 1] < 1.5).any():
            continue
        left = np.maximum(time[idx], a)
        right = np.minimum(time[idx + 1], b)
        # Interpolate endpoints at the midpoint of each clipped interval.
        frac = ((left + right) / 2 - time[idx]) / dt
        h = hr[idx] + frac * (hr[idx + 1] - hr[idx])
        v = speed[idx] + frac * (speed[idx + 1] - speed[idx])
        ok = (h >= 40) & (h <= 230) & (v >= 1.5) & (v <= 7)
        w = (right - left)[ok]
        if w.sum() < 54:
            continue
        bpm = np.average(h[ok], weights=w)
        velocity = np.average(v[ok], weights=w)
        stable = (np.average((h[ok] - bpm) ** 2, weights=w) <= 25
                  and np.average((v[ok] - velocity) ** 2, weights=w) <= (0.08 * velocity) ** 2)
        z0, z1 = np.interp([a, b], time[lo:hi + 1], altitude[lo:hi + 1])
        slope = (z1 - z0) * 100 / (velocity * 60)
        rows[-1] = (day, start, minute, bpm, 1000 / velocity, slope, stable)
    return rows


def load_directory(folder):
    """Read only explicitly selected local FIT files. Never substitute demo rows."""
    path = Path(folder)
    if not path.is_dir():
        raise ValueError("FIT directory not found")
    rows, seen, skipped = [], set(), 0
    for f in sorted(path.iterdir()):
        if f.is_symlink() or f.suffix.lower() != ".fit" or not f.is_file():
            continue
        try:
            run = read_run(f)
        except (fitdecode.FitError, OSError, ValueError, OverflowError):
            skipped += 1
            continue
        key = run[0][1]
        if key in seen:
            skipped += 1
            continue
        seen.add(key)
        rows.extend(run)
    if not rows:
        raise ValueError("No readable single-session running FIT files")
    columns = ["day", "run", "minute", "hr", "pace", "grade", "stable"]
    return Batch(pd.DataFrame(rows, columns=columns), "local_fit", skipped)
