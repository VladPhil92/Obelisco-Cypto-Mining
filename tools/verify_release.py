"""Standalone, read-only verifier. Run from a trusted checkout, not the download."""
import argparse
import hashlib
import hmac
import json
import re
import stat
from pathlib import Path

MAX_FILE=5_000_000
HEX=re.compile(r"[0-9a-f]{64}")
VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+rc[0-9]+")

def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest key.")
        result[key]=value
    return result

def bounded(path,limit=MAX_FILE):
    if path.is_symlink():
        raise ValueError("Symbolic link is not a release file.")
    info=path.stat()
    if not stat.S_ISREG(info.st_mode) or not 0<info.st_size<=limit:
        raise ValueError("Invalid release file size or type.")
    with path.open("rb") as stream:
        data=stream.read(limit+1)
    if not data or len(data)>limit:
        raise ValueError("Release file outside bounds.")
    return data

def digest(data):
    return hashlib.sha256(data).hexdigest()

def verify(directory,version,expected_manifest_sha256=None,expected_source_commit=None):
    if not isinstance(version,str) or not VERSION.fullmatch(version):
        raise ValueError("Exact candidate version required.")
    if expected_manifest_sha256 is not None and not HEX.fullmatch(expected_manifest_sha256):
        raise ValueError("Invalid expected manifest digest.")
    if expected_source_commit is not None and not re.fullmatch(r"[0-9a-f]{40}",expected_source_commit):
        raise ValueError("Invalid expected commit.")
    root=Path(directory)
    expected={"obelisco-analysis-"+version+".pyz",
              "obelisco_analysis-"+version+"-py3-none-any.whl",
              "sbom.cdx.json","START_HERE.txt"}
    if {p.name for p in root.iterdir()} != expected|{"manifest.json","SHA256SUMS"}:
        raise ValueError("Unexpected or missing release file.")
    raw=bounded(root/"manifest.json",32768)
    manifest_hash=digest(raw)
    if expected_manifest_sha256 is not None and not hmac.compare_digest(manifest_hash,expected_manifest_sha256):
        raise ValueError("Manifest differs from externally supplied digest.")
    manifest=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    if (not isinstance(manifest,dict)
            or set(manifest)!={"schema","version","mode","signed","source_commit","artifacts"}
            or type(manifest["schema"]) is not int or manifest["schema"]!=2
            or manifest["version"]!=version or manifest["mode"]!="local_analysis_only"
            or manifest["signed"] is not False):
        raise ValueError("Invalid manifest schema or scope.")
    commit=manifest["source_commit"]
    if commit is not None and (not isinstance(commit,str) or not re.fullmatch(r"[0-9a-f]{40}",commit)):
        raise ValueError("Invalid declared source commit.")
    if expected_source_commit is not None and commit!=expected_source_commit:
        raise ValueError("Declared source commit mismatch.")
    items=manifest["artifacts"]
    if not isinstance(items,list) or len(items)!=len(expected):
        raise ValueError("Invalid artifact count.")
    observed={}
    for item in items:
        if (not isinstance(item,dict) or set(item)!={"file","bytes","sha256"}
                or not isinstance(item["file"],str) or item["file"] not in expected
                or item["file"] in observed or type(item["bytes"]) is not int
                or not 0<item["bytes"]<=MAX_FILE or not isinstance(item["sha256"],str)
                or not HEX.fullmatch(item["sha256"])):
            raise ValueError("Invalid or duplicate artifact entry.")
        data=bounded(root/item["file"])
        actual=digest(data)
        if len(data)!=item["bytes"] or not hmac.compare_digest(actual,item["sha256"]):
            raise ValueError("Artifact integrity mismatch: "+item["file"])
        observed[item["file"]]=actual
    checksums={}
    for line in bounded(root/"SHA256SUMS",32768).decode("ascii").splitlines():
        match=re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_.-]+)",line)
        if not match or match[2] in checksums:
            raise ValueError("Invalid checksum index.")
        checksums[match[2]]=match[1]
    if checksums!={**observed,"manifest.json":manifest_hash}:
        raise ValueError("Checksum index mismatch.")
    return {"schema":1,"version":version,"files_verified":len(observed),
            "manifest_sha256":manifest_hash,"declared_source_commit":commit,
            "external_digest_matched":expected_manifest_sha256 is not None,
            "declared_commit_matched":expected_source_commit is not None,
            "signature_verified":False,"publisher_authenticated":False,
            "operational_authorization":False,
            "limitations":"Integrity comparison only; externally supplied digest trust depends on its source. No executable was run."}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--version",required=True)
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--source-commit")
    args=parser.parse_args(argv)
    try:
        result=verify(args.directory,args.version,args.manifest_sha256,args.source_commit)
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        parser.exit(2,"Verification failed: "+str(exc)+"\n")
    print(json.dumps(result,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
