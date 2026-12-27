"""Tests for 5-state L0 lifecycle, zero-friction work guard, strict stale_active_l0, and Workbench sync."""

from __future__ import annotations

from datetime import date, timedelta
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import pytest

from memdock import cli
from memdock.bind import bind_workspace
from memdock.bundled import read_bundled_script
from memdock.cards import L0_VALID_LIFECYCLES
from memdock.config import load_config
from memdock.errors import ErrorCode, MemDockError
from memdock.index import ScanIndexBackend
from memdock.overview import run_dream_audit
from memdock.presets import get_preset
from memdock.server import _build_tool_definitions
from memdock.workbench.server import WorkbenchServer
from memdock.writer import MemoryWriter

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_SCRIPT = REPO_ROOT / "templates" / "guards" / "work_l0_guard.py"


def _run_guard(
    space_id: str,
    space_root: Path,
    card_path: Path,
    action: str,
    *,
    strict: bool = False,
) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        str(GUARD_SCRIPT),
        "--space-id",
        space_id,
        "--space-root",
        str(space_root),
        "--card",
        str(card_path),
        "--action",
        action,
    ]
    if strict:
        cmd.append("--strict")
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _http_json(
    port: int,
    method: str,
    path: str,
    *,
    token: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    headers = {
        "Host": f"127.0.0.1:{port}",
        "X-MemDock-Token": token,
    }
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
        headers["Origin"] = f"http://127.0.0.1:{port}"
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    elif method in {"POST", "PUT", "DELETE"}:
        headers["Origin"] = f"http://127.0.0.1:{port}"
    try:
        conn.request(method, path, body=payload, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        return resp.status, json.loads(raw) if raw else {}
    finally:
        conn.close()


def test_five_state_l0_lifecycle_schema_presets_and_moves(tmp_path: Path) -> None:
    """5-state L0 lifecycle works across schema, presets, index, and L0_Active/L0_Closed auto-moves."""
    assert L0_VALID_LIFECYCLES == frozenset(
        {"active", "on_hold", "support_on_demand", "closed", "archived"}
    )

    # MCP mem_write tool schema reflects all 5 lifecycle values
    tools = _build_tool_definitions("normal")
    write_tool = next(t for t in tools if t.name == "mem_write")
    lc_enum = write_tool.input_schema["properties"]["changes"]["properties"]["lifecycle"]["enum"]
    assert lc_enum == sorted(L0_VALID_LIFECYCLES)

    # Only work-projects guidance mentions on_hold / support_on_demand; general & office-daily stay lean
    wp = get_preset("work-projects")
    assert "on_hold" in wp.guidance("en") and "support_on_demand" in wp.guidance("en")
    assert "on_hold" in wp.guidance("zh") and "support_on_demand" in wp.guidance("zh")
    for lean_name in ("general", "office-daily"):
        lean = get_preset(lean_name)
        assert "on_hold" not in lean.guidance("en")
        assert "support_on_demand" not in lean.guidance("zh")

    mem_home = tmp_path / "mem_home"
    ws = tmp_path / "ws_work"
    ws.mkdir()
    bind_workspace(
        memory_home=mem_home,
        workspace=ws,
        space_id="work",
        preset="work-projects",
        read_only=False,
        client="antigravity",
    )
    cfg = load_config(mem_home)
    space_root = cfg.resolve_space_root("work")
    (space_root / "L0_Active").mkdir(parents=True, exist_ok=True)
    (space_root / "L0_Closed").mkdir(parents=True, exist_ok=True)

    backend = ScanIndexBackend(mem_home, config=cfg)
    writer = MemoryWriter(cfg, backend, host_approval_verified=True)

    # Create on_hold (with mixed case/spaces) -> normalized, stored in L0_Active, active in default mem_index
    r_hold = writer.write_card(
        "work",
        "create",
        layer="L0",
        changes={
            "title": "Paused Project",
            "lifecycle": " On_Hold ",
            "owner": "Lead A",
            "body": "## Current State\nAwaiting feedback.\n",
        },
        summary="create on_hold L0",
        evidence="test",
    )
    hold_card = backend.resolve("work", r_hold["id"])
    assert hold_card is not None
    assert hold_card.managed_dir == "L0_Active"
    assert hold_card.lifecycle == "on_hold"
    assert hold_card.is_active is True

    # Create support_on_demand -> stays in L0_Active, visible in default search
    r_sup = writer.write_card(
        "work",
        "create",
        layer="L0",
        changes={
            "title": "Post-Delivery Support",
            "lifecycle": "support_on_demand",
            "owner": "Lead B",
            "body": "## Current State\nOn-demand support only.\n",
        },
        summary="create support_on_demand L0",
        evidence="test",
    )
    sup_card = backend.resolve("work", r_sup["id"])
    assert sup_card is not None
    assert sup_card.managed_dir == "L0_Active"
    assert sup_card.lifecycle == "support_on_demand"
    assert sup_card.is_active is True

    # Create closed directly in split-dir space -> lands in L0_Closed
    r_closed = writer.write_card(
        "work",
        "create",
        layer="L0",
        changes={
            "title": "Already Closed",
            "lifecycle": "closed",
            "body": "## Current State\nDone.\n",
        },
        summary="create closed L0",
        evidence="test",
    )
    closed_card = backend.resolve("work", r_closed["id"])
    assert closed_card is not None
    assert closed_card.managed_dir == "L0_Closed"
    assert closed_card.is_active is False

    # Default search (active only) returns on_hold & support_on_demand, excludes closed
    page = backend.search("work", layer="L0", limit=10)
    by_id = {entry.id: entry for entry in page.items}
    assert set(by_id) == {r_hold["id"], r_sup["id"]}
    assert by_id[r_hold["id"]].status_summary == "on_hold"
    assert by_id[r_sup["id"]].status_summary == "support_on_demand"

    # Transition on_hold -> closed moves to L0_Closed; closed -> support_on_demand moves back to L0_Active
    u1 = writer.write_card(
        "work",
        "update",
        card_id=r_hold["id"],
        base_version=r_hold["version"],
        changes={"lifecycle": "closed"},
        summary="close paused project",
        evidence="test",
    )
    moved_closed = backend.resolve("work", r_hold["id"])
    assert moved_closed is not None
    assert moved_closed.managed_dir == "L0_Closed"
    assert moved_closed.is_active is False

    writer.write_card(
        "work",
        "update",
        card_id=r_hold["id"],
        base_version=u1["version"],
        changes={"lifecycle": "SUPPORT_ON_DEMAND"},
        summary="reopen as support_on_demand",
        evidence="test",
    )
    moved_back = backend.resolve("work", r_hold["id"])
    assert moved_back is not None
    assert moved_back.managed_dir == "L0_Active"
    assert moved_back.lifecycle == "support_on_demand"
    assert moved_back.is_active is True

    # Invalid lifecycle still rejected
    with pytest.raises(MemDockError) as exc_info:
        writer.write_card(
            "work",
            "create",
            layer="L0",
            changes={"title": "Bad State", "lifecycle": "paused", "body": "x"},
            summary="invalid lifecycle",
            evidence="test",
        )
    assert exc_info.value.code == ErrorCode.INVALID_ARGUMENT


def test_work_l0_guard_soft_warnings_and_strict_mode(tmp_path: Path) -> None:
    """work_l0_guard emits non-blocking [WARN] by default and escalates to exit 2 under --strict."""
    space_root = tmp_path / "space_work"
    for sub in ("L0_Active", "L0_Closed", "L1", "L2"):
        (space_root / sub).mkdir(parents=True, exist_ok=True)

    # 1) on_hold & support_on_demand in L0_Active with owner pass cleanly with 0 WARN
    for idx, lc in enumerate(("on_hold", "support_on_demand")):
        p = space_root / "L0_Active" / f"card_{idx}.md"
        p.write_text(
            "---\n"
            f"id: m_hold_{idx}\n"
            "title: Paused Item\n"
            "owner: Owner A\n"
            f"lifecycle: {lc}\n"
            "review_due: 2026-12-31\n"
            "updated: 2026-12-27\n"
            "---\n"
            "## 当前状态\n等待反馈。\n",
            encoding="utf-8",
        )
        res = _run_guard("work", space_root, p, "update")
        assert res.returncode == 0, res.stderr
        assert "[WARN]" not in res.stderr

    # 2) L0_Active missing owner + non-ISO review_due -> default WARN (exit 0), --strict ERROR (exit 2)
    p_missing = space_root / "L0_Active" / "missing_meta.md"
    p_missing.write_text(
        "---\n"
        "id: m_miss_l0\n"
        "title: Missing Owner\n"
        "lifecycle: active\n"
        "review_due: TBD\n"
        "updated: 2026-12-27\n"
        "---\n"
        "## 当前状态\n推进中。\n",
        encoding="utf-8",
    )
    res_soft = _run_guard("work", space_root, p_missing, "update")
    assert res_soft.returncode == 0
    assert "[WARN]" in res_soft.stderr
    assert "owner" in res_soft.stderr
    assert "review_due" in res_soft.stderr

    res_strict = _run_guard("work", space_root, p_missing, "update", strict=True)
    assert res_strict.returncode == 2
    assert "[ERROR]" in res_strict.stderr
    assert "owner" in res_strict.stderr
    assert "review_due" in res_strict.stderr

    # 3) Invalid calendar date in review_due (2026-02-31) caught as non-ISO
    p_bad_date = space_root / "L0_Active" / "bad_date.md"
    p_bad_date.write_text(
        "---\n"
        "id: m_bad_dt\n"
        "title: Bad Date\n"
        "owner: Owner A\n"
        "lifecycle: active\n"
        "review_due: 2026-02-31\n"
        "updated: 2026-12-27\n"
        "---\n"
        "## 当前状态\n推进中。\n",
        encoding="utf-8",
    )
    res_bad_dt = _run_guard("work", space_root, p_bad_date, "update")
    assert res_bad_dt.returncode == 0
    assert "review_due" in res_bad_dt.stderr

    # 4) Invalid lifecycle value -> always hard error (exit 2)
    p_bad_lc = space_root / "L0_Active" / "bad_lc.md"
    p_bad_lc.write_text(
        "---\n"
        "id: m_bad_lc\n"
        "title: Bad Lifecycle\n"
        "owner: Owner A\n"
        "lifecycle: paused\n"
        "updated: 2026-12-27\n"
        "---\n",
        encoding="utf-8",
    )
    res_bad_lc = _run_guard("work", space_root, p_bad_lc, "update")
    assert res_bad_lc.returncode == 2
    assert "invalid lifecycle" in res_bad_lc.stderr

    # 5) L0_Closed missing closure trio -> default WARN (exit 0), --strict ERROR (exit 2)
    p_closed_min = space_root / "L0_Closed" / "closed_min.md"
    p_closed_min.write_text(
        "---\n"
        "id: m_cl_min\n"
        "title: Closed Minimal\n"
        "lifecycle: closed\n"
        "updated: 2026-12-27\n"
        "---\n"
        "## 当前待办\n- [x] 完成\n",
        encoding="utf-8",
    )
    res_cl_soft = _run_guard("work", space_root, p_closed_min, "update")
    assert res_cl_soft.returncode == 0
    assert "closed_at" in res_cl_soft.stderr
    assert "closure_evidence" in res_cl_soft.stderr
    assert "support_trigger" in res_cl_soft.stderr

    res_cl_strict = _run_guard("work", space_root, p_closed_min, "update", strict=True)
    assert res_cl_strict.returncode == 2
    assert "[ERROR]" in res_cl_strict.stderr

    # Complete L0_Closed passes with 0 WARN even under --strict
    p_closed_full = space_root / "L0_Closed" / "closed_full.md"
    p_closed_full.write_text(
        "---\n"
        "id: m_cl_full\n"
        "title: Closed Complete\n"
        "lifecycle: closed\n"
        "closed_at: 2026-12-20\n"
        "closure_evidence: Acceptance sign-off\n"
        "support_trigger: Reopen if customer requests phase 2\n"
        "updated: 2026-12-27\n"
        "---\n",
        encoding="utf-8",
    )
    res_cl_full = _run_guard("work", space_root, p_closed_full, "update", strict=True)
    assert res_cl_full.returncode == 0, res_cl_full.stderr
    assert "[WARN]" not in res_cl_full.stderr

    # 6) L1 missing fact_status/evidence_status/project -> default WARN (exit 0), --strict ERROR (exit 2);
    #    L1 never enforces L0 todo rules.
    p_l1_min = space_root / "L1" / "fact_min.md"
    p_l1_min.write_text(
        "---\n"
        "id: m_l1_min\n"
        "title: Minimal Fact\n"
        "layer: L1\n"
        "validity: current\n"
        "updated: 2026-12-27\n"
        "---\n"
        "## 当前待办\n- [ ] 非法格式但在 L1 不检查\n",
        encoding="utf-8",
    )
    res_l1_soft = _run_guard("work", space_root, p_l1_min, "update")
    assert res_l1_soft.returncode == 0
    assert "fact_status" in res_l1_soft.stderr
    assert "evidence_status" in res_l1_soft.stderr
    assert "project/scope_id" in res_l1_soft.stderr

    res_l1_strict = _run_guard("work", space_root, p_l1_min, "update", strict=True)
    assert res_l1_strict.returncode == 2
    assert "[ERROR]" in res_l1_strict.stderr

    p_l1_full = space_root / "L1" / "fact_full.md"
    p_l1_full.write_text(
        "---\n"
        "id: m_l1_full\n"
        "title: Complete Fact\n"
        "layer: L1\n"
        "validity: current\n"
        "fact_status: confirmed\n"
        "evidence_status: confirmed\n"
        "scope_id: proj_alpha\n"
        "updated: 2026-12-27\n"
        "---\n",
        encoding="utf-8",
    )
    res_l1_full = _run_guard("work", space_root, p_l1_full, "update", strict=True)
    assert res_l1_full.returncode == 0, res_l1_full.stderr
    assert "[WARN]" not in res_l1_full.stderr

    # 7) L2 skipped completely
    p_l2 = space_root / "L2" / "ref.md"
    p_l2.write_text("---\nid: m_l2\ntitle: Ref\nlayer: L2\n---\nBody\n", encoding="utf-8")
    res_l2 = _run_guard("work", space_root, p_l2, "update", strict=True)
    assert res_l2.returncode == 0
    assert "[WARN]" not in res_l2.stderr


def test_dream_audit_strict_stale_dates_and_gentle_metadata_reminders(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """dream-audit uses strict business_fact_as_of -> updated (never mtime), skips on_hold/support_on_demand, and scopes metadata reminders."""
    mem_home = tmp_path / "mem_home"
    ws_work = tmp_path / "ws_work"
    ws_office = tmp_path / "ws_office"
    ws_work.mkdir()
    ws_office.mkdir()

    bind_workspace(
        memory_home=mem_home,
        workspace=ws_work,
        space_id="work",
        preset="work-projects",
        read_only=False,
        client="antigravity",
    )
    bind_workspace(
        memory_home=mem_home,
        workspace=ws_office,
        space_id="office",
        preset="office-daily",
        read_only=False,
        client="antigravity",
    )
    cfg = load_config(mem_home)
    work_root = cfg.resolve_space_root("work")
    office_root = cfg.resolve_space_root("office")

    today = date.today()
    old_date = (today - timedelta(days=45)).isoformat()
    recent_date = (today - timedelta(days=1)).isoformat()
    old_epoch = time.time() - 60 * 86400

    # 1) Active L0 with old business_fact_as_of, recent updated, and fresh mtime -> MUST be stale via business_fact_as_of
    (work_root / "L0" / "m_stale_asof.md").write_text(
        "---\n"
        "id: m_stale_asof\n"
        "title: Stale By Fact Date\n"
        "layer: L0\n"
        "owner: Alice\n"
        "lifecycle: active\n"
        f"business_fact_as_of: {old_date}\n"
        f"updated: {recent_date}\n"
        "---\n"
        "Maintenance edit should not hide stale business fact.\n",
        encoding="utf-8",
    )

    # 2) Active L0 with no business_fact_as_of, old updated, and fresh mtime -> MUST be stale via updated (never mtime)
    (work_root / "L0" / "m_stale_upd.md").write_text(
        "---\n"
        "id: m_stale_upd\n"
        "title: Stale By Updated\n"
        "layer: L0\n"
        "owner: Bob\n"
        "lifecycle: active\n"
        f"updated: {old_date}\n"
        "---\n"
        "No fact date; updated is old.\n",
        encoding="utf-8",
    )

    # 3) on_hold & support_on_demand with old business_fact_as_of -> MUST NOT appear in stale_active_l0
    (work_root / "L0" / "m_hold.md").write_text(
        "---\n"
        "id: m_hold\n"
        "title: On Hold Project\n"
        "layer: L0\n"
        "owner: Carol\n"
        "lifecycle: on_hold\n"
        f"business_fact_as_of: {old_date}\n"
        f"updated: {old_date}\n"
        "---\n",
        encoding="utf-8",
    )
    (work_root / "L0" / "m_support.md").write_text(
        "---\n"
        "id: m_support\n"
        "title: Support On Demand Project\n"
        "layer: L0\n"
        "owner: Dave\n"
        "lifecycle: support_on_demand\n"
        f"business_fact_as_of: {old_date}\n"
        f"updated: {old_date}\n"
        "---\n",
        encoding="utf-8",
    )

    # 4) Active L0 with neither business_fact_as_of nor updated (only old mtime) -> MUST NOT appear in stale_active_l0
    p_only_mtime = work_root / "L0" / "m_only_mtime.md"
    p_only_mtime.write_text(
        "---\n"
        "id: m_only_mtime\n"
        "title: No Dates At All\n"
        "layer: L0\n"
        "owner: Eve\n"
        "lifecycle: active\n"
        "---\n",
        encoding="utf-8",
    )
    os.utime(p_only_mtime, (old_epoch, old_epoch))

    # 5) Work-projects metadata reminders: active L0 missing owner, closed L0 missing closure trio,
    #    current L1 missing fields, historical L1 missing fields (ignored)
    (work_root / "L0" / "m_miss_owner.md").write_text(
        "---\n"
        "id: m_miss_owner\n"
        "title: Active Missing Owner\n"
        "layer: L0\n"
        "lifecycle: active\n"
        f"updated: {recent_date}\n"
        "---\n",
        encoding="utf-8",
    )
    (work_root / "L0" / "m_closed_miss.md").write_text(
        "---\n"
        "id: m_closed_miss\n"
        "title: Closed Missing Trio\n"
        "layer: L0\n"
        "lifecycle: closed\n"
        f"updated: {recent_date}\n"
        "---\n",
        encoding="utf-8",
    )
    (work_root / "L1" / "m_l1_miss.md").write_text(
        "---\n"
        "id: m_l1_miss\n"
        "title: Current L1 Missing Meta\n"
        "layer: L1\n"
        "validity: current\n"
        f"updated: {recent_date}\n"
        "---\n",
        encoding="utf-8",
    )
    (work_root / "L1" / "m_l1_hist.md").write_text(
        "---\n"
        "id: m_l1_hist\n"
        "title: Historical L1 Ignored\n"
        "layer: L1\n"
        "validity: historical\n"
        f"updated: {recent_date}\n"
        "---\n",
        encoding="utf-8",
    )

    # 6) Office-daily space: missing owner MUST NOT trigger missing_fields reminder,
    #    but non-ISO review_due DOES trigger non_date_review_due reminder
    (office_root / "L0" / "m_office_ok.md").write_text(
        "---\n"
        "id: m_office_ok\n"
        "title: Casual Office Note\n"
        "layer: L0\n"
        "lifecycle: active\n"
        f"updated: {recent_date}\n"
        "---\n",
        encoding="utf-8",
    )
    (office_root / "L0" / "m_office_due.md").write_text(
        "---\n"
        "id: m_office_due\n"
        "title: Office Non-Date Due\n"
        "layer: L0\n"
        "lifecycle: active\n"
        "review_due: next Friday\n"
        f"updated: {recent_date}\n"
        "---\n",
        encoding="utf-8",
    )

    audit = run_dream_audit(mem_home, stale_days=30)

    # Verify stale_active_l0
    stale_by_id = {item["id"]: item for item in audit["stale_active_l0"]}
    assert set(stale_by_id) == {"m_stale_asof", "m_stale_upd"}
    assert stale_by_id["m_stale_asof"]["date_source"] == "business_fact_as_of"
    assert stale_by_id["m_stale_asof"]["last_activity"] == old_date
    assert stale_by_id["m_stale_upd"]["date_source"] == "updated"
    assert stale_by_id["m_stale_upd"]["last_activity"] == old_date

    # Verify metadata_reminders
    reminders = audit["metadata_reminders"]
    rem_map = {(r["space_id"], r["id"], r["kind"]): r for r in reminders}
    assert ("work", "m_miss_owner", "missing_fields") in rem_map
    assert rem_map[("work", "m_miss_owner", "missing_fields")]["missing_fields"] == ["owner"]

    assert ("work", "m_closed_miss", "missing_fields") in rem_map
    assert rem_map[("work", "m_closed_miss", "missing_fields")]["missing_fields"] == [
        "closed_at",
        "closure_evidence",
        "support_trigger",
    ]

    assert ("work", "m_l1_miss", "missing_fields") in rem_map
    assert rem_map[("work", "m_l1_miss", "missing_fields")]["missing_fields"] == [
        "fact_status",
        "evidence_status",
        "project/scope_id",
    ]

    # Historical L1 and office-daily missing fields must NOT create noise
    assert ("work", "m_l1_hist", "missing_fields") not in rem_map
    assert ("office", "m_office_ok", "missing_fields") not in rem_map
    assert ("office", "m_office_due", "missing_fields") not in rem_map

    # Non-ISO review_due caught in office-daily too
    assert ("office", "m_office_due", "non_date_review_due") in rem_map
    assert rem_map[("office", "m_office_due", "non_date_review_due")]["review_due"] == "next Friday"

    # CLI text output mentions metadata_reminders
    rc = cli.main(["dream-audit", "--memory-home", str(mem_home)])
    assert rc == 0
    assert "metadata_reminders:" in capsys.readouterr().out


def test_workbench_supports_five_state_lifecycle_and_zero_friction_save_with_guard(
    tmp_path: Path,
) -> None:
    """Workbench saves on_hold/support_on_demand cards without blocking under work_l0_guard and exposes metadata_reminders."""
    mem_home = tmp_path / "mem_home"
    ws = tmp_path / "ws_work"
    ws.mkdir()
    bind_workspace(
        memory_home=mem_home,
        workspace=ws,
        space_id="work",
        preset="work-projects",
        read_only=True,
        with_l0_guard=True,
        client="antigravity",
    )

    server = WorkbenchServer(memory_home=mem_home, auto_shutdown=False)
    server.start_in_background()
    try:
        port = server.port
        token = server.token

        # Creating on_hold L0 without owner via Workbench must SUCCEED (soft warning only, never blocks UI save)
        st_create, created = _http_json(
            port,
            "POST",
            "/api/spaces/work/cards",
            token=token,
            body={
                "layer": "L0",
                "title": "Waiting On Review",
                "lifecycle": "on_hold",
                "body": "## 当前状态\n等待外部反馈。\n",
            },
        )
        assert st_create == 201, created
        card_id = created["id"]

        # Update to support_on_demand with non-ISO review_due -> still succeeds frictionlessly
        st_upd, updated = _http_json(
            port,
            "PUT",
            f"/api/spaces/work/cards/{card_id}",
            token=token,
            body={
                "base_version": created["version"],
                "lifecycle": "support_on_demand",
                "review_due": "待定",
            },
        )
        assert st_upd == 200, updated

        st_get, detail = _http_json(
            port,
            "GET",
            f"/api/spaces/work/cards/{card_id}",
            token=token,
        )
        assert st_get == 200
        assert detail["lifecycle"] == "support_on_demand"
        assert detail["status_summary"] == "support_on_demand"
        assert detail["is_active"] is True
        assert detail["extra_fields"]["review_due"] == "待定"

        # Dashboard audit radar exposes metadata_reminders (missing owner + non-ISO review_due)
        st_dash, dash = _http_json(port, "GET", "/api/dashboard", token=token)
        assert st_dash == 200
        reminders = dash["dream_audit"]["metadata_reminders"]
        kinds = {(r["id"], r["kind"]) for r in reminders}
        assert (card_id, "missing_fields") in kinds
        assert (card_id, "non_date_review_due") in kinds
        assert dash["dream_audit"]["stale_active_l0"] == []
    finally:
        server.shutdown()

    # Verify bundled frontend contains 5-state options, labels, metadata_reminders, and a11y/UX upgrades
    static_dir = REPO_ROOT / "src" / "memdock" / "workbench" / "static"
    app_js = (static_dir / "app.js").read_text(encoding="utf-8")
    styles_css = (static_dir / "styles.css").read_text(encoding="utf-8")
    index_html = (static_dir / "index.html").read_text(encoding="utf-8")
    for token_str in (
        'value="on_hold"',
        'value="support_on_demand"',
        "statusOnHold",
        "statusSupportOnDemand",
        "renderStatusBadge",
        "meta-kv",
        "auditMetadataReminders",
        "metadata_reminders",
        "date_source",
        "trapFocusInContainer",
        "aria-activedescendant",
        'aria-current", "page"',
    ):
        assert token_str in app_js
    assert "scroll-padding-top" in styles_css
    assert ".skip-link" in styles_css
    assert ".meta-kv" in styles_css
    assert 'id="skip-to-main"' in index_html
    assert 'aria-current="page"' in index_html

    # Bundled script matches template script
    assert read_bundled_script("work_l0_guard.py") == GUARD_SCRIPT.read_text(encoding="utf-8")
