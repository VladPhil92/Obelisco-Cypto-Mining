"""Bounded strict JSON for local configuration and data."""
import csv
import io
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

def _depth_limit(text, maximum=64):
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            if depth > maximum:
                raise ValueError("Profundidad JSON excedida.")
        elif char in "]}":
            depth -= 1
            if depth < 0:
                raise ValueError("JSON inválido.")

def strict_json(text):
    if not isinstance(text, str):
        raise ValueError("Se requiere texto JSON.")
    _depth_limit(text)
    try:
        return json.loads(text, object_pairs_hook=_unique, parse_constant=_constant,
                          parse_float=_float, parse_int=_int)
    except (RecursionError, UnicodeError, OverflowError) as exc:
        raise ValueError("JSON inválido o demasiado complejo.") from exc

def read_bounded(path, max_bytes):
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
    return raw


def read_json(path, max_bytes):
    return strict_json(read_bounded(path, max_bytes).decode("utf-8"))

def csv_rows(path, fields, max_rows=2000, max_bytes=2_000_000):
    text = read_bounded(path, max_bytes).decode("utf-8")
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if reader.fieldnames is None or len(reader.fieldnames) != len(fields) or set(reader.fieldnames) != set(fields):
            raise ValueError("Cabecera CSV inválida o duplicada.")
        for index, row in enumerate(reader):
            if index >= max_rows:
                raise ValueError("Demasiadas filas CSV.")
            if None in row or any(value is None for value in row.values()):
                raise ValueError("Número de columnas CSV inválido.")
            yield row
    except csv.Error as exc:
        raise ValueError("CSV inválido.") from exc
