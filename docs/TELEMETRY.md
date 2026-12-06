# Telemetría v0.2

## Linux
Lee todos los temp*_input de controladores coretemp, k10temp, zenpower o cpu_thermal y toma el máximo. No ejecuta comandos ni necesita root. Si un sensor descubierto falla, la sesión se detiene. Confirma la lectura con una herramienta del fabricante. No se calcula potencia desde temperatura.

## Windows
Se admite un exportador local confiable instalado/configurado por el usuario; no se distribuye ni instala dicho exportador. Debe escribir atómicamente un JSON actualizado cada 1-2 segundos:

    {"timestamp": 1780000000.0, "temperature_c": 52.3, "wall_watts": null}

El timestamp anterior es solo ejemplo; debe ser Unix epoch en segundos generado al medir, no al releer datos viejos. temperature_c es la máxima temperatura CPU relevante, wall_watts es opcional y solo debe contener potencia de pared medida por instrumento real; no usar potencia de paquete CPU como potencia de pared. Sustituye el bloque sensor de config.local.json:

    {"type": "json", "path": "C:/Sensors/cpu.json", "max_age_seconds": 5}

Protege la ruta contra modificaciones de terceros. No uses datos sintéticos para autorizar minería. Datos caducados, adelantados, retrocesos de timestamp, valores fuera de rango y JSON inválido bloquean o detienen la sesión.

## Controles
- safety.max_temperature_c: inicial 75 °C, configurable entre 40 y 85; respeta el límite específico del equipo.
- safety.poll_seconds: 0.5 a 5 s; predeterminado 2.
- safety.max_wall_watts: null desactiva el umbral de potencia; un número obliga a disponer de medición de pared.
- baseline_wall_watts: medición previa con vatímetro, opcional, no estimada.
- results/session-*.csv: UTC, segundos, modo, hilos, temperatura, potencia total, potencia incremental (si hay base) y evento. Los campos desconocidos quedan vacíos. No contiene wallet ni credenciales.
- Códigos: 0 fin normal/timeout, 2 error previo o error de registro, 3 parada de seguridad durante sesión, 130 interrupción, otros códigos del motor posibles.

El muestreo no es protección de hardware en tiempo real, y la parada puede tardar varios segundos. Mantén supervisión presencial y protecciones del fabricante. No hay reinicio automático. Integración con sensores físicos y XMRig pendiente de validación en un equipo real.

## Personal LHM passive diagnostic
Observed owner CSV has two headers (sensor IDs and labels), invariant comma/decimal-dot format and month/day/year local timestamps; 139 columns and nine consecutive samples in the supplied short extract. No raw owner log committed. Developer-only `python -m tools.lhm_passive PATH_TO_CURRENT_CSV --utc-offset=-05:00` reads bounded head/tail, requires explicit offset, exact selected IDs/labels, complete rows, 3–10 consecutive samples with max 2-second gaps and last sample age <=5 seconds (1 second future tolerance). Uses max Core Max and CPU Package, reports peak against provisional 75 C, package power separately; wall watts unknown. Read-only stdout diagnostic, not engine JSON format, no exporter, no workload or authorization. No automatic trust of CSV writer, physical calibration, DST inference or integration with operational sensor; independently validate actual time zone, source, continuity and fail-safe behavior before considering a live adapter. Historical log cannot pass live freshness check. CI pending.

## Passive multi-file review
Developer-only tools.lhm_rotation_review reads up to 30 latest matching regular files, bounded enumeration, file size and rows. Refuses partial or changing files, validates sensor identity including /ram/data/1 (Memory Available, LHM GiB), and retains conservative temperature maximum and minimum memory across duplicate timestamps. Missing seconds and duplicates remain flags; no interpolation, no authorization. 75 C and 3 GiB are provisional screening thresholds, not manufacturer limits or a live Memory Guard. Single snapshot, no persistent monitoring or live engine integration. A stable captured copy may be reviewed offline; stale history cannot be treated as live evidence. Owner archive reinspection: 336 rows, 323 unique seconds, 13 extra duplicate rows, 15 missing seconds, peak 97 C, 30 rows at/above 75 C. Raw logs excluded. No change to operational safeguards. CI pending.
