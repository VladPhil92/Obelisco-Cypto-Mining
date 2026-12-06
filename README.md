# Obelisco Crypto Mining

![Obelisco Crypto Mining — identidad dorada](obelisco/web_assets/brand-gold.webp)

**v1.0.0rc30 · Laboratorio local de minería CPU y eficiencia energética**

Obelisco es una capa de diagnóstico, experimentación y control sobre XMRig para estudiar minería de Monero (XMR/RandomX) en un computador propio, sin ASIC. No es un nuevo algoritmo criptográfico ni promete rentabilidad. El código no inicia minería al instalarse, no descarga ejecutables ni opera remotamente.

Identidad visual: [guía de implementación](brand/README.md) · [versión monocromática optimizada](brand/obelisco-mono.webp).

## Inicio en Windows / Linux

Requisitos: Python 3.10+ de https://www.python.org/downloads/ y Git (o descarga ZIP desde GitHub). No se requiere administrador.

```sh
git clone https://github.com/VladPhil92/Obelisco-Cypto-Mining.git
cd Obelisco-Cypto-Mining
python -m obelisco scan
python -m unittest discover -s tests -v
```

En Windows puede usarse `py -3` en lugar de `python`; en Linux, `python3`.

### 1. Diagnóstico y costos (sin minar)

```sh
python -m obelisco estimate --hashrate 5000 --watts 65 --hours 12 --tariff 900 --network-hashrate 5000000000 --price 800000
```

Valores ilustrativos, no cotizaciones ni mediciones. Hashrate en H/s, potencia adicional medida en W, tarifa COP/kWh, precio COP/XMR. Dificultad, precio, comisiones y suerte varían; los ingresos esperados no equivalen a pagos reales.

### 2. Telemetría y comprobación previa (sin minar)

Copia config.example.json a config.local.json. En Linux, el sensor predeterminado busca controladores CPU conocidos en sysfs. En Windows, configura un exportador local de sensores de confianza (no incluido) mediante el adaptador JSON descrito en [Telemetría](docs/TELEMETRY.md). Sin sensor válido, Obelisco NO inicia una sesión.

```sh
python -m obelisco sensors --config config.local.json
```

El límite térmico inicial es 75 °C y el intervalo de muestreo es 2 segundos. Ajusta el límite a las especificaciones de tu procesador, nunca por encima de 85 °C en esta versión. La potencia de pared solo se registra cuando un sensor externo proporciona una lectura real. Un límite de potencia opcional exige dicha lectura. El control por muestreo no sustituye las protecciones físicas ni garantiza evitar picos o fallos.

### 3. Benchmark offline (carga CPU)

Descarga XMRig manualmente desde https://github.com/xmrig/xmrig/releases y verifica la integridad del archivo contra el checksum de la publicación oficial. Extrae el ejecutable y comprueba su SHA-256; no desactives protecciones de seguridad. Copia `config.example.json` a `config.local.json` y edita `binary` y `sha256` con los valores reales. Windows: usa barras / en la ruta JSON o escapa las barras invertidas. Linux: requiere permisos de ejecución en el archivo. Usa la versión compatible con la red/algoritmo vigente.

```sh
python -m obelisco benchmark --config config.local.json --threads 2 --seconds 120 --confirm
```

El benchmark usa el modo local 1M de XMRig, sin enviar resultados al servicio de benchmark. Puede alcanzar el límite de tiempo antes de completar 1M hashes. El resultado es salida de XMRig y no constituye una recompensa. Supervisa temperatura y consumo con herramientas del fabricante y un vatímetro; detén con Ctrl+C ante sobrecalentamiento o problemas. Se detiene ante temperatura excesiva, lectura inválida o fallo del registro; el límite de potencia requiere telemetría real. Cada sesión crea un CSV local en results/.

### 4. Minería real opcional

Crea una wallet XMR con software oficial, elige un pool confiable compatible con Monero y TLS y consulta su dirección host:puerto, huella SHA-256 del certificado si está publicada y política de comisiones. Rellena los campos `pool`, `wallet` (solo dirección pública estándar), `tls_fingerprint` según el pool. Solo se admiten pools que no requieren una credencial secreta y aceptan el marcador público `x`; el campo legado `password` debe omitirse o ser exactamente `x`. No se admiten contraseñas reales ni tokens en ningún campo. La huella debe verificarse por un canal confiable. Nunca incluyas seed ni claves privadas.

