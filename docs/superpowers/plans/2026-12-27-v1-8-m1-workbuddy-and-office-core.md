# MemDock V1.8 M1 (WorkBuddy Adapter, Default Office Space & Safe Config/Write Core) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver MemDock V1.8 Milestone 1: first-class WorkBuddy adapter (workspace + Hub + global snippet + auto-detection disambiguation), lightweight `office-daily` preset, generic default personal office space bootstrap (`<MEMORY_HOME>/workspaces/office`), human-vs-AI write-permission separation (`bypass_ai_read_only`), transactional `config.toml` updates under `private/locks/config.lock` (with `config` backup restore & missing `--write-policy` diagnostics), and local-only sanitized external guard diagnostics.

**Architecture:** Extend existing pure-stdlib modules (`config.py`, `presets.py`, `adapters.py`, `cli.py`, `errors.py`, `guards.py`, `writer.py`, `people.py`, `digest.py`, `bind.py`, `admin.py`) with zero new runtime dependencies and 100% backward compatibility across all 243 existing tests. Every MCP AI path remains strictly Fail-Closed; local human-interface hooks (`bypass_ai_read_only`, `local_diagnostics`, `update_config_settings`) are explicit opt-in primitives ready for M2's on-demand Local Web Workbench.

**Tech Stack:** Python 3.11+ stdlib (`json`, `pathlib`, `re`, `tomllib`, `subprocess`), existing MemDock core, `pytest>=8.0` via `uv run pytest` (or `uv run --no-sync pytest` on Windows when `.venv` is locked).

**Spec:** `docs/superpowers/specs/2026-12-27-v1-8-workbench-and-workbuddy-design.md` *(Sections 5.1, 5.2, 6 M1, 7.1–7.2)*

## Global Constraints

- **Strictly 3 MCP tools** (`mem_index`, `mem_read`, `mem_write`) and 8-key `IndexEntry` schema unchanged; `server.py` MUST NEVER pass `bypass_ai_read_only=True` or serialize `MemDockError.local_diagnostics`.
- **Zero new runtime dependencies**: `[project].dependencies` stays `["mcp>=2.4.0,<3"]`.
- **100% backward compatible**: keep all 6 existing `VALID_CLIENTS` values (`antigravity`, `codex`, `claude-desktop`, `claude-code`, `cursor`, `generic`) working; all 243 existing tests pass untouched.
- **Generic open-source hygiene**: zero hardcoded personal machine paths, usernames, private vault names, or personal local configs; all paths derive dynamically from `resolve_memory_home()` and `canonical_path()`.
- **Repo hygiene**: never modify `.gitignore` or user global client configs (`~/.codebuddy/.mcp.json`, etc.); never add `.codebuddy/` as a whole directory to `.git/info/exclude`.
- **UTF-8 without BOM** for all text reads/writes; never use `input()`; keep `bundled/` and `templates/` byte-identical.

## Review Focus

