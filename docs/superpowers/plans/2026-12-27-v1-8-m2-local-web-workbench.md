# MemDock V1.8 M2 (On-Demand Lightweight Local Web Workbench, Launcher & Docs Sync) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver MemDock V1.8 Milestone 2: a zero-dependency, on-demand local Web Workbench (`src/memdock/workbench/`) with invisible localhost security, single-instance reuse + F5-safe auto-shutdown, cross-platform one-click desktop shortcut launcher (`memdock ui` / `memdock-ui`), 5 Chinese-first office views (Dashboard, Memories, People, Digest & read-only Profile, Settings/Connect/Trash/Backups), end-to-end security & packaging verification, and full documentation + 4 EN/ZH light/dark architecture diagram synchronization for `0.5.0`.

**Architecture:** Build `src/memdock/workbench/` strictly on Python 3.11+ standard library (`http.server.ThreadingHTTPServer`, `importlib.resources`, `secrets`, `hmac`, `webbrowser`) serving a zero-build vanilla HTML/CSS/JS SPA bundled inside the wheel. All memory/people/digest/config mutations delegate to M1's transactional stores (`bypass_ai_read_only=True`, `people_access="read_write"`, `update_config_settings`) so MCP sessions hot-reload automatically via `mtime/inode` caches with zero daemon overhead when closed.

**Tech Stack:** Python 3.11+ stdlib (`http.server`, `importlib.resources`, `urllib.request`, `threading`, `secrets`, `hmac`, `webbrowser`), vanilla ES-module HTML/CSS/JS (zero external CDN, zero build tools), M1 MemDock core, `pytest>=8.0`, `uv build`.

**Spec:** `docs/superpowers/specs/2026-12-27-v1-8-workbench-and-workbuddy-design.md` *(Sections 5.3, 5.4, 6 M2, 7.3–7.4)*
**Prerequisite:** Complete V1.8 M1 (`docs/superpowers/plans/2026-12-27-v1-8-m1-workbuddy-and-office-core.md`).

## Global Constraints

- **Strictly 3 MCP tools** (`mem_index`, `mem_read`, `mem_write`) unchanged; NEVER mount HTTP inside `server.py` or expose any workbench/admin API via MCP.
- **Zero new runtime dependencies**: `[project].dependencies` stays `["mcp>=2.4.0,<3"]`; frontend has zero external CDN links (100% offline).
- **Invisible localhost security**: bind strictly `127.0.0.1:0` (`allow_reuse_address = False`, `daemon_threads = True`), enforce `Host` allowlist (`127.0.0.1:<port>` / `localhost:<port>`), enforce `X-MemDock-Token` via `hmac.compare_digest`, reject cross-site `Origin`/`Sec-Fetch-Site` on writes, emit strict `Content-Security-Policy` + `X-Content-Type-Options: nosniff` + `Cache-Control: no-store`, zero Raw HTML in Markdown preview, and collapse `<private>` blocks by default.
- **No workspace runtime pollution**: `workbench.json` & `workbench.lock` live strictly in `<MEMORY_HOME>/private/locks/` (never inside `in_repo` workspaces); `workbench.json` deleted on clean shutdown and created `0o600` on POSIX.
- **UTF-8 without BOM** across all Python, HTML, CSS, JS, and doc files; `tests/test_repo_hygiene.py` and `tests/test_bundled_sync.py` MUST stay green.
- **Doc & visual sync**: update EN/ZH README, `MANUAL.md`, `INSTALL_FOR_AGENTS.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `ACCEPTANCE_REPORT.md`, `pyproject.toml` (`0.5.0`), and regenerate & visually verify all 4 `docs/assets/architecture-{light,dark}.png` & `architecture-zh-{light,dark}.png`.

## Review Focus

1. **Browser F5 refresh vs `tab-close` shutdown race**: Pressing F5 fires `pagehide` -> `POST /api/tab-close` while keeping the same tab's `sessionStorage` token; the server must honor `tab_close_grace_seconds = 8` and cancel pending shutdown if `POST /api/heartbeat` arrives within the grace window, whereas clicking explicit `POST /api/shutdown` must stop immediately (~100ms) *(pinned in Task 1)*.
2. **DNS Rebinding, CSRF, Token Theft & Stored XSS**: Requests with spoofed `Host: evil.example:12345`, missing/wrong `X-MemDock-Token`, `Origin: https://evil.example`, `Sec-Fetch-Site: cross-site`, or card bodies containing `<script>alert(1)</script>` / `[x](javascript:alert(1))` must be rejected at HTTP layer or rendered strictly escaped with zero executable HTML *(pinned in Tasks 1 & 4)*.
3. **Empty / Uninitialized `<MEMORY_HOME>` boot**: Opening the Workbench before any `config.toml` exists must NOT crash with 500 `SPACE_UNBOUND`; `GET /api/dashboard` and `GET /api/settings` must cleanly report `initialized: false` so the UI shows the one-click "初始化默认个人办公空间" onboarding banner *(pinned in Task 2)*.
4. **Desktop shortcut safety & stale `workbench.json` recovery**: `create_desktop_shortcut` must refuse to overwrite any existing file lacking the `# memdock-workbench-shortcut` marker; launching when a stale dead-PID `workbench.json` remains must clean it up and start a fresh instance rather than failing or hanging *(pinned in Task 3)*.
5. **Wheel static-asset packaging & repo hygiene**: `uv build` wheel MUST bundle `memdock/workbench/static/{index.html,styles.css,app.js}` readable via `importlib.resources.files("memdock.workbench.static")`, and all static assets must pass `test_repo_hygiene.py` with zero BOM, zero external CDN URLs, and zero personal paths *(pinned in Tasks 4 & 5)*.