```sh
python -m obelisco mine --config config.local.json --threads 2 --seconds 300 --confirm
```

La sesión termina al límite configurado, por parada de seguridad o Ctrl+C. No se permite minería sin una lectura térmica válida. Se muestra la actividad en la consola. No hay autoinicio, ejecución oculta, API pública ni distribución remota. XMRig puede aplicar su donación predeterminada; el pool puede cobrar comisiones y exigir mínimo de retiro. No se usa una wallet predeterminada de Obelisco.

### 5. Optimización experimental

Registra tasas estables y potencia incremental medida con el mismo equipo, algoritmo y condiciones. Ejemplo:

```sh
python -m obelisco rank experiments/example.csv
```

La tabla ordena mediciones por H/J (H/s dividido por W). El CSV de ejemplo es sintético, no una prueba real. No se aplica automáticamente ninguna configuración.

## Investigación avanzada (sin minar)

El motor v0.3 diseña ensayos aleatorizados por bloques y analiza mediciones pareadas, con restricciones de temperatura, potencia media de pared y rendimiento. No ejecuta el plan ni aplica perfiles.

```sh
python -m obelisco plan --max-threads 4 --blocks 6
python -m obelisco analyze experiments/paired_synthetic.csv
```

El ejemplo es sintético; no representa ingresos, eficiencia real ni recomendación de hardware. Para el protocolo, formato CSV, fórmulas y limitaciones, consultar [Research Engine](docs/RESEARCH.md). La comparación experimental requiere medición real y confirmación independiente posterior.

## Digital Twin (v0.4, sin minar)

Simulación térmica RC, energía de pared, costo, escenarios de sensibilidad y frontera de Pareto. No requiere XMRig ni sensores ni ejecuta minería.

```sh
python -m obelisco simulate experiments/twin_synthetic.json --scenarios 128 --seed 2026
```

Los resultados son exclusivamente hipotéticos; la fracción de escenarios detenidos no es una probabilidad de fallo real. La simulación nunca autoriza ni configura minería. Ver [Digital Twin](docs/DIGITAL_TWIN.md) para ecuaciones, supuestos y requisitos de calibración.

## Optimización bayesiana (v0.5, sin minar)

Procesos gaussianos con kernel RBF, adquisición por mejora esperada bajo restricciones, comparación con búsqueda aleatoria y referencia exhaustiva. El espacio de candidatos y el oráculo son sintéticos; no aplica perfiles ni ejecuta minería.

```sh
python -m obelisco optimize experiments/bayes_synthetic.json --budget 6 --scenarios 128 --seed 2026 --random-repeats 8
```

La comparación completa evalúa todos los perfiles para calcular regret; cada estrategia tiene presupuesto independiente. Las probabilidades del modelo de factibilidad son heurísticas no calibradas. Ver [Bayesian Optimization](docs/BAYESIAN_OPTIMIZATION.md).

## Inteligencia predictiva (v0.6, sin minar)

Identificación de parámetros RC a partir de series temporales, predicción térmica libre con cargas conocidas, calibración de bandas por sesión, validación independiente contra persistencia y detección de residuos anómalos. Datos de entrenamiento, calibración y prueba separados.

```sh
python -m obelisco predict experiments/predictive_synthetic.json --alpha 0.2 --max-rmse 3
```

El ejemplo sintético verifica recuperación de parámetros conocidos, no rendimiento físico. Las bandas requieren sesiones independientes e intercambiables; no son garantías térmicas. Energía y hashrate se integran desde entradas, no se predicen. No modifica perfiles, ejecuta minería ni autoriza operación. Ver [Predictive Intelligence](docs/PREDICTIVE_INTELLIGENCE.md).

## Arquitectura multi-algoritmo (v0.7, sin minar)

Registro de RandomX, KawPoW, Autolykos v2 y SHA-256d; compatibilidad preliminar y comparación de costos, energía y margen en COP bajo escenarios declarados.

```sh
python -m obelisco algorithms
python -m obelisco compare experiments/multi_algorithm_synthetic.json
```

