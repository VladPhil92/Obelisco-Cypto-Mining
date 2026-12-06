"""Synthetic thermal/energy digital twin; never starts processes or accesses hardware."""
import hashlib
import json
import math
import random
import statistics
from dataclasses import dataclass, asdict
from pathlib import Path

MODEL_VERSION = "rc1-v1"

def number(value, low, high, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name}: valor fuera de [{low}, {high}].")
    return float(value)

def integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name}: entero fuera de [{low}, {high}].")
    return value

def exact_keys(data, keys, name):
    if not isinstance(data, dict) or set(data) != set(keys):
        raise ValueError(f"{name}: campos requeridos: {', '.join(keys)}.")

@dataclass(frozen=True)
class Profile:
    threads: int
    hashrate_hs: float
    wall_watts: float
    cpu_heat_watts: float

@dataclass(frozen=True)
class Environment:
    ambient_c: float
    initial_c: float
    resistance_k_per_w: float
    capacitance_j_per_k: float

@dataclass(frozen=True)
class Limits:
    max_temp_c: float
    max_wall_watts: float
    seconds: int

def temperature(initial, ambient, resistance, capacitance, heat, elapsed):
    """Closed-form first-order RC step response for constant heat input."""
    equilibrium = ambient + resistance * heat
    return initial + (equilibrium - initial) * (-math.expm1(-elapsed / (resistance * capacitance)))

def thermal_crossing(env, heat, limit):
    """First exact time reaching upper limit, or None if never reached."""
    if env.initial_c >= limit:
        return 0.0
    equilibrium = env.ambient_c + env.resistance_k_per_w * heat
    if equilibrium <= limit:
        return None
    fraction = (limit - env.initial_c) / (equilibrium - env.initial_c)
    if fraction >= 1:
        return None
    return -env.resistance_k_per_w * env.capacitance_j_per_k * math.log1p(-fraction)

def simulate(profile, env, limits, tariff, trace_step=0):
    duration = float(limits.seconds)
    reason = "completed"
    if env.initial_c >= limits.max_temp_c:
        duration, reason = 0.0, "initial_temperature"
    elif profile.wall_watts >= limits.max_wall_watts:
        duration, reason = 0.0, "power_limit"
    else:
        crossing = thermal_crossing(env, profile.cpu_heat_watts, limits.max_temp_c)
        if crossing is not None and crossing <= duration:
            duration, reason = crossing, "thermal_limit"
    end = temperature(env.initial_c, env.ambient_c, env.resistance_k_per_w,
                      env.capacitance_j_per_k, profile.cpu_heat_watts, duration)
    energy = profile.wall_watts * duration
    hashes = profile.hashrate_hs * duration
    result = {"threads": profile.threads, "status": reason, "duration_s": duration,
              "peak_temp_c": max(env.initial_c, end), "end_temp_c": end,
              "equilibrium_c": env.ambient_c + env.resistance_k_per_w * profile.cpu_heat_watts,
              "wall_joules": energy, "wall_kwh": energy / 3.6e6,
              "modeled_hashes": hashes, "hashes_per_joule": hashes / energy if energy else None,
              "electricity_cop": energy / 3.6e6 * tariff,
              "cop_per_million_hashes": (energy / hashes) / 3.6 * tariff if hashes else None}
    if trace_step:
        points = [float(t) for t in range(0, math.ceil(duration), trace_step) if t < duration]
        points.append(duration)
        result["trace"] = [{"elapsed_s": t, "temperature_c": temperature(
            env.initial_c, env.ambient_c, env.resistance_k_per_w, env.capacitance_j_per_k,
            profile.cpu_heat_watts, t), "wall_joules": profile.wall_watts * t,
            "modeled_hashes": profile.hashrate_hs * t} for t in points]
    return result

def parse(data):
    exact_keys(data, ("schema", "source", "environment", "limits", "tariff_cop_kwh",
                      "profiles", "sensitivity"), "config")
    if type(data["schema"]) is not int or data["schema"] != 1 or data["source"] != "synthetic":
        raise ValueError("Solo esquema 1 con source=synthetic; no es un modelo calibrado.")
    e = data["environment"]
    exact_keys(e, ("ambient_c", "initial_c", "resistance_k_per_w", "capacitance_j_per_k"), "environment")
    env = Environment(number(e["ambient_c"], 0, 55, "ambient"),
                      number(e["initial_c"], 0, 110, "initial"),
                      number(e["resistance_k_per_w"], .01, 5, "R"),
                      number(e["capacitance_j_per_k"], 1, 20000, "C"))
    l = data["limits"]
    exact_keys(l, ("max_temp_c", "max_wall_watts", "seconds"), "limits")
    limits = Limits(number(l["max_temp_c"], 40, 85, "temperature limit"),
                    number(l["max_wall_watts"], 1, 10000, "power limit"),
                    integer(l["seconds"], 1, 86400, "seconds"))
    tariff = number(data["tariff_cop_kwh"], 0, 100000, "tariff")
    p = data["profiles"]
    if not isinstance(p, list) or not 1 <= len(p) <= 32:
        raise ValueError("Se requieren 1 a 32 perfiles.")
    profiles = []
    for item in p:
        exact_keys(item, ("threads", "hashrate_hs", "wall_watts", "cpu_heat_watts"), "profile")
        profile = Profile(integer(item["threads"], 1, 64, "threads"),
                          number(item["hashrate_hs"], 1, 1e9, "hashrate"),
                          number(item["wall_watts"], 1, 10000, "wall watts"),
                          number(item["cpu_heat_watts"], 0, 10000, "CPU heat"))
        if profile.cpu_heat_watts > profile.wall_watts:
            raise ValueError("Calor CPU no puede superar potencia de pared.")
        profiles.append(profile)
    if len({p.threads for p in profiles}) != len(profiles):
        raise ValueError("Perfiles duplicados.")
    s = data["sensitivity"]
    exact_keys(s, ("ambient_delta_c", "resistance_fraction", "capacitance_fraction",
                   "wall_power_fraction", "heat_fraction", "hashrate_fraction"), "sensitivity")
    sensitivity = {key: number(value, 0, 15 if key == "ambient_delta_c" else .5, key)
                   for key, value in s.items()}
    if env.ambient_c - sensitivity["ambient_delta_c"] < 0 or env.ambient_c + sensitivity["ambient_delta_c"] > 70:
        raise ValueError("Rango ambiente fuera del dominio.")
    return env, limits, tariff, sorted(profiles, key=lambda p: p.threads), sensitivity

