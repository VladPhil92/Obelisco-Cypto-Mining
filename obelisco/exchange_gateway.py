"""Offline manual exchange route review; no orders, addresses or transfers."""
import hashlib
import re
from datetime import datetime
from . import __version__
from .treasury import analyze as review_treasury, example as treasury_example
from .rewards import amount, timestamp, xmr
from .validation import read_bounded, strict_json

MAX_BYTES = 150_000
NETWORKS = {"BTC": {"bitcoin_mainnet": 8},
            "USDT": {"ethereum_erc20": 6, "tron_trc20": 6}}
FIELDS = {"schema", "source", "treasury_plan", "reviewed_at_utc", "converter",
          "source_leg", "quote", "destination_leg", "declarations"}
FLAGS = {"converter_account_eligible", "destination_account_eligible",
         "xmr_deposit_enabled", "conversion_pair_enabled", "withdrawal_enabled",
         "destination_deposit_enabled", "destination_address_checked",
         "asset_identity_checked", "compliance_requirements_checked"}


def exact(data, fields):
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("Campos de ruta de conversión inválidos.")


def utc(value):
    return datetime.strptime(timestamp(value), "%Y-%m-%dT%H:%M:%SZ")


def units(value, digits):
    return f"{value // 10**digits}.{value % 10**digits:0{digits}d}"


def optional_amount(value):
    return None if value is None else amount(value)


def range_amount(value):
    if value is None:
        return None
    exact(value, {"low", "nominal", "high"})
    result = tuple(amount(value[k]) for k in ("low", "nominal", "high"))
    if not result[0] <= result[1] <= result[2]:
        raise ValueError("Rango de cotización fuera de orden.")
    return result


def show_range(value, digits):
    return None if value is None else {k: units(n, digits) for k, n in zip(("low", "nominal", "high"), value)}


def example():
    return {"schema":1, "source":"synthetic", "treasury_plan":treasury_example(),
            "reviewed_at_utc":"2026-01-01T12:01:00Z", "converter":"synthetic-demo",
            "source_leg":{"asset":"XMR", "network":"monero_mainnet",
                          "budget_atomic":"100000000000", "wallet_fee_atomic":"100000000",
                          "converter_deposit_fee_atomic":"0", "converter_minimum_credit_atomic":"10000000000",
                          "converter_minimum_trade_atomic":"10000000000"},
            "quote":{"observed_at_utc":"2026-01-01T12:00:00Z", "expires_at_utc":"2026-01-01T12:05:00Z",
                     "input_atomic":"99900000000", "output_asset":"USDT",
                     "net_conversion_output_atomic":{"low":"14900000", "nominal":"15000000", "high":"15100000"}},
            "destination_leg":{"provider":"binance", "asset":"USDT", "withdrawal_network":"tron_trc20",
                               "deposit_network":"tron_trc20", "policy_observed_at_utc":"2026-01-01T11:59:00Z",
                               "withdrawal_fee_atomic":"1000000", "deposit_fee_atomic":"0",
                               "minimum_withdrawal_atomic":"5000000", "minimum_deposit_atomic":"1000000"},
            "declarations":{k:True for k in FLAGS}}


