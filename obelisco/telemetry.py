"""Local sensor adapters and session CSV; never launches an exporter."""
import csv
import math
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from .validation import read_json

CPU_DRIVERS = {"coretemp", "k10temp", "zenpower", "cpu_thermal"}

class SensorError(ValueError):
    pass

def finite(value, low, high, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SensorError(f"{label}: valor numérico requerido.")
    if not low <= value <= high or not math.isfinite(value):
        raise SensorError(f"{label}: valor inválido.")
    return float(value)

@dataclass(frozen=True)
class Sample:
    temperature_c: float
    wall_watts: float | None = None

def discover(root=Path("/sys/class/hwmon")):
    paths = []
    for node in sorted(root.glob("hwmon*")):
        try:
            if (node / "name").read_text().strip() in CPU_DRIVERS:
                paths.extend(sorted(node.glob("temp*_input")))
        except OSError:
            continue
    return paths

class LinuxSensor:
    def __init__(self, paths=None):
        self.paths = list(discover() if paths is None else paths)
        if not self.paths:
            raise SensorError("No se detectó sensor CPU compatible en sysfs.")
    def read(self):
        try:
            values = [finite(float(p.read_text().strip()) / 1000, -10, 125, "CPU °C") for p in self.paths]
        except (OSError, ValueError) as exc:
            raise SensorError("Lectura térmica sysfs fallida.") from exc
        return Sample(max(values))

class JsonSensor:
    def __init__(self, path, max_age=5, clock=time.time):
        self.path = Path(path).expanduser()
        self.max_age = finite(max_age, 1, 10, "Antigüedad máxima")
        self.clock = clock
        self.previous_timestamp = None
    def read(self):
        try:
            data = read_json(self.path, 8192)
            if not isinstance(data, dict):
                raise SensorError("JSON de sensor inválido.")
            if set(data) - {"timestamp", "temperature_c", "wall_watts"}:
                raise SensorError("Campos de sensor desconocidos.")
            stamp = finite(data.get("timestamp"), 0, 1e12, "Timestamp Unix")
            now = finite(self.clock(), 0, 1e12, "Reloj del sensor")
            age = now - stamp
            if age < -1 or age > self.max_age:
                raise SensorError("Lectura térmica vencida o adelantada.")
            if self.previous_timestamp is not None and stamp < self.previous_timestamp:
                raise SensorError("Timestamp de sensor retrocedió.")
            temp = finite(data.get("temperature_c"), -10, 125, "CPU °C")
            power = data.get("wall_watts")
            if power is not None:
                power = finite(power, 0, 10000, "Potencia de pared")
            self.previous_timestamp = stamp
            return Sample(temp, power)
        except (OSError, ValueError) as exc:
            raise SensorError(f"Sensor JSON no válido: {exc}") from exc

def sensor_from_config(config):
    source = config.get("sensor", {"type": "linux"})
    if not isinstance(source, dict):
        raise SensorError("Configuración de sensor inválida.")
    if source.get("type", "linux") == "linux" and set(source) <= {"type"}:
        return LinuxSensor()
    if source.get("type") == "json" and set(source) <= {"type", "path", "max_age_seconds"} and isinstance(source.get("path"), str) and source["path"]:
        return JsonSensor(source["path"], source.get("max_age_seconds", 5))
    raise SensorError("Configura sensor linux o JSON local confiable.")

class SessionLog:
    def __init__(self, directory, threads, mode, baseline_watts=None):
        self.baseline = None if baseline_watts is None else finite(baseline_watts, 0, 10000, "Potencia base")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / ("session-" + uuid4().hex + ".csv")
        self.file = self.path.open("x", newline="", encoding="utf-8")
        self.writer = csv.writer(self.file)
        self.writer.writerow(["utc", "elapsed_s", "mode", "threads", "temperature_c", "wall_watts", "incremental_watts", "event"])
        self.threads, self.mode = threads, mode
        self.file.flush()
    def record(self, elapsed, sample=None, event="sample"):
        power = None if sample is None else sample.wall_watts
        delta = None if power is None or self.baseline is None else power - self.baseline
        self.writer.writerow([datetime.now(timezone.utc).isoformat(), round(elapsed, 3), self.mode,
                              self.threads, None if sample is None else sample.temperature_c,
                              power, delta, event])
        self.file.flush()
    def close(self):
        self.file.close()
