"""Explicit, bounded logical backup of local analysis workspace data.

No archive extraction, network, operational configuration or overwrite.
Close the workbench before exporting; files and SQLite are not a single transaction.
"""
import base64
import binascii
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from contextlib import closing
from datetime import datetime
from . import __version__
from .history import History, MAX_REPORT, RECENT_INDEX, validate_report
from .preferences import validate as validate_preferences
from .validation import read_bounded, strict_json

MAX_TOTAL=24*1024*1024
MAX_BACKUP=40*1024*1024
MAX_INPUT=2_000_000
MAX_FILES=100
MAX_REPORTS=500
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.(?:json|csv)",re.ASCII)
HEX=re.compile(r"[0-9a-f]{64}")
ID=re.compile(r"[0-9a-f]{32}")
RESERVED={"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}

def link(path):
    return path.is_symlink() or getattr(path,"is_junction",lambda:False)()

def root_for(path):
    p=Path(path).expanduser()
    if link(p) or not p.is_dir():
        raise ValueError("Se requiere un espacio de trabajo existente, sin enlaces.")
    return p.resolve()

def safe_name(name):
    return (isinstance(name,str) and NAME.fullmatch(name) is not None
            and name.split(".")[0].upper() not in RESERVED)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def validate_row(row):
    if not isinstance(row,dict) or set(row)!={"id","created","task","source","digest","payload"}:
        raise ValueError("Registro de historial inválido.")
    if not isinstance(row["id"],str) or not ID.fullmatch(row["id"]):
        raise ValueError("ID de historial inválido.")
    created=row["created"]
    if not isinstance(created,str) or len(created)>64 or datetime.fromisoformat(created).tzinfo is None:
        raise ValueError("Fecha de historial inválida.")
    payload=row["payload"]
    if not isinstance(payload,str):
        raise ValueError("Informe inválido.")
    raw=payload.encode("utf-8")
    if len(raw)>MAX_REPORT or not isinstance(row["digest"],str) or digest(raw)!=row["digest"]:
        raise ValueError("Informe dañado o demasiado grande.")
    report=strict_json(payload)
    validate_report(report)
    if report["task"]!=row["task"] or report["source"]!=row["source"]:
        raise ValueError("Metadatos inconsistentes.")
    return len(raw)

def read_history(root, payload_budget=None):
    if payload_budget is None:
        payload_budget=MAX_TOTAL
    if type(payload_budget) is not int or not 0<=payload_budget<=MAX_TOTAL:
        raise ValueError("Presupuesto de historial inválido.")
    folder=root/"results"
    path=folder/"history.sqlite3"
    if link(folder) or link(path):
        raise ValueError("No se admiten enlaces de historial.")
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size>MAX_BACKUP:
        raise ValueError("Base de datos fuera de límites.")
    # Read-only connection; never instantiate History against the source.
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=3)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        # Bound SQLite VM work; not a wall-clock timeout.
        remaining=10000
        def progress():
            nonlocal remaining
            remaining-=1
            return int(remaining<=0)
        db.set_progress_handler(progress,1000)
        db.execute("BEGIN")
        if db.execute("PRAGMA user_version").fetchone()[0]!=1:
            raise ValueError("Versión de historial no compatible.")
        objects=db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' LIMIT 3").fetchall()
        allowed={("table","reports"),("index",RECENT_INDEX)}
        if len(objects)!=len(set(objects)) or ("table","reports") not in objects or not set(objects)<=allowed:
            raise ValueError("Esquema de base de datos inesperado.")
        if ("index",RECENT_INDEX) in objects:
            indexes=db.execute("PRAGMA index_list(reports)").fetchall()
            known=[r for r in indexes if r[1]==RECENT_INDEX]
            columns_index=db.execute("PRAGMA index_xinfo(reports_recent_idx)").fetchall()
            key_columns=[(r[2],r[3],r[4]) for r in columns_index if r[5]]
            if len(known)!=1 or tuple(known[0][2:])!=(0,"c",0) or key_columns!=[("created",1,"BINARY"),("id",1,"BINARY")]:
                raise ValueError("Índice de historial inesperado.")
        columns=db.execute("PRAGMA table_info(reports)").fetchall()
        expected=[("id","TEXT",0,1)]+[(name,"TEXT",1,0) for name in
                   ("created","task","source","digest","payload")]
        if [(c[1],c[2].upper(),c[3],c[5]) for c in columns]!=expected or any(c[4] is not None for c in columns):
            raise ValueError("Columnas de historial inesperadas.")
        if db.execute("PRAGMA quick_check(1)").fetchone()!=("ok",):
            raise ValueError("SQLite detectó daños.")
        count,total=db.execute("SELECT count(*),coalesce(sum(length(CAST(payload AS BLOB))),0) FROM reports").fetchone()
        if count>MAX_REPORTS or total>payload_budget:
            raise ValueError("Historial fuera de límites de copia.")
        oversized=db.execute("""SELECT count(*) FROM reports WHERE
            typeof(payload)!='text' OR length(CAST(payload AS BLOB))>? OR
            typeof(id)!='text' OR length(id)!=32 OR
            typeof(created)!='text' OR length(created)>64 OR
            typeof(task)!='text' OR length(task)>64 OR
            typeof(source)!='text' OR length(source)>128 OR
            typeof(digest)!='text' OR length(digest)!=64""",(MAX_REPORT,)).fetchone()[0]
        if oversized:
            raise ValueError("Registros de historial fuera de límites.")
        rows=[]
        ids=set()
        for values in db.execute("SELECT id,created,task,source,digest,payload FROM reports ORDER BY id"):
            row=dict(zip(("id","created","task","source","digest","payload"),values))
            validate_row(row)
            if row['id'] in ids:
                raise ValueError("ID de historial duplicado.")
            ids.add(row['id'])
            rows.append(row)
        return rows

