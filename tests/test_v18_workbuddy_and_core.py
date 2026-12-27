"""Tests for MemDock V1.8 M1: WorkBuddy adapter, office-daily preset, and core safety."""

from __future__ import annotations

from pathlib import Path
import re

from memdock.config import (
    TIER1_CLIENTS,
    VALID_CLIENTS,
    canonical_path,
    load_config,
)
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
