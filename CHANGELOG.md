# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.5.2] - 2026-12-27

### Added
- **5-state L0 lifecycle (`cards.py`, `writer.py`, `server.py`, `presets.py`, `workbench/static/app.js`)**:
  - Extended `L0_VALID_LIFECYCLES` to `active`, `on_hold`, `support_on_demand`, `closed`, and `archived`.
  - `active`, `on_hold`, and `support_on_demand` remain in `L0_Active` and visible in default active search; only `closed` and `archived` auto-move to `L0_Closed`.
  - Normalized `lifecycle` / `validity` casing on writes and ensured `create` in split-directory spaces places directly-closed L0 cards into `L0_Closed`.
  - Updated `work-projects` preset guidance (EN/ZH) with concise 5-state usage guidance while keeping `general` and `office-daily` lean.
  - Updated Local Web Workbench with 5-state lifecycle dropdown/badges (`暂挂等待` / `On Hold`, `按需支持` / `On-Demand Support`) and subtle list badges for non-`active` L0 items.
- **Local Web Workbench UX, accessibility, and visual hierarchy polish (`src/memdock/workbench/static/{index.html,styles.css,app.js}`)**:
  - Upgraded light/dark `--text-muted` contrast ratios to exceed WCAG 2.2 AA (>= 4.5:1 across sidebar, canvas, and muted surfaces).
  - Added semantic status badges (`renderStatusBadge`) pairing color, status dot, and text across all 5 L0 lifecycles and L1 validities, plus distinct `.meta-kv` key-value pills separating structured metadata from `#tags` with overflow truncation disclosure.
  - Hardened keyboard & screen-reader ergonomics: modal and command-palette `Tab` focus traps with focus restoration on close, `aria-activedescendant` combobox wiring, `skip-to-main` link, `scroll-padding-top` to prevent sticky topbar focus occlusion, `aria-current="page"`, `aria-busy` on view loads, contextual badge `aria-label`s, `role="alert"`/`role="status"` toasts, `/` quick-search focus, `j`/`k` (and list `↑`/`↓`) item stepping, and <= 480px single-column responsive KPI fallback.
- **Zero-friction L0/L1 work guard & gentle `dream-audit` reminders (`bundled/work_l0_guard.py`, `templates/guards/work_l0_guard.py`, `overview.py`, `workbench/static/app.js`)**:
  - Extended `work_l0_guard.py` to support 5-state L0 lifecycles plus non-blocking `[WARN]` diagnostics by default for recommended L0/L1 metadata (`owner`, `lifecycle`, `closed_at`/`closure_evidence`/`support_trigger`, L1 `fact_status`/`evidence_status`/`project|scope_id`) and non-ISO `review_due`; added optional `--strict` flag to escalate those checks to blocking errors.
  - Added `metadata_reminders` to `memdock dream-audit` and Workbench Audit Radar (flagging non-ISO `review_due` on active cards, and missing `work-projects` metadata only in `work-projects` spaces).

### Changed
- **Stricter, lower-noise `stale_active_l0` detection (`overview.py`, `workbench/static/app.js`)**:
  - Limited `stale_active_l0` checks strictly to `lifecycle == "active"` L0 cards (excluding `on_hold` and `support_on_demand`).
  - Evaluated staleness from `business_fact_as_of` first, falling back to `updated`, and never using file `mtime`; attached `date_source` (`business_fact_as_of` or `updated`) to each item and displayed it in the Workbench Audit Radar.

## [0.5.1] - 2026-12-27

### Changed
- **Local Web Workbench UI & UX redesign (`src/memdock/workbench/static/{index.html,styles.css,app.js}`)**:
  - Replaced the generic admin palette with a warm editorial **Archival Ink & Warm Paper** design system (light warm stone paper + obsidian dark theme, themed selection/caret/scrollbars, `tabular-nums`, crisp `:focus-visible`, zero side-tab bars, and zero nested card shadows).
  - Replaced the 8-box dashboard grid with a balanced 4-column hairline metric strip (`Spaces`, `Active To-Dos`, `Conclusions & Archive`, `People & Digests`) and an asymmetric Audit Radar + Spaces / Health & Locks layout.
  - Added a `Ctrl/Cmd+K` Quick Command & Search Palette spanning spaces, memory cards, people, digests, and quick actions, plus `Ctrl/Cmd+S` save shortcuts in all editors.
  - Elevated reading and daily workflow ergonomics: auto-select first item on entry (eliminating blank detail panes), `72ch` editorial reading measure, styled Markdown task checkboxes (`- [ ]` / `- [x]`), clean prose list snippets, resolved person names on `[[p_xxxx]]` wikilink chips, localized Chinese card status labels, deterministic monogram avatars in People, in-flight save-button guards on People/Digest/Settings forms, and preserved unsaved AI-permission drafts when switching Connect Wizard client tabs.
