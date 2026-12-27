"""Single-instance launcher, cross-platform desktop shortcuts, and `memdock ui` entrypoint."""

from __future__ import annotations

import argparse
from contextlib import suppress
from datetime import datetime, timezone
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import sys
import threading
from typing import Any
import webbrowser

from memdock.adapters import resolve_python_executable
from memdock.config import canonical_path, resolve_memory_home
from memdock.errors import ErrorCode, MemDockError
from memdock.workbench.server import WorkbenchServer
from memdock.writer import FileLock, _atomic_write_bytes, _is_pid_alive

SHORTCUT_MARKER = "memdock-workbench-shortcut"
_STATE_FILENAME = "workbench.json"
_LOCK_FILENAME = "workbench.lock"
_SHORTCUT_FILENAMES: dict[str, str] = {
    "win32": "MemDock 工作台.vbs",
    "darwin": "MemDock 工作台.command",
    "linux": "memdock-workbench.desktop",
}
_XDG_DESKTOP_RE = re.compile(r'^\s*XDG_DESKTOP_DIR\s*=\s*"([^"]+)"\s*$')


def _utc_iso_now() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _log(level: str, message: str) -> None:
    stream = sys.stderr
    if stream is None:
        return
    line = f"[{level}] {message}\n"
    buf = getattr(stream, "buffer", None)
    if buf is not None:
        buf.write(line.encode("utf-8", errors="replace"))
        buf.flush()
    else:
        stream.write(line)
        stream.flush()


def _emit_json(payload: dict[str, Any]) -> None:
    stream = sys.stdout
    if stream is None:
        return
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    buf = getattr(stream, "buffer", None)
    if buf is not None:
        buf.write(text.encode("utf-8"))
        buf.flush()
    else:
        stream.write(text)
        stream.flush()


def _emit_text(text: str) -> None:
    stream = sys.stdout
    if stream is None:
        return
    buf = getattr(stream, "buffer", None)
    if buf is not None:
        buf.write(text.encode("utf-8"))
        buf.flush()
    else:
        stream.write(text)
        stream.flush()


def _normalize_platform(platform_name: str | None) -> str:
    raw = (sys.platform if platform_name is None else platform_name).strip().lower()
    if raw in {"win32", "windows"}:
        return "win32"
    if raw == "darwin":
        return "darwin"
    if raw.startswith("linux"):
        return "linux"
    raise MemDockError(
        ErrorCode.INVALID_ARGUMENT,
        f"Unsupported platform for desktop shortcut: {raw!r}.",
    )


def _validate_command_value(value: str, label: str) -> str:
    if not value or any(ch in value for ch in ("\r", "\n", "\x00")):
        raise MemDockError(
            ErrorCode.INVALID_ARGUMENT,
            f"Invalid {label} for desktop shortcut.",
        )
    return value


def _resolve_desktop_dir(norm_platform: str) -> Path:
    if norm_platform == "win32":
        with suppress(ImportError, OSError):
            import winreg  # type: ignore[import-not-found]

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                raw_val, _ = winreg.QueryValueEx(key, "Desktop")
            if isinstance(raw_val, str) and raw_val.strip():
                candidate = Path(os.path.expandvars(raw_val.strip()))
                if candidate.is_dir():
                    return canonical_path(candidate)
        userprofile = os.environ.get("USERPROFILE", "").strip()
        if userprofile:
            candidate = Path(userprofile) / "Desktop"
            if candidate.is_dir():
                return canonical_path(candidate)
        return Path.home() / "Desktop"

    if norm_platform == "darwin":
        return Path.home() / "Desktop"

    xdg_env = os.environ.get("XDG_DESKTOP_DIR", "").strip()
    if xdg_env:
        candidate = Path(os.path.expanduser(xdg_env))
        if candidate.is_absolute():
            return candidate
    config_home = os.environ.get("XDG_CONFIG_HOME", "").strip()
    user_dirs = (
        Path(config_home) / "user-dirs.dirs"
        if config_home
        else Path.home() / ".config" / "user-dirs.dirs"
    )
    if user_dirs.is_file():
        with suppress(OSError, UnicodeDecodeError):
            for line in user_dirs.read_text(encoding="utf-8").splitlines():
                match = _XDG_DESKTOP_RE.match(line)
                if match is not None:
                    raw_dir = match.group(1).replace("$HOME", str(Path.home()))
                    candidate = Path(raw_dir)
                    if candidate.is_absolute():
                        return candidate
    return Path.home() / "Desktop"


