"""Build evidence and read-only verification of internal native distributions."""
import argparse
import hashlib
import hmac
import importlib.metadata as metadata
import json
import os
import platform
import posixpath
import re
import stat
import sys
from pathlib import Path
from obelisco.validation import strict_json

HEX=re.compile(r"[0-9a-f]{64}")
VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+rc[0-9]+")
MAX_ARCHIVE=1024**3
MAX_METADATA=16*1024**2
GATES=("owner_license_decision","bundled_license_review","complete_component_sbom",
       "independent_security_review","codeql_alert_review","authenticated_provenance",
       "digital_signature","clean_machine_validation","physical_validation")
TOOLS=("pyinstaller","pyinstaller-hooks-contrib","setuptools","wheel","packaging",
       "altgraph","pefile","pywin32-ctypes")

def inspect_file(path,limit):
    path=Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected regular artifact.")
    h=hashlib.sha256()
    count=0
    with path.open("rb") as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0<info.st_size<=limit:
            raise ValueError("Artifact size outside bounds.")
        for block in iter(lambda:stream.read(1024*1024),b""):
            count+=len(block)
            if count>info.st_size:
                raise ValueError("Artifact size changed.")
            h.update(block)
    if count!=info.st_size:
        raise ValueError("Artifact size changed.")
    return count,h.hexdigest()