- Refreshed live Web Workbench screenshots (`docs/assets/workbench-zh.png`, `docs/assets/workbench-en.png`), `README.md` / `README.zh-CN.md` alt text, `templates/config.example.toml` (`office-daily` / `[people]` / `[digest]` / `hub_clients`), and `pyproject.toml` PyPI keywords (`workbuddy`, `workbench`, `office`).

## [0.5.0] - 2026-12-27

### Added
- **On-Demand Lightweight Local Web Workbench (`memdock.workbench`, `memdock ui` / `memdock workbench` / `memdock-ui`)**:
  - Zero-dependency stdlib `ThreadingHTTPServer` bound strictly to `127.0.0.1:0` (`allow_reuse_address = False`, `daemon_threads = True`), never mounted inside `server.py` and zero background daemon when closed.
  - Invisible localhost security: `Host` allowlist (`127.0.0.1:<port>` / `localhost:<port>`), per-session `X-MemDock-Token` (`hmac.compare_digest`, handed off via `#token=` fragment and scrubbed by `history.replaceState`), cross-site `Origin` / `Sec-Fetch-Site` rejection on writes, strict `Content-Security-Policy` + `X-Content-Type-Options: nosniff` + `Cache-Control: no-store`, zero raw HTML XSS-safe Markdown preview, and collapsed-by-default `<private>` blocks.
  - Single-instance launcher (`workbench.json` + `workbench.lock` under `private/locks/`, `0o600` on POSIX, stale dead-PID recovery, clean removal on exit) and F5-safe auto-shutdown (`startup_grace_seconds = 120`, `tab_close_grace_seconds = 8`, `idle_timeout_seconds = 60`).
  - Cross-platform one-click desktop shortcut generator (`--install-shortcut`, `--shortcut-dir`): Windows `.vbs` (`pythonw.exe` + ASCII `ChrW()` Unicode-safe command encoding), macOS `.command`, and Linux `.desktop`, guarded by the `memdock-workbench-shortcut` marker to refuse overwriting unrelated files.
  - Zero-CDN offline vanilla ES-module SPA (`src/memdock/workbench/static/{index.html,styles.css,app.js}` bundled via `importlib.resources`), Chinese-first UI with instant EN toggle and auto/light/dark themes, featuring 5 office views: **Overview & Health** (KPIs, empty-home one-click onboarding, audit radar, unlock/unfreeze, `catalog.md` export), **Memories & Notes** (office-friendly L0/L1/L2 views, search, structured create/edit/conflict resolution/soft-delete), **People** (directory, alias/disambiguation editing, cross-space backlinks), **Digest & Profile** (editable `active`/`periodic` digests + read-only `user_profile` via `ProfileStore.read_profile_for_workbench()`), and **Settings & Recovery** (AI-only `read_only` toggles, Tier-1 copy-paste snippets, desktop shortcut install, trash & backup restore including `config/*.toml`).
- **WorkBuddy (Tencent) Dual-Mode Adapter & Tier-1 Office Positioning (`adapters.py`, `config.py`, `bind.py`, `cli.py`)**:
  - Added `workbuddy` client adapter supporting workspace `.mcp.json` (with precedence over `.codebuddy/mcp.json`) + `.codebuddy/rules/memdock.md`, standalone Hub (`.codebuddy/rules/memdock-hub.md`), attached read-only Hub, and `verify`/`doctor` alignment checks.
  - Promoted `TIER1_CLIENTS = ("workbuddy", "antigravity", "codex")` while preserving full compatibility with `claude-code`, `cursor`, `claude-desktop`, and `generic`.
  - Added `office-daily` preset (`topic`, `owner`, `review_due`, `source`) and `memdock init --office-default` bootstrapping a generic personal `office` space (`<MEMORY_HOME>/workspaces/office`, `external` mode, `people_access = "read_write"`, `[people]`/`[digest]` writable).
  - Added `build_client_global_snippets()` producing copy-paste global snippets (`office_rw` / `hub_ro`) without ever modifying user global client configs.