def _resolve_shortcut_python(
    python_exe: Path | None,
    norm_platform: str,
) -> tuple[Path, bool]:
    raw_exe = python_exe if python_exe is not None else resolve_python_executable()
    # Keep abspath without realpath so virtualenvs preserve pyvenv.cfg discovery.
    exe = Path(os.path.abspath(os.fspath(raw_exe)))
    if norm_platform == "win32":
        if exe.name.lower() == "pythonw.exe":
            return exe, True
        pyw_candidate = exe.parent / "pythonw.exe"
        if pyw_candidate.is_file():
            return pyw_candidate, True
    return exe, False


def _desktop_quote_arg(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("`", "\\`")
        .replace("$", "\\$")
        .replace("%", "%%")
    )
    return f'"{escaped}"'


def _vbs_string_expr(raw_cmd: str) -> str:
    """Encode a command line as a pure-ASCII VBScript string expression.

    Pure-ASCII strings stay a single quoted literal; non-ASCII code points are
    emitted as UTF-16LE ChrW(<unit>) concatenations so wscript.exe decodes them
    identically regardless of the system ANSI code page (no BOM required).
    """
    if raw_cmd.isascii():
        return '"' + raw_cmd.replace('"', '""') + '"'

    parts: list[str] = []
    ascii_buf: list[str] = []

    def _flush_ascii() -> None:
        if ascii_buf:
            chunk = "".join(ascii_buf).replace('"', '""')
            parts.append(f'"{chunk}"')
            ascii_buf.clear()

    for ch in raw_cmd:
        if ord(ch) < 128:
            ascii_buf.append(ch)
            continue
        _flush_ascii()
        utf16 = ch.encode("utf-16-le")
        for idx in range(0, len(utf16), 2):
            code_unit = int.from_bytes(utf16[idx : idx + 2], "little")
            parts.append(f"ChrW({code_unit})")
    _flush_ascii()
    return " & ".join(parts)


def _render_windows_vbs(exe_str: str, mem_home_str: str) -> str:
    raw_cmd = (
        f'"{exe_str}" -m memdock.workbench.launcher '
        f'--memory-home "{mem_home_str}"'
    )
    vbs_expr = _vbs_string_expr(raw_cmd)
    lines = [
        f"' {SHORTCUT_MARKER}",
        "' MemDock local Web Workbench launcher (no console window)",
        "Option Explicit",
        "Dim WshShell, cmd",
        'Set WshShell = CreateObject("WScript.Shell")',
        f"cmd = {vbs_expr}",
        "WshShell.Run cmd, 0, False",
    ]
    return "\r\n".join(lines) + "\r\n"


def _render_macos_command(exe_str: str, mem_home_str: str) -> str:
    q_exe = shlex.quote(exe_str)
    q_home = shlex.quote(mem_home_str)
    return (
        "#!/usr/bin/env bash\n"
        f"# {SHORTCUT_MARKER}\n"
        "set -euo pipefail\n"
        f"exec {q_exe} -m memdock.workbench.launcher --memory-home {q_home}\n"
    )


def _render_linux_desktop(exe_str: str, mem_home_str: str) -> str:
    q_exe = _desktop_quote_arg(exe_str)
    q_home = _desktop_quote_arg(mem_home_str)
    return (
        f"# {SHORTCUT_MARKER}\n"
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=MemDock 工作台\n"
        "Comment=Open MemDock local Web Workbench\n"
        f"Exec={q_exe} -m memdock.workbench.launcher --memory-home {q_home}\n"
        "Terminal=false\n"
        "Categories=Utility;Office;\n"
    )


