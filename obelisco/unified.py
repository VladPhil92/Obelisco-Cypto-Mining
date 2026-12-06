"""Integrated synthetic advisory study. No execution or network access."""
import hashlib
import json
import math
from .validation import read_json
from .twin import parse, study, number, integer, exact_keys
from .predictive import evaluate as predict
from .bayes import optimize
from .portfolio import evaluate as economics
from .algorithms import compatibility

def evaluate(data):
    exact_keys(data, ("schema","source","hardware","twin","predictive","economics","policy"), "unified")
    if type(data["schema"]) is not int or data["schema"] != 1 or data["source"] != "synthetic":
        raise ValueError("Solo estudios sintéticos.")
    h=data["hardware"]
    exact_keys(h, ("logical_cpus","memory_gib","os","architecture"), "hardware")
    cap=max(1,integer(h["logical_cpus"],1,256,"logical_cpus")//2)
    comp=compatibility("randomx","cpu",h["memory_gib"],h["os"],h["architecture"])
    twin=data["twin"]
    _,limits,tariff,profiles,sensitivity=parse(twin)
    if not 10<=limits.seconds<=1800:
        raise ValueError("Duración fuera del horizonte local.")
    p=data["policy"]
    exact_keys(p, ("scenarios","seed","budget","min_hashrate","weights"), "policy")
    n=integer(p["scenarios"],8,512,"scenarios")
    seed=integer(p["seed"],0,2**32-1,"seed")
    budget=integer(p["budget"],3,32,"budget")
    min_rate=number(p["min_hashrate"],1,1e9,"min_hashrate")
    exact_keys(p["weights"],("efficiency","margin","headroom"),"weights")
    w={k:number(v,0,1,k) for k,v in p["weights"].items()}
    if not math.isclose(sum(w.values()),1,rel_tol=0,abs_tol=1e-9):
        raise ValueError("Los pesos deben sumar uno.")
    e=data["economics"]
    fields=("network_hashrate_hs","block_seconds","reward_coin","price_cop","fee_fraction",
            "accepted_fraction","availability_fraction","other_cost_cop")
    exact_keys(e, fields+("sessions_per_day","days","scenarios"),"economics")
    hours=integer(e["sessions_per_day"],1,8640,"sessions_per_day")*limits.seconds/3600
    if not .01<=hours<=24:
        raise ValueError("Horas diarias fuera de rango.")
    if not isinstance(data["predictive"],dict) or data["predictive"].get("source")!="synthetic":
        raise ValueError("Procedencia incompatible.")
    pred=predict(data["predictive"],max_temp=limits.max_temp_c,tariff=tariff)
    band=pred["calibration"]["band_halfwidth_c"]
    ceiling=limits.max_temp_c-band if band is not None else None
    blockers=[]
    if comp["status"]!="candidate":
        blockers.append("hardware_screening_failed")
    if not pred["passes_exploratory_checks"] or band is None:
        blockers.append("predictive_validation_failed")
    if ceiling is None or ceiling<40:
        blockers.append("insufficient_thermal_reserve")
    fit=pred["fit"]
    if not 1<=fit["capacitance_j_per_k"]<=20000:
        blockers.append("calibration_outside_twin_domain")
    screened=[q for q in twin["profiles"] if q["threads"]<=cap]
    if not screened:
        blockers.append("no_screened_profiles")
    thermal=bayes=None
    if not blockers:
        calibrated=dict(twin,profiles=screened,
                        environment=dict(twin["environment"],resistance_k_per_w=fit["resistance_k_per_w"],
                                         capacitance_j_per_k=fit["capacitance_j_per_k"]),
                        limits=dict(twin["limits"],max_temp_c=ceiling))
        thermal=study(calibrated,n,seed,limits.seconds)
        if len(screened)>=3:
            b=optimize(calibrated,min(budget,len(screened)),n,seed,4)
            bayes={"best":b["bayesian"]["best"],"regret_hj":b["bayesian"]["simple_regret_hj"],
                   "budget":b["budget_per_search"],"input_sha256":b["input_sha256"]}
    candidates=[]
    for q in profiles:
        c={"id":str(q.threads),"algorithm":"randomx","coin":"XMR","device":"cpu",
           "memory_gib":h["memory_gib"],"os":h["os"],"architecture":h["architecture"],
           "gpu_required_gib":None,
           "hashrate_hs":q.hashrate_hs*(1-sensitivity["hashrate_fraction"]),
           "wall_watts":q.wall_watts*(1+sensitivity["wall_power_fraction"])}
        c.update({k:e[k] for k in fields})
        candidates.append(c)
    financial=economics({"schema":1,"source":"synthetic","currency":"COP","hours_per_day":hours,
                         "days":e["days"],"tariff_cop_kwh":tariff,"scenarios":e["scenarios"],"candidates":candidates})
    therm={q["threads"]:q for q in thermal["profiles"]} if thermal else {}
    money={int(q["id"]):q for q in financial["reports"]}
    rows=[]
    for q in profiles:
        t=therm.get(q.threads)
        m=money[q.threads]
        reasons=list(blockers)
        if q.threads>cap:
            reasons.append("thread_policy_exceeded")
        if t is None or not t["scenario_eligible"]:
            reasons.append("thermal_scenario_failed")
        if t is None or t["completed_hashrate_p05"] is None or t["completed_hashrate_p05"]<min_rate:
            reasons.append("throughput_below_floor")
        if not m["positive_all_scenarios"] or m["active_hours"]<=0:
            reasons.append("nonpositive_or_inactive_economics")
        reserve=None
        if t and t["scenario_eligible"]:
            peak=max(t["nominal"]["peak_temp_c"],t["adverse_corner"]["peak_temp_c"],t["peak_temp_p95_c"])
            reserve=max(0.,min(1.,(ceiling-peak)/ceiling,
                (limits.max_wall_watts-q.wall_watts*(1+sensitivity["wall_power_fraction"]))/limits.max_wall_watts))
        rows.append({"threads":q.threads,"eligible":not reasons,"reasons":reasons,
                     "efficiency_p05_hj":t["completed_efficiency_p05"] if t else None,
                     "worst_declared_net_cop":m["worst_scenario_net_cop"],"headroom":reserve,"score":None})
    eligible=[r for r in rows if r["eligible"]]
    if eligible:
        efficiency=max(r["efficiency_p05_hj"] for r in eligible)
        margin=max(r["worst_declared_net_cop"] for r in eligible)
        for r in eligible:
            r["score"]=w["efficiency"]*r["efficiency_p05_hj"]/efficiency+w["margin"]*r["worst_declared_net_cop"]/margin+w["headroom"]*r["headroom"]
    chosen=max(eligible,key=lambda r:(r["score"],-r["threads"])) if eligible else None
    return {"schema":1,"source":"synthetic","model":"unified-v1",
            "input_sha256":hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest(),
            "hardware_screening":comp,"max_threads":cap,"blockers":blockers,
            "predictive":{"fit":fit,"band_c":band,"passes":pred["passes_exploratory_checks"],"test_metrics":pred["test_metrics"],"input_sha256":pred["input_sha256"]},
            "effective_temp_limit_c":ceiling,"thermal_input_sha256":thermal["input_sha256"] if thermal else None,
            "economic_input_sha256":financial["input_sha256"],"bayesian_efficiency_comparison":bayes,
            "weights":w,"profiles":rows,"modeled_preference_threads":chosen["threads"] if chosen else None,
            "decision":"synthetic_candidate" if chosen else "no_candidate",
            "hardware_recommendation":None,"operational_authorization":False,
            "limitations":"Simulación de un ámbito hipotético. Reserva térmica heurística. Sesiones repetidas excluyen enfriamiento, consumo inactivo y costos no declarados. Bayes optimiza H/J, no la puntuación conjunta. No demuestra seguridad ni ganancias reales."}

def load_unified(path):
    return evaluate(read_json(path,1500000))
