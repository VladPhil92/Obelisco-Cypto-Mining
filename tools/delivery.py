"""Explicit per-user delivery of a trusted extracted analysis bundle.

Run from a reviewed source checkout. No elevation, network, process execution,
registry changes, startup entries, or automatic installation.
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import shutil
import stat
from pathlib import Path
from obelisco.validation import read_bounded, strict_json

VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+rc[0-9]+")
MAX_FILES = 20000
MAX_BYTES = 1024**3

def tree_inventory(directory):
    root = Path(directory)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Se requiere una carpeta regular de programa.")
    root = root.resolve()
    entries = []
    total = 0
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if len(entries) >= MAX_FILES:
            raise ValueError("Inventario demasiado grande.")
        if path.is_symlink():
            target = os.readlink(path)
            if Path(target).is_absolute() or not path.resolve(strict=True).is_relative_to(root):
                raise ValueError("Enlace externo o absoluto.")
            entries.append({"path":name,"type":"symlink","target":target})
        elif getattr(path,"is_junction",lambda:False)():
            raise ValueError("No se admiten junctions.")
        elif path.is_file():
            info=path.stat()
            total+=info.st_size
            if total>MAX_BYTES or not stat.S_ISREG(info.st_mode):
                raise ValueError("Archivo o tamaño no permitido.")
            h=hashlib.sha256()
            count=0
            with path.open("rb") as stream:
                for block in iter(lambda:stream.read(1024*1024),b""):
                    count+=len(block)
                    if count>info.st_size:
                        raise ValueError("Archivo modificado durante la lectura.")
                    h.update(block)
            if count!=info.st_size:
                raise ValueError("Archivo modificado durante la lectura.")
            entries.append({"path":name,"type":"file","bytes":count,"sha256":h.hexdigest()})
        elif not path.is_dir():
            raise ValueError("Entrada no permitida.")
    return entries

def read_inventory(path,expected_sha256):
    if not isinstance(expected_sha256,str) or not re.fullmatch(r"[a-f0-9]{64}",expected_sha256):
        raise ValueError("Se requiere una huella SHA-256 de procedencia confiable.")
    raw=read_bounded(path,8*1024*1024)
    if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),expected_sha256):
        raise ValueError("Huella del inventario no coincide.")
    data=strict_json(raw.decode("utf-8"))
    if (not isinstance(data,dict) or set(data)!={"schema","scope","entries"}
            or type(data["schema"]) is not int or data["schema"]!=1
            or data["scope"]!="generated_file_inventory_not_sbom"
            or not isinstance(data["entries"],list) or not 0<len(data["entries"])<=MAX_FILES):
        raise ValueError("Inventario no válido.")
    # Never interpret paths supplied by the inventory. Compare to a local walk.
    return data["entries"]

def verify(directory,entries):
    actual=tree_inventory(directory)
    if actual!=entries:
        raise ValueError("El contenido difiere del inventario confiable.")
    names={entry["path"] for entry in actual if entry["type"]=="file"}
    launcher="Obelisco.exe" if os.name=="nt" else "Obelisco"
    if launcher not in names or "START_HERE.txt" not in names:
        raise ValueError("No es un paquete Obelisco para este sistema.")
    return actual

def destination(parent,version):
    if not isinstance(version,str) or not VERSION.fullmatch(version):
        raise ValueError("Versión candidata no válida.")
    parent=Path(parent).expanduser()
    if parent.is_symlink() or not parent.is_dir():
        raise ValueError("Selecciona una carpeta existente, no un enlace.")
    return parent.resolve()/("Obelisco-"+version)

def install(source,parent,version,entries):
    source=Path(source)
    verify(source,entries)
    target=destination(parent,version)
    src=source.resolve()
    if target.is_relative_to(src) or src.is_relative_to(target):
        raise ValueError("Origen y destino deben estar separados.")
    # Exclusive directory creation refuses existing installations and files.
    target.mkdir(exist_ok=False)
    # Failure leaves a clearly identified partial directory for manual inspection.
    shutil.copytree(source,target,symlinks=True,dirs_exist_ok=True)
    verify(target,entries)
    return {"installed":str(target),"mode":"local_analysis_only",
            "operational_authorization":False,"publisher_authenticated":False}

def remove(parent,version,entries):
    target=destination(parent,version)
    actual=verify(target,entries)
    # No recursive deletion of arbitrary folders. Remove only verified entries.
    # User-created or changed files cause verification to fail before deletion.
    for entry in actual:
        path=target/entry["path"]
        path.unlink()
    directories=[p for p in target.rglob("*") if p.is_dir() and not p.is_symlink()]
    for path in sorted(directories,key=lambda p:len(p.parts),reverse=True):
        try:
            path.rmdir()
        except OSError:
            pass
    try:
        target.rmdir()
    except OSError:
        pass
    return {"program_files_removed":True,"directory_remaining":target.exists(),
            "workspace_touched":False,"operational_authorization":False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory",type=Path,required=True)
    parser.add_argument("--inventory-sha256",required=True)
    parser.add_argument("--version",required=True)
    commands=parser.add_subparsers(dest="command",required=True)
    check=commands.add_parser("verify")
    check.add_argument("source",type=Path)
    setup=commands.add_parser("install")
    setup.add_argument("source",type=Path)
    setup.add_argument("parent",type=Path)
    uninstall=commands.add_parser("remove")
    uninstall.add_argument("parent",type=Path)
    uninstall.add_argument("--confirm",action="store_true",required=True)
    args=parser.parse_args(argv)
    try:
        entries=read_inventory(args.inventory,args.inventory_sha256)
        if args.command=="verify":
            result={"files_verified":len(verify(args.source,entries)),
                    "publisher_authenticated":False,"operational_authorization":False}
        elif args.command=="install":
            result=install(args.source,args.parent,args.version,entries)
        else:
            result=remove(args.parent,args.version,entries)
    except (OSError,ValueError,TypeError,RuntimeError) as exc:
        parser.exit(2,"Delivery failed: "+str(exc)+"\n")
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