## File Structure

- **Create**:
  - `src/memdock/workbench/__init__.py` — public exports (`WorkbenchServer`, `launch_workbench`, `create_desktop_shortcut`).
  - `src/memdock/workbench/server.py` — `ThreadingHTTPServer` subclass, `Host`/`Origin`/Token/CSP security middleware, tab heartbeat + F5 grace-period lifecycle manager, and all `/api/*` REST handlers.
  - `src/memdock/workbench/launcher.py` — single-instance `workbench.json` + `workbench.lock` manager, browser opener (`/#token=...`), `main()` CLI entrypoint (`memdock-ui` / `memdock ui`), and cross-platform desktop shortcut generator (Windows `.vbs`, macOS `.command`, Linux `.desktop`).
  - `src/memdock/workbench/static/__init__.py` — package marker for `importlib.resources`.
  - `src/memdock/workbench/static/index.html` — zero-CDN offline SPA shell.
  - `src/memdock/workbench/static/styles.css` — clean light/dark adaptive office UI styles.
  - `src/memdock/workbench/static/app.js` — vanilla ES-module client (ZH/EN dictionary, `#token=` -> `sessionStorage` + `history.replaceState`, heartbeat/tab-close, safe Markdown + collapsed `<private>` renderer, 5 office views).
  - `tests/test_v18_workbench_server.py` — security middleware, lifecycle/F5 grace, and full `/api/*` CRUD/settings/setup/trash/backups/profile integration tests.
  - `tests/test_v18_workbench_launcher.py` — single-instance reuse, stale PID recovery, desktop shortcut generation & non-overwrite guard, CLI `memdock ui` / `memdock-ui`, static asset packaging & XSS/offline-CDN hygiene checks.
- **Modify**:
  - `src/memdock/profile.py` — add read-only `ProfileStore.read_profile_for_workbench() -> dict[str, Any]` returning active items, pending/stale items, and per-source validity without physical paths.
  - `src/memdock/cli.py` — wire `memdock ui` (and alias `memdock workbench`) subcommand.
  - `pyproject.toml` — add `memdock-ui = "memdock.workbench.launcher:main"` script entrypoint and bump version to `0.5.0` at release step.
  - Docs & visuals: `README.md`, `README.zh-CN.md`, `docs/MANUAL.md`, `docs/INSTALL_FOR_AGENTS.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/ACCEPTANCE_REPORT.md`, `docs/assets/architecture-{light,dark}.png`, `docs/assets/architecture-zh-{light,dark}.png`.

---

### Task 1: Workbench HTTP Core, Security Middleware & F5-Safe Heartbeat Lifecycle (`workbench/server.py`)

**Files:**
- Create: `src/memdock/workbench/__init__.py`
- Create: `src/memdock/workbench/server.py`
- Create: `tests/test_v18_workbench_server.py`

