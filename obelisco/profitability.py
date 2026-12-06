"""Declared payout-cohort economics, not verified production profit or trading."""
import hashlib
import re
from decimal import Decimal, localcontext
from . import __version__
from . import cost_study as costs
from . import payment_verification as payments
from .pool_import import atomic, stamp_from_epoch
from .rewards import timestamp, xmr, ATOMIC_PER_XMR
from .validation import read_bounded, strict_json

MAX_BYTES = 1_200_000
FIELDS = {"schema", "source", "period", "payment_evidence", "measurement",
          "tariff_cop_per_kwh", "expenses", "valuation", "conversions",
          "capital_basis_cop", "coverage_declarations"}
EXPENSES = {"other_operating_cop", "depreciation_cop", "taxes_cop"}
DECLARATIONS = {"payout_scope_complete", "dedicated_hardware", "cost_scope_complete"}


def fields(data, expected):
    if not isinstance(data, dict) or set(data) != expected:
        raise ValueError("Campos de estudio de rentabilidad inválidos.")


def example():
    evidence = payments.example()
    # One contiguous 10-minute synthetic interval containing the synthetic payout.
    measurement = costs.example()["measurement"]
    measurement["intervals"] = measurement["intervals"][:1]
    measurement["intervals"][0]["started_at_utc"] = "2026-01-01T00:00:00Z"
    measurement["intervals"][0]["ended_at_utc"] = "2026-01-01T00:10:00Z"
    return {"schema": 1, "source": "synthetic",
            "period": {"started_at_utc": "2026-01-01T00:00:00Z", "ended_at_utc": "2026-01-01T00:10:00Z"},
            "payment_evidence": evidence, "measurement": measurement,
            "tariff_cop_per_kwh": {"low":"900", "nominal":"1000", "high":"1100"},
            "expenses": {"other_operating_cop":{"low":"2","nominal":"3","high":"4"},
                         "depreciation_cop":{"low":"1","nominal":"2","high":"3"},
                         "taxes_cop":{"low":"0","nominal":"0","high":"0"}},
            "valuation": {"as_of_utc":"2026-01-01T00:10:00Z", "source_label":"synthetic quote",
                          "cop_per_xmr":{"low":"900000","nominal":"1000000","high":"1100000"}},
            "conversions": None, "capital_basis_cop":"100000",
            "coverage_declarations": {"payout_scope_complete":True, "dedicated_hardware":True,
                                      "cost_scope_complete":True}}


def plus(*items):
    if any(item is None for item in items):
        return None
    return tuple(sum(item[i] for item in items) for i in range(3))


def subtract(receipts, expense):
    if receipts is None or expense is None:
        return None
    return tuple(receipts[i] - expense[2-i] for i in range(3))


def display(item):
    return None if item is None else costs.render(item)


def optional_triple(value):
    return None if value is None else costs.triple(value)