def analyze(data):
    exact(data, FIELDS)
    source = data["source"]
    if type(data["schema"]) is not int or data["schema"] != 1 or source not in ("synthetic", "operator_declared"):
        raise ValueError("Esquema u origen de ruta inválidos.")
    plan = data["treasury_plan"]
    if (not isinstance(plan, dict) or plan.get("source") != source
            or plan.get("reward_batches") is not None or plan.get("cost_study") is not None):
        raise ValueError("Se requiere plan de tesorería mínimo, con origen coincidente.")
    treasury = review_treasury(plan)
    intent = treasury["destination_intent"]
    converter = data["converter"]
    if (not isinstance(converter, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", converter)
            or converter.startswith("binance") or (source == "synthetic" and converter != "synthetic-demo")
            or (source == "operator_declared" and converter == "synthetic-demo")):
        raise ValueError("Identificador de conversor externo inválido; no XMR directo a Binance.")
    reviewed = utc(data["reviewed_at_utc"])
    leg = data["source_leg"]
    exact(leg, {"asset", "network", "budget_atomic", "wallet_fee_atomic", "converter_deposit_fee_atomic",
                "converter_minimum_credit_atomic", "converter_minimum_trade_atomic"})
    if leg["asset"] != "XMR" or leg["network"] != "monero_mainnet":
        raise ValueError("Origen debe ser XMR en Monero mainnet.")
    budget = amount(leg["budget_atomic"])
    if budget == 0:
        raise ValueError("Presupuesto XMR debe ser positivo.")
    wallet_fee, deposit_fee, min_credit, min_trade = (optional_amount(leg[k]) for k in
        ("wallet_fee_atomic", "converter_deposit_fee_atomic", "converter_minimum_credit_atomic", "converter_minimum_trade_atomic"))
    destination = data["destination_leg"]
    exact(destination, {"provider", "asset", "withdrawal_network", "deposit_network", "policy_observed_at_utc",
                        "withdrawal_fee_atomic", "deposit_fee_atomic", "minimum_withdrawal_atomic", "minimum_deposit_atomic"})
    asset = destination["asset"]
    if not isinstance(asset, str) or asset not in NETWORKS or destination["provider"] not in ("binance", "external_exchange"):
        raise ValueError("Destino externo debe ser BTC o USDT; XMR directo no admitido.")
    if intent["provider"] != destination["provider"] or intent["asset"] != asset:
        raise ValueError("Destino no coincide con el plan de tesorería.")
    withdrawal_network, deposit_network = destination["withdrawal_network"], destination["deposit_network"]
    if (not isinstance(withdrawal_network, str) or not isinstance(deposit_network, str)
            or withdrawal_network not in NETWORKS[asset] or deposit_network not in NETWORKS[asset]):
        raise ValueError("Red/activo fuera del alcance de revisión.")
    digits = NETWORKS[asset][withdrawal_network]
    policy = utc(destination["policy_observed_at_utc"])
    flags = data["declarations"]
    exact(flags, FLAGS)
    if any(value is not None and type(value) is not bool for value in flags.values()):
        raise ValueError("Declaraciones deben ser true, false o null.")
    quote = data["quote"]
    exact(quote, {"observed_at_utc", "expires_at_utc", "input_atomic", "output_asset",
                  "net_conversion_output_atomic"})
    quoted_at, expires = utc(quote["observed_at_utc"]), utc(quote["expires_at_utc"])
    if expires <= quoted_at or (expires-quoted_at).total_seconds() > 86400:
        raise ValueError("Ventana declarada de cotización inválida.")
    if quote["output_asset"] != asset:
        raise ValueError("Activo de cotización no coincide.")
    quoted_input = optional_amount(quote["input_atomic"])
    output = range_amount(quote["net_conversion_output_atomic"])
    withdrawal_fee, dest_fee, min_withdrawal, min_deposit = (optional_amount(destination[k]) for k in
        ("withdrawal_fee_atomic", "deposit_fee_atomic", "minimum_withdrawal_atomic", "minimum_deposit_atomic"))
    blockers = []
    if source == "operator_declared" and not treasury["payout_address_checksum_valid"]:
        blockers.append("source_wallet_not_configured")
    if withdrawal_network != deposit_network:
        blockers.append("network_mismatch")
    if not quoted_at <= reviewed < expires:
        blockers.append("quote_outside_declared_review_window")
    if not 0 <= (reviewed-policy).total_seconds() <= 86400:
        blockers.append("destination_policy_stale_or_future")
    for key in sorted(FLAGS):
        if flags[key] is not True:
            blockers.append("declaration_not_confirmed_"+key)
    sent = credit = None
    if wallet_fee is None or deposit_fee is None:
        blockers.append("unknown_source_fees")
    else:
        if wallet_fee >= budget or deposit_fee >= budget-wallet_fee:
            blockers.append("source_fees_exhaust_budget")
        else:
            sent = budget-wallet_fee
            credit = sent-deposit_fee
    if min_credit is None or min_trade is None:
        blockers.append("unknown_converter_minimum")
    elif credit is not None:
        if credit < min_credit:
            blockers.append("below_converter_credit_minimum")
        if credit < min_trade:
            blockers.append("below_converter_trade_minimum")
    if quoted_input is None or output is None:
        blockers.append("unknown_quote_amount")
    elif credit is not None and quoted_input != credit:
        blockers.append("quote_input_mismatch")
    if output is not None and output[0] == 0:
        blockers.append("quote_lower_output_zero")
    net = None
    if withdrawal_fee is None or dest_fee is None:
        blockers.append("unknown_destination_fees")
    elif output is not None:
        if output[0] <= withdrawal_fee+dest_fee:
            blockers.append("destination_fees_exhaust_lower_output")
        else:
            net = tuple(n-withdrawal_fee-dest_fee for n in output)
    if min_withdrawal is None or min_deposit is None:
        blockers.append("unknown_destination_minimum")
    else:
        if output is not None and output[0] < min_withdrawal:
            blockers.append("below_withdrawal_minimum_lower_bound")
        if net is not None and net[0] < min_deposit:
            blockers.append("below_deposit_minimum_lower_bound")
    # Conditional arithmetic only. No authorization even when all declared checks pass.
    return {"schema":1, "app_version":__version__, "source":source,
            "reviewed_at_utc":data["reviewed_at_utc"], "converter_label":converter,
            "wallet_fingerprint":treasury["payout_address_sha256"],
            "source_budget_xmr":xmr(budget),
            "estimated_xmr_sent":None if sent is None else xmr(sent),
            "estimated_converter_credit_xmr":None if credit is None else xmr(credit),
            "destination_provider":destination["provider"], "destination_asset":asset,
            "withdrawal_network":withdrawal_network, "deposit_network":deposit_network,
            "network_labels_match":withdrawal_network == deposit_network,
            "quote_observed_at_utc":quote["observed_at_utc"], "quote_expires_at_utc":quote["expires_at_utc"],
            "declared_net_conversion_output":show_range(output, digits),
            "conditional_destination_credit":show_range(net, digits) if not blockers else None,
            "review_status":"blocked" if blockers else "declared_checks_satisfied",
            "blockers":blockers, "declarations":flags,
            "provider_verified":False, "account_eligibility_verified":False,
            "quote_verified":False, "destination_address_verified":False,
            "token_contract_verified":False, "wallet_balance_xmr":None,
            "conversion_executed":False, "funds_moved":False, "deposit_verified":False,
            "operational_authorization":False,
            "limitations":"Offline review at declared time only, not a fresh quote or route recommendation. "
                          "No account, balance, address, token contract or policy verification. "
                          "Minimums and fees depend on current provider/account/network. "
                          "No order, signing, transaction, automatic execution or conversion receipt."}


def load(path=None):
    if path is None:
        return analyze(example())
    raw = read_bounded(path, MAX_BYTES)
    result = analyze(strict_json(raw.decode("utf-8")))
    result["input_sha256"] = hashlib.sha256(raw).hexdigest()
    return result
