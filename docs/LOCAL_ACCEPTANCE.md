# Obelisco RC14 — registro de aceptación local (sin minería)

Este registro se usa para cerrar los hitos A–C de EXECUTION_PLAN.md, no para declarar resultados inexistentes. RC14 inicial 609a428d8846fd0831128d204942a5fa9027a5f4: 22/24 trabajos CI aprobados; fallos Windows/Linux Python 3.12 en distribución por referencia absoluta a widgets de una ventana Toplevel (run 47611092994). La corrección utiliza nombres relativos a la ventana y añade comprobaciones de exportación, cancelación, verificación de copia y rechazo de restauración repetida. Revalidación del commit corregido pendiente.

## Requisitos previos (hito B)
- Identificar commit exacto y workflow aprobado; descargar los cinco archivos del artefacto correspondiente, conservar el manifiesto y el inventario.
- Revisar el código, dependencias, licencias de uso interno y procedencia con un revisor independiente. La revisión individual de alertas está pendiente: acceso desde la pestaña Security / Code scanning del repositorio, no inferir ausencia de alertas del éxito del workflow.
- Verificar la procedencia de forma independiente y usar el verificador de RELEASE_GOVERNANCE.md desde una copia fuente revisada. Las huellas SHA-256 solas no autentican al distribuidor. No ejecutar si hay dudas de procedencia o alertas sin resolver.
- Registrar la autorización de evaluación analítica interna; no desactivar el antivirus, ni ejecutar como administrador para evitar advertencias.

## Registro por equipo (completar localmente)
Fecha UTC: pendiente
Versión: 1.0.0rc14
Commit exacto: pendiente
SHA-256 del manifiesto verificado de forma independiente: pendiente
Sistema operativo y versión: pendiente
Arquitectura, CPU, RAM: pendiente
Python instalado previamente (sí/no): pendiente
Revisor: pendiente

| ID | Prueba manual | Resultado esperado | Observado / estado |
|---|---|---|---|
| C01 | Extraer paquete revisado y abrir ejecutable | Lanzador visible, sin elevación, sin minería | NOT RUN |
| C02 | Diagnóstico | CPU, RAM, recursos y limitaciones visibles | NOT RUN |
| C03 | Crear espacio de trabajo separado | Ejemplos presentes, archivos previos intactos | NOT RUN |
| C04 | Ejecutar los doce módulos con ejemplos sintéticos | Informes válidos, origen identificado, sin autorización operativa | NOT RUN |
| C05 | Cerrar y reabrir | Historial persistente y preferencias conservadas | NOT RUN |
| C06 | Abrir centro de respaldo desde el lanzador | Ventana modal y controles accesibles | NOT RUN |
| C07 | Exportar informe y crear copia fuera del espacio | Archivos nuevos válidos, sin sobrescritura | NOT RUN |
| C08 | Verificar y restaurar copia a directorio nuevo | Informes y preferencias recuperados; repetición rechazada | NOT RUN |
| C09 | Cancelar operación y cerrar | Sin cambios inesperados ni procesos residuales | NOT RUN |
| C10 | Repetir en equipo limpio sin Python | Ejecutable autónomo funcional en plataforma soportada | NOT RUN |

Registrar PASS/FAIL/NOT RUN y evidencia redactada por prueba. No subir claves, datos personales ni informes privados al repositorio. Los resultados CI no completan esta tabla. Cualquier fallo bloqueante exige corrección y regresión. Pruebas físicas, contención, firma, licencia propia, revisión independiente y SBOM integral siguen pendientes; ningún resultado autoriza minería o lanzamiento comercial.

Corrección RC14 aprobada: e5f60b5f547a500857b1fe03c5db3b444576dd53. Usar ACCEPTED_CANDIDATE.md para identificar los artefactos, huellas y requisitos de revisión. C01–C10 permanecen NOT RUN.

Automated analytical subset: see LOCAL_HARDWARE_ACCEPTANCE.md for explicit local-acceptance command and receipt. This does not replace C01–C10 manual acceptance or independent review. No real-user evidence recorded yet.
