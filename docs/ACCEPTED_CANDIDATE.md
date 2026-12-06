# Obelisco RC14 — candidata técnica congelada

Fecha de evidencia: 2026-12-06 (UTC).
Versión: 1.0.0rc14.
Commit de código y compilación: e5f60b5f547a500857b1fe03c5db3b444576dd53.
Estado: hito A aprobado (24/24 trabajos). Hitos B–F pendientes. Esta ficha documental no constituye una nueva compilación ni modifica el commit de referencia.

## Evidencia de integración continua

| Workflow | Run | Resultado |
|---|---:|---|
| Unit tests | 47612054877 | 4/4 |
| Native lifecycle (inert) | 47612054846 | 2/2 |
| Advanced quality | 47612054851 | 8/8 |
| Performance | 47612054901 | 2/2 |
| Analysis distribution | 47612054862 | 4/4 |
| CodeQL | 47612054874 | 2/2 |
| Native distribution | 47612054866 | 2/2 |

Windows Python 3.12 job 145963719014: 259 tests, 74% total coverage (branch-enabled configuration). Dependency audit jobs 145963718811 and 145963718818: no known vulnerabilities reported in scanned Python environments. CodeQL workflows succeeded; individual alerts not reviewed. This is not a full binary vulnerability assessment or independent audit.

## Artifact references (native run 47612054866)

| Field | Windows AMD64 | Ubuntu 24.04 x86_64 |
|---|---|---|
| Artifact ID | 15971119922 | 15971339132 |
| Build job | 145963718940 | 145963718675 |
| GitHub artifact bytes | 13071650 | 26594811 |
| Inner archive | obelisco-analysis-1.0.0rc14-windows-amd64.zip | obelisco-analysis-1.0.0rc14-linux-x86_64.tar.gz |
| Inner archive bytes | 13216817 | 26721942 |
| Artifact expiry UTC (reported) | 2026-12-20T05:15:06Z | 2026-12-20T05:14:54Z |
| GUI-check median wall ms | 329.2654 | 162.476835 |
| Maximum sampled process RSS bytes | 42627072 | 36642816 |

Recorded GitHub outer artifact digest (API metadata; not the inner archive):
- Windows: 32f36f2fa7786de313d4a4f17b2a1398405e83e6c2c209f014f027944c30846f
- Linux: 5531b802a822b93c5686ab5a8694cb16189d2f95eb0cfebb0b54e674f7751868

Recorded inner archive SHA-256 (CI logs):
- Windows: f14b1bb049f32734b489c6bfec70d2e95e5a33f7514d9844f7815bca3158dd36
- Linux: 05510dacad9681cf86c4ad2f0e366734552fd0b11000e30aa94a9aa6cef3a447

Recorded native-manifest.json SHA-256 (CI verifier output):
- Windows: 9972e4a24783936569d42de399071ef82e4c8d1cfbcf66d30cbcb09eac2c2c78
- Linux: 373568eaf27276927e424c8e52c26b07bdcd8181a1ce076cd7947c94bb663d7e

Recorded native-inventory.json SHA-256 (CI logs):
- Windows: ed693797b7c37991067a09b4cecd45bd8c01fe28287b4cb376c8abfdbbba75e7
- Linux: e750953fd3a1dce3163d1bc3da1bd6c94beda17d89a720efd498b64c01f52c0b

These values were read from GitHub metadata and logs, not independently recomputed on downloaded binaries. The outer artifact and inner archive are distinct objects. Neither checksums nor repository records authenticate the publisher. Artifacts expire; if unavailable, rebuild from reviewed exact source and record new evidence rather than reuse hashes.

## Hito B — review and verification before local execution

Reviewer must independently review source, actual CodeQL alerts (Security / Code scanning), dependencies, distributed component licenses and provenance, and document internal evaluation scope. No alerts API access through current connector; do not assert zero alerts. No signing keys or license decision supplied. Do not disable security protections.

After establishing independent trust, download the exact artifact from the native run and unpack only the outer GitHub artifact into a separate directory. Retain all five delivery files. From a trusted checkout of the frozen source, use the read-only verifier (example Windows directory argument):

    python -m tools.release_governance "PATH_TO_ARTIFACT_DIRECTORY" --version 1.0.0rc14 --source-commit e5f60b5f547a500857b1fe03c5db3b444576dd53 --manifest-sha256 9972e4a24783936569d42de399071ef82e4c8d1cfbcf66d30cbcb09eac2c2c78

Linux uses the Linux manifest digest above. Expected integrity_verified true, declared_commit_matched true, external_manifest_digest_matched true; publisher_authenticated, public_release_authorized and operational_authorization false. This verifier does not authenticate signatures. Do not execute on integrity alone.

## Hito C — manual acceptance
Once B is documented, extract the reviewed inner archive, retain _internal beside executable, and run manually without elevation. Follow LOCAL_ACCEPTANCE.md C01–C10; record actual outcome and redacted evidence. The application is analysis-only, not a miner. No physical tests performed; no operational or commercial approval.
