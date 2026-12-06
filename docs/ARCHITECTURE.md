# Arquitectura y roadmap

## v0.1: estación local

CLI -> diagnóstico / modelo económico / ranking -> informes JSON en consola.
CLI -> validación del consentimiento y parámetros -> comprobación de integridad del motor externo -> configuración temporal -> XMRig visible -> cierre al timeout.

El motor criptográfico es externo. No se altera el consenso de Monero. No se almacena una seed ni se custodian activos. El repositorio no contiene binarios ni wallets.

## v0.2: control térmico y telemetría

Preflight de sensor y límites -> inicio explícito -> muestreo local -> CSV -> parada ante fallo, límite o timeout. El sensor sysfs no reporta potencia de pared; el adaptador JSON recibe mediciones de un exportador externo confiable. Los datos no se transmiten. Ver TELEMETRY.md.

## v0.3: motor de investigación offline

Plan aleatorizado -> mediciones importadas -> validación de pares -> restricciones -> ranking robusto descriptivo -> informe JSON. No ejecuta ni aplica perfiles; datos sintéticos separados de recomendaciones sobre hardware. Ver RESEARCH.md.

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
- v0.4: panel local, historial y adaptadores de algoritmos con evaluación comparativa.
- v0.5: diseño de red voluntaria de equipos propios/autorizados; consentimiento revocable y auditoría. No implementado.
- v1.0: revisión de seguridad, rendimiento, licencias y documentación.

## Limitaciones

El límite de hilos no es límite térmico ni energético. La inicialización de RandomX puede generar picos. Las estimaciones no incorporan depreciación, impuestos, refrigeración ni fluctuación de dificultad. No se promete superar XMRig: es la referencia de comparación.
