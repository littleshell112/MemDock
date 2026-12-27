# MemDock V1.8 设计规范：按需轻量可视化工作台与 WorkBuddy 日常办公适配

- **状态**：已确认（Approved — 已通过独立 Builder Check 复核并获用户批准）
- **基线版本**：`0.4.1`（V1.7，243 项测试全绿，运行期依赖仅 `mcp>=2.4.0,<3`）
- **目标版本**：`0.5.0`（架构代号 V1.8，分 M1 办公适配与底座 + M2 按需可视化工作台两个里程碑交付）
- **范围**：面向日常办公人群（含国内通用开源用户）的客户端聚焦与 **WorkBuddy（腾讯）** 双模式适配、通用默认个人办公空间（零个人私有硬编码）、人机分离的写入权限与 `config.lock` 事务底座，以及默认不常驻、零新增重依赖的**按需本地 Web 可视化工作台**与一键桌面启动器。

---

## 1. 背景、定位与产品原则（Intent, Why & Product Philosophy）

MemDock V1.7 已构建起完善的跨空间总控（Hub）、外置人脉（`people/`）、全局摘要（`user/digest/`）与多源导入内核，但在面向国内日常办公人群与通用开源用户推广时，仍有三处核心使用门槛：

1. **客户端生态与定位偏向编程 IDE**：当前首页与接入主推 Claude Code、Cursor 等海外编程工具；国内日常办公用户更常使用 **WorkBuddy（腾讯）**、**Antigravity** 与 **Codex**，且大量办公用户并不在 Git 仓库里工作，而是直接在全局聊天窗口里记录待办、结论与联系人。
2. **缺少零 Markdown、零 CLI 的日常可视化界面**：不熟悉命令行或不想手改 YAML Frontmatter / Markdown 文件的用户，目前无法直观查看记忆统计与健康体检、切换 AI 写入开关、或像填表单一样新建/编辑记忆与人脉。
3. **默认运行必须保持极致轻量化**：日常使用仍应默认只跑 MCP（零后台常驻守护进程、零闲置内存占用），工作台仅在用户想查看统计、做设置或手动写卡片时**按需临时拉起，看完即自动退出**。

### 核心设计哲学（ToC 好用优先）
- **先好用、再安全（隐形兜底而非 ToB 设卡）**：安全护栏应当静默运行在底层（文件锁、写前快照、可恢复回收站、凭据扫描、无感会话 Token），**绝不应在人类用户正常查看/编辑自己记忆时制造多余障碍**（无登录页、无手动复制密码、不被“AI 只读”开关拦住手动保存）。
- **通用开源卫生**：MemDock 是面向所有人的开源软件，所有目录推导、预设与配置片段均基于 `resolve_memory_home()` 与当前工作区动态生成，**严禁硬编码任何个人电脑路径、用户名、私有项目名或个人本地配置**。

---

## 2. 目标、非目标与反目标

### 2.1 目标（Goals）
- **G1（客户端聚焦与 WorkBuddy 双模式）**：将 **WorkBuddy / Antigravity / Codex** 设为 Tier-1 主推客户端；新增通用 `workbuddy` 适配器，同时支持「项目文件夹（`.codebuddy/`）」与「无 Git 全局聊天（默认个人办公空间 + 可复制全局片段）」两种使用形态；代码层静默保留 `claude-code` / `cursor` / `claude-desktop` / `generic` 维持 100% 向后兼容。
- **G2（按需本地 Web 工作台与去 CLI 日常体验）**：新增零重依赖、零外网 CDN、默认简体中文（可切英文）的轻量本地 Web 工作台；支持通过桌面一键快捷方式按需拉起，具备单实例复用、浏览器心跳断连自动退出与一键关闭按钮，日常使用完全无需打开终端敲命令。
- **G3（办公语义可视化浏览、体检与表单轻写）**：整合 `doctor` / `overview` / `dream-audit` 体检总览、按办公语义映射的记忆/人脉/摘要浏览与结构化表单新建/编辑/软删、`user/profile.md` 只读预览、以及回收站与备份一键恢复。
- **G4（人机分离写权限与安全配置事务）**：明确 `config.toml` 中 `read_only` 开关仅约束 **AI（MCP）写入**，本机人类在工作台直接编辑始终畅通（底层仍静默执行锁、乐观锁、密钥扫描与写前备份）；补齐 `private/locks/config.lock` 并发事务与共享空间签名同步，修复外部 Guard 报错原因透传。
- **G5（文档与架构图同步）**：同步更新中英双语 README、操作手册、Agent 安装指引、安全说明、4 张 EN/ZH 亮暗架构图及验收报告。

### 2.2 非目标（Non-Goals）
- V1.8 **不实现** Notion 风格富文本/块级所见即所得编辑器、Obsidian 关系图谱画布、多标签分屏或内置 AI 对话框。
- V1.8 **不引入** Electron / Tauri / PyInstaller 独立桌面安装包、Node/npm 前端构建链或第三方 Python Web 框架（如 FastAPI/Flask）。
- V1.8 **不支持** 在工作台内直接编辑 `user/profile.md`（首期仅只读展示，保护其内嵌来源溯源 JSON 不变量）。
- V1.8 **不实现** V2.0 的远程多端同步、Streamable HTTP 网络传输、账号体系或云托管。
- V1.8 **不静默修改** 用户全局客户端配置文件（如 `~/.codebuddy/.mcp.json`）或项目 `.gitignore`。

