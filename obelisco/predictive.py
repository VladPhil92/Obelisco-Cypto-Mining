"""Offline RC system identification and independent session validation.

No hardware access, process launch, network or mining. Input provenance is declared.
"""
import hashlib
import json
import math
import statistics
from .validation import read_json
from .twin import number, integer, exact_keys

VERSION = "rc-identification-v1"


def parse(data):
    exact_keys(data, ("schema", "source", "sessions"), "dataset")
    if type(data["schema"]) is not int or data["schema"] != 1 or data["source"] not in ("synthetic", "measured"):
        raise ValueError("Esquema u origen inválido.")
    sessions = data["sessions"]
    if not isinstance(sessions, list) or not 8 <= len(sessions) <= 60:
        raise ValueError("Se requieren 8 a 60 sesiones independientes.")
    ids, fingerprints, groups = set(), set(), {k: [] for k in ("train", "calibration", "test")}
    total = 0
    for s in sessions:
        exact_keys(s, ("id", "split", "points"), "session")
        sid, split, points = s["id"], s["split"], s["points"]
        if not isinstance(sid, str) or not 1 <= len(sid) <= 80 or sid in ids or split not in groups:
            raise ValueError("ID duplicado o partición inválida.")
        ids.add(sid)
        if not isinstance(points, list) or not 5 <= len(points) <= 500:
            raise ValueError("Cada sesión requiere 5 a 500 puntos.")
        total += len(points)
        if total > 6000:
            raise ValueError("Dataset demasiado grande.")
        clean = []
        for p in points:
            exact_keys(p, ("elapsed_s", "ambient_c", "cpu_heat_w", "wall_w", "hashrate_hs", "temperature_c"), "point")
            q = {"elapsed_s": number(p["elapsed_s"], 0, 86400, "elapsed_s"),
                 "ambient_c": number(p["ambient_c"], 0, 60, "ambient_c"),
                 "cpu_heat_w": number(p["cpu_heat_w"], 0, 1000, "cpu_heat_w"),
                 "wall_w": number(p["wall_w"], 1, 10000, "wall_w"),
                 "hashrate_hs": number(p["hashrate_hs"], 0, 1e9, "hashrate_hs"),
                 "temperature_c": number(p["temperature_c"], -10, 125, "temperature_c")}
            if q["cpu_heat_w"] > q["wall_w"]:
                raise ValueError("Calor CPU superior a potencia de pared.")
            if not clean and q["elapsed_s"] != 0:
                raise ValueError("La sesión debe iniciar en t=0.")
            if clean and not 0.1 <= q["elapsed_s"] - clean[-1]["elapsed_s"] <= 120:
                raise ValueError("Intervalo temporal inválido o brecha excesiva.")
            clean.append(q)
        fingerprint = hashlib.sha256(json.dumps(clean, sort_keys=True).encode()).hexdigest()
        if fingerprint in fingerprints:
            raise ValueError("Serie duplicada entre sesiones.")
        fingerprints.add(fingerprint)
        groups[split].append({"id": sid, "points": clean})
    if len(groups["train"]) < 2 or len(groups["calibration"]) < 5 or len(groups["test"]) < 1:
        raise ValueError("Mínimo 2 sesiones train, 5 calibration y 1 test.")
    # Require heat variation and both increasing and decreasing heat in training.
    heat = [p["cpu_heat_w"] for s in groups["train"] for p in s["points"][:-1]]
    changes = [b["cpu_heat_w"] - a["cpu_heat_w"] for s in groups["train"]
               for a, b in zip(s["points"][:-2], s["points"][1:-1])]
    if max(heat)-min(heat) < 5 or not any(v > 0 for v in changes) or not any(v < 0 for v in changes):
        raise ValueError("Entrenamiento requiere excitación térmica de calentamiento y enfriamiento.")
    return groups


def rollout(points, resistance, tau):
    """Free-run prediction using only first temperature and known interval inputs."""
    temp = points[0]["temperature_c"]
    predictions = [temp]
    for a, b in zip(points, points[1:]):
        dt = b["elapsed_s"] - a["elapsed_s"]
        equilibrium = a["ambient_c"] + resistance * a["cpu_heat_w"]
        temp += (equilibrium-temp) * (-math.expm1(-dt/tau))
        predictions.append(temp)
    return predictions