- **Transactional Config Safety & Human-vs-AI Write Separation (`bind.py`, `admin.py`, `writer.py`, `people.py`, `digest.py`)**:
  - Serialized `config.toml` mutations under `private/locks/config.lock` with automatic `private/backups/config/` snapshots and `update_config_settings()`.
  - Added programmatic `restore_backup(..., target_kind="config")` (exposed in the Workbench API) with pre-restore backup and `load_config()` rollback verification.
  - Added explicit `bypass_ai_read_only=True` keyword support on transactional stores so human-direct edits in the Local Web Workbench bypass AI-only `read_only` gates while still enforcing `SECRET_DETECTED`, `FileLock`, `base_version`, `FROZEN`, backups, and soft-delete trash.

### Changed
- Updated `pyproject.toml` and `src/memdock/__init__.py` fallback version to `0.5.0`; kept `[project].dependencies` strictly limited to `mcp>=2.4.0,<3`.
- Refocused `README.md`, `README.zh-CN.md`, `docs/MANUAL.md`, `docs/INSTALL_FOR_AGENTS.md`, `SECURITY.md`, `CONTRIBUTING.md`, `AGENTS.md`, and all 4 `docs/assets/architecture-*.png` diagrams on V1.8 daily office & developer memory, Tier-1 WorkBuddy / Antigravity / Codex, and the On-Demand Local Web Workbench.

## [0.4.1] - 2026-12-26

### Fixed
- **`memdock curate` read-only double-gate warning** (`bind.py`): When running `memdock curate --read-only false` while top-level `read_only = true` or `[profile].read_only = true` in `config.toml`, emit explicit `[WARN]` / `NEXT:` guidance and structured JSON fields (`profile_writable`, `profile_read_only_warning`, `warnings`, `next_steps`) without mutating `config.toml`; also warn when `--write-policy != "ask_all"` because `profile_curation` hooks always enforce `force_ask`, and align the Chinese curation rules header to `MemDock`.
- **Pipe delimiter splitting for imported people aliases and tags** (`importers.py`): Extend `_PEOPLE_ALIAS_SPLIT_RE` to include half-width `|` and full-width `｜` so `people-csv` and `people-markdown` split multi-value `aliases` and `tags` consistently for downstream `--link-people` resolution.
- **People verification status alignment** (`importers.py`, `people.py`, `adapters.py`, `server.py`, `templates/hub-plugin/rules/AGENTS.md`, `docs/MANUAL.md`):
  - Default imported `status` to `"verified"` when `status` is absent/blank and `identity_verified_as_of` is a standalone valid ISO date, while preserving explicit raw status values (including `待确认`/`待核验`/`unverified`/`inactive`) and keeping free-text extracted dates `"unverified"` with a `[WARN]`.
  - Keep `PeopleStore.write_person()` explicit (no silent status mutation outside host approval) and attach a `hint` when `identity_verified_as_of` is set without `status` on an `"unverified"` card.
  - Update EN/ZH Hub rules, the `hub-plugin` template, and the `hub` `mem_write` schema description to instruct setting `status='verified'` alongside `identity_verified_as_of`.

## [0.4.0] - 2026-12-26

### Added
- **Personal Hub Mode (`mode="hub"`) & unified `SessionCapabilities`** (`capabilities.py`, `server.py`, `bind.py`, `adapters.py`, `cli.py`):
  - Cross-space read-only overview over authorized spaces (`--allowed-spaces "*"` or explicit allowlist, `--exclude-spaces`, `--hub-read-only`) with composite logical IDs (`<space_id>/<card_id>`) and `space:` query filters while keeping strictly 3 MCP tools and the 8-key `IndexEntry` schema.
  - Three deployment modes via `memdock hub`: dedicated hub workspace (with `templates/hub-plugin/`), `--attach` (strictly read-only attached hub inside existing project configs, including single-plugin Antigravity hook alignment), and `--global-snippet` (read-only by default for non-project pure chat without mutating user global config files).
- **External People Relationship Store (`people.py`)**:
  - Always-external `<MEMORY_HOME>/people/p_<8hex>.md` store with immutable IDs, weighted search across `name`, `aliases` (nicknames & transcription homophones), `disambiguation`, `org`, `role`, and `status:inactive` lookup, fail-closed `SECRET_DETECTED` scanning, `<private>` redaction, and `private/locks/people.lock`.
  - Isolation-aware dynamic backlinks (`related_cards`, `related_cards_total`) strictly scoped to current session `allowed_spaces` (zero cross-space leakage in `normal` mode), plus incremental `people` reference validation on business cards (`writer.py`) and per-workspace `people_access` (`none` | `read_only` | `read_write`).
