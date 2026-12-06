"""Cross-chain offline economics and uncertainty scenarios.

Single-device mutually exclusive choices, common fiat/energy basis.
No live prices, execution, automatic switching or investment recommendation.
"""
import hashlib
import json
import math
from .validation import read_json
from .algorithms import lookup, compatibility
from .twin import number, exact_keys

def evaluate(data):
    exact_keys(data, ("schema", "source", "currency", "hours_per_day", "days",
                      "tariff_cop_kwh", "scenarios", "candidates"), "portfolio")
    if type(data["schema"]) is not int or data["schema"] != 1 or data["source"] not in ("synthetic", "measured_inputs") or data["currency"] != "COP":
        raise ValueError("Esquema, moneda u origen inválido.")
    hours = number(data["hours_per_day"], .01, 24, "hours_per_day")
    days = number(data["days"], 1, 366, "days")
    tariff = number(data["tariff_cop_kwh"], 0, 100000, "tariff")
    scenarios = data["scenarios"]
    if not isinstance(scenarios, list) or not 1 <= len(scenarios) <= 32:
        raise ValueError("Se requieren 1 a 32 escenarios.")
    names = set()
    normalized = []
    for s in scenarios:
        exact_keys(s, ("id", "price_factor", "network_factor", "tariff_factor"), "scenario")
        name = s["id"]
        if not isinstance(name, str) or not 1 <= len(name) <= 64 or name in names:
            raise ValueError("ID de escenario inválido o duplicado.")
        names.add(name)
        normalized.append({"id": name, **{k: number(s[k], .01, 100, k)
                           for k in ("price_factor", "network_factor", "tariff_factor")}})
    if "base" not in names or not any(s["id"] == "base" and all(s[k] == 1 for k in ("price_factor", "network_factor", "tariff_factor")) for s in normalized):
        raise ValueError("Se requiere escenario base con factores unitarios.")
    candidates = data["candidates"]
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= 64:
        raise ValueError("Se requieren 1 a 64 candidatos.")
    reports, ids = [], set()
    for c in candidates:
        exact_keys(c, ("id", "algorithm", "coin", "device", "memory_gib", "os", "architecture",
                       "gpu_required_gib", "hashrate_hs", "network_hashrate_hs", "block_seconds",
                       "reward_coin", "price_cop", "wall_watts", "fee_fraction", "accepted_fraction",
                       "availability_fraction", "other_cost_cop"), "candidate")
        cid = c["id"]
        if not isinstance(cid, str) or not 1 <= len(cid) <= 64 or cid in ids:
            raise ValueError("ID de candidato inválido o duplicado.")
        ids.add(cid)
        spec = lookup(c["algorithm"])
        if c["coin"] != spec.coin:
            raise ValueError("Criptomoneda no corresponde al algoritmo.")
        comp = compatibility(spec.id, c["device"], c["memory_gib"], c["os"],
                             c["architecture"], c["gpu_required_gib"])
        rate = number(c["hashrate_hs"], 1e-9, 1e20, "hashrate")
        network = number(c["network_hashrate_hs"], 1e-9, 1e24, "network")
        if rate >= network:
            raise ValueError("Hashrate local debe ser inferior al de red.")
        interval = number(c["block_seconds"], .01, 86400, "block_seconds")
        reward = number(c["reward_coin"], 0, 1e12, "reward")
        price = number(c["price_cop"], 0, 1e15, "price")
        watts = number(c["wall_watts"], .01, 100000, "wall_watts")
        fee = number(c["fee_fraction"], 0, 1, "fee_fraction")
        accepted = number(c["accepted_fraction"], 0, 1, "accepted_fraction")
        availability = number(c["availability_fraction"], 0, 1, "availability")
        other = number(c["other_cost_cop"], 0, 1e15, "other_cost")
        active_hours = hours*days*availability
        kwh = watts*active_hours/1000
        results = []
        for s in normalized:
            scenario_network = network*s["network_factor"]
            if rate >= scenario_network:
                raise ValueError("Escenario de red incompatible con cuota de hash.")
            coins = rate/scenario_network * active_hours*3600/interval * reward * accepted * (1-fee)
            revenue = coins*price*s["price_factor"]
            electricity = kwh*tariff*s["tariff_factor"]
            net = revenue-electricity-other
            outcome = {"id": s["id"], "expected_coin_after_fees": coins,
                            "revenue_cop": revenue, "electricity_cop": electricity,
                            "net_after_declared_costs_cop": net,
                            "net_cop_per_kwh": net/kwh if kwh else None,
                            "break_even_tariff_cop_kwh": (revenue-other)/kwh if kwh else None}
            if any(isinstance(v, float) and not math.isfinite(v) for v in outcome.values()):
                raise ValueError("Métrica económica fuera de rango.")
            results.append(outcome)
        base = next(r for r in results if r["id"] == "base")
        worst = min(r["net_after_declared_costs_cop"] for r in results)
        reports.append({"id": cid, "algorithm": spec.id, "coin": spec.coin,
                        "compatibility": comp, "active_hours": active_hours,
                        "wall_kwh": kwh, "within_algorithm_hashes_per_joule": rate/watts,
                        "base": base, "scenarios": results,
                        "worst_scenario_net_cop": worst,
                        "positive_all_scenarios": worst > 0})
    eligible = sorted((r for r in reports if r["compatibility"]["status"] == "candidate"
                       and r["positive_all_scenarios"] and r["active_hours"] > 0),
                      key=lambda r: (-r["worst_scenario_net_cop"], r["id"]))
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return {"schema": 1, "source": data["source"], "input_sha256": digest, "currency": "COP",
            "days": days, "hours_per_day": hours, "tariff_cop_kwh": tariff,
            "reports": reports, "screened_positive_ids": [r["id"] for r in eligible],
            "scenario_preference_id": eligible[0]["id"] if eligible else None,
            "hardware_recommendation": None, "operational_authorization": False,
            "limitations": "Comparación hipotética de alternativas mutuamente excluyentes; no sumar equipos. Hashes de algoritmos distintos no son comparables. Precios, red, recompensa y datos declarados no verificados. Sin ingresos garantizados ni selección operativa."}

def load_portfolio(path):
    return evaluate(read_json(path, 262144))
