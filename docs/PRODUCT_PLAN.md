# Obelisco — plan de producto y criterios de entrega

## Visión
Aplicación local de escritorio Windows/Linux para medir, decidir y eventualmente ejecutar minería autorizada de bajo impacto. Obelisco optimiza condiciones, no reemplaza consenso PoW ni promete rentabilidad. Primer motor: RandomX/XMRig externo, único adaptador experimental. GPU y ASIC: análisis solamente.

## Distribución y operación
Preferir una sola aplicación por sesión: navegador del sistema con backend loopback, o Tkinter como alternativa. Instalador firmado para Windows y paquete Linux como objetivo, aún no disponibles. Instalar sin privilegios cuando sea posible; no autostart, servicios permanentes o descargas ocultas. Primera ejecución: diagnóstico hardware, configuración de sensores, consentimiento, benchmark supervisado, estimación económica y configuración manual de destino. El operador elige cuándo iniciar y detener. Un futuro controlador local exclusivo debe verificar checksum, límites, capacidad del sensor, duración, stop y cierre antes de habilitar minería en GUI. Actualmente CLI experimental, GUI solo análisis. No exponer minería por HTTP.

## Diseño
Paleta neutra clara, verde petróleo, tipografía del sistema, navegación lateral, métricas legibles, tablas y SVG simples. Sin animaciones, Electron, CDN, polling permanente, Node runtime ni telemetría externa. Medir CPU/RAM idle, tamaño, tiempo de arranque y consumo de pared; metas iniciales de producto sujetas a verificación: idle <1% CPU del proceso en condiciones definidas, backend <100 MiB RSS sin análisis, activos estáticos <100 KiB sin comprimir. El navegador y el motor tienen consumo adicional. Evaluar accesibilidad teclado/contraste y ventanas pequeñas.

## Recompensas y custodia
Pool convencional acredita shares según sus reglas; saldo pendiente no equivale a fondos recibidos. Pool paga a dirección pública de wallet Monero externa controlada por el usuario según umbral y calendario. Fondos están en blockchain; wallet guarda claves. Obelisco nunca solicita seed, spend key o view key, no custodia ni firma transferencias, no crea wallet predeterminada, no promete pago. El usuario verifica con software de wallet oficial. P2Pool es una investigación futura, no integrado.
SQLite local almacena informes y metadatos, no criptomonedas. Futuro ledger de solo lectura: estimado, pendiente reportado por pool, pago reportado, confirmado por usuario/wallet; no confundir estados. Importación manual o adaptadores de lectura específicos, montos enteros en unidades atómicas, deduplicación y procedencia, sin sumar saldos pendientes y pagos. COP solo valoración con fecha/fuente; sin conversión automática a dinero.
Referencias: https://www.getmonero.org/resources/user-guides/mine-to-pool.html y https://www.getmonero.org/get-started/faq/

## Secuencia
1. v0.8.1: consolidar frontend/backend local, API e historial compartido, CI multiplataforma. Aceptación: pruebas HTTP, paquete incluye activos, pruebas visuales pendientes.
2. v0.9: seguridad y fiabilidad. Revisar amenazas, límites de datos, fallos de disco/sensores, cierre y concurrencia, pruebas de regresión, auditabilidad, dependencias, licencias. Validación de GUI y paquete. No afirmar auditoría completa sin evidencia.
3. v0.9.x: ledger informativo, exportación, configuración local y recuperación de informes. Adaptador de pool solo lectura, con datos de prueba, no credenciales privadas. Diseñar controlador local de sesión y estados; no activar GUI de minería sin validación física.
4. v1.0 experimental: ejecutar en PC autorizado, calibrar sensores, medir consumo base y carga con vatímetro, comparar XMRig bajo las mismas condiciones. Validar 3 o más repeticiones, registro de fallos, pagos reales si hay alguno, resultados negativos también. Comparar H/J y margen después de electricidad.
5. v1.1+: optimización confirmada en equipos diferentes; empaquetado firmado, revisión de licencias y publicación; GPU solo tras adaptadores y sensores específicos. No escalar a una red antes de demostrar utilidad.

## Criterios de decisión
Pruebas unitarias/HTTP sin minería en CI. Pruebas de compatibilidad Windows/Linux, integridad de paquete, UI manual, latencia y recursos medidos. No inferir ganancia real de simulaciones. No instalar agentes globales o servicios sin autorización. Responsable de investigación verifica metodología, calidad verifica CI, seguridad verifica límites, UX comprueba interfaz y producto valida aceptación. Revisión humana antes de versión estable.

## Estado v0.9.0
Conciliación offline inicial y diagnóstico de activos publicados mediante CLI. No es aún ledger integrado al dashboard ni consulta de pool. La auditoría integral y los hitos de instalación permanecen abiertos.

## Estado v0.9.3
Centro de recompensas compartido, conciliación de exportaciones manuales y valoración declarada. Consulta automática de pool, saldo wallet, pagos reales y validación gráfica pendientes. No confundir valor marcado a precio con ganancia.

## Estado v0.9.4
Estudio integrado sintético; sin autorización operativa. Secuencia vigente: 0.9.5 núcleo nativo experimental, 0.9.6 calidad avanzada, 0.9.7 rendimiento, 0.9.8 empaquetado, 0.9.9 auditoría, 1.0 RC validación física. Consultar PHASE_GATES.md.

## Estado v0.9.7
Laboratorio de rendimiento offline con métricas reproducibles, separado del producto. CI describe su propio entorno; no acredita metas físicas. Próximas etapas: empaquetado v0.9.8, auditoría v0.9.9, validación física 1.0 RC.

## Estado v0.9.8
Distribución experimental exclusivamente analítica Wheel/PYZ, no instalador nativo. Python instalado es requisito; sin minería empaquetada. Datos locales separados y desinstalación conserva archivos. Auditoría, firma, licencia y validación física pendientes.
