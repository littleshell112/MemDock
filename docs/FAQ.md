# Frequently Asked Questions (FAQ)

**English** · [简体中文](./FAQ.zh-CN.md)

Back to [README](../README.md) · [Operator Manual](./MANUAL.md) · [Agent Install Runbook](./INSTALL_FOR_AGENTS.md)

---

## 1. How is MemDock different from a single `CLAUDE.md`, `AGENTS.md`, or `.cursorrules`?

| Dimension | `CLAUDE.md` / `AGENTS.md` / `.cursorrules` | MemDock |
| --- | --- | --- |
| **Role** | Static, repo-committed instructions for how to code in *this* repository | Dynamic, curated **long-term memory** (`L0` active status, `L1` durable facts, `L2` details) shared across tasks and sessions |
| **Git footprint** | Checked into the repository; mixes team conventions with personal notes | Default `external` mode keeps cards outside the repo and isolates client configs inside `.git/info/exclude` (`.gitignore` untouched) |
| **Cross-client sharing** | Fragmented across tool-specific filenames | One space + optional Hub mode shared via 3 MCP tools (`mem_index`, `mem_read`, `mem_write`) across WorkBuddy, Antigravity, Codex CLI, Claude Code, Cursor, Claude Desktop &amp; generic stdio |
| **Context cost &amp; scale** | Entire file is often stuffed into every prompt | Progressive retrieval: `mem_index` (~8-key compact index) → `mem_read(mode="outline")` → `mem_read(mode="section")` |
| **Write safety** | Manual edits or unchecked agent appends | Fail-closed `SECRET_DETECTED` scan (11 rules, zero echo), `base_version` optimistic locks, `private/backups/`, and recoverable `private/trash/` |

**Best practice:** Keep `CLAUDE.md` / `AGENTS.md` short for repository coding conventions and build commands. Store evolving decisions, project status, contacts, and personal working context in MemDock.

---

## 2. How is MemDock different from Obsidian MCP or a vector / cloud memory stack?

### vs. Obsidian MCP
- Obsidian MCP servers are great for exposing an existing personal vault, but they generally act as raw file/note gateways without MemDock's agent safety invariants.
- MemDock adds **fail-closed pre-write credential scanning (`SECRET_DETECTED`)**, **optimistic `base_version` locking**, **automatic pre-write backups (`private/backups/`)**, **recoverable soft-delete trash (`private/trash/`)**, **5-state L0 lifecycle management**, **isolation-aware `people/` backlinks**, and **`.git/info/exclude` team repo isolation** — and can still import your Obsidian vault read-only via `memdock import --from obsidian`.

### vs. Vector DB / Cloud-Hosted Agent Memory
- Vector stacks excel at semantic similarity search over millions of unstructured PDFs, transcripts, or tickets, but typically require Docker, an embedding service, API keys, or a hosted cloud account.
- MemDock requires **zero external infrastructure** (`mcp>=2.4.0,<3` only), stores plain auditable UTF-8 Markdown, keeps an in-memory `mtime` cache (~5 ms P95 warm query on a 154-card synthetic benchmark), and works 100% offline.
- **Honest boundary:** If you need million-document vector RAG or real-time multi-user cloud collaboration with RBAC, choose a vector database or hosted knowledge platform instead.

---

## 3. How do I sync MemDock across multiple devices?

MemDock does not bundle a proprietary cloud sync backend; you own the plain Markdown files and can choose the sync method that fits your privacy model:

1. **Private repo (`in_repo` mode):** Bind your solo/private repository with `--storage in-repo --memory-subdir .memdock`. Cards commit and push right alongside your project, while `private/{locks,backups,trash}`, `people/`, `user/{profile.md,digest/,catalog.md}`, and client configs stay external.
2. **External spaces (`~/.memdock/spaces/<space_id>/`):** Sync `~/.memdock/spaces/` (and optionally `people/` and `user/digest/`) using your own **private Git repo**, **Syncthing**, **iCloud / OneDrive / Dropbox**, or another encrypted drive.
3. **Important exclusions:** Always **exclude `private/locks/`** (including `workbench.json`, `workbench.lock`, `config.lock`, and `FROZEN`) from cross-device live syncing so lockfiles from one machine never block another. Avoid editing the exact same card simultaneously on two offline machines; if a conflict occurs, resolve it like any Markdown diff or recover the prior copy from `private/backups/`.
4. **Re-bind per machine:** Run `memdock init` on each machine so local paths, Python executable paths, and `.git/info/exclude` match that device's environment (never copy `config.toml` blindly if home directory paths differ across OSes).