1. **WorkBuddy `.mcp.json` vs `.codebuddy/mcp.json` precedence and `claude-code` auto-detection collision**: When a workspace contains `.codebuddy/` (or `CODEBUDDY.md`) alongside `.mcp.json`, `_detect_workspace_clients` must detect `["workbuddy"]` — NEVER misclassifying it as `claude-code` or dual-detecting both; and if `.codebuddy/mcp.json` exists without `.mcp.json`, WorkBuddy adapter & `verify_client_alignment` must target `.codebuddy/mcp.json` without excluding `.codebuddy/` as a directory *(pinned in Task 2)*.
2. **MCP `GUARD_FAILED` anti-leak boundary preserved while surfacing local diagnostics**: External guard `stderr` (which may echo card text or paths) MUST NOT appear in `MemDockError.message` or `MemDockError.to_dict()` (existing `tests/test_guards_and_writer.py:644-659` stays green), while redacted, truncated `local_diagnostics` is populated on `MemDockError` for the local workbench *(pinned in Task 3)*.
3. **Human `bypass_ai_read_only=True` still enforces `FROZEN`, `FileLock`, `base_version`, `SECRET_DETECTED`, backups, and trash**: Bypassing AI `read_only` gates must NEVER disable credential scanning, optimistic locks, freeze sentinel, or `FORBIDDEN_SYSTEM_FIELDS`, and default `bypass_ai_read_only=False` keeps MCP strictly `READ_ONLY` *(pinned in Task 4)*.
4. **Shared `external` space `read_only` atomic sync without silent global flip**: Updating `space_read_only={"shared": False}` when two workspaces bind `"shared"` must atomically update both `[[bindings]]` (avoiding `_space_settings_signature` failure in `load_config()`), MUST NOT silently flip top-level `read_only`, and must detect legacy bindings missing `--write-policy` *(pinned in Task 5)*.
5. **Default personal office space idempotency & non-destructive behavior on existing `config.toml`**: Calling `ensure_default_office_space()` when `config.toml` already exists must preserve existing `[people]`/`[digest]`/`[profile]`/global switches and existing bindings, create `spaces/office/{L0,L1,L2}` (matching `MANAGED_DIR_TO_LAYER`), and never overwrite custom `office` settings on re-run *(pinned in Task 6)*.

## File Structure

- **Create**:
  - `tests/test_v18_workbuddy_and_core.py` — unit & integration tests for WorkBuddy adapter/disambiguation/verify, `office-daily` preset, `MemDockError.local_diagnostics`, `bypass_ai_read_only`, `config.lock` transactions + `config` backup restore, missing `--write-policy` detection, and `ensure_default_office_space()` + global client snippets.
- **Modify**:
  - `src/memdock/config.py` — add `"workbuddy"` to `VALID_CLIENTS` and export `TIER1_CLIENTS = ("workbuddy", "antigravity", "codex")`.
  - `src/memdock/presets.py` — add built-in `office-daily` preset (`topic`, `owner`, `review_due`, `source`).
  - `src/memdock/adapters.py` — implement `workbuddy` across `apply_client_adapter`, `apply_attached_hub_adapter`, `apply_standalone_hub_adapter`, `build_hub_snippet`, `verify_client_alignment`, plus helper `inspect_binding_write_policy(binding, memory_home, server_name, client)`.
  - `src/memdock/cli.py` — disambiguate `_detect_workspace_clients`, update `_planned_client_files` for `workbuddy`, add `memdock init --office-default` shortcut flag.
  - `src/memdock/errors.py` & `src/memdock/guards.py` — add non-MCP `MemDockError.local_diagnostics` populated with redacted, truncated external guard `stderr`.
  - `src/memdock/writer.py`, `src/memdock/people.py`, `src/memdock/digest.py` — add keyword-only `bypass_ai_read_only: bool = False`.
  - `src/memdock/bind.py` & `src/memdock/admin.py` — add `FileLock(private/locks/config.lock)` to all config-mutating functions, add `update_config_settings()`, `inspect_missing_write_policy_bindings()`, `ensure_default_office_space()`, `build_client_global_snippets()`, and extend `restore_backup(..., target_kind="config")`.

---

### Task 1: `workbuddy` Client Registry, `TIER1_CLIENTS` & `office-daily` Preset (`config.py` + `presets.py`)

**Files:**
- Modify: `src/memdock/config.py`
- Modify: `src/memdock/presets.py`
- Create: `tests/test_v18_workbuddy_and_core.py`

**Interfaces:**
- Consumes: existing `VALID_CLIENTS`, `SpacePreset`, `PRESETS`, `get_preset`, `list_presets`.
- Produces:
  - `config.py`: `VALID_CLIENTS` containing `"workbuddy"` alongside all 6 legacy clients; `TIER1_CLIENTS: tuple[str, ...] = ("workbuddy", "antigravity", "codex")`.
  - `presets.py`: `PRESETS["office-daily"]` with `allowed_extra_fields = ("topic", "owner", "review_due", "source")`, `default_l0_guard = False`, and EN/ZH `guidance`.