### 2.3 反目标（Anti-Goals）
- 任何情况下**不得**新增第 4 个 MCP 工具，或将工作台 HTTP 服务挂载进 `memdock.server` 进程。
- 任何情况下**不得**放宽 MCP 侧（AI 通道）的 `read_only` 双闸、`host_approval_verified` 校验或 `SECRET_DETECTED` 零回显拦截。
- 任何情况下**不得**删除 `VALID_CLIENTS` 中已有客户端值导致存量 `config.toml` 或既有 243 项测试失效。
- 任何情况下**不得**在 `in_repo` 项目工作区内写入工作台运行态文件（PID/锁/日志），或将整个 `.codebuddy/` 目录写入 `.git/info/exclude`。
- 任何情况下**不得**硬编码任何个人本机路径、私有目录结构或私人测试夹具。

---

## 3. 架构硬约束（Invariants）

1. **严格 3 MCP 工具与 8 键索引**：`mem_index`、`mem_read`、`mem_write` 契约零变更；运维与工作台均属本机离线人类控制面。
2. **零新增运行期依赖**：`pyproject.toml` 维持 `dependencies = ["mcp>=2.4.0,<3"]`；工作台后端基于 Python 3.11+ 标准库 `http.server.ThreadingHTTPServer`，前端为包内原生静态 HTML/CSS/JS（`importlib.resources` 读取，零外网 CDN）。
3. **写路径静默兜底一致**：工作台对卡片、人脉、摘要的所有增删改必须经 `MemoryWriter` / `PeopleStore` / `DigestStore` 执行，100% 经过 `FileLock`、`base_version` 乐观锁、`secret_scan.py`（`SECRET_DETECTED` 零原文回显）、`FORBIDDEN_SYSTEM_FIELDS` 保护、写前快照（`private/backups/`）及可恢复软删回收站（`private/trash/`）。
4. **外置隐私与无感本地安全**：运行期状态严格外置在 `<MEMORY_HOME>/private/`；本地工作台仅监听 `127.0.0.1:0`，强制 `Host` / `Origin` 同源校验、一次性高熵会话 Token（URL `#token=` 注入后转存标签页级 `sessionStorage` 以兼容 F5 刷新，立即清零地址栏，API 统一校验 `X-MemDock-Token`，绝不暴露给 MCP/AI）、严格 CSP 与零 Raw HTML 渲染防 XSS；`<private>...</private>` 区块默认折叠防办公露屏。
5. **100% 向后兼容与跨平台 UTF-8 无 BOM**：存量 V1.3–V1.7 `config.toml`、`memdock` / `memdock-*` 入口脚本与 243 项既有测试全部原样通过；全部文本读写显式 UTF-8 无 BOM，路径规范化复用 `canonical_path` / `canonical_key`。

---

## 4. 架构方案对比与选型（Approaches）

在架构设计阶段共对比 3 套可行方案（并排除重型 Electron/Tauri 套壳与违反 3 工具约束的 MCP 内嵌方案）：

| 方案 | 核心思路 | 取舍与结论 |
| --- | --- | --- |
| **方案 A（选定）**：纯标准库按需本地 Web 工作台 + 双模式 WorkBuddy 适配（分 M1 / M2 交付） | `src/memdock/workbench/` 使用标准库 `ThreadingHTTPServer` 监听 `127.0.0.1:0`，内嵌零构建原生单页应用；桌面快捷方式按需拉起 + 单实例复用 + 心跳自动退出；复用三大安全 Store 与 `config.lock` 事务；`workbuddy` 适配器覆盖工作区与默认办公空间。 | 零新增依赖、零常驻资源、编辑即热生效给 MCP、跨平台单包分发、非技术办公用户无痛上手。**采用。** |
| **方案 B**：原生桌面窗口（`tkinter` 或 `pywebview`）+ WorkBuddy 适配 | 弹出独立本地窗口，关闭窗口即退出，无 HTTP/CSRF 表面。 | `tkinter` 在高分屏/中文排版与 Markdown 展示较差且部分环境缺 Tk；`pywebview` 打破零重依赖约束且带来三端原生 WebView 运行时脆弱性。**放弃。** |
| **方案 C**：仅做“体检 + 设置 + 接入向导”半工作台，编辑调用外部文本编辑器 | 省去网页端表单与冲突 UI，点编辑直接用系统默认软件开 `.md`。 | 无法满足“不想操作 Markdown 文件的用户直接在工作台写记忆”的核心需求。**放弃。** |

---

## 5. 详细设计

### 5.1 客户端分层、WorkBuddy 双模式适配与默认个人办公空间

#### 5.1.1 客户端分层与向后兼容（`config.py` / `adapters.py` / `cli.py`）
- `config.py` 中 `VALID_CLIENTS` 扩展为：
  `{"antigravity", "codex", "workbuddy", "claude-desktop", "claude-code", "cursor", "generic"}`
- 定义展示分层常量（仅供工作台 UI 与文档主推，不影响校验兼容性）：
  - `TIER1_CLIENTS = ("workbuddy", "antigravity", "codex")`
  - 其余客户端（`claude-code`、`cursor`、`claude-desktop`、`generic`）保持完整代码与测试兼容，在工作台设置向导中折叠在“更多兼容客户端”区域，不删除、不破旧 `config.toml`。