---

## 4. How should I use the 5-state L0 lifecycle and the `work-projects` soft guard?

### 5-State L0 Lifecycle

| State | Directory | Included in default active search? | Triggers `stale_active_l0` audit? | When to use |
| --- | --- | --- | --- | --- |
| `active` | `L0_Active/` | Yes | Yes (uses `business_fact_as_of` first, then `updated`) | Live work requiring active follow-up |
| `on_hold` | `L0_Active/` | Yes | **No** | Paused waiting on external feedback, budget, or dependencies |
| `support_on_demand` | `L0_Active/` | Yes | **No** | Delivered projects remaining in reactive maintenance / Q&amp;A mode |
| `closed` | `L0_Closed/` | No | No | Completed with closure conclusion |
| `archived` | `L0_Closed/` | No | No | Superseded or historical record kept for reference |

Using `on_hold` and `support_on_demand` keeps delivered or paused items searchable without drowning your `dream-audit` or Workbench Audit Radar in noisy stale-item alerts.

### `work-projects` Soft Guard (`work_l0_guard.py`)
- By default, `memdock init --preset work-projects` does **not** install a guard at all.
- Opt in with `--with-l0-guard` when you want structured hygiene checks.
- **Default mode (recommended):** Missing recommended metadata (`owner`, `lifecycle`, `closed_at`/`closure_evidence`/`support_trigger`, L1 `fact_status`/`evidence_status`) and non-ISO `review_due` values emit **non-blocking `[WARN]` diagnostics (`exit 0`)**, so day-to-day capture stays frictionless. Hard structural invariants (e.g., unreadable UTF-8, path escaping space root, or exceeding open-todo caps) still fail with `exit 2`.
- **Strict mode (`--strict`):** Pass `--strict` in your configured `guard_command` only when you intentionally want missing recommended metadata and non-ISO `review_due` values to **block writes (`exit 2`)**.

---

## 5. Does MemDock ever send my memory to a third-party server or touch my global client configs?

- **No telemetry, no cloud, no hidden LLM calls.** Both the MCP server (`stdio`) and Local Web Workbench (`127.0.0.1:0`, zero external CDN) run strictly locally. Your AI client only sees the snippets/cards returned to its MCP tool calls.
- **No silent global config edits.** `memdock init` and `memdock hub --global-snippet` never edit global client files (such as Claude Desktop's global config or `~/.codex/config.toml`). For global chat, copy the ready-to-paste snippet from `memdock ui` → **Settings &amp; Recovery** or `memdock hub --global-snippet`.
- **No `.gitignore` modifications.** Repo-local client files are ignored strictly inside `# >>> memdock managed >>>` in `.git/info/exclude`.

---

## 6. How does `memdock ui` relate to `read_only` switches?

AI write gates (`read_only` in `config.toml`, per-space `read_only`, `[people].read_only`, `[digest].read_only`) constrain **AI MCP calls only**. Direct human edits inside the on-demand Local Web Workbench (`memdock ui`) intentionally bypass those AI-only switches so you can pause AI writes without locking yourself out — while still running fail-closed `SECRET_DETECTED` scanning, `FileLock` / `config.lock`, `base_version` conflict checks, `FROZEN` sentinel protection, pre-write backups, and recoverable soft-delete trash.

---

## 7. Can I pause or completely uninstall MemDock cleanly?

- **Pause AI writes:** Set top-level `read_only = true` in `~/.memdock/config.toml` (or toggle it in `memdock ui` → **Settings &amp; Recovery**).
- **Restore an accidental change or deletion:** Use `memdock ui` → **Settings &amp; Recovery**, or run `memdock trash restore` / `memdock backups restore` offline.
- **Uninstall the CLI:** Run `uv tool uninstall memdock`. Your plain Markdown cards in `~/.memdock/` (or `<workspace>/.memdock/` in `in_repo` mode) remain completely intact and readable in any editor.
