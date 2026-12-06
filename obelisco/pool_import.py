"""MoneroOcean public response adapter; offline, no custody or network."""
import hashlib
import re
from datetime import datetime, timezone
from decimal import Decimal
from . import __version__
from .rewards import amount, reconcile, timestamp, xmr
from .validation import read_bounded, strict_json

MAX_BYTES = 500_000
PAGE_SIZE = 15
FIELDS = {"schema", "source", "wallet_scope", "wallet_fingerprint", "observed_utc",
          "stats", "payments", "policy"}


def atomic(value):
    # JSON numeric values emitted by JS may already have lost integer precision.
    if type(value) is int and 0 <= value <= 2**53-1:
        value = str(value)
    return amount(value)


def count(value):
    if value is False or value is None:
        return None
    if type(value) is not int or not 0 <= value <= 2**53-1:
        raise ValueError("Contador de pool inválido o impreciso.")
    return value


def stamp_from_epoch(value):
    if type(value) is not int or not 1 <= value <= 253402300799:
        raise ValueError("Fecha de pago Unix en segundos inválida.")
    return datetime.fromtimestamp(value, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def fee_percent(value):
    if type(value) not in (int, float, str) or not re.fullmatch(r"(?:0|[1-9][0-9]{0,2})(?:\.[0-9]{1,8})?", str(value)):
        raise ValueError("Comisión porcentual inválida.")
    result = Decimal(str(value))
    if not 0 <= result <= 100:
        raise ValueError("Comisión porcentual fuera de rango.")
    return format(result, "f")


def example():
    return {"schema": 1, "source": "synthetic", "wallet_scope": "demo",
            "wallet_fingerprint": None, "observed_utc": "2026-01-02T00:00:00Z",
            "stats": {"amtDue": "250000000", "amtPaid": "500000000",
                      "txnCount": 1, "hash": 5000, "validShares": 12, "invalidShares": 1},
            "payments": [{"amount": "500000000", "txnHash": "a"*64, "ts": 1767225600}],
            "policy": {"coin_code": "XMR", "min_wallet_payout": "3000000000", "pplns_fee": 0.5}}


def analyze(data):
    if (not isinstance(data, dict) or set(data) != FIELDS or type(data["schema"]) is not int
            or data["schema"] != 1 or data["source"] not in ("synthetic", "operator_imported", "provider_response")):
        raise ValueError("Formato de captura de pool inválido.")
    scope = data["wallet_scope"]
    if not isinstance(scope, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,63}", scope):
        raise ValueError("Ámbito local inválido.")
    fp = data["wallet_fingerprint"]
    if data["source"] == "synthetic":
        if fp is not None:
            raise ValueError("Ejemplo sintético no admite wallet.")
    elif not isinstance(fp, str) or not re.fullmatch(r"[a-f0-9]{64}", fp):
        raise ValueError("Huella SHA-256 de dirección pública requerida.")
    observed = timestamp(data["observed_utc"])
    stats, rows, policy = data["stats"], data["payments"], data["policy"]
    if (not isinstance(stats, dict) or "error" in stats or
            not {"amtDue", "amtPaid", "txnCount", "hash", "validShares", "invalidShares"} <= set(stats)):
        raise ValueError("Respuesta de estadísticas incompleta.")
    due, paid = atomic(stats["amtDue"]), atomic(stats["amtPaid"])
    txn_count = count(stats["txnCount"])
    hashrate = count(stats["hash"])
    valid, invalid = count(stats["validShares"]), count(stats["invalidShares"])
    if not isinstance(rows, list) or len(rows) > PAGE_SIZE:
        raise ValueError("Se admite únicamente primera página de hasta 15 pagos.")
    records = []
    for row in rows:
        if not isinstance(row, dict) or not {"amount", "txnHash", "ts"} <= set(row):
            raise ValueError("Registro de pago incompleto.")
        paid_at = stamp_from_epoch(row["ts"])
        if paid_at > observed:
            raise ValueError("Fecha de pago posterior a captura.")
        records.append({"txid": row["txnHash"], "amount_atomic": str(atomic(row["amount"])),
                        "observed_utc": paid_at, "status": "pool_reported"})
    # Reuse exact arithmetic and reject duplicate/conflicting TXIDs rather than guess.
    normalized = {"schema": 1, "source": "synthetic" if data["source"] == "synthetic" else "operator_imported",
                  "coin": "XMR", "pool_snapshots": [{"pool_label": "MoneroOcean",
                  "as_of_utc": observed, "pending_atomic": str(due)}], "payments": records}
    report = reconcile(normalized)
    page_total = sum(int(p["amount_atomic"]) for p in records)
    consistent = (txn_count is not None and txn_count >= len(records) and paid >= page_total)
    policy_report = None
    if policy is not None:
        if (not isinstance(policy, dict) or "error" in policy or policy.get("coin_code") != "XMR"
                or not {"min_wallet_payout", "pplns_fee"} <= set(policy)):
            raise ValueError("Política de pool inválida o moneda diferente.")
        minimum = atomic(policy["min_wallet_payout"])
        if minimum == 0:
            raise ValueError("Mínimo de pool inválido.")
        policy_report = {"pool_minimum_wallet_payout_xmr": xmr(minimum),
                         "pplns_fee_percent_reported": fee_percent(policy["pplns_fee"]),
                         "account_threshold_xmr": None, "other_fees_verified": False}
    # Minimal reimportable evidence; a copied live response is always operator-declared.
    capture = {"schema": 1, "source": normalized["source"], "wallet_scope": scope,
               "wallet_fingerprint": fp, "observed_utc": observed,
               "stats": {"amtDue": str(due), "amtPaid": str(paid), "txnCount": txn_count,
                         "hash": hashrate, "validShares": valid, "invalidShares": invalid},
               "payments": [{"amount": p["amount_atomic"], "txnHash": p["txid"], "ts": row["ts"]}
                            for p, row in zip(records, rows)],
               "policy": None if policy_report is None else {"coin_code": "XMR",
                          "min_wallet_payout": str(minimum), "pplns_fee": policy_report["pplns_fee_percent_reported"]}}
    return {"schema": 1, "app_version": __version__, "provider": "moneroocean",
            "evidence_capture": capture,
            "source": data["source"], "wallet_scope": scope, "wallet_fingerprint": fp,
            "observed_utc": observed, "pool_pending_xmr": xmr(due),
            "pool_cumulative_paid_reported_xmr": xmr(paid),
            "first_page_paid_xmr": xmr(page_total), "reported_payment_count": txn_count,
            "first_page_count": len(records), "history_complete_verified": False,
            "snapshot_consistency_check": consistent,
            "hashrate_reported_hs": hashrate, "valid_shares_reported": valid,
            "invalid_shares_reported": invalid, "policy_report": policy_report,
            "reward_report": report, "wallet_balance_xmr": None,
            "verified_on_chain": False, "funds_moved": False, "operational_authorization": False,
            "limitations": "Pool observations, not wallet balance. First page only. "
                           "Totals and history fetched separately; no summation across reports. "
                           "Pool minimum is not account threshold. No proof of ownership, "
                           "on-chain confirmation, actual profit or mining authorization."}


def load(path=None):
    if path is None:
        return analyze(example())
    raw = read_bounded(path, MAX_BYTES)
    data = strict_json(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("source") not in ("synthetic", "operator_imported"):
        raise ValueError("Archivo local debe declarar origen sintético o importado.")
    result = analyze(data)
    result["input_sha256"] = hashlib.sha256(raw).hexdigest()
    return result