def create_desktop_shortcut(
    memory_home: Path,
    *,
    target_dir: Path | None = None,
    platform_name: str | None = None,
    python_exe: Path | None = None,
) -> dict[str, Any]:
    """Create or idempotently update a platform desktop shortcut for MemDock Workbench."""
    norm_platform = _normalize_platform(platform_name)
    mem_home = canonical_path(memory_home)
    mem_home_str = _validate_command_value(os.fspath(mem_home), "memory_home")

    exe_path, uses_pythonw = _resolve_shortcut_python(python_exe, norm_platform)
    exe_str = _validate_command_value(os.fspath(exe_path), "python_exe")

    resolved_dir = (
        canonical_path(target_dir)
        if target_dir is not None
        else _resolve_desktop_dir(norm_platform)
    )
    shortcut_path = resolved_dir / _SHORTCUT_FILENAMES[norm_platform]

    if shortcut_path.is_symlink() or (
        shortcut_path.exists() and not shortcut_path.is_file()
    ):
        raise MemDockError(
            ErrorCode.GUARD_FAILED,
            f"Refusing to overwrite non-regular entry at {shortcut_path.name}.",
        )

    existed = shortcut_path.is_file()
    if existed:
        try:
            existing_bytes = shortcut_path.read_bytes()
        except OSError as exc:
            raise MemDockError(
                ErrorCode.GUARD_FAILED,
                f"Unable to inspect existing file {shortcut_path.name}: {exc}",
            ) from exc
        if SHORTCUT_MARKER.encode("utf-8") not in existing_bytes:
            raise MemDockError(
                ErrorCode.GUARD_FAILED,
                f"Refusing to overwrite existing non-MemDock file '{shortcut_path.name}'. "
                "Remove or rename it first.",
            )

    if norm_platform == "win32":
        content = _render_windows_vbs(exe_str, mem_home_str)
    elif norm_platform == "darwin":
        content = _render_macos_command(exe_str, mem_home_str)
    else:
        content = _render_linux_desktop(exe_str, mem_home_str)

    resolved_dir.mkdir(parents=True, exist_ok=True)
    _atomic_write_bytes(shortcut_path, content.encode("utf-8"))
    if os.name != "nt":
        with suppress(OSError):
            os.chmod(shortcut_path, 0o755)

    return {
        "ok": True,
        "status": "updated" if existed else "created",
        "platform": norm_platform,
        "path": str(shortcut_path),
        "filename": shortcut_path.name,
        "uses_pythonw": uses_pythonw,
    }


def _state_dir(memory_home: Path) -> Path:
    return canonical_path(memory_home) / "private" / "locks"


