"""Passive bounded review across LHM CSV rotation; never start or authorize a workload."""
import argparse
import csv
import json
import os
import re
import stat
from datetime import datetime, timezone
from pathlib import Path
from tools.lhm_passive import SENSORS, number, offset

NAME = re.compile(r"LibreHardwareMonitorLog-\d{4}-\d{2}-\d{2}(?:-\d+)?\.csv")
MAX_FILES = 30
MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 2000
MEM = "/ram/data/1"


def parse_csv(raw, tz):
    if not raw.endswith(b"\n"):
        raise ValueError("Incomplete CSV.")
    lines = raw.decode("utf-8-sig").splitlines()
    if not 3 <= len(lines) <= MAX_ROWS + 2:
        raise ValueError("CSV row count outside bounds.")
    ids, labels = [next(csv.reader([x], strict=True)) for x in lines[:2]]
    if not (len(ids) == len(labels) and 1 < len(ids) <= 1024
            and ids[0] == "" and labels[0] == "Time"):
        raise ValueError("Invalid headers.")
    indices = {}
    for key, label in dict(SENSORS, **{MEM: "Memory Available"}).items():
        if ids.count(key) != 1 or labels[ids.index(key)] != label:
            raise ValueError("Missing or ambiguous selected sensor.")
        indices[key] = ids.index(key)
    points = []
    for line in lines[2:]:
        row = next(csv.reader([line], strict=True))
        if len(row) != len(ids):
            raise ValueError("Invalid row width.")
        stamp = datetime.strptime(row[0], "%m/%d/%Y %H:%M:%S").replace(tzinfo=tz)
        if points and stamp < points[-1][0]:
            raise ValueError("Reversed timestamps within file.")
        temp = max(number(row[indices[k]], -10, 125) for k in
                   ("/intelcpu/0/temperature/0", "/intelcpu/0/temperature/8"))
        power = number(row[indices["/intelcpu/0/power/0"]], 0, 1000)
        memory = number(row[indices[MEM]], 0, 65536)
        points.append((stamp, temp, power, memory))
    return points


def regular_read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Regular CSV required.")
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= MAX_BYTES:
            raise ValueError("CSV size outside bounds.")
        raw = stream.read(MAX_BYTES + 1)
        after = os.fstat(stream.fileno())
        if (len(raw) != before.st_size or before.st_size != after.st_size
                or before.st_mtime_ns != after.st_mtime_ns):
            raise ValueError("CSV changed while reading.")
    return raw


def review(points, now):
    if not 1 <= len(points) <= MAX_ROWS * MAX_FILES:
        raise ValueError("Invalid sample count.")
    # Retain all readings; for duplicate seconds keep hottest and lowest memory.
    grouped = {}
    for stamp, temp, power, memory in points:
        old = grouped.get(stamp)
        grouped[stamp] = (max(old[0], temp), min(old[1], memory)) if old else (temp, memory)
    stamps = sorted(grouped)
    duration = (stamps[-1] - stamps[0]).total_seconds()
    if duration > 86400:
        raise ValueError("Review scope exceeds 24 hours.")
    missing = int(duration) + 1 - len(stamps)
    age = (now - stamps[-1]).total_seconds()
    peak = max(v[0] for v in grouped.values())
    low = min(v[1] for v in grouped.values())
    # Memory values are LHM reported GiB, not calibrated or a live OS guard.
    reasons = []
    if len(stamps) < 60:
        reasons.append("insufficient_observed_seconds")
    if len(points) != len(stamps):
        reasons.append("duplicate_timestamps")
    if missing:
        reasons.append("missing_seconds")
    if not -1 <= age <= 5:
        reasons.append("last_sample_stale_or_future")
    if peak >= 75:
        reasons.append("provisional_thermal_limit_reached")
    if low < 3:
        reasons.append("provisional_memory_margin_not_met")
    return {"schema": 1, "scope": "passive_rotation_review",
            "samples": len(points), "unique_seconds": len(stamps),
            "duplicate_rows": len(points) - len(stamps), "missing_seconds": missing,
            "first_utc": stamps[0].astimezone(timezone.utc).isoformat(),
            "last_utc": stamps[-1].astimezone(timezone.utc).isoformat(),
            "last_sample_age_seconds": round(age, 3),
            "peak_temperature_c": peak,
            "seconds_at_or_above_75c": sum(v[0] >= 75 for v in grouped.values()),
            "minimum_reported_available_memory_gib": low,
            "maximum_cpu_package_watts": max(p[2] for p in points), "wall_watts": None,
            "diagnostic_flags": reasons, "physical_hardware_validated": False,
            "operational_authorization": False, "mining_performed": False}


def scan_directory(directory, tz, now):
    root = Path(directory)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Regular log directory required.")
    candidates = []
    with os.scandir(root) as entries:
        for i, entry in enumerate(entries):
            if i >= 20000:
                raise ValueError("Directory enumeration limit exceeded.")
            if NAME.fullmatch(entry.name) and entry.is_file(follow_symlinks=False):
                candidates.append((entry.stat(follow_symlinks=False).st_mtime_ns, entry.name))
    selected = sorted(candidates, reverse=True)[:MAX_FILES]
    if not selected:
        raise ValueError("No matching CSV files.")
    points = []
    for _, name in selected:
        points.extend(parse_csv(regular_read(root / name), tz))
    result = review(points, now)
    result["files_reviewed"] = len(selected)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--utc-offset", required=True)
    args = parser.parse_args(argv)
    try:
        result = scan_directory(args.directory, offset(args.utc_offset), datetime.now(timezone.utc))
    except (OSError, ValueError, OverflowError, csv.Error, StopIteration):
        parser.exit(2, "Passive rotation review blocked: incomplete, changed or invalid input.\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
