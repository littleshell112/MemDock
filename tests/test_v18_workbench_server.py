"""Tests for V1.8 M2 Workbench HTTP core, security middleware, and lifecycle."""

from __future__ import annotations

import http.client
import json
import os
from pathlib import Path
import threading
import time
from typing import Any

import pytest

from memdock.errors import ErrorCode, MemDockError
from memdock.workbench import WorkbenchServer
from memdock.workbench.server import WorkbenchServer as ServerFromModule


EXPECTED_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)


def _request(
    port: int,
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | str | bytes | None = None,
) -> tuple[int, http.client.HTTPMessage, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        req_headers = dict(headers or {})
        payload: bytes | None = None
        if isinstance(body, dict):
            payload = json.dumps(body).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json")
        elif isinstance(body, str):
            payload = body.encode("utf-8")
        elif isinstance(body, bytes):
            payload = body
        conn.putrequest(method, path, skip_host="Host" in req_headers)
        for key, value in req_headers.items():
            conn.putheader(key, value)
        if payload is not None:
            conn.putheader("Content-Length", str(len(payload)))
        conn.endheaders(payload)
        resp = conn.getresponse()
        data = resp.read()
        return resp.status, resp.headers, data
    finally:
        conn.close()


def _assert_security_headers(headers: http.client.HTTPMessage) -> None:
    assert headers.get("Content-Security-Policy") == EXPECTED_CSP
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("Cache-Control") == "no-store"
    assert headers.get("Access-Control-Allow-Origin") is None


def _workbench_threads() -> list[threading.Thread]:
    return [
        t
        for t in threading.enumerate()
        if t.is_alive() and t.name.startswith("memdock-workbench-")
    ]


def _wait_for_no_workbench_threads(timeout: float = 2.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _workbench_threads():
            return
        time.sleep(0.02)
    assert not _workbench_threads(), f"Dangling threads: {_workbench_threads()}"


def test_reexport_and_ephemeral_loopback_binding(tmp_path: Path) -> None:
    assert WorkbenchServer is ServerFromModule
    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    try:
        assert server.port > 0
        assert server.token
        assert len(server.token) >= 32
        assert server.base_url == f"http://127.0.0.1:{server.port}"
        assert server.url == f"http://127.0.0.1:{server.port}/#token={server.token}"
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_ping_valid_token_and_security_headers(tmp_path: Path) -> None:
    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    server.start_in_background()
    try:
        status, headers, raw = _request(
            server.port,
            "GET",
            "/api/ping",
            headers={"X-MemDock-Token": server.token},
        )
        assert status == 200
        _assert_security_headers(headers)
        assert json.loads(raw.decode("utf-8")) == {"ok": True, "pid": os.getpid()}

        status_localhost, headers_localhost, _ = _request(
            server.port,
            "GET",
            "/api/ping",
            headers={
                "Host": f"localhost:{server.port}",
                "X-MemDock-Token": server.token,
            },
        )
        assert status_localhost == 200
        _assert_security_headers(headers_localhost)
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_rejects_spoofed_host_header(tmp_path: Path) -> None:
    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    server.start_in_background()
    try:
        for host in ("evil.example:9999", f"evil.example:{server.port}", "127.0.0.1"):
            status, headers, raw = _request(
                server.port,
                "GET",
                "/api/ping",
                headers={"Host": host, "X-MemDock-Token": server.token},
            )
            assert status == 403, f"Expected 403 for Host={host!r}"
            _assert_security_headers(headers)
            payload = json.loads(raw.decode("utf-8"))
            assert set(payload["error"].keys()) == {"code", "message", "details"}
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_rejects_missing_and_wrong_token(tmp_path: Path) -> None:
    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    server.start_in_background()
    try:
        cases = [
            ("GET", "/api/ping", {}),
            ("GET", "/api/ping", {"X-MemDock-Token": "wrong-token"}),
            ("GET", "/%61pi/ping", {}),
            ("POST", "/api/tab-close", {}),
            ("POST", "/api/tab-close", {"X-MemDock-Token": "wrong-token"}),
            ("POST", "/api/shutdown", {}),
        ]
        for method, path, hdrs in cases:
            body = {"tab_id": "t1"} if method == "POST" and "tab-close" in path else None
            status, headers, raw = _request(
                server.port, method, path, headers=hdrs, body=body
            )
            assert status == 401, f"Expected 401 for {method} {path} headers={hdrs}"
            _assert_security_headers(headers)
            payload = json.loads(raw.decode("utf-8"))
            assert payload["error"]["code"] == "UNAUTHORIZED"
            assert isinstance(payload["error"]["details"], dict)
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_rejects_cross_site_origin_and_sec_fetch_site_on_writes(tmp_path: Path) -> None:
    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    server.start_in_background()
    try:
        bad_header_sets = [
            {
                "X-MemDock-Token": server.token,
                "Origin": "https://evil.example",
            },
            {
                "X-MemDock-Token": server.token,
                "Origin": "null",
            },
            {
                "X-MemDock-Token": server.token,
                "Origin": f"http://127.0.0.1:{server.port + 1}",
            },
            {
                "X-MemDock-Token": server.token,
                "Sec-Fetch-Site": "cross-site",
            },
            {
                "X-MemDock-Token": server.token,
                "Sec-Fetch-Site": "same-site",
            },
        ]
        for hdrs in bad_header_sets:
            status, headers, _ = _request(
                server.port,
                "POST",
                "/api/heartbeat",
                headers=hdrs,
                body={"tab_id": "t1"},
            )
            assert status == 403, f"Expected 403 for {hdrs}"
            _assert_security_headers(headers)

        good_status, good_headers, _ = _request(
            server.port,
            "POST",
            "/api/heartbeat",
            headers={
                "X-MemDock-Token": server.token,
                "Origin": f"http://127.0.0.1:{server.port}",
                "Sec-Fetch-Site": "same-origin",
            },
            body={"tab_id": "t1"},
        )
        assert good_status == 200
        _assert_security_headers(good_headers)
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_static_routes_missing_package_and_traversal_return_404(tmp_path: Path) -> None:
    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    server.start_in_background()
    try:
        for path in (
            "/",
            "/static/index.html",
            "/static/styles.css",
            "/static/app.js",
            "/static/../secret",
            "/static/%2e%2e/secret",
            "/static/__init__.py",
            "/static/unknown.js",
            "/static/sub/app.js",
        ):
            status, headers, raw = _request(server.port, "GET", path)
            assert status == 404, f"Expected 404 for {path}, got {status}"
            _assert_security_headers(headers)
            payload = json.loads(raw.decode("utf-8"))
            assert payload["error"]["code"] == "NOT_FOUND"
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_invalid_json_and_missing_tab_id_return_400(tmp_path: Path) -> None:
    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    server.start_in_background()
    try:
        status_bad_json, _, _ = _request(
            server.port,
            "POST",
            "/api/heartbeat",
            headers={
                "X-MemDock-Token": server.token,
                "Content-Type": "application/json",
            },
            body="{not-json",
        )
        assert status_bad_json == 400

        status_missing_tab, _, _ = _request(
            server.port,
            "POST",
            "/api/heartbeat",
            headers={"X-MemDock-Token": server.token},
            body={},
        )
        assert status_missing_tab == 400

        status_empty_tab, _, _ = _request(
            server.port,
            "POST",
            "/api/tab-close",
            headers={"X-MemDock-Token": server.token},
            body={"tab_id": "   "},
        )
        assert status_empty_tab == 400
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_route_hook_and_memdock_error_local_diagnostics(tmp_path: Path) -> None:
    server = WorkbenchServer(tmp_path, auto_shutdown=False)

    def _fail_guard(_req: Any) -> tuple[int, dict[str, Any]]:
        raise MemDockError(
            ErrorCode.GUARD_FAILED,
            "External guard rejected the save operation (exit code 1).",
            local_diagnostics="L0 item limit exceeded",
        )

    def _fail_secret(_req: Any) -> tuple[int, dict[str, Any]]:
        raise MemDockError(
            ErrorCode.SECRET_DETECTED,
            "Secret pattern detected in request body.",
        )

    server.add_route("GET", "/api/test/guard", _fail_guard)
    server.add_route("GET", "/api/test/secret", _fail_secret)
    server.start_in_background()
    try:
        status, headers, raw = _request(
            server.port,
            "GET",
            "/api/test/guard",
            headers={"X-MemDock-Token": server.token},
        )
        assert status == 422
        _assert_security_headers(headers)
        payload = json.loads(raw.decode("utf-8"))
        assert payload == {
            "error": {
                "code": "GUARD_FAILED",
                "message": "External guard rejected the save operation (exit code 1).",
                "details": {"diagnostics": "L0 item limit exceeded"},
            }
        }

        status_secret, _, raw_secret = _request(
            server.port,
            "GET",
            "/api/test/secret",
            headers={"X-MemDock-Token": server.token},
        )
        assert status_secret == 422
        payload_secret = json.loads(raw_secret.decode("utf-8"))
        assert payload_secret == {
            "error": {
                "code": "SECRET_DETECTED",
                "message": "Secret pattern detected in request body.",
                "details": {},
            }
        }
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_f5_refresh_cancels_tab_close_grace_then_shuts_down(tmp_path: Path) -> None:
    shutdown_calls: list[float] = []
    server = WorkbenchServer(
        tmp_path,
        auto_shutdown=True,
        startup_grace_seconds=5.0,
        tab_close_grace_seconds=0.4,
        idle_timeout_seconds=2.0,
        on_shutdown=lambda: shutdown_calls.append(time.monotonic()),
    )
    server.start_in_background()
    try:
        hdrs = {"X-MemDock-Token": server.token}
        status, _, _ = _request(
            server.port, "POST", "/api/heartbeat", headers=hdrs, body={"tab_id": "t1"}
        )
        assert status == 200

        status, _, _ = _request(
            server.port, "POST", "/api/tab-close", headers=hdrs, body={"tab_id": "t1"}
        )
        assert status == 200

        time.sleep(0.15)
        status, _, _ = _request(
            server.port, "POST", "/api/heartbeat", headers=hdrs, body={"tab_id": "t2"}
        )
        assert status == 200

        # Wait past the original 0.4s grace window to verify shutdown was cancelled.
        time.sleep(0.55)
        ping_status, _, _ = _request(server.port, "GET", "/api/ping", headers=hdrs)
        assert ping_status == 200
        assert shutdown_calls == []

        close_started = time.monotonic()
        status, _, _ = _request(
            server.port, "POST", "/api/tab-close", headers=hdrs, body={"tab_id": "t2"}
        )
        assert status == 200

        deadline = close_started + 1.2
        while time.monotonic() < deadline and not shutdown_calls:
            time.sleep(0.02)
        assert len(shutdown_calls) == 1
        assert (shutdown_calls[0] - close_started) < 1.1
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()
    assert len(shutdown_calls) == 1


def test_explicit_shutdown_stops_immediately_with_active_tab(tmp_path: Path) -> None:
    shutdown_called = threading.Event()
    server = WorkbenchServer(
        tmp_path,
        auto_shutdown=False,
        on_shutdown=shutdown_called.set,
    )
    server.start_in_background()
    try:
        hdrs = {"X-MemDock-Token": server.token}
        status, _, _ = _request(
            server.port, "POST", "/api/heartbeat", headers=hdrs, body={"tab_id": "active"}
        )
        assert status == 200

        started = time.monotonic()
        status, headers, raw = _request(
            server.port, "POST", "/api/shutdown", headers=hdrs
        )
        assert status == 200
        _assert_security_headers(headers)
        assert json.loads(raw.decode("utf-8")) == {
            "ok": True,
            "status": "shutting_down",
        }

        assert shutdown_called.wait(timeout=0.5)
        assert (time.monotonic() - started) < 0.5
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_startup_grace_and_idle_timeout_auto_shutdown(tmp_path: Path) -> None:
    startup_done = threading.Event()
    s1 = WorkbenchServer(
        tmp_path,
        auto_shutdown=True,
        startup_grace_seconds=0.25,
        tab_close_grace_seconds=0.5,
        idle_timeout_seconds=1.0,
        on_shutdown=startup_done.set,
    )
    s1.start_in_background()
    try:
        assert startup_done.wait(timeout=1.0)
    finally:
        s1.shutdown()
    _wait_for_no_workbench_threads()

    idle_done = threading.Event()
    s2 = WorkbenchServer(
        tmp_path,
        auto_shutdown=True,
        startup_grace_seconds=5.0,
        tab_close_grace_seconds=5.0,
        idle_timeout_seconds=0.35,
        on_shutdown=idle_done.set,
    )
    s2.start_in_background()
    try:
        status, _, _ = _request(
            s2.port,
            "POST",
            "/api/heartbeat",
            headers={"X-MemDock-Token": s2.token},
            body={"tab_id": "crashed-tab"},
        )
        assert status == 200
        assert idle_done.wait(timeout=1.2)
    finally:
        s2.shutdown()
    _wait_for_no_workbench_threads()
