# Obelisco Crypto Mining

**v0.1.0 · Laboratorio local de minería CPU y eficiencia energética**

Obelisco es una capa de diagnóstico, experimentación y control sobre XMRig para estudiar minería de Monero (XMR/RandomX) en un computador propio, sin ASIC. No es un nuevo algoritmo criptográfico ni promete rentabilidad. El código no inicia minería al instalarse, no descarga ejecutables ni opera remotamente.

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

### 2. Benchmark offline (carga CPU)

Descarga XMRig manualmente desde https://github.com/xmrig/xmrig/releases y verifica la integridad del archivo contra el checksum de la publicación oficial. Extrae el ejecutable y comprueba su SHA-256; no desactives protecciones de seguridad. Copia `config.example.json` a `config.local.json` y edita `binary` y `sha256` con los valores reales. Windows: usa barras / en la ruta JSON o escapa las barras invertidas. Linux: requiere permisos de ejecución en el archivo. Usa la versión compatible con la red/algoritmo vigente.

```sh
python -m obelisco benchmark --config config.local.json --threads 2 --seconds 120 --confirm
```

El benchmark usa el modo local 1M de XMRig, sin enviar resultados al servicio de benchmark. Puede alcanzar el límite de tiempo antes de completar 1M hashes. El resultado es salida de XMRig y no constituye una recompensa. Supervisa temperatura y consumo con herramientas del fabricante y un vatímetro; detén con Ctrl+C ante sobrecalentamiento o problemas. No existe aún protección térmica automática ni límite de vatios.

### 3. Minería real opcional

Crea una wallet XMR con software oficial, elige un pool confiable compatible con Monero y TLS y consulta su dirección host:puerto, huella SHA-256 del certificado si está publicada y política de comisiones. Rellena los campos `pool`, `wallet` (solo dirección pública estándar), `tls_fingerprint` y `password` según el pool. La huella debe verificarse por un canal confiable. Nunca incluyas seed ni claves privadas.

```sh
python -m obelisco mine --config config.local.json --threads 2 --seconds 300 --confirm
```

La sesión termina al límite configurado o Ctrl+C. Se muestra la actividad en la consola. No hay autoinicio, ejecución oculta, API pública ni distribución remota. XMRig puede aplicar su donación predeterminada; el pool puede cobrar comisiones y exigir mínimo de retiro. No se usa una wallet predeterminada de Obelisco.

### 4. Optimización experimental

Registra tasas estables y potencia incremental medida con el mismo equipo, algoritmo y condiciones. Ejemplo:

```sh
python -m obelisco rank experiments/example.csv
```

La tabla ordena mediciones por H/J (H/s dividido por W). El CSV de ejemplo es sintético, no una prueba real. No se aplica automáticamente ninguna configuración.

## Estructura

- `obelisco/cli.py`: comandos y consentimiento explícito.
- `obelisco/hardware.py`: diagnóstico local, sin datos de identificación personal.
- `obelisco/economics.py`: modelo de energía, ingresos y margen.
- `obelisco/engine.py`: integración acotada de XMRig.
- `obelisco/optimizer.py`: comparación de mediciones experimentales.
- `tests/`: pruebas unitarias sin ejecutar minería.
- `docs/ARCHITECTURE.md`: arquitectura, criterios de aceptación y roadmap.

## Seguridad y alcance

Solo en equipos propios o con autorización explícita del propietario. No utilizar CI, VPS, equipos escolares o de trabajo sin autorización específica para minería. Las pruebas unitarias no minan. No elevar privilegios, desactivar antivirus ni alterar protecciones térmicas. El consumo de CPU sigue siendo real. El hash del ejecutable comprueba identidad respecto al checksum que el operador haya verificado; no certifica por sí mismo que el binario sea seguro.

Referencias: [Monero Mining](https://www.getmonero.org/get-started/mining/), [XMRig CLI](https://xmrig.com/docs/miner/command-line-options), [RandomX](https://github.com/tevador/RandomX). XMRig es software separado con su propia licencia GPL-3.0; no se redistribuye aquí. La licencia del código propio queda pendiente de decisión del propietario.