def residuals(session, resistance, tau):
    pts = session["points"]
    return [p["temperature_c"] - y for p, y in zip(pts, rollout(pts, resistance, tau))][1:]


def metrics(errors):
    return {"count": len(errors), "mae_c": statistics.mean(abs(v) for v in errors),
            "rmse_c": math.sqrt(statistics.mean(v*v for v in errors)),
            "bias_observed_minus_predicted_c": statistics.mean(errors),
            "max_abs_error_c": max(abs(v) for v in errors)}


def fit(train):
    # Compile the same recurrence inputs once; keep the exact floating-point
    # operation order and statistics.mean (equal weight per session).
    prepared=[]
    for session in train:
        points=session["points"]
        prepared.append((points[0]["temperature_c"], [
            (b["elapsed_s"]-a["elapsed_s"],a["ambient_c"],a["cpu_heat_w"],b["temperature_c"])
            for a,b in zip(points,points[1:])]))

    def weights(tau):
        # Per-stage, per-tau temporary data; no unbounded or cross-request cache.
        return [(initial,[(ambient,heat,observed,-math.expm1(-dt/tau))
                          for dt,ambient,heat,observed in steps])
                for initial,steps in prepared]

    def loss(r, weighted):
        def squared_errors(initial, steps):
            temp=initial
            for ambient,heat,observed,weight in steps:
                equilibrium=ambient+r*heat
                temp+=(equilibrium-temp)*weight
                value=observed-temp
                yield value*value
        return statistics.mean(statistics.mean(squared_errors(initial,steps))
                               for initial,steps in weighted)
    # Bounded deterministic search in log-space, then local refinements.
    bounds = [(math.log(.03), math.log(3)), (math.log(5), math.log(3600))]
    intervals = bounds[:]
    best = (float("inf"), 0, 0)
    evaluations = 0
    for _ in range(4):
        grid = [[lo+(hi-lo)*i/12 for i in range(13)] for lo, hi in intervals]
        # The tuple comparison preserves the original deterministic tie-break
        # independently of traversal order. Only 13 exponent-weight passes/stage.
        resistances=[(x,math.exp(x)) for x in grid[0]]
        for y in grid[1]:
            weighted=weights(math.exp(y))
            for x,r in resistances:
                candidate = (loss(r, weighted), x, y)
                evaluations += 1
                if candidate < best:
                    best = candidate
        intervals = [(max(bound[0], center-(hi-lo)/12), min(bound[1], center+(hi-lo)/12))
                     for (lo, hi), bound, center in zip(intervals, bounds, best[1:])]
    r, tau = math.exp(best[1]), math.exp(best[2])
    at_boundary = any(abs(v-lo) < 1e-7 or abs(v-hi) < 1e-7
                      for v, (lo, hi) in zip(best[1:], bounds))
    return {"resistance_k_per_w": r, "tau_s": tau, "capacitance_j_per_k": tau/r,
            "training_session_weighted_rmse_c": math.sqrt(best[0]),
            "objective_evaluations": evaluations, "at_search_boundary": at_boundary}


def session_band(calibration, r, tau, alpha):
    # Split conformal using the maximum absolute residual of each whole session.
    # Validity requires exchangeable independent sessions; not guaranteed here.
    scores = sorted(max(abs(v) for v in residuals(s, r, tau)) for s in calibration)
    rank = math.ceil((len(scores)+1)*(1-alpha))
    return (scores[rank-1] if rank <= len(scores) else None), scores, rank


def energy_summary(points, tariff):
    # Interval inputs are zero-order-held; final row is endpoint only.
    joules = hashes = 0.0
    for a, b in zip(points, points[1:]):
        dt = b["elapsed_s"]-a["elapsed_s"]
        joules += a["wall_w"]*dt
        hashes += a["hashrate_hs"]*dt
    return {"integrated_wall_joules": joules, "integrated_hashrate_estimate": hashes,
            "hashes_per_joule_estimate": hashes/joules,
            "electricity_cop_estimate": joules/3.6e6*tariff}


