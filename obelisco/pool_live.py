"""Explicit source-only HTTPS GET snapshot; never part of analytical distribution."""
import http.client
import ssl
from datetime import datetime, timezone
from .pool_import import analyze, MAX_BYTES
from .treasury import validate_address
from .validation import read_json, strict_json

HOST = "api.moneroocean.stream"


def _get(path):
    connection = http.client.HTTPSConnection(HOST, 443, timeout=8, context=ssl.create_default_context())
    try:
        connection.request("GET", path, headers={"Accept": "application/json", "Accept-Encoding": "identity",
                                                 "User-Agent": "Obelisco-read-only/1.0"})
        response = connection.getresponse()
        if response.status != 200 or response.getheader("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            raise ValueError("Respuesta HTTPS del pool no admitida.")
        if response.getheader("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("Codificación de respuesta no admitida.")
        raw = response.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Respuesta del pool demasiado grande.")
        return strict_json(raw.decode("utf-8"))
    except (OSError, http.client.HTTPException, UnicodeError, ValueError):
        # Do not expose URL, wallet address, body or provider error in logs.
        raise ValueError("Consulta al pool fallida o respuesta inválida.") from None
    finally:
        connection.close()


def fetch(plan_path, confirm=False):
    if confirm is not True:
        raise ValueError("Confirma explícitamente el envío de tu dirección pública al pool.")
    plan = read_json(plan_path, 850_000)
    if not isinstance(plan, dict) or plan.get("source") != "operator_declared":
        raise ValueError("Se requiere plan de tesorería local declarado.")
    from .treasury import analyze as treasury_review
    reviewed = treasury_review(plan)
    address = plan["payout_address"]
    fingerprint = validate_address(address)
    # Fixed host; no arbitrary URL, redirects, credentials, POST, or polling.
    stats = _get("/miner/"+address+"/stats")
    payments = _get("/miner/"+address+"/payments?limit=15&page=0")
    policy = _get("/config")
    observed = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return analyze({"schema": 1, "source": "provider_response", "wallet_scope": reviewed["wallet_scope"],
                    "wallet_fingerprint": fingerprint, "observed_utc": observed,
                    "stats": stats, "payments": payments, "policy": policy})