def _write_state_file(state_path: Path, payload: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if os.name == "nt":
        _atomic_write_bytes(state_path, data)
        return

    # On POSIX, create the temp file with 0o600 before replace to avoid any readable window.
    tmp_path = state_path.parent / f".memdock_tmp_{secrets.token_hex(8)}.json"
    fd = os.open(
        os.fspath(tmp_path),
        os.O_CREAT | os.O_EXCL | os.O_WRONLY,
        0o600,
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, state_path)
    except Exception:
        with suppress(OSError):
            tmp_path.unlink(missing_ok=True)
        raise


def _read_state_file(state_path: Path) -> dict[str, Any] | None:
    if state_path.is_symlink() or not state_path.is_file():
        return None
    try:
        raw = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(raw, dict):
        return None
    pid = raw.get("pid")
    port = raw.get("port")
    token = raw.get("token")
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return None
    if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
        return None
    if not isinstance(token, str) or not token.strip():
        return None
    return {"pid": pid, "port": port, "token": token}


def _ping_instance(
    port: int,
    token: str,
    *,
    expected_pid: int,
    timeout: float = 1.5,
) -> bool:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.putrequest("GET", "/api/ping", skip_host=True)
        conn.putheader("Host", f"127.0.0.1:{port}")
        conn.putheader("X-MemDock-Token", token)
        conn.endheaders()
        resp = conn.getresponse()
        if resp.status != 200:
            resp.read()
            return False
        data = json.loads(resp.read().decode("utf-8"))
        return (
            isinstance(data, dict)
            and data.get("ok") is True
            and data.get("pid") == expected_pid
        )
    except (OSError, http.client.HTTPException, UnicodeDecodeError, json.JSONDecodeError):
        return False
    finally:
        conn.close()


def _unlink_state_if_owned(
    state_path: Path,
    *,
    expected_pid: int,
    expected_token: str,
) -> None:
    current = _read_state_file(state_path)
    if current is None:
        return
    if current["pid"] == expected_pid and current["token"] == expected_token:
        with suppress(OSError):
            state_path.unlink(missing_ok=True)


def _remove_state_if_owned(
    state_path: Path,
    lock_path: Path,
    *,
    expected_pid: int,
    expected_token: str,
) -> None:
    try:
        with FileLock(lock_path, timeout_seconds=2.0):
            _unlink_state_if_owned(
                state_path,
                expected_pid=expected_pid,
                expected_token=expected_token,
            )
    except MemDockError:
        # Ownership check (pid + token) prevents removing a newer instance's state.
        _unlink_state_if_owned(
            state_path,
            expected_pid=expected_pid,
            expected_token=expected_token,
        )


def _safe_open_browser(url: str) -> None:
    try:
        webbrowser.open(url)
    except (webbrowser.Error, OSError) as exc:
        _log("WARN", f"Could not open browser automatically ({type(exc).__name__}).")


def launch_workbench(
    *,
    memory_home: Path | None = None,
    open_browser: bool = True,
    auto_shutdown: bool = True,
    install_shortcut: bool = False,
    shortcut_dir: Path | None = None,
    emit_json: bool = False,
    idle_timeout_seconds: float = 60.0,
) -> dict[str, Any]:
    """Ensure a single local Workbench instance is running and wait until shutdown."""
    mem_home = canonical_path(resolve_memory_home(memory_home))
    shortcut_result: dict[str, Any] | None = None
    if install_shortcut:
        shortcut_result = create_desktop_shortcut(mem_home, target_dir=shortcut_dir)

    locks_dir = _state_dir(mem_home)
    locks_dir.mkdir(parents=True, exist_ok=True)
    lock_path = locks_dir / _LOCK_FILENAME
    state_path = locks_dir / _STATE_FILENAME

    reused_info: dict[str, Any] | None = None
    reused_launch_url: str | None = None
    server: WorkbenchServer | None = None
    current_pid = os.getpid()

    lock_owner_tid: int | None = None
    with FileLock(lock_path):
        lock_owner_tid = threading.get_ident()
        try:
            existing = _read_state_file(state_path)
            if existing is not None:
                alive = _is_pid_alive(existing["pid"])
                if alive is not False and _ping_instance(
                    existing["port"],
                    existing["token"],
                    expected_pid=existing["pid"],
                ):
                    base_url = f"http://127.0.0.1:{existing['port']}"
                    reused_launch_url = f"{base_url}/#token={existing['token']}"
                    reused_info = {
                        "status": "reused",
                        "reused": True,
                        "pid": existing["pid"],
                        "port": existing["port"],
                        "base_url": base_url,
                    }
                else:
                    with suppress(OSError):
                        state_path.unlink(missing_ok=True)
            elif state_path.exists() or state_path.is_symlink():
                with suppress(OSError):
                    state_path.unlink(missing_ok=True)

            if reused_info is None:
                token_holder: list[str] = []

                def _cleanup() -> None:
                    if not token_holder:
                        return
                    if lock_owner_tid == threading.get_ident():
                        _unlink_state_if_owned(
                            state_path,
                            expected_pid=current_pid,
                            expected_token=token_holder[0],
                        )
                    else:
                        _remove_state_if_owned(
                            state_path,
                            lock_path,
                            expected_pid=current_pid,
                            expected_token=token_holder[0],
                        )

                server = WorkbenchServer(
                    mem_home,
                    auto_shutdown=auto_shutdown,
                    idle_timeout_seconds=idle_timeout_seconds,
                    shortcut_target_dir=shortcut_dir,
                    on_shutdown=_cleanup,
                )
                token_holder.append(server.token)
                try:
                    _write_state_file(
                        state_path,
                        {
                            "pid": current_pid,
                            "port": server.port,
                            "token": server.token,
                            "started_at": _utc_iso_now(),
                        },
                    )
                    server.start_in_background()
                except Exception:
                    server.shutdown()
                    _unlink_state_if_owned(
                        state_path,
                        expected_pid=current_pid,
                        expected_token=server.token,
                    )
                    raise
        finally:
            lock_owner_tid = None

    if reused_info is not None:
        if shortcut_result is not None:
            reused_info["shortcut"] = shortcut_result
        if emit_json:
            _emit_json(reused_info)
        if open_browser and reused_launch_url is not None:
            _safe_open_browser(reused_launch_url)
        return reused_info

    assert server is not None
    started_payload: dict[str, Any] = {
        "status": "started",
        "reused": False,
        "pid": current_pid,
        "port": server.port,
        "base_url": server.base_url,
    }
    if shortcut_result is not None:
        started_payload["shortcut"] = shortcut_result

    try:
        if emit_json:
            _emit_json(started_payload)
        else:
            _log(
                "INFO",
                f"MemDock Workbench ready at {server.base_url} (pid={current_pid}).",
            )

        if open_browser:
            _safe_open_browser(server.url)

        while not server.wait(timeout=0.5):
            pass
    except KeyboardInterrupt:
        server.shutdown()
    finally:
        server.shutdown()
        _remove_state_if_owned(
            state_path,
            lock_path,
            expected_pid=current_pid,
            expected_token=server.token,
        )

    stopped_payload: dict[str, Any] = {
        "status": "stopped",
        "reused": False,
        "pid": current_pid,
        "port": server.port,
        "base_url": server.base_url,
    }
    if shortcut_result is not None:
        stopped_payload["shortcut"] = shortcut_result
    return stopped_payload


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="memdock ui",
        description="Launch the on-demand MemDock local Web Workbench.",
    )
    parser.add_argument(
        "--memory-home",
        type=Path,
        default=None,
        help="Memory Hub home directory (defaults via MEMDOCK_HOME / MEMORY_HOME / ~/.memdock).",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Start or reuse the workbench server without opening a browser tab.",
    )
    parser.add_argument(
        "--no-auto-shutdown",
        action="store_true",
        help="Disable automatic idle and tab-close shutdown.",
    )
    parser.add_argument(
        "--install-shortcut",
        action="store_true",
        help="Create or update a desktop shortcut for launching MemDock Workbench.",
    )
    parser.add_argument(
        "--shortcut-dir",
        type=Path,
        default=None,
        help="Override target directory for generated desktop shortcuts.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit safe launch metadata as JSON (never includes the session token).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `memdock-ui` and `memdock ui`."""
    parser = _build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    try:
        result = launch_workbench(
            memory_home=args.memory_home,
            open_browser=not args.no_browser,
            auto_shutdown=not args.no_auto_shutdown,
            install_shortcut=bool(args.install_shortcut),
            shortcut_dir=args.shortcut_dir,
            emit_json=bool(args.json),
        )
    except MemDockError as exc:
        _log("ERROR", f"{exc.code}: {exc.message}")
        return 1
    except OSError as exc:
        _log("ERROR", f"OS error ({type(exc).__name__}): {exc}")
        return 1

    if not args.json:
        if result.get("reused"):
            _emit_text(f"REUSED: {result['base_url']} (pid={result['pid']})\n")
        if isinstance(result.get("shortcut"), dict):
            _emit_text(f"SHORTCUT: {result['shortcut']['path']}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
