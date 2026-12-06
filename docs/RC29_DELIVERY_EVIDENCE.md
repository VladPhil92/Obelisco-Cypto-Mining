# RC29 — Frozen analytical candidate and local delivery evidence

Evidence observed 2026-12-06 UTC. Version 1.0.0rc29. Exact build commit `031f967dc9289de23d44c7a752cf57ba3ee5c791`, tree `7503629c0d8ade5927233e885836e932078e28ae`. PR #20 merged. This document records that historical build, not a new build or a stable release. Preserve the exact reference. No source code, runtime, version, workflow or package changes.

## Hito A — automated acceptance (28/28 jobs)
| Workflow | Run | Jobs |
|---|---:|---:|
| Unit tests (no mining) | 47657707526 | 4/4 |
| CodeQL static security analysis | 47657707518 | 2/2 |
| Advanced quality (offline application) | 47657707602 | 8/8 |
| Performance lab (offline fixtures) | 47657707599 | 2/2 |
| Native lifecycle lab (inert only) | 47657707513 | 2/2 |
| Experimental analysis distribution | 47657707511 | 4/4 |
| Native analysis distribution | 47657707538 | 6/6 |

All seven completed successfully on main; individual security alerts remain inaccessible to the current connector. Native run: https://github.com/VladPhil92/Obelisco-Cypto-Mining/actions/runs/47657707538

| Item | Windows AMD64 | Linux x86-64 |
|---|---|---|
| Build job | 146107857481 | 146107857692 |
| Attestation job | 146108244310 | 146108244259 |
| Delivery verification job | 146108387087 | 146108387110 |
| Artifact ID | 15990559751 | 15991500563 |
| Outer artifact bytes | 13179570 | 26709434 |
| Expires UTC | 2026-12-20T13:55:49Z | 2026-12-20T13:55:24Z |
| Outer SHA-256 (GitHub metadata) | 90c8e21b86f6d088fea51598b62facbd75270ea8ebdd1f332b293b978e9e1412 | d8caaa638060f8e61ee9295b7b2de12f551e8c965a17f0719bf98b54bbc8955c |

Windows artifact: https://github.com/VladPhil92/Obelisco-Cypto-Mining/actions/runs/47657707538/artifacts/15990559751

Linux artifact: https://github.com/VladPhil92/Obelisco-Cypto-Mining/actions/runs/47657707538/artifacts/15991500563

### Five-file delivery hashes (Windows)
| File | SHA-256 |
|---|---|
| obelisco-analysis-1.0.0rc29-windows-amd64.zip | 9fcd0d2bad6e8b334947706e1746a6bdd18734fc496e3acddfa5fab11f539e32 |
| native-manifest.json | b0482b798143932237310fce68534be5da55f25d5d8e57432bc8e0717d472124 |
| native-inventory.json | b8a9fcb29d943637bafa3d51e4a4c05c78e0331be9b870a1222abfbafaf29f3f |
| release-governance.json | 958051276f6e25fa223f06a778abdb4c8fbed27b793c0b514143cb279d39c6ec |
| SHA256SUMS | dc3ae20c5c618ce089964ffa6043a583e82360d9dded328a86278925451f8db5 |

### Five-file delivery hashes (Linux)
| File | SHA-256 |
|---|---|
| obelisco-analysis-1.0.0rc29-linux-x86_64.tar.gz | 6a288f524fae8661e095d0a609cf143c15c9d055e3a96145fefc98df43f85818 |
| native-manifest.json | aefddb3d151ff03d7572a67700bee4769ad2490d17ad28daec26a9d04a9c6087 |
| native-inventory.json | 7a18d2f87e9163e1631da3cc9b3b34521b2b7e55fd466900b |
| release-governance.json | 4bebf0e541d91ac225b5215fe4b2bf4f672be4a4cf01735926865c88df3c5dcc |
| SHA256SUMS | 6acec2335078cef52fd8f0e284a229a56f4f22ef2b13ef116030fb4a52e1d763 |

Both CI verification logs report integrity_verified and repository_workflow_provenance_verified true, all five attestation_verified_by_gh true, native_code_signature_verified and operational_authorization false. Hashes recorded from GitHub logs/metadata; not independently recomputed on downloaded binaries by the developer. Outer ZIP and inner archive are different objects. CI uses its own manifest digest for verification; independent review of the expected digest and local delivery remains necessary. Do not reuse hashes for rebuilt or expired artifacts.