- [ ] **Step 1: Write failing tests in `tests/test_v18_workbuddy_and_core.py`** asserting:
  - `"workbuddy" in VALID_CLIENTS`, all 6 legacy clients remain in `VALID_CLIENTS`, and `TIER1_CLIENTS == ("workbuddy", "antigravity", "codex")`.
  - `load_config()` accepts `client = "workbuddy"`, `clients = ["workbuddy", "codex"]`, and `hub_clients = ["workbuddy"]`.
  - `get_preset("office-daily")` returns `allowed_extra_fields == ("topic", "owner", "review_due", "source")`, `default_l0_guard is False`, non-empty `guidance("en")` (ASCII/English) and `guidance("zh")` (Chinese).
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py -v`
  Expected: FAIL (`ImportError: TIER1_CLIENTS` / `Unknown preset 'office-daily'`).
- [ ] **Step 3: Implement changes in `src/memdock/config.py` and `src/memdock/presets.py`**
  Add `"workbuddy"` to `VALID_CLIENTS`, export `TIER1_CLIENTS`, and append `office-daily` to `_PRESET_LIST` in `presets.py`.
- [ ] **Step 4: Run focused + regression tests**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py tests/test_config_and_security.py tests/test_visibility_and_presets.py -v`
  Expected: PASS.
- [ ] **Step 5: Commit**
  `git add -- src/memdock/config.py src/memdock/presets.py tests/test_v18_workbuddy_and_core.py; git commit -m "feat(v1.8): register workbuddy client, TIER1_CLIENTS, and office-daily preset"`

---

### Task 2: WorkBuddy Adapter, Auto-Detection Disambiguation & Verification (`adapters.py` + `cli.py`)

**Files:**
- Modify: `src/memdock/adapters.py`
- Modify: `src/memdock/cli.py`
- Modify: `tests/test_v18_workbuddy_and_core.py`

**Interfaces:**
- Consumes: `config.py` (`VALID_CLIENTS`, `SpaceBinding`), `adapters.py` (`_upsert_mcp_json`, `ensure_git_exclude`, `_build_rules_markdown`, `build_hub_rules_markdown`, `build_hub_server_args`, `_check_server_args`, `_check_hub_server_args`).
- Produces:
  - `adapters.py`:
    - `_resolve_workbuddy_mcp_path(workspace: Path) -> tuple[Path, str]` returning `(abs_path, rel_posix)`: returns `.mcp.json` if `.mcp.json` exists; else `.codebuddy/mcp.json` if `.codebuddy/mcp.json` exists; else `.mcp.json`.
    - Full `client == "workbuddy"` branches in `apply_client_adapter`, `apply_attached_hub_adapter`, `apply_standalone_hub_adapter`, `build_hub_snippet`, and `verify_client_alignment`:
      - Writes `<workspace>/.codebuddy/rules/memdock.md` (standalone hub: `.codebuddy/rules/memdock-hub.md`) with frontmatter `description`, `alwaysApply: true`, `enabled: true`.
      - `.git/info/exclude` adds ONLY `[mcp_rel_posix, ".codebuddy/rules/memdock.md"]` (or `memdock-hub.md`) — NEVER `.codebuddy/`.
      - `verify_client_alignment` checks MCP JSON server args (and attached `memdock-hub` when `eff_attached_hub` is set) plus presence of `.codebuddy/rules/memdock.md`.
    - `inspect_binding_write_policy(binding: SpaceBinding, memory_home: Path, *, client: str | None = None) -> dict[str, Any]` returning `{"client": str, "checked": bool, "has_write_policy": bool | None, "write_policy": str | None, "config_rel_path": str | None}` for Antigravity, Codex, WorkBuddy, Claude Code, Cursor (and `checked=False` for `generic`/`claude-desktop`).
  - `cli.py`:
    - `_detect_workspace_clients(workspace)` detects `"workbuddy"` when `.codebuddy` or `CODEBUDDY.md` exists; detects `"claude-code"` when `CLAUDE.md` exists OR (`.mcp.json` exists AND neither `.codebuddy` nor `CODEBUDDY.md` exists).
    - `_planned_client_files(client, space_id, workspace=None)` supports `"workbuddy"` (using actual target MCP path when `workspace` is supplied).