def validate(data):
    keys={"schema","app_version","scope","experiments","preferences","history"}
    if (not isinstance(data,dict) or set(data)!=keys or type(data["schema"]) is not int
            or data["schema"]!=1 or data["scope"]!="local_analysis_workspace"
            or not isinstance(data["app_version"],str) or not 1<=len(data["app_version"])<=64):
        raise ValueError("Formato de copia no compatible.")
    files=data["experiments"]
    if not isinstance(files,list) or len(files)>MAX_FILES:
        raise ValueError("Número de archivos inválido.")
    seen=set()
    decoded={}
    total=0
    for entry in files:
        if (not isinstance(entry,dict) or set(entry)!={"name","sha256","data"}
                or not safe_name(entry["name"]) or entry["name"].casefold() in seen
                or not isinstance(entry["sha256"],str) or not HEX.fullmatch(entry["sha256"])
                or not isinstance(entry["data"],str) or len(entry["data"])>4*((MAX_INPUT+2)//3)):
            raise ValueError("Entrada de archivo inválida.")
        try:
            raw=base64.b64decode(entry["data"],validate=True)
        except (ValueError,binascii.Error) as exc:
            raise ValueError("Codificación de archivo inválida.") from exc
        if len(raw)>MAX_INPUT or digest(raw)!=entry["sha256"]:
            raise ValueError("Archivo experimental dañado.")
        total+=len(raw)
        if total>MAX_TOTAL:
            raise ValueError("Copia fuera de límites.")
        seen.add(entry["name"].casefold())
        decoded[entry["name"]]=raw
    if data["preferences"] is not None:
        validate_preferences(data["preferences"])
    rows=data["history"]
    if rows is not None:
        if not isinstance(rows,list) or len(rows)>MAX_REPORTS:
            raise ValueError("Historial fuera de límites.")
        ids=set()
        for row in rows:
            total+=validate_row(row)
            if row["id"] in ids:
                raise ValueError("ID de historial duplicado.")
            ids.add(row["id"])
            if total>MAX_TOTAL:
                raise ValueError("Copia fuera de límites.")
    if total>MAX_TOTAL:
        raise ValueError("Copia fuera de límites.")
    return decoded

def collect(workspace):
    root=root_for(workspace)
    folder=root/"experiments"
    if link(folder) or (folder.exists() and not folder.is_dir()):
        raise ValueError("Directorio experimental no válido.")
    entries=[]
    total=0
    if folder.exists():
        for path in sorted(folder.iterdir()):
            if not safe_name(path.name):
                continue
            if link(path) or not path.is_file() or len(entries)>=MAX_FILES:
                raise ValueError("Archivo experimental no permitido.")
            raw=read_bounded(path,MAX_INPUT)
            total+=len(raw)
            if total>MAX_TOTAL:
                raise ValueError("Copia fuera de límites.")
            entries.append({"name":path.name,"sha256":digest(raw),"data":base64.b64encode(raw).decode("ascii")})
    pref=root/"desktop_preferences.json"
    if link(pref):
        raise ValueError("No se admiten enlaces de preferencias.")
    preferences=validate_preferences(strict_json(read_bounded(pref,4096).decode("utf-8"))) if pref.exists() else None
    data={"schema":1,"app_version":__version__,"scope":"local_analysis_workspace",
          "experiments":entries,"preferences":preferences,"history":read_history(root,MAX_TOTAL-total)}
    validate(data)
    return data

def export(workspace,output):
    root=root_for(workspace)
    target=Path(output).expanduser()
    if link(target) or target.resolve().is_relative_to(root):
        raise ValueError("La copia debe estar fuera del espacio original.")
    data=collect(root)
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"),sort_keys=True)
    raw=payload.encode("utf-8")
    envelope=json.dumps({"schema":1,"sha256":digest(raw),"payload":payload},
                        ensure_ascii=False,separators=(",",":")).encode("utf-8")
    if len(envelope)>MAX_BACKUP:
        raise ValueError("Copia serializada fuera de límites.")
    with target.open("xb") as stream:
        stream.write(envelope)
    return {"backup":str(target),"sha256":digest(envelope),"experiments":len(data["experiments"]),
            "reports":len(data["history"] or []),"operational_authorization":False}

def read_backup(path):
    path=Path(path).expanduser()
    if link(path):
        raise ValueError("No se admiten enlaces de copia.")
    raw=read_bounded(path,MAX_BACKUP)
    envelope=strict_json(raw.decode("utf-8"))
    if (not isinstance(envelope,dict) or set(envelope)!={"schema","sha256","payload"}
            or type(envelope["schema"]) is not int or envelope["schema"]!=1
            or not isinstance(envelope["payload"],str)
            or digest(envelope["payload"].encode("utf-8"))!=envelope["sha256"]):
        raise ValueError("Integridad de copia inválida.")
    data=strict_json(envelope["payload"])
    files=validate(data)
    return data,files,digest(raw)

def inspect(path):
    data,files,sha=read_backup(path)
    return {"schema":1,"source_app_version":data["app_version"],"backup_sha256":sha,
            "experiments":len(files),"reports":len(data["history"] or []),
            "preferences_present":data["preferences"] is not None,
            "publisher_authenticated":False,"operational_authorization":False}

def restore(path,workspace):
    data,files,sha=read_backup(path)
    target=Path(workspace).expanduser()
    if link(target):
        raise ValueError("Destino de restauración no permitido.")
    # Never merge or overwrite an existing directory, even if empty.
    target.mkdir(exist_ok=False)
    if files:
        folder=target/"experiments"
        folder.mkdir()
        for name,raw in files.items():
            with (folder/name).open("xb") as stream:
                stream.write(raw)
    if data["preferences"] is not None:
        with (target/"desktop_preferences.json").open("x",encoding="utf-8") as stream:
            json.dump(data["preferences"],stream,ensure_ascii=True)
    if data["history"] is not None:
        history=History(target/"results"/"history.sqlite3")
        with history.connection() as db:
            db.executemany("INSERT INTO reports VALUES (?,?,?,?,?,?)",
                [(r["id"],r["created"],r["task"],r["source"],r["digest"],r["payload"]) for r in data["history"]])
    return {"restored":str(target),"backup_sha256":sha,"experiments":len(files),
            "reports":len(data["history"] or []),"operational_authorization":False}

def check(workspace):
    rows=read_history(root_for(workspace))
    return {"history_present":rows is not None,"reports_checked":len(rows or []),
            "integrity":"passed" if rows is not None else "not_present",
            "operational_authorization":False}
