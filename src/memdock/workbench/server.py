"""Stdlib HTTP core, security middleware, and F5-safe lifecycle for Workbench."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.resources
import json
import os
from pathlib import Path
import re
import secrets
import threading
import time
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from memdock.config import canonical_path
from memdock.errors import ErrorCode, MemDockError

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)
MAX_BODY_BYTES = 2 * 1024 * 1024
_MAX_TAB_ID_LENGTH = 128
_ALLOWED_STATIC_FILES: dict[str, str] = {
    "index.html": "text/html; charset=utf-8",
    "styles.css": "text/css; charset=utf-8",
    "app.js": "text/javascript; charset=utf-8",
}
_WRITE_METHODS: frozenset[str] = frozenset({"POST", "PUT", "DELETE"})
_ALLOWED_FETCH_SITES: frozenset[str] = frozenset({"same-origin", "none"})
_ERROR_STATUS_MAP: dict[str, int] = {
    ErrorCode.INVALID_ARGUMENT.value: 400,
    ErrorCode.SPACE_UNBOUND.value: 400,
    ErrorCode.READ_ONLY.value: 403,
    ErrorCode.APPROVAL_UNVERIFIED.value: 403,
    ErrorCode.NOT_FOUND.value: 404,
    ErrorCode.VERSION_CONFLICT.value: 409,
    ErrorCode.DUPLICATE_ID.value: 409,
    ErrorCode.REPLACE_NOT_UNIQUE.value: 409,
    ErrorCode.SECRET_DETECTED.value: 422,
    ErrorCode.GUARD_FAILED.value: 422,
    ErrorCode.FROZEN.value: 423,
    ErrorCode.LOCK_TIMEOUT.value: 423,
}


@dataclass(frozen=True)
class ApiRequest:
    """Parsed authenticated API request dispatched to route handlers."""

    method: str
    path: str
    params: dict[str, str]
    query: dict[str, list[str]]
    body: dict[str, Any]


RouteHandler = Callable[[ApiRequest], tuple[int, dict[str, Any]]]


@dataclass(frozen=True)
class _Route:
    method: str
    pattern: re.Pattern[str]
    handler: RouteHandler


def _error_payload(
    code: str,
    message: str,
    *,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": dict(details) if details else {},
        }
    }


def _status_for_error_code(code: str) -> int:
    return _ERROR_STATUS_MAP.get(code, 500)


def _load_static_asset(filename: str) -> tuple[bytes, str] | None:
    content_type = _ALLOWED_STATIC_FILES.get(filename)
    if content_type is None:
        return None
    try:
        static_root = importlib.resources.files("memdock.workbench.static")
        data = static_root.joinpath(filename).read_bytes()
    except (ModuleNotFoundError, FileNotFoundError, OSError):
        return None
    return data, content_type


def _require_tab_id(body: dict[str, Any]) -> str:
    raw = body.get("tab_id")
    if not isinstance(raw, str):
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            "Field 'tab_id' must be a non-empty string.",
        )
    tab_id = raw.strip()
    if not tab_id or len(tab_id) > _MAX_TAB_ID_LENGTH:
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            "Field 'tab_id' must be a non-empty string up to 128 characters.",
        )
    return tab_id


class _WorkbenchHTTPServer(ThreadingHTTPServer):
    """Loopback-only threaded HTTP server with safe Windows socket behavior."""

    allow_reuse_address = False
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        handler_class: type[BaseHTTPRequestHandler],
        *,
        workbench: WorkbenchServer,
    ) -> None:
        self.workbench = workbench
        super().__init__(server_address, handler_class)


class _WorkbenchRequestHandler(BaseHTTPRequestHandler):
    """HTTP handler enforcing Host/Token/Origin/CSP invariants before dispatch."""

    server: _WorkbenchHTTPServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        """Suppress noisy default stderr request logging."""

    def _send_security_headers(self) -> None:
        self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")

    def _send_bytes(self, status: int, content_type: str, data: bytes) -> None:
        try:
            self.send_response(status)
            self._send_security_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", raw)

    def _send_error_json(
        self,
        status: int,
        code: str,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        self._send_json(status, _error_payload(code, message, details=details))

    def _validate_host(self) -> bool:
        hosts = self.headers.get_all("Host")
        if not hosts or len(hosts) != 1:
            self._send_error_json(403, "FORBIDDEN", "Forbidden host header.")
            return False
        port = self.server.workbench.port
        allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if hosts[0].strip().lower() not in allowed_hosts:
            self._send_error_json(403, "FORBIDDEN", "Forbidden host header.")
            return False
        return True

    def _validate_token(self) -> bool:
        tokens = self.headers.get_all("X-MemDock-Token")
        if not tokens or len(tokens) != 1 or not tokens[0]:
            self._send_error_json(401, "UNAUTHORIZED", "Missing or invalid session token.")
            return False
        provided = tokens[0].encode("utf-8", errors="surrogateescape")
        expected = self.server.workbench.token.encode("utf-8")
        if not hmac.compare_digest(provided, expected):
            self._send_error_json(401, "UNAUTHORIZED", "Missing or invalid session token.")
            return False
        return True

    def _validate_csrf(self) -> bool:
        port = self.server.workbench.port
        allowed_origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
        origins = self.headers.get_all("Origin")
        if origins:
            if len(origins) != 1 or origins[0].strip().lower() not in allowed_origins:
                self._send_error_json(403, "FORBIDDEN", "Cross-origin write rejected.")
                return False
        fetch_sites = self.headers.get_all("Sec-Fetch-Site")
        if fetch_sites:
            for value in fetch_sites:
                if value.strip().lower() not in _ALLOWED_FETCH_SITES:
                    self._send_error_json(
                        403, "FORBIDDEN", "Cross-site write rejected."
                    )
                    return False
        return True

    def _read_json_body(self) -> dict[str, Any] | None:
        if self.headers.get_all("Transfer-Encoding"):
            self._send_error_json(
                400, ErrorCode.INVALID_ARGUMENT.value, "Transfer-Encoding is not supported."
            )
            return None
        lengths = self.headers.get_all("Content-Length")
        if not lengths:
            return {}
        if len(lengths) != 1:
            self._send_error_json(
                400, ErrorCode.INVALID_ARGUMENT.value, "Invalid Content-Length header."
            )
            return None
        try:
            content_length = int(lengths[0].strip())
        except ValueError:
            self._send_error_json(
                400, ErrorCode.INVALID_ARGUMENT.value, "Invalid Content-Length header."
            )
            return None
        if content_length < 0:
            self._send_error_json(
                400, ErrorCode.INVALID_ARGUMENT.value, "Invalid Content-Length header."
            )
            return None
        if content_length > MAX_BODY_BYTES:
            self._send_error_json(
                413, ErrorCode.INVALID_ARGUMENT.value, "Request body exceeds size limit."
            )
            return None
        if content_length == 0:
            return {}
        raw = self.rfile.read(content_length)
        if len(raw) != content_length:
            self._send_error_json(
                400, ErrorCode.INVALID_ARGUMENT.value, "Incomplete request body."
            )
            return None
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_error_json(
                400, ErrorCode.INVALID_ARGUMENT.value, "Request body must be valid JSON."
            )
            return None
        if not isinstance(parsed, dict):
            self._send_error_json(
                400, ErrorCode.INVALID_ARGUMENT.value, "JSON request body must be an object."
            )
            return None
        return parsed

    def _serve_static(self, filename: str) -> None:
        asset = _load_static_asset(filename)
        if asset is None:
            self._send_error_json(404, ErrorCode.NOT_FOUND.value, "Static asset not found.")
            return
        data, content_type = asset
        self._send_bytes(200, content_type, data)

    def _handle_request(self, method: str) -> None:
        if not self._validate_host():
            return

        parsed = urlsplit(self.path)
        raw_path = parsed.path
        decoded_path = unquote(raw_path)
        if "\x00" in raw_path or "\x00" in decoded_path:
            self._send_error_json(400, ErrorCode.INVALID_ARGUMENT.value, "Invalid path.")
            return

        is_api = (
            raw_path == "/api"
            or raw_path.startswith("/api/")
            or decoded_path == "/api"
            or decoded_path.startswith("/api/")
        )
        if is_api:
            if not self._validate_token():
                return
            if method in _WRITE_METHODS and not self._validate_csrf():
                return
            body: dict[str, Any] = {}
            if method in _WRITE_METHODS:
                parsed_body = self._read_json_body()
                if parsed_body is None:
                    return
                body = parsed_body
            query = parse_qs(parsed.query, keep_blank_values=True)
            self._dispatch_api(method, raw_path, query, body)
            return

        if method in _WRITE_METHODS and not self._validate_csrf():
            return
        if method != "GET":
            self._send_error_json(
                405, "METHOD_NOT_ALLOWED", f"Method {method} is not allowed."
            )
            return

        if raw_path == "/":
            self._serve_static("index.html")
            return
        if raw_path.startswith("/static/"):
            filename = raw_path[len("/static/") :]
            self._serve_static(filename)
            return
        self._send_error_json(404, ErrorCode.NOT_FOUND.value, "Resource not found.")

    def _dispatch_api(
        self,
        method: str,
        raw_path: str,
        query: dict[str, list[str]],
        body: dict[str, Any],
    ) -> None:
        workbench = self.server.workbench
        route, match = workbench._match_route(method, raw_path)
        if route is None or match is None:
            if workbench._path_matches_any_method(raw_path):
                self._send_error_json(
                    405, "METHOD_NOT_ALLOWED", f"Method {method} is not allowed."
                )
            else:
                self._send_error_json(404, ErrorCode.NOT_FOUND.value, "API endpoint not found.")
            return

        params = {key: unquote(val) for key, val in match.groupdict().items()}
        req = ApiRequest(
            method=method,
            path=raw_path,
            params=params,
            query=query,
            body=body,
        )
        try:
            status, payload = route.handler(req)
        except MemDockError as exc:
            details: dict[str, Any] = {}
            if exc.local_diagnostics:
                details["diagnostics"] = exc.local_diagnostics
            self._send_error_json(
                _status_for_error_code(exc.code),
                exc.code,
                exc.message,
                details=details,
            )
            return
        except Exception:
            self._send_error_json(500, "INTERNAL_ERROR", "Internal server error.")
            return

        self._send_json(status, payload)
        if method == "POST" and raw_path == "/api/shutdown" and status == 200:
            workbench.request_shutdown(delay=0.05)

    def _handle_disallowed_method(self) -> None:
        if not self._validate_host():
            return
        self._send_error_json(
            405, "METHOD_NOT_ALLOWED", f"Method {self.command} is not allowed."
        )

    def do_GET(self) -> None:  # noqa: N802
        self._handle_request("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._handle_request("POST")

    def do_PUT(self) -> None:  # noqa: N802
        self._handle_request("PUT")

    def do_DELETE(self) -> None:  # noqa: N802
        self._handle_request("DELETE")

    def do_HEAD(self) -> None:  # noqa: N802
        self._handle_disallowed_method()

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._handle_disallowed_method()

    def do_PATCH(self) -> None:  # noqa: N802
        self._handle_disallowed_method()


class WorkbenchServer:
    """Loopback-only HTTP server with invisible security and F5-safe auto-shutdown."""

    def __init__(
        self,
        memory_home: Path,
        *,
        token: str | None = None,
        auto_shutdown: bool = True,
        startup_grace_seconds: float = 120.0,
        tab_close_grace_seconds: float = 8.0,
        idle_timeout_seconds: float = 60.0,
        on_shutdown: Callable[[], None] | None = None,
    ) -> None:
        if token is None:
            resolved_token = secrets.token_urlsafe(32)
        elif isinstance(token, str) and token.strip():
            resolved_token = token
        else:
            raise MemDockError(
                ErrorCode.INVALID_ARGUMENT,
                "Workbench session token must be a non-empty string.",
            )
        for name, value in (
            ("startup_grace_seconds", startup_grace_seconds),
            ("tab_close_grace_seconds", tab_close_grace_seconds),
            ("idle_timeout_seconds", idle_timeout_seconds),
        ):
            if value < 0:
                raise MemDockError(
                    ErrorCode.INVALID_ARGUMENT,
                    f"Parameter '{name}' must be non-negative.",
                )

        self.memory_home: Path = canonical_path(memory_home)
        self._token: str = resolved_token
        self.auto_shutdown: bool = auto_shutdown
        self.startup_grace_seconds: float = startup_grace_seconds
        self.tab_close_grace_seconds: float = tab_close_grace_seconds
        self.idle_timeout_seconds: float = idle_timeout_seconds
        self._on_shutdown: Callable[[], None] | None = on_shutdown

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._teardown_done = threading.Event()
        self._started = False
        self._shutdown_started = False
        self._closed = False
        self._on_shutdown_called = False
        self._server_thread: threading.Thread | None = None
        self._watchdog_thread: threading.Thread | None = None
        self._async_shutdown_thread: threading.Thread | None = None
        self._started_at: float | None = None
        self._has_connected = False
        self._active_tabs: dict[str, float] = {}
        self._last_heartbeat_at: float | None = None
        self._pending_close_deadline: float | None = None
        self._routes: list[_Route] = []

        self._httpd = _WorkbenchHTTPServer(
            ("127.0.0.1", 0),
            _WorkbenchRequestHandler,
            workbench=self,
        )
        self._register_default_routes()

    @property
    def server_address(self) -> tuple[str, int]:
        """Return the bound (host, port) tuple."""
        host, port = self._httpd.server_address[:2]
        return (str(host), int(port))

    @property
    def port(self) -> int:
        """Return the bound ephemeral TCP port."""
        return int(self._httpd.server_address[1])

    @property
    def token(self) -> str:
        """Return the session token required in X-MemDock-Token."""
        return self._token

    @property
    def base_url(self) -> str:
        """Return the base HTTP origin for the loopback server."""
        return f"http://127.0.0.1:{self.port}"

    @property
    def url(self) -> str:
        """Return the launch URL carrying the session token in the fragment."""
        return f"{self.base_url}/#token={self._token}"

    def add_route(
        self,
        method: str,
        pattern: str | re.Pattern[str],
        handler: RouteHandler,
    ) -> None:
        """Register an authenticated /api/* route handler."""
        normalized_method = method.upper()
        compiled = (
            re.compile(rf"^{re.escape(pattern)}$")
            if isinstance(pattern, str)
            else pattern
        )
        with self._lock:
            self._routes.append(_Route(normalized_method, compiled, handler))

    def _register_default_routes(self) -> None:
        self.add_route("GET", "/api/ping", self._handle_ping)
        self.add_route("POST", "/api/heartbeat", self._handle_heartbeat)
        self.add_route("POST", "/api/tab-close", self._handle_tab_close)
        self.add_route("POST", "/api/shutdown", self._handle_shutdown)

    def _match_route(
        self, method: str, path: str
    ) -> tuple[_Route | None, re.Match[str] | None]:
        with self._lock:
            routes = tuple(self._routes)
        for route in routes:
            if route.method != method:
                continue
            match = route.pattern.match(path)
            if match is not None:
                return route, match
        return None, None

    def _path_matches_any_method(self, path: str) -> bool:
        with self._lock:
            routes = tuple(self._routes)
        return any(route.pattern.match(path) is not None for route in routes)

    def _handle_ping(self, _req: ApiRequest) -> tuple[int, dict[str, Any]]:
        return 200, {"ok": True, "pid": os.getpid()}

    def _handle_heartbeat(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        tab_id = _require_tab_id(req.body)
        active = self.record_heartbeat(tab_id)
        return 200, {"ok": True, "active_tabs": active}

    def _handle_tab_close(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        tab_id = _require_tab_id(req.body)
        active = self.record_tab_close(tab_id)
        return 200, {"ok": True, "active_tabs": active}

    def _handle_shutdown(self, _req: ApiRequest) -> tuple[int, dict[str, Any]]:
        return 200, {"ok": True, "status": "shutting_down"}

    def record_heartbeat(self, tab_id: str) -> int:
        """Mark tab_id alive and cancel any pending tab-close grace shutdown."""
        now = time.monotonic()
        with self._lock:
            self._has_connected = True
            self._active_tabs[tab_id] = now
            self._last_heartbeat_at = now
            self._pending_close_deadline = None
            return len(self._active_tabs)

    def record_tab_close(self, tab_id: str) -> int:
        """Remove tab_id and enter the F5-safe grace window if no tabs remain."""
        now = time.monotonic()
        with self._lock:
            self._active_tabs.pop(tab_id, None)
            if (
                self._has_connected
                and not self._active_tabs
                and self._pending_close_deadline is None
            ):
                self._pending_close_deadline = now + self.tab_close_grace_seconds
            return len(self._active_tabs)

    def _should_auto_shutdown(self, now: float) -> bool:
        with self._lock:
            if not self._has_connected:
                return (
                    self._started_at is not None
                    and (now - self._started_at) >= self.startup_grace_seconds
                )
            stale_ids = [
                tab_id
                for tab_id, last_seen in self._active_tabs.items()
                if (now - last_seen) >= self.idle_timeout_seconds
            ]
            for tab_id in stale_ids:
                self._active_tabs.pop(tab_id, None)
            if not self._active_tabs and self._pending_close_deadline is not None:
                return now >= self._pending_close_deadline
            return (
                self._last_heartbeat_at is not None
                and (now - self._last_heartbeat_at) >= self.idle_timeout_seconds
            )

    def _ensure_watchdog_locked(self) -> None:
        if not self.auto_shutdown:
            return
        if self._watchdog_thread is not None and self._watchdog_thread.is_alive():
            return
        min_window = min(
            self.startup_grace_seconds,
            self.tab_close_grace_seconds,
            self.idle_timeout_seconds,
        )
        poll_interval = max(0.02, min(0.25, min_window / 5.0))

        def _watchdog() -> None:
            while not self._stop_event.wait(timeout=poll_interval):
                if self._should_auto_shutdown(time.monotonic()):
                    self.shutdown()
                    return

        thread = threading.Thread(
            target=_watchdog,
            name="memdock-workbench-watchdog",
            daemon=True,
        )
        self._watchdog_thread = thread
        thread.start()

    def start_in_background(self) -> None:
        """Start serving HTTP requests and the optional lifecycle watchdog in daemon threads."""
        with self._lock:
            if self._closed or self._shutdown_started or self._started:
                return
            self._started = True
            self._started_at = time.monotonic()

            def _serve() -> None:
                try:
                    self._httpd.serve_forever(poll_interval=0.1)
                finally:
                    self.shutdown()

            thread = threading.Thread(
                target=_serve,
                name="memdock-workbench-http",
                daemon=True,
            )
            self._server_thread = thread
            thread.start()
            self._ensure_watchdog_locked()

    def serve_forever(self) -> None:
        """Block on the HTTP serve loop until shut down, then tear down cleanly."""
        with self._lock:
            if self._closed or self._shutdown_started or self._started:
                return
            self._started = True
            self._started_at = time.monotonic()
            self._ensure_watchdog_locked()
        try:
            self._httpd.serve_forever(poll_interval=0.1)
        finally:
            self.shutdown()

    def request_shutdown(self, *, delay: float = 0.05) -> None:
        """Trigger asynchronous shutdown after a short response-drain delay."""
        with self._lock:
            if self._closed or self._shutdown_started:
                return
            if (
                self._async_shutdown_thread is not None
                and self._async_shutdown_thread.is_alive()
            ):
                return

            def _trigger() -> None:
                if delay > 0:
                    self._stop_event.wait(timeout=delay)
                self.shutdown()

            thread = threading.Thread(
                target=_trigger,
                name="memdock-workbench-stop",
                daemon=True,
            )
            self._async_shutdown_thread = thread
            thread.start()

    def shutdown(self) -> None:
        """Stop HTTP serving, join helper threads, close socket, and invoke on_shutdown once."""
        with self._lock:
            if self._closed:
                return
            already_shutting_down = self._shutdown_started
            self._shutdown_started = True
            self._stop_event.set()
            httpd = self._httpd
            started = self._started
            server_thread = self._server_thread
            watchdog_thread = self._watchdog_thread
            async_shutdown_thread = self._async_shutdown_thread
            on_shutdown = None
            if not already_shutting_down and not self._on_shutdown_called:
                self._on_shutdown_called = True
                on_shutdown = self._on_shutdown

        current = threading.current_thread()
        if already_shutting_down:
            if current not in (server_thread, watchdog_thread, async_shutdown_thread):
                self._teardown_done.wait(timeout=5.0)
            return

        if started and current is not server_thread:
            httpd.shutdown()
        if server_thread is not None and current is not server_thread:
            server_thread.join(timeout=5.0)
        if watchdog_thread is not None and current is not watchdog_thread:
            watchdog_thread.join(timeout=5.0)
        httpd.server_close()

        try:
            if on_shutdown is not None:
                on_shutdown()
        finally:
            with self._lock:
                self._closed = True
            self._teardown_done.set()
