"""Tests for MemDock V1.8 M1: WorkBuddy adapter, office-daily preset, and core safety."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import tomllib

import pytest

from memdock import admin as admin_mod
from memdock import bind as bind_mod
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
from memdock.admin import restore_backup, restore_trash
from memdock.bind import (
    attach_hub_to_workspace,
    bind_curation_workspace,
    bind_hub_workspace,
    bind_workspace,
    build_client_global_snippets,
    build_hub_global_snippet,
    ensure_default_office_space,
    inspect_missing_write_policy_bindings,
    update_config_settings,
)
from memdock.cli import _detect_workspace_clients, _planned_client_files, main as cli_main
from memdock.config import (
    DigestConfig,
    HubConfig,
    PeopleConfig,
    ProfileConfig,
    SpaceBinding,
    TIER1_CLIENTS,
    VALID_CLIENTS,
    canonical_path,
    load_config,
)
from memdock.digest import DigestStore
from memdock.errors import ErrorCode, MemDockError
from memdock.guards import run_external_guard
from memdock.index import ScanIndexBackend
from memdock.people import PeopleStore
from memdock.presets import PRESETS, get_preset
from memdock.writer import FileLock, MemoryWriter, write_frozen_sentinel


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


def _make_all_read_only_hub_config(
    tmp_path: Path,
    *,
    people_access: str = "none",
    guard_command: tuple[str, ...] | None = None,
) -> HubConfig:
    mem_home = canonical_path(tmp_path / "memory_home")
    ws = canonical_path(tmp_path / "ws_office")
    (mem_home / "spaces" / "office" / "L0_Active").mkdir(parents=True, exist_ok=True)
    (mem_home / "spaces" / "office" / "L0_Closed").mkdir(parents=True, exist_ok=True)
    (mem_home / "spaces" / "office" / "L1").mkdir(parents=True, exist_ok=True)
    (mem_home / "spaces" / "office" / "L2").mkdir(parents=True, exist_ok=True)
    ws.mkdir(parents=True, exist_ok=True)
    binding = SpaceBinding(
        workspace=ws,
        space_id="office",
        read_only=True,
        storage_mode="external",
        memory_subdir=None,
        preset="office-daily",
        client="workbuddy",
        clients=("workbuddy",),
        people_access=people_access,
        hub_clients=(),
        hub_allowed_spaces=None,
        hub_exclude_spaces=(),
        allowed_extra_fields=(),
        guard_command=guard_command,
        guard_timeout_seconds=10,
    )
    return HubConfig(
        memory_home=mem_home,
        read_only=True,
        profile=ProfileConfig(read_only=True),
        bindings=(binding,),
        people=PeopleConfig(read_only=True),
        digest=DigestConfig(read_only=True),
    )


def test_bypass_ai_read_only_defaults_fail_closed_and_allows_human_crud(
    tmp_path: Path,
) -> None:
    cfg = _make_all_read_only_hub_config(tmp_path, people_access="none")
    index = ScanIndexBackend(cfg.memory_home)
    writer = MemoryWriter(cfg, index, host_approval_verified=True)
    people = PeopleStore(cfg, host_approval_verified=True)
    digest = DigestStore(cfg, host_approval_verified=True)

    # Default behavior (bypass_ai_read_only omitted) stays strictly Fail-Closed.
    with pytest.raises(MemDockError) as exc_card:
        writer.write_card(
            "office",
            "create",
            layer="L0",
            changes={"title": "Blocked by AI read-only"},
            summary="attempt create",
            evidence="unit test",
        )
    assert exc_card.value.code == ErrorCode.READ_ONLY.value

    with pytest.raises(MemDockError) as exc_person:
        people.write_person(
            "create",
            changes={"name": "Blocked Person"},
            summary="attempt create person",
            evidence="unit test",
        )
    assert exc_person.value.code == ErrorCode.READ_ONLY.value

    with pytest.raises(MemDockError) as exc_digest:
        digest.write_digest(
            "create",
            changes={"title": "Blocked Digest"},
            summary="attempt create digest",
            evidence="unit test",
        )
    assert exc_digest.value.code == ErrorCode.READ_ONLY.value

    # Human bypass creates, updates, and deletes across all 3 stores with backups & trash.
    # Also verify extra_writable_gate=False is bypassed on write_person when bypass_ai_read_only=True.
    p_created = people.write_person(
        "create",
        changes={"name": "Alice Lin", "org": "Acme"},
        summary="human create person",
        evidence="workbench action",
        extra_writable_gate=False,
        bypass_ai_read_only=True,
    )
    assert p_created["status"] == "created"
    pid = p_created["id"]

    p_updated = people.write_person(
        "update",
        person_id=pid,
        base_version=p_created["version"],
        changes={"role": "PM", "body": "Notes on Alice."},
        summary="human update person",
        evidence="workbench action",
        extra_writable_gate=False,
        bypass_ai_read_only=True,
    )
    assert p_updated["status"] == "updated"

    # Space card create links the person via explicit people_access="read_write" even when binding.people_access == "none".
    c_created = writer.write_card(
        "office",
        "create",
        layer="L0",
        changes={"title": "Q1 Review", "body": "Kickoff notes.", "people": [pid]},
        summary="human create card",
        evidence="workbench action",
        people_access="read_write",
        bypass_ai_read_only=True,
    )
    assert c_created["status"] == "created"
    cid = c_created["id"]
    loaded_card = index.resolve("office", cid)
    assert loaded_card is not None
    assert loaded_card.frontmatter.get("people") == [pid]

    c_updated = writer.write_card(
        "office",
        "update",
        card_id=cid,
        base_version=c_created["version"],
        changes={"body": "Updated kickoff notes."},
        summary="human update card",
        evidence="workbench action",
        bypass_ai_read_only=True,
    )
    assert c_updated["status"] == "updated"

    d_created = digest.write_digest(
        "create",
        changes={"title": "Weekly Digest", "body": "Initial summary."},
        summary="human create digest",
        evidence="workbench action",
        bypass_ai_read_only=True,
    )
    assert d_created["status"] == "created"
    did = d_created["id"]

    d_updated = digest.write_digest(
        "update",
        digest_id=did,
        base_version=d_created["version"],
        changes={"body": "Updated weekly summary."},
        summary="human update digest",
        evidence="workbench action",
        bypass_ai_read_only=True,
    )
    assert d_updated["status"] == "updated"

    # Backups should exist for all 3 updates before deletes.
    backups_dir = cfg.memory_home / "private" / "backups"
    backup_files_before_del = list(backups_dir.glob("*.md"))
    assert len(backup_files_before_del) == 3

    c_deleted = writer.write_card(
        "office",
        "delete",
        card_id=cid,
        base_version=c_updated["version"],
        summary="human delete card",
        evidence="workbench action",
        bypass_ai_read_only=True,
    )
    assert c_deleted["status"] == "deleted"
    assert c_deleted["recoverable"] is True

    p_deleted = people.write_person(
        "delete",
        person_id=pid,
        base_version=p_updated["version"],
        summary="human delete person",
        evidence="workbench action",
        extra_writable_gate=False,
        bypass_ai_read_only=True,
    )
    assert p_deleted["status"] == "deleted"
    assert p_deleted["recoverable"] is True

    d_deleted = digest.write_digest(
        "delete",
        digest_id=did,
        base_version=d_updated["version"],
        summary="human delete digest",
        evidence="workbench action",
        bypass_ai_read_only=True,
    )
    assert d_deleted["status"] == "deleted"
    assert d_deleted["recoverable"] is True

    trash_dir = cfg.memory_home / "private" / "trash"
    assert len(list(backups_dir.glob("*.md"))) == 6
    assert len(list(trash_dir.glob("*.md"))) == 3
    assert len(list(trash_dir.glob("*.meta.json"))) == 3


def test_bypass_ai_read_only_still_enforces_invariants(tmp_path: Path) -> None:
    cfg = _make_all_read_only_hub_config(tmp_path)
    index = ScanIndexBackend(cfg.memory_home)
    writer = MemoryWriter(cfg, index, host_approval_verified=True)
    people = PeopleStore(cfg, host_approval_verified=True)
    digest = DigestStore(cfg, host_approval_verified=True)

    # Seed one card in each store so version conflict checks have real targets.
    c_res = writer.write_card(
        "office",
        "create",
        layer="L0",
        changes={"title": "Seed Card"},
        summary="seed",
        evidence="test",
        bypass_ai_read_only=True,
    )
    p_res = people.write_person(
        "create",
        changes={"name": "Seed Person"},
        summary="seed",
        evidence="test",
        bypass_ai_read_only=True,
    )
    d_res = digest.write_digest(
        "create",
        changes={"title": "Seed Digest"},
        summary="seed",
        evidence="test",
        bypass_ai_read_only=True,
    )

    # 1. host_approval_verified=False still fails with APPROVAL_UNVERIFIED.
    unverified_writer = MemoryWriter(cfg, index, host_approval_verified=False)
    unverified_people = PeopleStore(cfg, host_approval_verified=False)
    unverified_digest = DigestStore(cfg, host_approval_verified=False)

    with pytest.raises(MemDockError) as exc_u1:
        unverified_writer.write_card(
            "office",
            "create",
            layer="L0",
            changes={"title": "Unverified"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_u1.value.code == ErrorCode.APPROVAL_UNVERIFIED.value

    with pytest.raises(MemDockError) as exc_u2:
        unverified_people.write_person(
            "create",
            changes={"name": "Unverified"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_u2.value.code == ErrorCode.APPROVAL_UNVERIFIED.value

    with pytest.raises(MemDockError) as exc_u3:
        unverified_digest.write_digest(
            "create",
            changes={"title": "Unverified"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_u3.value.code == ErrorCode.APPROVAL_UNVERIFIED.value

    # 2. Bad base_version still fails with VERSION_CONFLICT.
    with pytest.raises(MemDockError) as exc_v1:
        writer.write_card(
            "office",
            "update",
            card_id=c_res["id"],
            base_version="sha256:0000000000000000",
            changes={"title": "Conflict"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_v1.value.code == ErrorCode.VERSION_CONFLICT.value

    with pytest.raises(MemDockError) as exc_v2:
        people.write_person(
            "update",
            person_id=p_res["id"],
            base_version="sha256:0000000000000000",
            changes={"name": "Conflict"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_v2.value.code == ErrorCode.VERSION_CONFLICT.value

    with pytest.raises(MemDockError) as exc_v3:
        digest.write_digest(
            "update",
            digest_id=d_res["id"],
            base_version="sha256:0000000000000000",
            changes={"title": "Conflict"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_v3.value.code == ErrorCode.VERSION_CONFLICT.value

    # 3. Synthetic secret still fails with SECRET_DETECTED and zero secret echo.
    fake_secret = "ghp_" + "A1" * 18
    with pytest.raises(MemDockError) as exc_s1:
        writer.write_card(
            "office",
            "create",
            layer="L0",
            changes={"title": "Secret Card", "body": f"token={fake_secret}"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_s1.value.code == ErrorCode.SECRET_DETECTED.value
    assert fake_secret not in exc_s1.value.message
    assert fake_secret not in str(exc_s1.value.to_dict())

    with pytest.raises(MemDockError) as exc_s2:
        people.write_person(
            "create",
            changes={"name": "Secret Person", "body": f"token={fake_secret}"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_s2.value.code == ErrorCode.SECRET_DETECTED.value
    assert fake_secret not in exc_s2.value.message

    with pytest.raises(MemDockError) as exc_s3:
        digest.write_digest(
            "create",
            changes={"title": "Secret Digest", "body": f"token={fake_secret}"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_s3.value.code == ErrorCode.SECRET_DETECTED.value
    assert fake_secret not in exc_s3.value.message

    # 4. Protected system fields still rejected.
    with pytest.raises(MemDockError) as exc_f1:
        writer.write_card(
            "office",
            "create",
            layer="L0",
            changes={"title": "Bad Field", "id": "m_override"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_f1.value.code == ErrorCode.INVALID_ARGUMENT.value

    with pytest.raises(MemDockError) as exc_f2:
        people.write_person(
            "create",
            changes={"name": "Bad Field", "id": "p_override"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_f2.value.code == ErrorCode.INVALID_ARGUMENT.value

    with pytest.raises(MemDockError) as exc_f3:
        digest.write_digest(
            "create",
            changes={"title": "Bad Field", "id": "d_override"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_f3.value.code == ErrorCode.INVALID_ARGUMENT.value

    # 5. FROZEN sentinel still blocks all 3 stores with FROZEN.
    write_frozen_sentinel(cfg.memory_home, "test_freeze")
    with pytest.raises(MemDockError) as exc_z1:
        writer.write_card(
            "office",
            "create",
            layer="L0",
            changes={"title": "Frozen"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_z1.value.code == ErrorCode.FROZEN.value

    with pytest.raises(MemDockError) as exc_z2:
        people.write_person(
            "create",
            changes={"name": "Frozen"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_z2.value.code == ErrorCode.FROZEN.value

    with pytest.raises(MemDockError) as exc_z3:
        digest.write_digest(
            "create",
            changes={"title": "Frozen"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_z3.value.code == ErrorCode.FROZEN.value

    # 6. FileLock and external guards are still enforced when bypass_ai_read_only=True.
    (cfg.memory_home / "private" / "locks" / "FROZEN").unlink()
    locked_writer = MemoryWriter(
        cfg, index, host_approval_verified=True, lock_timeout_seconds=0.05
    )
    space_lock = cfg.memory_home / "private" / "locks" / "space_office.lock"
    with FileLock(space_lock):
        with pytest.raises(MemDockError) as exc_lock:
            locked_writer.write_card(
                "office",
                "create",
                layer="L0",
                changes={"title": "Lock Contention"},
                summary="s",
                evidence="e",
                bypass_ai_read_only=True,
            )
        assert exc_lock.value.code == ErrorCode.LOCK_TIMEOUT.value

    guard_script = tmp_path / "reject_guard.py"
    guard_script.write_text("import sys\nsys.exit(3)\n", encoding="utf-8", newline="\n")
    guard_cfg = _make_all_read_only_hub_config(
        tmp_path / "guarded",
        guard_command=(sys.executable, str(guard_script)),
    )
    guard_writer = MemoryWriter(
        guard_cfg,
        ScanIndexBackend(guard_cfg.memory_home),
        host_approval_verified=True,
    )
    with pytest.raises(MemDockError) as exc_guard:
        guard_writer.write_card(
            "office",
            "create",
            layer="L0",
            changes={"title": "Guard Rejected"},
            summary="s",
            evidence="e",
            bypass_ai_read_only=True,
        )
    assert exc_guard.value.code == ErrorCode.GUARD_FAILED.value


def _write_shared_space_config(
    mem_home: Path, ws_a: Path, ws_b: Path
) -> Path:
    mem_home.mkdir(parents=True, exist_ok=True)
    cfg_path = mem_home / "config.toml"
    cfg_path.write_text(
        (
            "read_only = true\n\n"
            "[profile]\n"
            "read_only = true\n\n"
            "[people]\n"
            "read_only = true\n"
            'allowed_extra_fields = ["tier"]\n\n'
            "[digest]\n"
            "read_only = true\n\n"
            "[[bindings]]\n"
            f"workspace = {_toml_str(str(canonical_path(ws_a)))}\n"
            'space_id = "shared"\n'
            "read_only = true\n"
            'client = "claude-code"\n\n'
            "[[bindings]]\n"
            f"workspace = {_toml_str(str(canonical_path(ws_b)))}\n"
            'space_id = "shared"\n'
            "read_only = true\n"
            'client = "codex"\n'
        ),
        encoding="utf-8",
        newline="\n",
    )
    return cfg_path


def test_config_settings_shared_external_space_sync_and_no_global_flip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mem_home = tmp_path / "memory_home"
    ws_a = tmp_path / "ws_shared_a"
    ws_b = tmp_path / "ws_shared_b"
    ws_a.mkdir()
    ws_b.mkdir()
    cfg_path = _write_shared_space_config(mem_home, ws_a, ws_b)
    initial_bytes = cfg_path.read_bytes()

    # Invalid inputs must fail without mutating config.toml or creating backups.
    invalid_cases: list[tuple[dict[str, object], ErrorCode]] = [
        ({"space_read_only": {"../evil": False}}, ErrorCode.INVALID_ARGUMENT),
        ({"space_read_only": {"bad space": False}}, ErrorCode.INVALID_ARGUMENT),
        ({"space_read_only": {"nonexistent": False}}, ErrorCode.SPACE_UNBOUND),
        ({"space_read_only": {"shared": "no"}}, ErrorCode.INVALID_ARGUMENT),
        ({"workspace_people_access": {str(ws_a): "admin"}}, ErrorCode.INVALID_ARGUMENT),
        (
            {"workspace_people_access": {str(tmp_path / "unbound"): "read_only"}},
            ErrorCode.SPACE_UNBOUND,
        ),
        ({"global_read_only": "false"}, ErrorCode.INVALID_ARGUMENT),
        ({"people_read_only": 0}, ErrorCode.INVALID_ARGUMENT),
    ]
    for kwargs, expected_code in invalid_cases:
        with pytest.raises(MemDockError) as exc_inv:
            update_config_settings(mem_home, **kwargs)  # type: ignore[arg-type]
        assert exc_inv.value.code == expected_code.value
        assert cfg_path.read_bytes() == initial_bytes

    backup_dir = mem_home / "private" / "backups" / "config"
    assert not backup_dir.exists() or list(backup_dir.glob("*.toml")) == []

    # Shared space update syncs both bindings and leaves global_read_only=True untouched.
    res = update_config_settings(
        mem_home,
        space_read_only={"shared": False},
        workspace_people_access={str(ws_a): "read_write"},
    )
    assert res["global_read_only"] is True
    assert res["profile_read_only"] is True
    assert res["people_read_only"] is True
    assert res["digest_read_only"] is True
    assert res["spaces"] == {"shared": False}
    assert res["workspaces"][str(canonical_path(ws_a))]["people_access"] == "read_write"
    assert res["workspaces"][str(canonical_path(ws_b))]["people_access"] == "none"
    assert res["backup_file"].startswith("config/")
    assert res["backup_file"].endswith("_config.toml")
    assert (mem_home / "private" / "backups" / res["backup_file"]).read_bytes() == initial_bytes

    cfg = load_config(mem_home)
    assert cfg.read_only is True
    assert cfg.is_space_writable("shared") is False
    assert cfg.get_space_binding("shared").read_only is False
    assert all(b.read_only is False for b in cfg.bindings)
    assert cfg.resolve_workspace(ws_a).people_access == "read_write"
    assert cfg.resolve_workspace(ws_b).people_access == "none"
    assert cfg.people.allowed_extra_fields == ("tier",)

    # Individual store toggles keep global_read_only=True and preserve allowed_extra_fields.
    res2 = update_config_settings(
        mem_home,
        people_read_only=False,
        digest_read_only=False,
        profile_read_only=False,
    )
    assert res2["global_read_only"] is True
    assert res2["people_read_only"] is False
    assert res2["digest_read_only"] is False
    assert res2["profile_read_only"] is False
    assert load_config(mem_home).people.allowed_extra_fields == ("tier",)

    # Rollback on load_config verification failure leaves config.toml unchanged.
    before_fail = cfg_path.read_bytes()
    orig_load = bind_mod.load_config

    def _boom(_mh: Path):
        raise MemDockError(ErrorCode.SPACE_UNBOUND, "simulated validation failure")

    monkeypatch.setattr(bind_mod, "load_config", _boom)
    with pytest.raises(MemDockError) as exc_fail:
        update_config_settings(mem_home, global_read_only=False)
    assert exc_fail.value.code == ErrorCode.SPACE_UNBOUND.value
    monkeypatch.setattr(bind_mod, "load_config", orig_load)
    assert cfg_path.read_bytes() == before_fail


def test_config_settings_missing_write_policy_detection(tmp_path: Path) -> None:
    mem_home = tmp_path / "memory_home"
    ws_a = tmp_path / "ws_cc"
    ws_b = tmp_path / "ws_codex"
    ws_a.mkdir()
    ws_b.mkdir()
    _write_shared_space_config(mem_home, ws_a, ws_b)

    for ws, client in ((ws_a, "claude-code"), (ws_b, "codex")):
        apply_client_adapter(
            client=client,
            workspace=ws,
            memory_home=mem_home,
            space_id="shared",
            server_name=default_server_name("shared", client),
            write_policy="ask_delete_only",
            read_only=True,
            storage_mode="external",
            memory_subdir=None,
            preset=get_preset("general"),
            git_exclude=False,
        )

    assert inspect_missing_write_policy_bindings(mem_home) == []

    upd = update_config_settings(mem_home, space_read_only={"shared": False})
    missing = upd["missing_write_policy_bindings"]
    assert missing == inspect_missing_write_policy_bindings(mem_home)
    assert len(missing) == 2
    by_client = {item["client"]: item for item in missing}
    assert set(by_client.keys()) == {"claude-code", "codex"}
    assert by_client["claude-code"]["config_rel_path"] == ".mcp.json"
    assert by_client["codex"]["config_rel_path"] == ".codex/config.toml"
    for item in missing:
        assert item["space_id"] == "shared"
        assert "--write-policy" in item["repair_command"]
        assert "--allow-update" in item["repair_command"]
        assert "memdock init" in item["repair_command"]
        assert isinstance(item["repair_args"], list)
        assert item["repair_args"][:2] == ["memdock", "init"]
        assert "--write-policy" in item["repair_args"]
        assert "--allow-update" in item["repair_args"]
        assert item["global_read_only_warning"] == (
            "Top-level read_only=true is currently active; running this repair command "
            "with --read-only false will also set top-level read_only=false."
        )

    # Once top-level read_only=false, global_read_only_warning clears to None.
    upd_global_off = update_config_settings(mem_home, global_read_only=False)
    missing_off = upd_global_off["missing_write_policy_bindings"]
    assert len(missing_off) == 2
    assert all(item["global_read_only_warning"] is None for item in missing_off)

    for ws, client in ((ws_a, "claude-code"), (ws_b, "codex")):
        apply_client_adapter(
            client=client,
            workspace=ws,
            memory_home=mem_home,
            space_id="shared",
            server_name=default_server_name("shared", client),
            write_policy="ask_delete_only",
            read_only=False,
            storage_mode="external",
            memory_subdir=None,
            preset=get_preset("general"),
            git_exclude=False,
        )

    assert inspect_missing_write_policy_bindings(mem_home) == []


def test_restore_config_backup_and_safety(tmp_path: Path) -> None:
    mem_home = tmp_path / "memory_home"
    ws_a = tmp_path / "ws_cfg_a"
    ws_b = tmp_path / "ws_cfg_b"
    ws_a.mkdir()
    ws_b.mkdir()
    cfg_path = _write_shared_space_config(mem_home, ws_a, ws_b)
    v1_bytes = cfg_path.read_bytes()

    res1 = update_config_settings(mem_home, global_read_only=False)
    snap_v1 = res1["backup_file"]
    v2_bytes = cfg_path.read_bytes()
    assert v2_bytes != v1_bytes

    # Refuse overwrite without force=True.
    with pytest.raises(MemDockError) as exc_nf:
        restore_backup(mem_home, snap_v1, target_kind="config", force=False)
    assert exc_nf.value.code == ErrorCode.GUARD_FAILED.value
    assert cfg_path.read_bytes() == v2_bytes

    # Restore v1 under config.lock with pre-restore backup saved in private/backups/config/.
    restored = restore_backup(mem_home, snap_v1, target_kind="config", force=True)
    assert restored["status"] == "restored"
    assert restored["entity_kind"] == "config"
    assert restored["rel_path"] == "config.toml"
    assert restored["overwrote"] is True
    assert restored["backup_file"] == snap_v1
    assert restored["pre_restore_backup"].startswith("config/")
    assert (mem_home / "private" / "backups" / restored["pre_restore_backup"]).read_bytes() == v2_bytes
    assert cfg_path.read_bytes() == v1_bytes
    assert load_config(mem_home).read_only is True

    # Corrupted TOML snapshot fails verification and rolls back config.toml.
    cfg_bkp_dir = mem_home / "private" / "backups" / "config"
    (cfg_bkp_dir / "corrupt.toml").write_text("read_only = [broken", encoding="utf-8")
    with pytest.raises(MemDockError):
        restore_backup(mem_home, "config/corrupt.toml", target_kind="config", force=True)
    assert cfg_path.read_bytes() == v1_bytes

    # Path traversal, backslashes, non-.toml, nested subdir, missing prefix rejected.
    for bad_name in (
        "../config.toml",
        "config/../evil.toml",
        "config\\evil.toml",
        "config/sub/evil.toml",
        "config/note.md",
        "config/.hidden.toml",
        "plain_config.toml",
    ):
        with pytest.raises(MemDockError) as exc_bad:
            restore_backup(mem_home, bad_name, target_kind="config", force=True)
        assert exc_bad.value.code == ErrorCode.INVALID_ARGUMENT.value

    with pytest.raises(MemDockError) as exc_missing:
        restore_backup(mem_home, "config/does_not_exist.toml", target_kind="config", force=True)
    assert exc_missing.value.code == ErrorCode.NOT_FOUND.value

    # Symlink backup file rejected when supported by the OS.
    symlink_bkp = cfg_bkp_dir / "link.toml"
    try:
        symlink_bkp.symlink_to(cfg_path)
    except OSError:
        pass
    else:
        with pytest.raises(MemDockError) as exc_sym:
            restore_backup(mem_home, "config/link.toml", target_kind="config", force=True)
        assert exc_sym.value.code == ErrorCode.INVALID_ARGUMENT.value

    # restore_trash must NOT accept entity_kind="config".
    trash_dir = mem_home / "private" / "trash"
    trash_dir.mkdir(parents=True, exist_ok=True)
    t_md = trash_dir / "bad_cfg.md"
    t_md.write_text("dummy", encoding="utf-8")
    t_md.with_suffix(".meta.json").write_text(
        json.dumps({"entity_kind": "config", "rel_path": "config.toml"}),
        encoding="utf-8",
    )
    with pytest.raises(MemDockError) as exc_trash:
        restore_trash(mem_home, "bad_cfg.md")
    assert exc_trash.value.code == ErrorCode.INVALID_ARGUMENT.value


def test_config_settings_workbuddy_bind_attach_and_lock_discipline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lock_events: list[tuple[str, int]] = []
    depth = 0
    real_bind_lock = bind_mod.FileLock
    real_admin_lock = admin_mod.FileLock

    class _TrackingLock:
        def __init__(self, inner_cls, lock_path: Path, *args, **kwargs):
            self._inner = inner_cls(lock_path, *args, **kwargs)
            self._lock_path = lock_path

        def __enter__(self):
            nonlocal depth
            depth += 1
            lock_events.append((self._lock_path.name, depth))
            assert depth == 1, f"Nested non-reentrant FileLock detected: {self._lock_path}"
            return self._inner.__enter__()

        def __exit__(self, exc_type, exc, tb):
            nonlocal depth
            try:
                return self._inner.__exit__(exc_type, exc, tb)
            finally:
                depth -= 1

    monkeypatch.setattr(
        bind_mod,
        "FileLock",
        lambda path, *args, **kwargs: _TrackingLock(real_bind_lock, path, *args, **kwargs),
    )
    monkeypatch.setattr(
        admin_mod,
        "FileLock",
        lambda path, *args, **kwargs: _TrackingLock(real_admin_lock, path, *args, **kwargs),
    )

    mem_home = tmp_path / "memory_home"
    ws_wb = tmp_path / "wb_in_repo"
    (ws_wb / ".git" / "info").mkdir(parents=True)
    ws_hub = tmp_path / "wb_hub_ws"
    ws_hub.mkdir()
    ws_hub_nested = tmp_path / "wb_hub_nested"
    (ws_hub_nested / ".codebuddy").mkdir(parents=True)
    (ws_hub_nested / ".codebuddy" / "mcp.json").write_text('{"mcpServers": {}}', encoding="utf-8")
    ws_cur = tmp_path / "wb_curate"
    ws_cur.mkdir()

    # WorkBuddy in_repo bind defaults to updating .git/info/exclude without excluding .codebuddy/.
    b_res = bind_workspace(
        mem_home,
        ws_wb,
        "office-wb",
        storage_mode="in_repo",
        client="workbuddy",
        read_only=False,
        write_policy="ask_delete_only",
    )
    assert b_res["client"] == "workbuddy"
    assert b_res["git_exclude_updated"] is True
    excl = [
        ln.strip()
        for ln in (ws_wb / ".git" / "info" / "exclude").read_text(encoding="utf-8").splitlines()
    ]
    assert ".mcp.json" in excl
    assert ".codebuddy/rules/memdock.md" in excl
    assert ".codebuddy/" not in excl
    assert ("config.lock", 1) in lock_events

    # Attach read-only Hub to WorkBuddy workspace.
    lock_events.clear()
    dry_attach = attach_hub_to_workspace(
        mem_home, ws_wb, client="workbuddy", allowed_spaces=["office-wb"], dry_run=True
    )
    assert dry_attach["status"] == "dry_run"
    assert lock_events == []

    a_res = attach_hub_to_workspace(
        mem_home, ws_wb, client="workbuddy", allowed_spaces=["office-wb"]
    )
    assert a_res["status"] == "attached"
    assert a_res["hub_clients"] == ["workbuddy"]
    assert a_res["server_names"] == {"workbuddy": "memdock-hub"}
    assert ("config.lock", 1) in lock_events

    # Standalone hub dry_run skips config.lock and reports planned WorkBuddy files.
    lock_events.clear()
    h_dry = bind_hub_workspace(mem_home, ws_hub, client="workbuddy", dry_run=True)
    assert h_dry["planned_files"] == [".mcp.json", ".codebuddy/rules/memdock-hub.md"]
    assert lock_events == []

    h_dry_nested = bind_hub_workspace(mem_home, ws_hub_nested, client="workbuddy", dry_run=True)
    assert h_dry_nested["planned_files"] == [
        ".codebuddy/mcp.json",
        ".codebuddy/rules/memdock-hub.md",
    ]
    assert lock_events == []

    # Standalone hub non-dry-run with update acquires config.lock once.
    h_res = bind_hub_workspace(
        mem_home,
        ws_hub,
        client="workbuddy",
        allow_update=True,
        people_read_only=False,
    )
    assert h_res["status"] == "configured"
    assert ("config.lock", 1) in lock_events

    # bind_curation_workspace acquires config.lock once without modifying config.toml.
    lock_events.clear()
    cfg_before_cur = (mem_home / "config.toml").read_bytes()
    bind_curation_workspace(mem_home, ws_cur, ["office-wb"])
    assert (mem_home / "config.toml").read_bytes() == cfg_before_cur
    assert ("config.lock", 1) in lock_events

    # restore_backup(target_kind="config") acquires config.lock once.
    upd = update_config_settings(mem_home, digest_read_only=False)
    lock_events.clear()
    restore_backup(mem_home, upd["backup_file"], target_kind="config", force=True)
    assert ("config.lock", 1) in lock_events


def test_config_settings_missing_write_policy_preserves_multi_client_repair_command(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "memory_home"
    ws = tmp_path / "ws_multi"
    ws.mkdir()

    bind_workspace(
        mem_home,
        ws,
        "multi",
        clients=["claude-code", "codex"],
        read_only=True,
        write_policy="ask_delete_only",
    )
    attach_hub_to_workspace(mem_home, ws, allowed_spaces=["multi"])

    upd = update_config_settings(mem_home, space_read_only={"multi": False})
    missing = upd["missing_write_policy_bindings"]
    assert len(missing) == 2
    assert {item["client"] for item in missing} == {"claude-code", "codex"}
    for item in missing:
        assert "--client claude-code,codex" in item["repair_command"]
        assert "--allow-update" in item["repair_command"]


def test_attach_hub_reconciles_against_locked_config_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mem_home = tmp_path / "memory_home"
    ws = tmp_path / "ws_race"
    ws.mkdir()
    ws_other = tmp_path / "ws_other"
    ws_other.mkdir()

    bind_workspace(
        mem_home,
        ws,
        "proj",
        client="workbuddy",
        read_only=False,
        write_policy="ask_delete_only",
    )
    bind_workspace(
        mem_home,
        ws_other,
        "other",
        client="workbuddy",
        read_only=True,
    )

    real_lock = bind_mod.FileLock
    real_apply = bind_mod.apply_attached_hub_adapter
    observed_space_ids: list[str] = []

    def _spy_apply(**kwargs):
        observed_space_ids.append(kwargs["space_id"])
        return real_apply(**kwargs)

    monkeypatch.setattr(bind_mod, "apply_attached_hub_adapter", _spy_apply)

    cfg_path = mem_home / "config.toml"
    mutated_once = False
    mutation_payload = ""

    class _MutatingLock:
        def __init__(self, lock_path: Path, *args, **kwargs):
            self._inner = real_lock(lock_path, *args, **kwargs)

        def __enter__(self):
            nonlocal mutated_once
            self._inner.__enter__()
            if not mutated_once and mutation_payload:
                mutated_once = True
                cfg_path.write_text(mutation_payload, encoding="utf-8", newline="\n")
            return self._inner

        def __exit__(self, exc_type, exc, tb):
            return self._inner.__exit__(exc_type, exc, tb)

    monkeypatch.setattr(bind_mod, "FileLock", _MutatingLock)

    # Case A: concurrent update adds codex (already hub-attached) and renames space_id before lock.
    mutation_payload = (
        "read_only = false\n\n"
        "[profile]\nread_only = true\n\n"
        "[[bindings]]\n"
        f"workspace = {_toml_str(str(canonical_path(ws)))}\n"
        'space_id = "proj-renamed"\n'
        "read_only = false\n"
        'client = "workbuddy"\n'
        'clients = ["workbuddy", "codex"]\n'
        'hub_clients = ["codex"]\n\n'
        "[[bindings]]\n"
        f"workspace = {_toml_str(str(canonical_path(ws_other)))}\n"
        'space_id = "other"\n'
        "read_only = true\n"
        'client = "workbuddy"\n'
    )
    res = attach_hub_to_workspace(mem_home, ws)
    assert res["space_id"] == "proj-renamed"
    assert res["hub_clients"] == ["codex", "workbuddy"]
    assert set(res["server_names"].keys()) == {"codex", "workbuddy"}
    assert observed_space_ids == ["proj-renamed", "proj-renamed"]

    # Case B: concurrent update renames space_id to "hub" with antigravity client -> collision guard fires under lock.
    mutated_once = False
    mutation_payload = (
        "read_only = false\n\n"
        "[profile]\nread_only = true\n\n"
        "[[bindings]]\n"
        f"workspace = {_toml_str(str(canonical_path(ws)))}\n"
        'space_id = "hub"\n'
        "read_only = false\n"
        'client = "antigravity"\n'
        'clients = ["antigravity", "workbuddy"]\n'
    )
    with pytest.raises(MemDockError) as exc_hub:
        attach_hub_to_workspace(mem_home, ws, client="antigravity")
    assert exc_hub.value.code == ErrorCode.INVALID_ARGUMENT.value
    assert "collision" in exc_hub.value.message
    assert cfg_path.read_text(encoding="utf-8") == mutation_payload

    # Case C: concurrent update removes allowed space "other" -> SPACE_UNBOUND under lock.
    mutated_once = False
    mutation_payload = (
        "read_only = false\n\n"
        "[profile]\nread_only = true\n\n"
        "[[bindings]]\n"
        f"workspace = {_toml_str(str(canonical_path(ws)))}\n"
        'space_id = "proj-renamed"\n'
        "read_only = false\n"
        'client = "workbuddy"\n'
    )
    with pytest.raises(MemDockError) as exc_unbound:
        attach_hub_to_workspace(mem_home, ws, client="workbuddy", allowed_spaces=["other"])
    assert exc_unbound.value.code == ErrorCode.SPACE_UNBOUND.value
    assert cfg_path.read_text(encoding="utf-8") == mutation_payload


def test_office_default_fresh_home_and_idempotency(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mem_home = tmp_path / "fresh_memory_home"
    lock_events: list[tuple[str, int]] = []
    depth = 0
    real_lock = bind_mod.FileLock

    class _TrackingLock:
        def __init__(self, lock_path: Path, *args, **kwargs):
            self._inner = real_lock(lock_path, *args, **kwargs)
            self._lock_path = lock_path

        def __enter__(self):
            nonlocal depth
            depth += 1
            lock_events.append((self._lock_path.name, depth))
            assert depth == 1, f"Nested FileLock detected: {self._lock_path}"
            return self._inner.__enter__()

        def __exit__(self, exc_type, exc, tb):
            nonlocal depth
            try:
                return self._inner.__exit__(exc_type, exc, tb)
            finally:
                depth -= 1

    monkeypatch.setattr(bind_mod, "FileLock", _TrackingLock)

    res = ensure_default_office_space(mem_home, lang="zh")
    assert res["created"] is True
    assert res["space_id"] == "office"
    assert res["config_bootstrapped"] is True
    expected_ws = canonical_path(mem_home / "workspaces" / "office")
    expected_root = canonical_path(mem_home / "spaces" / "office")
    assert res["workspace"] == str(expected_ws)
    assert res["space_root"] == str(expected_root)
    assert expected_ws.is_dir()
    assert ("config.lock", 1) in lock_events

    for layer_dir in ("L0", "L1", "L2"):
        assert (expected_root / layer_dir).is_dir()
    assert not (expected_root / "L1_Facts").exists()
    assert not (expected_root / "L2_Details").exists()

    cfg_path = mem_home / "config.toml"
    raw_bytes = cfg_path.read_bytes()
    assert not raw_bytes.startswith(b"\xef\xbb\xbf")

    cfg = load_config(mem_home)
    assert cfg.read_only is False
    assert cfg.profile.read_only is True
    assert cfg.people.read_only is False
    assert cfg.digest.read_only is False
    office_b = cfg.get_space_binding("office")
    assert office_b.workspace == expected_ws
    assert office_b.preset == "office-daily"
    assert office_b.storage_mode == "external"
    assert office_b.client == "generic"
    assert office_b.read_only is False
    assert office_b.people_access == "read_write"
    assert office_b.allowed_extra_fields == ("topic", "owner", "review_due", "source")

    # Customize toggles and confirm repeat call is strictly idempotent.
    update_config_settings(
        mem_home,
        people_read_only=True,
        digest_read_only=True,
        space_read_only={"office": True},
        workspace_people_access={str(expected_ws): "read_only"},
    )
    customized_bytes = cfg_path.read_bytes()

    lock_events.clear()
    res2 = ensure_default_office_space(mem_home, lang="en")
    assert res2["created"] is False
    assert res2["config_bootstrapped"] is False
    assert res2["space_id"] == "office"
    assert res2["workspace"] == str(expected_ws)
    assert res2["space_root"] == str(expected_root)
    assert res2["read_only"] is True
    assert res2["people_access"] == "read_only"
    assert cfg_path.read_bytes() == customized_bytes
    assert ("config.lock", 1) in lock_events

    with pytest.raises(MemDockError) as exc_lang:
        ensure_default_office_space(mem_home, lang="fr")
    assert exc_lang.value.code == ErrorCode.INVALID_ARGUMENT.value


def test_office_default_existing_config_preserves_settings_and_bindings(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "existing_memory_home"
    mem_home.mkdir(parents=True)
    ws_work = tmp_path / "ws_work"
    ws_work.mkdir()
    cfg_path = mem_home / "config.toml"
    initial_cfg = (
        "read_only = true\n\n"
        "[profile]\n"
        "read_only = true\n\n"
        "[people]\n"
        "read_only = true\n"
        'allowed_extra_fields = ["tier"]\n\n'
        "[digest]\n"
        "read_only = true\n\n"
        "[[bindings]]\n"
        f"workspace = {_toml_str(str(canonical_path(ws_work)))}\n"
        'space_id = "work"\n'
        "read_only = true\n"
        'client = "codex"\n'
    )
    cfg_path.write_text(initial_cfg, encoding="utf-8", newline="\n")

    res = ensure_default_office_space(mem_home, lang="zh")
    assert res["created"] is True
    assert res["config_bootstrapped"] is False
    assert res["space_id"] == "office"

    cfg = load_config(mem_home)
    assert cfg.read_only is True
    assert cfg.profile.read_only is True
    assert cfg.people.read_only is True
    assert cfg.people.allowed_extra_fields == ("tier",)
    assert cfg.digest.read_only is True

    work_b = cfg.get_space_binding("work")
    assert work_b.workspace == canonical_path(ws_work)
    assert work_b.read_only is True
    assert work_b.client == "codex"

    office_b = cfg.get_space_binding("office")
    assert office_b.preset == "office-daily"
    assert office_b.storage_mode == "external"
    assert office_b.client == "generic"
    assert office_b.read_only is False
    assert office_b.people_access == "read_write"

    office_root = cfg.resolve_space_root("office")
    assert (office_root / "L0").is_dir()
    assert (office_root / "L1").is_dir()
    assert (office_root / "L2").is_dir()
    assert not (office_root / "L1_Facts").exists()
    assert not (office_root / "L2_Details").exists()

    cfg_backups = list((mem_home / "private" / "backups" / "config").glob("*.toml"))
    assert len(cfg_backups) == 1
    assert cfg_backups[0].read_bytes() == initial_cfg.encode("utf-8")

    # Pre-existing binding occupying workspaces/office with a custom space_id is preserved.
    mem_home_custom = tmp_path / "custom_ws_home"
    custom_office_ws = mem_home_custom / "workspaces" / "office"
    custom_office_ws.mkdir(parents=True)
    custom_cfg_path = mem_home_custom / "config.toml"
    custom_cfg_text = (
        "read_only = true\n\n"
        "[profile]\nread_only = true\n\n"
        "[[bindings]]\n"
        f"workspace = {_toml_str(str(canonical_path(custom_office_ws)))}\n"
        'space_id = "my-office"\n'
        "read_only = true\n"
        'client = "workbuddy"\n'
    )
    custom_cfg_path.write_text(custom_cfg_text, encoding="utf-8", newline="\n")
    res_custom = ensure_default_office_space(mem_home_custom)
    assert res_custom["created"] is False
    assert res_custom["config_bootstrapped"] is False
    assert res_custom["space_id"] == "my-office"
    assert custom_cfg_path.read_text(encoding="utf-8") == custom_cfg_text

    # When 'office' is already bound to a custom workspace elsewhere, workspaces/office is NOT created.
    mem_home_relocated = tmp_path / "relocated_office_home"
    mem_home_relocated.mkdir(parents=True)
    relocated_ws = tmp_path / "relocated_office_ws"
    relocated_ws.mkdir()
    relocated_cfg_path = mem_home_relocated / "config.toml"
    relocated_cfg_text = (
        "read_only = true\n\n"
        "[profile]\nread_only = true\n\n"
        "[[bindings]]\n"
        f"workspace = {_toml_str(str(canonical_path(relocated_ws)))}\n"
        'space_id = "office"\n'
        "read_only = true\n"
        'client = "workbuddy"\n'
    )
    relocated_cfg_path.write_text(relocated_cfg_text, encoding="utf-8", newline="\n")
    res_relocated = ensure_default_office_space(mem_home_relocated)
    assert res_relocated["created"] is False
    assert res_relocated["space_id"] == "office"
    assert res_relocated["workspace"] == str(canonical_path(relocated_ws))
    assert not (mem_home_relocated / "workspaces" / "office").exists()
    assert not (mem_home_relocated / "workspaces").exists()
    assert relocated_cfg_path.read_text(encoding="utf-8") == relocated_cfg_text

    # When existing config.toml is corrupted, workspaces/office is NOT created.
    mem_home_corrupt = tmp_path / "corrupt_office_home"
    mem_home_corrupt.mkdir(parents=True)
    corrupt_cfg_path = mem_home_corrupt / "config.toml"
    corrupt_cfg_path.write_text("read_only = [broken", encoding="utf-8", newline="\n")
    with pytest.raises(MemDockError) as exc_corrupt:
        ensure_default_office_space(mem_home_corrupt)
    assert exc_corrupt.value.code == ErrorCode.SPACE_UNBOUND.value
    assert not (mem_home_corrupt / "workspaces" / "office").exists()
    assert not (mem_home_corrupt / "workspaces").exists()
    assert not (mem_home_corrupt / "spaces" / "office").exists()


def test_office_default_cli_and_needs_client_hint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mem_home = tmp_path / "cli_office_home"
    rc = cli_main(
        [
            "init",
            "--office-default",
            "--memory-home",
            str(mem_home),
            "--lang",
            "zh",
            "--json",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["created"] is True
    assert payload["status"] == "created"
    assert payload["space_id"] == "office"
    assert payload["config_bootstrapped"] is True
    assert payload["verify_command"] == "memdock doctor --json"
    assert payload["next_steps"]

    rc2 = cli_main(
        [
            "init",
            "--office-default",
            "--memory-home",
            str(mem_home),
            "--lang",
            "en",
            "--json",
        ]
    )
    assert rc2 == 0
    payload2 = json.loads(capsys.readouterr().out)
    assert payload2["created"] is False
    assert payload2["status"] == "already_exists"

    # Non-JSON text output also exits cleanly.
    rc3 = cli_main(
        [
            "init",
            "--office-default",
            "--memory-home",
            str(mem_home),
            "--lang",
            "zh",
        ]
    )
    assert rc3 == 0
    assert "office" in capsys.readouterr().out

    # Incompatible flags rejected cleanly without writing anything.
    ws_empty = tmp_path / "empty_ws"
    ws_empty.mkdir()
    fresh_dry_home = tmp_path / "fresh_dry_home"
    for extra_args in (
        ["--dry-run"],
        ["--workspace", str(ws_empty)],
        ["--space-id", "other"],
        ["--client", "workbuddy"],
        ["--storage", "external"],
        ["--memory-subdir", ".memdock"],
        ["--preset", "general"],
        ["--read-only", "false"],
        ["--people-access", "read_only"],
        ["--write-policy", "ask_delete_only"],
        ["--with-l0-guard"],
        ["--no-git-exclude"],
        ["--allow-update"],
        ["--link-rules"],
        ["--allow-ephemeral"],
        ["--output", str(tmp_path / "out.json")],
    ):
        rc_bad = cli_main(
            [
                "init",
                "--office-default",
                "--memory-home",
                str(fresh_dry_home),
                *extra_args,
            ]
        )
        assert rc_bad == 1, f"Expected exit code 1 for {extra_args}"
        err_out = capsys.readouterr().err
        assert "INVALID_ARGUMENT" in err_out
        assert not fresh_dry_home.exists()

    # needs_client hint includes workbuddy.
    rc_nc = cli_main(
        [
            "init",
            "--workspace",
            str(ws_empty),
            "--memory-home",
            str(mem_home),
            "--allow-ephemeral",
            "--json",
        ]
    )
    assert rc_nc == 3
    nc_payload = json.loads(capsys.readouterr().out)
    assert nc_payload["status"] == "needs_client"
    assert "workbuddy" in nc_payload["hint"]


@pytest.mark.parametrize(
    "client",
    [
        "workbuddy",
        "antigravity",
        "codex",
        "claude-code",
        "claude-desktop",
        "cursor",
        "generic",
    ],
)
@pytest.mark.parametrize("mode", ["office_rw", "hub_ro"])
def test_global_snippets_all_clients_and_modes_no_side_effects(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    client: str,
    mode: str,
) -> None:
    fake_home = tmp_path / "fake_home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    mem_home = tmp_path / "snippet_mh"
    custom_py = tmp_path / "custom_bin" / "python"
    res = build_client_global_snippets(
        mem_home,
        client=client,
        mode=mode,
        lang="zh",
        python_exe=custom_py,
    )
    assert res["client"] == client
    assert res["mode"] == mode
    assert res["files_written"] == []
    assert res["target_path_hint"]
    assert res["instructions"]
    assert list(fake_home.iterdir()) == []
    assert not (mem_home / "config.toml").exists()

    server_name = res["server_name"]
    if client == "codex":
        assert res["snippet_format"] == "toml"
        parsed = tomllib.loads(res["snippet"])
        srv = parsed["mcp_servers"][server_name]
    else:
        assert res["snippet_format"] == "json"
        parsed = json.loads(res["snippet"])
        srv = parsed["mcpServers"][server_name]

    assert srv["command"] == str(custom_py)
    assert srv["args"][:2] == ["-m", "memdock.server"]
    assert srv["env"] == {"PYTHONUTF8": "1"}
    assert "--memory-home" in srv["args"]
    mh_idx = srv["args"].index("--memory-home")
    assert srv["args"][mh_idx + 1] == str(canonical_path(mem_home))

    if mode == "office_rw":
        assert res["space_id"] == "office"
        assert server_name == "memdock-office"
        assert "--workspace" in srv["args"]
        ws_idx = srv["args"].index("--workspace")
        assert srv["args"][ws_idx + 1] == str(
            canonical_path(mem_home / "workspaces" / "office")
        )
        assert "--write-policy" in srv["args"]
        wp_idx = srv["args"].index("--write-policy")
        assert srv["args"][wp_idx + 1] == "ask_delete_only"
        assert "--hub-read-only" not in srv["args"]
    else:
        assert res["space_id"] is None
        assert server_name == "memdock-hub"
        assert "--mode" in srv["args"]
        assert srv["args"][srv["args"].index("--mode") + 1] == "hub"
        assert "--hub-read-only" in srv["args"]
        assert res["hub_read_only"] is True
        assert res["rules"]

    if client == "workbuddy":
        assert ".codebuddy/.mcp.json" in res["target_path_hint"]
    elif client == "codex":
        assert ".codex/config.toml" in res["target_path_hint"]


def test_global_snippets_validation_english_and_custom_office_workspace(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "mh_custom_office"
    custom_ws = tmp_path / "my_office_dir"
    custom_ws.mkdir()
    bind_workspace(
        mem_home,
        custom_ws,
        "office",
        client="generic",
        preset="office-daily",
        read_only=False,
    )

    res_en = build_client_global_snippets(
        mem_home,
        client="antigravity",
        mode="office_rw",
        lang="en",
    )
    parsed = json.loads(res_en["snippet"])
    args = parsed["mcpServers"]["memdock-office"]["args"]
    assert args[args.index("--workspace") + 1] == str(canonical_path(custom_ws))
    assert any("never modifies" in line.lower() for line in res_en["instructions"])

    with pytest.raises(MemDockError) as exc_mode:
        build_client_global_snippets(mem_home, mode="invalid")
    assert exc_mode.value.code == ErrorCode.INVALID_ARGUMENT.value

    with pytest.raises(MemDockError) as exc_client:
        build_client_global_snippets(mem_home, client="unknown-client")
    assert exc_client.value.code == ErrorCode.INVALID_ARGUMENT.value

    with pytest.raises(MemDockError) as exc_lang:
        build_client_global_snippets(mem_home, lang="de")
    assert exc_lang.value.code == ErrorCode.INVALID_ARGUMENT.value

    # office_rw preserves existing binding casing and lowercases unbound space_id.
    res_matched_case = build_client_global_snippets(
        mem_home, client="generic", mode="office_rw", space_id="OFFICE"
    )
    assert res_matched_case["space_id"] == "office"
    res_unbound_case = build_client_global_snippets(
        mem_home, client="generic", mode="office_rw", space_id="MyOffice"
    )
    assert res_unbound_case["space_id"] == "myoffice"
    res_hub_case = build_client_global_snippets(
        mem_home, client="generic", mode="hub_ro", space_id="MyOffice"
    )
    assert res_hub_case["space_id"] is None


def test_build_hub_global_snippet_bootstrap_lock_and_concurrent_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_lock = bind_mod.FileLock
    lock_names: list[str] = []

    class _TrackingLock:
        def __init__(self, lock_path: Path, *args, **kwargs):
            self._inner = real_lock(lock_path, *args, **kwargs)
            self._name = lock_path.name

        def __enter__(self):
            lock_names.append(self._name)
            return self._inner.__enter__()

        def __exit__(self, exc_type, exc, tb):
            return self._inner.__exit__(exc_type, exc, tb)

    # Bootstrapping acquires config.lock.
    mem_home_boot = tmp_path / "hub_boot"
    monkeypatch.setattr(bind_mod, "FileLock", _TrackingLock)
    res_boot = build_hub_global_snippet(mem_home_boot, client="generic", dry_run=False)
    assert res_boot["config_bootstrapped"] is True
    assert lock_names == ["config.lock"]
    assert (mem_home_boot / "config.toml").is_file()

    # Concurrent config.toml creation before lock acquisition must NOT be overwritten.
    mem_home_race = tmp_path / "hub_race"
    cfg_path = mem_home_race / "config.toml"
    concurrent_text = (
        "read_only = true\n\n"
        "[profile]\nread_only = true\n\n"
        "[people]\nread_only = true\n\n"
        "[digest]\nread_only = true\n"
    )
    created_once = False

    class _RacingLock:
        def __init__(self, lock_path: Path, *args, **kwargs):
            self._inner = real_lock(lock_path, *args, **kwargs)

        def __enter__(self):
            nonlocal created_once
            self._inner.__enter__()
            if not created_once:
                created_once = True
                cfg_path.parent.mkdir(parents=True, exist_ok=True)
                cfg_path.write_text(concurrent_text, encoding="utf-8", newline="\n")
            return self._inner

        def __exit__(self, exc_type, exc, tb):
            return self._inner.__exit__(exc_type, exc, tb)

    monkeypatch.setattr(bind_mod, "FileLock", _RacingLock)
    res_race = build_hub_global_snippet(mem_home_race, client="generic", dry_run=False)
    assert res_race["config_bootstrapped"] is False
    assert cfg_path.read_text(encoding="utf-8") == concurrent_text


def test_repair_command_quoting_and_args(tmp_path: Path) -> None:
    import shlex

    # Test POSIX quoting via shlex.quote and Windows quoting rules directly.
    tricky = "a b\"c$d`e;f&g|h'i(j)k%l\\"
    posix_quoted = bind_mod._quote_shell_arg(tricky, is_windows=False)
    assert shlex.split(posix_quoted) == [tricky]

    win_quoted = bind_mod._quote_shell_arg(tricky, is_windows=True)
    assert win_quoted.startswith('"') and win_quoted.endswith('"')
    assert '\\"' in win_quoted
    assert win_quoted.endswith('\\\\"')

    # Empty string and trailing backslash variants.
    assert bind_mod._quote_shell_arg("", is_windows=True) == '""'
    assert bind_mod._quote_shell_arg("C:\\dir\\", is_windows=True) == '"C:\\dir\\\\"'
    assert bind_mod._quote_shell_arg("plain-arg", is_windows=True) == "plain-arg"
    assert bind_mod._quote_shell_arg("a,b", is_windows=True) == "a,b"

    # End-to-end special-character workspace path (safe on Windows & POSIX filesystems).
    ws_special = tmp_path / "ws $team & (notes) '1' %x%"
    ws_special.mkdir()
    mem_home = tmp_path / "mh special"
    binding = _make_binding(ws_special, "sp-quote", "claude-code", read_only=False)
    repair_args = bind_mod._build_write_policy_repair_args(binding, mem_home, "claude-code")
    assert repair_args[repair_args.index("--workspace") + 1] == str(binding.workspace)
    assert repair_args[repair_args.index("--memory-home") + 1] == str(mem_home)

    posix_cmd = bind_mod._build_write_policy_repair_command(
        binding, mem_home, "claude-code", is_windows=False
    )
    assert shlex.split(posix_cmd) == repair_args

    win_cmd = bind_mod._build_write_policy_repair_command(
        binding, mem_home, "claude-code", is_windows=True
    )
    assert f'"{binding.workspace}"' in win_cmd
    assert f'"{mem_home}"' in win_cmd


def test_inspect_binding_write_policy_rejects_invalid_policy_value(
    tmp_path: Path,
) -> None:
    mem_home = tmp_path / "memory_home"
    ws = tmp_path / "ws_typo"
    ws.mkdir()
    space_id = "office"
    server_name = default_server_name(space_id, "workbuddy")
    (ws / ".mcp.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    server_name: {
                        "command": sys.executable,
                        "args": [
                            "-m",
                            "memdock.server",
                            "--memory-home",
                            str(canonical_path(mem_home)),
                            "--workspace",
                            str(canonical_path(ws)),
                            "--write-policy",
                            "ask_del",
                        ],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    info = inspect_binding_write_policy(
        _make_binding(ws, space_id, "workbuddy", read_only=False),
        mem_home,
    )
    assert info == {
        "client": "workbuddy",
        "checked": True,
        "has_write_policy": False,
        "write_policy": None,
        "config_rel_path": ".mcp.json",
    }


def test_restore_config_backup_symlink_recheck_and_rollback_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mem_home = tmp_path / "memory_home"
    ws_a = tmp_path / "ws_sym_a"
    ws_b = tmp_path / "ws_sym_b"
    ws_a.mkdir()
    ws_b.mkdir()
    cfg_path = _write_shared_space_config(mem_home, ws_a, ws_b)
    upd = update_config_settings(mem_home, global_read_only=False)
    snap_name = upd["backup_file"]

    # Simulate symlink swap occurring after the pre-lock check, caught inside FileLock.
    real_lock = admin_mod.FileLock
    real_is_symlink = Path.is_symlink
    swapped = False

    def _fake_is_symlink(self: Path) -> bool:
        if swapped and self == canonical_path(cfg_path):
            return True
        return real_is_symlink(self)

    class _SymlinkSwapLock:
        def __init__(self, lock_path: Path, *args, **kwargs):
            self._inner = real_lock(lock_path, *args, **kwargs)

        def __enter__(self):
            nonlocal swapped
            self._inner.__enter__()
            swapped = True
            return self._inner

        def __exit__(self, exc_type, exc, tb):
            return self._inner.__exit__(exc_type, exc, tb)

    monkeypatch.setattr(admin_mod, "FileLock", _SymlinkSwapLock)
    monkeypatch.setattr(Path, "is_symlink", _fake_is_symlink)
    with pytest.raises(MemDockError) as exc_sym:
        restore_backup(mem_home, snap_name, target_kind="config", force=True)
    assert exc_sym.value.code == ErrorCode.INVALID_ARGUMENT.value
    assert "symlink" in exc_sym.value.message.lower()

    monkeypatch.setattr(admin_mod, "FileLock", real_lock)
    monkeypatch.setattr(Path, "is_symlink", real_is_symlink)

    # Verification failure with successful rollback reports "was rolled back".
    def _boom_runtime(_mh: Path):
        raise RuntimeError("verify exploded")

    monkeypatch.setattr(admin_mod, "load_config", _boom_runtime)
    with pytest.raises(MemDockError) as exc_rb_ok:
        restore_backup(mem_home, snap_name, target_kind="config", force=True)
    assert exc_rb_ok.value.code == ErrorCode.GUARD_FAILED.value
    assert "was rolled back" in exc_rb_ok.value.message

    # Verification failure where rollback write also fails reports "rollback FAILED".
    real_atomic_write = admin_mod._atomic_write_bytes
    write_calls = 0

    def _fail_rollback_write(path: Path, data: bytes) -> None:
        nonlocal write_calls
        write_calls += 1
        if write_calls == 2:
            raise OSError("disk full during rollback")
        real_atomic_write(path, data)

    monkeypatch.setattr(admin_mod, "_atomic_write_bytes", _fail_rollback_write)
    with pytest.raises(MemDockError) as exc_rb_fail:
        restore_backup(mem_home, snap_name, target_kind="config", force=True)
    assert exc_rb_fail.value.code == ErrorCode.GUARD_FAILED.value
    assert "rollback FAILED" in exc_rb_fail.value.message


def test_bind_hub_workspace_revalidates_under_lock_even_when_config_existed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mem_home = tmp_path / "memory_home"
    ws_existing = tmp_path / "ws_existing"
    ws_hub = tmp_path / "ws_hub"
    ws_existing.mkdir()
    ws_hub.mkdir()
    bind_workspace(mem_home, ws_existing, "proj", client="workbuddy", read_only=True)

    cfg_path = mem_home / "config.toml"
    initial_cfg_text = cfg_path.read_text(encoding="utf-8")
    real_lock = bind_mod.FileLock
    mutated = False
    mutation_action = ""

    class _RaceLock:
        def __init__(self, lock_path: Path, *args, **kwargs):
            self._inner = real_lock(lock_path, *args, **kwargs)

        def __enter__(self):
            nonlocal mutated
            self._inner.__enter__()
            if not mutated:
                mutated = True
                if mutation_action == "bind_collision":
                    cfg_path.write_text(
                        initial_cfg_text
                        + (
                            "\n[[bindings]]\n"
                            f"workspace = {_toml_str(str(canonical_path(ws_hub)))}\n"
                            'space_id = "hubcollide"\n'
                            "read_only = true\n"
                            'client = "workbuddy"\n'
                        ),
                        encoding="utf-8",
                        newline="\n",
                    )
                elif mutation_action == "remove_space":
                    cfg_path.write_text(
                        "read_only = true\n\n[profile]\nread_only = true\n",
                        encoding="utf-8",
                        newline="\n",
                    )
                elif mutation_action == "delete_config":
                    cfg_path.unlink()
            return self._inner

        def __exit__(self, exc_type, exc, tb):
            return self._inner.__exit__(exc_type, exc, tb)

    monkeypatch.setattr(bind_mod, "FileLock", _RaceLock)

    # Case A: config existed, ws_hub gets bound concurrently before lock -> INVALID_ARGUMENT.
    mutated = False
    mutation_action = "bind_collision"
    with pytest.raises(MemDockError) as exc_col:
        bind_hub_workspace(mem_home, ws_hub, client="workbuddy", allowed_spaces=["proj"])
    assert exc_col.value.code == ErrorCode.INVALID_ARGUMENT.value
    assert "already bound" in exc_col.value.message

    # Case B: config existed, allowed space removed concurrently before lock -> SPACE_UNBOUND.
    cfg_path.write_text(initial_cfg_text, encoding="utf-8", newline="\n")
    mutated = False
    mutation_action = "remove_space"
    with pytest.raises(MemDockError) as exc_sp:
        bind_hub_workspace(mem_home, ws_hub, client="workbuddy", allowed_spaces=["proj"])
    assert exc_sp.value.code == ErrorCode.SPACE_UNBOUND.value

    # Case C: config existed, config.toml deleted concurrently before lock with explicit allowed_spaces -> SPACE_UNBOUND.
    cfg_path.write_text(initial_cfg_text, encoding="utf-8", newline="\n")
    mutated = False
    mutation_action = "delete_config"
    with pytest.raises(MemDockError) as exc_del:
        bind_hub_workspace(mem_home, ws_hub, client="workbuddy", allowed_spaces=["proj"])
    assert exc_del.value.code == ErrorCode.SPACE_UNBOUND.value
    assert not cfg_path.exists()