**Interfaces:**
- Consumes: `config.canonical_path`, `errors.MemDockError`.
- Produces:
  - `workbench/server.py`:
    - `WorkbenchServer(memory_home: Path, *, token: str | None = None, auto_shutdown: bool = True, startup_grace_seconds: float = 120.0, tab_close_grace_seconds: float = 8.0, idle_timeout_seconds: float = 60.0)`:
      - Properties: `port: int`, `token: str`, `url: str` (`http://127.0.0.1:<port>/#token=<token>`), `base_url: str`.
      - Methods: `start_in_background() -> None`, `serve_forever() -> None`, `shutdown() -> None`.
    - Security rules enforced on every request:
      - `Host` must equal `127.0.0.1:<port>` or `localhost:<port>` else `403`.
      - All `/api/*` require `X-MemDock-Token` matching `self.token` via `hmac.compare_digest` else `401`.
      - `POST`/`PUT`/`DELETE` reject non-matching `Origin` and `Sec-Fetch-Site: cross-site` with `403`; never emit `Access-Control-Allow-Origin`.
      - All responses include strict `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`.
    - Endpoints implemented in this task: `GET /`, `GET /static/<filename>`, `GET /api/ping`, `POST /api/heartbeat`, `POST /api/tab-close`, `POST /api/shutdown`.
    - Error JSON format: `{"error": {"code": str, "message": str, "details": dict}}` (attaching `exc.local_diagnostics` into `details["diagnostics"]` when present; zero secret echo).

