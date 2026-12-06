# Arquitectura y roadmap

## v0.1: estación local

CLI -> diagnóstico / modelo económico / ranking -> informes JSON en consola.
CLI -> validación del consentimiento y parámetros -> comprobación de integridad del motor externo -> configuración temporal -> XMRig visible -> cierre al timeout.

El motor criptográfico es externo. No se altera el consenso de Monero. No se almacena una seed ni se custodian activos. El repositorio no contiene binarios ni wallets.

## v0.2: control térmico y telemetría

Preflight de sensor y límites -> inicio explícito -> muestreo local -> CSV -> parada ante fallo, límite o timeout. El sensor sysfs no reporta potencia de pared; el adaptador JSON recibe mediciones de un exportador externo confiable. Los datos no se transmiten. Ver TELEMETRY.md.

## v0.3: motor de investigación offline

Plan aleatorizado -> mediciones importadas -> validación de pares -> restricciones -> ranking robusto descriptivo -> informe JSON. No ejecuta ni aplica perfiles; datos sintéticos separados de recomendaciones sobre hardware. Ver RESEARCH.md.

## v0.4: Digital Twin

JSON sintético -> respuesta térmica RC analítica -> integración de energía y hashes modelados -> sensibilidad pareada y caso adverso -> filtro de restricciones -> frontera de Pareto -> informe trazable. Sin acceso a hardware ni motor de minería. Ver DIGITAL_TWIN.md.

## v0.5: Bayesian Optimization

Candidatos sintéticos -> diseño inicial común -> GP de objetivo y factibilidad -> adquisición CEI -> consulta al gemelo digital -> actualización -> comparación con búsqueda aleatoria y referencia exhaustiva. Sin ejecución ni aplicación automática de perfiles. Ver BAYESIAN_OPTIMIZATION.md.

## v0.6: Predictive Intelligence

Series por sesión -> ajuste RC en train -> calibración conformal por sesión -> test independiente vs persistencia -> bandas y alertas de residuos -> informe trazable. Entradas de carga conocidas, sin control de minería. Ver PREDICTIVE_INTELLIGENCE.md.

## v0.7: Multi-Algorithm Architecture

Registro estático -> compatibilidad preliminar -> escenarios económicos normalizados en COP y kWh -> reporte sin autorización operativa. Despacho explícito separado, único backend RandomX/XMRig CPU. Ver MULTI_ALGORITHM.md.

## v0.8: Desktop Workbench

Tkinter -> despachador analítico estático -> motores offline -> informes JSON -> historial SQLite y exportación. Hilo de trabajo único; no ruta hacia minería. Ver DESKTOP.md. Empaquetado, dependencias de desarrollo y agentes/skills configurados.

## v0.8.1: Research Console

HTML/CSS/JS -> HTTP loopback con token -> workbench offline -> SQLite. Sin endpoints de minería. Ver WEB.md y PRODUCT_PLAN.md.

## v0.9: Security Readiness (initial)

Diagnóstico de paquete y conciliación no custodial offline con cantidades atómicas, snapshots y deduplicación. No acceso a wallets ni pagos. Ver SECURITY_READINESS.md.

## v0.9.1: Security Hardening

Shared strict JSON/CSV readers with explicit byte, depth and row limits; validated session types and sensor values, second preflight, history schema and installed asset checks. Phase evidence and unresolved risks: PHASE_GATES.md. Not an independent audit.

## v0.9.2: Session Controller

Foreground CLI -> persistent exclusive marker -> final preflight -> state transitions -> existing supervisor -> confirmed exit. Uncertainty retains marker. See SESSION_CONTROLLER.md and TECHNOLOGY_ROADMAP.md.

## v0.9.3: Financial & Rewards Engine

Importaciones manuales -> reconciliación por lote y TXID -> valoración declarada -> informes compartidos en frontend/Tk/SQLite. No custodia ni consultas en vivo. Ver REWARDS_CENTER.md.

## v0.9.4: Unified Intelligence

Single synthetic scope -> compatibility -> predictive validation -> calibrated digital twin and Bayesian efficiency comparison -> conservative economics -> hard constraints -> advisory score. No execution. See UNIFIED_INTELLIGENCE.md and PHASE_GATES.md.

## v0.9.5: Native Systems Core

Standalone Rust -> fixed inert child -> cooperative EOF/deadline -> observed exit. Independent CI; no integration with real mining or Python execution. See NATIVE_SYSTEMS.md.

## v0.9.6: Advanced Quality Engineering

Pruebas unitarias existentes + propiedades generativas + tipado estricto de validación + navegador Chromium local + auditoría de dependencias. Herramientas exclusivas de CI/desarrollo. Ver QUALITY_ENGINEERING.md.

## v0.9.7: Performance Engineering

Laboratorio de desarrollo separado -> fixtures offline -> tiempos CPU/pared, RSS y asignaciones Python -> comparación de hashes de informes -> métricas HTTP loopback y presupuesto estático. Sin minería ni nuevos requisitos del producto. Ver PERFORMANCE_ENGINEERING.md.

## v0.9.8: Packaging & Distribution

Allowlist de módulos analíticos -> Wheel/PYZ experimental -> manifest SHA-256/SBOM acotado -> pruebas aisladas de instalación y desinstalación -> artefactos CI. Sin motor operativo empaquetado. Ver DISTRIBUTION.md.

## v0.9.9: Security & Reliability Audit

