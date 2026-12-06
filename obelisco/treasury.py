"""Offline treasury plan review; never creates wallets or moves money."""
import hashlib
import re
from . import __version__
from .reward_batches import reconcile_batches
from .cost_study import analyze as analyze_cost
from .validation import read_bounded, strict_json

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
MASK = (1 << 64) - 1
ROT = (0, 1, 62, 28, 27, 36, 44, 6, 55, 20, 3, 10, 43, 25, 39, 41, 45, 15, 21, 8, 18, 2, 61, 56, 14)
RC = (0x1, 0x8082, 0x800000000000808A, 0x8000000080008000,
      0x808B, 0x80000001, 0x8000000080008081, 0x8000000000008009,
      0x8A, 0x88, 0x80008009, 0x8000000A, 0x8000808B, 0x800000000000008B,
      0x8000000000008089, 0x8000000000008003, 0x8000000000008002,
      0x8000000000000080, 0x800A, 0x800000008000000A, 0x8000000080008081,
      0x8000000000008080, 0x80000001, 0x8000000080008008)
FIELDS = {"schema", "source", "wallet_scope", "payout_address", "destination",
          "reward_batches", "cost_study"}


def _rot(value, count):
    return ((value << count) | (value >> (64-count))) & MASK


def _keccak256_short(data):
    # Single rate block only, sufficient for Monero's 65-byte address payload.
    # Original Keccak domain suffix 0x01, NOT FIPS SHA3-256 (0x06).
    if not isinstance(data, bytes) or len(data) >= 136:
        raise ValueError("Invalid checksum payload length.")
    block = bytearray(136)
    block[:len(data)] = data
    block[len(data)] = 1
    block[-1] |= 128
    a = [int.from_bytes(block[i:i+8], "little") for i in range(0, 136, 8)] + [0]*8
    for rc in RC:
        c = [a[x]^a[x+5]^a[x+10]^a[x+15]^a[x+20] for x in range(5)]
        d = [c[(x-1)%5]^_rot(c[(x+1)%5], 1) for x in range(5)]
        b = [0]*25
        for y in range(5):
            for x in range(5):
                i = x+5*y
                b[y+5*((2*x+3*y)%5)] = _rot(a[i]^d[x], ROT[i])
        for y in range(5):
            for x in range(5):
                a[x+5*y] = b[x+5*y]^((~b[(x+1)%5+5*y])&b[(x+2)%5+5*y])
        a[0] ^= rc
    return b"".join(v.to_bytes(8, "little") for v in a[:4])


def validate_address(address):
    """Check Base58 blocks, network/type byte and checksum; not ownership/key validity."""
    if not isinstance(address, str) or len(address) != 95:
        raise ValueError("Dirección XMR estándar mainnet de 95 caracteres requerida.")
    chunks = []
    for offset in range(0, 95, 11):
        part = address[offset:offset+11]
        size = 8 if len(part) == 11 else 5
        number = 0
        for char in part:
            digit = ALPHABET.find(char)
            if digit < 0:
                raise ValueError("Alfabeto Base58 XMR inválido.")
            number = number*58+digit
        if number >= 1 << (8*size):
            raise ValueError("Bloque Base58 fuera de rango.")
        chunks.append(number.to_bytes(size, "big"))
    raw = b"".join(chunks)
    if len(raw) != 69 or raw[0] != 18:
        raise ValueError("Solo dirección estándar XMR mainnet; no subdirecciones ni testnet.")
    if _keccak256_short(raw[:65])[:4] != raw[65:]:
        raise ValueError("Checksum XMR inválido.")
    return hashlib.sha256(address.encode("ascii")).hexdigest()


def example():
    return {"schema": 1, "source": "synthetic", "wallet_scope": "demo",
            "payout_address": None, "destination": {"provider": "binance", "asset": "USDT"},
            "reward_batches": None, "cost_study": None}


def analyze(data):
    if (not isinstance(data, dict) or set(data) != FIELDS
            or type(data["schema"]) is not int or data["schema"] != 1
            or data["source"] not in ("synthetic", "operator_declared")):
        raise ValueError("Formato de plan de tesorería inválido.")
    scope = data["wallet_scope"]
    if not isinstance(scope, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,63}", scope):
        raise ValueError("Etiqueta local de ámbito inválida.")
    address = data["payout_address"]
    if data["source"] == "synthetic" and address is not None:
        raise ValueError("Los ejemplos no deben contener direcciones de pago.")
    fingerprint = None if address is None else validate_address(address)
    target = data["destination"]
    if not isinstance(target, dict) or set(target) != {"provider", "asset"}:
        raise ValueError("Destino declarativo inválido.")
    provider, asset = target["provider"], target["asset"]
    if not ((provider == "self_custody" and asset == "XMR")
            or (provider in ("binance", "external_exchange") and asset in ("BTC", "USDT"))):
        raise ValueError("Destino no admitido; XMR externo o intención BTC/USDT tras conversión.")
    rewards, costs = data["reward_batches"], data["cost_study"]
    reward_report = cost_report = None
    if rewards is not None:
        reward_report = reconcile_batches(rewards)
        expected = "synthetic" if data["source"] == "synthetic" else "operator_imported"
        if reward_report["source"] != expected or reward_report["scope_label"] != scope:
            raise ValueError("Origen o ámbito de recompensas no coincide con el plan.")
    if costs is not None:
        cost_report = analyze_cost(costs)
        expected = "synthetic" if data["source"] == "synthetic" else "operator_declared_external_meter"
        if cost_report["source"] != expected:
            raise ValueError("Origen de costos no coincide con el plan.")
    return {"schema": 1, "app_version": __version__, "source": data["source"],
            "wallet_scope": scope, "payout_coin": "XMR", "payout_network": "monero_mainnet",
            "payout_address_checksum_valid": fingerprint is not None,
            "payout_address_sha256": fingerprint, "wallet_ownership_verified": False,
            "destination_intent": {"provider": provider, "asset": asset,
                                   "conversion_required": asset != "XMR",
                                   "network_verified": False, "provider_verified": False},
            "reward_report": reward_report, "cost_report": cost_report,
            "wallet_balance_xmr": None, "verified_profit_cop": None,
            "funds_moved": False, "custody": False, "operational_authorization": False,
            "limitations": "Plan local. Checksum no prueba propiedad ni validez de claves. "
                           "Ámbito de recompensas declarado, no verificado. Costos y pagos separados: "
                           "no se demuestra período común ni beneficio realizado. Sin API, firma, "
                           "conversión, depósito, verificación on-chain ni autorización de minería."}


def load(path=None):
    if path is None:
        return analyze(example())
    raw = read_bounded(path, 850_000)
    return analyze(strict_json(raw.decode("utf-8")))