- [ ] **Step 1: Write failing tests in `tests/test_v18_workbench_server.py`** covering:
  - Server binds `127.0.0.1:<ephemeral_port>` (`port > 0`); `GET /api/ping` with valid `X-MemDock-Token` returns `200 {"ok": True, "pid": ...}` plus strict `Content-Security-Policy` & `Cache-Control: no-store` headers and zero `Access-Control-Allow-Origin`.
  - Spoofed `Host: evil.example:9999` returns `403`; missing/wrong `X-MemDock-Token` returns `401`; `POST /api/heartbeat` with `Origin: https://evil.example` or `Sec-Fetch-Site: cross-site` returns `403`.
  - F5 refresh simulation (short timers: `tab_close_grace_seconds=0.4`, `idle_timeout_seconds=2.0`): `POST /api/heartbeat` (`tab_id="t1"`) -> `POST /api/tab-close` (`tab_id="t1"`) -> within `0.15s` new `POST /api/heartbeat` (`tab_id="t2"`) cancels shutdown and server stays alive; subsequent `POST /api/tab-close` (`tab_id="t2"`) with no reconnect triggers clean shutdown within `~1.0s`.
  - Explicit `POST /api/shutdown` shuts down server immediately (`<0.5s`) even while tabs are active.
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbench_server.py -v`
  Expected: FAIL (`ModuleNotFoundError: memdock.workbench`).
- [ ] **Step 3: Implement `WorkbenchServer` security middleware, static-file serving hook, and lifecycle endpoints in `src/memdock/workbench/server.py` and `src/memdock/workbench/__init__.py`**
- [ ] **Step 4: Run tests to verify GREEN**
  Run: `uv run pytest tests/test_v18_workbench_server.py -v`
  Expected: PASS.
- [ ] **Step 5: Commit**
  `git add -- src/memdock/workbench/__init__.py src/memdock/workbench/server.py tests/test_v18_workbench_server.py; git commit -m "feat(v1.8): add local workbench HTTP core, security middleware, and F5-safe lifecycle"`

---

### Task 2: Complete Workbench REST API & Read-Only Profile Helper (`workbench/server.py` + `profile.py`)

**Files:**
- Modify: `src/memdock/profile.py`
- Modify: `src/memdock/workbench/server.py`
- Modify: `tests/test_v18_workbench_server.py`

**Interfaces:**
- Consumes:
  - `admin.py`: `doctor`, `unlock_stale_locks`, `unfreeze_hub`, `list_trash`, `restore_trash`, `list_backups`, `restore_backup` (including M1 `target_kind="config"`).
  - `overview.py`: `build_overview`, `run_dream_audit`, `write_catalog_md`.
  - `cards.py` / `index.py` / `writer.py`: `scan_space_cards`, `load_card`, `find_private_ranges`, `strip_private_blocks`, `ScanIndexBackend`, `MemoryWriter.write_card(..., bypass_ai_read_only=True, people_access="read_write")`.
  - `people.py` / `digest.py`: `PeopleStore` (`search_people`, `read_person(allowed_spaces=all_spaces)`, `write_person(..., bypass_ai_read_only=True)`), `DigestStore` (`search_digests`, `read_digest`, `write_digest(..., bypass_ai_read_only=True)`).
  - `bind.py`: `update_config_settings`, `inspect_missing_write_policy_bindings`, `ensure_default_office_space`, `build_client_global_snippets`.
  - `presets.py`: `list_presets`.
  - `workbench/launcher.py`: `create_desktop_shortcut` (wired via late import or callback so Tasks 2 & 3 stay clean).
- Produces:
  - `profile.py`: `ProfileStore.read_profile_for_workbench() -> dict[str, Any]` returning `{"exists": bool, "title": str, "updated": str | None, "version": str | None, "active_items": [...], "pending_items": [...]}` (each item carries `item_id`, `text`, `confirmed`, and `sources`: `[{"space_id", "card_id", "card_version", "valid"}]`, zero host paths).
  - `workbench/server.py` full `/api/*` surface per Spec §5.3.4:
    - `GET /api/dashboard` (handles uninitialized empty `<MEMORY_HOME>` gracefully with `initialized: False`)
    - `POST /api/ops/unlock`, `POST /api/ops/unfreeze`, `POST /api/ops/write-catalog`
    - `GET /api/spaces/<space_id>/cards`, `GET /api/spaces/<space_id>/cards/<card_id>`, `POST /api/spaces/<space_id>/cards`, `PUT /api/spaces/<space_id>/cards/<card_id>`, `DELETE /api/spaces/<space_id>/cards/<card_id>`
    - `GET /api/people`, `GET /api/people/<person_id>`, `POST /api/people`, `PUT /api/people/<person_id>`, `DELETE /api/people/<person_id>`
    - `GET /api/digests`, `GET /api/digests/<digest_id>`, `POST /api/digests`, `PUT /api/digests/<digest_id>`, `DELETE /api/digests/<digest_id>`
    - `GET /api/profile` (read-only; `POST`/`PUT`/`DELETE /api/profile` return `405`)
    - `GET /api/settings`, `PUT /api/settings`
    - `POST /api/setup/office-default`, `GET /api/setup/snippets`, `POST /api/setup/shortcut`
    - `GET /api/trash`, `POST /api/trash/restore`, `GET /api/backups`, `POST /api/backups/restore`

- [ ] **Step 1: Write failing integration tests in `tests/test_v18_workbench_server.py`** covering:
  - Uninitialized empty `tmp_path` memory home: `GET /api/dashboard` returns `200` with `initialized=False`; `POST /api/setup/office-default` creates `office` space; subsequent `GET /api/dashboard` returns `initialized=True` and lists `office`.
  - Full card lifecycle on an AI `read_only=True` space (`POST` create with `<private>` block + `people` link -> `GET` list has redacted snippet -> `GET` detail exposes `private_line_ranges` & `base_version` -> `PUT` with stale `base_version` returns `409 VERSION_CONFLICT` -> `PUT` with valid `base_version` updates -> `PUT` with synthetic secret returns `400 SECRET_DETECTED` with zero echo -> `DELETE` moves to trash -> `POST /api/trash/restore` restores card cleanly).
  - External guard failure on `PUT` returns `400 GUARD_FAILED` with sanitized `error.details.diagnostics`.
  - Full `people` CRUD + cross-space `related_cards` backlinks on an AI `[people].read_only=True` store; full `digest` CRUD on `[digest].read_only=True`; `GET /api/profile` read-only payload (`PUT /api/profile` -> `405`).
  - `GET /api/settings` & `PUT /api/settings` toggle AI switches cleanly under `config.lock`, surface `missing_write_policy_bindings`, and `POST /api/backups/restore` restores `config/*.toml` snapshot; `POST /api/ops/unfreeze` clears `FROZEN`; path-traversal card/backup IDs (`../secret`) return `400`.
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbench_server.py -v`
  Expected: FAIL (`404` / missing `read_profile_for_workbench`).
- [ ] **Step 3: Implement `ProfileStore.read_profile_for_workbench()` in `src/memdock/profile.py` and all `/api/*` handlers in `src/memdock/workbench/server.py`**
- [ ] **Step 4: Run focused + regression tests**
  Run: `uv run pytest tests/test_v18_workbench_server.py tests/test_profile.py -v`
  Expected: PASS.
- [ ] **Step 5: Commit**
  `git add -- src/memdock/profile.py src/memdock/workbench/server.py tests/test_v18_workbench_server.py; git commit -m "feat(v1.8): implement workbench REST API and read-only profile preview"`

---

### Task 3: Single-Instance Launcher, Desktop Shortcut Generator & `memdock ui` Entrypoint (`workbench/launcher.py` + `cli.py` + `pyproject.toml`)

**Files:**
- Create: `src/memdock/workbench/launcher.py`
- Modify: `src/memdock/workbench/__init__.py`
- Modify: `src/memdock/workbench/server.py` (wire `POST /api/setup/shortcut`)
- Modify: `src/memdock/cli.py` (wire `memdock ui` / `memdock workbench`)
- Modify: `pyproject.toml` (add `memdock-ui = "memdock.workbench.launcher:main"`)
- Create: `tests/test_v18_workbench_launcher.py`

**Interfaces:**
- Consumes: `workbench/server.py` (`WorkbenchServer`), `writer.py` (`FileLock`, `_is_pid_alive`, `_atomic_write_bytes`), `config.py` (`resolve_memory_home`, `canonical_path`), `adapters.py` (`resolve_python_executable`).
- Produces:
  - `workbench/launcher.py`:
    - `create_desktop_shortcut(memory_home: Path, *, target_dir: Path | None = None, platform_name: str | None = None, python_exe: Path | None = None) -> dict[str, Any]`: generates Windows `.vbs` (`pythonw.exe` preferred, `python.exe` fallback, zero console window), macOS `.command` (`0o755`), or Linux `.desktop` (`Terminal=false`) containing `# memdock-workbench-shortcut` (VBScript comment `' memdock-workbench-shortcut` on Windows); refuses to overwrite existing files lacking that marker with `GUARD_FAILED`.
    - `launch_workbench(*, memory_home: Path | None = None, open_browser: bool = True, auto_shutdown: bool = True, install_shortcut: bool = False, shortcut_dir: Path | None = None, emit_json: bool = False, idle_timeout_seconds: float = 60.0) -> dict[str, Any]`:
      - Under `FileLock(<MEMORY_HOME>/private/locks/workbench.lock)` inspects `private/locks/workbench.json`:
        - If PID alive AND `GET /api/ping` with stored token succeeds -> reuses existing instance (`reused: True`), optionally opens browser, returns without spawning duplicate server.
        - Otherwise cleans stale `workbench.json`, starts `WorkbenchServer`, atomically writes `workbench.json` (`0o600` on POSIX), opens browser unless `open_browser=False`, and blocks until shutdown (deleting `workbench.json` in `finally`).
    - `main(argv: list[str] | None = None) -> int`: parses `--memory-home`, `--no-browser`, `--no-auto-shutdown`, `--install-shortcut`, `--shortcut-dir`, `--json`.
  - `cli.py`: registers `ui` and alias `workbench` delegating to `memdock.workbench.launcher.main`.

- [ ] **Step 1: Write failing tests in `tests/test_v18_workbench_launcher.py`** covering:
  - `create_desktop_shortcut` generates valid UTF-8 scripts for `platform_name="win32"` (`.vbs`, invokes `pythonw.exe` when present alongside `python.exe`), `"darwin"` (`.command`), and `"linux"` (`.desktop`, `Terminal=false`), all containing the MemDock marker; re-running overwrites MemDock's own shortcut idempotently; existing foreign file at target path raises `GUARD_FAILED` without modifying it.
  - Stale dead-PID `workbench.json` is automatically cleaned and replaced on launch; live running instance is reused (`reused=True`) when a second launcher call checks `workbench.json` + `/api/ping`.
  - Clean shutdown deletes `private/locks/workbench.json` leaving zero files inside any workspace.
  - `POST /api/setup/shortcut` (with explicit sandbox `target_dir`) creates shortcut and returns path + status; `memdock ui --help` exits `0`.
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbench_launcher.py -v`
  Expected: FAIL.
- [ ] **Step 3: Implement `src/memdock/workbench/launcher.py`, wire `POST /api/setup/shortcut`, register `memdock ui`/`workbench` in `src/memdock/cli.py`, and add `memdock-ui` in `pyproject.toml`**
- [ ] **Step 4: Run focused + CLI regression tests**
  Run: `uv run pytest tests/test_v18_workbench_launcher.py tests/test_v18_workbench_server.py tests/test_cli_and_import.py -v`
  Expected: PASS.
- [ ] **Step 5: Commit**
  `git add -- src/memdock/workbench/ src/memdock/cli.py pyproject.toml tests/test_v18_workbench_launcher.py; git commit -m "feat(v1.8): add single-instance workbench launcher, desktop shortcuts, and memdock ui"`

---

### Task 4: Zero-Dependency Offline SPA Frontend (`workbench/static/{index.html,styles.css,app.js}`)

**Files:**
- Create: `src/memdock/workbench/static/__init__.py`
- Create: `src/memdock/workbench/static/index.html`
- Create: `src/memdock/workbench/static/styles.css`
- Create: `src/memdock/workbench/static/app.js`
- Modify: `tests/test_v18_workbench_launcher.py`

**Interfaces:**
- Consumes: all `/api/*` JSON contracts from Task 2; loaded via `importlib.resources.files("memdock.workbench.static")` by `workbench/server.py`.
- Produces:
  - Offline SPA with:
    - Token bootstrap: read `#token=` -> save in `sessionStorage` -> `history.replaceState(null, "", "/")` -> attach `X-MemDock-Token` on all `fetch` calls; 15s `POST /api/heartbeat` with per-tab `tab_id` + `pagehide` `keepalive` `POST /api/tab-close` + top-bar explicit `关闭工作台` button (`POST /api/shutdown`).
    - Language switcher: default Simplified Chinese (`zh`) with instant `EN` toggle (`zh`/`en` dictionary in `app.js`).
    - Safe Markdown previewer: HTML-escapes all text first (zero Raw HTML), allowlists only `http://`/`https://`/`mailto:` links, converts `[[m_xxxx]]`/`[[p_xxxx]]` to in-app navigation buttons, and renders `<private>...</private>` blocks as collapsed privacy panels (click to toggle reveal).
    - 5 office-oriented views per Spec §5.3.5:
      1. **总览与体检**（health/freeze/lock badges + one-click unlock/unfreeze + `dream-audit` clickable radar + catalog export + empty-home onboarding banner）
      2. **记忆与资料**（space selector + 「进行中待办 `L0` / 重要结论 `L1` / 参考归档 `L2`」filters + search + detail view + structured form editor hiding YAML frontmatter, blank-default `business_fact_as_of` + "今天核实" shortcut, visibility switch, people multi-select, preset extra fields, "设为私密段" button, collapsible raw Markdown preview, `VERSION_CONFLICT` draft-preserving modal, `SECRET_DETECTED` Chinese rule+line alert, soft-delete Undo toast）
      3. **人脉通讯录**（search + status filter + structured form + full cross-space `related_cards` clickable backlinks）
      4. **全局摘要与偏好画像**（`active`/`periodic` digest CRUD + read-only `user/profile.md` active/pending preview）
      5. **设置、接入与恢复**（clear "允许 AI 写入" switches with human-always-editable subtitle, `missing_write_policy_bindings` inline repair notice, **WorkBuddy / Antigravity / Codex** Tier-1 connect wizard with folded legacy clients, one-click default office space + copyable global snippets + desktop shortcut button, plus Trash one-click restore & Backups/Config restore with confirmation modal）.

- [ ] **Step 1: Write failing static-asset & contract tests in `tests/test_v18_workbench_launcher.py`** covering:
  - `importlib.resources.files("memdock.workbench.static")` yields `index.html`, `styles.css`, `app.js` as valid UTF-8 without BOM.
  - Zero external CDN URLs (`https://cdn.`, `unpkg.com`, `jsdelivr.net`, `fonts.googleapis.com`) and zero inline `<script>` / `onclick=` attributes (strict CSP compliance) across static assets.
  - `GET /`, `GET /static/styles.css`, `GET /static/app.js` from `WorkbenchServer` return `200` with matching MIME types (`text/html`, `text/css`, `application/javascript`) and strict `Content-Security-Policy` headers; unknown `/static/../secret` returns `404`/`400`.
  - `app.js` contains token bootstrap (`sessionStorage`, `history.replaceState`, `X-MemDock-Token`), heartbeat/tab-close (`/api/heartbeat`, `/api/tab-close`, `/api/shutdown`), HTML-escape guard, and `<private>` collapsed block handler.
- [ ] **Step 2: Run test to verify RED**
  Run: `uv run pytest tests/test_v18_workbench_launcher.py -k static -v`
  Expected: FAIL.
- [ ] **Step 3: Implement `static/__init__.py`, `index.html`, `styles.css`, and `app.js`**
- [ ] **Step 4: Run tests + repo hygiene + live browser smoke check**
  Run: `uv run pytest tests/test_v18_workbench_launcher.py tests/test_v18_workbench_server.py tests/test_repo_hygiene.py -v`
  Expected: PASS; then optionally inspect rendered UI in browser against an isolated temp sandbox to verify layout, Chinese labels, `<private>` collapse, and console-error-free execution.
- [ ] **Step 5: Commit**
  `git add -- src/memdock/workbench/static/ tests/test_v18_workbench_launcher.py; git commit -m "feat(v1.8): add zero-dependency offline SPA frontend for local workbench"`

---

### Task 5: Docs, 4 Architecture Diagrams, Packaging Verification & `0.5.0` Release Alignment

**Files:**
- Modify: `pyproject.toml` (version `0.5.0`)
- Modify: `README.md`, `README.zh-CN.md`
- Modify: `docs/MANUAL.md`, `docs/INSTALL_FOR_AGENTS.md`
- Modify: `SECURITY.md`, `CONTRIBUTING.md`
- Modify: `CHANGELOG.md`, `docs/ACCEPTANCE_REPORT.md`
- Regenerate & visually inspect: `docs/assets/architecture-light.png`, `docs/assets/architecture-dark.png`, `docs/assets/architecture-zh-light.png`, `docs/assets/architecture-zh-dark.png`

**Interfaces:**
- Consumes: completed M1 + M2 code and test results; `AGENTS.md` Doc Sync Checklist.
- Produces: synchronized public documentation, refreshed EN/ZH light/dark architecture diagrams reflecting V1.8 (WorkBuddy + Tier-1 office clients + on-demand local Web Workbench separated from MCP data plane), verified `uv build` wheel containing static assets, and clean `0.5.0` release metadata.

- [ ] **Step 1: Update public docs per `AGENTS.md` Doc Sync Checklist**
  - Refocus `README.md` and `README.zh-CN.md` on daily office + developer memory with Tier-1 **WorkBuddy / Antigravity / Codex** and on-demand **Local Web Workbench** (`memdock ui` / desktop shortcut), folding `claude-code` / `cursor` / `claude-desktop` / `generic` cleanly under compatibility `<details>` sections (keep all README image & repo links PyPI-compatible absolute GitHub URLs!).
  - Update `docs/MANUAL.md` and `docs/INSTALL_FOR_AGENTS.md` with WorkBuddy workspace & global-chat setup, `office-daily` preset, default personal office space, and on-demand Workbench guide.
  - Update `SECURITY.md` (supported `0.5.x` line, localhost workbench security boundary & human-vs-AI write semantics), `CONTRIBUTING.md`, `CHANGELOG.md`, `pyproject.toml` (`0.5.0`), and `docs/ACCEPTANCE_REPORT.md`.
- [ ] **Step 2: Regenerate and visually inspect all 4 architecture diagrams** (`docs/assets/architecture-{light,dark}.png`, `docs/assets/architecture-zh-{light,dark}.png`) using `read_file` to verify crisp typography, zero clipping, accurate V1.8 flow (MCP 3 tools vs offline on-demand Local Web Workbench, WorkBuddy/Antigravity/Codex, `config.lock`, externalized `private/`/`people/`/`user/`).
- [ ] **Step 3: Run full verification gate**
  - `uv sync --dev`
  - `uv run pytest -v` (full suite + `test_repo_hygiene.py` + `test_bundled_sync.py`)
  - `uv run memdock --version` (`memdock 0.5.0`)
  - `uv build` + inspect built `.whl` zip listing to verify `memdock/workbench/static/{index.html,styles.css,app.js}` and `memdock/bundled/*` are included cleanly.
- [ ] **Step 4: Commit**
  `git add -- pyproject.toml README.md README.zh-CN.md docs/ SECURITY.md CONTRIBUTING.md CHANGELOG.md; git commit -m "docs(v1.8): sync docs, architecture diagrams, and prepare v0.5.0"`