#### 5.1.2 WorkBuddy 工作区适配器（`adapters.py`）
遵循通用 WorkBuddy / CodeBuddy 官方目录规范（零个人硬编码）：
- **MCP 配置文件定位策略**（辅助函数 `_resolve_workbuddy_mcp_path(workspace)`）：
  1. 若 `<workspace>/.mcp.json` 已存在 → 读写 `<workspace>/.mcp.json`；
  2. 否则若 `<workspace>/.codebuddy/mcp.json` 已存在 → 读写 `<workspace>/.codebuddy/mcp.json`；
  3. 两者均不存在 → 创建 `<workspace>/.mcp.json`（与官方优先序一致，幂等合并 `mcpServers[server_name]`，保留已有其他服务）。
- **规则文件**：写入 `<workspace>/.codebuddy/rules/memdock.md`，带标准 Frontmatter：
  ```markdown
  ---
  description: MemDock personal memory rules for space <space_id>
  alwaysApply: true
  enabled: true
  ---
  ```
  正文复用 `_build_rules_markdown(...)`（独立 Hub 工作区写入 `.codebuddy/rules/memdock-hub.md` 复用 `build_hub_rules_markdown(...)`）。
- **`.git/info/exclude` 精确粒度**：仅写入 MemDock 实际管理的相对路径（如 `.mcp.json` 或 `.codebuddy/mcp.json`，以及 `.codebuddy/rules/memdock.md`），**严禁将 `.codebuddy/` 整目录加入忽略列表**。
- **全模式闭环**：
  - `apply_client_adapter(..., client="workbuddy")`：支持单空间 + 可选 `attached_hub`（追加 `memdock-hub` 条目）；
  - `apply_attached_hub_adapter(..., client="workbuddy")`：向已绑定工作区的 WorkBuddy MCP JSON 幂等追加只读 `memdock-hub`；
  - `apply_standalone_hub_adapter(..., client="workbuddy")`：独立 Hub 工作区写 MCP JSON + `.codebuddy/rules/memdock-hub.md`；
  - `build_hub_global_snippet(..., client="workbuddy")`：输出可直接粘贴到 `~/.codebuddy/.mcp.json`（或客户端 MCP 设置面板）的标准 `mcpServers` JSON 片段与双语使用说明，**绝不修改用户全局文件**；
  - `verify_client_alignment(..., client="workbuddy")`：校验对应 MCP JSON 中的 `server_name`（及已附加时的 `memdock-hub`）参数与 `.codebuddy/rules/memdock.md` 是否存在。
- **安全护栏定位**：首期沿用 `non_ag_safety_note`（宿主原生 MCP 确认 + MemDock 服务端双闸/写前备份/回收站/密钥扫描），不在 V1.8 硬套 Antigravity 专属 `mem_write_gate.py`。
- **自动探测消歧（`cli.py`）**：
  - `_detect_workspace_clients(workspace)` 调整判定规则：
    - 存在 `.codebuddy` 目录或 `CODEBUDDY.md` → 检出 `"workbuddy"`；
    - 存在 `CLAUDE.md`，或（存在 `.mcp.json` 且不存在 `.codebuddy` 也不存在 `CODEBUDDY.md`）→ 检出 `"claude-code"`；
    - 既有 `.agents` → `"antigravity"`、`.codex` → `"codex"`、`.cursor` → `"cursor"` 保持不变。
  - `_planned_client_files("workbuddy", space_id)` 返回 `[".mcp.json", ".codebuddy/rules/memdock.md"]`（若探测到既有 `.codebuddy/mcp.json` 且无 `.mcp.json`，返回实际目标路径）。

#### 5.1.3 轻量办公预设 `office-daily`（`presets.py`）
新增内置预设 `office-daily`（介于 `general` 与偏研发的 `work-projects` 之间）：
- `allowed_extra_fields = ("topic", "owner", "review_due", "source")`
- `default_l0_guard = False`
- 中英双语 `guidance` 聚焦日常会议纪要、推进事项、业务结论与人脉联动，不引入复杂研发字段负担。

#### 5.1.4 通用“默认个人办公空间”引导（`bind.py`）
解决 WorkBuddy / Antigravity / Codex 桌面用户“不开任何 Git 项目、只想全局聊天也能直接记事与查人脉”的痛点：
- 新增幂等函数 `ensure_default_office_space(memory_home: Path, *, lang: str = "zh") -> dict[str, Any]`（供工作台向导一键调用，亦可通过 `memdock init --office-default` 触发）：
  - 动态推导通用目录 `office_workspace = canonical_path(memory_home) / "workspaces" / "office"` 并自动创建该目录（完全派生自 `resolve_memory_home()`，零个人硬编码）。
  - 在 `private/locks/config.lock` 保护下：
    - 若 `<MEMORY_HOME>/config.toml` 尚不存在：创建默认配置（顶层 `read_only = false`、`[profile].read_only = true`、`[people].read_only = false`、`[digest].read_only = false`），绑定 `space_id = "office"`、`workspace = office_workspace`、`storage_mode = "external"`、`preset = "office-daily"`、`client = "generic"`、`read_only = false`、`people_access = "read_write"`，并按与 `bind_workspace()` 一致的标准受控布局创建 `spaces/office/{L0,L1,L2}` 目录（严格对齐 `cards.MANAGED_DIR_TO_LAYER`）。
    - 若 `config.toml` 已存在且尚无 `space_id == "office"`（且无 `office_workspace` 绑定）：保留原有顶层、`[profile]`、`[people]`、`[digest]` 及其他 `[[bindings]]` 不动，仅增量追加上述 `office` 绑定并创建空间目录。
    - 若 `office` 空间已存在：幂等返回已有绑定信息（不覆盖用户的自定义开关）。
