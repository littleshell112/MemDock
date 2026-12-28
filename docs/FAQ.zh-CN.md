# 常见问题（FAQ）

[English](./FAQ.md) · **简体中文**

返回 [README](../README.zh-CN.md) · [运维手册](./MANUAL.md) · [Agent 安装手册](./INSTALL_FOR_AGENTS.md)

---

## 1. MemDock 和单文件 `CLAUDE.md`、`AGENTS.md` 或 `.cursorrules` 有什么区别？

| 维度 | `CLAUDE.md` / `AGENTS.md` / `.cursorrules` | MemDock |
| --- | --- | --- |
| **定位** | 随仓库提交的静态指令文件，描述“这个仓库怎么写代码” | 动态维护的**长期记忆**（`L0` 当前状态、`L1` 长期事实、`L2` 详细资料），跨会话、跨项目沉淀 |
| **对 Git 的影响** | 提交进仓库，容易把团队规范和个人状态混在一起 | 默认 `external` 模式将卡片完全外置，客户端配置仅写入 `.git/info/exclude`（绝不改动 `.gitignore`） |
| **跨客户端共享** | 按工具分散成不同文件，彼此割裂 | 同一套空间与可选 Hub 模式，通过 3 个 MCP 工具（`mem_index`、`mem_read`、`mem_write`）跨 WorkBuddy、Antigravity、Codex CLI、Claude Code、Cursor、Claude Desktop 与通用 stdio 共享 |
| **上下文开销** | 往往整份塞进每轮 Prompt | 渐进式检索：`mem_index`（紧凑 8 键索引）→ `mem_read(mode="outline")` → `mem_read(mode="section")` |
| **写入安全** | 手动维护或无护栏追加 | Fail-Closed `SECRET_DETECTED` 密钥拦截（11 类规则，零回显）、`base_version` 乐观锁、`private/backups/` 写前快照与 `private/trash/` 可恢复回收站 |

**最佳实践：** `CLAUDE.md` / `AGENTS.md` 保持精简，只放仓库规范与构建命令；持续演进的决策、项目状态、联系人与个人上下文放进 MemDock。

---

## 2. MemDock 和 Obsidian MCP 或向量记忆方案有什么区别？

### 对比 Obsidian MCP
- Obsidian MCP 非常适合直接暴露现有个人笔记库，但通常定位为原始文件读写通道，缺少面向 AI 写入的安全不变量。
- MemDock 补充了 **写入前密钥拦截（`SECRET_DETECTED`）**、**`base_version` 乐观锁**、**自动写前备份（`private/backups/`）**、**可恢复软删回收站（`private/trash/`）**、**5 态 L0 生命周期**、**隔离感知的 `people/` 动态反链**以及 **`.git/info/exclude` 零污染隔离**；同时仍可通过 `memdock import --from obsidian` 只读导入现有 Obsidian 库。

### 对比向量库 / 云端型 Agent 记忆方案
- 向量库擅长对百万级无结构 PDF、长记录或工单做语义相似度检索，但通常需要 Docker、Embedding 服务、额外 API Key 或云端账号。
- MemDock **零外部基础设施依赖**（仅 `mcp>=2.4.0,<3`），落盘为人类可读的纯 UTF-8 Markdown，内置内存 `mtime` 缓存（154 卡合成基准热查询 P95 约 5 ms），可 100% 离线运行。
- **诚实边界：** 如果你需要百万级文档语义 RAG 或多人实时云端协同编辑与 RBAC 权限体系，应优先选择专业向量数据库或云端知识库产品。

---

## 3. 如何在多台设备之间同步 MemDock？

MemDock 不绑定私有云同步后端，所有卡片都是纯 Markdown 文件，你可以按隐私需求选择：

1. **私有项目（`in_repo` 模式）：** 绑定个人私有仓时使用 `--storage in-repo --memory-subdir .memdock`，卡片直接随 Git 同步；运行态（`private/{locks,backups,trash}`）、`people/`、`user/{profile.md,digest/,catalog.md}` 与客户端配置依然保持外置。
2. **外部空间（`~/.memdock/spaces/<space_id>/`）：** 使用自己的**私有 Git 仓库**、**Syncthing**、**iCloud / OneDrive / Dropbox** 或其它加密网盘同步 `~/.memdock/spaces/`（可按需一并同步 `people/` 与 `user/digest/`）。
3. **关键排除项：** 务必在跨设备实时同步中**排除 `private/locks/`**（含 `workbench.json`、`workbench.lock`、`config.lock` 与 `FROZEN`），避免一台机器的锁文件阻塞另一台机器。尽量避免离线同时修改同一张卡片；发生冲突时可按普通 Markdown 合并，或从 `private/backups/` 恢复旧版本。
4. **按设备重新绑定：** 在新设备上执行 `memdock init`，让本地路径、Python 解释器路径和 `.git/info/exclude` 匹配该设备环境（跨操作系统时不要直接整份复制含绝对路径的 `config.toml`）。

