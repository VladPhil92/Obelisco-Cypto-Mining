"""Offline, deterministic, paired-block experimental optimizer.

No process launch, mining, network, or application of profiles.
Energy measurements are wall-meter integrals over matched windows.
"""
import csv
import math
import random
import statistics
from collections import defaultdict

FIELDS = ("block", "threads", "seconds", "hashes", "wall_joules",
          "peak_temp_c", "status", "source")

def positive(value, name):
    v = float(value)
    if not math.isfinite(v) or v <= 0:
        raise ValueError(f"{name}: se requiere valor positivo y finito.")
    return v

def integer(value, name, low, high):
    v = int(value)
    if str(v) != str(value) or not low <= v <= high:
        raise ValueError(f"{name}: entero entre {low} y {high}.")
    return v

def plan(max_threads, blocks=6, seconds=120, seed=2026):
    max_threads = integer(max_threads, "threads", 2, 64)
    blocks = integer(blocks, "blocks", 5, 30)
    seconds = integer(seconds, "seconds", 30, 600)
    rng = random.Random(seed)
    # Keep candidate count bounded; use powers of 2 plus upper endpoint.
    profiles = sorted({1, max_threads} | {2**i for i in range(1, 7) if 2**i <= max_threads})
    trials = []
    for block in range(1, blocks + 1):
        order = profiles[:]
        rng.shuffle(order)
        for position, threads in enumerate(order, 1):
            trials.append({"block": block, "order": position, "threads": threads,
                           "measurement_seconds": seconds})
    return {"schema": 1, "seed": seed, "baseline_threads": 1, "profiles": profiles,
            "blocks": blocks, "trials": trials,
            "instructions": "Plan offline; validar hilos <= mitad CPU lógica. Calentamiento y enfriamiento separados, mismos límites, medir energía de pared. No ejecuta cargas."}

def read_trials(path):
    rows = []
    seen = set()
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not set(FIELDS).issubset(reader.fieldnames):
            raise ValueError("CSV incompleto; consultar docs/RESEARCH.md.")
        for raw in reader:
            if len(rows) >= 2000:
                raise ValueError("Máximo 2000 ensayos por análisis.")
            block = integer(raw["block"], "block", 1, 1000)
            threads = integer(raw["threads"], "threads", 1, 64)
            key = (block, threads)
            if key in seen:
                raise ValueError("Ensayo duplicado por bloque y perfil.")
            seen.add(key)
            if raw["status"] not in {"ok", "safety_stop", "failed"}:
                raise ValueError("Estado desconocido.")
            if raw["source"] not in {"measured", "synthetic"}:
                raise ValueError("Origen de medición desconocido.")
            row = {"block": block, "threads": threads, "status": raw["status"], "source": raw["source"]}
            if raw["status"] == "ok":
                row["seconds"] = positive(raw["seconds"], "seconds")
                row["hashes"] = integer(raw["hashes"], "hashes", 1, 10**15)
                row["joules"] = positive(raw["wall_joules"], "wall_joules")
                temp = float(raw["peak_temp_c"])
                if not math.isfinite(temp) or not -10 <= temp <= 125:
                    raise ValueError("Temperatura inválida.")
                row["peak"] = temp
                row["rate"] = row["hashes"] / row["seconds"]
                row["watts"] = row["joules"] / row["seconds"]
                row["efficiency"] = row["hashes"] / row["joules"]
                if not all(math.isfinite(row[k]) and row[k] > 0 for k in ("rate", "watts", "efficiency")):
                    raise ValueError("Métrica derivada fuera de rango.")
            rows.append(row)
    if not rows or len({r["source"] for r in rows}) != 1:
        raise ValueError("Datos vacíos o mezcla de mediciones reales y sintéticas.")
    return rows