- 配套片段生成器 `build_client_global_snippets(memory_home, client, *, space_id="office", mode="office_rw" | "hub_ro", lang="zh")`：
  - **日常办公可写模式（`office_rw`，推荐给无项目纯聊天用户）**：生成指向 `memdock.server --memory-home <home> --workspace <office_workspace> --write-policy ask_delete_only` 的配置片段，使 AI 在全局聊天里无需打开任何项目即可直接读写 `office` 空间的待办/结论及人脉库；
  - **跨空间只读总控模式（`hub_ro`）**：复用既有 `build_hub_global_snippet(..., hub_read_only=True)`，用于跨多项目全局检索与盘点。
  - 针对 `workbuddy` / `antigravity` / `codex` 分别输出对应格式（JSON 或 TOML）与目标配置文件位置提示（绝不静默写入用户全局配置）。

---

### 5.2 人机分离写权限、`config.lock` 事务与外部 Guard 可读化

#### 5.2.1 人类工作台直写不撞 AI `read_only` / `people_access` 闸（`writer.py` / `people.py` / `digest.py`）
- 在 `MemoryWriter.write_card()`、`PeopleStore.write_person()`、`DigestStore.write_digest()` 中新增仅限关键字参数 `bypass_ai_read_only: bool = False`：
  - **默认 `False`**：`server.py`（所有 MCP AI 工具调用）与所有既有调用方行为 100% 不变，严格遵守 `is_space_writable()` / `is_people_writable()` / `is_digest_writable()` 双闸校验及工作区 `binding.people_access` 隔离边界。
  - **仅当本机人类工作台显式传 `bypass_ai_read_only=True`（并配 `host_approval_verified=True`）时**：跳过 `is_*_writable()` 只读检查，但仍**100% 强制执行** `assert_not_frozen`、`FileLock`、`base_version` 乐观锁、`secret_scan.py`（`SECRET_DETECTED` 零回显）、`FORBIDDEN_SYSTEM_FIELDS` 保护、写前快照（`private/backups/`）、软删进 `private/trash/` 及 `run_core_guard` / `run_external_guard`。
  - **人类工作台人脉关联与反链边界**：与 `read_only` 保持一致，`people_access` 仅约束 AI（MCP）会话；本机人类工作台在写业务卡时始终传 `people_access="read_write"`（允许为任意空间卡片关联联系人），在查看人脉详情时始终传入 `allowed_spaces=tuple(cfg.list_space_ids())` 展示全库反链（不影响 MCP `normal` 会话的零跨空间泄露隔离）。
  - 工作台后端写入时自动填充人类可审计的 `summary` / `evidence`（如 `summary="工作台手动编辑"`, `evidence="local_workbench_user_save"`），避免让用户在界面里手工填写面向 AI 的审批理由。

#### 5.2.2 `config.toml` 并发锁事务与设置更新 API（`bind.py` / `admin.py`）
- 新增统一上下文/事务入口 `update_config_settings()`（置于 `bind.py`），并让既有的 `bind_workspace`、`bind_hub_workspace`、`attach_hub_to_workspace`、`bind_curation_workspace` 同步复用 `FileLock(<MEMORY_HOME>/private/locks/config.lock)`，彻底消除 CLI 与工作台多线程并发写 `config.toml` 丢失更新的风险。
- `update_config_settings()` 约束：
  1. 持 `config.lock`，读当前配置（若缺失且允许引导则按需失败或提示先初始化）；
  2. 先备份至 `private/backups/config/<utc_ts>_config.toml`；
  3. **显式独立更新，严禁静默联动顶层总闸**：
     - `global_read_only: bool | None`（独立切换顶层 `read_only`）
     - `people_read_only: bool | None`、`digest_read_only: bool | None`、`profile_read_only: bool | None`
     - `space_read_only: dict[str, bool] | None`：按 `space_id` 原子同步更新所有共享该 `space_id` 的 `[[bindings]]`，杜绝 `_space_settings_signature` 校验报错；
     - `workspace_people_access: dict[str, str] | None`：按规范化 `workspace` 路径精确更新对应 `[[bindings]]` 的 `people_access`（`none | read_only | read_write`）；
  4. 调用 `_render_config_toml()` + `_atomic_write_text()` 落盘后立即 `load_config()` 校验，校验失败自动恢复备份字节并抛错。