Solo RandomX/XMRig CPU dispone del adaptador de ejecución experimental. Los otros algoritmos son de análisis exclusivamente; no hay motores GPU/ASIC instalados. No comparar H/s de algoritmos distintos. Los datos económicos de ejemplo son sintéticos, no actuales. Ver [Multi-Algorithm Architecture](docs/MULTI_ALGORITHM.md).

## Obelisco Desktop (v0.8)

Laboratorio gráfico local de ocho módulos, historial SQLite, informes JSON y análisis en un hilo de trabajo. No ofrece controles para iniciar minería. No es necesario instalarlo durante el desarrollo.

```sh
python -m obelisco desktop --workspace .
```

Requiere Tkinter y entorno gráfico; SQLite y los motores analíticos usan biblioteca estándar. Ver [Desktop y herramientas de desarrollo](docs/DESKTOP.md). Las pruebas de escritorio son headless; interacción gráfica física pendiente.

## Research Console (v0.8.1)

Frontend web ligero, backend Python local y SQLite. Ejecuta más adelante `python -m obelisco web --workspace .` y abre http://127.0.0.1:8765. Sin minería desde la web, sin Node ni servicios externos. Ver [interfaz web](docs/WEB.md) y [plan de producto](docs/PRODUCT_PLAN.md).

## Seguridad y recompensas (v0.9, etapa inicial)

```sh
python -m obelisco readiness
python -m obelisco rewards experiments/rewards_synthetic.json
```

Diagnóstico de activos del paquete y conciliación de registros importados de XMR en unidades atómicas. No consulta ni custodia wallet, no firma transacciones ni verifica pagos en blockchain. Ver [Security Readiness](docs/SECURITY_READINESS.md). Auditoría integral, instalador firmado y validación física pendientes.

## Control de calidad por fases (v0.9.1)

Validación estricta de configuración, sensores, HTTP e historial; segunda comprobación térmica previa y regresiones. Ver [PHASE_GATES](docs/PHASE_GATES.md) para evidencia y requisitos de cierre. No equivale a auditoría integral.

## Controlador de sesiones (v0.9.2)

Máquina de estados, bloqueo persistente por usuario y registro de transiciones. Consulta sin carga: `python -m obelisco session-status`. Ver [Session Controller](docs/SESSION_CONTROLLER.md) y [Technology Roadmap](docs/TECHNOLOGY_ROADMAP.md). No se habilita minería desde la web.

## Centro de recompensas (v0.9.3)

Disponible en consola web y escritorio: conciliación de lotes manuales, deduplicación de pagos, separación de pendientes y pagos históricos, valoración opcional en COP con precio y fecha declarados.

```sh
python -m obelisco rewards experiments/reward_batches_synthetic.json
```

Ejemplo sintético. Sin consulta de wallet ni pool en vivo, sin custodia, sin saldo confirmado ni ganancia realizada. Ver [Rewards Center](docs/REWARDS_CENTER.md).

## Inteligencia unificada (v0.9.4)

Estudio sintético compartido entre predicción RC, gemelo digital, optimización bayesiana y economía. Filtros obligatorios antes de puntuar. Puede concluir que no existe candidato. Disponible en web, escritorio y CLI: `python -m obelisco unified experiments/unified_synthetic.json`. Ver [documentación](docs/UNIFIED_INTELLIGENCE.md).

## Native Systems Core (v0.9.5)

Prototipo Rust separado para verificar el ciclo de vida de un hijo cooperativo e inocuo: cierre por EOF, plazo propio y pérdida del padre. No admite comandos externos, minería ni integración operativa con XMRig. Python mantiene su supervisor vigente. Cargo, Rustfmt y Clippy en CI de Windows/Linux, sin crates externos. Ver [Native Systems](docs/NATIVE_SYSTEMS.md).

## Advanced Quality Engineering (v0.9.6)

Pruebas generativas Hypothesis/pytest, comprobación estricta de tipos en validación, pruebas Chromium de los diez módulos y auditoría pip-audit. Dependencias separadas del producto; sin minería en CI. Ver [Quality Engineering](docs/QUALITY_ENGINEERING.md).

## Performance Engineering (v0.9.7)