- **Global Digest Store (`digest.py`) & Offline Dream Audit (`overview.py`)**:
  - Always-external `<MEMORY_HOME>/user/digest/d_<8hex>.md` (`active` overwrite / `periodic` archive) surfaced alongside `user_profile` on empty `hub` `mem_index()` calls.
  - Offline CLI `memdock overview` (with `--write-catalog` generating redacted `<MEMORY_HOME>/user/catalog.md`) and strictly read-only `memdock dream-audit` (recent changes, overdue `review_due`, stale active L0, unverified people, fence-aware broken links, duplicate titles).
- **Multi-Source & Incremental Importers (`importers.py`, `migrate.py`, `cli.py`)**:
  - New `--from` formats: `notion` (32-hex ID stripping), `json`/`jsonl`, `memory-file` (fence-safe heading splitter with `--split-level`), `people-markdown` (template/index skipping), and `people-csv` (`utf-8-sig` → `utf-8` → `gb18030` auto-decoding, unknown columns preserved in body, multiline PEM secret detection).
  - Source-fingerprint idempotent sync (`imported_from`, `imported_source_hash` protected in `FORBIDDEN_SYSTEM_FIELDS`), cross-layer in-place `--update-existing` with pre-update backups and full atomic rollback, and fence-safe `--link-people` unique attachment with homonym reporting (`ambiguous_people_links`).
- **Admin Recovery & Security Hardening (`admin.py`, `bundled/mem_write_gate.py`)**:
  - `doctor` health checks for `people/` and `user/digest/` counts and duplicate IDs; `.meta.json` `entity_kind` trash restore and `backups restore --target-kind {space,people,digest}`.
  - Workspace-path pinning in `normal` mode preventing shared-space `people_access` privilege escalation; `mem_write_gate.py` extended with `--mode hub`, `--allow-read-only-server`, and `"force_ask"` enforcement on global entity writes even when `layer` is omitted.
  - Agent-assisted unstructured history migration guide in `docs/MANUAL.md` and `docs/INSTALL_FOR_AGENTS.md`.

### Changed
- `_render_config_toml()` in `bind.py` now preserves `[people]`, `[digest]`, `people_access`, and `hub_*` fields losslessly across `init`/`bind` updates and places root `bindings = []` cleanly before section tables.
- Reserved `space_id` validation on new bindings now blocks `people`, `digest`, and `profile` (alongside `private`), with `_derive_space_id()` auto-avoiding reserved folder names while keeping legacy configs backward compatible.

## [0.3.2] - 2026-12-23

### Added
- Centered bilingual README hero with adaptive light/dark SVG logo (`logo-light.svg` / `logo-dark.svg`), PyPI Downloads and GitHub Stars badges, in-page anchor navigation, and `demo.gif` preview.
- High-DPI static architecture diagrams (`architecture-{light,dark}.png`, `architecture-zh-{light,dark}.png`) replacing raw Mermaid blocks for clean GitHub and PyPI rendering.
- `CODE_OF_CONDUCT.md` (Contributor Covenant v2.1, aligned with `SECURITY.md` private reporting) and `.github/ISSUE_TEMPLATE/config.yml` routing Q&A and Show & Tell to GitHub Discussions.
- `Programming Language :: Python :: 3.13` classifier in `pyproject.toml` (verified on Python 3.13 locally and in CI).

### Changed
- Rewrote all image and repository document links in `README.md` and `README.zh-CN.md` to absolute `raw.githubusercontent.com` / `github.com/.../blob/main/` URLs for PyPI compatibility.
- Folded secondary client setups and verbose recovery CLI commands in both READMEs under `<details><summary>` sections.
- Optimized `.github/workflows/ci.yml`: added `paths-ignore` for docs/templates, `permissions: contents: read`, PR-only `concurrency` cancellation, and streamlined matrix (`ubuntu-latest` × `3.11`/`3.12`/`3.13`, `windows-latest` & `macos-latest` × `3.12`).

## [0.3.1] - 2026-12-23