- [ ] **Step 1: Write failing tests in `tests/test_v18_workbuddy_and_core.py`** covering:
  - `apply_client_adapter(..., client="workbuddy")` creates `.mcp.json` + `.codebuddy/rules/memdock.md` (with `alwaysApply: true`, `enabled: true`), preserves existing `mcpServers`, and excludes only `.mcp.json` and `.codebuddy/rules/memdock.md` (assert `.codebuddy/` is NOT in `.git/info/exclude`).
  - When `.codebuddy/mcp.json` pre-exists and `.mcp.json` does not, `apply_client_adapter`, `apply_attached_hub_adapter`, and `verify_client_alignment` all target `.codebuddy/mcp.json` cleanly.
  - `apply_standalone_hub_adapter` + `build_hub_global_snippet(..., client="workbuddy")` work and do not touch `~/.codebuddy/`.
  - `_detect_workspace_clients`: `.codebuddy/` + `.mcp.json` -> `["workbuddy"]` (NOT `claude-code`); `CODEBUDDY.md` + `.mcp.json` -> `["workbuddy"]`; standalone `.mcp.json` (no `.codebuddy`/`CODEBUDDY.md`) -> `["claude-code"]`; `.codebuddy/` + `CLAUDE.md` -> `["workbuddy", "claude-code"]`.
  - `inspect_binding_write_policy` returns `has_write_policy=False` for a `read_only=True` binding and `has_write_policy=True` (`write_policy="ask_delete_only"`) for a writable binding across `antigravity`, `codex`, `workbuddy`.
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py -v`
  Expected: FAIL.
- [ ] **Step 3: Implement WorkBuddy adapter branches, `inspect_binding_write_policy`, and `cli.py` detection/planning updates**
- [ ] **Step 4: Run focused + regression tests**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py tests/test_adapters.py tests/test_bind.py tests/test_cli_and_import.py tests/test_v16_features.py tests/test_v17_hub_cli_and_hooks.py -v`
  Expected: PASS (100% existing tests green).
- [ ] **Step 5: Commit**
  `git add -- src/memdock/adapters.py src/memdock/cli.py tests/test_v18_workbuddy_and_core.py; git commit -m "feat(v1.8): add workbuddy adapter, disambiguation, and write-policy inspection"`

---

### Task 3: Local-Only External Guard Diagnostics (`errors.py` + `guards.py`)

**Files:**
- Modify: `src/memdock/errors.py`
- Modify: `src/memdock/guards.py`
- Modify: `tests/test_v18_workbuddy_and_core.py`

**Interfaces:**
- Consumes: `secret_scan.redact_text`.
- Produces:
  - `errors.py`: `MemDockError(code, message, *, local_diagnostics: str | None = None)` — stores `self.local_diagnostics`; `to_dict()` remains strictly `{"error": {"code": self.code, "message": self.message}}` (NEVER exposes `local_diagnostics`).
  - `guards.py`: `run_external_guard(...)` keeps `MemDockError.message` identical (`External guard rejected the {action} operation (exit code {result.returncode}).`) and populates `local_diagnostics` with up to 3 non-empty lines from `result.stderr`, sanitized via `redact_text()` and truncated to 300 chars (`None` when stderr is blank).

- [ ] **Step 1: Write failing tests in `tests/test_v18_workbuddy_and_core.py`** covering:
  - External guard exiting non-zero with Chinese `[ERROR]` line + synthetic token (`"ghp_" + "A1" * 18`) in `stderr`: `exc.message` contains neither the message nor the token, `exc.to_dict()` has only `code` & `message` (no `local_diagnostics`), while `exc.local_diagnostics` contains the Chinese diagnostic line with the synthetic token redacted (`[REDACTED_SECRET]`) and length `<= 300`.
  - External guard exiting non-zero with empty `stderr` sets `exc.local_diagnostics is None`.
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py -k guard_diagnostics -v`
  Expected: FAIL (`TypeError` / `AttributeError: local_diagnostics`).
- [ ] **Step 3: Implement `local_diagnostics` in `src/memdock/errors.py` and populate it in `src/memdock/guards.py`**
- [ ] **Step 4: Run focused + existing security tests**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py tests/test_guards_and_writer.py -v`
  Expected: PASS (explicitly verifying `tests/test_guards_and_writer.py` anti-leak test passes untouched).