def read_metadata(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected regular metadata.")
    with path.open("rb") as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0<info.st_size<=MAX_METADATA:
            raise ValueError("Metadata size outside bounds.")
        raw=stream.read(MAX_METADATA+1)
    if len(raw)!=info.st_size:
        raise ValueError("Metadata size changed.")
    return strict_json(raw.decode("utf-8")),hashlib.sha256(raw).hexdigest()

def collect(entries,version):
    """Actual build environment metadata; not evidence of bundle membership."""
    distributions=[]
    for name in TOOLS:
        try:
            d=metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        m=d.metadata
        notices=[]
        for p in d.files or []:
            if any(word in p.name.lower() for word in ("license","licence","notice","copying")):
                notices.append(str(p))
        distributions.append({"name":name,"version":d.version,
            "declared_license_expression":m.get("License-Expression"),
            "declared_license":m.get("License"),
            "declared_license_classifiers":[x for x in m.get_all("Classifier",[]) if x.startswith("License ::")],
            "metadata_notice_paths":sorted(notices),"bundle_membership":"not_established"})
    notices=[e["path"] for e in entries if e["type"]=="file" and any(
        word in Path(e["path"]).name.lower() for word in ("license","licence","notice","copying"))]
    binary_paths=[e["path"] for e in entries if e["type"]=="file" and (
        Path(e["path"]).suffix.lower() in (".dll",".pyd",".exe",".so",".dylib")
        or ".so." in Path(e["path"]).name or e["path"]=="Obelisco")]
    return {"schema":1,"version":version,"scope":"internal_analysis_candidate",
            "source_commit":os.environ.get("GITHUB_SHA"),
            "build_environment":{"python":platform.python_version(),"python_implementation":platform.python_implementation(),
                "system":platform.system(),"architecture":platform.machine(),
                "platform":platform.platform(),"build_tools":distributions},
            "bundle_file_count":sum(e["type"]=="file" for e in entries),
            "binary_file_candidates":sorted(binary_paths),"bundle_notice_candidates":sorted(notices),
            "review_gates":{k:"pending" for k in GATES},
            "public_release_authorized":False,"operational_authorization":False,
            "limitations":"Metadata and filenames are review leads, not license clearance, component SBOM, binary provenance, or proof of complete notices."}

def validate_inventory(entries,system):
    """Validate inventory structure, without extracting or executing the archive."""
    if not isinstance(entries,list) or not 0<len(entries)<=20000:
        raise ValueError("Unexpected inventory entries.")
    seen=set()
    regular=[]
    for e in entries:
        if not isinstance(e,dict) or e.get("type") not in ("file","symlink"):
            raise ValueError("Unexpected inventory entry.")
        name=e.get("path")
        if (not isinstance(name,str) or not 1<=len(name)<=1024 or "\\" in name
                or ":" in name or any(ord(c)<32 for c in name)
                or any(part in ("",".","..") for part in name.split("/"))):
            raise ValueError("Invalid inventory path.")
        key=name.casefold() if system=="Windows" else name
        if key in seen:
            raise ValueError("Duplicate inventory path.")
        seen.add(key)
        if e["type"]=="file":
            if (set(e)!={"path","type","bytes","sha256"} or type(e["bytes"]) is not int
                    or not 0<=e["bytes"]<=MAX_ARCHIVE
                    or not isinstance(e["sha256"],str) or not HEX.fullmatch(e["sha256"])):
                raise ValueError("Invalid inventory file.")
            regular.append(e)
        else:
            target=e.get("target")
            if (system=="Windows" or set(e)!={"path","type","target"}
                    or not isinstance(target,str) or not 1<=len(target)<=1024
                    or "\\" in target or ":" in target or target.startswith("/")
                    or any(ord(c)<32 for c in target)):
                raise ValueError("Invalid inventory link.")
            resolved=posixpath.normpath(posixpath.join(posixpath.dirname(name),target))
            if resolved==".." or resolved.startswith("../"):
                raise ValueError("External inventory link.")
    return regular

def verify(directory,version,commit=None,manifest_sha256=None):
    """Verify bytes only; never unpack or execute native artifacts."""
    if not isinstance(version,str) or not VERSION.fullmatch(version):
        raise ValueError("Exact candidate version required.")
    if commit is not None and not re.fullmatch(r"[a-f0-9]{40}",commit):
        raise ValueError("Invalid expected commit.")
    if manifest_sha256 is not None and not HEX.fullmatch(manifest_sha256):
        raise ValueError("Invalid expected manifest digest.")
    root=Path(directory)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected artifact directory.")
    m,mhash=read_metadata(root/"native-manifest.json")
    if not isinstance(m,dict) or type(m.get("schema")) is not int or m["schema"]!=1 or m.get("version")!=version:
        raise ValueError("Unexpected native manifest.")
    if manifest_sha256 is not None and not hmac.compare_digest(mhash,manifest_sha256):
        raise ValueError("Manifest digest mismatch.")
    if commit is not None and m.get("source_commit")!=commit:
        raise ValueError("Declared source commit mismatch.")
    if (m.get("mode")!="local_analysis_only" or m.get("signed") is not False
            or m.get("operational_authorization") is not False
            or any(m.get(key) is not True for key in
                ("archive_roundtrip_passed","delivery_install_remove_passed","gui_smoke_passed"))):
        raise ValueError("Incomplete or unexpected native acceptance scope.")
    if version.startswith("1.0.0rc") and int(version.split("rc")[1])>=11 and m.get("delivery_gui_smoke_passed") is not True:
        raise ValueError("Missing graphical delivery acceptance.")
    if version.startswith("1.0.0rc") and int(version.split("rc")[1])>=12:
        metrics=m.get("smoke_metrics")
        p=metrics.get("gui_runtime_profile") if isinstance(metrics,dict) else None
        if (not isinstance(p,dict) or p.get("scope")!="native_gui_check_process_only"
                or not isinstance(p.get("runs"),list) or len(p["runs"])!=3
                or p.get("physical_energy_measured") is not False
                or p.get("mining_performed") is not False
                or type(p.get("median_wall_ms")) not in (int,float) or p["median_wall_ms"]<=0
                or type(p.get("rss_sampled_runs")) is not int or not 0<=p["rss_sampled_runs"]<=3):
            raise ValueError("Missing native runtime profile.")
    if version.startswith("1.0.0rc") and int(version.split("rc")[1])>=13:
        if (metrics.get("workspace_backup_roundtrip") is not True or metrics.get("workspace_preserved") is not True
                or type(metrics.get("analytical_modules_checked")) is not int or metrics["analytical_modules_checked"]!=12
                or metrics.get("gui_checked") is not True):
            raise ValueError("Missing workspace acceptance evidence.")
    if version.startswith("1.0.0rc") and int(version.split("rc")[1])>=15:
        if metrics.get("instrumentation_smoke_passed") is not True or metrics.get("local_acceptance_smoke_passed") is not True:
            raise ValueError("Missing instrumentation acceptance evidence.")
    if version.startswith("1.0.0rc") and int(version.split("rc")[1])>=16 and metrics.get("dashboard_gui_smoke_passed") is not True:
        raise ValueError("Missing dashboard graphical acceptance evidence.")
    if version.startswith("1.0.0rc") and int(version.split("rc")[1])>=17 and metrics.get("measurement_study_smoke_passed") is not True:
        raise ValueError("Missing measurement study acceptance evidence.")
    if version.startswith("1.0.0rc") and int(version.split("rc")[1])>=18 and metrics.get("cost_study_smoke_passed") is not True:
        raise ValueError("Missing cost study acceptance evidence.")
    system=m.get("platform")
    arch=m.get("architecture")
    if system not in ("Windows","Linux") or not isinstance(arch,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}",arch):
        raise ValueError("Invalid platform.")
    name="obelisco-analysis-"+version+"-"+system.lower()+"-"+arch.lower()+(".zip" if system=="Windows" else ".tar.gz")
    if m.get("archive")!=name:
        raise ValueError("Unexpected archive name.")
    expected={name,"native-manifest.json","native-inventory.json","release-governance.json","SHA256SUMS"}
    if {p.name for p in root.iterdir()}!=expected:
        raise ValueError("Unexpected or missing delivery files.")
    size,archive_hash=inspect_file(root/name,MAX_ARCHIVE)
    if type(m.get("bytes")) is not int or size!=m["bytes"] or archive_hash!=m.get("sha256"):
        raise ValueError("Archive integrity mismatch.")
    inv,ihash=read_metadata(root/"native-inventory.json")
    report,rhash=read_metadata(root/"release-governance.json")
    if ihash!=m.get("inventory_sha256") or rhash!=m.get("governance_sha256"):
        raise ValueError("Metadata integrity mismatch.")
    if (not isinstance(inv,dict) or type(inv.get("schema")) is not int or inv["schema"]!=1
            or inv.get("scope")!="generated_file_inventory_not_sbom" or not isinstance(inv.get("entries"),list)):
        raise ValueError("Unexpected inventory schema.")
    entries=inv["entries"]
    regular=validate_inventory(entries,system)
    if (any(type(e.get("bytes")) is not int or e["bytes"]<0 for e in regular)
            or len(regular)!=m.get("file_count") or sum(e["bytes"] for e in regular)!=m.get("uncompressed_file_bytes")):
        raise ValueError("Inventory totals mismatch.")
    if (not isinstance(report,dict) or type(report.get("schema")) is not int or report["schema"]!=1 or report.get("version")!=version
            or report.get("scope")!="internal_analysis_candidate" or report.get("source_commit")!=m.get("source_commit")
            or report.get("bundle_file_count")!=len(regular)
            or report.get("review_gates")!={k:"pending" for k in GATES}
            or report.get("public_release_authorized") is not False
            or report.get("operational_authorization") is not False):
        raise ValueError("Unexpected governance report.")
    index=root/"SHA256SUMS"
    if index.is_symlink() or not index.is_file():
        raise ValueError("Invalid checksum index.")
    with index.open("rb") as stream:
        raw=stream.read(32769)
    if len(raw)>32768:
        raise ValueError("Checksum index too large.")
    checks={}
    for line in raw.decode("ascii").splitlines():
        match=re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_.-]+)",line)
        if not match or match[2] in checks:
            raise ValueError("Invalid checksum entry.")
        checks[match[2]]=match[1]
    if checks!={name:archive_hash,"native-manifest.json":mhash,
                "native-inventory.json":ihash,"release-governance.json":rhash}:
        raise ValueError("Checksum index mismatch.")
    return {"version":version,"integrity_verified":True,"manifest_sha256":mhash,
            "external_manifest_digest_matched":manifest_sha256 is not None,
            "declared_commit_matched":commit is not None,"review_gates":report["review_gates"],
            "publisher_authenticated":False,"public_release_authorized":False,
            "operational_authorization":False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--version",required=True)
    parser.add_argument("--source-commit")
    parser.add_argument("--manifest-sha256")
    args=parser.parse_args(argv)
    try:
        print(json.dumps(verify(args.directory,args.version,args.source_commit,args.manifest_sha256),indent=2))
    except (OSError,ValueError,TypeError,KeyError) as exc:
        parser.exit(2,"Native verification failed: "+str(exc)+"\n")
    return 0

if __name__=="__main__":
    sys.exit(main())
