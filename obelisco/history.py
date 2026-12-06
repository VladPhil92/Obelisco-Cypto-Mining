"""Versioned local SQLite experiment history, no network or credential storage."""
import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from .workbench import TASKS
from .validation import strict_json

MAX_REPORT = 8_000_000

class History:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("Versión de historial no compatible.")
            db.execute("""CREATE TABLE IF NOT EXISTS reports (
                id TEXT PRIMARY KEY, created TEXT NOT NULL, task TEXT NOT NULL,
                source TEXT NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL)""")
            db.execute("PRAGMA user_version=1")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, report):
        if (not isinstance(report, dict) or report.get("task") not in TASKS
                or report.get("operational_authorization") is not False
                or not isinstance(report.get("source"), str)):
            raise ValueError("Informe no válido.")
        payload = json.dumps(report, ensure_ascii=False, allow_nan=False,
                             sort_keys=True, separators=(",", ":"))
        raw = payload.encode("utf-8")
        if len(raw) > MAX_REPORT:
            raise ValueError("Informe demasiado grande.")
        key = uuid4().hex
        digest = hashlib.sha256(raw).hexdigest()
        with self.connection() as db:
            db.execute("INSERT INTO reports VALUES (?,?,?,?,?,?)",
                       (key, datetime.now(timezone.utc).isoformat(), report["task"],
                        report["source"], digest, payload))
        return key

    def list(self, limit=100):
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("Límite inválido.")
        with self.connection() as db:
            rows = db.execute("SELECT id,created,task,source,digest FROM reports ORDER BY created DESC,id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(zip(("id","created","task","source","digest"), row)) for row in rows]

    def get(self, key):
        with self.connection() as db:
            row = db.execute("SELECT payload,digest FROM reports WHERE id=?", (key,)).fetchone()
        if row is None:
            raise ValueError("Informe no encontrado.")
        payload, digest = row
        raw = payload.encode("utf-8")
        if len(raw) > MAX_REPORT or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Informe dañado o modificado.")
        report = strict_json(payload)
        if (not isinstance(report, dict) or report.get("task") not in TASKS
                or report.get("operational_authorization") is not False
                or not isinstance(report.get("source"), str) or not isinstance(report.get("result"), dict)):
            raise ValueError("Esquema de informe no válido.")
        return report