def analyze(path, baseline=1, min_blocks=5, max_temp=75, max_watts=150,
            min_gain=0.05, min_rate_ratio=0.90, tariff=900):
    baseline = integer(baseline, "baseline", 1, 64)
    min_blocks = integer(min_blocks, "min_blocks", 5, 30)
    for value, lo, hi, name in ((max_temp, 40, 85, "max_temp"), (max_watts, 1, 10000, "max_watts"),
                                (min_gain, 0, 1, "min_gain"), (min_rate_ratio, 0.1, 1, "min_rate_ratio"),
                                (tariff, 0, 100000, "tariff")):
        if not math.isfinite(value) or not lo <= value <= hi:
            raise ValueError(f"{name}: fuera de rango.")
    rows = read_trials(path)
    grouped = defaultdict(dict)
    for row in rows:
        grouped[row["threads"]][row["block"]] = row
    if baseline not in grouped:
        raise ValueError("Falta perfil de referencia.")
    blocks = set().union(*(set(g) for g in grouped.values()))
    def allowed(row):
        return row["status"] == "ok" and row["peak"] < max_temp and row["watts"] < max_watts
    base = grouped[baseline]
    baseline_valid = len(blocks) >= min_blocks and set(base) == blocks and all(allowed(r) for r in base.values())
    results = []
    for threads, trials in sorted(grouped.items()):
        reasons = []
        if not baseline_valid:
            reasons.append("baseline_incomplete_or_unsafe")
        if set(trials) != blocks or len(trials) < min_blocks:
            reasons.append("incomplete_blocks")
        if any(not allowed(r) for r in trials.values()):
            reasons.append("failed_or_limit_exceeded")
        paired = []
        for block in sorted(set(trials) & set(base)):
            a, b = trials[block], base[block]
            if not allowed(a) or not allowed(b):
                continue
            if abs(a["seconds"] / b["seconds"] - 1) > 0.05:
                reasons.append("unmatched_measurement_windows")
                continue
            paired.append((a["efficiency"] / b["efficiency"] - 1, a["rate"] / b["rate"]))
        if len(paired) < min_blocks:
            reasons.append("insufficient_valid_pairs")
        gains = [g for g, _ in paired]
        ratios = [r for _, r in paired]
        if threads != baseline and gains and min(gains) < min_gain:
            reasons.append("gain_not_consistent")
        if ratios and min(ratios) < min_rate_ratio:
            reasons.append("throughput_below_floor")
        valid = [r for r in trials.values() if allowed(r)]
        efficiency = statistics.median(r["efficiency"] for r in valid) if valid else None
        results.append({"threads": threads, "eligible": not reasons, "reasons": sorted(set(reasons)),
                        "valid_pairs": len(paired), "median_hashes_per_joule": efficiency,
                        "median_hashrate_hs": statistics.median(r["rate"] for r in valid) if valid else None,
                        "median_wall_watts": statistics.median(r["watts"] for r in valid) if valid else None,
                        "median_paired_gain": statistics.median(gains) if gains else None,
                        "worst_observed_paired_gain": min(gains) if gains else None,
                        "worst_observed_rate_ratio": min(ratios) if ratios else None,
                        "electricity_cop_per_million_hashes": tariff * 1e6 / (efficiency * 3.6e6) if efficiency else None})
    eligible = [r for r in results if r["eligible"]]
    winner = max(eligible, key=lambda r: (r["median_paired_gain"], -r["threads"])) if eligible else None
    return {"schema": 1, "source": rows[0]["source"], "baseline_threads": baseline,
            "baseline_valid": baseline_valid, "blocks": len(blocks),
            "thresholds": {"min_blocks": min_blocks, "max_temp_c": max_temp, "max_average_wall_watts": max_watts,
                           "min_gain": min_gain, "min_rate_ratio": min_rate_ratio, "tariff_cop_kwh": tariff},
            "selected_threads": winner["threads"] if winner else None,
            "hardware_recommendation": winner["threads"] if winner and rows[0]["source"] == "measured" else None,
            "profiles": results,
            "interpretation": "Comparación exploratoria, mínimo observado no es intervalo de confianza. Validar en bloques independientes. Nunca aplica perfiles ni demuestra seguridad física."}
