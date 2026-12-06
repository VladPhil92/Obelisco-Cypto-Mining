"""Finite-domain constrained Bayesian search over a synthetic oracle.

No mining, hardware access, process launch, or automatic configuration.
Gaussian process regression with fixed RBF kernel and Cholesky solves.
"""
import hashlib
import json
import math
import random
from .validation import read_json
from statistics import NormalDist

from .twin import integer, number, parse, study

NORMAL = NormalDist()
VERSION = "gp-cei-v1"


def kernel(a, b, length_scale):
    return math.exp(-0.5 * ((a - b) / length_scale) ** 2)


def cholesky(matrix):
    n = len(matrix)
    lower = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            value = matrix[i][j] - math.fsum(lower[i][k] * lower[j][k] for k in range(j))
            if i == j:
                if not math.isfinite(value) or value <= 0:
                    raise ValueError("Kernel no definido positivo.")
                lower[i][j] = math.sqrt(value)
            else:
                lower[i][j] = value / lower[j][j]
    return lower


def forward(lower, rhs):
    result = []
    for i, row in enumerate(lower):
        result.append((rhs[i] - math.fsum(row[j] * result[j] for j in range(i))) / row[i])
    return result


def backward(lower, rhs):
    result = [0.0] * len(rhs)
    for i in range(len(rhs) - 1, -1, -1):
        result[i] = (rhs[i] - math.fsum(lower[j][i] * result[j] for j in range(i + 1, len(rhs)))) / lower[i][i]
    return result


class GaussianProcess:
    """Unit prior variance, zero prior mean, fixed kernel and observation noise."""
    def __init__(self, x, y, length_scale=.2, noise=.03):
        self.length_scale = number(length_scale, .01, 2, "length_scale")
        self.noise = number(noise, .00001, 1, "noise")
        if not 1 <= len(x) == len(y) <= 32 or len(set(x)) != len(x):
            raise ValueError("Observaciones GP vacías, duplicadas o incompatibles.")
        self.x = [number(v, 0, 1, "x") for v in x]
        matrix = [[kernel(a, b, self.length_scale) + (self.noise ** 2 + 1e-10 if i == j else 0)
                   for j, b in enumerate(self.x)] for i, a in enumerate(self.x)]
        self.lower = cholesky(matrix)
        self.alpha = self._solve_targets(y)

    def _solve_targets(self, y):
        if len(y)!=len(self.x):
            raise ValueError("Dimensiones GP incompatibles.")
        targets=[number(v,-1e9,1e9,"y") for v in y]
        return backward(self.lower,forward(self.lower,targets))

    def _prediction_components(self, x):
        x = number(x, 0, 1, "x")
        cov = [kernel(a, x, self.length_scale) for a in self.x]
        solved = forward(self.lower, cov)
        variance = max(0.0, 1.0 - math.fsum(v*v for v in solved))
        return cov, math.sqrt(variance)

    def predict(self, x):
        cov,sd=self._prediction_components(x)
        return math.fsum(a*b for a,b in zip(cov,self.alpha)),sd


def _surrogate_predictions(observed_x,objective,feasibility,candidate_x):
    # Same inputs, RBF hyperparameters and noise => same covariance factor
    # and latent variance. Targets remain independently solved.
    gp=GaussianProcess(observed_x,objective)
    other_alpha=gp._solve_targets(feasibility)
    results=[]
    for x in candidate_x:
        cov,sd=gp._prediction_components(x)
        results.append((math.fsum(a*b for a,b in zip(cov,gp.alpha)),sd,
                        math.fsum(a*b for a,b in zip(cov,other_alpha)),sd))
    return results


def expected_improvement(mean, sd, incumbent, exploration=.01):
    improvement = mean - incumbent - exploration
    if sd <= 1e-12:
        return max(0.0, improvement)
    z = improvement / sd
    density = math.exp(-0.5*z*z) / math.sqrt(2*math.pi)
    return max(0.0, improvement * NORMAL.cdf(z) + sd * density)


def probability_positive(mean, sd):
    if sd <= 1e-12:
        return float(mean > 0)
    return NORMAL.cdf(mean/sd)


def best_observed(records):
    eligible = [r for r in records if r["eligible"]]
    return max(eligible, key=lambda r: (r["objective_hj"], -r["threads"])) if eligible else None


def _evaluate(data, profile, scenarios, scenario_seed):
    # Same random draws across every profile; one oracle call for this profile.
    config = dict(data, profiles=[profile])
    report = study(config, scenarios, scenario_seed, data["limits"]["seconds"])["profiles"][0]
    objective = report["completed_efficiency_p05"]
    return {"threads": profile["threads"], "objective_hj": objective if objective is not None else 0.0,
            "eligible": report["scenario_eligible"], "modeled_stop_fraction": report["modeled_stop_fraction"],
            "adverse_status": report["adverse_corner"]["status"]}


