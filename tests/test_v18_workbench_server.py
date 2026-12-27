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

from memdock.config import load_config
from memdock.errors import ErrorCode, MemDockError
from memdock.index import ScanIndexBackend
from memdock.profile import PROFILE_ID, ProfileStore
from memdock.security import SourceTokenRegistry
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


def test_static_routes_missing_package_and_traversal_return_404(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib.resources as importlib_resources

    real_files = importlib_resources.files

    def _missing_static_files(package: Any) -> Any:
        if package == "memdock.workbench.static":
            raise ModuleNotFoundError("No module named 'memdock.workbench.static'")
        return real_files(package)

    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    server.start_in_background()
    try:
        # Real static package is present and serves GET / with strict security headers.
        status_ok, headers_ok, raw_ok = _request(server.port, "GET", "/")
        assert status_ok == 200
        _assert_security_headers(headers_ok)
        assert headers_ok.get("Content-Type") == "text/html; charset=utf-8"
        assert raw_ok and not raw_ok.startswith(b"\xef\xbb\xbf")

        # Traversal and non-allowlisted static paths always return 404.
        for path in (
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

        # Missing static package sub-case still fails cleanly with 404.
        monkeypatch.setattr(importlib_resources, "files", _missing_static_files)
        for path in (
            "/",
            "/static/index.html",
            "/static/styles.css",
            "/static/app.js",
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
        assert status == 400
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
        assert status_secret == 400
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


def _api_json(
    server: WorkbenchServer,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    status, headers, raw = _request(
        server.port,
        method,
        path,
        headers={"X-MemDock-Token": server.token},
        body=body,
    )
    _assert_security_headers(headers)
    return status, json.loads(raw.decode("utf-8"))


def _write_workbench_config(
    memory_home: Path,
    *,
    global_read_only: bool = True,
    profile_read_only: bool = True,
    people_read_only: bool = True,
    digest_read_only: bool = True,
    bindings: list[dict[str, Any]] | None = None,
) -> None:
    lines = [
        f"read_only = {'true' if global_read_only else 'false'}",
        "",
        "[profile]",
        f"read_only = {'true' if profile_read_only else 'false'}",
        "",
        "[people]",
        f"read_only = {'true' if people_read_only else 'false'}",
        "",
        "[digest]",
        f"read_only = {'true' if digest_read_only else 'false'}",
        "",
    ]
    for binding in bindings or []:
        lines.append("[[bindings]]")
        lines.append(f"workspace = {json.dumps(str(binding['workspace']))}")
        lines.append(f"space_id = {json.dumps(str(binding['space_id']))}")
        lines.append(
            f"read_only = {'true' if binding.get('read_only', True) else 'false'}"
        )
        if binding.get("preset"):
            lines.append(f"preset = {json.dumps(str(binding['preset']))}")
        if binding.get("client"):
            lines.append(f"client = {json.dumps(str(binding['client']))}")
        if binding.get("people_access"):
            lines.append(
                f"people_access = {json.dumps(str(binding['people_access']))}"
            )
        if binding.get("allowed_extra_fields"):
            vals = ", ".join(json.dumps(x) for x in binding["allowed_extra_fields"])
            lines.append(f"allowed_extra_fields = [{vals}]")
        if binding.get("guard_command"):
            vals = ", ".join(json.dumps(x) for x in binding["guard_command"])
            lines.append(f"guard_command = [{vals}]")
        lines.append("")
    memory_home.mkdir(parents=True, exist_ok=True)
    (memory_home / "config.toml").write_text("\n".join(lines), encoding="utf-8")


def _seed_space_dirs(memory_home: Path, space_id: str) -> Path:
    root = memory_home / "spaces" / space_id
    for layer in ("L0", "L1", "L2"):
        (root / layer).mkdir(parents=True, exist_ok=True)
    return root


def test_uninitialized_home_onboarding_and_snippets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mem_home = tmp_path / "empty_home"
    mem_home.mkdir()
    monkeypatch.setitem(__import__("sys").modules, "memdock.workbench.launcher", None)

    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        st, dash = _api_json(server, "GET", "/api/dashboard")
        assert st == 200
        assert dash["initialized"] is False
        assert dash["overview"] is None
        assert dash["dream_audit"] is None
        assert dash["doctor"]["config_valid"] is False
        assert dash["tier1_clients"] == ["workbuddy", "antigravity", "codex"]
        assert "office-daily" in {p["name"] for p in dash["presets"]}

        st_set, settings = _api_json(server, "GET", "/api/settings")
        assert st_set == 200
        assert settings["initialized"] is False
        assert settings["tier1_clients"] == ["workbuddy", "antigravity", "codex"]
        assert "workbuddy" in settings["all_clients"]
        assert "claude-code" in settings["all_clients"]
        assert "office-daily" in {p["name"] for p in settings["presets"]}

        st_prof, prof = _api_json(server, "GET", "/api/profile")
        assert st_prof == 200
        assert prof["exists"] is False
        assert prof["active_items"] == []
        assert prof["pending_items"] == []

        st_setup, setup = _api_json(
            server, "POST", "/api/setup/office-default", {"lang": "zh"}
        )
        assert st_setup == 200
        assert setup["created"] is True
        assert setup["space_id"] == "office"

        st_dash2, dash2 = _api_json(server, "GET", "/api/dashboard")
        assert st_dash2 == 200
        assert dash2["initialized"] is True
        assert any(s["space_id"] == "office" for s in dash2["overview"]["spaces"])

        st_snip, snip = _api_json(
            server,
            "GET",
            "/api/setup/snippets?client=workbuddy&mode=office_rw&lang=zh",
        )
        assert st_snip == 200
        assert snip["client"] == "workbuddy"
        assert snip["mode"] == "office_rw"
        assert "mcpServers" in snip["snippet"]

        st_sc, sc = _api_json(server, "POST", "/api/setup/shortcut", {})
        assert st_sc == 501
        assert sc["error"]["code"] == "NOT_IMPLEMENTED"
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_card_crud_on_ai_read_only_space_with_private_secret_and_trash_restore(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mem"
    ws_work = tmp_path / "ws_work"
    ws_work.mkdir()
    _seed_space_dirs(mem_home, "work")
    _write_workbench_config(
        mem_home,
        global_read_only=True,
        people_read_only=True,
        digest_read_only=True,
        bindings=[
            {
                "workspace": ws_work,
                "space_id": "work",
                "read_only": True,
                "preset": "office-daily",
                "people_access": "none",
                "allowed_extra_fields": ["topic", "owner"],
            }
        ],
    )

    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        # Create a person on AI read_only=True so we can link it from a card.
        st_p, created_p = _api_json(
            server,
            "POST",
            "/api/people",
            {"name": "林敏", "aliases": ["Min"], "org": "产品部"},
        )
        assert st_p == 201
        person_id = created_p["id"]

        # Create a sibling card for same_space_refs verification.
        st_sib, sib = _api_json(
            server,
            "POST",
            "/api/spaces/work/cards",
            {
                "layer": "L1",
                "title": "年度规划基线",
                "body": "基础参考资料。",
            },
        )
        assert st_sib == 201
        sib_id = sib["id"]

        # Create main card with <private> block, people link, and ref.
        st_c, created = _api_json(
            server,
            "POST",
            "/api/spaces/work/cards",
            {
                "layer": "L1",
                "title": "季度推进策略",
                "tags": ["q4", "plan"],
                "visibility": "private",
                "business_fact_as_of": "2026-12-01",
                "people": [person_id],
                "topic": "Q4",
                "body": (
                    f"参考 [[{sib_id}]] 推进。\n"
                    "<private>\n"
                    "PRIVATE_MARKER_ONLY_HUMAN 内部敏感判断。\n"
                    "</private>\n"
                    "公开摘要部分。"
                ),
            },
        )
        assert st_c == 201
        card_id = created["id"]
        v1 = created["version"]

        # List view redacts <private> content from snippet and exposes metadata.
        st_l, listed = _api_json(
            server,
            "GET",
            "/api/spaces/work/cards?layer=L1&q=PRIVATE_MARKER_ONLY_HUMAN&limit=50",
        )
        assert st_l == 200
        assert listed["total"] == 1
        item = listed["items"][0]
        assert item["id"] == card_id
        assert "PRIVATE_MARKER_ONLY_HUMAN" not in item["snippet"]
        assert "[private]" in item["snippet"]
        assert item["visibility"] == "private"
        assert item["tags"] == ["q4", "plan"]
        assert item["people"] == [person_id]
        assert item["has_private_blocks"] is True
        assert item["business_fact_as_of"] == "2026-12-01"
        assert item["version"] == v1
        assert item["status_summary"] == "current"

        # Detail view exposes full metadata, private_line_ranges, base_version, same_space_refs.
        st_d, detail = _api_json(server, "GET", f"/api/spaces/work/cards/{card_id}")
        assert st_d == 200
        assert detail["id"] == card_id
        assert detail["space_id"] == "work"
        assert detail["layer"] == "L1"
        assert detail["base_version"] == v1
        assert detail["version"] == v1
        assert detail["visibility"] == "private"
        assert detail["has_private_blocks"] is True
        assert detail["private_line_ranges"] == [[2, 4]]
        assert detail["same_space_refs"] == [sib_id]
        assert detail["extra_fields"] == {"topic": "Q4"}
        assert detail["allowed_extra_fields"] == ["topic", "owner"]
        assert "PRIVATE_MARKER_ONLY_HUMAN" in detail["body"]

        # Stale base_version returns 409 VERSION_CONFLICT.
        st_cf, cf = _api_json(
            server,
            "PUT",
            f"/api/spaces/work/cards/{card_id}",
            {"base_version": "sha256:stale", "title": "不应写入"},
        )
        assert st_cf == 409
        assert cf["error"]["code"] == "VERSION_CONFLICT"

        # Valid update succeeds on AI read_only=True space.
        st_u, upd = _api_json(
            server,
            "PUT",
            f"/api/spaces/work/cards/{card_id}",
            {"base_version": v1, "body": "更新后内容。"},
        )
        assert st_u == 200
        v2 = upd["version"]
        assert v2 != v1

        # Secret scan fails closed with 400 SECRET_DETECTED and zero echo.
        fake_secret = "ghp_" + "A1" * 18
        st_sec, sec = _api_json(
            server,
            "PUT",
            f"/api/spaces/work/cards/{card_id}",
            {"base_version": v2, "body": f"token = {fake_secret}"},
        )
        assert st_sec == 400
        assert sec["error"]["code"] == "SECRET_DETECTED"
        assert fake_secret not in json.dumps(sec, ensure_ascii=False)

        # DELETE without base_version rejected with 400 INVALID_ARGUMENT.
        st_no_v, no_v = _api_json(
            server, "DELETE", f"/api/spaces/work/cards/{card_id}"
        )
        assert st_no_v == 400
        assert no_v["error"]["code"] == "INVALID_ARGUMENT"

        # DELETE via query param returns trash_file and soft-deletes card.
        st_del, deleted = _api_json(
            server,
            "DELETE",
            f"/api/spaces/work/cards/{card_id}?base_version={v2}",
        )
        assert st_del == 200
        assert deleted["status"] == "deleted"
        assert isinstance(deleted["trash_file"], str) and deleted["trash_file"].endswith(".md")

        st_gone, _ = _api_json(server, "GET", f"/api/spaces/work/cards/{card_id}")
        assert st_gone == 404

        st_tr, trash = _api_json(server, "GET", "/api/trash")
        assert st_tr == 200
        assert any(t["filename"] == deleted["trash_file"] for t in trash["items"])

        st_res, restored = _api_json(
            server,
            "POST",
            "/api/trash/restore",
            {"filename": deleted["trash_file"]},
        )
        assert st_res == 200
        assert restored["card_id"] == card_id

        st_back, back = _api_json(server, "GET", f"/api/spaces/work/cards/{card_id}")
        assert st_back == 200
        assert "更新后内容。" in back["body"]
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_external_guard_failure_exposes_redacted_local_diagnostics(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mem"
    ws = tmp_path / "ws_guarded"
    ws.mkdir()
    _seed_space_dirs(mem_home, "guarded")
    fake_secret = "ghp_" + "B2" * 18
    guard_script = tmp_path / "guard_reject.py"
    guard_script.write_text(
        (
            "import sys\n"
            f"sys.stderr.write('Guard rule violated: max 3 todos\\nsecret={fake_secret}\\n')\n"
            "sys.exit(2)\n"
        ),
        encoding="utf-8",
    )
    # Seed a valid card first before guard rejects updates.
    _write_workbench_config(
        mem_home,
        global_read_only=True,
        bindings=[
            {
                "workspace": ws,
                "space_id": "guarded",
                "read_only": True,
                "guard_command": [__import__("sys").executable, str(guard_script)],
            }
        ],
    )
    card_path = mem_home / "spaces" / "guarded" / "L1" / "m_seed01.md"
    card_path.write_text(
        "---\nid: m_seed01\ntitle: 守卫测试\nlayer: L1\nvalidity: current\nupdated: 2026-12-01\n---\n\n初始正文。\n",
        encoding="utf-8",
    )

    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        st_d, detail = _api_json(server, "GET", "/api/spaces/guarded/cards/m_seed01")
        assert st_d == 200
        st_u, err = _api_json(
            server,
            "PUT",
            "/api/spaces/guarded/cards/m_seed01",
            {"base_version": detail["version"], "body": "触发外部守卫拒绝。"},
        )
        assert st_u == 400
        assert err["error"]["code"] == "GUARD_FAILED"
        diag = err["error"]["details"]["diagnostics"]
        assert "Guard rule violated: max 3 todos" in diag
        assert fake_secret not in diag
        assert "[REDACTED_SECRET]" in diag
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_people_cross_space_backlinks_digest_crud_and_readonly_profile(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mem"
    ws_work = tmp_path / "ws_work"
    ws_office = tmp_path / "ws_office"
    ws_work.mkdir()
    ws_office.mkdir()
    _seed_space_dirs(mem_home, "work")
    _seed_space_dirs(mem_home, "office")
    _write_workbench_config(
        mem_home,
        global_read_only=True,
        profile_read_only=True,
        people_read_only=True,
        digest_read_only=True,
        bindings=[
            {
                "workspace": ws_work,
                "space_id": "work",
                "read_only": True,
                "people_access": "none",
            },
            {
                "workspace": ws_office,
                "space_id": "office",
                "read_only": True,
                "people_access": "none",
            },
        ],
    )

    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        # People CRUD on [people].read_only=True
        st_cp, cp = _api_json(
            server,
            "POST",
            "/api/people",
            {
                "name": "陈浩",
                "aliases": ["Howard"],
                "org": "运营中心",
                "role": "负责人",
                "status": "verified",
                "body": "负责跨部门沟通。",
            },
        )
        assert st_cp == 201
        pid = cp["id"]
        pv1 = cp["version"]

        # Link person from BOTH spaces.
        st_w, w_card = _api_json(
            server,
            "POST",
            "/api/spaces/work/cards",
            {
                "layer": "L0",
                "title": "工作项目协作",
                "people": [pid],
                "body": "项目联调事项。",
            },
        )
        assert st_w == 201
        st_o, o_card = _api_json(
            server,
            "POST",
            "/api/spaces/office/cards",
            {
                "layer": "L1",
                "title": "日常办公纪要",
                "people": [pid],
                "profile_hint": "偏好简短列表总结",
                "body": "周会结论。",
            },
        )
        assert st_o == 201

        # Search people by alias.
        st_lp, lp = _api_json(server, "GET", "/api/people?q=Howard&status=verified")
        assert st_lp == 200
        assert lp["total"] == 1
        assert lp["items"][0]["id"] == pid

        # Cross-space backlinks exposed to human workbench.
        st_rp, rp = _api_json(server, "GET", f"/api/people/{pid}")
        assert st_rp == 200
        assert rp["base_version"] == pv1
        related_ids = {item["id"] for item in rp["related_cards"]}
        assert f"work/{w_card['id']}" in related_ids
        assert f"office/{o_card['id']}" in related_ids

        # People update conflict + valid update + delete (body base_version) + restore.
        st_pcf, _ = _api_json(
            server,
            "PUT",
            f"/api/people/{pid}",
            {"base_version": "sha256:bad", "role": "总监"},
        )
        assert st_pcf == 409

        st_pu, pu = _api_json(
            server,
            "PUT",
            f"/api/people/{pid}",
            {"base_version": pv1, "role": "总监"},
        )
        assert st_pu == 200
        pv2 = pu["version"]

        st_pd, pd = _api_json(
            server,
            "DELETE",
            f"/api/people/{pid}",
            {"base_version": pv2},
        )
        assert st_pd == 200
        assert pd["trash_file"].endswith(".md")
        st_pr, _ = _api_json(
            server, "POST", "/api/trash/restore", {"filename": pd["trash_file"]}
        )
        assert st_pr == 200

        # Digest CRUD on [digest].read_only=True
        st_cd, cd = _api_json(
            server,
            "POST",
            "/api/digests",
            {
                "title": "本周全盘摘要",
                "digest_kind": "active",
                "covered_spaces": ["work", "office"],
                "body": "进展顺利。",
            },
        )
        assert st_cd == 201
        did = cd["id"]
        dv1 = cd["version"]

        st_ld, ld = _api_json(server, "GET", "/api/digests?kind=active")
        assert st_ld == 200
        assert ld["total"] == 1
        assert ld["items"][0]["id"] == did

        st_rd, rd = _api_json(server, "GET", f"/api/digests/{did}")
        assert st_rd == 200
        assert rd["base_version"] == dv1

        st_du, du = _api_json(
            server,
            "PUT",
            f"/api/digests/{did}",
            {"base_version": dv1, "body": "已更新进展。"},
        )
        assert st_du == 200
        dv2 = du["version"]

        st_dd, dd = _api_json(
            server, "DELETE", f"/api/digests/{did}?base_version={dv2}"
        )
        assert st_dd == 200
        assert dd["trash_file"].endswith(".md")
        st_dr, _ = _api_json(
            server, "POST", "/api/trash/restore", {"filename": dd["trash_file"]}
        )
        assert st_dr == 200

        # Profile read-only preview: one live item, one stale version item, one unconfirmed item.
        prof_path = mem_home / "user" / "profile.md"
        prof_path.parent.mkdir(parents=True, exist_ok=True)
        meta = {
            "version": 1,
            "items": [
                {
                    "item_id": "pref_live",
                    "text": "偏好简短列表总结",
                    "confirmed": True,
                    "sources": [
                        {
                            "space_id": "office",
                            "card_id": o_card["id"],
                            "card_version": o_card["version"],
                        }
                    ],
                },
                {
                    "item_id": "pref_stale",
                    "text": "旧版本来源偏好",
                    "confirmed": True,
                    "sources": [
                        {
                            "space_id": "office",
                            "card_id": o_card["id"],
                            "card_version": "sha256:outdated",
                        }
                    ],
                },
                {
                    "item_id": "pref_unconf",
                    "text": "待确认偏好",
                    "confirmed": False,
                    "sources": [
                        {
                            "space_id": "office",
                            "card_id": o_card["id"],
                            "card_version": o_card["version"],
                        }
                    ],
                },
            ],
        }
        prof_content = (
            "---\n"
            f"id: {PROFILE_ID}\n"
            "layer: profile\n"
            "title: 用户通用偏好画像\n"
            "updated: 2026-12-27\n"
            "---\n\n"
            "# 用户通用偏好画像\n\n"
            "- 偏好简短列表总结\n\n"
            "<!-- MEMDOCK_PROFILE_INTERNAL\n"
            + json.dumps(meta, ensure_ascii=False, indent=2)
            + "\n-->\n"
        )
        prof_path.write_text(prof_content, encoding="utf-8")

        cfg = load_config(mem_home)
        direct_prof = ProfileStore(
            cfg,
            ScanIndexBackend(mem_home, config=cfg),
            SourceTokenRegistry(),
        ).read_profile_for_workbench()
        assert direct_prof["exists"] is True
        assert len(direct_prof["active_items"]) == 1
        assert direct_prof["active_items"][0]["item_id"] == "pref_live"
        assert direct_prof["active_items"][0]["sources"][0]["valid"] is True
        pending_map = {x["item_id"]: x for x in direct_prof["pending_items"]}
        assert pending_map["pref_stale"]["sources"][0]["valid"] is False
        assert pending_map["pref_unconf"]["confirmed"] is False
        assert pending_map["pref_unconf"]["sources"][0]["valid"] is True
        assert str(tmp_path) not in json.dumps(direct_prof, ensure_ascii=False)

        st_prof, prof_api = _api_json(server, "GET", "/api/profile")
        assert st_prof == 200
        assert prof_api == direct_prof

        for method in ("POST", "PUT", "DELETE"):
            st_m, err_m = _api_json(server, method, "/api/profile", {})
            assert st_m == 405, f"Expected 405 for {method} /api/profile"
            assert err_m["error"]["code"] == "METHOD_NOT_ALLOWED"
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_settings_config_backup_restore_ops_and_path_traversal(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mem"
    ws = tmp_path / "ws_app"
    ws.mkdir()
    _seed_space_dirs(mem_home, "app")
    # Seed a WorkBuddy MCP config missing --write-policy to trigger warning when AI write enabled.
    (ws / ".mcp.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "memdock-app": {
                        "command": "python",
                        "args": ["-m", "memdock.server", "--memory-home", str(mem_home)],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    _write_workbench_config(
        mem_home,
        global_read_only=True,
        people_read_only=True,
        digest_read_only=True,
        bindings=[
            {
                "workspace": ws,
                "space_id": "app",
                "read_only": True,
                "client": "workbuddy",
                "people_access": "none",
            }
        ],
    )

    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        st_s1, s1 = _api_json(server, "GET", "/api/settings")
        assert st_s1 == 200
        assert s1["initialized"] is True
        assert s1["global_read_only"] is True
        assert s1["missing_write_policy_bindings"] == []

        # Enable space_read_only=False without silently flipping global_read_only.
        st_u1, u1 = _api_json(
            server,
            "PUT",
            "/api/settings",
            {
                "space_read_only": {"app": False},
                "people_read_only": False,
                "workspace_people_access": {str(ws): "read_write"},
            },
        )
        assert st_u1 == 200
        assert u1["global_read_only"] is True
        assert u1["spaces"]["app"] is False
        assert u1["people_read_only"] is False
        assert u1["workspaces"][str(ws.resolve())]["people_access"] == "read_write"
        assert len(u1["missing_write_policy_bindings"]) == 1
        assert u1["backup_file"].startswith("config/")

        # Config backup listing and restore.
        st_b, backups = _api_json(server, "GET", "/api/backups")
        assert st_b == 200
        assert any(item["filename"] == u1["backup_file"] for item in backups["items"])

        st_br, br = _api_json(
            server,
            "POST",
            "/api/backups/restore",
            {
                "filename": u1["backup_file"],
                "target_kind": "config",
                "force": True,
            },
        )
        assert st_br == 200
        assert br["entity_kind"] == "config"
        assert br["people_read_only"] is True

        # Ops: unlock stale lock, unfreeze, write catalog.
        locks_dir = mem_home / "private" / "locks"
        locks_dir.mkdir(parents=True, exist_ok=True)
        (locks_dir / "FROZEN").write_text("test freeze\n", encoding="utf-8")
        (locks_dir / "stale.lock").write_text(
            json.dumps({"pid": 99999999, "created_at": 1.0}), encoding="utf-8"
        )

        st_uf, uf = _api_json(server, "POST", "/api/ops/unfreeze", {})
        assert st_uf == 200
        assert uf["was_frozen"] is True
        assert not (locks_dir / "FROZEN").exists()

        st_ul, ul = _api_json(server, "POST", "/api/ops/unlock", {})
        assert st_ul == 200
        assert "stale.lock" in ul["removed"]

        st_cat, cat = _api_json(server, "POST", "/api/ops/write-catalog", {})
        assert st_cat == 200
        assert (mem_home / "user" / "catalog.md").is_file()
        assert cat["ok"] is True

        # Path traversal rejections return 400 INVALID_ARGUMENT.
        for bad_method, bad_path, bad_body in (
            ("GET", "/api/spaces/app/cards/..%2Fsecret", None),
            ("GET", "/api/spaces/app/cards/../secret", None),
            ("GET", "/api/spaces/..%2Fapp/cards/m_abc", None),
            ("GET", "/api/people/..%2Fsecret", None),
            ("GET", "/api/digests/..%2Fsecret", None),
            (
                "POST",
                "/api/backups/restore",
                {"filename": "../secret.md", "space_id": "app", "rel_path": "L1/a.md"},
            ),
            ("POST", "/api/trash/restore", {"filename": "../secret.md"}),
        ):
            st_bad, err_bad = _api_json(server, bad_method, bad_path, bad_body)
            assert st_bad == 400, f"Expected 400 for {bad_method} {bad_path}, got {st_bad}"
            assert err_bad["error"]["code"] == "INVALID_ARGUMENT"
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_corrupt_config_settings_returns_200_and_allows_backup_recovery(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mem"
    ws = tmp_path / "ws_recover"
    ws.mkdir()
    _seed_space_dirs(mem_home, "office")
    _write_workbench_config(
        mem_home,
        global_read_only=True,
        people_read_only=True,
        digest_read_only=True,
        bindings=[
            {
                "workspace": ws,
                "space_id": "office",
                "read_only": True,
                "client": "workbuddy",
            }
        ],
    )

    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        # Trigger a config backup snapshot through a normal settings update.
        st_upd, upd = _api_json(
            server,
            "PUT",
            "/api/settings",
            {"people_read_only": False},
        )
        assert st_upd == 200
        backup_file = upd["backup_file"]
        assert backup_file.startswith("config/")

        # Corrupt config.toml on disk.
        (mem_home / "config.toml").write_text("[broken toml ==", encoding="utf-8")

        st_set, settings = _api_json(server, "GET", "/api/settings")
        assert st_set == 200
        assert settings["initialized"] is True
        assert settings["config_valid"] is False
        assert isinstance(settings["config_error"], str) and settings["config_error"]
        assert settings["global_read_only"] is None
        assert settings["people_read_only"] is None
        assert settings["digest_read_only"] is None
        assert settings["profile_read_only"] is None
        assert settings["spaces"] == []
        assert settings["workspaces"] == []
        assert settings["missing_write_policy_bindings"] == []
        assert settings["tier1_clients"] == ["workbuddy", "antigravity", "codex"]
        assert "workbuddy" in settings["all_clients"]
        assert "office-daily" in {p["name"] for p in settings["presets"]}

        st_bk, backups = _api_json(server, "GET", "/api/backups")
        assert st_bk == 200
        assert any(item["filename"] == backup_file for item in backups["items"])

        st_res, restored = _api_json(
            server,
            "POST",
            "/api/backups/restore",
            {"filename": backup_file, "target_kind": "config", "force": True},
        )
        assert st_res == 200
        assert restored["entity_kind"] == "config"

        st_ok, settings_ok = _api_json(server, "GET", "/api/settings")
        assert st_ok == 200
        assert settings_ok["initialized"] is True
        assert settings_ok["config_valid"] is True
        assert settings_ok["config_error"] is None
        assert settings_ok["people_read_only"] is True
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_large_person_and_digest_body_exceeding_budget_returns_full_body(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import memdock.workbench.server as workbench_server_mod

    mem_home = tmp_path / "mem"
    ws = tmp_path / "ws_large"
    ws.mkdir()
    _seed_space_dirs(mem_home, "office")
    _write_workbench_config(
        mem_home,
        global_read_only=True,
        people_read_only=True,
        digest_read_only=True,
        bindings=[
            {
                "workspace": ws,
                "space_id": "office",
                "read_only": True,
                "client": "workbuddy",
            }
        ],
    )

    monkeypatch.setattr(workbench_server_mod, "_FULL_WORKBENCH_BUDGET", 100)
    long_person_body = "# 背景\n" + ("联系人详细记录。" * 40) + "\n"
    long_digest_body = "# 周报\n" + ("跨空间摘要内容。" * 40) + "\n"
    assert len(long_person_body) > 100
    assert len(long_digest_body) > 100

    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        st_cp, cp = _api_json(
            server,
            "POST",
            "/api/people",
            {"name": "长正文测试", "body": long_person_body},
        )
        assert st_cp == 201
        st_gp, gp = _api_json(server, "GET", f"/api/people/{cp['id']}")
        assert st_gp == 200
        assert gp["body"] == long_person_body
        assert gp["content"] == long_person_body
        assert gp["body"] != ""

        st_cd, cd = _api_json(
            server,
            "POST",
            "/api/digests",
            {
                "title": "长摘要测试",
                "digest_kind": "active",
                "body": long_digest_body,
            },
        )
        assert st_cd == 201
        st_gd, gd = _api_json(server, "GET", f"/api/digests/{cd['id']}")
        assert st_gd == 200
        assert gd["body"] == long_digest_body
        assert gd["content"] == long_digest_body
        assert gd["body"] != ""

        # Trailing newline in route path must not match under re.fullmatch.
        st_nl, _ = _api_json(server, "GET", "/api/ping%0a")
        assert st_nl == 404
        route, match = server._match_route("GET", "/api/ping\n")
        assert route is None and match is None
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()
