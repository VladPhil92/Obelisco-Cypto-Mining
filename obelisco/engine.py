import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from .validation import read_json
from .telemetry import sensor_from_config, SessionLog
from .safety import check, limits, supervise, stop
from .session import controlled_session


def require_public_pool_placeholder(config):
    # Legacy field accepted only as the public, non-secret protocol placeholder.
    # Do not propagate the caller's value to a file, arguments or logs.
    if config.get("password", "x") != "x":
        raise ValueError("Solo se admite el marcador público x; los pools con credenciales no son compatibles.")


def load_config(path):
    data = read_json(path, 65536)
    if not isinstance(data, dict):
        raise ValueError("La configuración debe ser un objeto JSON.")
    allowed = {"algorithm", "backend", "device", "binary", "sha256", "pool", "wallet",
               "tls_fingerprint", "password", "sensor", "safety", "baseline_wall_watts"}
    if set(data) - allowed:
        raise ValueError("Campos de configuración desconocidos.")
    require_public_pool_placeholder(data)
    return data


def checked_binary(config):
    path = Path(config.get("binary", "")).expanduser().resolve()
    expected = config.get("sha256", "")
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        raise ValueError("Configura un SHA-256 verificado del binario oficial.")
    if not path.is_file():
        raise ValueError("Ejecutable XMRig no encontrado.")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else _digest(stream)
    if actual.lower() != expected.lower():
        raise ValueError("SHA-256 incorrecto; no se ejecutará el archivo.")
    return str(path)


def _digest(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def miner_config(config, threads, mining):
    require_public_pool_placeholder(config)
    cores = os.cpu_count() or 1
    if type(threads) is not int or not 1 <= threads <= max(1, cores // 2):
        raise ValueError("Obelisco permite hasta la mitad de los hilos lógicos.")
    pools = []
    if mining:
        host = config.get("pool", "")
        wallet = config.get("wallet", "")
        fingerprint = config.get("tls_fingerprint", "")
        if not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9.-]+:[0-9]{1,5}", host):
            raise ValueError("Pool requerido: host:puerto (IPv4 o DNS).")
        if not 1 <= int(host.rsplit(":", 1)[1]) <= 65535:
            raise ValueError("Puerto inválido.")
        if not isinstance(wallet, str) or not re.fullmatch(r"4[1-9A-HJ-NP-Za-km-z]{94}", wallet):
            raise ValueError("Dirección XMR estándar de mainnet requerida (validación de formato, no checksum).")
        if not isinstance(fingerprint, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", fingerprint):
            raise ValueError("Huella TLS SHA-256 verificada del pool requerida.")
        pools.append({"coin": "monero", "url": host, "user": wallet,
                      "pass": "x", "tls": True, "tls-fingerprint": fingerprint})
    return {"autosave": False, "background": False, "watch": False,
            "http": {"enabled": False}, "randomx": {"rdmsr": False, "wrmsr": False},
            "cpu": {"enabled": True, "priority": 0, "yield": True, "huge-pages": False},
            "opencl": False, "cuda": False, "pools": pools}


def run(config, threads, seconds, mining=False, confirm=False):
    if config.get("algorithm", "randomx") != "randomx" or config.get("backend", "xmrig") != "xmrig" or config.get("device", "cpu") != "cpu":
        raise ValueError("Motor directo limitado a RandomX/XMRig CPU.")
    if confirm is not True:
        raise ValueError("Se requiere --confirm para ejecutar una carga CPU local autorizada.")
    if type(seconds) is not int or not 10 <= seconds <= 1800:
        raise ValueError("Duración permitida: 10 a 1800 segundos.")
    if type(mining) is not bool:
        raise ValueError("Modo de sesión inválido.")
    settings = miner_config(config, threads, mining)
    binary = checked_binary(config)
    limit, interval, power_limit = limits(config)
    sensor = sensor_from_config(config)
    initial = sensor.read()
    check(initial, limit, power_limit)
    log = SessionLog("results", threads, "mine" if mining else "benchmark",
                     config.get("baseline_wall_watts"))
    try:
        log.record(0, initial, "preflight")
        with tempfile.TemporaryDirectory(prefix="obelisco-") as directory:
            path = Path(directory) / "xmrig.json"
            # Configuration contains only public routing data and the literal
            # placeholder, never an operator-supplied pool credential.
            # Exclusive creation; owner-only mode on POSIX. Windows ACLs
            # follow the temporary directory; this is not a secure vault.
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(settings, stream)
            args = [binary, "--config=" + str(path), "--threads=" + str(threads)]
            if not mining:
                args.append("--bench=1M")
            def preflight():
                check(sensor.read(), limit, power_limit)
            def launch():
                print(f"Sesión local visible. Registro: {log.path}. Ctrl+C para detener.", flush=True)
                return subprocess.Popen(args, cwd=directory, shell=False)
            return controlled_session(log, preflight, launch,
                                      lambda process: supervise(process, sensor, log, seconds, limit,
                                                                interval, power_limit), stop)
    finally:
        log.close()
