"""Read-only packaging and local release readiness diagnostics."""
import hashlib
import importlib.util
import platform
import sqlite3
from importlib.resources import files
from . import __version__

def assess():
    root=files("obelisco").joinpath("web_assets")
    names=("index.html","style.css","app.js","brand-gold.webp")
    contents={name:root.joinpath(name).read_bytes() if root.joinpath(name).is_file() else None for name in names}
    assets={name:len(data) if data is not None else None for name,data in contents.items()}
    hashes={name:hashlib.sha256(data).hexdigest() if data is not None else None for name,data in contents.items()}
    total=sum(v for v in assets.values() if v is not None)
    return {"version":__version__,"platform":platform.system(),"python":platform.python_version(),
            "sqlite_version":sqlite3.sqlite_version,"tkinter_import_available":importlib.util.find_spec("tkinter") is not None,
            "web_assets_bytes":assets,"web_assets_sha256":hashes,"total_web_assets_bytes":total,
            "static_asset_budget_pass":all(v is not None for v in assets.values()) and total<100*1024,
            "physical_hardware_validated":False,"installer_signed":False,"wallet_custody":False,
            "operational_authorization":False,
            "notes":"Diagnóstico de empaquetado, no prueba de rendimiento, seguridad completa ni autorización."}