## Hito B1 — Windows local integrity screening, no executable launch

Download the exact Windows artifact. Extract only the OUTER GitHub ZIP using Explorer into a new separate directory. Do not open or extract the inner ZIP yet. In Explorer, navigate into the directory containing the five files, then type `powershell` in the address bar and press Enter. Paste:

```powershell
$expected = @{
  'obelisco-analysis-1.0.0rc29-windows-amd64.zip' = '9fcd0d2bad6e8b334947706e1746a6bdd18734fc496e3acddfa5fab11f539e32'
  'native-manifest.json' = 'b0482b798143932237310fce68534be5da55f25d5d8e57432bc8e0717d472124'
  'native-inventory.json' = 'b8a9fcb29d943637bafa3d51e4a4c05c78e0331be9b870a1222abfbafaf29f3f'
  'release-governance.json' = '958051276f6e25fa223f06a778abdb4c8fbed27b793c0b514143cb279d39c6ec'
  'SHA256SUMS' = 'dc3ae20c5c618ce089964ffa6043a583e82360d9dded328a86278925451f8db5'
}
$entries = @(Get-ChildItem -LiteralPath . -Force -ErrorAction Stop)
if ($entries.Count -ne 5 -or @($entries | Where-Object { $_.PSIsContainer -or ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -or -not $expected.ContainsKey($_.Name) }).Count -ne 0) {
  throw 'Directorio incorrecto o contenido inesperado.'
}
$results = foreach ($name in ($expected.Keys | Sort-Object)) {
  $actual = (Get-FileHash -LiteralPath (Join-Path (Get-Location).Path $name) -Algorithm SHA256 -ErrorAction Stop).Hash
  [PSCustomObject]@{ Archivo = $name; Coincide = ($actual -ieq $expected[$name]) }
}
$results | Format-Table -AutoSize
if (@($results | Where-Object { -not $_.Coincide }).Count -eq 0) {
  Write-Host 'INTEGRIDAD LOCAL: 5/5'
} else { throw 'Integridad no coincide. No ejecutar.' }
```

Screening only: hashes checked against the recorded values, not signature or independent approval. Send only the result table (redact personal paths if visible). Preserve original download and files; no deletion, elevation, AV bypass, or execution. If directory differs, stop and inspect; never remove unexpected files just to pass.

## Hito B2 — provenance and independent review

From a separately trusted and reviewed checkout of the exact build commit, and independently trusted installed GitHub CLI, verify all five files without executing the delivered app:
```powershell
python -m tools.verify_provenance "PATH_TO_FIVE_FILES" --version 1.0.0rc29 --source-commit 031f967dc9289de23d44c7a752cf57ba3ee5c791 --manifest-sha256 b0482b798143932237310fce68534be5da55f25d5d8e57432bc8e0717d472124
```
Linux uses its own manifest digest. Require actual verified outcome and independent review; see DELIVERY_VERIFICATION.md. No native signing claim. Owner or independent reviewer must inspect Security tab alerts, record dispositions, review exact source and native component redistribution rights, approve internal evaluation scope, and document signature status. No public release or mining authorization. Do not use security warnings as a reason to disable protections.

## Hito C — local analytical acceptance (not yet authorized by this record)

Only after B review and verified local delivery, extract reviewed inner archive into a new program directory. Retain bundled internal files. In its executable directory run:
```powershell
.\Obelisco.exe financial-check
.\Obelisco.exe integrated-acceptance "$env:USERPROFILE\Documents\Obelisco-RC29-Acceptance" --confirm
.\Obelisco.exe treasury-dashboard-check
```
Require exit 0 for each; expected 16/16 financial, 12/12 analytical, 9/9 fixtures, history and backup/restore, receipt status PASS. New directory only; if already present choose another path, never delete or overwrite. Manual launcher and clean-machine review separate. No mining, benchmark or wallet/credential import. Inspect receipts before sharing; nested analytical receipt contains reported hardware. Record actual outcomes and dates rather than infer them from CI.

## External gate register
A: PASS for exact build only. B1 local hashes NOT_RUN; B2 local provenance NOT_RUN; independent security/license/native signature/component inventory review PENDING. C local/manual/clean machine NOT_RUN for RC29. D physical measurement/comparison NOT_RUN. E real payment reconciliation NOT_RUN. F real production attribution/profit NOT_RUN. No stable release; no additional version. Do not confuse documentation commit with frozen build commit.
