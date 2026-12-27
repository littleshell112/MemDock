"""Tests for V1.8 M2 single-instance launcher, desktop shortcuts, and `memdock ui`."""

from __future__ import annotations

import http.client
import json
import os
from pathlib import Path
import stat
import threading
import time
import tomllib
from typing import Any

import pytest

from memdock import cli
from memdock.errors import ErrorCode, MemDockError
from memdock.workbench import (
    WorkbenchServer,
    create_desktop_shortcut,
    launch_workbench,
)
from memdock.workbench import launcher as launcher_mod


REPO_ROOT = Path(__file__).resolve().parent.parent


def _api_json(
    server: WorkbenchServer,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
    try:
        headers = {"X-MemDock-Token": server.token}
        payload: bytes | None = None
        if body is not None:
            payload = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(payload))
        conn.request(method, path, body=payload, headers=headers)
        resp = conn.getresponse()
        raw = resp.read()
        return resp.status, json.loads(raw.decode("utf-8"))
    finally:
        conn.close()


def _ping(port: int, token: str) -> dict[str, Any]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", "/api/ping", headers={"X-MemDock-Token": token})
        resp = conn.getresponse()
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))
    finally:
        conn.close()


def _shutdown_by_port(port: int, token: str) -> dict[str, Any]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        payload = b"{}"
        conn.request(
            "POST",
            "/api/shutdown",
            body=payload,
            headers={
                "X-MemDock-Token": token,
                "Content-Type": "application/json",
                "Content-Length": str(len(payload)),
            },
        )
        resp = conn.getresponse()
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))
    finally:
        conn.close()


def _read_no_bom(path: Path) -> str:
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), f"Unexpected UTF-8 BOM in {path}"
    return raw.decode("utf-8")