Laboratorio de desarrollo con mediciones reproducibles de latencia, CPU, RSS y asignaciones Python sobre nueve módulos offline. No ejecuta minería. Ver [Performance Engineering](docs/PERFORMANCE_ENGINEERING.md). No añade dependencias de ejecución base.

## Packaging & Distribution (v0.9.8)

Paquetes experimentales de análisis: Wheel y archivo portátil PYZ, ambos requieren Python 3.10+. Excluyen módulos de minería y conservan datos del usuario tras desinstalación. CI genera artefactos con SHA-256 y SBOM de alcance limitado tras pruebas de instalación. No instalador nativo firmado ni publicación estable. Ver [Distribution](docs/DISTRIBUTION.md).

## Security & Reliability Audit (v0.9.9)

Revisión interna acotada: CodeQL Python/JavaScript, auditoría de dependencias en Python 3.10/3.12, validación de historial, cabeceras y artefactos con allowlist exacta. Ver [Security Audit](docs/SECURITY_AUDIT.md). No certificación independiente ni autorización operativa.

## Release Candidate 1.0.0rc1

Candidata exclusivamente analítica Wheel/PYZ: diagnóstico doctor de solo lectura y primera ejecución first-run con ejemplos preservados. Ver [Release Candidate](docs/RELEASE_CANDIDATE.md). No es versión estable ni autorización de minería.

## Release Candidate 1.0.0rc2

Verificación del contenido de cada paquete contra el checkout, hashes de recursos visuales y pruebas Chromium de Wheel/PYZ instalados, con capturas de evidencia de escritorio y móvil. Sin minería ni nueva dependencia de ejecución. [Criterios RC2](docs/RC2_ACCEPTANCE.md).

## Obelisco Workspace — RC3 (analítica)

Panel web funcional de tres columnas, identidad obsidiana/oro, indicadores físicos desconocidos hasta medición y gráficos derivados de informes locales. Nuevo módulo [mercado y red](docs/MARKET_NETWORK.md), XMR/BTC y COP/USD, con cierres importados, volatilidad y caída máxima. Sin conexión automática, señales u órdenes. [Workspace](docs/WORKSPACE.md).

## Desarrollo y agentes

GitHub Actions instala las herramientas fijadas en requirements-dev.txt, comprueba el paquete (incluido soporte TOML para Coverage en Python 3.10), ejecuta Ruff y unittest con cobertura en Windows/Linux. AGENTS.md, .github/agents y .github/skills definen instrucciones, quince agentes especializados y veintiuna skills; requieren cliente compatible para activarse. No se ejecutan mineros en CI.

## Estructura

- `obelisco/cli.py`: comandos y consentimiento explícito.
- `obelisco/hardware.py`: diagnóstico local, sin datos de identificación personal.
- `obelisco/economics.py`: modelo de energía, ingresos y margen.
- `obelisco/engine.py`: integración acotada de XMRig.
- `obelisco/desktop.py`: laboratorio gráfico offline.
- `obelisco/workbench.py`: interfaz unificada de análisis.
- `obelisco/history.py`: persistencia local SQLite.
- `obelisco/algorithms.py`: registro y filtro preliminar de compatibilidad.
- `obelisco/backends.py`: despacho explícito de adaptadores permitidos.
- `obelisco/portfolio.py`: comparación económica de escenarios offline.
- `obelisco/predictive.py`: ajuste térmico, calibración y validación independiente offline.
- `obelisco/bayes.py`: búsqueda bayesiana discreta y comparación offline.
- `obelisco/twin.py`: simulador térmico y energético sintético offline.
- `obelisco/research.py`: planificación y análisis experimental pareado offline.
- `obelisco/optimizer.py`: comparación de mediciones experimentales.
- `obelisco/telemetry.py`: sensores y CSV local.
- `obelisco/safety.py`: supervisión y parada por seguridad.
- `tests/`: pruebas unitarias sin ejecutar minería.
- `docs/ARCHITECTURE.md`: arquitectura, criterios de aceptación y roadmap.

## Seguridad y alcance

Solo en equipos propios o con autorización explícita del propietario. No utilizar CI, VPS, equipos escolares o de trabajo sin autorización específica para minería. Las pruebas unitarias no minan. No elevar privilegios, desactivar antivirus ni alterar protecciones térmicas. El consumo de CPU sigue siendo real. El hash del ejecutable comprueba identidad respecto al checksum que el operador haya verificado; no certifica por sí mismo que el binario sea seguro.

