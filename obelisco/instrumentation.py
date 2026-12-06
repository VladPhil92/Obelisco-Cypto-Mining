"""Read-only local inventory and explicitly declared external measurements.

No driver installation, network, stress workload, control or mining.
"""
import hashlib
import math
import platform
import re
from datetime import datetime, timezone
from pathlib import Path
from .validation import read_bounded, strict_json

CPU_DRIVERS={"coretemp","k10temp","zenpower"}
MAX_METER_BYTES=8192

def clean_text(value):
    if not isinstance(value,str):
        return None
    value=" ".join(value.split())
    return value[:160] if value and all(c.isprintable() for c in value) else None

def windows_cpu_name():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
                            0,winreg.KEY_READ) as key:
            return clean_text(winreg.QueryValueEx(key,"ProcessorNameString")[0])
    except (ImportError,OSError):
        return None

def windows_displays():
    """Enumerate active desktop display adapters, not all installed GPUs."""
    try:
        import ctypes
        from ctypes import wintypes
        class DisplayDevice(ctypes.Structure):
            _fields_=[("cb",wintypes.DWORD),("DeviceName",wintypes.WCHAR*32),
                      ("DeviceString",wintypes.WCHAR*128),("StateFlags",wintypes.DWORD),
                      ("DeviceID",wintypes.WCHAR*128),("DeviceKey",wintypes.WCHAR*128)]
        enumerate_device=ctypes.windll.user32.EnumDisplayDevicesW
        enumerate_device.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,
                                   ctypes.POINTER(DisplayDevice),wintypes.DWORD]
        enumerate_device.restype=wintypes.BOOL
        result=[]
        for index in range(32):
            device=DisplayDevice()
            device.cb=ctypes.sizeof(device)
            if not enumerate_device(None,index,ctypes.byref(device),0):
                break
            # DISPLAY_DEVICE_ATTACHED_TO_DESKTOP; exclude mirroring drivers.
            if device.StateFlags & 1 and not device.StateFlags & 8:
                name=clean_text(device.DeviceString)
                if name and name not in result:
                    result.append(name)
        return [{"label":name,"source":"windows_enum_display_devices",
                 "scope":"desktop_attached_adapter"} for name in result]
    except (AttributeError,ImportError,OSError):
        return []

def sys_text(path):
    try:
        with path.open("rb") as stream:
            raw=stream.read(513)
        if len(raw)>512:
            return None
        return clean_text(raw.decode("ascii"))
    except (OSError,UnicodeError):
        return None

def linux_displays(root=Path("/sys/class/drm")):
    result=[]
    for index in range(32):
        device=root/("card"+str(index))/"device"
        vendor=sys_text(device/"vendor")
        product=sys_text(device/"device")
        if vendor and product and all(re.fullmatch(r"0x[0-9a-fA-F]{4}",v) for v in (vendor,product)):
            result.append({"label":vendor+":"+product,"source":"linux_drm_sysfs",
                           "scope":"drm_card_pci_ids"})
    return result

def linux_temperatures(root=Path("/sys/class/hwmon")):
    """Only known CPU hwmon drivers; keep channel identity and units."""
    result=[]
    for index in range(64):
        folder=root/("hwmon"+str(index))
        driver=sys_text(folder/"name")
        if driver not in CPU_DRIVERS:
            continue
        for channel in range(1,33):
            prefix="temp"+str(channel)
            raw=sys_text(folder/(prefix+"_input"))
            if raw is None or not re.fullmatch(r"-?[0-9]{1,7}",raw):
                continue
            value=int(raw)/1000
            if -40<=value<=150:
                result.append({"driver":driver,"channel":prefix,
                               "label":sys_text(folder/(prefix+"_label")),
                               "value_c":value,"source":"linux_hwmon",
                               "scope":"cpu_sensor_channel"})
            if len(result)>=128:
                return result
    return result

def snapshot():
    system=platform.system()
    displays=windows_displays() if system=="Windows" else linux_displays() if system=="Linux" else []
    temperatures=linux_temperatures() if system=="Linux" else []
    return {"schema":1,"observed_at_utc":datetime.now(timezone.utc).isoformat(),
            "display_adapters":displays,"cpu_temperature_channels":temperatures,
            "temperature_status":"os_reported" if temperatures else "unavailable",
            "wall_power_watts":None,"wall_power_status":"unavailable",
            "physical_hardware_validated":False,
            "notes":"OS-reported inventory/sensor channels, not independently calibrated. No power or GPU computation inferred."}

def utc_timestamp(value):
    if not isinstance(value,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",value):
        raise ValueError("Fecha UTC requerida: YYYY-MM-DDTHH:MM:SSZ.")
    return datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)

def number(value,low,high):
    if type(value) not in (int,float) or not math.isfinite(value) or not low<=value<=high:
        raise ValueError("Medición fuera de límites.")
    return float(value)

def meter_record(data):
    keys={"schema","source","scope","started_at_utc","ended_at_utc","energy_wh",
          "temperature_c","temperature_location"}
    if (not isinstance(data,dict) or set(data)!=keys or type(data["schema"]) is not int
            or data["schema"]!=1 or data["source"]!="operator_declared_external_meter"
            or data["scope"]!="whole_system_wall"):
        raise ValueError("Formato de medición externa inválido.")
    start=utc_timestamp(data["started_at_utc"])
    end=utc_timestamp(data["ended_at_utc"])
    seconds=(end-start).total_seconds()
    if not 1<=seconds<=86400:
        raise ValueError("Intervalo de medición inválido (1–86400 s).")
    energy=number(data["energy_wh"],0,1_000_000)
    watts=energy*3600/seconds
    if watts>100_000:
        raise ValueError("Potencia media declarada fuera de límites.")
    temp=data["temperature_c"]
    location=data["temperature_location"]
    if temp is None:
        if location is not None:
            raise ValueError("Ubicación térmica sin lectura.")
    else:
        temp=number(temp,-40,150)
        if location not in ("ambient","case_surface","external_cpu_sensor"):
            raise ValueError("Ubicación térmica explícita requerida.")
    return {"source":data["source"],"scope":data["scope"],
            "started_at_utc":data["started_at_utc"],"ended_at_utc":data["ended_at_utc"],
            "duration_seconds":seconds,"declared_energy_wh":energy,
            "calculated_mean_wall_watts":round(watts,6),
            "declared_temperature_c":temp,"temperature_location":location,
            "independently_verified":False,"calibration_verified":False,
            "notes":"Operator-declared historical interval. Calculated mean, not current watts or verified measurement."}

def report(measurement=None):
    from .hardware import scan
    external=None
    if measurement is not None:
        raw=read_bounded(measurement,MAX_METER_BYTES)
        external=meter_record(strict_json(raw.decode("utf-8")))
        external["input_sha256"]=hashlib.sha256(raw).hexdigest()
    return {"schema":1,"scope":"read_only_instrumentation",
            "hardware":scan(),"instrumentation":snapshot(),"external_meter":external,
            "physical_hardware_validated":False,"physical_energy_measured":False,
            "mining_performed":False,"operational_authorization":False}
