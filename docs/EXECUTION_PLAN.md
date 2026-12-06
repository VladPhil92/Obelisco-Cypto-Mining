# Plan de ejecución y aceptación — cierre RC14

Objetivo: pasar de CI a evidencia de un equipo real, sin añadir versiones por rutina. RC13 commit 79d99b5cda2a462d4ed504ce6b74b9fb761af5a4 superó los siete workflows (24 jobs); RC14 pendiente de validación. La aplicación distribuida es analítica, no incluye motor operativo. No se ha probado minería física ni demostrado rentabilidad.

| Hito | Responsable | Evidencia de cierre |
|---|---|---|
| A. Congelar candidata RC14 | Desarrollo | 24/24 jobs del commit exacto, artefactos Windows/Linux, corrección de defectos críticos; sin más funciones de rutina |
| B. Procedencia y revisión previa a uso | Propietario y revisor independiente | Revisión código y alertas CodeQL, procedencia autenticada e integridad del paquete; decisión documentada de uso interno, revisión licencias aplicables |
| C. Primera ejecución analítica local | Propietario, equipo propio | Abrir paquete revisado en Windows o Linux sin privilegios; diagnóstico, doce módulos con ejemplos, historial y recuperación; registrar OS, CPU, RAM, versión y resultado. Confirmar también en equipo limpio sin Python |
| D. Preparación de evaluación física | Revisor técnico y operador autorizado | Verificar seguridad de hardware, medición independiente de energía/temperatura y contención de procesos, protocolo predefinido y criterios de suspensión. Sin ejecución operativa en CI |
| E. Evaluación independiente | Operador autorizado y revisor | Evidencia registrada de experimentos físicos, revisión de integridad y comparación de resultados con incertidumbre; no inferir ventajas ni rentabilidad a partir de simulaciones |
| F. Decisión de distribución | Propietario y revisores | Informe de aceptación, licencia propia y terceros, SBOM, firma/procedencia, revisión seguridad, soporte y decisión explícita de alcance. Sin autorización automática |

RC14 adds workspace-center and graphical diagnostic workspace-gui-check. The launcher opens a modal backup/history center. One explicit local worker per operation; GUI remains responsive, actions and close blocked while active. Existing backup scope and limits apply; the report export is exclusive, outside the source workspace, and validates logical history before export. No automatic sync, encryption or full disaster recovery. Installed-wheel widget smoke checks history, backup and restore; native executable checks opening and closing the center; five additional unit tests. Not full accessibility or clean-machine acceptance.

## Primera prueba local (analítica)
Use only a reviewed package with independently verified provenance, not just a matching checksum. Download exact approved GitHub Actions artifact (retention 14 days), preserve all files and verify from trusted checkout as described in RELEASE_GOVERNANCE.md. Extract into a separate program directory. Open the native launcher manually; choose a dedicated workspace, inspect hardware, run synthetic examples, check history, export and restore to a new folder. Never disable antivirus or grant administrator rights to bypass warnings. Report errors and stop on unexpected behavior. The portable app bundles Python; the verification utility in the reviewed checkout requires Python. Record evidence without sharing private reports, wallet secrets or personal data.

## Evidence register
Record exact commit, artifact digest, platform, test ID, date, expected and observed behavior, PASS/FAIL/NOT RUN, reviewer and redacted evidence reference. No self-approval based on CI alone. Physical evaluation and operational authorization are separate from analytical execution. Do not generate or deploy a mining-enabled package from the analysis allowlist. All external acceptance gates from RELEASE_GOVERNANCE.md remain open. Any critical finding returns to targeted remediation and revalidation, not a new feature phase.

## Seguimiento de aceptación RC14
La revisión inicial obtuvo 22/24 trabajos aprobados; se corrigió el direccionamiento de widgets de la prueba Tk y se ampliaron las pruebas de entrega. Véase LOCAL_ACCEPTANCE.md para el registro manual y requisitos de revisión. La revisión del commit corregido aún requiere CI. No nueva versión funcional.

Hito A aprobado para el commit de compilación e5f60b5f547a500857b1fe03c5db3b444576dd53 (24/24 jobs). Referencias exactas, huellas y requisitos de entrega en ACCEPTED_CANDIDATE.md. Hitos B–F pendientes. Los cambios documentales posteriores no cambian el commit de compilación aceptado.

Hito B: trabajo de procedencia OIDC/Sigstore incorporado en workflow nativo, separado del build y limitado a main. Ver PROVENANCE_ACCEPTANCE.md. Nueva evidencia pendiente; no altera el historial de candidata congelada ni cierra revisión independiente.

Hito B: verificador integral de entrega (DELIVERY_VERIFICATION.md), con dos trabajos de verificación de solo lectura después de atestación. Mantener congelada la funcionalidad y no confundir procedencia con aprobación independiente.

