"""Offline reconciliation of repeated exports for one declared wallet scope."""
import hashlib
import json
import re
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from .rewards import reconcile, keys, amount, xmr, timestamp

def valuation(data, totals):
    if data is None:
        return None
    keys(data, ("as_of_utc", "source_label", "cop_per_xmr"))
    stamp = timestamp(data["as_of_utc"])
    label = data["source_label"]
    price = data["cop_per_xmr"]
    if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,79}", label):
        raise ValueError("Fuente de valoración inválida.")
    if not isinstance(price, str) or not re.fullmatch(r"(?:0|[1-9][0-9]{0,12})(?:\.[0-9]{1,6})?", price):
        raise ValueError("Precio COP decimal explícito requerido.")
    with localcontext() as ctx:
        ctx.prec = 50
        rate = Decimal(price)
        if rate <= 0:
            raise ValueError("Precio debe ser positivo.")
        values = {k: str((Decimal(v)*rate).quantize(Decimal(".01"), rounding=ROUND_HALF_EVEN))
                  for k, v in totals.items()}
    return {"as_of_utc": stamp, "source_label": label, "cop_per_xmr": price,
            "historical_payments_marked_to_declared_price_cop": values,
            "realized_profit_cop": None, "live_quote_verified": False}

def reconcile_batches(data):
    keys(data, ("schema", "source", "coin", "scope_label", "batches", "valuation"))
    if type(data["schema"]) is not int or data["schema"] != 2 or data["source"] not in ("synthetic", "operator_imported") or data["coin"] != "XMR":
        raise ValueError("Esquema, origen o moneda inválidos.")
    scope = data["scope_label"]
    if not isinstance(scope, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,63}", scope):
        raise ValueError("Etiqueta de ámbito inválida.")
    batches = data["batches"]
    if not isinstance(batches, list) or not 1 <= len(batches) <= 40:
        raise ValueError("Se requieren 1 a 40 lotes.")
    snapshots, payments, ids = {}, {}, set()
    snapshots_repeated = payments_repeated = total = 0
    provenance = []
    for batch in batches:
        keys(batch, ("id", "data"))
        bid = batch["id"]
        if not isinstance(bid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,63}", bid) or bid in ids:
            raise ValueError("ID de lote inválido o duplicado.")
        ids.add(bid)
        item = batch["data"]
        report = reconcile(item)
        if report["source"] != data["source"]:
            raise ValueError("No mezclar datos sintéticos e importados.")
        total += len(item["pool_snapshots"]) + len(item["payments"])
        if total > 2000:
            raise ValueError("Máximo 2000 registros brutos.")
        provenance.append({"id": bid, "input_sha256": report["input_sha256"]})
        for s in item["pool_snapshots"]:
            key = (s["pool_label"], s["as_of_utc"])
            previous = snapshots.get(key)
            if previous is not None:
                if previous["pending_atomic"] != s["pending_atomic"]:
                    raise ValueError("Conflicto de saldo pendiente para el mismo pool y fecha.")
                snapshots_repeated += 1
            else:
                snapshots[key] = s
        for p in item["payments"]:
            txid = p["txid"]
            previous = payments.get(txid)
            if previous is not None:
                if previous["amount_atomic"] != p["amount_atomic"]:
                    raise ValueError("Conflicto de importe para una misma transacción.")
                payments_repeated += 1
                # Prefer operator wallet observation without asserting chain verification.
                # Within the same status retain latest observation.
                rank = lambda row: (row["status"] == "wallet_observed_by_operator", row["observed_utc"])
                if rank(p) > rank(previous):
                    payments[txid] = p
            else:
                payments[txid] = p
    merged = {"schema": 1, "source": data["source"], "coin": "XMR",
              "pool_snapshots": list(snapshots.values()), "payments": list(payments.values())}
    report = reconcile(merged)
    report.update({"schema": 2, "scope_label": scope, "batches": provenance,
                   "duplicate_snapshot_observations": snapshots_repeated,
                   "duplicate_payment_observations": payments_repeated,
                   "unique_payment_count": len(payments),
                   "input_sha256": hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",",":"), allow_nan=False).encode()).hexdigest(),
                   "valuation": valuation(data["valuation"], report["payment_totals_xmr_by_status"]),
                   "limitations": "Lotes declarados para una misma wallet y ámbito. No verifica pertenencia, pagos, cotizaciones ni saldo on-chain. No sumar informes históricos, pendientes ni pagos. Valoración no es ganancia realizada; no custodia fondos."})
    return report