- [ ] **Step 5: Commit**
  `git add -- src/memdock/errors.py src/memdock/guards.py tests/test_v18_workbuddy_and_core.py; git commit -m "feat(v1.8): attach redacted local_diagnostics on external guard failures"`

---

### Task 4: Human-vs-AI Write Separation (`bypass_ai_read_only` in `writer.py`, `people.py`, `digest.py`)

**Files:**
- Modify: `src/memdock/writer.py`
- Modify: `src/memdock/people.py`
- Modify: `src/memdock/digest.py`
- Modify: `tests/test_v18_workbuddy_and_core.py`

**Interfaces:**
- Consumes: existing `MemoryWriter.write_card`, `PeopleStore.write_person`, `DigestStore.write_digest`.
- Produces:
  - `MemoryWriter.write_card(..., bypass_ai_read_only: bool = False)`
  - `PeopleStore.write_person(..., bypass_ai_read_only: bool = False)`
  - `DigestStore.write_digest(..., bypass_ai_read_only: bool = False)`
  - When `bypass_ai_read_only=False` (default, unchanged for all MCP callers): exact existing Fail-Closed behavior.
  - When `bypass_ai_read_only=True`: skips `is_space_writable()` / `is_people_writable()` / `is_digest_writable()` (and `extra_writable_gate` in `write_person`), while STILL enforcing `host_approval_verified`, `assert_not_frozen`, `FileLock`, `base_version`, `SECRET_DETECTED`, `FORBIDDEN_SYSTEM_FIELDS`, guards, pre-write backups, and recoverable trash.

- [ ] **Step 1: Write failing tests in `tests/test_v18_workbuddy_and_core.py`** covering:
  - With `global read_only=True`, space `read_only=True`, `[people].read_only=True`, `[digest].read_only=True`:
    - Default calls (`bypass_ai_read_only` omitted) raise `READ_ONLY` for space cards, people, and digests.
    - Calls with `bypass_ai_read_only=True` succeed for create/update/delete across all 3 stores (creating pre-write backups & trash entries), AND `write_card(..., people_access="read_write", bypass_ai_read_only=True)` links a person on a space whose `binding.people_access == "none"`.
    - Even with `bypass_ai_read_only=True`: `FROZEN` raises `FROZEN`, bad `base_version` raises `VERSION_CONFLICT`, synthetic secret raises `SECRET_DETECTED` (zero echo), and `host_approval_verified=False` raises `APPROVAL_UNVERIFIED`.
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py -k bypass_ai_read_only -v`
  Expected: FAIL (`TypeError: unexpected keyword argument 'bypass_ai_read_only'`).
- [ ] **Step 3: Add `bypass_ai_read_only: bool = False` cleanly to `writer.py`, `people.py`, and `digest.py`**
- [ ] **Step 4: Run focused + regression tests**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py tests/test_guards_and_writer.py tests/test_v17_people_and_digest.py tests/test_mcp_server.py tests/test_v17_hub_server.py -v`
  Expected: PASS.
- [ ] **Step 5: Commit**
  `git add -- src/memdock/writer.py src/memdock/people.py src/memdock/digest.py tests/test_v18_workbuddy_and_core.py; git commit -m "feat(v1.8): add opt-in bypass_ai_read_only for local human workbench writes"`

---

### Task 5: Transactional `config.lock` Settings Update & `config` Snapshot Restore (`bind.py` + `admin.py`)

