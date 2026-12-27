"""Tests for MemDock V1.8 M1: WorkBuddy adapter, office-daily preset, and core safety."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

import pytest

from memdock.adapters import (
    _resolve_workbuddy_mcp_path,
    apply_attached_hub_adapter,
    apply_client_adapter,
    apply_standalone_hub_adapter,
    build_hub_snippet,
    default_server_name,
    inspect_binding_write_policy,
    verify_client_alignment,
)
from memdock.bind import build_hub_global_snippet
from memdock.cli import _detect_workspace_clients, _planned_client_files, main as cli_main
from memdock.config import (
    SpaceBinding,
    TIER1_CLIENTS,
    VALID_CLIENTS,
    canonical_path,
    load_config,
)
from memdock.errors import ErrorCode, MemDockError
from memdock.guards import run_external_guard
from memdock.presets import PRESETS, get_preset


def _toml_str(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def test_workbuddy_client_registry_and_tier1_clients() -> None:
    legacy_clients = {
        "antigravity",
        "codex",
        "claude-desktop",
        "claude-code",
        "cursor",
        "generic",
    }
    assert legacy_clients.issubset(VALID_CLIENTS)
    assert "workbuddy" in VALID_CLIENTS
    assert TIER1_CLIENTS == ("workbuddy", "antigravity", "codex")


def test_load_config_accepts_workbuddy_in_client_clients_and_hub_clients(
    tmp_path: Path,
) -> None:
    memory_home = tmp_path / "memory_home"
    memory_home.mkdir(parents=True)
    ws_single = tmp_path / "ws_workbuddy_single"
    ws_multi = tmp_path / "ws_workbuddy_multi"
    ws_single.mkdir()
    ws_multi.mkdir()

    (memory_home / "config.toml").write_text(
        (
            "read_only = true\n\n"
            "[[bindings]]\n"
            f"workspace = {_toml_str(str(ws_single))}\n"
            'space_id = "office_a"\n'
            'client = "workbuddy"\n\n'
            "[[bindings]]\n"
            f"workspace = {_toml_str(str(ws_multi))}\n"
            'space_id = "office_b"\n'
            'client = "workbuddy"\n'
            'clients = ["workbuddy", "codex"]\n'
            'hub_clients = ["workbuddy"]\n'
        ),
        encoding="utf-8",
        newline="\n",
    )

    cfg = load_config(memory_home)
    b_single = cfg.resolve_workspace(ws_single)
    assert b_single.workspace == canonical_path(ws_single)
    assert b_single.client == "workbuddy"
    assert b_single.clients == ("workbuddy",)

    b_multi = cfg.resolve_workspace(ws_multi)
    assert b_multi.workspace == canonical_path(ws_multi)
    assert b_multi.client == "workbuddy"
    assert b_multi.clients == ("workbuddy", "codex")
    assert b_multi.hub_clients == ("workbuddy",)


def test_office_daily_preset_definition() -> None:
    assert "office-daily" in PRESETS
    preset = get_preset("office-daily")
    assert preset.name == "office-daily"
    assert preset.allowed_extra_fields == (
        "topic",
        "owner",
        "review_due",
        "source",
    )
    assert preset.default_l0_guard is False

    en_text = preset.guidance("en").strip()
    zh_text = preset.guidance("zh").strip()
    assert en_text
    assert en_text.isascii()
    assert zh_text
    assert re.search(r"[\u4e00-\u9fff]", zh_text) is not None


def _make_binding(
    ws: Path,
    space_id: str,
    client: str,
    *,
    read_only: bool = True,
    hub_clients: tuple[str, ...] = (),
    guard_command: tuple[str, ...] | None = None,
) -> SpaceBinding:
    return SpaceBinding(
        workspace=canonical_path(ws),
        space_id=space_id,
        read_only=read_only,
        storage_mode="external",
        memory_subdir=None,
        preset="office-daily",
        client=client,
        clients=(client,),
        people_access="none",
        hub_clients=hub_clients,
        hub_allowed_spaces=None,
        hub_exclude_spaces=(),
        allowed_extra_fields=(),
        guard_command=guard_command,
        guard_timeout_seconds=10,
    )


def test_workbuddy_adapter_default_mcp_json_rules_and_exclude(tmp_path: Path) -> None:
    mem_home = tmp_path / "memory_home"
    ws = tmp_path / "wb_repo"
    (ws / ".git" / "info").mkdir(parents=True)
    (ws / ".mcp.json").write_text(
        json.dumps({"mcpServers": {"existing": {"command": "echo", "args": ["hi"]}}}),
        encoding="utf-8",
    )

    server_name = default_server_name("office", "workbuddy")
    assert server_name == "memdock-office"
    res = apply_client_adapter(
        client="workbuddy",
        workspace=ws,
        memory_home=mem_home,
        space_id="office",
        server_name=server_name,
        write_policy="ask_delete_only",
        read_only=False,
        storage_mode="external",
        memory_subdir=None,
        preset=get_preset("office-daily"),
        git_exclude=True,
    )
    assert res.client == "workbuddy"
    assert res.server_name == server_name
    assert res.git_exclude_updated is True
    assert res.snippet is None
    assert not (ws / ".codebuddy" / "mcp.json").exists()

    mcp_data = json.loads((ws / ".mcp.json").read_text(encoding="utf-8"))
    assert mcp_data["mcpServers"]["existing"] == {"command": "echo", "args": ["hi"]}
    srv = mcp_data["mcpServers"][server_name]
    assert srv["args"][:2] == ["-m", "memdock.server"]
    assert "--write-policy" in srv["args"]
    assert srv["env"] == {"PYTHONUTF8": "1"}

    rules_path = ws / ".codebuddy" / "rules" / "memdock.md"
    assert rules_path.is_file()
    rules_text = rules_path.read_text(encoding="utf-8")
    assert rules_text.startswith("---\n")
    assert "description:" in rules_text
    assert "alwaysApply: true" in rules_text
    assert "enabled: true" in rules_text
    assert server_name in rules_text

    exclude_lines = [
        line.strip()
        for line in (ws / ".git" / "info" / "exclude").read_text(encoding="utf-8").splitlines()
    ]
    assert ".mcp.json" in exclude_lines
    assert ".codebuddy/rules/memdock.md" in exclude_lines
    assert ".codebuddy/" not in exclude_lines
    assert ".codebuddy" not in exclude_lines

    binding = _make_binding(ws, "office", "workbuddy", read_only=False)
    assert (
        verify_client_alignment(
            binding=binding,
            memory_home=mem_home,
            server_name=server_name,
            client="workbuddy",
        )
        == []
    )

    rules_path.unlink()
    issues = verify_client_alignment(
        binding=binding,
        memory_home=mem_home,
        server_name=server_name,
        client="workbuddy",
    )
    assert "missing_rules_file" in issues


def test_workbuddy_nested_codebuddy_mcp_json_precedence_and_attached_hub(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "memory_home"
    ws = tmp_path / "wb_nested"
    (ws / ".git" / "info").mkdir(parents=True)
    nested_mcp = ws / ".codebuddy" / "mcp.json"
    nested_mcp.parent.mkdir(parents=True)
    nested_mcp.write_text(
        json.dumps({"mcpServers": {"keep_me": {"command": "node", "args": ["a.js"]}}}),
        encoding="utf-8",
    )

    resolved_path, resolved_rel = _resolve_workbuddy_mcp_path(ws)
    assert resolved_path == nested_mcp
    assert resolved_rel == ".codebuddy/mcp.json"

    server_name = default_server_name("proj-wb", "workbuddy")
    apply_client_adapter(
        client="workbuddy",
        workspace=ws,
        memory_home=mem_home,
        space_id="proj-wb",
        server_name=server_name,
        write_policy="ask_delete_only",
        read_only=False,
        storage_mode="external",
        memory_subdir=None,
        preset=get_preset("office-daily"),
        git_exclude=True,
    )
    assert not (ws / ".mcp.json").exists()
    data = json.loads(nested_mcp.read_text(encoding="utf-8"))
    assert "keep_me" in data["mcpServers"]
    assert server_name in data["mcpServers"]

    hub_res = apply_attached_hub_adapter(
        client="workbuddy",
        workspace=ws,
        memory_home=mem_home,
        space_id="proj-wb",
        allowed_spaces=["proj-wb"],
        git_exclude=True,
    )
    assert hub_res.server_name == "memdock-hub"
    assert not (ws / ".mcp.json").exists()
    assert not (ws / ".cursor").exists()
    data_after = json.loads(nested_mcp.read_text(encoding="utf-8"))
    assert "keep_me" in data_after["mcpServers"]
    assert server_name in data_after["mcpServers"]
    assert "--hub-read-only" in data_after["mcpServers"]["memdock-hub"]["args"]

    exclude_lines = [
        line.strip()
        for line in (ws / ".git" / "info" / "exclude").read_text(encoding="utf-8").splitlines()
    ]
    assert ".codebuddy/mcp.json" in exclude_lines
    assert ".codebuddy/rules/memdock.md" in exclude_lines
    assert ".codebuddy/" not in exclude_lines
    assert ".codebuddy" not in exclude_lines

    binding = _make_binding(
        ws, "proj-wb", "workbuddy", read_only=False, hub_clients=("workbuddy",)
    )
    assert (
        verify_client_alignment(
            binding=binding,
            memory_home=mem_home,
            server_name=server_name,
            client="workbuddy",
            attached_hub={
                "allowed_spaces": ["proj-wb"],
                "exclude_spaces": [],
                "hub_read_only": True,
            },
        )
        == []
    )
    assert inspect_binding_write_policy(binding, mem_home) == {
        "client": "workbuddy",
        "checked": True,
        "has_write_policy": True,
        "write_policy": "ask_delete_only",
        "config_rel_path": ".codebuddy/mcp.json",
    }

    # Root .mcp.json takes precedence when both files exist.
    root_mcp = ws / ".mcp.json"
    root_mcp.write_text('{"mcpServers": {}}', encoding="utf-8")
    p_both, rel_both = _resolve_workbuddy_mcp_path(ws)
    assert p_both == root_mcp
    assert rel_both == ".mcp.json"


def test_workbuddy_standalone_hub_and_global_snippet_no_home_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_home = tmp_path / "fake_home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    mem_home = tmp_path / "memory_home"
    ws = tmp_path / "wb_hub"
    (ws / ".git" / "info").mkdir(parents=True)

    res = apply_standalone_hub_adapter(
        client="workbuddy",
        workspace=ws,
        memory_home=mem_home,
        allowed_spaces=["*"],
        write_policy="ask_all",
        hub_read_only=False,
        git_exclude=True,
    )
    assert res.server_name == "memdock-hub"
    assert (ws / ".mcp.json").is_file()
    hub_rules = ws / ".codebuddy" / "rules" / "memdock-hub.md"
    assert hub_rules.is_file()
    hub_rules_text = hub_rules.read_text(encoding="utf-8")
    assert "alwaysApply: true" in hub_rules_text
    assert "enabled: true" in hub_rules_text
    assert "Dream Workflow" in hub_rules_text

    exclude_lines = [
        line.strip()
        for line in (ws / ".git" / "info" / "exclude").read_text(encoding="utf-8").splitlines()
    ]
    assert ".mcp.json" in exclude_lines
    assert ".codebuddy/rules/memdock-hub.md" in exclude_lines
    assert ".codebuddy/" not in exclude_lines

    snippet_text, fmt = build_hub_snippet(
        client="workbuddy",
        memory_home=mem_home,
        hub_read_only=True,
    )
    assert fmt == "json"
    parsed_snippet = json.loads(snippet_text)
    assert "--hub-read-only" in parsed_snippet["mcpServers"]["memdock-hub"]["args"]

    global_res = build_hub_global_snippet(
        mem_home,
        client="workbuddy",
        hub_read_only=True,
    )
    assert global_res["client"] == "workbuddy"
    assert global_res["snippet_format"] == "json"
    assert "memdock-hub" in json.loads(global_res["snippet"])["mcpServers"]
    assert not (fake_home / ".codebuddy").exists()


def test_detect_workspace_clients_workbuddy_disambiguation_and_planned_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws_dir_marker = tmp_path / "ws_codebuddy_dir"
    (ws_dir_marker / ".codebuddy").mkdir(parents=True)
    (ws_dir_marker / ".mcp.json").write_text("{}", encoding="utf-8")
    assert _detect_workspace_clients(ws_dir_marker) == ["workbuddy"]

    ws_md_marker = tmp_path / "ws_codebuddy_md"
    ws_md_marker.mkdir()
    (ws_md_marker / "CODEBUDDY.md").write_text("# guide\n", encoding="utf-8")
    (ws_md_marker / ".mcp.json").write_text("{}", encoding="utf-8")
    assert _detect_workspace_clients(ws_md_marker) == ["workbuddy"]

    ws_cc_only = tmp_path / "ws_cc_only"
    ws_cc_only.mkdir()
    (ws_cc_only / ".mcp.json").write_text("{}", encoding="utf-8")
    assert _detect_workspace_clients(ws_cc_only) == ["claude-code"]

    ws_both = tmp_path / "ws_both"
    (ws_both / ".codebuddy").mkdir(parents=True)
    (ws_both / "CLAUDE.md").write_text("# claude\n", encoding="utf-8")
    assert _detect_workspace_clients(ws_both) == ["workbuddy", "claude-code"]

    assert _planned_client_files("workbuddy", "office") == [
        ".mcp.json",
        ".codebuddy/rules/memdock.md",
    ]
    ws_nested = tmp_path / "ws_nested_plan"
    (ws_nested / ".codebuddy").mkdir(parents=True)
    (ws_nested / ".codebuddy" / "mcp.json").write_text("{}", encoding="utf-8")
    assert _planned_client_files("workbuddy", "office", workspace=ws_nested) == [
        ".codebuddy/mcp.json",
        ".codebuddy/rules/memdock.md",
    ]

    mem_home = tmp_path / "mh_cli"
    rc = cli_main(
        [
            "init",
            "--workspace",
            str(ws_nested),
            "--space-id",
            "office",
            "--memory-home",
            str(mem_home),
            "--dry-run",
            "--allow-ephemeral",
            "--json",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["clients"] == ["workbuddy"]
    assert ".codebuddy/mcp.json" in payload["planned_files"]
    assert ".codebuddy/rules/memdock.md" in payload["planned_files"]


@pytest.mark.parametrize("client", ["antigravity", "codex", "workbuddy", "claude-code", "cursor"])
def test_inspect_binding_write_policy_across_file_clients(
    tmp_path: Path, client: str
) -> None:
    mem_home = tmp_path / "memory_home"
    ws_ro = tmp_path / f"ws_{client}_ro"
    ws_rw = tmp_path / f"ws_{client}_rw"
    ws_ro.mkdir()
    ws_rw.mkdir()

    space_id = f"sp-{client}"
    apply_client_adapter(
        client=client,
        workspace=ws_ro,
        memory_home=mem_home,
        space_id=space_id,
        server_name=default_server_name(space_id, client),
        write_policy="ask_delete_only",
        read_only=True,
        storage_mode="external",
        memory_subdir=None,
        preset=get_preset("office-daily"),
        git_exclude=False,
    )
    info_ro = inspect_binding_write_policy(
        _make_binding(ws_ro, space_id, client, read_only=True),
        mem_home,
    )
    assert info_ro["client"] == client
    assert info_ro["checked"] is True
    assert info_ro["has_write_policy"] is False
    assert info_ro["write_policy"] is None
    assert info_ro["config_rel_path"] is not None

    apply_client_adapter(
        client=client,
        workspace=ws_rw,
        memory_home=mem_home,
        space_id=space_id,
        server_name=default_server_name(space_id, client),
        write_policy="ask_delete_only",
        read_only=False,
        storage_mode="external",
        memory_subdir=None,
        preset=get_preset("office-daily"),
        git_exclude=False,
    )
    info_rw = inspect_binding_write_policy(
        _make_binding(ws_rw, space_id, client, read_only=False),
        mem_home,
    )
    assert info_rw["client"] == client
    assert info_rw["checked"] is True
    assert info_rw["has_write_policy"] is True
    assert info_rw["write_policy"] == "ask_delete_only"
    assert info_rw["config_rel_path"] == info_ro["config_rel_path"]


def test_inspect_binding_write_policy_non_file_and_missing_clients(tmp_path: Path) -> None:
    mem_home = tmp_path / "memory_home"
    ws = tmp_path / "ws_plain"
    ws.mkdir()

    for client in ("generic", "claude-desktop"):
        info = inspect_binding_write_policy(
            _make_binding(ws, "office", client),
            mem_home,
        )
        assert info == {
            "client": client,
            "checked": False,
            "has_write_policy": None,
            "write_policy": None,
            "config_rel_path": None,
        }

    missing_info = inspect_binding_write_policy(
        _make_binding(ws, "office", "workbuddy"),
        mem_home,
    )
    assert missing_info == {
        "client": "workbuddy",
        "checked": False,
        "has_write_policy": None,
        "write_policy": None,
        "config_rel_path": ".mcp.json",
    }


def test_external_guard_diagnostics_redacted_and_isolated_from_mcp(
    tmp_path: Path,
) -> None:
    default_err = MemDockError(ErrorCode.INVALID_ARGUMENT, "bad input")
    assert default_err.local_diagnostics is None
    assert default_err.to_dict() == {
        "error": {"code": "INVALID_ARGUMENT", "message": "bad input"}
    }

    explicit_err = MemDockError(
        ErrorCode.GUARD_FAILED,
        "safe message",
        local_diagnostics="local detail",
    )
    assert explicit_err.local_diagnostics == "local detail"
    assert explicit_err.to_dict() == {
        "error": {"code": "GUARD_FAILED", "message": "safe message"}
    }

    ws = tmp_path / "ws_guard"
    space_root = tmp_path / "space_guard"
    (space_root / "L0_Active").mkdir(parents=True)
    ws.mkdir()
    card_path = space_root / "L0_Active" / "m_001.md"
    card_path.write_text("# card\n", encoding="utf-8")

    fake_token = "ghp_" + "A1" * 18
    guard_script = tmp_path / "guard_diag.py"
    guard_script.write_text(
        (
            "import sys\n"
            "sys.stderr.reconfigure(encoding='utf-8')\n"
            "token = 'ghp_' + 'A1' * 18\n"
            "sys.stderr.write('\\n')\n"
            "sys.stderr.write(f'[ERROR] 待办事项超出上限，包含令牌 {token}\\n')\n"
            "sys.stderr.write('[ERROR] 第二行诊断信息\\n')\n"
            "sys.stderr.write('[ERROR] 第三行诊断信息\\n')\n"
            "sys.stderr.write('[ERROR] 第四行不应保留\\n')\n"
            "sys.exit(2)\n"
        ),
        encoding="utf-8",
        newline="\n",
    )

    binding = _make_binding(
        ws,
        "office",
        "workbuddy",
        read_only=False,
        guard_command=(sys.executable, str(guard_script)),
    )
    with pytest.raises(MemDockError) as exc_info:
        run_external_guard(binding, space_root, card_path, "update")

    exc = exc_info.value
    assert exc.code == ErrorCode.GUARD_FAILED.value
    assert exc.message == "External guard rejected the update operation (exit code 2)."
    assert "待办事项超出上限" not in exc.message
    assert fake_token not in exc.message
    assert exc.to_dict() == {
        "error": {
            "code": "GUARD_FAILED",
            "message": "External guard rejected the update operation (exit code 2).",
        }
    }
    assert "local_diagnostics" not in exc.to_dict()["error"]

    assert exc.local_diagnostics is not None
    assert "待办事项超出上限" in exc.local_diagnostics
    assert "[REDACTED_SECRET]" in exc.local_diagnostics
    assert fake_token not in exc.local_diagnostics
    assert "第四行不应保留" not in exc.local_diagnostics
    assert len(exc.local_diagnostics.splitlines()) == 3
    assert len(exc.local_diagnostics) <= 300

    # Long stderr exceeding 300 chars is truncated cleanly to <= 300 chars.
    long_script = tmp_path / "guard_long.py"
    long_script.write_text(
        (
            "import sys\n"
            "sys.stderr.reconfigure(encoding='utf-8')\n"
            "sys.stderr.write('[ERROR] ' + '详' * 400 + '\\n')\n"
            "sys.exit(4)\n"
        ),
        encoding="utf-8",
        newline="\n",
    )
    long_binding = _make_binding(
        ws,
        "office",
        "workbuddy",
        read_only=False,
        guard_command=(sys.executable, str(long_script)),
    )
    with pytest.raises(MemDockError) as long_exc:
        run_external_guard(long_binding, space_root, card_path, "create")
    assert long_exc.value.local_diagnostics is not None
    assert len(long_exc.value.local_diagnostics) <= 300


def test_external_guard_empty_stderr_sets_local_diagnostics_none(
    tmp_path: Path,
) -> None:
    ws = tmp_path / "ws_guard_empty"
    space_root = tmp_path / "space_guard_empty"
    (space_root / "L0_Active").mkdir(parents=True)
    ws.mkdir()
    card_path = space_root / "L0_Active" / "m_001.md"
    card_path.write_text("# card\n", encoding="utf-8")

    empty_script = tmp_path / "guard_empty.py"
    empty_script.write_text(
        "import sys\nsys.stderr.write('   \\n\\t\\n')\nsys.exit(1)\n",
        encoding="utf-8",
        newline="\n",
    )
    binding = _make_binding(
        ws,
        "office",
        "workbuddy",
        read_only=False,
        guard_command=(sys.executable, str(empty_script)),
    )
    with pytest.raises(MemDockError) as exc_info:
        run_external_guard(binding, space_root, card_path, "delete")

    exc = exc_info.value
    assert exc.code == ErrorCode.GUARD_FAILED.value
    assert exc.message == "External guard rejected the delete operation (exit code 1)."
    assert exc.local_diagnostics is None
