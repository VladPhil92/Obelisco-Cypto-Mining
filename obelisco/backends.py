"""Explicit static execution adapter dispatch; no dynamic code loading."""
from .algorithms import lookup

class XMRigRandomX:
    id = "xmrig"
    algorithm = "randomx"
    coin = "XMR"
    def run(self, config, threads, seconds, mining=False, confirm=False):
        # Lazy import retains separation between offline analysis and execution.
        from .engine import run
        return run(config, threads, seconds, mining=mining, confirm=confirm)

def select_backend(config):
    if not isinstance(config, dict):
        raise ValueError("Configuración inválida.")
    spec = lookup(config.get("algorithm", "randomx"))
    if spec.execution_status != "experimental_local":
        raise ValueError("Algoritmo disponible solo para análisis; sin adaptador de ejecución.")
    backend = config.get("backend", "xmrig")
    if backend != spec.backend or backend != XMRigRandomX.id:
        raise ValueError("Backend no permitido para este algoritmo.")
    if config.get("device", "cpu") != "cpu":
        raise ValueError("El adaptador actual solo admite CPU.")
    return XMRigRandomX()

def dispatch(config, threads, seconds, mining=False, confirm=False):
    if confirm is not True:
        raise ValueError("Se requiere confirmación explícita para ejecutar carga local.")
    return select_backend(config).run(config, threads, seconds, mining=mining, confirm=confirm)