---

## 4. 5 态 L0 生命周期和 `work-projects` 软守卫应该怎么用？

### 5 态 L0 生命周期

| 状态 | 目录 | 默认活跃检索是否可见 | 是否触发 `stale_active_l0` 告警 | 适用场景 |
| --- | --- | --- | --- | --- |
| `active` | `L0_Active/` | 是 | 是（优先按 `business_fact_as_of` 判断，缺省回退 `updated`） | 需要持续推进跟进的活跃事项 |
| `on_hold` | `L0_Active/` | 是 | **否** | 等待外部反馈、预算或依赖而暂挂的事项 |
| `support_on_demand` | `L0_Active/` | 是 | **否** | 已交付、转为按需维护/答疑支持的事项 |
| `closed` | `L0_Closed/` | 否 | 否 | 已有明确闭环结论并结束的事项 |
| `archived` | `L0_Closed/` | 否 | 否 | 被替代或仅留存备查的历史记录 |

善用 `on_hold` 与 `support_on_demand`，可以让暂挂或已交付项目保持可检索，同时避免 `dream-audit` 和工作台体检雷达被无效陈旧告警刷屏。

### `work-projects` 软守卫（`work_l0_guard.py`）
- 默认执行 `memdock init --preset work-projects` 时**不会**自动开启守卫。
- 需要结构化卫生检查时，显式加传 `--with-l0-guard`。
- **默认模式（推荐）：** 缺失推荐元数据（`owner`、`lifecycle`、`closed_at`/`closure_evidence`/`support_trigger`、L1 `fact_status`/`evidence_status`）以及非 ISO 日期格式的 `review_due`，仅输出**不阻断写入的 `[WARN]` 提示（`exit 0`）**，保证日常记录丝滑流畅。硬不变量错误（如路径越界、UTF-8 无法读取或超出待办上限）仍会返回 `exit 2` 阻断。
- **严格模式（`--strict`）：** 仅当你明确希望上述推荐字段和非 ISO `review_due` **硬拦截写入（`exit 2`）** 时，再在 `guard_command` 中追加 `--strict`。

---

## 5. MemDock 会不会把记忆上传到第三方服务器，或者擅自改我的全局客户端配置？

- **零遥测、零云端、零隐式 LLM 调用。** MCP 服务端（`stdio`）与本地轻量工作台（`127.0.0.1:0`，零外链 CDN）全部严格运行在本机；AI 客户端仅能看到工具调用返回的索引摘要或卡片正文。
- **绝不静默修改宿主全局配置。** `memdock init` 与 `memdock hub --global-snippet` 不会修改 Claude Desktop 全局 JSON 或 `~/.codex/config.toml` 等全局文件；纯全局聊天只需从 `memdock ui` → **设置与恢复** 或 `memdock hub --global-snippet` 复制片段粘贴即可。
- **绝不修改 `.gitignore`。** 项目内产生的客户端配置文件仅写入 `.git/info/exclude` 内的 `# >>> memdock managed >>>` 托管块。

---

## 6. `memdock ui` 里的编辑和 `read_only` 开关是什么关系？

`config.toml` 中的 `read_only`、空间级 `read_only`、`[people].read_only` 与 `[digest].read_only` **仅约束 AI MCP 写入路径**。你在按需本地 Web 工作台（`memdock ui`）里的直接人工编辑会绕过这些 AI-only 开关（方便随时暂停 AI 写入而不影响自己整理），同时照常经过 `SECRET_DETECTED` 密钥拦截、`FileLock` / `config.lock`、`base_version` 乐观锁、`FROZEN` 哨兵、写前备份与软删回收站。

---

## 7. 如何暂停写入或彻底卸载 MemDock？

- **一键暂停 AI 写入：** 将 `~/.memdock/config.toml` 顶层 `read_only` 设为 `true`（或在 `memdock ui` → **设置与恢复** 中切换）。
- **恢复误改或误删：** 在 `memdock ui` → **设置与恢复** 中点击恢复，或离线运行 `memdock trash restore` / `memdock backups restore`。
- **卸载 CLI：** 执行 `uv tool uninstall memdock`。你在 `~/.memdock/`（或 `in_repo` 模式下的 `<workspace>/.memdock/`）中的所有纯 Markdown 卡片会完好无损，随时可用任意编辑器打开。