- **旧只读绑定缺少 `--write-policy` 的检测与提示（工程拍板：不越界改写项目文件）**：`update_config_settings()` 严格只维护 `<MEMORY_HOME>/config.toml`，绝不静默改写用户项目目录内的 `.mcp.json` / `.codex/config.toml` / `hooks.json`。工作台 `GET /api/settings` 与 `PUT /api/settings` 同步核查各已开启 AI 写入空间的客户端配置，若某绑定最初以只读初始化而缺少 `--write-policy`（会导致 MCP 写入仍报 `APPROVAL_UNVERIFIED`），返回结构化告警 `missing_write_policy_bindings` 并在设置页行内展示一键复制修复命令（`memdock init --workspace ... --allow-update`）或最新片段。
- 同步扩展 `admin.restore_backup()` 支持 `target_kind="config"`（恢复 `config/<ts>_config.toml` 快照至 `config.toml`，持 `config.lock`、先备份当前配置、写回后以 `load_config()` 验证并失败回滚）。

#### 5.2.3 外部 Guard 报错原因本机可读化（`errors.py` / `guards.py`）
- **保持 MCP 防泄漏安全边界零变动**：`MemDockError` 新增可选仅限关键字属性 `local_diagnostics: str | None = None`（**严禁**被 `MemDockError.to_dict()` 或 MCP `server.py` 序列化输出，确保既有 `tests/test_guards_and_writer.py` 防泄漏断言与 MCP 安全契约 100% 原样通过）。
- 在 `run_external_guard()` 返回非零退出码时，保持异常 `message` 不变（`"External guard rejected the {action} operation (exit code {returncode})."`），同时从 `result.stderr` 提取前 3 行非空诊断文本，经 `secret_scan.redact_text()` 脱敏并截断至 300 字符以内写入 `local_diagnostics`；仅本机人类工作台读取 `exc.local_diagnostics` 并展示在前端 `error.details.diagnostics` 中（例如直观提示 `work_l0_guard` 的待办上限或分隔符规则）。

---

### 5.3 按需轻量本地 Web 工作台（`src/memdock/workbench/`）

#### 5.3.1 模块布局与零依赖打包
```text
src/memdock/workbench/
├── __init__.py          # 公开 start_workbench / create_desktop_shortcut 导出
├── launcher.py          # 单实例管理、随机端口拉起、浏览器打开、跨平台桌面快捷方式生成
├── server.py            # ThreadingHTTPServer、安全中间件、心跳生命周期管理、JSON REST API
└── static/
    ├── index.html       # 离线单页骨架（UTF-8 无 BOM，零外网 CDN）
    ├── styles.css       # 现代克制办公风格样式（浅/深色自适应）
    └── app.js           # 原生 ES Module 前端（中英双语字典，默认简体中文）
```
- `pyproject.toml` 无需新增运行期依赖；在 `[project.scripts]` 中保留 `memdock = "memdock.cli:main"` 并新增 `memdock-ui = "memdock.workbench.launcher:main"`，同时在 `cli.py` 注册 `memdock ui`（别名 `memdock workbench`）。
- 前端资源统一经 `importlib.resources.files("memdock.workbench.static")` 读取，确保 `uv build` 产出的 wheel 与源码运行行为完全一致，且全部文本文件通过 `tests/test_repo_hygiene.py`。

#### 5.3.2 按需启停、单实例复用与跨平台桌面快捷方式（`launcher.py`）
- **单实例状态文件**：`<MEMORY_HOME>/private/locks/workbench.json`（严格外置在 `private/locks/`，100% 处于 MCP 禁止访问域，POSIX 下创建为 `0o600` 权限，进程退出时原子删除）：
  - 内容：`{"pid": <int>, "port": <int>, "token": "<urlsafe_32>", "started_at": "<iso_utc>"}`。
  - 启动时持 `FileLock(<MEMORY_HOME>/private/locks/workbench.lock)` 检查已有 `workbench.json`：若 `pid` 存活（复用 `writer._is_pid_alive`）且 `GET http://127.0.0.1:<port>/api/ping`（携带 `X-MemDock-Token`）返回 200，则**直接复用该实例并打开浏览器**，不重复起进程；若为死进程/无响应，清理残留并启动新实例。
- **自动退出防僵尸进程（兼容 F5 刷新，工程拍板）**：
  - 前端每 15 秒发送 `POST /api/heartbeat`（携带每个标签页随机生成的 `tab_id`），标签页关闭时尝试用 `keepalive: true` 发送 `POST /api/tab-close`。
  - 服务端追踪活跃 `tab_id` 集合：
    - 首次连接前等待 `startup_grace_seconds = 120`；
    - 任意标签页连入后，当最后一个标签页发送 `/api/tab-close` 时进入 **`tab_close_grace_seconds = 8` 秒短暂宽限期**（若用户是按 F5 刷新，重载页面会在 1 秒内凭 `sessionStorage` 中的 Token 重发 `/api/heartbeat` 自动取消停机；若确实关掉标签页则 8 秒后优雅停机）；若标签页异常崩溃未发关闭事件，超过 `idle_timeout_seconds = 60` 无心跳同样自动停机，清理 `workbench.json` 并以退出码 `0` 退出；
    - 用户点击页面右上角「关闭工作台」调用 `POST /api/shutdown`，立即返回 `{status: "shutting_down"}` 并在 100ms 后直接停机（无需等待宽限期）。
  - `ThreadingHTTPServer` 显式设置 `daemon_threads = True` 与 `allow_reuse_address = False`，避免 Windows 下异常退出残留端口或锁住 `.venv`。
  - 提供 `--no-browser` 与 `--no-auto-shutdown` 开关方便自动化测试与排障。