def evaluate(data, alpha=.2, max_rmse=3.0, max_temp=75.0, tariff=900.0):
    alpha = number(alpha, .01, .5, "alpha")
    max_rmse = number(max_rmse, .1, 20, "max_rmse")
    max_temp = number(max_temp, 40, 85, "max_temp")
    tariff = number(tariff, 0, 100000, "tariff")
    groups = parse(data)
    model = fit(groups["train"])
    r, tau = model["resistance_k_per_w"], model["tau_s"]
    band, scores, rank = session_band(groups["calibration"], r, tau, alpha)
    tests, errors, baseline_errors = [], [], []
    for s in groups["test"]:
        pts = s["points"]
        pred = rollout(pts, r, tau)
        err = [p["temperature_c"] - v for p, v in zip(pts, pred)][1:]
        persistence = [p["temperature_c"]-pts[0]["temperature_c"] for p in pts[1:]]
        errors.extend(err)
        baseline_errors.extend(persistence)
        anomalies = []
        trace = []
        for i, (p, v) in enumerate(zip(pts, pred)):
            anomaly = i > 0 and band is not None and abs(p["temperature_c"]-v) > band
            if anomaly:
                anomalies.append(p["elapsed_s"])
            trace.append({"elapsed_s": p["elapsed_s"], "predicted_c": v,
                          "observed_c": p["temperature_c"],
                          "lower_c": v-band if band is not None else None,
                          "upper_c": v+band if band is not None else None,
                          "outside_calibrated_band": anomaly,
                          "predicted_upper_at_or_above_limit": v+band >= max_temp if band is not None else None})
        tests.append({"id": s["id"], "metrics": metrics(err), "persistence_metrics": metrics(persistence),
                      "whole_session_covered": not anomalies if band is not None else None,
                      "anomaly_times_s": anomalies, "energy": energy_summary(pts, tariff),
                      "trace": trace})
    result_metrics = metrics(errors)
    baseline = metrics(baseline_errors)
    coverage = (sum(t["whole_session_covered"] for t in tests)/len(tests)) if band is not None else None
    reasons = []
    if model["at_search_boundary"]:
        reasons.append("fit_at_search_boundary")
    if band is None:
        reasons.append("insufficient_calibration_for_requested_coverage")
    if result_metrics["rmse_c"] > max_rmse:
        reasons.append("test_rmse_above_limit")
    if result_metrics["rmse_c"] >= baseline["rmse_c"]:
        reasons.append("does_not_beat_persistence")
    if coverage is not None and coverage < 1-alpha:
        reasons.append("observed_session_coverage_below_target")
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return {"schema": 1, "model": VERSION, "source": data["source"], "input_sha256": digest,
            "split_counts": {k: len(v) for k, v in groups.items()}, "fit": model,
            "calibration": {"alpha": alpha, "target_session_coverage": 1-alpha,
                            "max_residual_scores_c": scores, "rank": rank, "band_halfwidth_c": band},
            "test_metrics": result_metrics, "persistence_metrics": baseline,
            "empirical_test_session_coverage": coverage, "test_sessions": tests,
            "thresholds": {"max_rmse_c": max_rmse, "max_temp_c": max_temp, "tariff_cop_kwh": tariff},
            "passes_exploratory_checks": not reasons, "rejection_reasons": reasons,
            "hardware_recommendation": None, "operational_authorization": False,
            "limitations": "Validación offline con entradas de carga conocidas, no pronóstico de cargas futuras. Origen e independencia declarados, no autenticados. Bandas requieren sesiones intercambiables; cobertura empírica no garantiza seguridad. Energía y hashes integrados desde entradas, no predichos. No controla minería."}


def load_evaluation(path, alpha=.2, max_rmse=3.0, max_temp=75.0, tariff=900.0):
    return evaluate(read_json(path, 1500000), alpha, max_rmse, max_temp, tariff)