### Added
- `--lang {en,zh}` option (default `en`) on `memdock init`, `memdock bind`, and `memdock curate` to control the language of generated workspace rule files.
- `-V` / `--version` flag on the top-level `memdock` CLI reading `memdock.__version__`.
- Bilingual homepage split: English `README.md` with architecture diagram, objective comparison table, and `README.zh-CN.md`.
- PyPI package metadata (PEP 639 license, keywords, classifiers, project URLs) and `.github/workflows/release.yml` for Trusted Publishing on `v*` tags.
- Open-source community files: `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, GitHub issue templates, and PR template.

### Changed
- Switched default generated workspace rules and reference templates (`templates/workspace-plugin/rules/AGENTS.md`, `templates/curation-plugin/rules/AGENTS.md`) to concise English; Chinese output remains available via `--lang zh`.
- Updated `templates/config.example.toml` to reflect the V1.6 contract (`storage_mode`, `memory_subdir`, `preset`, `client`).
- Updated `docs/MANUAL.md` and `docs/ACCEPTANCE_REPORT.md` for `0.3.1` and cleaned `.gitignore` comments.

## [0.3.0] - 2026-12-22

### Added
- **V1.6 security & provenance features (F1–F6)**:
  - Pure-stdlib pre-write secret scanner (`secret_scan.py`) covering 11 credential rules (`aws_access_key_id`, `github_token`, `gitlab_token`, `anthropic_api_key`, `openai_api_key`, `google_api_key`, `slack_token`, `stripe_live_key`, `http_auth_credential`, `db_uri_password`, `private_key_block`), failing closed with `SECRET_DETECTED` and zero secret echo.
  - Standard MCP `ToolAnnotations` on `mem_index`, `mem_read`, and `mem_write`.
  - Body-relative section line numbers (`start_line` / `end_line`, `line_count`) in `mem_read` alongside 1-hop `same_space_refs`.
  - Paragraph-level `<private>...</private>` block detection, anti-leak notices, and `mem_index` snippet redaction (keeping the strict 8-key schema).
  - MCP handshake `instructions`, self-describing `mem_write.changes` JSON schema, actionable validation errors, and card authoring conventions in generated rule files.
  - Zero-config `memdock init` with Git root detection, `space_id` slug derivation, multi-client marker detection, `--dry-run`, idempotent `already_bound` fast-path, `--link-rules`, ephemeral `uvx` cache rejection, and `docs/INSTALL_FOR_AGENTS.md`.
- Cross-device safe move fallback (`_safe_replace_file`) for `EXDEV` / `WinError 17`, incremental `.git/info/exclude` block merging, persisted `clients` list for multi-client alignment verification, `test_bundled_sync.py`, and repository `AGENTS.md`.

### Changed
- Aligned package dependency lower bound to `mcp>=2.4.0,<3` and unified `_SERVER_VERSION` with package metadata (`0.3.0`).
- Hardened `admin.list_backups` and `doctor().backup_count` to include `config/*.toml` snapshots.
- Updated `tests/test_repo_hygiene.py` to remove hardcoded personal tokens and scan for user paths, credentials, and optional `MEMDOCK_HYGIENE_EXTRA_PATTERNS`.

## [0.2.0] - 2026-12-21

### Added
- **V1.5 lightweight generalization & OSS readiness**:
  - Dual storage modes: `external` (default) and `in_repo` (`<workspace>/<memory_subdir>/`, default `.memdock`) with `private/{locks,backups,trash}` and `user/profile.md` always externalized under `<MEMORY_HOME>`.
  - Card-level `visibility` (`private` default / `shareable`) with anti-leak boundary notice in `mem_read`.
  - Built-in space presets (`general`, `work-projects`, `personal-life`, `investing`) and bundled scripts loaded via `importlib.resources` (`src/memdock/bundled/`).
  - Multi-client host adapters (`antigravity`, `codex`, `claude-code`, `cursor`, `claude-desktop`, `generic`) with managed `.git/info/exclude` entries.
  - Unified `memdock` CLI (`init`, `bind`, `curate`, `verify`, `doctor`, `trash`, `backups`, `unlock`, `unfreeze`, `import`, `serve`, `bench`) and read-only Markdown/Obsidian importer (`--from markdown|obsidian|legacy`).
  - Apache-2.0 `LICENSE`, cross-platform GitHub Actions CI (`ubuntu-latest`, `macos-latest`, `windows-latest` × Python `3.11`, `3.12`), and initial `README.md`.