- **零 CLI 一键桌面快捷方式生成器**：
  - 提供 `create_desktop_shortcut(memory_home: Path, target_dir: Path | None = None)`（工作台设置页提供一键按钮，且 `memdock init` / `memdock ui --install-shortcut` 可选触发）：
    - **Windows**：在桌面（或用户指定目录）生成 `MemDock 工作台.vbs`（调用同目录 `pythonw.exe -m memdock.workbench.launcher --memory-home <home>`，**双击零黑框**直接弹出浏览器；若无 `pythonw.exe` 回退 `python.exe`）。
    - **macOS**：生成可执行 `MemDock 工作台.command`（`chmod +x`），双击自动调用对应 `python` 启动工作台。
    - **Linux**：生成标准 `memdock-workbench.desktop`（`Terminal=false`）。
    - **防覆盖保护**：若目标路径已存在且不含 `# memdock-workbench-shortcut` 标识头，拒绝覆盖并提示用户。

#### 5.3.3 隐形本地安全护栏（`workbench/server.py`）
做到用户**零体感**（无登录页、无手动输 Token）同时守住本地安全底线：
1. **严格回环 + 随机端口**：仅绑定 `("127.0.0.1", 0)`，拒绝指定非回环地址。
2. **防 DNS Rebinding**：所有请求校验 `Host` 头精确匹配 `127.0.0.1:<port>` 或 `localhost:<port>`，否则直接返 `403`。
3. **无感会话鉴权 + 防 CSRF（兼容 F5 刷新）**：
   - 浏览器打开 `http://127.0.0.1:<port>/#token=<session_token>`；
   - `app.js` 启动第一时间从 `window.location.hash` 读取 Token 存入当前标签页隔离的 `sessionStorage`（标签页关闭即自动销毁、不跨标签页、不随跨站请求自动发送），并立即调用 `history.replaceState(null, "", "/")` 抹除地址栏与历史记录中的 Token；F5 刷新时直接从 `sessionStorage` 恢复 Token 保持无感登录；
   - 所有 `/api/*` 请求必须在 Header 中携带 `X-MemDock-Token`（服务端使用 `hmac.compare_digest` 校验）；
   - 所有写方法（`POST`/`PUT`/`DELETE`）额外校验：若存在 `Origin` 头则必须精确等于 `http://127.0.0.1:<port>` 或 `http://localhost:<port>`，且拒绝 `Sec-Fetch-Site: cross-site`；绝不下发通配 CORS 头。
4. **严格 CSP 与零 Raw HTML 渲染**：
   - 所有响应下发 `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'`、`X-Content-Type-Options: nosniff`、`Cache-Control: no-store`。
   - 前端轻量 Markdown 渲染器先对全部正文做 HTML 实体转义（`& < > " '`），绝不透传原始 HTML；链接协议仅允许 `http://`、`https://`、`mailto:`；内部 `[[m_xxxx]]` / `[[p_xxxx]]` 渲染为应用内跳转链接；`<private>...</private>` 区块默认渲染为折叠隐私卡片（点击才展开，防办公投屏露屏）。
5. **禁止路径入参**：所有 API 仅接受逻辑 ID（`space_id`、`card_id`、`person_id`、`digest_id`、单段备份/回收站文件名），路径校验 100% 复用 `security.py` 与各 Store。

#### 5.3.4 后端 REST API 契约（`/api/*`）
统一 JSON 返回；错误返回标准结构 `{"error": {"code": "<ErrorCode>", "message": "<可读信息>", "details": {...}}}`（遇 `SECRET_DETECTED` 仅返回 `rule_id`/`region`/`line`，零凭据原文回显）。