**Files:**
- Modify: `src/memdock/bind.py`
- Modify: `src/memdock/admin.py`
- Modify: `tests/test_v18_workbuddy_and_core.py`

**Interfaces:**
- Consumes: `writer.FileLock`, `config.load_config`, `config.canonical_key`, `adapters.inspect_binding_write_policy`, `bind._render_config_toml`, `bind._backup_config_toml`, `bind._atomic_write_text`.
- Produces:
  - `bind.py`:
    - Wrap `config.toml` read-modify-write sections in `bind_workspace`, `bind_hub_workspace`, `attach_hub_to_workspace`, `bind_curation_workspace` with `FileLock(mem_home_canon / "private" / "locks" / "config.lock")`.
    - `inspect_missing_write_policy_bindings(memory_home: Path) -> list[dict[str, Any]]`: checks every writable binding across its clients (`binding.clients`) and reports entries where `has_write_policy is False` (including `space_id`, `workspace`, `client`, `config_rel_path`, `repair_command`).
    - `update_config_settings(memory_home: Path, *, global_read_only: bool | None = None, people_read_only: bool | None = None, digest_read_only: bool | None = None, profile_read_only: bool | None = None, space_read_only: dict[str, bool] | None = None, workspace_people_access: dict[str, str] | None = None) -> dict[str, Any]`: acquires `config.lock`, backs up `config.toml`, updates explicitly specified toggles WITHOUT silently flipping top-level `read_only`, atomically syncs `read_only` across ALL `[[bindings]]` sharing any `space_id` in `space_read_only`, writes atomically, verifies via `load_config()` (rolling back on error), and returns updated settings snapshot + `backup_file` + `missing_write_policy_bindings`.
  - `admin.py`:
    - Extend `restore_backup(..., target_kind: str = "space")` to accept `target_kind="config"` (validating `backup_filename` under `private/backups/config/*.toml`, acquiring `private/locks/config.lock`, saving pre-restore config backup, writing atomically to `config.toml`, verifying via `load_config()`, rolling back on failure).

- [ ] **Step 1: Write failing tests in `tests/test_v18_workbuddy_and_core.py`** covering:
  - Two workspaces bound to the same `external` `space_id="shared"`: `update_config_settings(..., space_read_only={"shared": False})` updates both bindings cleanly (`load_config()` succeeds), leaves `global_read_only=True` untouched (zero silent flip), creates a `private/backups/config/*.toml` backup, and updates `workspace_people_access` for one workspace without affecting the sibling workspace.
  - Invalid `space_id` or invalid `people_access` value raises `INVALID_ARGUMENT` / `SPACE_UNBOUND` with zero config mutation.
  - `inspect_missing_write_policy_bindings` flags a legacy `read_only=True` binding toggled to `read_only=False` whose `.mcp.json` / `.codex/config.toml` omits `--write-policy`, and returns `[]` once `--write-policy` is present.
  - `admin.restore_backup(mem_home, "config/<snap>.toml", target_kind="config", force=True)` restores previous `config.toml` under `config.lock`, rejects corrupted TOML snapshot with rollback, and refuses path traversal (`../...`).
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py -k "config_settings or restore_config" -v`
  Expected: FAIL.
- [ ] **Step 3: Implement `config.lock` wrapping, `inspect_missing_write_policy_bindings`, `update_config_settings` in `src/memdock/bind.py` and `target_kind="config"` in `src/memdock/admin.py`**
- [ ] **Step 4: Run focused + regression tests**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py tests/test_bind.py tests/test_admin.py tests/test_v17_overview_dream_and_admin.py -v`
  Expected: PASS.
- [ ] **Step 5: Commit**
  `git add -- src/memdock/bind.py src/memdock/admin.py tests/test_v18_workbuddy_and_core.py; git commit -m "feat(v1.8): add transactional config.lock settings update and config backup restore"`

---

### Task 6: Generic Default Personal Office Space & Client Global Snippets (`bind.py` + `cli.py`)

**Files:**
- Modify: `src/memdock/bind.py`
- Modify: `src/memdock/cli.py`
- Modify: `tests/test_v18_workbuddy_and_core.py`

