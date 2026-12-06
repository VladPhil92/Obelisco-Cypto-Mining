"""Static algorithm registry and advisory hardware compatibility.

No downloads, third-party plugin loading, device access or execution.
Memory floors are conservative local screening assumptions, not protocol guarantees.
"""
from dataclasses import dataclass, asdict
from .twin import number, integer, exact_keys

@dataclass(frozen=True)
class Algorithm:
    id: str
    coin: str
    unit: str
    device: str
    memory_floor_gib: float
    backend: str | None
    execution_status: str
    reference: str

REGISTRY = {
    "randomx": Algorithm("randomx", "XMR", "H/s", "cpu", 4, "xmrig", "experimental_local", "https://github.com/tevador/RandomX"),
    "kawpow": Algorithm("kawpow", "RVN", "H/s", "gpu", 0, None, "analysis_only", "https://github.com/RavenProject/Ravencoin"),
    "autolykos2": Algorithm("autolykos2", "ERG", "H/s", "gpu", 0, None, "analysis_only", "https://github.com/ergoplatform/ergo"),
    "sha256d": Algorithm("sha256d", "BTC", "H/s", "asic", 0, None, "analysis_only", "https://github.com/bitcoin/bitcoin"),
}

def lookup(algorithm):
    if not isinstance(algorithm, str) or algorithm not in REGISTRY:
        raise ValueError("Algoritmo no registrado.")
    return REGISTRY[algorithm]

def catalog():
    return {"schema": 1, "algorithms": [asdict(a) for a in REGISTRY.values()],
            "notes": "Registro de investigación, no certificación de compatibilidad. Requisitos GPU dependen de época y backend. Solo RandomX/XMRig tiene adaptador local experimental."}

def compatibility(algorithm, device, memory_gib, os_name, architecture,
                  gpu_required_gib=None):
    spec = lookup(algorithm)
    if device not in ("cpu", "gpu", "asic"):
        raise ValueError("Tipo de dispositivo inválido.")
    if memory_gib is not None:
        memory_gib = number(memory_gib, 0, 16384, "memory_gib")
    if not isinstance(os_name, str) or not isinstance(architecture, str):
        raise ValueError("SO o arquitectura inválida.")
    if gpu_required_gib is not None:
        gpu_required_gib = number(gpu_required_gib, .01, 1024, "gpu_required_gib")
    reasons, unknown = [], []
    if device != spec.device:
        reasons.append("device_mismatch")
    if spec.device == "cpu":
        if memory_gib is None:
            unknown.append("ram_unknown")
        elif memory_gib < spec.memory_floor_gib:
            reasons.append("below_local_ram_screening_floor")
        if os_name not in ("Windows", "Linux"):
            unknown.append("os_not_tested")
        if architecture.lower() not in ("amd64", "x86_64", "aarch64", "arm64"):
            unknown.append("architecture_not_screened")
    elif spec.device == "gpu":
        if gpu_required_gib is None:
            unknown.append("current_algorithm_memory_requirement_missing")
        if memory_gib is None:
            unknown.append("vram_unknown")
        if memory_gib is not None and gpu_required_gib is not None and memory_gib < gpu_required_gib:
            reasons.append("insufficient_declared_vram")
        unknown.append("gpu_driver_and_backend_unverified")
    else:
        unknown.append("asic_model_and_firmware_unverified")
    status = "incompatible" if reasons else "unknown" if unknown else "candidate"
    return {"status": status, "reasons": reasons+unknown,
            "execution_status": spec.execution_status,
            "operational_authorization": False}
