"""Versioned local SQLite experiment history, no network or credential storage."""
import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from .workbench import TASKS
from .validation import strict_json

MAX_REPORT = 8_000_000
RECENT_INDEX = "reports_recent_idx"

def validate_report(report):
    if (not isinstance(report, dict) or set(report) != {"schema", "app_version", "task", "source",
            "input_file_sha256", "operational_authorization", "result"}
            or type(report["schema"]) is not int or report["schema"] != 1
            or not isinstance(report["task"], str) or report["task"] not in TASKS
            or report["operational_authorization"] is not False
            or not isinstance(report["source"], str) or not 1 <= len(report["source"]) <= 128
            or not isinstance(report["app_version"], str) or not 1 <= len(report["app_version"]) <= 64
            or not isinstance(report["result"], dict)):
        raise ValueError("Esquema de informe no válido.")
    digest = report["input_file_sha256"]
    if digest is not None and (not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)):
        raise ValueError("Huella de entrada inválida.")
    if (TASKS[report["task"]][1] is not None) != (digest is not None):
        raise ValueError("Huella de entrada incompatible con la tarea.")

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
            # Only new databases receive the index. Existing v1 workspaces
            # remain compatible with RC29; logical restore creates a new indexed DB.
            if version==0:
                db.execute("CREATE INDEX IF NOT EXISTS reports_recent_idx ON reports(created DESC,id DESC)")
            db.execute("PRAGMA user_version=1")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            with db:
                yield db
        finally:
            db.close()

    def add(self, report):
        validate_report(report)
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
        if not isinstance(key, str) or not re.fullmatch(r"[a-f0-9]{32}", key):
            raise ValueError("ID de informe inválido.")
        with self.connection() as db:
            row = db.execute("""SELECT payload,digest,task,source FROM reports
                WHERE id=? AND typeof(payload)='text'
                AND length(CAST(payload AS BLOB))<=?
                AND length(digest)=64 AND length(task)<=64 AND length(source)<=128""",
                             (key, MAX_REPORT)).fetchone()
        if row is None:
            raise ValueError("Informe no encontrado.")
        payload, digest, task, source = row
        raw = payload.encode("utf-8")
        if len(raw) > MAX_REPORT or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Informe dañado o modificado.")
        report = strict_json(payload)
        validate_report(report)
        if report["task"] != task or report["source"] != source:
            raise ValueError("Metadatos del informe inconsistentes.")
        return report