| 方法与路径 | 用途 | 底层复用模块 |
| --- | --- | --- |
| `GET /api/ping` | 健康探测与单实例验活 | `workbench.server` |
| `POST /api/heartbeat` / `POST /api/tab-close` / `POST /api/shutdown` | 标签页心跳保活与优雅停机 | `workbench.server` |
| `GET /api/dashboard` | 聚合统计、健康检查、`dream-audit` 待处理事项与配置摘要 | `admin.doctor` + `overview.build_overview` + `overview.run_dream_audit` |
| `POST /api/ops/unlock` / `POST /api/ops/unfreeze` / `POST /api/ops/write-catalog` | 一键清死锁、解冻、导出 `user/catalog.md` | `admin.unlock_stale_locks` / `unfreeze_hub` / `overview.write_catalog_md` |
| `GET /api/spaces/<space_id>/cards` | 按分类（`L0/L1/L2`）与关键词列表检索（摘要已脱敏） | `index.ScanIndexBackend` / `cards.scan_space_cards` |
| `GET /api/spaces/<space_id>/cards/<card_id>` | 读取单卡结构化字段、原始正文、私密区间与关联人脉 | `cards.load_card` + `cards.find_private_ranges` |
| `POST /api/spaces/<space_id>/cards` | 表单新建空间卡（`bypass_ai_read_only=True`） | `writer.MemoryWriter.write_card` |
| `PUT /api/spaces/<space_id>/cards/<card_id>` | 表单更新空间卡（强制带 `base_version`，`bypass_ai_read_only=True`） | `writer.MemoryWriter.write_card` |
| `DELETE /api/spaces/<space_id>/cards/<card_id>` | 软删至回收站（带 `base_version`，返回 `trash_file` 供一键撤销） | `writer.MemoryWriter.write_card` |
| `GET /api/people` / `GET /api/people/<person_id>` | 人脉搜索/列表与详情（含全授权空间反链 `related_cards`） | `people.PeopleStore` |
| `POST /api/people` / `PUT /api/people/<person_id>` / `DELETE /api/people/<person_id>` | 人脉新建/更新/软删（`bypass_ai_read_only=True`） | `people.PeopleStore.write_person` |
| `GET /api/digests` / `GET /api/digests/<digest_id>` | 全局摘要列表与详情 | `digest.DigestStore` |
| `POST /api/digests` / `PUT /api/digests/<digest_id>` / `DELETE /api/digests/<digest_id>` | 全局摘要新建/更新/软删（`bypass_ai_read_only=True`） | `digest.DigestStore.write_digest` |
| `GET /api/profile` | 只读预览 `user/profile.md`（有效条目、待审条目、来源状态） | `profile.ProfileStore` |
| `GET /api/settings` / `PUT /api/settings` | 读取与事务更新 AI 写入开关、空间开关与 `people_access` | `config.load_config` + `bind.update_config_settings` |
| `POST /api/setup/office-default` | 一键初始化通用默认个人办公空间（`office`） | `bind.ensure_default_office_space` |
| `GET /api/setup/snippets?client=...&mode=...&lang=...` | 生成 WorkBuddy / Antigravity / Codex 可复制配置片段与粘贴指引 | `bind.build_client_global_snippets` |
| `POST /api/setup/shortcut` | 生成系统桌面一键启动快捷方式（不覆盖非 MemDock 文件） | `workbench.launcher.create_desktop_shortcut` |
| `GET /api/trash` / `POST /api/trash/restore` | 查看回收站并一键恢复（支持 `space`/`people`/`digest`） | `admin.list_trash` / `admin.restore_trash` |
| `GET /api/backups` / `POST /api/backups/restore` | 查看写前备份（含 `config/*.toml`）并受保护恢复 | `admin.list_backups` / `admin.restore_backup` |

#### 5.3.5 前端办公语义与核心交互设计（MVP 5 大视图）
界面默认**简体中文**（右上角提供 `中文 / EN` 一键切换 + `关闭工作台` 按钮），面向办公用户隐藏底层技术术语：

1. **总览与体检（Dashboard）**：
   - 顶栏指标卡：系统状态（健康 / 异常 / 冻结）、空间数、记忆卡数、联系人、全局摘要、回收站条目；若检测到冻结或死锁，直接呈现一键修复按钮。
   - 待整理事项区（来自 `dream-audit`）：按「逾期复查」「长期未动待办」「待核验人脉」「失效引用」「重名提醒」分类，点击直达对应卡片编辑。
   - 若检测到空白库（`bindings=[]` 且尚无记忆），展示友好的**首次引导横幅**：一键创建「默认个人办公空间」并弹出 WorkBuddy / Antigravity / Codex 接入卡片。
2. **记忆与资料（Memories）**：
   - 空间切换 + 办公分类筛选（`L0` → **进行中待办**、`L1` → **重要结论**、`L2` → **参考归档**）+ 搜索框。
   - 详情阅读：清晰展示 `visibility` 徽章（「仅自己参考」/「可用于共享」）、关联联系人芯片、同空间引用；`<private>` 区块默认折叠点击展开。
   - 表单新建/编辑：隐藏 YAML Frontmatter，表单化输入标题、分类、状态（进行中/已结束/当前有效/已替代）、核实日期（默认空 +「设为今天」快捷钮）、可见性开关、标签、关联联系人、空间预设扩展字段、正文文本框（附「选中内容设为私密段」快捷按钮与可选折叠源码预览）。
   - 友好冲突与报错：遇 `VERSION_CONFLICT` 弹窗保留草稿并允许查看 AI 最新版；遇 `SECRET_DETECTED` 以中文提示触发的凭据类型与行号；删除后右下角 Toast 提供「撤销（从回收站恢复）」。
3. **人脉通讯录（People）**：
   - 搜索（姓名/别名/公司/职务）+ 状态筛选（已核验/待核验/停用）；表单字段（姓名、别名/昵称、消歧备注、公司、职务、关系、核验状态与日期、标签、互动记录正文）；详情侧栏展示关联事项反链并支持点击直达。
4. **全局摘要与偏好画像（Digest & Profile）**：
   - 全局摘要支持浏览与表单轻写（当前全盘态势 `active` / 阶段归档 `periodic`）；
   - 偏好画像（`user/profile.md`）提供清晰只读视图（有效偏好 / 待复核偏好 / 来源版本健康度），不提供裸编辑。
5. **设置、接入与恢复（Settings & Recovery）**：
   - **AI 权限开关区**：所有开关文案明确标为「允许 AI 写入」，副标题说明「仅限制 AI 助手权限，你在本工作台手动保存始终生效」；顶层总开关与子项开关分离不静默联动；共享空间按 `space_id` 归组展示。
   - **客户端接入向导**：卡片式切换 **WorkBuddy / Antigravity / Codex**（其余客户端折叠在「更多兼容客户端」），支持一键初始化默认个人办公空间、一键复制全局/项目配置片段、以及「生成桌面快捷方式」。
   - **回收站与备份抽屉/子页**：回收站一键恢复；写前备份与配置快照二次确认恢复。

---

