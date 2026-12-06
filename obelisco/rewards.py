"""Noncustodial reconciliation of locally imported XMR reward snapshots.

No wallet queries, RPC, network, signing, transfers or private keys.
The operator declares provenance; no blockchain confirmation is performed.
"""
import hashlib
import json
import re
from datetime import datetime
from decimal import Decimal
from .validation import read_json

MAX_ATOMIC = 10**20
ATOMIC_PER_XMR = 10**12

def amount(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:0|[1-9][0-9]{0,20})", value):
        raise ValueError("Cantidad en unidades atómicas: cadena de entero no negativo.")
    n = int(value)
    if n > MAX_ATOMIC:
        raise ValueError("Cantidad fuera de rango.")
    return n

def xmr(value):
    return format(Decimal(value) / Decimal(ATOMIC_PER_XMR), ".12f")

def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise ValueError("Fecha UTC requerida: YYYY-MM-DDTHH:MM:SSZ.")
    datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    return value

def keys(data, fields):
    if not isinstance(data, dict) or set(data) != set(fields):
        raise ValueError("Campos inesperados o ausentes en informe de recompensas.")

def reconcile(data):
    keys(data, ("schema", "source", "coin", "pool_snapshots", "payments"))
    if type(data["schema"]) is not int or data["schema"] != 1 or data["coin"] != "XMR" or data["source"] not in ("synthetic", "operator_imported"):
        raise ValueError("Esquema, origen o moneda no admitidos.")
    snapshots, payments = data["pool_snapshots"], data["payments"]
    if not isinstance(snapshots, list) or not isinstance(payments, list) or len(snapshots)+len(payments)>2000:
        raise ValueError("Registros inválidos o demasiados.")
    latest = {}
    seen_snapshots = set()
    for s in snapshots:
        keys(s, ("pool_label", "as_of_utc", "pending_atomic"))
        label = s["pool_label"]
        if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,63}", label):
            raise ValueError("Etiqueta de pool inválida.")
        stamp = timestamp(s["as_of_utc"])
        n = amount(s["pending_atomic"])
        if (label,stamp) in seen_snapshots:
            raise ValueError("Snapshot duplicado.")
        seen_snapshots.add((label,stamp))
        if label not in latest or stamp > latest[label]["as_of_utc"]:
            latest[label] = {"pool_label":label,"as_of_utc":stamp,"pending_atomic":str(n),"pending_xmr":xmr(n)}
    txids = set()
    totals = {"pool_reported":0,"wallet_observed_by_operator":0}
    records = []
    for p in payments:
        keys(p, ("txid", "observed_utc", "amount_atomic", "status"))
        txid = p["txid"]
        if not isinstance(txid,str) or not re.fullmatch(r"[a-f0-9]{64}",txid) or txid in txids:
            raise ValueError("TXID inválido o duplicado; un registro agregado por transacción.")
        txids.add(txid)
        stamp = timestamp(p["observed_utc"])
        n = amount(p["amount_atomic"])
        status = p["status"]
        if not isinstance(status, str) or status not in totals or n == 0:
            raise ValueError("Estado o importe de pago inválido.")
        totals[status] += n
        records.append({"txid":txid,"observed_utc":stamp,"amount_atomic":str(n),"amount_xmr":xmr(n),"status":status})
    digest = hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return {"schema":1,"source":data["source"],"coin":"XMR","input_sha256":digest,
            "latest_pending_by_pool": [latest[k] for k in sorted(latest)],
            "payments": sorted(records,key=lambda r:(r["observed_utc"],r["txid"])),
            "payment_totals_xmr_by_status":{k:xmr(v) for k,v in totals.items()},
            "wallet_balance_xmr":None,"verified_on_chain":False,
            "operational_authorization":False,
            "limitations":"Importación declarada por el operador, no consulta de pool o wallet. Pendientes no se suman con pagos; pagos históricos no son saldo actual. No custodia ni mueve fondos."}

def load_rewards(path):
    data = read_json(path, 500000)
    if isinstance(data, dict) and type(data.get("schema")) is int and data["schema"] == 2:
        from .reward_batches import reconcile_batches
        return reconcile_batches(data)
    return reconcile(data)
