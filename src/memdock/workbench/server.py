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

from memdock.admin import (
    doctor,
    list_backups,
    list_trash,
    restore_backup,
    restore_trash,
    unfreeze,
    unlock_stale,
)
from memdock.bind import (
    build_client_global_snippets,
    ensure_default_office_space,
    inspect_missing_write_policy_bindings,
    update_config_settings,
)
from memdock.cards import (
    Card,
    extract_people_refs,
    extract_same_space_refs,
    find_private_ranges,
)
from memdock.config import (
    _SPACE_ID_RE,
    TIER1_CLIENTS,
    VALID_CLIENTS,
    canonical_path,
    load_config,
)
from memdock.digest import (
    DigestStore,
    _build_digest_snippet,
    _matches_digest_filters,
    _parse_digest_query,
    _score_digest,
)
from memdock.errors import ErrorCode, MemDockError
from memdock.index import (
    ScanIndexBackend,
    _build_snippet,
    _matches_prefix_filters,
    _parse_query_filters,
    _score_card,
    status_summary,
)
from memdock.overview import build_overview, run_dream_audit, write_catalog_md
from memdock.people import (
    PeopleStore,
    _build_person_snippet,
    _format_person_title,
    _matches_people_filters,
    _parse_people_query,
    _score_person,
)
from memdock.presets import list_presets
from memdock.profile import PROFILE_TITLE, ProfileStore
from memdock.security import SourceTokenRegistry
from memdock.writer import MemoryWriter

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)
MAX_BODY_BYTES = 2 * 1024 * 1024
_MAX_TAB_ID_LENGTH = 128
_DEFAULT_LIST_LIMIT = 100
_MAX_LIST_LIMIT = 200
_FULL_WORKBENCH_BUDGET = 1_000_000
_DEFAULT_SUMMARY = "Local workbench edit"
_DEFAULT_EVIDENCE = "local_workbench_user_save"
_VALID_LAYERS: frozenset[str] = frozenset({"L0", "L1", "L2"})
_VALID_PEOPLE_STATUSES: frozenset[str] = frozenset({"verified", "unverified", "inactive"})
_VALID_DIGEST_KINDS: frozenset[str] = frozenset({"active", "periodic"})
_ALLOWED_SETTINGS_KEYS: frozenset[str] = frozenset(
    {
        "global_read_only",
        "people_read_only",
        "digest_read_only",
        "profile_read_only",
        "space_read_only",
        "workspace_people_access",
    }
)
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
    ErrorCode.SECRET_DETECTED.value: 400,
    ErrorCode.GUARD_FAILED.value: 400,
    ErrorCode.REPLACE_NOT_UNIQUE.value: 400,
    ErrorCode.DUPLICATE_ID.value: 400,
    ErrorCode.READ_ONLY.value: 403,
    ErrorCode.APPROVAL_UNVERIFIED.value: 403,
    ErrorCode.NOT_FOUND.value: 404,
    ErrorCode.VERSION_CONFLICT.value: 409,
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


def _validate_path_id(value: str, name: str, *, is_space_id: bool = False) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value.strip() != value
        or "/" in value
        or "\\" in value
        or ".." in value
        or "\x00" in value
        or ":" in value
        or value in {".", ".."}
        or value.startswith(".")
    ):
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            f"Invalid {name}.",
        )
    if is_space_id and not _SPACE_ID_RE.fullmatch(value):
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            f"Invalid {name}.",
        )
    return value


def _query_first(query: dict[str, list[str]], key: str) -> str | None:
    values = query.get(key)
    if not values:
        return None
    raw = values[0]
    return raw if raw != "" else None


def _parse_limit_query(query: dict[str, list[str]]) -> int:
    raw = _query_first(query, "limit")
    if raw is None:
        return _DEFAULT_LIST_LIMIT
    if not raw.isascii() or not raw.isdigit():
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            f"Query parameter 'limit' must be an integer between 1 and {_MAX_LIST_LIMIT}.",
        )
    limit = int(raw)
    if not (1 <= limit <= _MAX_LIST_LIMIT):
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            f"Query parameter 'limit' must be an integer between 1 and {_MAX_LIST_LIMIT}.",
        )
    return limit


def _parse_bool_query(query: dict[str, list[str]], key: str, default: bool) -> bool:
    raw = _query_first(query, key)
    if raw is None:
        return default
    lowered = raw.strip().lower()
    if lowered in {"true", "1", "yes"}:
        return True
    if lowered in {"false", "0", "no"}:
        return False
    raise MemDockError(
        ErrorCode.INVALID_ARGUMENT,
        f"Query parameter '{key}' must be a boolean ('true' or 'false').",
    )


def _optional_body_bool(body: dict[str, Any], key: str, default: bool = False) -> bool:
    if key not in body or body[key] is None:
        return default
    value = body[key]
    if not isinstance(value, bool):
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            f"Field '{key}' must be a boolean.",
        )
    return value


def _require_body_str(body: dict[str, Any], key: str) -> str:
    value = body.get(key)
    if not isinstance(value, str) or not value.strip():
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            f"Field '{key}' must be a non-empty string.",
        )
    return value.strip()