**Interfaces:**
- Consumes: `config.py` (`resolve_memory_home`, `canonical_path`, `load_config`, `TIER1_CLIENTS`), `presets.py` (`get_preset("office-daily")`), `adapters.py` (`resolve_python_executable`, `build_hub_snippet`, `_render_codex_server_section`), `bind.py` (`build_hub_global_snippet`, `_render_config_toml`, `FileLock(config.lock)`).
- Produces:
  - `bind.py`:
    - `ensure_default_office_space(memory_home: Path, *, lang: str = "zh") -> dict[str, Any]`: creates `<MEMORY_HOME>/workspaces/office` & `<MEMORY_HOME>/spaces/office/{L0,L1,L2}` under `config.lock`; bootstraps `config.toml` if absent (`read_only=False`, `[profile].read_only=True`, `[people].read_only=False`, `[digest].read_only=False`), or appends `office` binding (`preset="office-daily"`, `storage_mode="external"`, `client="generic"`, `read_only=False`, `people_access="read_write"`) non-destructively if `config.toml` already exists; idempotent on repeat calls (returns `created: bool`, `space_id: "office"`, `workspace: str`, `space_root: str`, `config_bootstrapped: bool`).
    - `build_client_global_snippets(memory_home: Path, *, client: str = "workbuddy", mode: str = "office_rw", space_id: str = "office", lang: str = "zh", python_exe: Path | None = None) -> dict[str, Any]`:
      - `mode == "office_rw"`: builds copy-pasteable JSON (`workbuddy`/`antigravity`/`claude-desktop`/`claude-code`/`cursor`/`generic`) or TOML (`codex`) config pointing `--workspace <office_workspace> --write-policy ask_delete_only`, plus localized target-file instructions (`~/.codebuddy/.mcp.json`, `~/.codex/config.toml`, etc.) without mutating any global file.
      - `mode == "hub_ro"`: delegates to `build_hub_global_snippet(..., hub_read_only=True, dry_run=True)` plus localized paste instructions.
  - `cli.py`:
    - Support `memdock init --office-default [--memory-home ...] [--lang zh|en] [--json]` calling `ensure_default_office_space()` + emitting next-step guidance.

- [ ] **Step 1: Write failing tests in `tests/test_v18_workbuddy_and_core.py`** covering:
  - Fresh `tmp_path` memory home: `ensure_default_office_space()` creates `workspaces/office` and `spaces/office/{L0,L1,L2}` (no `L1_Facts`/`L2_Details`), writes valid `config.toml` with `office-daily` preset and `people_access="read_write"`, and second call is idempotent (`created=False`) without overwriting user toggles.
  - Existing `config.toml` with `work` space and `[people].read_only=True`: `ensure_default_office_space()` preserves `work` and `[people].read_only=True`, and appends `office` cleanly.
  - `build_client_global_snippets` for `workbuddy` (JSON), `codex` (TOML), and `antigravity` (JSON) in both `office_rw` and `hub_ro` modes produce parseable JSON/TOML, point to `memdock.server`, and leave global dirs untouched.
  - `memdock init --office-default --memory-home <tmp> --json` exits `0` and returns valid JSON payload.
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbuddy_and_core.py -k "office_default or global_snippets" -v`
  Expected: FAIL.
- [ ] **Step 3: Implement `ensure_default_office_space`, `build_client_global_snippets` in `src/memdock/bind.py` and `--office-default` in `src/memdock/cli.py`**
- [ ] **Step 4: Run full test suite & hygiene gate**
  Run: `uv run pytest -v`
  Expected: All 243 existing tests + all new V1.8 M1 tests PASS (0 failed), including `test_repo_hygiene.py` and `test_bundled_sync.py`.
- [ ] **Step 5: Commit**
  `git add -- src/memdock/bind.py src/memdock/cli.py tests/test_v18_workbuddy_and_core.py; git commit -m "feat(v1.8): add generic default personal office space and global client snippets"`
