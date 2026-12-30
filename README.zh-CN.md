<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/logo-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/logo-light.svg">
  <img alt="MemDock Logo" src="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/logo-light.svg" width="76" height="76">
</picture>

<h1>MemDock</h1>

<p><b>纯 Markdown 只是底线 —— MemDock 解决的是跨 Claude Code / Cursor / Codex / Antigravity / WorkBuddy 共享、团队仓零 Git 污染，以及写入前 Fail-Closed 安全护栏。</b></p>

<p><a href="https://github.com/littleshell112/MemDock/blob/main/README.md">English</a> · <b>简体中文</b></p>

<p>
  <a href="https://github.com/littleshell112/MemDock/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/littleshell112/MemDock/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://pypi.org/project/memdock/"><img alt="PyPI" src="https://img.shields.io/pypi/v/memdock"></a>
  <a href="https://github.com/littleshell112/MemDock/blob/main/pyproject.toml"><img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-blue.svg"></a>
  <a href="https://github.com/littleshell112/MemDock/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/badge/License-Apache_2.0-blue.svg"></a>
  <a href="https://glama.ai/mcp/servers/littleshell112/MemDock"><img alt="MemDock MCP server – quality and maintenance score on Glama" src="https://glama.ai/mcp/servers/littleshell112/MemDock/badges/score.svg"></a>
  <a href="https://github.com/littleshell112/MemDock/stargazers"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/littleshell112/MemDock?style=flat&amp;logo=github"></a>
</p>

<p>
  <a href="#快速开始">快速开始</a> ·
  <a href="#效果展厅">效果展厅</a> ·
  <a href="#为什么选择-memdock">为什么选择</a> ·
  <a href="#对比">对比</a> ·
  <a href="#客户端接入">客户端接入</a> ·
  <a href="#常见问题">常见问题</a> ·
  <a href="#路线图">路线图</a>
</p>

</div>

