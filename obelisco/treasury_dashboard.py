"""Offline dashboard: recompute from one bounded dossier, not imported result flags."""
import hashlib
import json
from . import __version__
from . import treasury, pool_import, payment_verification, profitability, exchange_gateway
from .validation import read_bounded, strict_json

MAX_BYTES = 2_000_000
FIELDS = {"schema", "source", "treasury_plan", "pool_capture", "payment_evidence",
          "profitability", "exchange"}


def example():
    profit = profitability.example()
    return {"schema": 1, "source": "synthetic", "treasury_plan": treasury.example(),
            "pool_capture": None, "payment_evidence": None, "profitability": profit,
            "exchange": exchange_gateway.example()}


def same(a, b):
    # Type-sensitive JSON equality; do not accept True as 1.
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def choose(explicit, nested, label):
    if explicit is not None and nested is not None and not same(explicit, nested):
        raise ValueError("Evidencia repetida incompatible: "+label+".")
    return explicit if explicit is not None else nested


def analyze(data):
    if (not isinstance(data, dict) or set(data) != FIELDS or type(data["schema"]) is not int
            or data["schema"] != 1 or data["source"] not in ("synthetic", "operator_imported")):
        raise ValueError("Expediente financiero inválido.")
    source = data["source"]
    plan_source = "synthetic" if source == "synthetic" else "operator_declared"
    plan = data["treasury_plan"]
    if (not isinstance(plan, dict) or plan.get("source") != plan_source
            or plan.get("reward_batches") is not None or plan.get("cost_study") is not None):
        raise ValueError("Plan mínimo de tesorería y origen coincidente requeridos.")
    tr = treasury.analyze(plan)
    scope, fp = tr["wallet_scope"], tr["payout_address_sha256"]
    pr_input = data["profitability"]
    if pr_input is not None and not isinstance(pr_input, dict):
        raise ValueError("Estudio económico inválido.")
    payment_input = choose(data["payment_evidence"], None if pr_input is None else pr_input.get("payment_evidence"), "pagos")
    if payment_input is not None and not isinstance(payment_input, dict):
        raise ValueError("Evidencia de pagos inválida.")
    pool_input = choose(data["pool_capture"], None if payment_input is None else payment_input.get("pool_capture"), "pool")
    ex_input = data["exchange"]
    if source != "synthetic" and fp is None and any(v is not None for v in (pool_input, payment_input, pr_input, ex_input)):
        raise ValueError("Configure la dirección pública propia en el plan antes de vincular evidencia.")

    po = pa = pr = ex = None
    if pool_input is not None:
        if not isinstance(pool_input, dict) or pool_input.get("source") != source:
            raise ValueError("Origen de captura del pool incompatible.")
        po = pool_import.analyze(pool_input)
        if po["wallet_scope"] != scope or po["wallet_fingerprint"] != fp:
            raise ValueError("La captura del pool no corresponde al plan de tesorería.")
    if payment_input is not None:
        if payment_input.get("source") != source:
            raise ValueError("Origen de evidencia de pagos incompatible.")
        pa = payment_verification.analyze(payment_input)
        if pa["wallet_scope"] != scope or pa["wallet_fingerprint"] != fp:
            raise ValueError("La evidencia de pagos no corresponde al plan.")
    if pr_input is not None:
        if pr_input.get("source") != source:
            raise ValueError("Origen de estudio económico incompatible.")
        pr = profitability.analyze(pr_input)
        if pr["wallet_scope"] != scope or pr["wallet_fingerprint"] != fp:
            raise ValueError("El estudio económico no corresponde al plan.")
    if ex_input is not None:
        if (not isinstance(ex_input, dict) or ex_input.get("source") != plan_source
                or not same(ex_input.get("treasury_plan"), plan)):
            raise ValueError("La ruta no corresponde al mismo plan de tesorería.")
        ex = exchange_gateway.analyze(ex_input)

    # Project only selected fields. No raw addresses, fingerprints, TXIDs, provider payloads or paths.
    pool_summary = None if po is None else {k:po[k] for k in (
        "observed_utc", "pool_pending_xmr", "pool_cumulative_paid_reported_xmr",
        "first_page_paid_xmr", "reported_payment_count", "first_page_count",
        "snapshot_consistency_check", "hashrate_reported_hs", "valid_shares_reported",
        "invalid_shares_reported", "policy_report")}
    payment_summary = None if pa is None else {k:pa[k] for k in (
        "pool_observed_utc", "wallet_observed_utc", "minimum_confirmations_declared",
        "counts_by_status", "pool_amount_xmr_by_status", "eligible_observed_xmr",
        "pool_snapshot_consistency_check")}
    profit_summary = None if pr is None else {k:pr[k] for k in (
        "period", "eligible_cohort_count", "eligible_cohort_xmr", "energy_wh",
        "covered_seconds", "electricity_cost_cop", "other_operating_cop",
        "depreciation_cop", "taxes_cop", "declared_total_cost_cop", "valuation",
        "eligible_cohort_marked_value_cop", "declared_marked_cohort_surplus_cop",
        "declared_complete_eligible_conversion_proceeds_cop", "declared_conversion_cash_surplus_cop",
        "declared_conversion_accounting_surplus_cop", "declared_period_return_on_capital_pct",
        "comparison_blockers")}
    # The valuation label is operator-supplied; omit it from the shared dashboard.
    if profit_summary is not None and profit_summary["valuation"] is not None:
        profit_summary["valuation"] = {k:profit_summary["valuation"][k] for k in ("as_of_utc", "cop_per_xmr")}
    exchange_summary = None if ex is None else {k:ex[k] for k in (
        "reviewed_at_utc", "destination_provider", "destination_asset",
        "withdrawal_network", "deposit_network", "network_labels_match",
        "quote_observed_at_utc", "quote_expires_at_utc", "source_budget_xmr",
        "estimated_converter_credit_xmr", "conditional_destination_credit", "review_status", "blockers")}
    return {"schema":1, "app_version":__version__, "source":source,
            "mode":"local_analysis_only", "payout_address_checksum_valid":tr["payout_address_checksum_valid"],
            "destination_intent":tr["destination_intent"], "pool":pool_summary,
            "payments":payment_summary, "profitability":profit_summary, "exchange":exchange_summary,
            "wallet_balance_xmr":None, "verified_profit_cop":None, "verified_on_chain":False,
            "provider_verified":False, "physical_energy_measured":False, "funds_moved":False,
            "operational_authorization":False,
            "limitations":"Independent scopes and timestamps; no sum of snapshots. "
                          "No verified balance, production attribution, executed conversion or realized profit. "
                          "Synthetic or operator-imported evidence only; no live updates."}


def load(path=None):
    if path is None:
        result = analyze(example())
        result["input_sha256"] = None
        return result
    raw = read_bounded(path, MAX_BYTES)
    try:
        result = analyze(strict_json(raw.decode("utf-8")))
    except (ValueError, TypeError, KeyError, OverflowError, UnicodeError, RecursionError):
        # Do not echo arbitrary field names/values, filenames, or provider data.
        raise ValueError("Expediente inválido o incompatible; revise esquema, origen y ámbito.") from None
    result["input_sha256"] = hashlib.sha256(raw).hexdigest()
    return result
