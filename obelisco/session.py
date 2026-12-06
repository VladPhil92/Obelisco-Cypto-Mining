"""Foreground lifecycle, persistent exclusion, no automatic restart."""
import json
import os
import time
from pathlib import Path
from uuid import uuid4
from .validation import read_json

TRANSITIONS = {
    "idle": {"preflight"},
    "preflight": {"authorized", "failed"},
    "authorized": {"starting", "failed"},
    "starting": {"running", "unknown"},
    "running": {"stopping"},
    "stopping": {"stopped", "failed", "unknown"},
    "stopped": set(), "failed": set(), "unknown": set(),
}

class SessionState:
    def __init__(self, log, clock=time.monotonic):
        self.state = "idle"
        self.log = log
        self.clock = clock
        self.started = clock()

    def move(self, state):
        if state not in TRANSITIONS[self.state]:
            raise ValueError("Transición de sesión inválida.")
        self.state = state
        self.log.record(max(0, self.clock()-self.started), event="state_"+state)

def default_marker():
    return Path.home()/".obelisco"/"session.lock"

class SessionLease:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else default_marker()
        self.token = None

    def acquire(self):
        if self.token is not None:
            raise ValueError("Bloqueo ya adquirido.")
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        token = uuid4().hex
        try:
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError as exc:
            raise ValueError("Sesión previa activa o no verificada.") from exc
        # Write errors intentionally retain the marker.
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"schema": 1, "token": token, "pid": os.getpid()}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        self.token = token

    def release(self):
        if self.token is None:
            raise ValueError("Bloqueo no adquirido.")
        data = read_json(self.path, 4096)
        if not isinstance(data, dict) or data.get("token") != self.token:
            raise ValueError("Propiedad del bloqueo no verificada.")
        self.path.unlink()
        self.token = None

def session_status(path=None):
    path = Path(path) if path is not None else default_marker()
    blocked = os.path.lexists(path)
    return {"marker_present": blocked, "state": "blocked_or_unverified" if blocked else "no_marker",
            "process_exit_verified": None, "operational_authorization": False}

def controlled_session(log, preflight, launch, monitor, stop, lease=None):
    """Callbacks supplied only by existing foreground execution path."""
    lease = SessionLease() if lease is None else lease
    state = SessionState(log)
    lease.acquire()
    attempted, verified, finished = False, False, False
    process = None
    try:
        try:
            state.move("preflight")
            preflight()
            state.move("authorized")
            state.move("starting")
            attempted = True
            process = launch()
            state.move("running")
            result = monitor(process)
            finished = True
            return result
        finally:
            if not attempted:
                if state.state in ("preflight", "authorized"):
                    state.move("failed")
                elif state.state == "starting":
                    state.move("unknown")
            elif process is None:
                state.move("unknown")
            else:
                try:
                    if state.state == "running":
                        state.move("stopping")
                finally:
                    try:
                        stop(process)
                        verified = process.poll() is not None
                        if not verified:
                            raise RuntimeError("No se confirmó la salida del proceso.")
                    finally:
                        if state.state == "stopping":
                            state.move(("stopped" if finished else "failed") if verified else "unknown")
                        elif state.state == "starting":
                            state.move("unknown")
    finally:
        if not attempted or verified:
            lease.release()
