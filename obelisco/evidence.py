"""Offline paired evidence review; no physical test or execution is performed."""
import math
import re
import statistics
from .twin import exact_keys, integer, number
from .validation import read_json

def median_interval(values):
    """Exact distribution-free order-statistic interval, at least 95% nominal."""
    ordered=sorted(values)
    n=len(ordered)
    k=0
    for i in range(1,(n+1)//2+1):
        tail=sum(math.comb(n,j) for j in range(i))
        if 40*tail <= 2**n:
            k=i
        else:
            break
    if k==0:
        return None
    return {"lower":ordered[k-1],"upper":ordered[n-k],
            "nominal_coverage":1-2*sum(math.comb(n,j) for j in range(k))/2**n}

def observation(raw):
    exact_keys(raw,("status","seconds","hashes","wall_joules","peak_temp_c"),"observation")
    if raw["status"] not in ("ok","failed","safety_stop"):
        raise ValueError("Estado de ensayo inválido.")
    if raw["status"]!="ok":
        if any(raw[k] is not None for k in ("seconds","hashes","wall_joules","peak_temp_c")):
            raise ValueError("Ensayo interrumpido: métricas no comparables deben ser nulas.")
        return None
    seconds=number(raw["seconds"],1,86400,"seconds")
    hashes=integer(raw["hashes"],1,10**15,"hashes")
    joules=number(raw["wall_joules"],1,1e10,"wall_joules")
    temp=number(raw["peak_temp_c"],-10,125,"peak_temp_c")
    return {"seconds":seconds,"hashes":hashes,"wall_joules":joules,"peak_temp_c":temp,
            "efficiency_hj":hashes/joules,"rate_hs":hashes/seconds,"average_watts":joules/seconds}

def evaluate(data):
    exact_keys(data,("schema","source","study_id","protocol","pairs"),"evidence")
    if type(data["schema"]) is not int or data["schema"]!=1 or data["source"] not in ("synthetic","operator_imported"):
        raise ValueError("Esquema u origen inválido.")
    if not isinstance(data["study_id"],str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",data["study_id"]):
        raise ValueError("Identificador de estudio inválido.")
    p=data["protocol"]
    exact_keys(p,("planned_pairs","window_seconds","tariff_cop_kwh","relative_energy_error",
                  "relative_count_error","protocol_sha256"),"protocol")
    n=integer(p["planned_pairs"],12,60,"planned_pairs")
    window=number(p["window_seconds"],1,86400,"window_seconds")
    tariff=number(p["tariff_cop_kwh"],0,100000,"tariff")
    e=number(p["relative_energy_error"],0,.25,"relative_energy_error")
    h=number(p["relative_count_error"],0,.25,"relative_count_error")
    if not isinstance(p["protocol_sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",p["protocol_sha256"]):
        raise ValueError("Huella de protocolo inválida.")
    pairs=data["pairs"]
    if not isinstance(pairs,list) or len(pairs)>n:
        raise ValueError("Número de pares inválido.")
    seen=set()
    rows=[]
    blockers=[]
    totals={"baseline":{"wall_joules":0.,"hashes":0},"candidate":{"wall_joules":0.,"hashes":0}}
    for pair in pairs:
        exact_keys(pair,("block","baseline","candidate"),"pair")
        block=integer(pair["block"],1,n,"block")
        if block in seen:
            raise ValueError("Bloque duplicado.")
        seen.add(block)
        a,b=observation(pair["baseline"]),observation(pair["candidate"])
        if a is None or b is None:
            blockers.append({"block":block,"reason":"interrupted_or_failed"})
            continue
        if any(abs(q["seconds"]/window-1)>.05 for q in (a,b)) or abs(b["seconds"]/a["seconds"]-1)>.05:
            blockers.append({"block":block,"reason":"unmatched_windows"})
            continue
        ratio=b["efficiency_hj"]/a["efficiency_hj"]
        # Worst-case independent bounds for declared relative measurement errors.
        lo=ratio*(1-h)*(1-e)/((1+h)*(1+e))
        hi=ratio*(1+h)*(1+e)/((1-h)*(1-e))
        rows.append({"block":block,"gain_pct":100*(ratio-1),"bounded_lower_gain_pct":100*(lo-1),
                     "bounded_upper_gain_pct":100*(hi-1)})
        for name,q in (("baseline",a),("candidate",b)):
            totals[name]["wall_joules"]+=q["wall_joules"]
            totals[name]["hashes"]+=q["hashes"]
    missing=sorted(set(range(1,n+1))-seen)
    blockers.extend({"block":i,"reason":"missing_pair"} for i in missing)
    complete=not blockers and len(rows)==n
    result=None
    costs=None
    if complete:
        gains=[r["gain_pct"] for r in rows]
        # Separate interval for nominal gains; conservative envelope from endpoint intervals.
        lower=median_interval([r["bounded_lower_gain_pct"] for r in rows])
        upper=median_interval([r["bounded_upper_gain_pct"] for r in rows])
        wins=sum(r["bounded_lower_gain_pct"]>0 for r in rows)
        result={"median_gain_pct":statistics.median(gains),"median_interval":median_interval(gains),
                "measurement_error_envelope_pct":[lower["lower"],upper["upper"]],
                "strict_positive_pairs":wins,
                "one_sided_sign_p":sum(math.comb(n,j) for j in range(wins,n+1))/2**n}
        costs={}
        for name,q in totals.items():
            kwh=q["wall_joules"]/3.6e6
            costs[name]={"declared_wall_kwh":kwh,"declared_electricity_cop":kwh*tariff,
                         "declared_hashes":q["hashes"]}
    return {"schema":1,"source":data["source"],"study_id":data["study_id"],
            "protocol_sha256_declared":p["protocol_sha256"],"protocol_verified":False,
            "planned_pairs":n,"comparable_pairs":len(rows),"blockers":sorted(blockers,key=lambda q:q["block"]),
            "pairs":sorted(rows,key=lambda q:q["block"]),"complete_declared_dataset":complete,
            "statistics":result,"electricity_costs":costs,"physical_hardware_validated":False,
            "independent_review_completed":False,"realized_profit_cop":None,
            "hardware_recommendation":None,"operational_authorization":False,
            "limitations":"Datos declarados sin verificación física. Intervalo nominal de mediana y prueba de signos requieren pares independientes y representativos; no corrigen selección posterior ni dependencia. Envolvente usa errores relativos declarados, no calibración verificada. Costos de ventanas observadas, no ganancia ni proyección. No autoriza minería."}

def load_evidence(path):
    return evaluate(read_json(path,262144))
