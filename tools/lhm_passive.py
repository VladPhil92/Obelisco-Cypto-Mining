"""Read-only bounded LHM CSV diagnostic; not a live engine sensor or exporter."""
import argparse
import csv
import json
import math
import os
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

HEAD = 65536
TAIL = 262144
SENSORS = {
    "/intelcpu/0/temperature/0": "Core Max",
    "/intelcpu/0/temperature/8": "CPU Package",
    "/intelcpu/0/power/0": "CPU Package",
}


def offset(value):
    if len(value) != 6 or value[0] not in "+-" or value[3] != ":":
        raise ValueError("Explicit fixed offset required: e.g. -05:00.")
    if not (value[1:3].isascii() and value[1:3].isdigit()
            and value[4:].isascii() and value[4:].isdigit()):
        raise ValueError("Invalid offset.")
    h, m = int(value[1:3]), int(value[4:])
    if h > 14 or m > 59 or (h == 14 and m):
        raise ValueError("Invalid offset.")
    return timezone(timedelta(minutes=(h * 60 + m) * (-1 if value[0] == "-" else 1)))


def snapshot(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Regular CSV required.")
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size <= 0:
            raise ValueError("Regular nonempty CSV required.")
        header = stream.read(HEAD).splitlines(keepends=True)[:2]
        if len(header) != 2 or not all(x.endswith(b"\n") for x in header):
            raise ValueError("Incomplete headers.")
        start = max(sum(map(len, header)), before.st_size - TAIL)
        stream.seek(start)
        raw = stream.read(min(TAIL, before.st_size - start))
        after = os.fstat(stream.fileno())
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("CSV changed during snapshot; retry.")
    if start > sum(map(len, header)):
        _, sep, raw = raw.partition(b"\n")
        if not sep:
            raise ValueError("No complete sample.")
    if not raw.endswith(b"\n"):
        raise ValueError("Incomplete last sample; retry.")
    # Supported format: one physical line per row, UTF-8, comma separated.
    ids, names = [next(csv.reader([x.decode("utf-8-sig").rstrip("\r\n")], strict=True)) for x in header]
    data = raw.decode("utf-8").splitlines()
    return ids, names, data[-10:]


def number(value, low, high):
    v = float(value)
    if not math.isfinite(v) or not low <= v <= high:
        raise ValueError("Sensor value outside bounds.")
    return v


def evaluate(ids, names, lines, tz, now):
    if not (len(ids) == len(names) and 1 < len(ids) <= 1024 and ids[0] == "" and names[0] == "Time"):
        raise ValueError("Unexpected CSV header.")
    idx = {}
    for key, label in SENSORS.items():
        if ids.count(key) != 1:
            raise ValueError("Missing or duplicate selected sensor.")
        i = ids.index(key)
        if names[i] != label:
            raise ValueError("Sensor label mismatch.")
        idx[key] = i
    if not 3 <= len(lines) <= 10:
        raise ValueError("Need at least three complete recent samples.")
    points = []
    for line in lines:
        row = next(csv.reader([line], strict=True))
        if len(row) != len(ids):
            raise ValueError("Incomplete or inconsistent sample.")
        stamp = datetime.strptime(row[0], "%m/%d/%Y %H:%M:%S").replace(tzinfo=tz)
        core = number(row[idx["/intelcpu/0/temperature/0"]], -10, 125)
        package = number(row[idx["/intelcpu/0/temperature/8"]], -10, 125)
        power = number(row[idx["/intelcpu/0/power/0"]], 0, 1000)
        if points and not 0 < (stamp - points[-1][0]).total_seconds() <= 2:
            raise ValueError("Repeated, reversed or missing sample timestamps.")
        points.append((stamp, core, package, power))
    age = (now - points[-1][0]).total_seconds()
    if not -1 <= age <= 5:
        raise ValueError("Last sample stale or future-dated.")
    peak = max(max(p[1], p[2]) for p in points)
    return {"schema": 1, "scope": "lhm_passive_diagnostic_only",
            "samples": len(points), "last_sample_utc": points[-1][0].astimezone(timezone.utc).isoformat(),
            "age_seconds": round(age, 3), "latest_core_max_c": points[-1][1],
            "latest_cpu_package_c": points[-1][2], "observed_peak_c": peak,
            "latest_cpu_package_watts": points[-1][3], "wall_watts": None,
            "provisional_75c_threshold_reached": peak >= 75,
            "physical_hardware_validated": False, "operational_authorization": False,
            "mining_performed": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--utc-offset", required=True)
    args = parser.parse_args(argv)
    try:
        report = evaluate(*snapshot(args.csv), offset(args.utc_offset), datetime.now(timezone.utc))
    except (OSError, ValueError, OverflowError, csv.Error, StopIteration):
        parser.exit(2, "LHM diagnostic blocked: invalid, changing or stale CSV; check format and live logging.\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