def _wait_for_state_file(
    state_path: Path,
    timeout: float = 5.0,
    *,
    exclude_token: str | None = None,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if state_path.is_file():
            try:
                data = json.loads(state_path.read_text(encoding="utf-8"))
                if (
                    isinstance(data, dict)
                    and "port" in data
                    and "token" in data
                    and data.get("token") != exclude_token
                ):
                    return data
            except (OSError, json.JSONDecodeError):
                pass
        time.sleep(0.02)
    raise AssertionError(f"Timed out waiting for {state_path}")


def _workbench_threads() -> list[threading.Thread]:
    return [
        t
        for t in threading.enumerate()
        if t.is_alive() and t.name.startswith("memdock-workbench-")
    ]


def _wait_for_no_workbench_threads(timeout: float = 3.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _workbench_threads():
            return
        time.sleep(0.02)
    assert not _workbench_threads(), f"Dangling threads: {_workbench_threads()}"


def test_reexports_and_pyproject_scripts() -> None:
    assert create_desktop_shortcut is launcher_mod.create_desktop_shortcut
    assert launch_workbench is launcher_mod.launch_workbench

    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "0.5.2"
    assert pyproject["project"]["dependencies"] == ["mcp>=2.4.0,<3"]
    assert (
        pyproject["project"]["scripts"]["memdock-ui"]
        == "memdock.workbench.launcher:main"
    )


def test_create_desktop_shortcut_windows_prefers_pythonw_and_falls_back(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "my mem home"
    desktop = tmp_path / "desktop"
    scripts_dir = tmp_path / "venv with space" / "Scripts"
    scripts_dir.mkdir(parents=True)
    py_exe = scripts_dir / "python.exe"
    py_exe.write_bytes(b"")

    # Fallback to python.exe when pythonw.exe is absent.
    res_fallback = create_desktop_shortcut(
        mem_home,
        target_dir=desktop,
        platform_name="win32",
        python_exe=py_exe,
    )
    vbs_path = Path(res_fallback["path"])
    assert res_fallback["status"] == "created"
    assert res_fallback["uses_pythonw"] is False
    assert vbs_path.parent == desktop.resolve()
    assert vbs_path.suffix == ".vbs"
    content_fb = _read_no_bom(vbs_path)
    assert "' memdock-workbench-shortcut" in content_fb
    assert "WshShell.Run cmd, 0, False" in content_fb
    assert f'""{py_exe}""' in content_fb
    assert f'--memory-home ""{mem_home.resolve()}""' in content_fb
    assert "-m memdock.workbench.launcher" in content_fb

    # Prefer sibling pythonw.exe when present and overwrite own shortcut idempotently.
    pyw_exe = scripts_dir / "pythonw.exe"
    pyw_exe.write_bytes(b"")
    res_pyw = create_desktop_shortcut(
        mem_home,
        target_dir=desktop,
        platform_name="win32",
        python_exe=py_exe,
    )
    assert res_pyw["status"] == "updated"
    assert res_pyw["uses_pythonw"] is True
    assert Path(res_pyw["path"]) == vbs_path
    content_pyw = _read_no_bom(vbs_path)
    assert "' memdock-workbench-shortcut" in content_pyw
    assert f'""{pyw_exe}""' in content_pyw
    assert "WshShell.Run cmd, 0, False" in content_pyw


def test_create_desktop_shortcut_macos_and_linux(tmp_path: Path) -> None:
    mem_home = tmp_path / "mem home 100%"
    desktop = tmp_path / "desktop"
    py_exe = tmp_path / "bin with space" / "python3"
    py_exe.parent.mkdir(parents=True)
    py_exe.write_bytes(b"")

    res_mac = create_desktop_shortcut(
        mem_home,
        target_dir=desktop,
        platform_name="darwin",
        python_exe=py_exe,
    )
    mac_path = Path(res_mac["path"])
    assert res_mac["status"] == "created"
    assert mac_path.suffix == ".command"
    mac_text = _read_no_bom(mac_path)
    assert mac_text.startswith("#!/usr/bin/env bash\n")
    assert "# memdock-workbench-shortcut" in mac_text
    assert "-m memdock.workbench.launcher" in mac_text
    assert f"'{py_exe}'" in mac_text
    assert f"'{mem_home.resolve()}'" in mac_text
    if os.name != "nt":
        assert stat.S_IMODE(mac_path.stat().st_mode) & stat.S_IXUSR

    res_linux = create_desktop_shortcut(
        mem_home,
        target_dir=desktop,
        platform_name="linux",
        python_exe=py_exe,
    )
    linux_path = Path(res_linux["path"])
    assert res_linux["status"] == "created"
    assert linux_path.suffix == ".desktop"
    linux_text = _read_no_bom(linux_path)
    assert "# memdock-workbench-shortcut" in linux_text
    assert "[Desktop Entry]" in linux_text
    assert "Terminal=false" in linux_text
    assert "%%" in linux_text
    assert "-m memdock.workbench.launcher" in linux_text

    # Re-running updates idempotently.
    res_linux2 = create_desktop_shortcut(
        mem_home,
        target_dir=desktop,
        platform_name="linux",
        python_exe=py_exe,
    )
    assert res_linux2["status"] == "updated"


def test_create_desktop_shortcut_refuses_foreign_file_and_invalid_inputs(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mem"
    desktop = tmp_path / "desktop"
    desktop.mkdir()

    for platform_name, filename in (
        ("win32", "MemDock 工作台.vbs"),
        ("darwin", "MemDock 工作台.command"),
        ("linux", "memdock-workbench.desktop"),
    ):
        target = desktop / filename
        original = "foreign user script - do not overwrite\n"
        target.write_text(original, encoding="utf-8")
        with pytest.raises(MemDockError) as exc_info:
            create_desktop_shortcut(
                mem_home,
                target_dir=desktop,
                platform_name=platform_name,
            )
        assert exc_info.value.code == ErrorCode.GUARD_FAILED.value
        assert target.read_text(encoding="utf-8") == original

    # Non-UTF-8 binary foreign file must also trigger GUARD_FAILED without overwriting.
    bin_target = desktop / "MemDock 工作台.vbs"
    bin_bytes = b"\xff\xfe\x00\x01binary"
    bin_target.write_bytes(bin_bytes)
    with pytest.raises(MemDockError) as exc_info:
        create_desktop_shortcut(mem_home, target_dir=desktop, platform_name="win32")
    assert exc_info.value.code == ErrorCode.GUARD_FAILED.value
    assert bin_target.read_bytes() == bin_bytes

    # Directory at target path must trigger GUARD_FAILED.
    dir_desktop = tmp_path / "dir_desktop"
    (dir_desktop / "memdock-workbench.desktop").mkdir(parents=True)
    with pytest.raises(MemDockError) as exc_info:
        create_desktop_shortcut(
            mem_home, target_dir=dir_desktop, platform_name="linux"
        )
    assert exc_info.value.code == ErrorCode.GUARD_FAILED.value

    # Unsupported platform or newline in executable path must fail cleanly.
    with pytest.raises(MemDockError) as exc_info:
        create_desktop_shortcut(mem_home, target_dir=desktop, platform_name="plan9")
    assert exc_info.value.code == ErrorCode.INVALID_ARGUMENT.value

    with pytest.raises(MemDockError) as exc_info:
        create_desktop_shortcut(
            mem_home,
            target_dir=tmp_path / "clean_desktop",
            platform_name="linux",
            python_exe=Path("python\nevil"),
        )
    assert exc_info.value.code == ErrorCode.INVALID_ARGUMENT.value


def test_launcher_recovers_stale_state_cleans_up_on_shutdown_and_no_token_leak(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    mem_home = tmp_path / "mem"
    workspace = tmp_path / "in_repo_ws"
    workspace.mkdir()
    locks_dir = mem_home / "private" / "locks"
    locks_dir.mkdir(parents=True)
    state_path = locks_dir / "workbench.json"

    # Seed a stale dead-PID workbench.json.
    state_path.write_text(
        json.dumps(
            {
                "pid": 99999999,
                "port": 1,
                "token": "stale-dead-token",
                "started_at": "2026-01-01T00:00:00Z",
            }
        ),
        encoding="utf-8",
    )

    outcome: dict[str, Any] = {}
    errors: list[BaseException] = []

    def _run() -> None:
        try:
            outcome["result"] = launch_workbench(
                memory_home=mem_home,
                open_browser=False,
                auto_shutdown=False,
                emit_json=True,
            )
        except BaseException as exc:  # pragma: no cover - diagnostic capture
            errors.append(exc)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    try:
        state = _wait_for_state_file(state_path, exclude_token="stale-dead-token")
        assert state["pid"] == os.getpid()
        assert state["token"] != "stale-dead-token"
        assert len(state["token"]) >= 32
        if os.name != "nt":
            assert stat.S_IMODE(state_path.stat().st_mode) == 0o600

        ping = _ping(int(state["port"]), state["token"])
        assert ping == {"ok": True, "pid": os.getpid()}

        _shutdown_by_port(int(state["port"]), state["token"])
        thread.join(timeout=5.0)
        assert not thread.is_alive()
    finally:
        if thread.is_alive():
            try:
                cur = json.loads(state_path.read_text(encoding="utf-8"))
                _shutdown_by_port(int(cur["port"]), cur["token"])
            except Exception:
                pass
            thread.join(timeout=5.0)

    assert not errors
    assert not state_path.exists()
    assert list(workspace.iterdir()) == []

    res = outcome["result"]
    assert res["reused"] is False
    assert res["pid"] == os.getpid()
    assert res["port"] == state["port"]
    assert "token" not in res
    assert state["token"] not in json.dumps(res)

    captured = capsys.readouterr()
    assert state["token"] not in captured.out
    assert state["token"] not in captured.err
    emitted = json.loads(captured.out)
    assert emitted["status"] == "started"
    assert emitted["reused"] is False
    assert emitted["pid"] == os.getpid()
    assert emitted["port"] == state["port"]
    assert emitted["base_url"] == f"http://127.0.0.1:{state['port']}"
    assert "token" not in emitted
    _wait_for_no_workbench_threads()


def test_launcher_reuses_live_instance_and_recovers_corrupt_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    mem_home = tmp_path / "mem"
    locks_dir = mem_home / "private" / "locks"
    locks_dir.mkdir(parents=True)
    state_path = locks_dir / "workbench.json"
    opened_urls: list[str] = []
    monkeypatch.setattr(
        launcher_mod.webbrowser, "open", lambda url: opened_urls.append(url) or True
    )

    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        state_path.write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "port": server.port,
                    "token": server.token,
                    "started_at": "2026-12-27T00:00:00Z",
                }
            ),
            encoding="utf-8",
        )

        # Reuse with open_browser=True and emit_json=True must never leak token to stdout.
        reused = launch_workbench(
            memory_home=mem_home,
            open_browser=True,
            auto_shutdown=False,
            emit_json=True,
        )
        assert reused == {
            "status": "reused",
            "reused": True,
            "pid": os.getpid(),
            "port": server.port,
            "base_url": server.base_url,
        }
        assert opened_urls == [server.url]
        assert server.token not in json.dumps(reused)
        captured = capsys.readouterr()
        assert server.token not in captured.out
        assert server.token not in captured.err
        assert json.loads(captured.out) == reused

        # Corrupt state file must be replaced cleanly on next launch.
        state_path.write_text("{not valid json", encoding="utf-8")
        outcome: dict[str, Any] = {}

        def _start_fresh() -> None:
            outcome["result"] = launch_workbench(
                memory_home=mem_home,
                open_browser=False,
                auto_shutdown=False,
            )

        t = threading.Thread(target=_start_fresh, daemon=True)
        t.start()
        try:
            deadline = time.monotonic() + 5.0
            new_state: dict[str, Any] | None = None
            while time.monotonic() < deadline:
                try:
                    cand = json.loads(state_path.read_text(encoding="utf-8"))
                    if isinstance(cand, dict) and cand.get("token") != server.token:
                        new_state = cand
                        break
                except (OSError, json.JSONDecodeError):
                    pass
                time.sleep(0.02)
            assert new_state is not None
            assert int(new_state["port"]) != server.port
            assert _ping(int(new_state["port"]), new_state["token"])["ok"] is True
            _shutdown_by_port(int(new_state["port"]), new_state["token"])
            t.join(timeout=5.0)
            assert not t.is_alive()
        finally:
            if t.is_alive():
                t.join(timeout=5.0)

        assert not state_path.exists()
        assert outcome["result"]["reused"] is False
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_setup_shortcut_endpoint_uses_sandbox_dir_and_rejects_http_path_input(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mem"
    sandbox_desktop = tmp_path / "sandbox_desktop"
    evil_dir = tmp_path / "evil_dir"
    evil_dir.mkdir()

    server = WorkbenchServer(
        mem_home,
        auto_shutdown=False,
        shortcut_target_dir=sandbox_desktop,
    )
    server.start_in_background()
    try:
        # HTTP callers must NOT be allowed to pass arbitrary target_dir/path.
        st_bad, err_bad = _api_json(
            server,
            "POST",
            "/api/setup/shortcut",
            {"target_dir": str(evil_dir)},
        )
        assert st_bad == 400
        assert err_bad["error"]["code"] == ErrorCode.INVALID_ARGUMENT.value
        assert list(evil_dir.iterdir()) == []

        st_ok, payload = _api_json(server, "POST", "/api/setup/shortcut", {})
        assert st_ok == 200
        assert payload["ok"] is True
        assert payload["status"] == "created"
        shortcut_path = Path(payload["path"])
        assert shortcut_path.parent == sandbox_desktop.resolve()
        assert shortcut_path.is_file()
        assert "memdock-workbench-shortcut" in _read_no_bom(shortcut_path)

        # Second call updates idempotently.
        st_ok2, payload2 = _api_json(server, "POST", "/api/setup/shortcut", {})
        assert st_ok2 == 200
        assert payload2["status"] == "updated"
        assert Path(payload2["path"]) == shortcut_path
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


@pytest.mark.parametrize(
    "argv",
    [
        ["ui", "--help"],
        ["workbench", "--help"],
    ],
)
def test_memdock_ui_cli_help_exits_zero(
    argv: list[str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        cli.main(argv)
    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "--memory-home" in out
    assert "--no-browser" in out
    assert "--no-auto-shutdown" in out
    assert "--install-shortcut" in out
    assert "--shortcut-dir" in out
    assert "--json" in out


def test_launcher_main_help_and_install_shortcut_on_reuse(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        launcher_mod.main(["--help"])
    assert exc_info.value.code == 0
    assert "--memory-home" in capsys.readouterr().out

    mem_home = tmp_path / "mem"
    locks_dir = mem_home / "private" / "locks"
    locks_dir.mkdir(parents=True)
    shortcut_dir = tmp_path / "desktop"
    server = WorkbenchServer(mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        (locks_dir / "workbench.json").write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "port": server.port,
                    "token": server.token,
                    "started_at": "2026-12-27T00:00:00Z",
                }
            ),
            encoding="utf-8",
        )
        rc = launcher_mod.main(
            [
                "--memory-home",
                str(mem_home),
                "--no-browser",
                "--install-shortcut",
                "--shortcut-dir",
                str(shortcut_dir),
                "--json",
            ]
        )
        assert rc == 0
        out = capsys.readouterr().out
        assert server.token not in out
        data = json.loads(out)
        assert data["reused"] is True
        assert data["status"] == "reused"
        assert "token" not in data
        assert Path(data["shortcut"]["path"]).parent == shortcut_dir.resolve()
        assert Path(data["shortcut"]["path"]).is_file()
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_launcher_recovers_when_live_pid_token_does_not_match(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mem"
    locks_dir = mem_home / "private" / "locks"
    locks_dir.mkdir(parents=True)
    state_path = locks_dir / "workbench.json"

    # Running server with a wrong token stored in workbench.json must NOT be reused.
    other = WorkbenchServer(mem_home, auto_shutdown=False)
    other.start_in_background()
    try:
        state_path.write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "port": other.port,
                    "token": "wrong-stale-token",
                    "started_at": "2026-12-27T00:00:00Z",
                }
            ),
            encoding="utf-8",
        )
        outcome: dict[str, Any] = {}

        def _launch() -> None:
            outcome["result"] = launch_workbench(
                memory_home=mem_home,
                open_browser=False,
                auto_shutdown=False,
            )

        t = threading.Thread(target=_launch, daemon=True)
        t.start()
        try:
            deadline = time.monotonic() + 5.0
            fresh: dict[str, Any] | None = None
            while time.monotonic() < deadline:
                try:
                    cand = json.loads(state_path.read_text(encoding="utf-8"))
                    if (
                        isinstance(cand, dict)
                        and cand.get("token") != "wrong-stale-token"
                        and cand.get("port") != other.port
                    ):
                        fresh = cand
                        break
                except (OSError, json.JSONDecodeError):
                    pass
                time.sleep(0.02)
            assert fresh is not None
            assert _ping(int(fresh["port"]), fresh["token"])["ok"] is True
            _shutdown_by_port(int(fresh["port"]), fresh["token"])
            t.join(timeout=5.0)
            assert not t.is_alive()
        finally:
            if t.is_alive():
                t.join(timeout=5.0)
        assert not state_path.exists()
        assert outcome["result"]["reused"] is False
    finally:
        other.shutdown()
    _wait_for_no_workbench_threads()


def test_setup_shortcut_rejects_query_string_path(tmp_path: Path) -> None:
    mem_home = tmp_path / "mem"
    evil_dir = tmp_path / "evil_dir"
    evil_dir.mkdir()
    server = WorkbenchServer(
        mem_home,
        auto_shutdown=False,
        shortcut_target_dir=tmp_path / "sandbox_desktop",
    )
    server.start_in_background()
    try:
        st_bad, err_bad = _api_json(
            server,
            "POST",
            f"/api/setup/shortcut?target_dir={evil_dir.name}",
            {},
        )
        assert st_bad == 400
        assert err_bad["error"]["code"] == ErrorCode.INVALID_ARGUMENT.value
        assert list(evil_dir.iterdir()) == []
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def _eval_vbs_string_expr(expr: str) -> str:
    """Evaluate a restricted VBScript string concatenation (literals + ChrW)."""
    chars: list[str] = []
    idx = 0
    n = len(expr)
    while idx < n:
        while idx < n and expr[idx] in " \t":
            idx += 1
        if idx >= n:
            break
        if expr[idx] == '"':
            idx += 1
            while idx < n:
                if expr[idx] == '"':
                    if idx + 1 < n and expr[idx + 1] == '"':
                        chars.append('"')
                        idx += 2
                    else:
                        idx += 1
                        break
                else:
                    chars.append(expr[idx])
                    idx += 1
        elif expr.startswith("ChrW(", idx):
            end = expr.index(")", idx + 5)
            code_unit = int(expr[idx + 5 : end])
            chars.append(chr(code_unit))
            idx = end + 1
        else:
            raise AssertionError(f"Unexpected VBScript token at {idx}: {expr[idx:]!r}")
        while idx < n and expr[idx] in " \t":
            idx += 1
        if idx < n:
            assert expr[idx] == "&", f"Expected '&' at {idx}: {expr[idx:]!r}"
            idx += 1
    return "".join(chars).encode("utf-16-le", "surrogatepass").decode("utf-16-le")


def test_create_desktop_shortcut_windows_non_ascii_uses_pure_ascii_chrw(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "工作台资料_\U0001f4c2"
    desktop = tmp_path / "desktop"
    scripts_dir = tmp_path / "venv" / "Scripts"
    scripts_dir.mkdir(parents=True)
    py_exe = scripts_dir / "python.exe"
    py_exe.write_bytes(b"")

    res = create_desktop_shortcut(
        mem_home,
        target_dir=desktop,
        platform_name="win32",
        python_exe=py_exe,
    )
    vbs_text = _read_no_bom(Path(res["path"]))
    assert vbs_text.isascii(), "Windows .vbs without BOM must be pure ASCII"
    assert "' memdock-workbench-shortcut" in vbs_text
    for ch in "工作台资料":
        assert f"ChrW({ord(ch)})" in vbs_text
    # U+1F4C2 encodes to UTF-16 surrogate pair 0xD83D (55357), 0xDCC2 (56514).
    assert "ChrW(55357) & ChrW(56514)" in vbs_text

    cmd_lines = [line for line in vbs_text.splitlines() if line.startswith("cmd = ")]
    assert len(cmd_lines) == 1
    evaluated_cmd = _eval_vbs_string_expr(cmd_lines[0][len("cmd = ") :])
    assert evaluated_cmd == (
        f'"{py_exe}" -m memdock.workbench.launcher --memory-home "{mem_home.resolve()}"'
    )


def test_launcher_browser_open_failure_cleans_up_and_never_leaks_token(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    mem_home = tmp_path / "mem"
    locks_dir = mem_home / "private" / "locks"
    locks_dir.mkdir(parents=True)
    state_path = locks_dir / "workbench.json"

    def _boom_os(url: str) -> bool:
        raise OSError(f"browser failed for {url}")

    monkeypatch.setattr(launcher_mod.webbrowser, "open", _boom_os)

    # Fresh start with webbrowser.open raising OSError logs WARN without token and still tears down.
    outcome: dict[str, Any] = {}
    errors: list[BaseException] = []

    def _run_os_error() -> None:
        try:
            outcome["result"] = launch_workbench(
                memory_home=mem_home,
                open_browser=True,
                auto_shutdown=False,
            )
        except BaseException as exc:  # pragma: no cover - diagnostic capture
            errors.append(exc)

    t1 = threading.Thread(target=_run_os_error, daemon=True)
    t1.start()
    try:
        state = _wait_for_state_file(state_path)
        _shutdown_by_port(int(state["port"]), state["token"])
        t1.join(timeout=5.0)
        assert not t1.is_alive()
    finally:
        if t1.is_alive():
            t1.join(timeout=5.0)

    assert not errors
    assert not state_path.exists()
    assert outcome["result"]["status"] == "stopped"
    captured1 = capsys.readouterr()
    assert "[WARN]" in captured1.err
    assert state["token"] not in captured1.out
    assert state["token"] not in captured1.err

    # Unexpected exception from webbrowser.open must still shut down server & delete workbench.json.
    def _boom_unexpected(url: str) -> bool:
        raise RuntimeError(f"unexpected {url}")

    monkeypatch.setattr(launcher_mod.webbrowser, "open", _boom_unexpected)
    uncaught: list[BaseException] = []

    def _run_unexpected() -> None:
        try:
            launch_workbench(
                memory_home=mem_home,
                open_browser=True,
                auto_shutdown=False,
            )
        except BaseException as exc:
            uncaught.append(exc)

    t2 = threading.Thread(target=_run_unexpected, daemon=True)
    t2.start()
    t2.join(timeout=5.0)
    assert not t2.is_alive()
    assert len(uncaught) == 1 and isinstance(uncaught[0], RuntimeError)
    assert not state_path.exists()

    # Reuse path with webbrowser.open raising OSError must still return reused metadata cleanly.
    monkeypatch.setattr(launcher_mod.webbrowser, "open", _boom_os)
    live = WorkbenchServer(mem_home, auto_shutdown=False)
    live.start_in_background()
    try:
        state_path.write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "port": live.port,
                    "token": live.token,
                    "started_at": "2026-12-27T00:00:00Z",
                }
            ),
            encoding="utf-8",
        )
        reused = launch_workbench(
            memory_home=mem_home,
            open_browser=True,
            auto_shutdown=False,
        )
        assert reused["reused"] is True
        assert reused["status"] == "reused"
        assert "token" not in reused
        captured2 = capsys.readouterr()
        assert "[WARN]" in captured2.err
        assert live.token not in captured2.err
        assert live.token not in captured2.out
    finally:
        live.shutdown()
    _wait_for_no_workbench_threads()


def test_launcher_startup_error_inside_lock_avoids_self_deadlock(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mem_home = tmp_path / "mem"
    state_path = mem_home / "private" / "locks" / "workbench.json"

    def _fail_start(self: WorkbenchServer) -> None:
        raise OSError("simulated bind/start failure")

    monkeypatch.setattr(WorkbenchServer, "start_in_background", _fail_start)

    start = time.monotonic()
    with pytest.raises(OSError, match="simulated bind/start failure"):
        launch_workbench(
            memory_home=mem_home,
            open_browser=False,
            auto_shutdown=False,
        )
    elapsed = time.monotonic() - start
    # Without the outer-lock re-entrancy guard, _cleanup waits 2.0s for FileLock timeout.
    assert elapsed < 1.0, f"Startup error took {elapsed:.2f}s (possible FileLock self-deadlock)"
    assert not state_path.exists()
    _wait_for_no_workbench_threads()


def test_static_assets_packaged_utf8_no_bom_and_offline_csp() -> None:
    import importlib.resources
    import re

    static_root = importlib.resources.files("memdock.workbench.static")
    assets: dict[str, str] = {}
    for name in ("index.html", "styles.css", "app.js"):
        raw = static_root.joinpath(name).read_bytes()
        assert raw, f"Static asset {name} must not be empty"
        assert not raw.startswith(b"\xef\xbb\xbf"), f"Unexpected UTF-8 BOM in {name}"
        assets[name] = raw.decode("utf-8")

    forbidden_cdn_patterns = (
        "https://cdn.",
        "http://cdn.",
        "unpkg.com",
        "jsdelivr.net",
        "fonts.googleapis.com",
        "fonts.gstatic.com",
        "cdnjs.cloudflare.com",
        "@import url(http",
        "@import url(\"http",
        "@import url('http",
        "url(http://",
        "url(https://",
        "url(\"http://",
        "url(\"https://",
        "url('http://",
        "url('https://",
    )
    for name, text in assets.items():
        lowered = text.lower()
        for pat in forbidden_cdn_patterns:
            assert pat not in lowered, f"External CDN reference {pat!r} found in {name}"

    html = assets["index.html"]
    assert '<link rel="stylesheet" href="/static/styles.css">' in html
    assert '<script type="module" src="/static/app.js"></script>' in html
    assert "<style" not in html.lower(), "Inline <style> violates strict CSP"
    assert not re.search(r"\bon[a-z]+\s*=", html, re.IGNORECASE), (
        "Inline event handler attribute found in index.html"
    )
    assert not re.search(r"\bstyle\s*=", html, re.IGNORECASE), (
        "Inline style attribute found in index.html"
    )
    scripts = re.findall(
        r"<script\b([^>]*)>(.*?)</script>", html, flags=re.IGNORECASE | re.DOTALL
    )
    assert len(scripts) == 1, f"Expected exactly 1 external script tag, got {len(scripts)}"
    assert 'src="/static/app.js"' in scripts[0][0]
    assert scripts[0][1].strip() == "", "Inline script body violates strict CSP"

    js = assets["app.js"]
    assert not re.search(r"\beval\s*\(", js), "eval() violates strict CSP"
    assert "new Function" not in js, "new Function() violates strict CSP"
    assert not re.search(r'\sstyle\s*=\s*["\']', js, re.IGNORECASE), (
        "Inline style attribute template found in app.js"
    )
    assert not re.search(r'\son(?:click|change|input|submit|load|error)\s*=\s*["\']', js, re.IGNORECASE), (
        "Inline event handler attribute template found in app.js"
    )
    for required_token in (
        "sessionStorage",
        "memdock_token",
        "history.replaceState",
        "X-MemDock-Token",
        "pagehide",
        "keepalive",
        "/api/heartbeat",
        "/api/tab-close",
        "/api/shutdown",
        "/api/dashboard",
        "/api/ops/unlock",
        "/api/ops/unfreeze",
        "/api/ops/write-catalog",
        "/api/spaces/",
        "/api/people",
        "/api/digests",
        "/api/profile",
        "/api/settings",
        "/api/setup/office-default",
        "/api/setup/snippets",
        "/api/setup/shortcut",
        "/api/trash",
        "/api/trash/restore",
        "/api/backups",
        "/api/backups/restore",
        "VERSION_CONFLICT",
        "SECRET_DETECTED",
        "GUARD_FAILED",
        "missing_write_policy_bindings",
        "http:",
        "https:",
        "mailto:",
        "<private>",
        "private",
    ):
        assert required_token in js, f"Missing expected contract token {required_token!r} in app.js"


def test_static_routes_mime_csp_and_traversal_blocked(tmp_path: Path) -> None:
    expected_csp = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    )
    server = WorkbenchServer(tmp_path, auto_shutdown=False)
    server.start_in_background()
    try:
        for req_path, expected_mime in (
            ("/", "text/html; charset=utf-8"),
            ("/static/styles.css", "text/css; charset=utf-8"),
            ("/static/app.js", "text/javascript; charset=utf-8"),
        ):
            conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
            try:
                conn.request("GET", req_path)
                resp = conn.getresponse()
                body = resp.read()
                assert resp.status == 200, f"{req_path} returned {resp.status}"
                assert resp.headers.get("Content-Type") == expected_mime
                assert resp.headers.get("Content-Security-Policy") == expected_csp
                assert resp.headers.get("X-Content-Type-Options") == "nosniff"
                assert resp.headers.get("Cache-Control") == "no-store"
                assert body and not body.startswith(b"\xef\xbb\xbf")
                body.decode("utf-8")
            finally:
                conn.close()

        for bad_path in (
            "/static/../secret",
            "/static/%2e%2e/server.py",
            "/static/__init__.py",
            "/static/unknown.js",
        ):
            conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
            try:
                conn.request("GET", bad_path)
                resp = conn.getresponse()
                resp.read()
                assert resp.status in (400, 404), f"{bad_path} returned {resp.status}"
            finally:
                conn.close()
    finally:
        server.shutdown()
    _wait_for_no_workbench_threads()


def test_static_app_js_syntax_and_markdown_xss_guard() -> None:
    import importlib.resources
    import shutil
    import subprocess

    node_bin = shutil.which("node")
    if node_bin is None:
        pytest.skip("node executable not available")

    app_js_path = Path(
        str(importlib.resources.files("memdock.workbench.static").joinpath("app.js"))
    )
    app_js_bytes = app_js_path.read_bytes()
    proc = subprocess.run(
        [node_bin, "--input-type=module", "--check"],
        input=app_js_bytes,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", errors="replace")

    # Behavioral check of safe Markdown renderer against XSS, unsafe schemes,
    # wikilinks, and collapsed <private> blocks (including unclosed tags).
    module_url = app_js_path.resolve().as_uri()
    harness = f"""
import assert from "node:assert/strict";
import {{ renderSafeMarkdown }} from {module_url!r};

const sample = [
  "# Title <script>alert(1)</script>",
  "<img src=x onerror=alert(1)>",
  "[bad](javascript:alert(1)) [data](data:text/html,<script>1</script>)",
  "[ok](https://example.com) [mail](mailto:demo@example.com)",
  "See [[m_abcd1234]] and [[p_deadbeef|Alice]].",
  "<private>",
  "top secret <script>boom()</script> [evil](javascript:boom())",
  "</private>",
  "<private>unclosed secret",
].join("\\n");

const out = renderSafeMarkdown(sample);
assert.ok(!out.includes("<script>"), "raw <script> leaked");
assert.ok(!out.includes("<img "), "raw <img> leaked");
assert.ok(!out.includes("javascript:"), "javascript: href leaked");
assert.ok(!out.includes("data:text/html"), "data: href leaked");
assert.ok(out.includes("&lt;script&gt;alert(1)&lt;/script&gt;"));
assert.ok(out.includes('href="https://example.com/"'));
assert.ok(out.includes('rel="noopener noreferrer"'));
assert.ok(out.includes('href="mailto:demo@example.com"'));
assert.ok(out.includes('data-wikilink-kind="card" data-wikilink-id="m_abcd1234"'));
assert.ok(out.includes('data-wikilink-kind="person" data-wikilink-id="p_deadbeef"'));
assert.ok(out.includes('<details class="private-block">'));
assert.ok(!out.includes('<details class="private-block" open'));
assert.ok(out.includes("unclosed secret"));

// Regression: same-line reopen after </private> must stay collapsed
const reopenHtml = renderSafeMarkdown("</private> note <private>secret two</private>");
const reopenOutside = reopenHtml.replace(/<details class="private-block">[\\s\\S]*?<\\/details>/g, "");
assert.ok(reopenHtml.includes("secret two"));
assert.ok(!reopenOutside.includes("secret two"), "secret two leaked outside <details>: " + reopenHtml);
assert.ok(reopenOutside.includes("note"));

const adjacentHtml = renderSafeMarkdown("<private>secret one</private><private>secret two</private>");
const adjacentOutside = adjacentHtml.replace(/<details class="private-block">[\\s\\S]*?<\\/details>/g, "");
assert.ok(!adjacentOutside.includes("secret one") && !adjacentOutside.includes("secret two"), "adjacent private leaked: " + adjacentHtml);

// Regression: nested <private> tags must track depth
const nestedHtml = renderSafeMarkdown("<private>outer <private>inner</private> still secret</private> visible");
const nestedOutside = nestedHtml.replace(/<details class="private-block">[\\s\\S]*?<\\/details>/g, "");
assert.ok(nestedHtml.includes("still secret"));
assert.ok(!nestedOutside.includes("still secret"), "nested tail leaked outside <details>: " + nestedHtml);
assert.ok(!nestedOutside.includes("inner"), "nested inner leaked outside <details>: " + nestedHtml);
assert.ok(nestedOutside.includes("visible"));

// Regression: fenced code block containing </private> inside <private> must not close panel early
const fencedHtml = renderSafeMarkdown([
  "<private>",
  "```md",
  "</private>",
  "```",
  "after fence still secret",
  "</private>",
  "outside ok",
].join("\\n"));
const fencedOutside = fencedHtml.replace(/<details class="private-block">[\\s\\S]*?<\\/details>/g, "");
assert.ok(fencedHtml.includes("after fence still secret"));
assert.ok(!fencedOutside.includes("after fence still secret"), "fenced close leaked secret: " + fencedHtml);
assert.ok(fencedOutside.includes("outside ok"));
"""
    xss_proc = subprocess.run(
        [node_bin, "--input-type=module", "-e", harness],
        capture_output=True,
        check=False,
    )
    assert xss_proc.returncode == 0, xss_proc.stderr.decode("utf-8", errors="replace")

    app_js_text = app_js_bytes.decode("utf-8")
    assert "clearSearchTimers(" in app_js_text
    assert "searchSeq" in app_js_text
    assert "saveBtn.isConnected" in app_js_text
    assert "} finally {" in app_js_text


def test_uncached_people_links_preserved_and_corrupt_settings_recovery_ui() -> None:
    import importlib.resources
    import shutil
    import subprocess

    app_js_path = Path(
        str(importlib.resources.files("memdock.workbench.static").joinpath("app.js"))
    )
    app_js_text = app_js_path.read_text(encoding="utf-8")
    assert "Promise.allSettled(" in app_js_text
    assert "config_valid === false" in app_js_text
    assert "mergeSelectedPeople(" in app_js_text
    assert "uncachedPeopleIds" in app_js_text
    assert "data-card-person-uncached" in app_js_text

    node_bin = shutil.which("node")
    if node_bin is None:
        pytest.skip("node executable not available")

    module_url = app_js_path.resolve().as_uri()
    harness = f"""
import assert from "node:assert/strict";
import {{ mergeSelectedPeople }} from {module_url!r};

// Preserves unrendered IDs (>200 cache limit or uncached/deleted) when syncing DOM.
assert.deepEqual(
  mergeSelectedPeople(["p_cached1", "p_uncached1", "p_cached2"], ["p_cached1", "p_cached2"], ["p_cached1"]),
  ["p_uncached1", "p_cached1"]
);

// Allows explicit removal when an uncached ID IS rendered as a fallback checkbox and unchecked.
assert.deepEqual(
  mergeSelectedPeople(["p_cached1", "p_uncached1"], ["p_cached1", "p_uncached1"], ["p_cached1"]),
  ["p_cached1"]
);

// Keeps checked fallback IDs and deduplicates.
assert.deepEqual(
  mergeSelectedPeople(["p_cached1", "p_uncached1", "p_uncached1"], ["p_cached1", "p_uncached1"], ["p_cached1", "p_uncached1", "p_cached1"]),
  ["p_cached1", "p_uncached1"]
);

// Works when cache is completely empty (no checkboxes rendered at all).
assert.deepEqual(
  mergeSelectedPeople(["p_orphan1", "p_orphan2"], [], []),
  ["p_orphan1", "p_orphan2"]
);
"""
    proc = subprocess.run(
        [node_bin, "--input-type=module", "-e", harness],
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", errors="replace")

