import os
import platform
from pathlib import Path


def scan():
    cores = os.cpu_count() or 1
    cpu = platform.processor() or platform.machine()
    if platform.system() == "Windows":
        from .instrumentation import windows_cpu_name
        cpu = windows_cpu_name() or cpu
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    ram_gib = None
    try:
        ram_gib = round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30, 2)
    except (AttributeError, ValueError, OSError):
        if platform.system() == "Windows":
            import ctypes
            class Memory(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                    (name, ctypes.c_ulonglong) for name in
                    ("total", "available", "page_total", "page_available", "virtual_total", "virtual_available", "extended")]
            data = Memory()
            data.length = ctypes.sizeof(data)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(data)):
                ram_gib = round(data.total / 2**30, 2)
    return {"os": platform.system(), "architecture": platform.machine(),
            "cpu": cpu, "logical_cpus": cores, "ram_gib": ram_gib,
            "suggested_initial_threads": max(1, min(2, cores // 2)),
            "power_watts": None, "temperature_c": None}
