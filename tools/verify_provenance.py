"""Verify an internal native delivery using trusted GitHub CLI and local hashes.

This development/reviewer tool never extracts or executes delivered programs.
GitHub CLI must be independently trusted and available on PATH.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.release_governance import verify, read_metadata, inspect_file, MAX_ARCHIVE, MAX_METADATA
from obelisco.validation import strict_json

REPO="VladPhil92/Obelisco-Cypto-Mining"
WORKFLOW=REPO+"/.github/workflows/native-distribution.yml"
PREDICATE="https://slsa.dev/provenance/v1"
METADATA=("native-manifest.json","native-inventory.json","release-governance.json","SHA256SUMS")

def command(gh,path,commit):
    return [str(gh),"attestation","verify",str(path),
            "--hostname","github.com","--repo",REPO,"--signer-workflow",WORKFLOW,
            "--source-ref","refs/heads/main","--source-digest",commit,
            "--predicate-type",PREDICATE,"--deny-self-hosted-runners","--format","json"]

def matched_subject(raw,digest):
    if len(raw)>2*1024*1024:
        raise ValueError("Respuesta de verificación demasiado grande.")
    result=strict_json(raw.decode("utf-8"))
    if not isinstance(result,list) or not result:
        raise ValueError("No hay atestaciones verificadas.")
    for item in result:
        if not isinstance(item,dict):
            continue
        verification=item.get("verificationResult")
        if not isinstance(verification,dict):
            continue
        statement=verification.get("statement")
        if not isinstance(statement,dict) or statement.get("predicateType")!=PREDICATE:
            continue
        subjects=statement.get("subject")
        if not isinstance(subjects,list):
            continue
        for subject in subjects:
            if isinstance(subject,dict) and isinstance(subject.get("digest"),dict):
                if subject["digest"].get("sha256")==digest:
                    return True
    raise ValueError("La respuesta no contiene la huella esperada del archivo.")

def verify_delivery(directory,version,commit,manifest_sha256):
    if not isinstance(commit,str) or not re.fullmatch(r"[a-f0-9]{40}",commit):
        raise ValueError("Se requiere el commit completo de compilación.")
    if not isinstance(manifest_sha256,str) or not re.fullmatch(r"[a-f0-9]{64}",manifest_sha256):
        raise ValueError("Se requiere la huella esperada del manifiesto.")
    root=Path(directory).expanduser()
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Directorio de entrega inválido.")
    root=root.resolve()
    local=verify(root,version,commit,manifest_sha256)
    manifest,actual=read_metadata(root/"native-manifest.json")
    if actual!=manifest_sha256:
        raise ValueError("El manifiesto cambió.")
    archive=manifest["archive"]
    if not isinstance(archive,str) or not re.fullmatch(r"obelisco-analysis-[a-zA-Z0-9_.-]+(?:\.zip|\.tar\.gz)",archive):
        raise ValueError("Nombre de archivo inesperado.")
    names=(archive,*METADATA)
    def snapshot():
        if {p.name for p in root.iterdir()}!=set(names):
            raise ValueError("Archivos de entrega inesperados.")
        return {n:inspect_file(root/n,MAX_ARCHIVE if n==archive else MAX_METADATA)
                for n in names}
    before=snapshot()
    if before["native-manifest.json"][1]!=manifest_sha256 or before[archive][1]!=manifest["sha256"]:
        raise ValueError("Archivos modificados antes de la verificación.")
    found=shutil.which("gh")
    if found is None:
        raise ValueError("Instala y verifica GitHub CLI por separado.")
    gh=Path(found).resolve()
    if gh.is_relative_to(root):
        raise ValueError("No se permite ejecutar GitHub CLI desde el paquete descargado.")
    env=dict(os.environ)
    env.pop("GH_DEBUG",None)
    env.update(GH_PROMPT_DISABLED="1",GH_NO_UPDATE_NOTIFIER="1",
               GH_NO_EXTENSION_UPDATE_NOTIFIER="1",GH_HOST="github.com")
    evidence=[]
    # A neutral directory avoids running the verifier from the downloaded bundle.
    with TemporaryDirectory(prefix="obelisco-verify-") as cwd:
        for name in names:
            result=subprocess.run(command(gh,root/name,commit),cwd=cwd,env=env,
                                  stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL,timeout=90,check=False)
            if result.returncode!=0:
                raise ValueError("No se pudo verificar la atestación de "+name+".")
            matched_subject(result.stdout,before[name][1])
            evidence.append({"name":name,"bytes":before[name][0],"sha256":before[name][1],
                             "attestation_verified_by_gh":True})
    if snapshot()!=before:
        raise ValueError("La entrega cambió durante la verificación.")
    verify(root,version,commit,manifest_sha256)
    return {"schema":1,"version":version,"source_commit":commit,
            "repository":REPO,"signer_workflow":WORKFLOW,"source_ref":"refs/heads/main",
            "predicate_type":PREDICATE,"integrity_verified":local["integrity_verified"],
            "repository_workflow_provenance_verified":True,"verified_files":evidence,
            "publisher_personal_identity_verified":False,"native_code_signature_verified":False,
            "independent_security_review_completed":False,"public_release_authorized":False,
            "operational_authorization":False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--version",required=True)
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--manifest-sha256",required=True)
    args=parser.parse_args(argv)
    try:
        result=verify_delivery(args.directory,args.version,args.source_commit,args.manifest_sha256)
    except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired) as exc:
        parser.exit(2,"Provenance verification failed: "+str(exc)+"\n")
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