def analyze(data):
    fields(data, FIELDS)
    if (type(data["schema"]) is not int or data["schema"] != 1
            or data["source"] not in ("synthetic", "operator_imported")):
        raise ValueError("Esquema u origen inválidos.")
    period = data["period"]
    fields(period, {"started_at_utc", "ended_at_utc"})
    start, end = (timestamp(period[k]) for k in ("started_at_utc", "ended_at_utc"))
    if start >= end:
        raise ValueError("Período inválido.")
    declarations = data["coverage_declarations"]
    fields(declarations, DECLARATIONS)
    if any(type(v) is not bool for v in declarations.values()):
        raise ValueError("Declaraciones de alcance deben ser booleanas.")
    evidence = data["payment_evidence"]
    if not isinstance(evidence, dict) or evidence.get("source") != data["source"]:
        raise ValueError("Origen de evidencia incompatible.")
    payment = payments.analyze(evidence)
    if payment["pool_observed_utc"] < end:
        raise ValueError("Captura del pool anterior al cierre del período.")
    measurement = data["measurement"]
    expected_source = "synthetic" if data["source"] == "synthetic" else "operator_declared_external_meter"
    if not isinstance(measurement, dict) or measurement.get("source") != expected_source:
        raise ValueError("Origen de medición incompatible.")
    electric_report = costs.analyze({"schema":1, "currency":"COP", "measurement":measurement,
                                      "tariff_cop_per_kwh":data["tariff_cop_per_kwh"],
                                      "other_costs_cop":None, "gross_receipts_cop":None})
    intervals = measurement["intervals"]
    if any(row["started_at_utc"] < start or row["ended_at_utc"] > end for row in intervals):
        raise ValueError("Intervalo energético fuera del período.")
    contiguous = (intervals[0]["started_at_utc"] == start and intervals[-1]["ended_at_utc"] == end
                  and electric_report["unobserved_gap_seconds"] == 0)
    # Pool-reported payout date is not mining generation time or wallet receipt time.
    pool = evidence["pool_capture"]
    rows = pool["payments"]
    dated = [(stamp_from_epoch(row["ts"]), row["txnHash"], atomic(row["amount"])) for row in rows]
    ordered = all(a[0] >= b[0] for a, b in zip(dated, dated[1:]))
    count = pool["stats"]["txnCount"]
    complete_page = (type(count) is int and count == len(dated)
                     and atomic(pool["stats"]["amtPaid"]) == sum(row[2] for row in dated))
    older_boundary = len(dated) == 15 and ordered and dated[-1][0] < start
    page_covers_period = payment["pool_snapshot_consistency_check"] and ordered and (complete_page or older_boundary)
    eligible_ids = {r["txid"] for r in payment["comparisons"] if r["status"] == "wallet_observed_eligible"}
    cohort = {txid:(stamp, value) for stamp, txid, value in dated if start <= stamp < end}
    eligible = {txid:record for txid, record in cohort.items() if txid in eligible_ids}
    eligible_atomic = sum(record[1] for record in eligible.values())
    cohort_atomic = sum(record[1] for record in cohort.values())
    blockers = []
    if not contiguous:
        blockers.append("energy_period_not_fully_covered")
    if not page_covers_period:
        blockers.append("pool_page_coverage_not_supported")
    if len(eligible) != len(cohort):
        blockers.append("unresolved_cohort_payments")
    for key in sorted(DECLARATIONS):
        if not declarations[key]:
            blockers.append("declaration_missing_"+key)

    expenses = data["expenses"]
    fields(expenses, EXPENSES)
    quote = data["valuation"]
    capital = None if data["capital_basis_cop"] is None else costs.money(data["capital_basis_cop"])
    if capital is not None and capital <= 0:
        raise ValueError("Base de capital debe ser positiva.")
    with localcontext() as ctx:
        ctx.prec = 100
        electric = tuple(Decimal(electric_report["electricity_cost_cop"][k]) for k in ("low","nominal","high"))
        operating = optional_triple(expenses["other_operating_cop"])
        depreciation = optional_triple(expenses["depreciation_cop"])
        taxes = optional_triple(expenses["taxes_cop"])
        cash_costs = plus(electric, operating, taxes)
        all_costs = plus(cash_costs, depreciation)
        if all_costs is None:
            blockers.append("unknown_expenses")
        valued = None
        quote_report = None
        if quote is not None:
            fields(quote, {"as_of_utc", "source_label", "cop_per_xmr"})
            if timestamp(quote["as_of_utc"]) != end:
                raise ValueError("La valoración debe corresponder al cierre declarado.")
            label = quote["source_label"]
            if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,79}", label):
                raise ValueError("Fuente de precio inválida.")
            rate = costs.triple(quote["cop_per_xmr"])
            if rate[0] <= 0:
                raise ValueError("Precio declarado debe ser positivo.")
            valued = tuple(Decimal(eligible_atomic)*v/ATOMIC_PER_XMR for v in rate)
            quote_report = {"as_of_utc":end, "source_label":label, "cop_per_xmr":display(rate)}
        # Net COP proceeds per entire eligible payout, no partial-lot allocation or fee double-count.
        conversions = data["conversions"]
        conversion_total = None
        conversion_count = None
        if conversions is not None:
            if not isinstance(conversions, list) or len(conversions) > 15:
                raise ValueError("Máximo 15 conversiones completas declaradas.")
            seen = set()
            total = Decimal(0)
            for row in conversions:
                fields(row, {"txid", "converted_atomic", "converted_at_utc", "net_proceeds_cop"})
                txid = row["txid"]
                if not isinstance(txid, str) or txid not in eligible or txid in seen:
                    raise ValueError("Conversión sin pago elegible o TXID duplicado.")
                stamp, value = eligible[txid]
                when = timestamp(row["converted_at_utc"])
                if not stamp <= when < end or atomic(row["converted_atomic"]) != value:
                    raise ValueError("Conversión debe abarcar el pago íntegro dentro del período.")
                total += costs.money(row["net_proceeds_cop"])
                seen.add(txid)
            conversion_count = len(seen)
            if seen == set(eligible):
                conversion_total = (total, total, total)
        comparable = not blockers
        mark_surplus = subtract(valued, all_costs) if comparable else None
        cash_surplus = subtract(conversion_total, cash_costs) if comparable else None
        accounting_surplus = subtract(conversion_total, all_costs) if comparable else None
        period_return = None
        if accounting_surplus is not None and capital is not None:
            period_return = tuple(v*100/capital for v in accounting_surplus)
        return {"schema":1, "app_version":__version__, "source":data["source"],
                "currency":"COP", "period":period, "wallet_scope":payment["wallet_scope"],
                "wallet_fingerprint":payment["wallet_fingerprint"], "pool_payout_cohort_count":len(cohort),
                "eligible_cohort_count":len(eligible), "pool_cohort_xmr":xmr(cohort_atomic),
                "eligible_cohort_xmr":xmr(eligible_atomic) if payment["pool_snapshot_consistency_check"] else None,
                "pool_page_coverage_supported":page_covers_period,
                "energy_period_nominally_contiguous":contiguous, "energy_wh":electric_report["energy_wh"],
                "covered_seconds":electric_report["covered_seconds"],
                "electricity_cost_cop":display(electric), "other_operating_cop":display(operating),
                "depreciation_cop":display(depreciation), "taxes_cop":display(taxes),
                "declared_total_cost_cop":display(all_costs) if contiguous else None,
                "valuation":quote_report,
                "eligible_cohort_marked_value_cop":display(valued) if payment["pool_snapshot_consistency_check"] else None,
                "declared_marked_cohort_surplus_cop":display(mark_surplus),
                "declared_conversion_count":conversion_count,
                "declared_complete_eligible_conversion_proceeds_cop":display(conversion_total) if payment["pool_snapshot_consistency_check"] else None,
                "declared_conversion_cash_surplus_cop":display(cash_surplus),
                "declared_conversion_accounting_surplus_cop":display(accounting_surplus),
                "declared_period_return_on_capital_pct":display(period_return),
                "capital_basis_cop":None if capital is None else format(capital,"f"),
                "comparison_blockers":blockers, "coverage_declarations":declarations,
                "wallet_balance_xmr":None, "verified_profit_cop":None,
                "verified_on_chain":False, "physical_energy_measured":False,
                "conversion_verified":False, "production_attribution_verified":False,
                "realized_profit_verified":False, "operational_authorization":False,
                "limitations":"Retrospective pool payout cohort, not mining production or whole-account cashflow. "
                              "Payout dates do not identify when XMR was mined or received. "
                              "Coverage, quotes, conversions, expenses and meter are declared, not verified. "
                              "No gap extrapolation, pending rewards, annualization, forecast, orders or transfers."}


def load(path=None):
    if path is None:
        return analyze(example())
    raw = read_bounded(path, MAX_BYTES)
    result = analyze(strict_json(raw.decode("utf-8")))
    result["input_sha256"] = hashlib.sha256(raw).hexdigest()
    return result
