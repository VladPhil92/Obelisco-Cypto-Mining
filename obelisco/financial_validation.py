"""Offline financial evidence review; never infer production or investment returns."""
import hashlib
from decimal import Decimal, localcontext, ROUND_CEILING
from . import __version__, comparison_review, profitability, cost_study
from .validation import read_bounded, strict_json

MAX_BYTES = 1_600_000
FIELDS = {"schema", "source", "comparison", "payout_cohort"}
KEYS = ("low", "nominal", "high")
MILLION = Decimal(1_000_000)
JOULES_PER_KWH = Decimal(3_600_000)


def template():
    return {"schema":1,"source":"operator_imported","comparison":None,"payout_cohort":None}


def example():
    return {"schema":1,"source":"synthetic","comparison":comparison_review.example(),
            "payout_cohort":profitability.example()}


def decimal(value):
    return Decimal(str(value))


def unpack(value):
    return tuple(decimal(value[k]) for k in KEYS)


def classification(value):
    if value is None:
        return "not_available"
    low,_,high = unpack(value)
    if low>0:
        return "positive_declared_range"
    if high<0:
        return "negative_declared_range"
    if low==high==0:
        return "zero_at_reported_precision"
    return "range_includes_zero"


def comparison_costs(data):
    result=comparison_review.analyze(data)
    output={"review_status":result["review_status"],"complete_pairs":result["complete_pairs"],
            "blockers":result["blockers"],"evidence_blockers":result["evidence_blockers"],
            "target_failures":result["target_failures"],"arms":None,"cost_reduction_pct":None}
    if result["statistics"] is None:
        return output
    p=data["protocol"]
    e,h=decimal(p["relative_energy_error"]),decimal(p["relative_count_error"])
    tariff=decimal(p["tariff_cop_kwh"])
    arms={}
    unit={}
    one=Decimal(1)
    for arm in comparison_review.ARMS:
        records=[r for block in data["pairs"] for r in block["observations"] if r["arm"]==arm]
        joules=sum(decimal(r["wall_joules"]) for r in records)
        hashes=sum(r["hashes"] for r in records)
        energy=(joules*(one-e),joules,joules*(one+e))
        counts=(decimal(hashes)*(one-h),decimal(hashes),decimal(hashes)*(one+h))
        electric=tuple(v*tariff/JOULES_PER_KWH for v in energy)
        per_million=tuple(electric[i]*MILLION/counts[2-i] for i in range(3))
        unit[arm]=per_million
        arms[arm]={"declared_hashes":hashes,"declared_wall_joules":format(joules,"f"),
                   "electricity_cost_cop":cost_study.render(electric),
                   "electricity_cop_per_million_hashes":cost_study.render(per_million)}
    a,b=unit["baseline"],unit["candidate"]
    output["arms"]=arms
    if a[0]>0:
        reduction=tuple((one-b[2-i]/a[i])*100 for i in range(3))
        output["cost_reduction_pct"]=cost_study.render(reduction)
    return output


def ceil_xmr(value):
    return format(value.quantize(Decimal("0.000000000001"),rounding=ROUND_CEILING),"f")


def cohort_costs(data):
    r=profitability.analyze(data)
    blockers=list(r["comparison_blockers"])
    total=r["declared_total_cost_cop"]
    marked=r["declared_marked_cohort_surplus_cop"]
    conversion=r["declared_conversion_accounting_surplus_cop"]
    output={"period":r["period"],"eligible_cohort_xmr":r["eligible_cohort_xmr"],
            "declared_total_cost_cop":total,"comparison_blockers":blockers,
            "declared_marked_surplus_cop":marked,"marked_status":classification(marked),
            "declared_conversion_cash_surplus_cop":r["declared_conversion_cash_surplus_cop"],
            "declared_conversion_accounting_surplus_cop":conversion,
            "conversion_status":classification(conversion),
            "break_even_price_cop_per_xmr":None,"break_even_payout_xmr_at_declared_quote":None,
            "break_even_blockers":list(blockers)}
    if blockers or total is None or r["eligible_cohort_xmr"] is None:
        return output
    expense=unpack(total)
    quantity=decimal(r["eligible_cohort_xmr"])
    if quantity>0:
        output["break_even_price_cop_per_xmr"]=cost_study.render(tuple(v/quantity for v in expense))
    else:
        output["break_even_blockers"].append("zero_eligible_payout_for_price_threshold")
    if r["valuation"] is not None:
        rate=unpack(r["valuation"]["cop_per_xmr"])
        # Round each required payout upward to the next atomic unit.
        needed=tuple(expense[i]/rate[2-i] for i in range(3))
        output["break_even_payout_xmr_at_declared_quote"]={k:ceil_xmr(v) for k,v in zip(KEYS,needed)}
    else:
        output["break_even_blockers"].append("declared_quote_missing_for_payout_threshold")
    return output


def analyze(data):
    if (not isinstance(data,dict) or set(data)!=FIELDS or type(data["schema"]) is not int
            or data["schema"]!=1 or data["source"] not in ("synthetic","operator_imported")):
        raise ValueError("Expediente financiero de validación inválido.")
    source=data["source"]
    for key in ("comparison","payout_cohort"):
        section=data[key]
        if section is not None and (not isinstance(section,dict) or section.get("source")!=source):
            raise ValueError("Origen de estudio incompatible.")
    with localcontext() as ctx:
        ctx.prec=800
        comparison=None if data["comparison"] is None else comparison_costs(data["comparison"])
        cohort=None if data["payout_cohort"] is None else cohort_costs(data["payout_cohort"])
    return {"schema":1,"app_version":__version__,"source":source,"currency":"COP",
            "scope":"separate_experimental_and_payout_cohort_financial_review",
            "experiment_electricity":comparison,"payout_cohort_accounting":cohort,
            "production_attribution_verified":False,"cross_study_profit_calculated":False,
            "wallet_balance_xmr":None,"verified_profit_cop":None,"realized_profit_verified":False,
            "physical_energy_measured":False,"independent_review_completed":False,
            "mining_performed":False,"funds_moved":False,"operational_authorization":False,
            "limitations":"Independent studies; never join payout dates with experimental hashes. "
                          "Unit cost includes only covered-window electricity. "
                          "Break-even thresholds are retrospective conditional arithmetic using declared costs, "
                          "eligible cohort and quote, not expected mining yield or realized profit. "
                          "No extrapolation, current quote, forecast, trading or investment recommendation."}


def load(path=None):
    if path is None:
        result=analyze(example())
        result["input_sha256"]=None
        return result
    raw=read_bounded(path,MAX_BYTES)
    try:
        result=analyze(strict_json(raw.decode("utf-8")))
    except (ValueError,TypeError,KeyError,OverflowError,UnicodeError,RecursionError):
        raise ValueError("Expediente financiero inválido o incompatible.") from None
    result["input_sha256"]=hashlib.sha256(raw).hexdigest()
    return result
