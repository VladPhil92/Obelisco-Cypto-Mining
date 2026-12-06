"""Offline accounting review of declared energy intervals and period costs.

No price feed, workload attribution, mining, projections, or investment advice.
"""
import hashlib
import re
from decimal import Decimal, localcontext, ROUND_HALF_UP, ROUND_FLOOR, ROUND_CEILING
from . import __version__
from . import measurement_study
from .validation import read_bounded, strict_json

MAX_BYTES=300_000
CENT=Decimal("0.01")
FIELDS={"schema","currency","measurement","tariff_cop_per_kwh",
        "other_costs_cop","gross_receipts_cop"}
MONEY=re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?")

def money(value):
    if not isinstance(value,str) or MONEY.fullmatch(value) is None:
        raise ValueError("Importe requerido como cadena decimal COP no negativa.")
    return Decimal(value)

def triple(data):
    if not isinstance(data,dict) or set(data)!={"low","nominal","high"}:
        raise ValueError("Se requieren límites bajo, nominal y alto.")
    low,nominal,high=(money(data[k]) for k in ("low","nominal","high"))
    if not low<=nominal<=high:
        raise ValueError("Límites monetarios fuera de orden.")
    return low,nominal,high

def render(values):
    """Outward rounding preserves a conservative monetary envelope."""
    rounded=(v.quantize(CENT,rounding=r) for v,r in zip(values,(ROUND_FLOOR,ROUND_HALF_UP,ROUND_CEILING)))
    return {k:format(abs(v) if v.is_zero() else v,"f") for k,v in zip(("low","nominal","high"),rounded)}

def example():
    return {"schema":1,"currency":"COP","measurement":measurement_study.example(),
            "tariff_cop_per_kwh":{"low":"900","nominal":"1000","high":"1100"},
            "other_costs_cop":{"low":"2","nominal":"3","high":"4"},
            "gross_receipts_cop":{"low":"18","nominal":"20","high":"22"}}

def analyze(data):
    if (not isinstance(data,dict) or set(data)!=FIELDS or type(data["schema"]) is not int
            or data["schema"]!=1 or data["currency"]!="COP"):
        raise ValueError("Formato de estudio contable inválido.")
    study=measurement_study.analyze(data["measurement"])
    tariff=triple(data["tariff_cop_per_kwh"])
    other=None if data["other_costs_cop"] is None else triple(data["other_costs_cop"])
    receipts=None if data["gross_receipts_cop"] is None else triple(data["gross_receipts_cop"])
    with localcontext() as ctx:
        # Preserve even subnormal finite float representations when summing.
        ctx.prec=800
        # Recompute from validated input rather than rounded binary-float sums.
        energy=[Decimal(0),Decimal(0),Decimal(0)]
        for row in data["measurement"]["intervals"]:
            nominal=Decimal(str(row["energy_wh"]))
            error=Decimal(str(row["energy_error_wh"]))
            energy[0]+=max(Decimal(0),nominal-error)
            energy[1]+=nominal
            energy[2]+=nominal+error
        electric=tuple(e*t/1000 for e,t in zip(energy,tariff))
        total=None if other is None else tuple(e+o for e,o in zip(electric,other))
        net=None
        if total is not None and receipts is not None:
            net=(receipts[0]-total[2],receipts[1]-total[1],receipts[2]-total[0])
        return {"schema":1,"app_version":__version__,"currency":"COP",
                "source":study["source"],"scope":"covered_intervals_declared_accounting",
                "interval_count":study["interval_count"],
                "covered_seconds":study["covered_seconds"],
                "unobserved_gap_seconds":study["unobserved_gap_seconds"],
                "energy_wh":study["energy_wh"],"energy_bounds_wh":study["energy_bounds_wh"],
                "tariff_cop_per_kwh":render(tariff),
                "electricity_cost_cop":render(electric),
                "other_costs_cop":None if other is None else render(other),
                "total_declared_cost_cop":None if total is None else render(total),
                "gross_declared_receipts_cop":None if receipts is None else render(receipts),
                "net_declared_balance_cop":None if net is None else render(net),
                "accounting_status":"incomplete_declared_costs_or_receipts" if net is None else "arithmetic_only",
                "uncertainty_method":"declared_worst_case_bounds_outward_cent_rounding",
                "calibration_verified":False,"tariff_verified":False,"receipts_verified":False,
                "physical_energy_measured":False,"realized_profit_verified":False,
                "physical_hardware_validated":False,"mining_performed":False,
                "operational_authorization":False,
                "notes":"Only covered intervals, one declared effective tariff; no attribution or gap extrapolation. Other costs and receipts must refer to the same intervals. Unknown is null, not zero. Not a bill, verified profit, forecast or investment recommendation."}

def load(path=None):
    if path is None:
        result=analyze(example())
        result["input_sha256"]=None
        return result
    raw=read_bounded(path,MAX_BYTES)
    result=analyze(strict_json(raw.decode("utf-8")))
    result["input_sha256"]=hashlib.sha256(raw).hexdigest()
    return result
