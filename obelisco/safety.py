"""Bounded foreground supervision; stop on telemetry or log failure."""
import subprocess
import time
from .telemetry import SensorError, finite

def check(sample, limit, power_limit=None):
    temperature = finite(sample.temperature_c, -10, 125, "CPU °C")
    if sample.wall_watts is not None:
        finite(sample.wall_watts, 0, 10000, "Potencia de pared")
    if temperature >= limit:
        raise SensorError("Límite térmico alcanzado.")
    if power_limit is not None:
        if sample.wall_watts is None:
            raise SensorError("No existe medición de potencia requerida.")
        if sample.wall_watts >= power_limit:
            raise SensorError("Límite de potencia de pared alcanzado.")

def stop(process):
    if process.poll() is None:
        try:
            process.terminate()
        except ProcessLookupError:
            process.wait(timeout=3)
            return
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            process.wait(timeout=3)

def supervise(process, sensor, log, seconds, limit, interval, power_limit=None, clock=time.monotonic):
    start = clock()
    event, code = "timeout", 0
    try:
        while True:
            elapsed = clock() - start
            status = process.poll()
            if status is not None:
                event, code = "process_exit", status
                break
            if elapsed >= seconds:
                break
            sample = sensor.read()
            log.record(elapsed, sample)
            check(sample, limit, power_limit)
            try:
                process.wait(timeout=min(interval, max(0.001, seconds - (clock() - start))))
            except subprocess.TimeoutExpired:
                continue
    except (SensorError, OSError, ValueError) as exc:
        print(f"Parada de seguridad: {exc}", flush=True)
        event, code = "safety_stop", 3
    except KeyboardInterrupt:
        event, code = "interrupted", 130
    finally:
        stop(process)
        log.record(clock() - start, event=event)
    return code

def limits(config):
    safety = config.get("safety", {})
    if not isinstance(safety, dict):
        raise SensorError("Configuración safety inválida.")
    if set(safety) - {"max_temperature_c", "poll_seconds", "max_wall_watts"}:
        raise SensorError("Campos safety desconocidos.")
    temp = finite(safety.get("max_temperature_c", 75), 40, 85, "Límite térmico")
    interval = finite(safety.get("poll_seconds", 2), 0.5, 5, "Intervalo")
    power = safety.get("max_wall_watts")
    if power is not None:
        power = finite(power, 1, 10000, "Límite potencia")
    return temp, interval, power