## 6. 分阶段交付里程碑（Phased Delivery）

- **里程碑 M1（WorkBuddy 适配、通用办公空间与安全写/配置内核）**：
  1. `config.py` + `presets.py`：新增 `workbuddy` 客户端与 `TIER1_CLIENTS`、新增 `office-daily` 预设。
  2. `adapters.py` + `cli.py`：完整实现 `workbuddy` 适配器（normal / attached hub / standalone hub / global snippet / verify）、精确 `.git/info/exclude` 粒度和 `_detect_workspace_clients` 与 `claude-code` 消歧。
  3. `bind.py` + `admin.py` + `guards.py`：实现 `config.lock` 并发事务与 `update_config_settings()`、支持 `config` 快照恢复、实现 `ensure_default_office_space()` 与 `build_client_global_snippets()`、修复 `guards.py` 外部守卫 stderr 脱敏透传。
  4. `writer.py` + `people.py` + `digest.py`：新增默认关闭的 `bypass_ai_read_only` 关键字参数并验证 MCP 通道零松动。
- **里程碑 M2（按需轻量本地 Web 工作台、桌面启动器与文档同步）**：
  1. `src/memdock/workbench/`：实现 `server.py`（安全中间件、心跳自动停机、全套 `/api/*` REST 接口）与 `launcher.py`（单实例锁、`memdock ui` / `memdock-ui` 入口、三端桌面快捷方式生成）。
  2. `src/memdock/workbench/static/`：实现离线零构建前端 SPA（5 大视图、办公语义表单、私密段折叠、冲突/脱敏提示、中英双语切换）。
  3. 端到端测试、安全回归（DNS Rebinding / CSRF / XSS / 并发锁 / 跨平台 wheel 资源打包）与文档同步（中英 README、`MANUAL.md`、`INSTALL_FOR_AGENTS.md`、`SECURITY.md`、`CONTRIBUTING.md`、4 张 EN/ZH 亮暗架构图、`CHANGELOG.md`、`ACCEPTANCE_REPORT.md`）。

---

## 7. 测试与验收门禁设计

全部测试严格在隔离 `tmp_path` 沙箱执行（零触碰真实 `~/.memdock` 与真实桌面）：
1. **WorkBuddy 与向后兼容门禁**：`workbuddy` normal / `--attach` / standalone hub / `--global-snippet` / `verify` 全闭环；`.mcp.json` vs `.codebuddy/mcp.json` 优先序；`.git/info/exclude` 不忽略整个 `.codebuddy/`；`_detect_workspace_clients` 准确区分 `workbuddy` 与 `claude-code`；既有 243 项测试（含 `claude-code`/`cursor`）100% 原样通过。
2. **办公底座与写安全门禁**：`ensure_default_office_space()` 幂等、创建标准 `{L0,L1,L2}` 目录且零个人路径泄露；`bypass_ai_read_only=True` 允许工作台在 AI 只读时正常保存并仍强制执行 `FileLock`/`base_version`/`SECRET_DETECTED`/写前快照/软删，同时 MCP `server.py` 仍严格拒写 `READ_ONLY`；工作台以 `people_access="read_write"` 关联人脉且展示全空间反链，同时 MCP `normal` 模式隔离零松动；`update_config_settings()` 并发锁、共享空间 `read_only` 原子同步、不静默翻顶层总闸、配置损坏回滚、缺少 `--write-policy` 绑定检出告警；`guards.py` 仅将脱敏外部守卫诊断写入 `local_diagnostics`（MCP `GUARD_FAILED` 消息零泄露）。
3. **工作台安全与生命周期门禁**：验证 `Host` 非回环/伪造域名返回 `403`、缺 Token 或错误 Token 返回 `401/403`、跨站 `Origin`/`Sec-Fetch-Site` 拒绝、`Content-Security-Policy` 存在、API 路径穿越拒绝、单实例复用、F5 刷新在宽限期内取消停机、最后标签页关闭宽限期后及闲置超时自动停机（进程清理 `workbench.json`）、三端快捷方式生成与非 MemDock 文件防覆盖。
4. **端到端 API 与打包卫生门禁**：全套 `/api/*` 增删改查 + 回收站恢复 + 备份恢复 + `profile` 只读；`uv build` 产出的 wheel 包含 `memdock/workbench/static/*` 且经 `importlib.resources` 可读；`tests/test_repo_hygiene.py` 与 `tests/test_bundled_sync.py` 全绿。

---

## 8. 留给实现者的决定（What's Left to the Builder）

以下实现细节交由后续实施计划与编码阶段自主择优，不阻塞设计定稿：
- 前端单页应用的具体视觉配色、组件排版、图标 SVG 与中英双语文案细化（需满足现代简洁办公风、零外网 CDN、严格 CSP 与移动端/窄屏基本可用）。
- `workbench/server.py` 内部路由分发方式（纯标准库 `BaseHTTPRequestHandler` 正则表或轻量路由器）及心跳检查线程的轮询间隔细节。
- `app.js` 轻量 Markdown 解析器的具体语法覆盖子集（至少支持标题、列表、粗斜体、行内/围栏代码块、安全链接、内部 `[[id]]` 跳转与 `<private>` 折叠块）。
- 桌面快捷方式生成器的系统桌面目录探测优先级（Windows 优先标准用户桌面路径，测试可显式传入 `target_dir`）。
