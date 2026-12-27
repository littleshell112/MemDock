# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `0.5.x` | Yes |
| `< 0.5.0` | No |

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues.

Use [GitHub Security Advisories](https://github.com/littleshell112/MemDock/security/advisories/new) to report issues privately. Include:

- A clear description of the vulnerability and potential impact
- Steps to reproduce or a minimal proof of concept
- Affected version (`memdock --version`) and OS/Python environment

You can expect an acknowledgment within 7 days and coordinated disclosure once a fix is ready.

## Security Model & Boundaries

MemDock is a local-first stdio MCP server built around explicit safety invariants:

- **Minimal MCP surface**: Exposes exactly 3 tools (`mem_index`, `mem_read`, `mem_write`). Operational commands (`ui`, `overview`, `dream-audit`, `import`, `doctor`, `verify`, `trash`, `backups`, `unlock`, `unfreeze`) stay strictly offline in the human CLI.
- **On-Demand Local Web Workbench boundary (`memdock ui` / `memdock-ui`)**: Runs in a separate non-daemon process (never mounted inside `server.py`), binds strictly to `127.0.0.1:0` (`allow_reuse_address = False`, `daemon_threads = True`), enforces a `Host` allowlist (`127.0.0.1:<port>` / `localhost:<port>`), validates `X-MemDock-Token` via `hmac.compare_digest` (passed via URL fragment `#token=` and scrubbed with `history.replaceState`), rejects cross-site `Origin` and `Sec-Fetch-Site` on writes, emits strict `Content-Security-Policy` + `X-Content-Type-Options: nosniff` + `Cache-Control: no-store`, escapes all Markdown preview content with zero raw HTML (preventing stored XSS), and collapses `<private>` blocks by default. Runtime state (`workbench.json` and `workbench.lock`) lives strictly in `<MEMORY_HOME>/private/locks/` with `0o600` permissions on POSIX and is deleted on clean shutdown (auto-shutdown after idle or F5-safe 8s tab-close grace).
- **Human-vs-AI write semantics**: AI clients over MCP are constrained by `config.toml` `read_only` gates, `people_access`, and host approval policies. Direct human edits inside the Local Web Workbench pass `bypass_ai_read_only=True` and `people_access="read_write"` through the same transactional stores — still enforcing fail-closed `SECRET_DETECTED` scanning, `FileLock` / `config.lock`, optimistic `base_version` checks, `FROZEN` sentinel protection, pre-write backups, and recoverable trash.
- **Fail-closed pre-write secret scanning**: High-confidence credential patterns across 11 pure-stdlib rules are rejected with `SECRET_DETECTED` before any disk write or backup across business spaces, `people/`, and `user/digest/`, with zero matched secret echo (including inside code blocks and `<private>` tags).
- **Session capability & isolation boundaries**: `SessionCapabilities` enforces per-mode (`normal`, `hub`, `profile_curation`) space and entity permissions. In `normal` mode, `people/` access defaults to `none` and `related_cards` backlinks never leak unauthorized spaces. Cards default to `visibility: private`, and paragraph-level `<private>...</private>` blocks trigger anti-leak notices in `mem_read` and redaction in `mem_index` snippets.
- **Externalized global & runtime state**: `private/{locks,backups,trash}`, `people/`, and `user/{profile.md,digest/,catalog.md}` always live under `<MEMORY_HOME>` (default `~/.memdock`), even in `in_repo` mode.
- **Write safety**: Double-gate `read_only` checks in `config.toml`, optimistic `base_version` locking, pre-write snapshots (`private/backups/`), and recoverable soft-delete trash (`private/trash/`).
- **Workspace hygiene**: MemDock never modifies `.gitignore` or global client configs; repo-local ignore entries are managed solely inside `# >>> memdock managed >>>` in `.git/info/exclude`.

## Out of Scope / Non-Goals

- MemDock does not encrypt files at rest on your local filesystem; rely on OS disk encryption (FileVault, BitLocker, LUKS) for physical or multi-user protection.
- Pattern-based secret scanning targets high-confidence token formats and cannot catch arbitrary passwords or custom secret formats; avoid storing credentials in memory cards and reference environment variable names instead.