> [!IMPORTANT]
> **`v0.5.2`（V1.8）最新亮点：** 按需启停本地 Web 工作台（`memdock ui`，零常驻、WCAG AA、`Ctrl/Cmd+K`）、5 态 L0 生命周期（`active` / `on_hold` / `support_on_demand` / `closed` / `archived`），以及无感 `work-projects` 软守卫（默认 `[WARN]` 不阻断写入，可选 `--strict`）。
> 一键升级：`uv tool upgrade memdock` · [更新日志](https://github.com/littleshell112/MemDock/blob/main/CHANGELOG.md#052---2026-12-27) · [常见问题](https://github.com/littleshell112/MemDock/blob/main/docs/FAQ.zh-CN.md)

---

## 效果展厅

<table align="center">
  <tr>
    <td width="50%" align="center" valign="top">
      <img alt="MemDock 演示：零配置绑定、mem_index 检索、密钥拦截与干净的 git status" src="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/demo.gif" width="100%">
      <br>
      <sub><b>30 秒零配置接入</b> —— 自动识别客户端标记、执行 <code>mem_index</code> 检索、拦截凭据并保持 <code>git status</code> 干净。</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <img alt="MemDock 本地轻量 Web 工作台（简体中文）：展示 5 态语义徽章、元数据胶囊、解析为真实姓名的关联人脉芯片、任务复选框与默认折叠私密块" src="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/workbench-zh.png" width="100%">
      <br>
      <sub><b>本地 Web Workbench 可视化管理</b> —— 零常驻 <code>127.0.0.1:0</code> 工作台，含 5 态徽章、人脉反链与绕过 AI 只读的人工直改。</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/architecture-zh-dark.png">
        <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/architecture-zh-light.png">
        <img alt="MemDock V1.8 多客户端 Hub 架构图：严格仅 3 个 MCP 工具与独立本机工作台共享 11 类写入前密钥扫描与原子提交护栏" src="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/architecture-zh-light.png" width="100%">
      </picture>
      <br>
      <sub><b>多客户端 Hub 架构</b> —— 严格 3 个 MCP 工具 + 独立本地工作台，共享同一套密钥扫描与原子提交闸门。</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <img alt="终端演示：SECRET_DETECTED 零回显拦截脱敏后的 GitHub Token、work_l0_guard.py 默认软告警与 --strict exit 2 对比以及干净的 git status" src="https://raw.githubusercontent.com/littleshell112/MemDock/main/docs/assets/secret-guardrail-demo.png" width="100%">
      <br>
      <sub><b>Fail-Closed 安全护栏</b> —— 11 条 <code>SECRET_DETECTED</code> 规则零回显拦截、软守卫（可选 <code>--strict</code>）与零 Git 污染。</sub>
    </td>
  </tr>
</table>

---

## 快速开始

### 方式一：粘贴一段 Prompt，让 AI Agent 自动安装、绑定并自检（推荐）

在任意项目目录或全局对话中，把下面这段话发给 Claude Code、Cursor、Codex CLI、Antigravity、WorkBuddy 或其它 MCP 客户端：

```text
请按 https://github.com/littleshell112/MemDock 中的 docs/INSTALL_FOR_AGENTS.md
执行安装（优先 uv tool install memdock，
备选 uv tool install git+https://github.com/littleshell112/MemDock），
在当前项目运行 memdock init --json 完成绑定（或运行
memdock init --office-default --json 初始化默认个人办公空间），
再执行 memdock doctor --json 自检，并告诉我何时重载 MCP 与如何启动 memdock ui。
```

### 方式二：手动安装（需要 Python 3.11+ 与 [`uv`](https://docs.astral.sh/uv/)）

```bash
# 1. 从 PyPI 安装 CLI、MCP 服务与本地轻量工作台
uv tool install memdock
# GitHub 备选：uv tool install git+https://github.com/littleshell112/MemDock

# 2. 初始化默认个人办公空间（~/.memdock/workspaces/office）
memdock init --office-default --json

#    —— 或绑定当前 Git / 项目仓库（自动识别客户端标记）
memdock init --dry-run --json
memdock init --json

# 3. 启动按需轻量本地 Web 工作台（可选 --install-shortcut 生成桌面快捷方式）
memdock ui --install-shortcut

# 4. 健康自检
memdock doctor --json
```

---

## 为什么选择 MemDock

MemDock 守住**三条硬承诺**，同时也坦诚写清自己的**适用边界**。

### 三条硬承诺

1. **零基础设施与无平台/模型锁定** —— 纯 UTF-8 Markdown 卡片（`L0` 当前状态、`L1` 长期事实、`L2` 详细资料）+ 内存 `mtime` 缓存索引（154 卡合成基准热查询 P95 约 5 ms）。单运行期依赖（`mcp>=2.4.0,<3`）：无需 Docker、无需外部数据库、无需登录、无需额外配置 LLM API Key、零外链 CDN。
2. **团队仓零 Git 污染** —— `external` 模式将卡片存放在仓库外的 `~/.memdock/spaces/<space_id>/`；客户端配置与规则文件仅写入 `.git/info/exclude` 内的 `# >>> memdock managed >>>` 托管块，绝不改动 `.gitignore` 或宿主全局配置。卡片默认 `visibility: private`，段落级 `<private>...</private>` 触发防外泄警示并在 `mem_index` snippet 中自动脱敏。
3. **写入前安全兜底** —— 11 条纯标准库凭据拦截规则在落盘前 Fail-Closed 拒绝（`SECRET_DETECTED`，**零匹配原文回显**，含代码块与 `<private>` 块），配合 `base_version` 乐观锁、自动写前快照（`private/backups/`）与可恢复回收站（`private/trash/`）。`memdock ui` 中的人工直改绕过 AI-only `read_only` 开关，但仍受全套安全护栏保护。

### 诚实边界（什么场景不适合 MemDock）

- **百万级文档语义向量检索（Vector RAG）** — MemDock 故意采用基于整理后 Markdown 的精确关键词、前缀、别名与 `mtime` 词法检索；如需对百万级 PDF 或工单做 Embedding 相似度检索，请选用专业向量数据库或 RAG 方案。
- **多人实时云端协同** — MemDock 没有云端后端、实时光标或企业级 RBAC 权限体系；如整个部门需多人在线协同编辑，请选用 Notion、Confluence 或云端记忆服务。
- **超出操作系统层面的静态文件加密** — 卡片设计为人类可直接阅读的纯 UTF-8 Markdown；物理设备或多人共用场景请依赖操作系统全盘加密（FileVault、BitLocker、LUKS）。

> MemDock 专注解决**个人与小团队的本地可审计、可版本化、跨 IDE 长期记忆**。

---

## 对比

与 `CLAUDE.md` / `.cursorrules` 及 Obsidian MCP 的深度差异见[完整 FAQ](https://github.com/littleshell112/MemDock/blob/main/docs/FAQ.zh-CN.md)。

| 维度 | MemDock | 单文件 `CLAUDE.md` / `.cursorrules` | 向量库 / 云端型记忆方案 | 极简纯 Markdown MCP |
| --- | --- | --- | --- | --- |
| **基础设施** | 单 Python 包（`mcp>=2.4.0,<3`）；纯 Markdown + `mtime` 缓存 | 仓库内静态文件 | 通常需向量库、Embedding、Docker 或云账号 | 轻量本地进程 |
| **跨客户端共享** | 一套空间 + Hub 跨 WorkBuddy、Antigravity、Codex、Claude Code、Cursor 共享 | 各工具规则分散割裂 | 依赖插件与 API Key | 通常需逐客户端手动配置 |
| **团队仓 Git 零污染** | `external` 默认外置；本地配置仅写 `.git/info/exclude` | 提交进仓库，个人与团队混杂 | 外置库不进仓，客户端隔离不一 | 常直接写入仓库目录 |
| **写入前密钥拦截** | Fail-Closed（11 条标准库规则，零回显，落盘前拦截） | 无 | 通常不内置 | 通常缺失 |
| **快照与可恢复回收站** | `private/backups/`、`private/trash/`、`base_version` 乐观锁 | 仅依赖 Git 历史 | 依赖外部数据库或平台策略 | 手动维护或 Git 历史 |
| **零常驻可视化 UI** | 按需 `memdock ui`（`127.0.0.1:0`，中文优先/中英切换，零 CDN，关页自停） | 纯文本编辑器 | 云端后台或常驻本地服务 | 仅能手改文件 |

### 双存储模式（`external` vs `in_repo`）

| 维度 | `external` *（默认）* | `in_repo` *（可选）* |
| --- | --- | --- |
| **适用场景** | 团队协作 Git 仓库与共享工作区 | 个人私有项目与独立仓库 |
| **卡片存放位置** | `~/.memdock/spaces/<space_id>/` | `<workspace>/.memdock/`（或自定义 `--memory-subdir`） |
| **对 Git 的影响** | 零污染：客户端配置隔离在 `.git/info/exclude` | 卡片随项目同步；客户端配置隔离在 `.git/info/exclude` |
| **运行态与全局数据** | `private/{locks,backups,trash}`、`people/`、`user/{profile.md,digest/,catalog.md}` 位于 `~/.memdock/` | **仍然外置**在 `~/.memdock/` —— 绝不污染仓库 Git 历史 |

---

## 客户端接入

MemDock 严格**仅暴露 3 个 MCP 工具**（`mem_index`、`mem_read`、`mem_write`），附带标准 `ToolAnnotations` 与握手 `instructions`。运维与 UI 命令（`ui`、`overview`、`dream-audit`、`doctor`、`verify`、`trash`、`backups`、`unlock`、`unfreeze`）严格离线。

| 层级 | 客户端 | 接入方式 |
| --- | --- | --- |
| **一等适配** | **WorkBuddy**（腾讯） | 工作区（优先复用 `.codebuddy/mcp.json`，否则 `.mcp.json`）与全局纯聊天片段 |
| **一等适配** | **Antigravity** | `.agents/plugins/` 自包含插件 + `mem_write_gate.py` 写入守卫钩子 |
| **一等适配** | **Codex CLI** | 幂等合并 `.codex/config.toml` + `.codex/memdock-rules.md` |
| **兼容适配** | **Claude Code** | 幂等合并 `.mcp.json` + `.memdock-rules.md` |
| **兼容适配** | **Cursor** | 幂等合并 `.cursor/mcp.json` + `.cursor/rules/memdock.mdc` |
| **兼容适配** | **Claude Desktop &amp; Generic** | 仅输出可粘贴 stdio JSON 片段，不在工作区落盘 |

> 生成的规则文件默认英文（`--lang en`），传 `--lang zh` 输出中文规则。数据目录优先级：`--memory-home` &gt; `MEMDOCK_HOME` &gt; `MEMORY_HOME` &gt; `~/.memdock`。`memdock init` 默认 `--read-only false --write-policy ask_delete_only`。

<details>
<summary><b>各客户端详细配置命令</b>（WorkBuddy、Antigravity、Codex CLI、Claude Code、Cursor、Claude Desktop 与通用 MCP）</summary>

```bash
# WorkBuddy（腾讯）—— 工作区模式（已有 .codebuddy/mcp.json 时优先复用，否则合并 .mcp.json）
memdock init --workspace /path/to/repo --space-id team-work --client workbuddy --preset office-daily --lang zh
# WorkBuddy 全局对话：先运行 `memdock init --office-default --json`，再从 `memdock ui` → 设置与恢复 复制片段

# Antigravity —— 自包含插件 + 写入守卫钩子（external 模式，零 Git 污染）
memdock init --workspace /path/to/team-repo --space-id team-work --client antigravity --preset work-projects

# Codex CLI —— 个人私有仓 in-repo 模式（卡片存于 .memdock/）
memdock init --workspace /path/to/my-project --space-id my-project \
  --storage in-repo --memory-subdir .memdock --client codex --preset general

# Claude Code —— 合并 .mcp.json 并生成 .memdock-rules.md（自动写入 .git/info/exclude）
memdock init --workspace /path/to/repo --space-id dev --client claude-code

# Cursor —— 合并 .cursor/mcp.json 并生成 .cursor/rules/memdock.mdc（自动写入 .git/info/exclude）
memdock init --workspace /path/to/repo --space-id dev --client cursor

# Claude Desktop 与通用 MCP —— 仅输出可直接粘贴的标准 stdio JSON 片段，不在工作区落盘
memdock init --workspace /path/to/repo --space-id dev --client claude-desktop
memdock init --workspace /path/to/repo --space-id dev --client generic
```

</details>

<details>
<summary><b>Space Presets 完整字段表</b>（<code>general</code>、<code>office-daily</code>、<code>work-projects</code>、<code>personal-life</code>、<code>investing</code>）</summary>

预设会在 `init`/`bind` 时显式展开为 `config.toml` 中的 `allowed_extra_fields`：

| 预设 | 允许的扩展字段 | 说明 |
| --- | --- | --- |
| `general` *（默认）* | *（无）* | 适合任意主题的轻量个人知识库 |
| `office-daily` | `topic`, `owner`, `review_due`, `source` | `memdock init --office-default` 默认预设，适合日常办公记录与待跟进事项 |
| `work-projects` | `project`, `scope_type`, `scope_id`, `project_id`, `owner`, `review_due`, `fact_status`, `evidence_status`, `authority`, `closed_at`, `closure_evidence`, `support_trigger`, `superseded_by` | 5 态 L0（`active` / `on_hold` / `support_on_demand` / `closed` / `archived`）；加 `--with-l0-guard` 启用可选守卫（扩展字段默认软 `[WARN]`，`--strict` 可硬拦截） |
| `personal-life` | `category`, `person`, `event_date` | 高隐私个人计划、重要联系人与生活节点 |
| `investing` | `ticker`, `thesis_status`, `horizon`, `risk_level` | 投研与逻辑跟踪，强调 `business_fact_as_of` 日期标注 |

</details>

<details>
<summary><b>多源导入与人脉导入进阶参数</b>（<code>markdown</code>、<code>obsidian</code>、<code>notion</code>、<code>json</code>、<code>memory-file</code>、<code>people-markdown</code>、<code>people-csv</code>）</summary>

导入过程对源路径严格只读，跳过 `.obsidian/`、`.git/` 等隐藏目录与符号链接，默认跳过密钥命中条目（`--allow-secrets` 可放行并告警），出错自动原子回滚：

```bash
# 业务空间导入：markdown | obsidian | notion | json | memory-file（另支持一次性 legacy）
memdock import --from notion \
  --source /path/to/notion-export \
  --space-id my-project \
  --target-layer L1 \
  --link-people \
  --dry-run --json

# 按标题拆分单个 MEMORY.md / CLAUDE.md（--split-level 1|2）
memdock import --from memory-file \
  --source /path/to/MEMORY.md \
  --space-id my-project \
  --split-level 2 \
  --update-existing

# 联系人导入至 ~/.memdock/people/（people-markdown | people-csv；勿传 --space-id）
memdock import --from people-csv \
  --source /path/to/contacts.csv \
  --dry-run --json
```

- **支持格式**：`markdown`、`obsidian`、`notion`（剥离 32 位十六进制 ID 后缀）、`json`（`.json`/`.jsonl`）、`memory-file`、`people-markdown`、`people-csv`（自动探测 `UTF-8-SIG` / `UTF-8` / `GB18030`，无损保留未知列），以及一次性 `legacy`。
- **`--link-people`**：唯一命中的 `[[姓名]]`/`[[别名]]` 自动写入 `people` frontmatter；同名歧义记录到 `ambiguous_people_links` 绝不乱猜。
- **增量同步**：追踪相对路径 `imported_from` + `imported_source_hash`。重跑跳过未改条目（`skipped_unchanged`），变动条目列入 `changed_sources`，加 `--update-existing` 原地更新（保留原 `id` 并先备份至 `private/backups/`）。
- **无结构资料**（聊天记录等）：参阅[运维手册](https://github.com/littleshell112/MemDock/blob/main/docs/MANUAL.md)与[Agent 安装手册](https://github.com/littleshell112/MemDock/blob/main/docs/INSTALL_FOR_AGENTS.md)中的 Agent 辅助提炼流程。

</details>

<details>
<summary><b>个人总控模式（Hub）、外置人脉库与全局摘要</b>（<code>memdock hub</code>、<code>people/</code>、<code>user/digest/</code>）</summary>

- **独立 Hub 工作区**：`memdock hub --workspace /path/to/personal-hub --client antigravity --allowed-spaces "*" --lang zh` —— 跨空间只读总览，使用复合 ID（`<space_id>/<card_id>`）、`space:<id>` 过滤、空 `mem_index` 返回 `profile_entry` + `digest_entry`，内置四步“做梦”工作流。
- **项目内只读双挂**：`memdock hub --attach --workspace /path/to/project` —— 为既有已绑定项目追加严格只读的 Hub 实例（`--hub-read-only`）。
- **全局纯聊天片段**：`memdock hub --global-snippet --client claude-desktop --lang zh` —— 输出可粘贴片段而不改动全局配置（默认 `--hub-read-only`，传 `--allow-hub-write` 才放开写）。
- **外置人脉库（`people/p_*.md`）**：别名加权检索与隔离感知 `related_cards` 动态反链（`normal` 模式绝不泄露未授权空间）；通过 `memdock init --people-access read_only|read_write` 按工作区授权（默认 `none`）。
- **全局摘要（`user/digest/d_*.md`）**：维护 `active` 与 `periodic` 摘要卡，配合离线 `memdock overview --write-catalog` 与 `memdock dream-audit` 盘点。

</details>

<details>
<summary><b>离线运维与恢复 CLI 清单</b>（<code>doctor</code>、<code>verify</code>、<code>overview</code>、<code>dream-audit</code>、<code>trash</code>、<code>backups</code>、<code>unlock</code>、<code>unfreeze</code>）</summary>

```bash
memdock --version                              # 查看 CLI 版本
memdock ui                                     # 启动本地 Web 工作台（加 --install-shortcut 安装桌面快捷方式）
memdock doctor                                 # 检查配置、只读闸门、锁、FROZEN、people/digest 与客户端对齐
memdock verify                                 # 校验全部已绑定工作区与客户端配置（含附加 Hub）
memdock overview --write-catalog               # 汇总空间、人脉与摘要，并原子写入 user/catalog.md
memdock dream-audit --since 2026-12-01         # 严格只读审计：近期变更、核实日陈旧 L0、元数据提醒、失效引用

memdock trash list                             # 查看 private/trash/ 中的软删卡片
memdock trash restore --file <TRASH_FILE>.md   # 自动识别 .meta.json 分流恢复 space / people / digest

memdock backups list                           # 查看 private/backups/ 中的写前快照
memdock backups restore --file <BACKUP_FILE>.md --target-kind space --space-id <SPACE_ID> --rel-path L1/note.md --force
memdock backups restore --file <PEOPLE_BACKUP>.md --target-kind people --rel-path <PERSON_ID>.md --force

memdock unlock                                 # 清理死进程遗留锁文件
memdock unfreeze                               # 人工核查后解除 FROZEN 哨兵
```

旧入口脚本（`memdock-server`、`memdock-bind`、`memdock-admin`、`memdock-migrate`、`memdock-bench`）与独立工作台入口（`memdock-ui`）均保持兼容。完整说明见[运维手册](https://github.com/littleshell112/MemDock/blob/main/docs/MANUAL.md)。

</details>

---

## 常见问题

- **与单文件 `CLAUDE.md` / `.cursorrules` 有什么区别？** —— 静态规则文件把项目约定与个人记忆混在一起，且在多个 IDE 间割裂；MemDock 通过 MCP 跨客户端共享 `L0`/`L1`/`L2` 卡片、与团队 Git 历史隔离，并支持 `memdock ui` 可视化整理。
- **与 Obsidian MCP 或向量记忆方案有什么区别？** —— Obsidian MCP 暴露原始笔记文件，缺少 `SECRET_DETECTED` 拦截、`base_version` 乐观锁与 5 态 L0 管理；向量方案往往引入 Docker/数据库/Embedding 服务。MemDock 坚持单包、可审计、Fail-Closed。
- **多设备如何同步？** —— 私有仓库可选 `in_repo` 模式随 Git 同步；`external` 模式可自行通过私有 Git、Syncthing 或加密网盘同步 `~/.memdock/spaces/`（建议排除实时锁目录 `private/locks/`）。
- **5 态 L0 和软守卫怎么用最顺手？** —— 进行中用 `active`，等待外部反馈用 `on_hold`，交付后按需维护用 `support_on_demand`（后两者不报陈旧告警），完成/归档用 `closed`/`archived`。`work_l0_guard.py` 默认仅 `[WARN]` 软提醒，需要强规范时再启用 `--strict`。

👉 **[阅读完整中文 FAQ（`docs/FAQ.zh-CN.md`）](https://github.com/littleshell112/MemDock/blob/main/docs/FAQ.zh-CN.md)** · **[English FAQ（`docs/FAQ.md`）](https://github.com/littleshell112/MemDock/blob/main/docs/FAQ.md)**

---

## 路线图

- **已上线（`v0.5.x` / V1.8）：** 按需本地 Web 工作台（`memdock ui`，WCAG AA，零 CDN）、WorkBuddy / Antigravity / Codex 一等适配、5 态 L0 生命周期、`work-projects` 软守卫、个人 Hub 模式、外置人脉与全局摘要库、多源增量导入。
- **规划与探索中（欢迎在 Discussions 投票提议）：** 工作台批量整理与变更 Diff 预览、更多客户端适配模板、社区可复用空间预设包，以及 CI 中的文档/资源一致性自动校验。

有新场景或希望适配更多客户端？欢迎来 **[GitHub Discussions](https://github.com/littleshell112/MemDock/discussions)** 交流。

---

## 社区与 Star History

<div align="center">
  <a href="https://www.star-history.com/#littleshell112/MemDock&amp;Date">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=littleshell112/MemDock&amp;type=Date&amp;theme=dark" />
      <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=littleshell112/MemDock&amp;type=Date" />
      <img alt="MemDock Star History 趋势图" src="https://api.star-history.com/svg?repos=littleshell112/MemDock&amp;type=Date" width="760" />
    </picture>
  </a>
</div>

- **维护者：** [@littleshell112](https://github.com/littleshell112) —— 专注打造适合日常办公与研发协作的本地优先、可审计 AI 长期记忆工具。
- **参与交流：** 使用问答与方案分享请前往 [GitHub Discussions](https://github.com/littleshell112/MemDock/discussions)，缺陷与需求反馈请提交 [Issues](https://github.com/littleshell112/MemDock/issues)，安全漏洞请通过 [Security Advisories](https://github.com/littleshell112/MemDock/security/advisories/new) 私下报告。

### 开发与文档

```bash
git clone https://github.com/littleshell112/MemDock.git
cd MemDock
uv sync --dev
uv run pytest -v
```

[运维手册](https://github.com/littleshell112/MemDock/blob/main/docs/MANUAL.md) · [Agent 安装手册](https://github.com/littleshell112/MemDock/blob/main/docs/INSTALL_FOR_AGENTS.md) · [常见问题](https://github.com/littleshell112/MemDock/blob/main/docs/FAQ.zh-CN.md) · [贡献规范](https://github.com/littleshell112/MemDock/blob/main/CONTRIBUTING.md) · [行为准则](https://github.com/littleshell112/MemDock/blob/main/CODE_OF_CONDUCT.md) · [安全策略](https://github.com/littleshell112/MemDock/blob/main/SECURITY.md) · [版本变更](https://github.com/littleshell112/MemDock/blob/main/CHANGELOG.md) · [验收报告](https://github.com/littleshell112/MemDock/blob/main/docs/ACCEPTANCE_REPORT.md)

## 开源协议

基于 [Apache License, Version 2.0](https://github.com/littleshell112/MemDock/blob/main/LICENSE) 发布。

## 相关开源项目

- [**enterprise-agent-skills**](https://github.com/littleshell112/enterprise-agent-skills) — 面向国内政企售前、招投标与项目交付的 14 个开箱即用 Agent Skills（覆盖防废标审查、政企方案、标准 Word 自动排版与目录、PPT 策划、测试验收报告等）。
- [**workbuddy-auto-checkin**](https://github.com/littleshell112/workbuddy-auto-checkin) — WorkBuddy 每日积分自动签到工具（Windows），基于本地命名管道 IPC 双向认证，免抓包不碰 Token、纯 Python 标准库零依赖。

