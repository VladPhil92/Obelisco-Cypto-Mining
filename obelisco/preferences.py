"""Local, non-operational desktop preferences. No credentials or execution settings."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from .validation import read_json
from .workbench import TASKS

def validate(data):
    if (not isinstance(data,dict) or set(data)!={"schema","initial_module"}
            or type(data["schema"]) is not int or data["schema"]!=1
            or not isinstance(data["initial_module"],str)
            or data["initial_module"] not in TASKS):
        raise ValueError("Preferencias inválidas.")
    return dict(data)

def path_for(workspace):
    return Path(workspace).expanduser().resolve()/"desktop_preferences.json"

def load(workspace):
    path=path_for(workspace)
    if path.is_symlink():
        raise ValueError("No se admiten enlaces para preferencias.")
    if not path.exists():
        return {"schema":1,"initial_module":"hardware"}
    return validate(read_json(path,4096))

def save(workspace,data):
    data=validate(data)
    path=path_for(workspace)
    if path.is_symlink():
        raise ValueError("No se admiten enlaces para preferencias.")
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,
                                prefix=".preferences-",delete=False) as stream:
            temp=Path(stream.name)
            json.dump(data,stream,ensure_ascii=True,indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp,path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return data