CodeQL, auditoría en dos versiones Python, controles HTTP adicionales, esquema/digest/metadatos de historial, allowlist exacta de distribución y regresiones. Ver SECURITY_AUDIT.md. Auditoría independiente y validación física pendientes.

## Metodología

1. Medir consumo base del equipo con vatímetro.
2. Mantener condiciones térmicas y aplicaciones comparables.
3. Probar 1 y 2 hilos, registrar tasa estable y potencia de pared durante una ventana comparable.
4. Restar consumo base a consumo con carga para estimar potencia incremental; si el equipo se enciende exclusivamente para minar, usar consumo total.
5. Repetir al menos tres veces cada configuración; usar mediana y registrar dispersión. Comparar H/J y margen neto, no solo H/s.
6. Validar temperatura frente a límites del fabricante. No ejecutar sesiones desatendidas en v0.1/v0.2.
7. Evaluar shares aceptadas, rechazadas, comisiones y pagos en pool elegido. No confundir benchmark con minería real.

## Roadmap y criterios

- v0.1: CLI, cálculo, benchmark local y sesión pool explícita. Criterio: pruebas unitarias, ejecución supervisada en Windows/Linux y resultados reproducibles.
- v0.2: código de telemetría, exportación CSV y parada térmica publicado; validación en hardware pendiente. Criterio: fallo de sensor detiene sesión; medición real contrastada.
- v0.3: planificación y análisis de perfiles offline publicados. Captura sincronizada, ejecución automatizada y validación experimental real pendientes.
- v0.4: gemelo digital sintético publicado; calibración física pendiente.
- v0.5: búsqueda bayesiana discreta sintética publicada, comparación con búsqueda aleatoria y exhaustiva; validación independiente pendiente.
- v0.6: identificación térmica RC y validación separada publicadas; integración física, pronóstico de potencia/hashrate y validación externa pendientes.
- v0.7: catálogo, despacho estático y comparación económica publicados; adaptadores GPU/ASIC y validación física pendientes.
- v0.8: laboratorio gráfico local, historial, empaquetado y herramientas publicados; pruebas gráficas reales pendientes.
- v0.9: primera puerta de preparación y conciliación offline publicada; auditoría, licencias, distribución firmada y hardware aún pendientes.
- v1.0: validación experimental integral sobre hardware autorizado; ninguna promesa de rentabilidad.

## Limitaciones

El límite de hilos no es límite térmico ni energético. La inicialización de RandomX puede generar picos. Las estimaciones no incorporan depreciación, impuestos, refrigeración ni fluctuación de dificultad. No se promete superar XMRig: es la referencia de comparación.

## 1.0.0rc1
Analysis-only package -> doctor read-only -> first-run explicit initialization -> optional local web. Independent scanner and target audit environments. No operational authorization.

## RC19 Treasury foundation
Explicit local plan -> standard XMR address checksum -> declared destination intent -> separate existing reward and cost reports -> noncustodial JSON review. No wallet RPC, credentials, transfers, operational package or verified profit. See TREASURY_ENGINE.md.

## RC20 Mining Pool adapter
Offline normalization of MoneroOcean stats, first payment page and declared policy -> existing reward engine. Source-only explicit fixed-host HTTPS GET, excluded from analytical distribution. No wallet balance, transfers or mining authorization.

## RC21 Payment review
Sanitized declared pool capture + independent operator wallet observation -> TXID and amount matching, declared confirmation/lock gates -> existing reward reconciliation. No wallet connection or cryptographic receipt verification; all on-chain, ownership and sync flags false.

## RC22 Profitability review
RC21 declared evidence -> payout cohort by pool timestamp -> RC18 period energy and declared expenses -> conditional mark-to-price and full-cohort declared conversion surplus -> optional simple period capital ratio. No verified production attribution or realized profit.

## RC23 Exchange review
Minimal RC19 treasury plan -> declared external XMR conversion route -> exact atomic fee and minimum checks, declared quote and network compatibility -> conditional credit range or blockers. No exchange connection or execution; RC22 conversion receipts remain separate.

## RC24 Treasury Dashboard
One local dossier -> validate RC19–23 inputs, reuse canonical nested observations and enforce matching scope -> projected summaries (no raw identifiers) -> CLI and Tk five-tab panel via launcher. Separate dated sections, no financial execution or live updates.

## RC25 Integrated acceptance
Fixed synthetic financial regressions through RC24 dossier + existing local analytical acceptance in a new directory -> digest-linked receipts, explicit failures and external gates NOT_RUN. No mining, funds, network or new runtime dependencies.

## RC26 Physical evidence review
Fixed passive observation slots + declared meter/counter metadata -> conservative differences -> existing RC17 validator -> explicit incomplete/declaration status, no physical validation claims.

## RC27 Comparative evidence
Fixed paired protocol + declared observed windows -> scope, chronology, uncertainty and retrospective constraints -> existing evidence statistics only when full declared criteria met. No execution, hardware recommendation or independent verification.

## RC28 Financial evidence review
Two separate raw input sections -> existing RC27 and RC22 validators -> bounded covered-window electricity unit costs / retrospective payout-cohort price and quantity thresholds. No cross-study production attribution, verified profit or execution.

## RC30 — Analytical performance
Predictive grid: reuse per-tau interval weights, same objective; Bayesian shared covariance factor and candidate solves; new history DB recent index with strict backup schema. No runtime dependencies or execution changes.

Source-only security remediation: temporary miner configuration accepts only the literal public pool placeholder x; real pool credentials unsupported. No change to analysis-only distribution boundary or execution safeguards.
