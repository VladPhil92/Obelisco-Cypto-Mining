"""Bounded strict JSON for local configuration and data."""
import json
import math
import os
import stat
from pathlib import Path

def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Clave JSON duplicada.")
        result[key] = value
    return result

def _constant(value):
    raise ValueError("Constante JSON no finita.")

def _float(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Número JSON no finito.")
    return result

def _int(value):
    if len(value.lstrip("-")) > 64:
        raise ValueError("Entero JSON demasiado grande.")
    return int(value)

def strict_json(text):
    try:
        return json.loads(text, object_pairs_hook=_unique, parse_constant=_constant,
                          parse_float=_float, parse_int=_int)
    except (RecursionError, UnicodeError, OverflowError) as exc:
        raise ValueError("JSON inválido o demasiado complejo.") from exc

def read_json(path, max_bytes):
    path = Path(path).expanduser()
    if not path.is_file():
        raise ValueError("Se requiere archivo regular.")
    with path.open("rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
            raise ValueError("Archivo inválido o demasiado grande.")
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError("Archivo demasiado grande.")
    return strict_json(raw.decode("utf-8"))