def _extract_audit_fields(body: dict[str, Any]) -> tuple[str, str]:
    raw_summary = body.get("summary")
    if raw_summary is None:
        summary = _DEFAULT_SUMMARY
    elif isinstance(raw_summary, str):
        summary = raw_summary.strip() or _DEFAULT_SUMMARY
    else:
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            "Field 'summary' must be a string.",
        )

    raw_evidence = body.get("evidence")
    if raw_evidence is None:
        evidence = _DEFAULT_EVIDENCE
    elif isinstance(raw_evidence, str):
        evidence = raw_evidence.strip() or _DEFAULT_EVIDENCE
    else:
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            "Field 'evidence' must be a string.",
        )
    return summary, evidence


def _extract_base_version(req: ApiRequest) -> str:
    raw = req.body.get("base_version")
    if raw is None:
        raw = _query_first(req.query, "base_version")
    if not isinstance(raw, str) or not raw.strip():
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            "Field 'base_version' is required.",
        )
    return raw.strip()


def _extract_changes(body: dict[str, Any], *, exclude: frozenset[str]) -> dict[str, Any]:
    if "changes" in body:
        raw_changes = body["changes"]
        if not isinstance(raw_changes, dict):
            raise MemDockError(
                ErrorCode.INVALID_ARGUMENT,
                "Field 'changes' must be a JSON object.",
            )
        return dict(raw_changes)
    return {key: val for key, val in body.items() if key not in exclude}


def _extract_frontmatter_people(frontmatter: dict[str, Any]) -> list[str]:
    raw = frontmatter.get("people")
    if isinstance(raw, (list, tuple)):
        return [item.strip() for item in raw if isinstance(item, str) and item.strip()]
    if isinstance(raw, str) and raw.strip():
        return [raw.strip()]
    return []


def _presets_payload() -> list[dict[str, Any]]:
    return [
        {
            "name": preset.name,
            "description": preset.description,
            "allowed_extra_fields": list(preset.allowed_extra_fields),
            "default_l0_guard": preset.default_l0_guard,
            "guidance_zh": preset.guidance_zh,
            "guidance_en": preset.guidance_en,
        }
        for preset in list_presets()
    ]


def _snapshot_trash_files(memory_home: Path) -> set[str]:
    trash_dir = memory_home / "private" / "trash"
    if not trash_dir.is_dir():
        return set()
    return {p.name for p in trash_dir.glob("*.md") if p.is_file() and not p.is_symlink()}


def _find_new_trash_file(
    memory_home: Path,
    before: set[str],
    *,
    entity_kind: str,
    space_id: str | None,
    card_id: str,
) -> str | None:
    trash_dir = memory_home / "private" / "trash"
    if not trash_dir.is_dir():
        return None
    candidates: list[str] = []
    for item in trash_dir.glob("*.md"):
        if not item.is_file() or item.is_symlink() or item.name in before:
            continue
        meta_path = item.with_suffix(".meta.json")
        if not meta_path.is_file() or meta_path.is_symlink():
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if not isinstance(meta, dict):
            continue
        raw_kind = meta.get("entity_kind")
        kind = raw_kind if isinstance(raw_kind, str) and raw_kind.strip() else "space"
        if kind != entity_kind:
            continue
        if meta.get("card_id") != card_id:
            continue
        if entity_kind == "space" and meta.get("space_id") != space_id:
            continue
        candidates.append(item.name)
    if not candidates:
        return None
    return sorted(candidates, reverse=True)[0]


