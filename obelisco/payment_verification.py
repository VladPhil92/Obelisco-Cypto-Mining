"""Offline comparison of declared Monero wallet observations and pool payments."""
import hashlib
import re
from . import __version__
from .pool_import import analyze as analyze_pool, atomic
from .rewards import reconcile, timestamp, xmr
from .validation import read_bounded, strict_json

MAX_BYTES = 750_000
FIELDS = {"schema", "source", "pool_capture", "wallet_observation", "minimum_confirmations"}
WALLET_FIELDS = {"wallet_scope", "wallet_fingerprint", "observed_utc", "transfers"}
TRANSFER_FIELDS = {"txid", "amount", "type", "confirmations", "locked", "double_spend_seen"}
STATUSES = ("wallet_observed_eligible", "wallet_not_observed", "amount_conflict",
            "double_spend_reported", "insufficient_confirmations", "locked_reported")


def example():
    from .pool_import import example as pool_example
    return {"schema": 1, "source": "synthetic", "pool_capture": pool_example(),
            "minimum_confirmations": 10,
            "wallet_observation": {"wallet_scope": "demo", "wallet_fingerprint": None,
                                   "observed_utc": "2026-01-02T01:00:00Z",
                                   "transfers": [{"txid": "a"*64, "amount": "500000000",
                                                  "type": "in", "confirmations": 12,
                                                  "locked": False, "double_spend_seen": False}]}}


def exact_fields(data, fields):
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("Campos de evidencia de pago inválidos.")


def analyze(data):
    exact_fields(data, FIELDS)
    if (type(data["schema"]) is not int or data["schema"] != 1
            or data["source"] not in ("synthetic", "operator_imported")):
        raise ValueError("Esquema u origen de evidencia inválido.")
    minimum = data["minimum_confirmations"]
    if type(minimum) is not int or not 1 <= minimum <= 1000:
        raise ValueError("Umbral de confirmaciones declarado fuera de rango.")
    pool = data["pool_capture"]
    if not isinstance(pool, dict) or pool.get("source") != data["source"]:
        raise ValueError("No mezclar fuentes de evidencia ni declarar captura en vivo.")
    pool_report = analyze_pool(pool)
    wallet = data["wallet_observation"]
    exact_fields(wallet, WALLET_FIELDS)
    if (wallet["wallet_scope"] != pool_report["wallet_scope"]
            or wallet["wallet_fingerprint"] != pool_report["wallet_fingerprint"]):
        raise ValueError("Ámbito o huella de billetera no coincide.")
    observed = timestamp(wallet["observed_utc"])
    if observed < pool_report["observed_utc"]:
        raise ValueError("La observación de billetera precede a la captura del pool.")
    rows = wallet["transfers"]
    if not isinstance(rows, list) or len(rows) > 2000:
        raise ValueError("Máximo 2000 transferencias entrantes declaradas.")
    incoming = {}
    for row in rows:
        exact_fields(row, TRANSFER_FIELDS)
        txid = row["txid"]
        if (not isinstance(txid, str) or not re.fullmatch(r"[a-f0-9]{64}", txid)
                or txid in incoming or row["type"] != "in"):
            raise ValueError("TXID entrante inválido o duplicado; un agregado por transacción.")
        value = atomic(row["amount"])
        conf = row["confirmations"]
        if (value <= 0 or type(conf) is not int or not 0 <= conf <= 2**53-1
                or type(row["locked"]) is not bool or type(row["double_spend_seen"]) is not bool):
            raise ValueError("Importe, confirmaciones o estado de transferencia inválido.")
        incoming[txid] = {"amount": value, "confirmations": conf,
                          "locked": row["locked"], "double_spend_seen": row["double_spend_seen"]}

    totals = {s: 0 for s in STATUSES}
    counts = {s: 0 for s in STATUSES}
    comparisons, reconciled = [], []
    pool_records = pool_report["reward_report"]["payments"]
    for payment in pool_records:
        txid = payment["txid"]
        value = int(payment["amount_atomic"])
        receipt = incoming.get(txid)
        if receipt is None:
            status = "wallet_not_observed"
        elif receipt["double_spend_seen"]:
            status = "double_spend_reported"
        elif receipt["amount"] != value:
            status = "amount_conflict"
        elif receipt["confirmations"] < minimum:
            status = "insufficient_confirmations"
        elif receipt["locked"]:
            status = "locked_reported"
        else:
            status = "wallet_observed_eligible"
        totals[status] += value
        counts[status] += 1
        comparisons.append({"txid": txid, "pool_amount_xmr": xmr(value),
                            "wallet_amount_xmr": None if receipt is None else xmr(receipt["amount"]),
                            "wallet_confirmations_reported": None if receipt is None else receipt["confirmations"],
                            "wallet_locked_reported": None if receipt is None else receipt["locked"],
                            "wallet_double_spend_reported": None if receipt is None else receipt["double_spend_seen"],
                            "status": status})
        eligible = status == "wallet_observed_eligible"
        reconciled.append({"txid": txid, "amount_atomic": str(value),
                           "observed_utc": observed if eligible else payment["observed_utc"],
                           "status": "wallet_observed_by_operator" if eligible else "pool_reported"})
    reward = reconcile({"schema": 1, "source": data["source"], "coin": "XMR",
                        "pool_snapshots": [{"pool_label": p["pool_label"], "as_of_utc": p["as_of_utc"],
                                           "pending_atomic": p["pending_atomic"]}
                                          for p in pool_report["reward_report"]["latest_pending_by_pool"]],
                        "payments": reconciled})
    # A conflicting/inconsistent pool snapshot cannot be reported as accepted evidence.
    consistent = pool_report["snapshot_consistency_check"]
    return {"schema": 1, "app_version": __version__, "source": data["source"], "coin": "XMR",
            "wallet_scope": wallet["wallet_scope"], "wallet_fingerprint": wallet["wallet_fingerprint"],
            "pool_observed_utc": pool_report["observed_utc"], "wallet_observed_utc": observed,
            "minimum_confirmations_declared": minimum, "pool_first_page_only": True,
            "pool_snapshot_consistency_check": consistent,
            "comparisons": comparisons, "counts_by_status": counts,
            "pool_amount_xmr_by_status": {k: xmr(v) for k, v in totals.items()},
            "eligible_observed_xmr": xmr(totals["wallet_observed_eligible"]) if consistent else None,
            "wallet_only_count": len(set(incoming) - {p["txid"] for p in pool_records}),
            "reward_report": reward if consistent else None,
            "wallet_balance_xmr": None, "verified_on_chain": False,
            "wallet_ownership_verified": False, "wallet_sync_verified": False,
            "history_complete_verified": False, "realized_profit_verified": False,
            "funds_moved": False, "operational_authorization": False,
            "limitations": "Comparación de registros declarados, no verificación blockchain independiente. "
                           "Solo primera página del pool. Ausencia no demuestra impago. "
                           "Confirmaciones y desbloqueo son observaciones históricas, no saldo disponible. "
                           "No demuestra origen de transferencias ajenas al pool ni detecta reorganizaciones. "
                           "No sumar informes ni estados; sin conexión, claves, firma o transferencia."}


def load(path=None):
    if path is None:
        return analyze(example())
    raw = read_bounded(path, MAX_BYTES)
    result = analyze(strict_json(raw.decode("utf-8")))
    result["input_sha256"] = hashlib.sha256(raw).hexdigest()
    return result