def percentile(values, q):
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    lo = int(index)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (index - lo)

def study(data, scenarios=128, seed=2026, trace_step=60):
    scenarios = integer(scenarios, 1, 2000, "scenarios")
    seed = integer(seed, 0, 2**32-1, "seed")
    trace_step = integer(trace_step, 1, 86400, "trace_step")
    env, limits, tariff, profiles, s = parse(data)
    if math.ceil(limits.seconds / trace_step) * len(profiles) > 20000:
        raise ValueError("Traza demasiado grande; aumenta trace-step.")
    rng = random.Random(seed)
    # Matched perturbations across profiles; independent uniform input assumptions.
    perturbations = [{key: rng.uniform(-value, value) for key, value in sorted(s.items())}
                     for _ in range(scenarios)]
    # Explicit adverse corner, even if random draws never hit it.
    stress = {key: (-value if key in {"capacitance_fraction", "hashrate_fraction"} else value)
              for key, value in s.items()}
    reports = []
    for p in profiles:
        nominal = simulate(p, env, limits, tariff, trace_step)
        def evaluate(d):
            varied = Environment(env.ambient_c + d["ambient_delta_c"],
                                 env.initial_c + d["ambient_delta_c"],
                                 env.resistance_k_per_w * (1 + d["resistance_fraction"]),
                                 env.capacitance_j_per_k * (1 + d["capacitance_fraction"]))
            wall = p.wall_watts * (1 + d["wall_power_fraction"])
            heat = min(wall, p.cpu_heat_watts * (1 + d["heat_fraction"]))
            profile = Profile(p.threads, p.hashrate_hs * (1 + d["hashrate_fraction"]), wall, heat)
            return simulate(profile, varied, limits, tariff)
        samples = [evaluate(d) for d in perturbations]
        adverse = evaluate(stress)
        complete = [r for r in samples if r["status"] == "completed"]
        efficiencies = [r["hashes_per_joule"] for r in complete]
        rates = [r["modeled_hashes"] / r["duration_s"] for r in complete]
        reports.append({"threads": p.threads, "nominal": nominal, "adverse_corner": adverse,
                        "scenario_count": scenarios, "completed_count": len(complete),
                        "modeled_stop_fraction": 1 - len(complete) / scenarios,
                        "peak_temp_p95_c": percentile([r["peak_temp_c"] for r in samples], .95),
                        "completed_efficiency_p05": percentile(efficiencies, .05) if efficiencies else None,
                        "completed_hashrate_p05": percentile(rates, .05) if rates else None,
                        "scenario_eligible": nominal["status"] == adverse["status"] == "completed" and len(complete) == scenarios})
    # Pareto front: only profiles completing every modeled run and adverse corner.
    eligible = [r for r in reports if r["scenario_eligible"]]
    frontier = []
    for a in eligible:
        x, y = a["completed_efficiency_p05"], a["completed_hashrate_p05"]
        dominated = any(b["completed_efficiency_p05"] >= x and b["completed_hashrate_p05"] >= y
                        and (b["completed_efficiency_p05"] > x or b["completed_hashrate_p05"] > y)
                        for b in eligible)
        if not dominated:
            frontier.append(a["threads"])
    winner = max(eligible, key=lambda r: (r["completed_efficiency_p05"], -r["threads"])) if eligible else None
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return {"schema": 1, "model": MODEL_VERSION, "source": "synthetic", "input_sha256": digest,
            "seed": seed, "scenarios": scenarios, "trace_step_s": trace_step,
            "environment": asdict(env), "limits": asdict(limits), "tariff_cop_kwh": tariff,
            "sensitivity": s, "profiles": reports, "pareto_threads": frontier,
            "modeled_best_efficiency_threads": winner["threads"] if winner else None,
            "hardware_recommendation": None,
            "limitations": "Modelo RC no calibrado; tasas y potencias hipotéticas constantes. Fracciones de parada dependen de escenarios artificiales, no son probabilidades físicas. No autoriza minería."}

def load_study(path, scenarios=128, seed=2026, trace_step=60):
    with Path(path).open(encoding="utf-8") as stream:
        content = stream.read(65537)
    if len(content) > 65536:
        raise ValueError("Configuración demasiado grande.")
    return study(json.loads(content), scenarios, seed, trace_step)
