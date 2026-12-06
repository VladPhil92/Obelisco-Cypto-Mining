"""Reviewer-only Windows signature screening; never sign or launch the candidate."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

from tools.delivery import read_inventory, tree_inventory
from tools.release_governance import validate_inventory
from obelisco.validation import strict_json

HEX = re.compile(r"[a-f0-9]{64}")
EXE = "Obelisco.exe"
# Fixed script. Candidate path is a literal environment value, not interpolated code.
SIGNATURE_QUERY = """
$ErrorActionPreference = 'Stop'
$s = Get-AuthenticodeSignature -LiteralPath $env:OBELISCO_REVIEW_FILE
$certHash = $null
if ($null -ne $s.SignerCertificate) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $certHash = [BitConverter]::ToString($sha.ComputeHash($s.SignerCertificate.RawData)).Replace('-','').ToLowerInvariant()
    } finally { $sha.Dispose() }
}
[ordered]@{status=$s.Status.ToString(); certificate_sha256=$certHash;
    timestamp_certificate_present=($null -ne $s.TimeStamperCertificate)} | ConvertTo-Json -Compress
"""


def hex_digest(value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError("Expected independently recorded lowercase SHA-256.")
    return value


def inventory_screen(root, reference, expected_exe):
    """All original files other than launcher must match. Not PE equivalence."""
    hex_digest(expected_exe)
    validate_inventory(reference, "Windows")
    actual = tree_inventory(root)
    validate_inventory(actual, "Windows")
    original = {e["path"]: e for e in reference}
    candidate = {e["path"]: e for e in actual}
    if set(original) != set(candidate) or EXE not in original or "START_HERE.txt" not in original:
        raise ValueError("Unexpected candidate file set.")
    if any(candidate[n] != original[n] for n in original if n != EXE):
        raise ValueError("Non-launcher file differs from reference.")
    if candidate[EXE]["sha256"] != expected_exe or original[EXE]["sha256"] == expected_exe:
        raise ValueError("Signed launcher digest differs or launcher unchanged.")
    return actual


def signature_screen(evidence, expected_certificate):
    hex_digest(expected_certificate)
    if (not isinstance(evidence, dict)
            or set(evidence) != {"status", "certificate_sha256", "timestamp_certificate_present"}
            or evidence["status"] != "Valid"
            or evidence["certificate_sha256"] != expected_certificate
            or evidence["timestamp_certificate_present"] is not True):
        raise ValueError("Signature, publisher certificate or timestamp check failed.")


def trusted_tool(path, root, expected_name):
    p = Path(path)
    if not p.is_absolute() or p.is_symlink() or not p.is_file():
        raise ValueError("Use an independently trusted absolute tool path.")
    p = p.resolve()
    if p.is_relative_to(root) or p.name.lower() != expected_name:
        raise ValueError("Unexpected verification tool.")
    return p


def query_signature(powershell, signtool, exe, workdir):
    env = dict(os.environ, OBELISCO_REVIEW_FILE=str(exe))
    # Run only independently trusted verification tools, never the candidate.
    result = subprocess.run([str(powershell), "-NoProfile", "-NonInteractive",
                             "-Command", SIGNATURE_QUERY], cwd=workdir, env=env,
                            capture_output=True, timeout=90, check=False)
    if result.returncode != 0 or len(result.stdout) > 65536:
        raise ValueError("Windows signature query failed.")
    evidence = strict_json(result.stdout.decode("utf-8-sig"))
    check = subprocess.run([str(signtool), "verify", "/pa", "/all", "/tw", str(exe)],
                           cwd=workdir, capture_output=True, timeout=90, check=False)
    if check.returncode != 0:
        raise ValueError("SignTool verification failed or warned.")
    return evidence


def review(root, reference, expected_exe, expected_certificate, signtool):
    if os.name != "nt":
        raise ValueError("Native Windows verification required.")
    root = Path(root).resolve(strict=True)
    before = inventory_screen(root, reference, expected_exe)
    # System PowerShell and SDK SignTool must be trusted by the reviewer separately.
    system = Path(os.environ["SystemRoot"]).resolve(strict=True)
    ps = trusted_tool(system / "System32/WindowsPowerShell/v1.0/powershell.exe", root, "powershell.exe")
    st = trusted_tool(signtool, root, "signtool.exe")
    evidence = query_signature(ps, st, root / EXE, system)
    signature_screen(evidence, expected_certificate)
    if inventory_screen(root, reference, expected_exe) != before:
        raise ValueError("Candidate changed during verification.")
    return {"schema": 1, "scope": "windows_signed_launcher_screening",
            "launcher_sha256": expected_exe, "publisher_certificate_sha256": expected_certificate,
            "launcher_signature_verified_by_windows_tools": True,
            "other_bundle_files_match_reference": True,
            "files_checked": len(before),
            "pe_payload_equivalence_verified": False,
            "signed_archive_provenance_verified": False,
            "all_bundle_binaries_signed": False,
            "independent_review_completed": False,
            "public_release_authorized": False, "operational_authorization": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--reference-inventory", type=Path, required=True)
    parser.add_argument("--reference-inventory-sha256", required=True)
    parser.add_argument("--signed-exe-sha256", required=True)
    parser.add_argument("--publisher-certificate-sha256", required=True)
    parser.add_argument("--signtool", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        reference = read_inventory(args.reference_inventory, args.reference_inventory_sha256)
        report = review(args.candidate, reference, args.signed_exe_sha256,
                        args.publisher_certificate_sha256, args.signtool)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, "Signed candidate screening failed: " + str(exc) + "\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