Hito B: verificación integral anterior aprobada (28/28 en 650274e44cb5a7456002f74f992cf9ecea66bf63). Consolidación focalizada de código y dependencias registrada en CODE_CONSOLIDATION.md. Correcciones de límites y comprobaciones de entrega, no nueva expansión funcional. Nueva evidencia CI pendiente; revisión independiente y C–F pendientes.

Consolidation baseline e810e832c6a7fa5f260197f5afe80ae3cff03fea approved 28/28. Local analytical acceptance command added; see LOCAL_HARDWARE_ACCEPTANCE.md. Current CI pending; manual and independent evidence still required before closing B/C.

RC14 local analytical subset passed on user-reported Windows equipment. RC15 targeted instrumentation addresses observed missing sensors and power readings; does not close independent B review or physical D/E gates. See HARDWARE_INSTRUMENTATION.md. Preserve previous candidate and user workspace; review and verify new exact-commit artifacts before separate local acceptance.

RC15 automated acceptance passed 28/28. RC16 introduces explicit dashboard visualization only, see HARDWARE_DASHBOARD.md. Preserve RC14 local evidence and workspace; independent B and physical D/E gates remain open. New exact-commit CI pending.

RC16 CI accepted 28/28. RC17 offline review of external energy intervals and declared errors (MEASUREMENT_STUDY.md). Physical D/E and independent B gates remain open. Preserve RC14 local acceptance; RC17 local execution after reviewed exact-commit delivery.

RC18: accounting review of declared covered intervals, see COST_STUDY.md. No mining or extrapolated profitability. Next gate is exact-commit CI, independent review and separate local acceptance; no stable release authorized.

RC19 owner-requested financial foundation: review-only treasury CLI, preserving RC18 measurement and all existing gates. Exact-commit CI and independent review pending; no change to previous accepted artifacts or operational scope. See TREASURY_ENGINE.md.

RC20 owner-requested financial development: read-only pool adapter, separate source-only HTTPS query, offline distributed analysis. Stacked on corrected RC19 until CI review; no hardware or financial operation approval.

RC21 owner-requested financial development: offline wallet observation reconciliation against first payment page. Stacked on RC20; real wallet, independent and physical verification outstanding. No wallet credentials or live transfer functionality.

RC22 owner-requested profitability study: align declared payout cohort and covered period, distinguish valuation and declared net conversion, no verified production/realized profit. Stacked on RC21; CodeQL expanded to all PR bases. Exact-commit CI and independent evidence pending.

RC23 owner-requested exchange foundation: conditional offline route review with explicit fees, limits, time and network checks. No financial execution or custodial functionality. Stacked on RC22; CI and independent acceptance pending.

RC24 owner-requested dashboard completes the proposed analytical treasury sequence. Exact-commit CI, artifact provenance, independent review and separate local analytical acceptance are next. Do not add operational financial/mining capabilities or stable release solely because synthetic tests pass. See TREASURY_DASHBOARD.md.

RC25 owner-requested integrated acceptance and scope freeze: see INTEGRATED_ACCEPTANCE.md. Confirm exact main CI and provenance, then independent review and local synthetic/manual acceptance; D–F remain NOT_RUN. No operational/financial expansion or stable release without separate approvals.

RC26 owner-requested physical acceptance preparation only: passive baseline review and empty template (PHYSICAL_VALIDATION.md). Independent review and RC25 local acceptance before actual observations. No added workload, operations, release authorization or physical evidence inferred.

RC27 owner-requested comparative experiment preparation: offline protocol and declared evidence review only (SUPERVISED_COMPARISON.md). Await verified delivery, local analytical acceptance, independent physical evidence and separate authorization before any future supervised experiment. No new operational functionality.

RC28 owner-requested financial acceptance preparation: FINANCIAL_VALIDATION.md. Keep experimental electricity unit costs independent from payout-cohort break-even and declared surplus; independent evidence needed for actual production attribution and financial validation. No new operations or stable release. RC29 audit/remediation depends on external evidence.

RC29 closes feature expansion, not acceptance. Resolve CI and remaining audit findings, verify exact main delivery and obtain independent review and local evidence. No automatic v1.0 or operational authorization. See RC29_RELEASE_AUDIT.md.

RC30 owner-requested targeted analytical optimization; retain RC29 evidence and workspace, no expansion of operational scope. Fresh exact CI and performance equivalence required; no automatic upgrade or stable release. See RC30_PERFORMANCE.md.

Owner clarified private use only. PERSONAL_ACCEPTANCE.md is the immediate personal evaluation path: first passive OS diagnostics, reviewed source-based analytic evaluation, then separately reviewed physical/operational prerequisites. Commercial signing and distribution deferred, not accepted; no OS security bypass or gate waiver for actual mining.