def _compute_same_space_refs(
    card: Card,
    space_cards: list[Card],
) -> list[str]:
    known_by_id: dict[str, Card] = {}
    stem_candidates: dict[str, str | None] = {}
    for item in space_cards:
        if not item.id:
            continue
        known_by_id[item.id] = item
        stem = item.file_path.stem
        if stem in stem_candidates and stem_candidates[stem] != item.id:
            stem_candidates[stem] = None
        else:
            stem_candidates[stem] = item.id
    known_by_stem = {
        stem: cid for stem, cid in stem_candidates.items() if cid is not None
    }
    return [
        ref_id
        for ref_id in extract_same_space_refs(card.body, known_by_id, known_by_stem)
        if ref_id != card.id
    ]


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
            if ".." in decoded_path.replace("\\", "/").split("/"):
                self._send_error_json(
                    400, ErrorCode.INVALID_ARGUMENT.value, "Invalid path."
                )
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
        shortcut_target_dir: Path | None = None,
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
        self._shortcut_target_dir: Path | None = shortcut_target_dir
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

        self.add_route("GET", "/api/dashboard", self._handle_dashboard)
        self.add_route("POST", "/api/ops/unlock", self._handle_ops_unlock)
        self.add_route("POST", "/api/ops/unfreeze", self._handle_ops_unfreeze)
        self.add_route("POST", "/api/ops/write-catalog", self._handle_ops_write_catalog)

        space_cards_re = re.compile(r"^/api/spaces/(?P<space_id>[^/]+)/cards$")
        space_card_re = re.compile(
            r"^/api/spaces/(?P<space_id>[^/]+)/cards/(?P<card_id>[^/]+)$"
        )
        self.add_route("GET", space_cards_re, self._handle_list_space_cards)
        self.add_route("POST", space_cards_re, self._handle_create_card)
        self.add_route("GET", space_card_re, self._handle_get_card)
        self.add_route("PUT", space_card_re, self._handle_update_card)
        self.add_route("DELETE", space_card_re, self._handle_delete_card)

        person_re = re.compile(r"^/api/people/(?P<person_id>[^/]+)$")
        self.add_route("GET", "/api/people", self._handle_list_people)
        self.add_route("POST", "/api/people", self._handle_create_person)
        self.add_route("GET", person_re, self._handle_get_person)
        self.add_route("PUT", person_re, self._handle_update_person)
        self.add_route("DELETE", person_re, self._handle_delete_person)

        digest_re = re.compile(r"^/api/digests/(?P<digest_id>[^/]+)$")
        self.add_route("GET", "/api/digests", self._handle_list_digests)
        self.add_route("POST", "/api/digests", self._handle_create_digest)
        self.add_route("GET", digest_re, self._handle_get_digest)
        self.add_route("PUT", digest_re, self._handle_update_digest)
        self.add_route("DELETE", digest_re, self._handle_delete_digest)

        self.add_route("GET", "/api/profile", self._handle_get_profile)

        self.add_route("GET", "/api/settings", self._handle_get_settings)
        self.add_route("PUT", "/api/settings", self._handle_update_settings)

        self.add_route("POST", "/api/setup/office-default", self._handle_setup_office_default)
        self.add_route("GET", "/api/setup/snippets", self._handle_setup_snippets)
        self.add_route("POST", "/api/setup/shortcut", self._handle_setup_shortcut)

        self.add_route("GET", "/api/trash", self._handle_list_trash)
        self.add_route("POST", "/api/trash/restore", self._handle_restore_trash)
        self.add_route("GET", "/api/backups", self._handle_list_backups)
        self.add_route("POST", "/api/backups/restore", self._handle_restore_backup)

    def _match_route(
        self, method: str, path: str
    ) -> tuple[_Route | None, re.Match[str] | None]:
        with self._lock:
            routes = tuple(self._routes)
        for route in routes:
            if route.method != method:
                continue
            match = route.pattern.fullmatch(path)
            if match is not None:
                return route, match
        return None, None

    def _path_matches_any_method(self, path: str) -> bool:
        with self._lock:
            routes = tuple(self._routes)
        return any(route.pattern.fullmatch(path) is not None for route in routes)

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

    def _config_exists(self) -> bool:
        return (self.memory_home / "config.toml").is_file()

    def _load_config(self) -> Any:
        return load_config(self.memory_home)

    def _handle_dashboard(self, _req: ApiRequest) -> tuple[int, dict[str, Any]]:
        has_config = self._config_exists()
        doc = doctor(self.memory_home)
        overview_payload: dict[str, Any] | None = None
        audit_payload: dict[str, Any] | None = None
        if has_config and doc.get("config_valid") is True:
            overview_payload = build_overview(self.memory_home)
            audit_payload = run_dream_audit(self.memory_home)
        return 200, {
            "initialized": has_config,
            "memory_home": str(self.memory_home),
            "doctor": doc,
            "overview": overview_payload,
            "dream_audit": audit_payload,
            "presets": _presets_payload(),
            "tier1_clients": list(TIER1_CLIENTS),
            "all_clients": sorted(VALID_CLIENTS),
        }

    def _handle_ops_unlock(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        force = _optional_body_bool(req.body, "force", default=False)
        return 200, unlock_stale(self.memory_home, force=force)

    def _handle_ops_unfreeze(self, _req: ApiRequest) -> tuple[int, dict[str, Any]]:
        return 200, unfreeze(self.memory_home)

    def _handle_ops_write_catalog(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        raw_spaces = req.body.get("spaces")
        spaces: list[str] | None = None
        if raw_spaces is not None:
            if not isinstance(raw_spaces, list) or not all(
                isinstance(item, str) and item.strip() for item in raw_spaces
            ):
                raise MemDockError(
                    ErrorCode.INVALID_ARGUMENT,
                    "Field 'spaces' must be a list of non-empty strings.",
                )
            spaces = [item.strip() for item in raw_spaces]
        report = build_overview(self.memory_home, spaces=spaces)
        catalog_path = write_catalog_md(self.memory_home, report)
        return 200, {
            "ok": True,
            "catalog_path": str(catalog_path),
            "report": report,
        }

    def _handle_list_space_cards(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        space_id = _validate_path_id(
            req.params["space_id"], "space_id", is_space_id=True
        )
        layer = _query_first(req.query, "layer")
        if layer is not None and layer not in _VALID_LAYERS:
            raise MemDockError(
                ErrorCode.INVALID_ARGUMENT,
                "Query parameter 'layer' must be one of L0, L1, or L2.",
            )
        query_text = _query_first(req.query, "q")
        limit = _parse_limit_query(req.query)
        include_inactive = _parse_bool_query(req.query, "include_inactive", True)

        cfg = self._load_config()
        binding = cfg.get_space_binding(space_id)
        backend = ScanIndexBackend(self.memory_home, config=cfg)
        cards = [
            card
            for card in backend.scan_space_cards_tolerant(space_id)
            if card.id is not None
        ]
        if not include_inactive:
            cards = [card for card in cards if card.is_active]
        if layer is not None:
            cards = [card for card in cards if card.layer == layer]

        prefix_filters, tokens, normalized_query = _parse_query_filters(query_text)
        if prefix_filters:
            cards = [
                card for card in cards if _matches_prefix_filters(card, prefix_filters)
            ]

        ranked: list[tuple[Card, bool]]
        if not tokens:
            ordered = list(cards)
            ordered.sort(key=lambda c: (c.title, c.id or ""))
            ordered.sort(key=lambda c: c.updated or "", reverse=True)
            ordered.sort(key=lambda c: 0 if c.is_active else 1)
            ranked = [(card, False) for card in ordered]
        else:
            scored: list[tuple[int, Card, bool]] = []
            for card in cards:
                match = _score_card(card, normalized_query, tokens)
                if match is not None:
                    score, body_matched = match
                    scored.append((score, card, body_matched))
            scored.sort(key=lambda item: (item[1].title, item[1].id or ""))
            scored.sort(key=lambda item: (item[0], item[1].updated or ""), reverse=True)
            ranked = [(card, body_matched) for _, card, body_matched in scored]

        items: list[dict[str, Any]] = []
        for card, body_matched in ranked[:limit]:
            assert card.id is not None
            items.append(
                {
                    "id": card.id,
                    "space_id": space_id,
                    "layer": card.layer,
                    "title": card.title,
                    "status_summary": status_summary(card),
                    "lifecycle": card.lifecycle,
                    "validity": card.validity,
                    "is_active": card.is_active,
                    "visibility": card.visibility,
                    "business_fact_as_of": card.business_fact_as_of,
                    "updated": card.updated,
                    "version": card.version,
                    "tags": list(card.tags),
                    "people": extract_people_refs(card.body, card.frontmatter),
                    "has_private_blocks": bool(find_private_ranges(card.body)),
                    "snippet": _build_snippet(
                        card, normalized_query, tokens, body_matched
                    ),
                }
            )
        return 200, {
            "space_id": space_id,
            "preset": binding.preset,
            "read_only": binding.read_only,
            "allowed_extra_fields": list(binding.allowed_extra_fields),
            "items": items,
            "total": len(ranked),
        }

    def _handle_get_card(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        space_id = _validate_path_id(
            req.params["space_id"], "space_id", is_space_id=True
        )
        card_id = _validate_path_id(req.params["card_id"], "card_id")
        cfg = self._load_config()
        binding = cfg.get_space_binding(space_id)
        backend = ScanIndexBackend(self.memory_home, config=cfg)
        card = backend.resolve(space_id, card_id)
        if card is None:
            raise MemDockError(ErrorCode.NOT_FOUND, "Resource not found.")
        private_ranges = find_private_ranges(card.body)
        space_cards = backend.scan_space_cards_tolerant(space_id)
        same_space_refs = _compute_same_space_refs(card, space_cards)
        extra_fields = {
            key: card.frontmatter[key]
            for key in binding.allowed_extra_fields
            if key in card.frontmatter
        }
        return 200, {
            "id": card.id,
            "space_id": space_id,
            "layer": card.layer,
            "title": card.title,
            "status_summary": status_summary(card),
            "lifecycle": card.lifecycle,
            "validity": card.validity,
            "is_active": card.is_active,
            "visibility": card.visibility,
            "business_fact_as_of": card.business_fact_as_of,
            "updated": card.updated,
            "version": card.version,
            "base_version": card.version,
            "tags": list(card.tags),
            "people": extract_people_refs(card.body, card.frontmatter),
            "frontmatter_people": _extract_frontmatter_people(card.frontmatter),
            "extra_fields": extra_fields,
            "body": card.body,
            "has_private_blocks": bool(private_ranges),
            "private_line_ranges": [[s, e] for s, e in private_ranges],
            "same_space_refs": same_space_refs,
            "allowed_extra_fields": list(binding.allowed_extra_fields),
        }

    def _handle_create_card(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        space_id = _validate_path_id(
            req.params["space_id"], "space_id", is_space_id=True
        )
        cfg = self._load_config()
        layer = req.body.get("layer")
        summary, evidence = _extract_audit_fields(req.body)
        changes = _extract_changes(
            req.body, exclude=frozenset({"layer", "summary", "evidence"})
        )
        writer = MemoryWriter(
            cfg,
            ScanIndexBackend(self.memory_home, config=cfg),
            host_approval_verified=True,
        )
        result = writer.write_card(
            space_id,
            "create",
            layer=layer,
            changes=changes,
            summary=summary,
            evidence=evidence,
            people_access="read_write",
            bypass_ai_read_only=True,
        )
        return 201, result

    def _handle_update_card(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        space_id = _validate_path_id(
            req.params["space_id"], "space_id", is_space_id=True
        )
        card_id = _validate_path_id(req.params["card_id"], "card_id")
        cfg = self._load_config()
        base_version = _extract_base_version(req)
        summary, evidence = _extract_audit_fields(req.body)
        changes = _extract_changes(
            req.body, exclude=frozenset({"base_version", "summary", "evidence"})
        )
        writer = MemoryWriter(
            cfg,
            ScanIndexBackend(self.memory_home, config=cfg),
            host_approval_verified=True,
        )
        result = writer.write_card(
            space_id,
            "update",
            card_id=card_id,
            base_version=base_version,
            changes=changes,
            summary=summary,
            evidence=evidence,
            people_access="read_write",
            bypass_ai_read_only=True,
        )
        return 200, result

    def _handle_delete_card(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        space_id = _validate_path_id(
            req.params["space_id"], "space_id", is_space_id=True
        )
        card_id = _validate_path_id(req.params["card_id"], "card_id")
        cfg = self._load_config()
        base_version = _extract_base_version(req)
        summary, evidence = _extract_audit_fields(req.body)
        writer = MemoryWriter(
            cfg,
            ScanIndexBackend(self.memory_home, config=cfg),
            host_approval_verified=True,
        )
        before_trash = _snapshot_trash_files(self.memory_home)
        result = writer.write_card(
            space_id,
            "delete",
            card_id=card_id,
            base_version=base_version,
            summary=summary,
            evidence=evidence,
            people_access="read_write",
            bypass_ai_read_only=True,
        )
        trash_file = _find_new_trash_file(
            self.memory_home,
            before_trash,
            entity_kind="space",
            space_id=space_id,
            card_id=card_id,
        )
        return 200, {**result, "trash_file": trash_file}

    def _handle_list_people(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        cfg = self._load_config()
        query_text = _query_first(req.query, "q")
        status_filter = _query_first(req.query, "status")
        if status_filter is not None:
            status_norm = status_filter.strip().lower()
            if status_norm not in _VALID_PEOPLE_STATUSES:
                raise MemDockError(
                    ErrorCode.INVALID_ARGUMENT,
                    "Query parameter 'status' must be one of verified, unverified, or inactive.",
                )
        else:
            status_norm = None
        limit = _parse_limit_query(req.query)

        store = PeopleStore(cfg, host_approval_verified=True)
        cards = store.list_all_people(tolerant=True)
        if status_norm is not None:
            cards = [card for card in cards if card.status == status_norm]

        prefix_filters, tokens, normalized_query = _parse_people_query(query_text)
        has_status_filter = status_norm is not None or any(
            key == "status" for key, _ in prefix_filters
        )
        if prefix_filters:
            cards = [
                card for card in cards if _matches_people_filters(card, prefix_filters)
            ]

        if not tokens:
            ordered = list(cards)
            ordered.sort(key=lambda c: c.id)
            ordered.sort(key=lambda c: c.updated or "", reverse=True)
            ordered.sort(
                key=lambda c: 0
                if c.status == "verified"
                else (1 if c.status == "unverified" else 2)
            )
            ranked = [(card, False, False) for card in ordered]
        else:
            scored = []
            for card in cards:
                match = _score_person(
                    card,
                    normalized_query,
                    tokens,
                    has_status_filter=has_status_filter,
                )
                if match is not None:
                    score, clue_matched, body_matched = match
                    scored.append((score, card, clue_matched, body_matched))
            scored.sort(key=lambda item: item[1].id)
            scored.sort(key=lambda item: item[1].updated or "", reverse=True)
            scored.sort(key=lambda item: item[0], reverse=True)
            ranked = [
                (card, clue_matched, body_matched)
                for _, card, clue_matched, body_matched in scored
            ]

        items = [
            {
                "id": card.id,
                "name": card.name,
                "title": _format_person_title(card),
                "aliases": list(card.aliases),
                "disambiguation": card.disambiguation,
                "org": card.org,
                "role": card.role,
                "relationship": card.relationship,
                "status": card.status,
                "identity_verified_as_of": card.identity_verified_as_of,
                "last_contact_at": card.last_contact_at,
                "visibility": card.visibility,
                "tags": list(card.tags),
                "updated": card.updated,
                "version": card.version,
                "has_private_blocks": bool(find_private_ranges(card.body)),
                "snippet": _build_person_snippet(
                    card, normalized_query, tokens, clue_matched, body_matched
                ),
            }
            for card, clue_matched, body_matched in ranked[:limit]
        ]
        return 200, {"items": items, "total": len(ranked)}

    def _handle_get_person(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        person_id = _validate_path_id(req.params["person_id"], "person_id")
        cfg = self._load_config()
        store = PeopleStore(cfg, host_approval_verified=True)
        card = store.resolve(person_id)
        if card is None:
            raise MemDockError(ErrorCode.NOT_FOUND, "Resource not found.")
        full_budget = max(1, _FULL_WORKBENCH_BUDGET, len(card.body))
        payload = store.read_person(
            person_id,
            allowed_spaces=tuple(cfg.list_space_ids()),
            mode="full",
            include_space_id=True,
            index_backend=ScanIndexBackend(self.memory_home, config=cfg),
            short_card_chars=full_budget,
            full_budget_chars=full_budget,
        )
        if payload.get("mode_used") != "full" or payload.get("budget_exceeded"):
            latest = store.resolve(person_id)
            if latest is None:
                raise MemDockError(ErrorCode.NOT_FOUND, "Resource not found.")
            payload["version"] = latest.version
            payload["body"] = latest.body
            payload["content"] = latest.body
        else:
            payload["body"] = payload.get("content", "")
        payload["base_version"] = payload["version"]
        payload["allowed_extra_fields"] = list(cfg.people.allowed_extra_fields)
        return 200, payload

    def _handle_create_person(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        cfg = self._load_config()
        summary, evidence = _extract_audit_fields(req.body)
        changes = _extract_changes(req.body, exclude=frozenset({"summary", "evidence"}))
        store = PeopleStore(cfg, host_approval_verified=True)
        result = store.write_person(
            "create",
            changes=changes,
            summary=summary,
            evidence=evidence,
            bypass_ai_read_only=True,
        )
        return 201, result

    def _handle_update_person(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        person_id = _validate_path_id(req.params["person_id"], "person_id")
        cfg = self._load_config()
        base_version = _extract_base_version(req)
        summary, evidence = _extract_audit_fields(req.body)
        changes = _extract_changes(
            req.body, exclude=frozenset({"base_version", "summary", "evidence"})
        )
        store = PeopleStore(cfg, host_approval_verified=True)
        result = store.write_person(
            "update",
            person_id=person_id,
            base_version=base_version,
            changes=changes,
            summary=summary,
            evidence=evidence,
            bypass_ai_read_only=True,
        )
        return 200, result

    def _handle_delete_person(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        person_id = _validate_path_id(req.params["person_id"], "person_id")
        cfg = self._load_config()
        base_version = _extract_base_version(req)
        summary, evidence = _extract_audit_fields(req.body)
        store = PeopleStore(cfg, host_approval_verified=True)
        before_trash = _snapshot_trash_files(self.memory_home)
        result = store.write_person(
            "delete",
            person_id=person_id,
            base_version=base_version,
            summary=summary,
            evidence=evidence,
            bypass_ai_read_only=True,
        )
        trash_file = _find_new_trash_file(
            self.memory_home,
            before_trash,
            entity_kind="people",
            space_id=None,
            card_id=person_id,
        )
        return 200, {**result, "trash_file": trash_file}

    def _handle_list_digests(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        cfg = self._load_config()
        query_text = _query_first(req.query, "q")
        kind_filter = _query_first(req.query, "kind")
        if kind_filter is not None:
            kind_norm = kind_filter.strip().lower()
            if kind_norm not in _VALID_DIGEST_KINDS:
                raise MemDockError(
                    ErrorCode.INVALID_ARGUMENT,
                    "Query parameter 'kind' must be one of active or periodic.",
                )
        else:
            kind_norm = None
        limit = _parse_limit_query(req.query)

        store = DigestStore(cfg, host_approval_verified=True)
        cards = store.list_all_digests(tolerant=True)
        if kind_norm is not None:
            cards = [card for card in cards if card.digest_kind == kind_norm]

        prefix_filters, tokens, normalized_query = _parse_digest_query(query_text)
        has_kind_filter = kind_norm is not None or any(
            key in {"kind", "status"} for key, _ in prefix_filters
        )
        if prefix_filters:
            cards = [
                card for card in cards if _matches_digest_filters(card, prefix_filters)
            ]

        if not tokens:
            ordered = list(cards)
            ordered.sort(key=lambda c: c.id, reverse=True)
            ordered.sort(key=lambda c: c.updated or "", reverse=True)
            ordered.sort(key=lambda c: 0 if c.digest_kind == "active" else 1)
            ranked = [(card, False) for card in ordered]
        else:
            scored = []
            for card in cards:
                match = _score_digest(
                    card,
                    normalized_query,
                    tokens,
                    has_kind_filter=has_kind_filter,
                )
                if match is not None:
                    score, body_matched = match
                    scored.append((score, card, body_matched))
            scored.sort(key=lambda item: item[1].id, reverse=True)
            scored.sort(key=lambda item: item[1].updated or "", reverse=True)
            scored.sort(key=lambda item: item[0], reverse=True)
            ranked = [(card, body_matched) for _, card, body_matched in scored]

        items = [
            {
                "id": card.id,
                "title": card.title,
                "digest_kind": card.digest_kind,
                "status_summary": card.digest_kind,
                "period": card.period,
                "covered_spaces": list(card.covered_spaces),
                "business_fact_as_of": card.business_fact_as_of,
                "visibility": card.visibility,
                "tags": list(card.tags),
                "updated": card.updated,
                "version": card.version,
                "has_private_blocks": bool(find_private_ranges(card.body)),
                "snippet": _build_digest_snippet(
                    card, normalized_query, tokens, body_matched
                ),
            }
            for card, body_matched in ranked[:limit]
        ]
        return 200, {"items": items, "total": len(ranked)}

    def _handle_get_digest(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        digest_id = _validate_path_id(req.params["digest_id"], "digest_id")
        cfg = self._load_config()
        store = DigestStore(cfg, host_approval_verified=True)
        card = store.resolve(digest_id)
        if card is None:
            raise MemDockError(ErrorCode.NOT_FOUND, "Resource not found.")
        full_budget = max(1, _FULL_WORKBENCH_BUDGET, len(card.body))
        payload = store.read_digest(
            digest_id,
            mode="full",
            short_card_chars=full_budget,
            full_budget_chars=full_budget,
        )
        if payload.get("mode_used") != "full" or payload.get("budget_exceeded"):
            latest = store.resolve(digest_id)
            if latest is None:
                raise MemDockError(ErrorCode.NOT_FOUND, "Resource not found.")
            payload["version"] = latest.version
            payload["body"] = latest.body
            payload["content"] = latest.body
        else:
            payload["body"] = payload.get("content", "")
        payload["base_version"] = payload["version"]
        return 200, payload

    def _handle_create_digest(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        cfg = self._load_config()
        summary, evidence = _extract_audit_fields(req.body)
        changes = _extract_changes(req.body, exclude=frozenset({"summary", "evidence"}))
        store = DigestStore(cfg, host_approval_verified=True)
        result = store.write_digest(
            "create",
            changes=changes,
            summary=summary,
            evidence=evidence,
            bypass_ai_read_only=True,
        )
        return 201, result

    def _handle_update_digest(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        digest_id = _validate_path_id(req.params["digest_id"], "digest_id")
        cfg = self._load_config()
        base_version = _extract_base_version(req)
        summary, evidence = _extract_audit_fields(req.body)
        changes = _extract_changes(
            req.body, exclude=frozenset({"base_version", "summary", "evidence"})
        )
        store = DigestStore(cfg, host_approval_verified=True)
        result = store.write_digest(
            "update",
            digest_id=digest_id,
            base_version=base_version,
            changes=changes,
            summary=summary,
            evidence=evidence,
            bypass_ai_read_only=True,
        )
        return 200, result

    def _handle_delete_digest(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        digest_id = _validate_path_id(req.params["digest_id"], "digest_id")
        cfg = self._load_config()
        base_version = _extract_base_version(req)
        summary, evidence = _extract_audit_fields(req.body)
        store = DigestStore(cfg, host_approval_verified=True)
        before_trash = _snapshot_trash_files(self.memory_home)
        result = store.write_digest(
            "delete",
            digest_id=digest_id,
            base_version=base_version,
            summary=summary,
            evidence=evidence,
            bypass_ai_read_only=True,
        )
        trash_file = _find_new_trash_file(
            self.memory_home,
            before_trash,
            entity_kind="digest",
            space_id=None,
            card_id=digest_id,
        )
        return 200, {**result, "trash_file": trash_file}

    def _handle_get_profile(self, _req: ApiRequest) -> tuple[int, dict[str, Any]]:
        if not self._config_exists():
            return 200, {
                "exists": False,
                "title": PROFILE_TITLE,
                "updated": None,
                "version": None,
                "active_items": [],
                "pending_items": [],
            }
        cfg = self._load_config()
        store = ProfileStore(
            cfg,
            ScanIndexBackend(self.memory_home, config=cfg),
            SourceTokenRegistry(),
        )
        return 200, store.read_profile_for_workbench()

    def _handle_get_settings(self, _req: ApiRequest) -> tuple[int, dict[str, Any]]:
        presets = _presets_payload()
        tier1 = list(TIER1_CLIENTS)
        all_clients = sorted(VALID_CLIENTS)
        if not self._config_exists():
            return 200, {
                "initialized": False,
                "config_valid": False,
                "config_error": None,
                "memory_home": str(self.memory_home),
                "global_read_only": None,
                "profile_read_only": None,
                "people_read_only": None,
                "digest_read_only": None,
                "spaces": [],
                "workspaces": [],
                "missing_write_policy_bindings": [],
                "presets": presets,
                "tier1_clients": tier1,
                "all_clients": all_clients,
            }
        try:
            cfg = self._load_config()
        except MemDockError as exc:
            return 200, {
                "initialized": True,
                "config_valid": False,
                "config_error": exc.message,
                "memory_home": str(self.memory_home),
                "global_read_only": None,
                "profile_read_only": None,
                "people_read_only": None,
                "digest_read_only": None,
                "spaces": [],
                "workspaces": [],
                "missing_write_policy_bindings": [],
                "presets": presets,
                "tier1_clients": tier1,
                "all_clients": all_clients,
            }
        missing_wp = inspect_missing_write_policy_bindings(self.memory_home)
        spaces_list = [
            {
                "space_id": sid,
                "read_only": binding.read_only,
                "storage_mode": binding.storage_mode,
                "preset": binding.preset,
                "allowed_extra_fields": list(binding.allowed_extra_fields),
                "has_guard": binding.guard_command is not None,
                "workspaces": [
                    str(b.workspace) for b in cfg.bindings if b.space_id == sid
                ],
            }
            for sid in cfg.list_space_ids()
            for binding in (cfg.get_space_binding(sid),)
        ]
        workspaces_list = [
            {
                "workspace": str(b.workspace),
                "space_id": b.space_id,
                "read_only": b.read_only,
                "people_access": b.people_access,
                "client": b.client,
                "clients": list(b.clients),
                "storage_mode": b.storage_mode,
                "preset": b.preset,
            }
            for b in cfg.bindings
        ]
        return 200, {
            "initialized": True,
            "config_valid": True,
            "config_error": None,
            "memory_home": str(self.memory_home),
            "global_read_only": cfg.read_only,
            "profile_read_only": cfg.profile.read_only,
            "people_read_only": cfg.people.read_only,
            "digest_read_only": cfg.digest.read_only,
            "spaces": spaces_list,
            "workspaces": workspaces_list,
            "missing_write_policy_bindings": missing_wp,
            "presets": presets,
            "tier1_clients": tier1,
            "all_clients": all_clients,
        }

    def _handle_update_settings(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        unknown = set(req.body.keys()) - _ALLOWED_SETTINGS_KEYS
        if unknown:
            bad = ", ".join(sorted(unknown))
            raise MemDockError(
                ErrorCode.INVALID_ARGUMENT,
                f"Unsupported settings field(s): {bad}.",
            )
        result = update_config_settings(
            self.memory_home,
            global_read_only=req.body.get("global_read_only"),
            people_read_only=req.body.get("people_read_only"),
            digest_read_only=req.body.get("digest_read_only"),
            profile_read_only=req.body.get("profile_read_only"),
            space_read_only=req.body.get("space_read_only"),
            workspace_people_access=req.body.get("workspace_people_access"),
        )
        return 200, result

    def _handle_setup_office_default(
        self, req: ApiRequest
    ) -> tuple[int, dict[str, Any]]:
        raw_lang = req.body.get("lang", "zh")
        if not isinstance(raw_lang, str) or not raw_lang.strip():
            raise MemDockError(
                ErrorCode.INVALID_ARGUMENT,
                "Field 'lang' must be a non-empty string.",
            )
        result = ensure_default_office_space(self.memory_home, lang=raw_lang.strip())
        return 200, result

    def _handle_setup_snippets(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        client = _query_first(req.query, "client") or "workbuddy"
        mode = _query_first(req.query, "mode") or "office_rw"
        space_id = _query_first(req.query, "space_id") or "office"
        lang = _query_first(req.query, "lang") or "zh"
        _validate_path_id(space_id, "space_id", is_space_id=True)
        result = build_client_global_snippets(
            self.memory_home,
            client=client,
            mode=mode,
            space_id=space_id,
            lang=lang,
        )
        return 200, result

    def _handle_setup_shortcut(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        if req.body or req.query:
            raise MemDockError(
                ErrorCode.INVALID_ARGUMENT,
                "POST /api/setup/shortcut does not accept path or body parameters.",
            )
        try:
            from memdock.workbench.launcher import create_desktop_shortcut
        except ImportError:
            return 501, _error_payload(
                "NOT_IMPLEMENTED",
                "Desktop shortcut launcher is not available.",
            )
        result = create_desktop_shortcut(
            self.memory_home,
            target_dir=self._shortcut_target_dir,
        )
        if isinstance(result, dict):
            return 200, result
        return 200, {"ok": True, "path": str(result)}

    def _handle_list_trash(self, _req: ApiRequest) -> tuple[int, dict[str, Any]]:
        return 200, {"items": list_trash(self.memory_home)}

    def _handle_restore_trash(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        filename = _require_body_str(req.body, "filename")
        force = _optional_body_bool(req.body, "force", default=False)
        return 200, restore_trash(self.memory_home, filename, force=force)

    def _handle_list_backups(self, _req: ApiRequest) -> tuple[int, dict[str, Any]]:
        return 200, {"items": list_backups(self.memory_home)}

    def _handle_restore_backup(self, req: ApiRequest) -> tuple[int, dict[str, Any]]:
        filename = _require_body_str(req.body, "filename")
        raw_target_kind = req.body.get("target_kind", "space")
        if not isinstance(raw_target_kind, str) or not raw_target_kind.strip():
            raise MemDockError(
                ErrorCode.INVALID_ARGUMENT,
                "Field 'target_kind' must be a non-empty string.",
            )
        target_kind = raw_target_kind.strip()
        raw_space_id = req.body.get("space_id")
        space_id: str | None = None
        if raw_space_id is not None:
            if not isinstance(raw_space_id, str):
                raise MemDockError(
                    ErrorCode.INVALID_ARGUMENT,
                    "Field 'space_id' must be a string.",
                )
            space_id = raw_space_id.strip() or None
        raw_rel_path = req.body.get("rel_path", "")
        if raw_rel_path is None:
            rel_path = ""
        elif isinstance(raw_rel_path, str):
            rel_path = raw_rel_path
        else:
            raise MemDockError(
                ErrorCode.INVALID_ARGUMENT,
                "Field 'rel_path' must be a string.",
            )
        force = _optional_body_bool(req.body, "force", default=False)
        return 200, restore_backup(
            self.memory_home,
            filename,
            space_id,
            rel_path,
            target_kind=target_kind,
            force=force,
        )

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

    def wait(self, timeout: float | None = None) -> bool:
        """Block until shutdown teardown finishes or timeout expires."""
        return self._teardown_done.wait(timeout=timeout)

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
