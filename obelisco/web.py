"""Loopback-only research console; no mining endpoints."""
import json
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
from . import __version__
from .history import History
from .validation import strict_json
from .workbench import TASKS, MAX_INPUT, execute, summary

ASSETS = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript"),
          "/brand-gold.webp": ("brand-gold.webp", "image/webp")}
MAX_BODY = 12_100_000

class LocalServer(ThreadingHTTPServer):
    daemon_threads = False
    def __init__(self, workspace, port=8765):
        self.workspace = Path(workspace).resolve()
        self.history = History(self.workspace / "results" / "history.sqlite3")
        self.token = secrets.token_urlsafe(32)
        self.slots = threading.BoundedSemaphore(8)
        self.analysis_lock = threading.Lock()
        super().__init__(("127.0.0.1", port), Handler)
        self.host = "127.0.0.1:" + str(self.server_port)
        self.origin = "http://" + self.host
    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise
    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()

class Handler(BaseHTTPRequestHandler):
    server_version = "Obelisco"
    sys_version = ""
    def setup(self):
        self.request.settimeout(8)
        super().setup()
    def log_message(self, format, *args):
        pass
    def send_payload(self, code, body, mime):
        self.send_response(code)
        self.send_header("Content-Type", mime if mime.startswith("image/") else mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
    def reply(self, code, obj):
        self.send_payload(code, json.dumps(obj, ensure_ascii=False, allow_nan=False,
                                          separators=(",", ":")).encode("utf-8"), "application/json")
    def permitted(self, api=False, post=False):
        hosts = self.headers.get_all("Host") or []
        origins = self.headers.get_all("Origin") or []
        fetch_sites = self.headers.get_all("Sec-Fetch-Site") or []
        if fetch_sites and fetch_sites not in (["same-origin"], ["none"]):
            self.reply(403, {"error": "Contexto de navegación no autorizado."})
            return False
        if hosts != [self.server.host] or (origins and origins != [self.server.origin]) or (post and origins != [self.server.origin]):
            self.reply(403, {"error": "Origen local no autorizado."})
            return False
        if api:
            tokens = self.headers.get_all("X-Obelisco-Token") or []
            if len(tokens) != 1 or not secrets.compare_digest(tokens[0].encode("utf-8"), self.server.token.encode("ascii")):
                self.reply(403, {"error": "Sesión local no autorizada."})
                return False
        return True
    def do_GET(self):
        if not self.permitted(api=self.path.startswith("/api/")):
            return
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            body = files("obelisco").joinpath("web_assets").joinpath(name).read_bytes()
            if name == "index.html":
                body = body.replace(b"__LOCAL_TOKEN__", self.server.token.encode("ascii"))
            self.send_payload(200, body, mime)
        elif self.path == "/api/status":
            self.reply(200, {"version": __version__, "mode": "local_analysis_only",
                             "tasks": [{"id": k, "label": v[0], "needs_input": v[1] is not None,
                                        "example": v[1] is not None and (self.server.workspace / "experiments" / v[1]).is_file()}
                                       for k, v in TASKS.items()]})
        elif self.path == "/api/history":
            try:
                self.reply(200, {"reports": self.server.history.list()})
            except Exception:
                self.reply(500, {"error": "No se pudo leer el historial."})
        elif re.fullmatch(r"/api/history/[a-f0-9]{32}", self.path):
            try:
                report = self.server.history.get(self.path.rsplit("/", 1)[1])
                self.reply(200, {"report": report, "summary": summary(report)})
            except ValueError:
                self.reply(404, {"error": "Informe inexistente o dañado."})
            except Exception:
                self.reply(500, {"error": "No se pudo leer el informe."})
        else:
            self.reply(404, {"error": "Ruta desconocida."})
    def do_POST(self):
        if not self.permitted(api=True, post=True):
            return
        if self.path != "/api/run":
            self.reply(404, {"error": "Ruta desconocida."})
            return
        lengths = self.headers.get_all("Content-Length") or []
        if self.headers.get("Transfer-Encoding") is not None or len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,8}", lengths[0]):
            self.reply(400, {"error": "Longitud inválida."})
            return
        length = int(lengths[0])
        if not 1 <= length <= MAX_BODY:
            self.reply(413, {"error": "Entrada demasiado grande o vacía."})
            return
        if len(self.headers.get_all("Content-Type") or []) != 1 or self.headers.get_content_type() != "application/json":
            self.reply(415, {"error": "Se requiere JSON."})
            return
        if not self.server.analysis_lock.acquire(blocking=False):
            self.reply(409, {"error": "Ya hay un análisis en curso."})
            return
        try:
            try:
                body = self.rfile.read(length)
                if len(body) != length:
                    raise ValueError("Cuerpo incompleto.")
                report = self.run_analysis(strict_json(body.decode("utf-8")))
                key = self.server.history.add(report)
                response = {"id": key, "report": report, "summary": summary(report)}
            except TimeoutError:
                self.reply(408, {"error": "Tiempo de lectura agotado."})
                return
            except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
                self.reply(400, {"error": "Entrada inválida o incompatible con el módulo."})
                return
            except Exception:
                self.reply(500, {"error": "No se pudo completar o guardar el análisis."})
                return
            self.reply(200, response)
        finally:
            self.server.analysis_lock.release()
    def run_analysis(self, data):
        if not isinstance(data, dict) or set(data) != {"task", "mode", "content"}:
            raise ValueError("Esquema inválido.")
        task, mode, content = data["task"], data["mode"], data["content"]
        if not isinstance(task, str) or task not in TASKS:
            raise ValueError("Tarea no permitida.")
        fixture = TASKS[task][1]
        if fixture is None:
            if mode != "none" or content is not None:
                raise ValueError("No se necesita archivo.")
            return execute(task)
        if mode == "example" and content is None:
            return execute(task, self.server.workspace / "experiments" / fixture)
        if mode != "upload" or not isinstance(content, str):
            raise ValueError("Entrada inválida.")
        raw = content.encode("utf-8")
        if not 1 <= len(raw) <= MAX_INPUT:
            raise ValueError("Entrada fuera de límites.")
        with TemporaryDirectory(prefix="obelisco-web-") as d:
            path = Path(d) / ("input.csv" if task == "research" else "input.json")
            path.write_bytes(raw)
            return execute(task, path)

def serve(workspace=".", port=8765):
    if type(port) is not int or (port != 0 and not 1024 <= port <= 65535):
        raise ValueError("Puerto local 0 (automático) o entre 1024 y 65535 requerido.")
    with LocalServer(workspace, port) as server:
        print("Obelisco Research Web: " + server.origin + " | Ctrl+C para cerrar.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
