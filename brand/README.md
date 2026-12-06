# Obelisco Crypto Mining — identidad visual

Referencia: manual de identidad visual aportado por el propietario (4 páginas, propuesta de normalización 01) y sus dos logotipos maestros de 1536 × 1024. La integración no redibuja el símbolo, no altera su composición ni sustituye el logotipo por un icono genérico.

## Aplicación
- Dorado: comunicación institucional y superficies oscuras. Copia WebP reducida a 300 × 200, 2044 bytes, en obelisco/web_assets/brand-gold.webp; original sin recorte ni retoque, solo escala y compresión.
- Monocromático: documentos y fondos claros/neutros; comprobar contraste. Copia de referencia WebP 180 × 120, 3670 bytes, en brand/obelisco-mono.webp. No utilizar sobre fondo oscuro sin comprobar ambas facetas.
- Los archivos maestros y el PDF de origen se entregan aparte en un ZIP para incorporar a brand/originals y brand/; no se han subido los originales grandes a GitHub. Las versiones web reducidas no sustituyen a los archivos maestros.

## Tokens de diseño (manual, p. 2)
| Uso | HEX |
|---|---|
| Obsidiana / fondo | #0B0D11 |
| Grafito / paneles | #151A21 |
| Oro / marca y acción | #D5A45E |
| Bronce / acento claro | #9E713D |
| Marfil / texto | #F1E8DA |
| Blanco / superficies claras | #FFFFFF |
| Éxito | #63D2A0 |
| Alerta | #E9B85E |
| Error | #F08A8A |
| Información | #8DB4E8 |

Proporción orientativa 65/20/10/5. Texto oscuro sobre oro; marfil sobre grafito. Estados con etiqueta explícita, no solo color. El producto actual es exclusivamente analítico: no mostrar minería activa sin evidencia. Colores secundarios de contraste son decisiones de implementación.

## Tipografía (p. 3)
Lato si está instalada; fuentes de sistema de respaldo. Datos: DejaVu Sans Mono si está instalada, fuentes monoespaciadas de respaldo. No se redistribuyen fuentes ni se conectan CDN. Titulares de pantalla 24 px, paneles 17 px, texto 14 px, etiquetas 12 px. La fuente exacta del logotipo no se conoce. Tk utiliza equivalentes en puntos y tipografía de sistema.

## Iconografía (p. 4)
Lineal, retícula de 24 px, trazos de 1,5–2 px, extremos redondeados; tamaños 16/20/24 según uso. Lucide outline es sugerencia del manual, no dependencia instalada. No agregar pictogramas ornamentales ni controles de minería inexistentes. Conservar etiquetas accesibles.

## Integridad
- Dorado optimizado SHA-256: 6b00d55d30011e3097b5ce4f8f5ed2d32bbf98179bc3394f77775284fd013368
- Monocromático optimizado SHA-256: e2fad686c9a215578b0f4e491d41e2689990278c76458fc412a0543e215301c7

Solo el dorado optimizado se sirve y empaqueta en la interfaz web. La referencia monocromática permanece en el repositorio para documentación. El escritorio Tk adopta la paleta y tipografía, no carga WebP de forma nativa. No se modifican motores analíticos ni requisitos de seguridad. La revisión de marca RC1 superó los workflows de navegador y empaquetado. RC2 añade pruebas gráficas desde los paquetes y comparación de huellas de recursos.