Referencias: [Monero Mining](https://www.getmonero.org/get-started/mining/), [XMRig CLI](https://xmrig.com/docs/miner/command-line-options), [RandomX](https://github.com/tevador/RandomX). XMRig es software separado con su propia licencia GPL-3.0; no se redistribuye aquí. La licencia del código propio queda pendiente de decisión del propietario.

## RC4 — Evidencia científica
Revisión offline de pares declarados, intervalo de mediana, envolvente de incertidumbre, prueba de signos y costo eléctrico declarado. Disponible en web/Tk y CLI. Bloquea agregados si faltan pares o fallan. [Metodología](docs/SCIENTIFIC_EVIDENCE.md). Sin validación física ni beneficio realizado.

## RC5 — Preparación de distribución
Verificador independiente de descargas, guía START_HERE y comando explícito start para inicializar ejemplos y abrir la consola local. [Guía RC5](docs/RELEASE_READINESS.md). Candidata analítica sin firma ni autorización de minería.

## RC6 — Centro gráfico de inicio
En el paquete analítico verificado, usa `python obelisco-analysis-1.0.0rc6.pyz launcher` para seleccionar el espacio de trabajo, revisar el diagnóstico y abrir el escritorio. Requiere Tk; `start` continúa como alternativa web. [Experiencia de escritorio](docs/DESKTOP_EXPERIENCE.md). Sin minería ni instalador nativo.

## RC7 — Distribución autónoma experimental
Compilación por sistema con PyInstaller en modo onedir, sin instalación previa de Python. El paquete sigue siendo analítico; abrir el ejecutable inicia el lanzador gráfico. Artefactos internos sujetos a CI, sin firma ni instalador de sistema. [Distribución nativa](docs/NATIVE_DISTRIBUTION.md).

## RC8 — Aceptación de distribución autónoma
Corrección de rutas de compilación, verificación de recursos exactos, inventario SHA-256 de archivos, prueba del archivo comprimido tras extracción y medición de tamaño/tiempo de diagnóstico. [Criterios RC8](docs/FINAL_ACCEPTANCE.md). Candidata analítica interna, no instalador firmado.

## RC9 — Entrega controlada
Herramienta de entrega por usuario desde una copia fuente revisada: compara inventario y SHA-256, instala en carpeta nueva versionada y elimina únicamente los archivos verificados. Prueba de instalación y eliminación integrada en CI nativo. [Entrega RC9](docs/PRODUCT_DELIVERY.md). Sin MSI, firma, acceso directo automático ni minería.

## RC10 — Gobernanza de lanzamiento
Informe generado de metadatos de compilación, candidatos de avisos de licencia y bibliotecas, requisitos pendientes y verificación de integridad de todos los artefactos nativos sin ejecución. [Gobernanza RC10](docs/RELEASE_GOVERNANCE.md). No equivale a licencia, SBOM completo, firma ni autorización pública.

## RC11 — Integración de entrega gráfica
Asistente Tk desde una copia fuente revisada (`python -m tools.delivery_gui`): verifica el paquete extraído y confirma instalación/eliminación local. [Guía RC11](docs/PRODUCT_INTEGRATION.md). No instalador firmado ni ejecución automática.

## RC12 — Rendimiento y aceptación
Asistente gráfico con operaciones de archivos fuera del hilo Tk, exclusión de operaciones simultáneas y cierre protegido durante una operación. Perfil de diagnóstico nativo (tres aperturas/cierres, latencia total y RSS muestreado) en CI. [Metodología RC12](docs/RUNTIME_ACCEPTANCE.md). Sin medición energética ni minería.

## RC13 — Copia y portabilidad del espacio de trabajo
Comandos backup, backup-check, restore e history-check en los paquetes analíticos. Copia lógica local acotada, verificación SHA-256 y restauración en un directorio nuevo. [Guía RC13](docs/WORKSPACE_RELIABILITY.md). Cerrar el laboratorio antes de copiar; sin sincronización ni cifrado automático.

## RC14 — Centro de respaldo e historial
Acceso desde el lanzador o workspace-center; respaldo, verificación, recuperación a carpeta nueva y exportación de informes. [Plan de ejecución y aceptación](docs/EXECUTION_PLAN.md). No confundir el laboratorio analítico autónomo con una distribución operativa de minería.

### Aceptación local RC14
[Registro de pruebas y requisitos previos](docs/LOCAL_ACCEPTANCE.md). El desarrollo funcional se mantiene congelado; únicamente correcciones y aceptación basada en evidencia.

### Candidata RC14 aprobada en CI
[Registro de candidata técnica congelada](docs/ACCEPTED_CANDIDATE.md): commit exacto, artefactos, hashes y requisitos para evaluación local. Hitos B–F pendientes; no lanzamiento comercial.

### Procedencia de compilación RC14
[Verificación criptográfica de artefactos](docs/PROVENANCE_ACCEPTANCE.md): atestaciones GitHub/Sigstore configuradas para main, sin firma nativa ni autorización comercial. Validación de esta configuración pendiente.

### Verificación integral de entrega
[DELIVERY_VERIFICATION.md](docs/DELIVERY_VERIFICATION.md): verificador local de integridad y atestaciones de los cinco archivos, con commit exacto y workflow fijo. No ejecuta el paquete. CI pendiente.

### Consolidación de código RC14
[CODE_CONSOLIDATION.md](docs/CODE_CONSOLIDATION.md): revisión focalizada de dependencias, límites de respaldo e inventario de distribución; revalidación pendiente. Sin expansión operativa.

### Aceptación analítica local RC14
[Guía de comprobación local](docs/LOCAL_HARDWARE_ACCEPTANCE.md): comando local-acceptance, doce módulos con datos sintéticos, historial, respaldo y recuperación en carpeta nueva. Sin minería ni medición energética. Revisión previa del paquete y CI pendientes.

## RC15 — Instrumentación de solo lectura
`obelisco-console instrumentation` identifica adaptadores de pantalla, canales térmicos CPU compatibles en Linux y ausencia de potencia de pared. `--measurement` admite un registro histórico externo declarado, no verificado. [Documentación](docs/HARDWARE_INSTRUMENTATION.md). No inicia minería.

## RC16 — Panel de hardware
Desde el lanzador, abre Panel de hardware o usa `obelisco-console dashboard`. Actualización explícita de inventario, canales térmicos y lectura de registros externos declarados. Panel web de informes enriquecido. [Guía RC16](docs/HARDWARE_DASHBOARD.md). Sin monitorización continua, control de hardware o minería.

## RC17 — Evidencia de medición
`obelisco-console measurement-study --example` demuestra el cálculo sobre datos sintéticos; `--input` revisa registros declarados de un medidor externo. Energía, duración, potencia media e intervalos de incertidumbre declarada; sin extrapolar huecos ni certificar mediciones. [Guía RC17](docs/MEASUREMENT_STUDY.md).

## RC18 — Estudio contable
`obelisco-console cost-study --example` o `--input ARCHIVO.json`: revisión de costes energéticos de intervalos declarados, con límites monetarios COP y balance contable opcional. [Guía RC18](docs/COST_STUDY.md). No extrapolación ni rentabilidad verificada.

## RC19 — Treasury Engine (fundamentos)
Revisión local de dirección pública XMR mediante checksum Keccak, destino declarativo y reutilización separada de informes de recompensas y costos. `python -m obelisco treasury --example` (checkout) u `obelisco-console treasury --example` (paquete analítico). Sin custodia, API, transferencia, saldo verificado ni autorización de minería. [Guía RC19](docs/TREASURY_ENGINE.md).

## RC20 — Mining Pool Integration
Primer adaptador MoneroOcean, importación offline de estadísticas, primera página de pagos y política declarada. `python -m obelisco pool-report --example` o `obelisco-console pool-report --example`. Consulta HTTPS de solo lectura exclusivamente desde checkout, consentimiento explícito; sin minería, credenciales, saldo verificado ni transferencias. [Guía RC20](docs/POOL_INTEGRATION.md).

## RC21 — Payment Verification
Conciliación local de TXID, importe atómico, confirmaciones y bloqueo declarados de la billetera contra primera página del pool. `python -m obelisco payment-review --example` o `obelisco-console payment-review --example`. Sin consulta wallet/RPC, verificación on-chain independiente, saldo o beneficio realizado. [Guía RC21](docs/PAYMENT_VERIFICATION.md).

## RC22 — Profitability Engine
Revisión contable de cohortes de pagos XMR, energía del período, costos declarados, valoración y conversiones declaradas separadas. `python -m obelisco profitability --example` o `obelisco-console profitability --example`. Sin beneficio verificado, atribución de producción, órdenes ni transferencias. [Guía RC22](docs/PROFITABILITY_ENGINE.md).

## RC23 — Exchange Gateway
Revisión offline de ruta declarada XMR a BTC/USDT, coincidencia de red, cotización, comisiones, mínimos y requisitos declarados. `python -m obelisco exchange-review --example` o `obelisco-console exchange-review --example`. Sin conexión a exchange, orden, firma, transferencia ni autorización. [Guía RC23](docs/EXCHANGE_GATEWAY.md).

## RC24 — Treasury Dashboard
Panel Tk de tesorería local: desde el lanzador seleccione Panel de tesorería, o `python -m obelisco treasury-dashboard` / `obelisco-console treasury-dashboard`. Abre sin datos; demostración explícita o importación manual de expediente. CLI `treasury-summary --example` / `--input treasury-dashboard.local.json`. No saldo ni beneficio verificado, custodia o transferencias. [Guía RC24](docs/TREASURY_DASHBOARD.md).

## RC25 — Integrated Acceptance
Aceptación sintética integrada: `obelisco-console financial-check` (también `python -m obelisco financial-check` desde fuente) y `obelisco-console integrated-acceptance NEW_DIRECTORY --confirm` (paquete revisado). 16 casos financieros, 12 módulos analíticos y nueve fixtures; informe explícito, sin minería o fondos reales. [Guía de aceptación](docs/INTEGRATED_ACCEPTANCE.md).

## RC26 — Physical evidence review
Protocolo pasivo de tres intervalos, sin cargas ni minería. `obelisco-console physical-template` imprime plantilla vacía; `physical-review --example` o `physical-review --input physical.local.json` revisa registros y errores declarados. No certifica calibración o hardware. [Guía RC26](docs/PHYSICAL_VALIDATION.md).

## RC27 — Supervised comparison evidence
Revisión offline de 12 pares contrabalanceados, protocolo declarado y límites retrospectivos. `comparison-template`, `comparison-review --example` o `comparison-review --input comparison.local.json` en CLI analítica o fuente. No ejecuta minería o benchmark; [guía RC27](docs/SUPERVISED_COMPARISON.md).

## RC28 — Financial Validation
Revisión offline separada de costos eléctricos experimentales por millón de hashes y punto de equilibrio de cohorte de pagos. `financial-template`, `financial-validation --example` o `financial-validation --input financial.local.json`. Sin atribución de producción, cotización en vivo, beneficio verificado ni autorización. [Guía RC28](docs/FINANCIAL_VALIDATION.md).

## RC29 — Internal release audit
[Findings and acceptance gates](docs/RC29_RELEASE_AUDIT.md). The source project includes an experimental operational CLI; it is NOT the analysis-only package. Only artifacts generated through the reviewed allowlist build are analysis-only candidates. No stable release or operational approval; freeze feature expansion and obtain independent/local evidence.

## RC30 — Performance Engineering
Optimización analítica de ajuste térmico, GP compartido e índice de historial para espacios nuevos; equivalencia numérica y pruebas comparativas. RC29 se conserva como candidata congelada. [Informe RC30](docs/RC30_PERFORMANCE.md). No nueva capacidad operativa.

## RC30 — Code signing readiness
[Signing and review gates](docs/RC30_SIGNING_READINESS.md). Reviewer-only signature screening, not a signed distribution or public release. Existing RC30 remains unsigned.
## Private owner evaluation
Owner scope: private personal research/mining on owned hardware, no commercial distribution. Commercial signing/release work deferred. Start with read-only OS and source preflight diagnostics; see [PERSONAL_ACCEPTANCE](docs/PERSONAL_ACCEPTANCE.md). No change to experimental execution safety or analysis distribution allowlist.