def _search(candidates, evaluate, budget, seed, method):
    """Oracle evaluations only at chosen indices; no access to unevaluated outcomes."""
    keys = sorted(candidates)
    x = {t: (t-keys[0])/max(1, keys[-1]-keys[0]) for t in keys}
    rng = random.Random(seed)
    initial = [keys[0]]
    if budget > 1:
        initial.append(keys[-1])
    if budget > 2:
        mid = min((t for t in keys if t not in initial), key=lambda t: (abs(x[t]-.5), t))
        initial.append(mid)
    history = []
    records = []
    for step in range(budget):
        remaining = [t for t in keys if all(r["threads"] != t for r in records)]
        acquisition = None
        if step < len(initial):
            selected = initial[step]
            reason = "shared_initial_design"
        elif method == "random":
            selected = rng.choice(remaining)
            reason = "uniform_random_without_replacement"
        else:
            # Scale objectives using observed data only. Labels +/-1 are an
            # approximate regression surrogate, not calibrated probabilities.
            scale = max(1.0, max(r["objective_hj"] for r in records))
            observed_x = [x[r["threads"]] for r in records]
            predictions=_surrogate_predictions(observed_x,
                [r["objective_hj"]/scale for r in records],
                [1.0 if r["eligible"] else -1.0 for r in records],
                [x[t] for t in remaining])
            incumbent = best_observed(records)
            scores = []
            for t,(mu,sd,fmu,fsd) in zip(remaining,predictions):
                feasibility = probability_positive(fmu, fsd)
                ei = expected_improvement(mu, sd, incumbent["objective_hj"]/scale) if incumbent else None
                # Before any feasible incumbent, use optimistic feasibility
                # search. Otherwise CEI with independent surrogate assumption.
                score = ei * feasibility if incumbent else fmu + fsd
                scores.append((score, sd, -t, t, mu, fsd, feasibility, ei))
            score, sd, _, selected, mu, fsd, probability, ei = max(scores)
            acquisition = {"score": score, "objective_mean_hj": mu*scale,
                           "objective_latent_sd_hj": sd*scale,
                           "feasibility_latent_sd": fsd,
                           "surrogate_feasibility_score": probability, "expected_improvement_scaled": ei}
            reason = "constrained_expected_improvement" if incumbent else "optimistic_feasibility"
        outcome = evaluate(selected)
        records.append(outcome)
        incumbent = best_observed(records)
        history.append({"step": step+1, "reason": reason, "acquisition": acquisition,
                        "observation": outcome,
                        "incumbent_threads": incumbent["threads"] if incumbent else None,
                        "incumbent_hj": incumbent["objective_hj"] if incumbent else None})
    return {"history": history, "evaluations": len(records), "best": best_observed(records)}


def optimize(data, budget=6, scenarios=128, seed=2026, random_repeats=8):
    _, _, _, profiles, _ = parse(data)
    n = len(profiles)
    if n < 3:
        raise ValueError("Se requieren al menos tres perfiles para comparar estrategias.")
    budget = integer(budget, 3, n, "budget")
    scenarios = integer(scenarios, 1, 512, "scenarios")
    seed = integer(seed, 0, 2**32-1, "seed")
    random_repeats = integer(random_repeats, 1, 30, "random_repeats")
    candidates = {p["threads"]: p for p in data["profiles"]}
    # Cache is shared only for computational reuse. Each method counts its own
    # oracle queries, and its search sees only its own observed outcomes.
    cache = {}
    def evaluate(t):
        if t not in cache:
            cache[t] = _evaluate(data, candidates[t], scenarios, seed)
        return dict(cache[t])
    bayes = _search(candidates, evaluate, budget, seed, "bayes")
    random_runs = [_search(candidates, evaluate, budget, (seed+i) % 2**32, "random")
                   for i in range(random_repeats)]
    # Exhaustive reference is computed only AFTER all budgeted decisions.
    exhaustive_records = [evaluate(t) for t in sorted(candidates)]
    optimum = best_observed(exhaustive_records)
    def summarize(run):
        best = run["best"]
        regret = optimum["objective_hj"] - best["objective_hj"] if optimum and best else None
        return dict(run, simple_regret_hj=regret,
                    found_optimum=(best["objective_hj"] == optimum["objective_hj"]) if best and optimum else False)
    bayes = summarize(bayes)
    random_runs = [summarize(r) for r in random_runs]
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return {"schema": 1, "model": VERSION, "source": "synthetic", "input_sha256": digest,
            "seed": seed, "scenarios_per_profile": scenarios, "budget_per_search": budget,
            "candidate_count": n, "bayesian": bayes, "random_runs": random_runs,
            "random_optimum_count": sum(r["found_optimum"] for r in random_runs),
            "exhaustive": {"evaluations": n, "best": optimum, "records": exhaustive_records},
            "unique_simulator_calls_in_comparison": len(cache),
            "hardware_recommendation": None,
            "limitations": "Optimización discreta sintética. Probabilidad GP no calibrada; no garantiza seguridad, superioridad ni ahorro físico. La comparación completa evalúa todos los perfiles."}


def load_optimization(path, budget=6, scenarios=128, seed=2026, random_repeats=8):
    return optimize(read_json(path, 65536), budget, scenarios, seed, random_repeats)
