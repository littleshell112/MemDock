/* MemDock Local Web Workbench — zero-dependency offline ES module SPA */

const TOKEN_STORAGE_KEY = "memdock_token";
const TAB_ID_STORAGE_KEY = "memdock_tab_id";
const LANG_STORAGE_KEY = "memdock_lang";
const THEME_STORAGE_KEY = "memdock_theme";
const HEARTBEAT_INTERVAL_MS = 15000;

const ICON_SEARCH =
  '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M21 21l-4.35-4.35"></path></svg>';
const ICON_SHIELD =
  '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>';
const ICON_LOCK =
  '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>';
const ICON_CHECK_SM =
  '<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"></polyline></svg>';
const ICON_ARROW_RIGHT =
  '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"></path><path d="M13 6l6 6-6 6"></path></svg>';
const ICON_PLUS =
  '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg>';

const I18N = {
  zh: {
    brandSub: "个人记忆工作台",
    localStatus: "仅本机离线运行",
    quickSearch: "快速跳转...",
    skipToMain: "跳至正文",
    navAuditAria: "项待体检处理",
    navTrashAria: "项位于回收站",
    cmdPlaceholder: "搜索记忆、联系人、摘要或执行快捷操作...",
    cmdFooterNav: "↑↓ 选择 · Enter 打开 · Esc 关闭",
    cmdEmpty: "未找到匹配结果",
    cmdGroupActions: "快捷操作",
    cmdGroupSpaces: "记忆空间",
    cmdGroupCards: "记忆卡片",
    cmdGroupPeople: "人脉通讯录",
    cmdGroupDigests: "全局摘要",
    cmdActNewCard: "新建记忆卡片",
    cmdActNewPerson: "新建联系人",
    cmdActNewDigest: "新建全局摘要",
    cmdActTheme: "切换亮色 / 暗色主题",
    cmdActLang: "切换界面语言 (中文 / EN)",
    cmdActCatalog: "导出 catalog.md 目录视图",
    cmdActUnlock: "清理过期锁文件",
    navDashboard: "总览与体检",
    navMemories: "记忆与资料",
    navPeople: "人脉通讯录",
    navDigest: "摘要与画像",
    navSettings: "设置与恢复",
    refresh: "刷新",
    shutdownBtn: "关闭工作台",
    themeAuto: "自动",
    themeLight: "亮色",
    themeDark: "暗色",
    langToggle: "EN",
    authTitle: "需要通过本地启动器打开",
    authDesc: "请运行 memdock ui 或双击桌面快捷方式打开工作台，以获取临时安全会话令牌。",
    authHint: "工作台仅监听本机回环地址，不会向任何外部服务器发送数据。",
    shutdownTitle: "工作台已关闭",
    shutdownDesc: "本地服务已安全退出，可直接关闭此标签页。",
    subDashboard: "空间健康度、锁定状态与过期体检雷达",
    subMemories: "按办公语义浏览、检索与结构化编辑记忆卡片",
    subPeople: "统一联系人档案与跨空间关联回链",
    subDigest: "跨空间全局摘要管理与只读个人偏好画像",
    subSettings: "AI 写入开关、客户端接入向导、回收站与备份恢复",
    loading: "正在加载...",
    empty: "暂无数据",
    onboardTitle: "尚未初始化个人办公记忆空间",
    onboardDesc: "一键创建默认个人办公空间（office），启用人脉与全局摘要目录，随后即可开始记录或接入 WorkBuddy / Antigravity / Codex。",
    onboardBtn: "初始化默认个人办公空间",
    onboardDone: "默认个人办公空间已就绪",
    healthy: "状态正常",
    unhealthy: "需要处理",
    frozenBanner: "当前记忆库已处于冻结保护状态",
    unlockBtn: "清理过期锁",
    unfreezeBtn: "解除冻结",
    exportCatalogBtn: "导出 catalog.md",
    catalogExported: "已更新目录视图 user/catalog.md",
    unlockedToast: "已清理过期锁",
    unfrozenToast: "已解除冻结状态",
    kpiSpaces: "记忆空间",
    kpiActiveTodos: "进行中待办",
    kpiConclArchive: "结论与归档",
    kpiPeopleDigests: "人脉与摘要",
    kpiConclusions: "重要结论",
    kpiArchive: "参考归档",
    kpiPeople: "人脉联系人",
    kpiDigests: "全局摘要",
    kpiTrash: "回收站",
    kpiBackups: "备份快照",
    kpiCardsUnit: "条记忆卡片",
    kpiAuditNeedAttention: "项待体检处理",
    kpiAuditClear: "体检全部正常",
    spacesOverview: "记忆空间",
    healthStatus: "运行与安全状态",
    healthConfigLabel: "配置文件",
    healthAlignLabel: "客户端绑定",
    healthAiLabel: "全局 AI 写入",
    healthLocksLabel: "锁文件状态",
    auditRadar: "过期与一致性体检",
    auditAllGood: "未发现过期复核、长期未更新待办、未核实联系人或断链。",
    auditOverdue: "逾期复核",
    auditStaleL0: "长期未更新待办",
    auditMetadataReminders: "元数据完善提醒",
    auditNonDateReviewDue: "复核日期非 YYYY-MM-DD",
    auditMissingFieldsPrefix: "建议补充",
    auditUnverifiedPeople: "待核实联系人",
    auditBrokenLinks: "失效引用与断链",
    auditDupTitles: "重复标题 / 重名",
    staleDaysUnit: "天未更新",
    dateSourceAsOf: "核实日",
    dateSourceUpdated: "维护日",
    lockDead: "过期死锁",
    lockLive: "运行中锁",
    noLocks: "当前无活跃锁",
    configValid: "校验通过",
    configInvalid: "配置异常",
    configInvalidRestoreHint: "请先在下方「备份快照与配置恢复」中恢复正常的 config/*.toml 快照，或手动修复 config.toml 后点击刷新。",
    alignmentOk: "已对齐",
    alignmentDrift: "存在偏差",
    aiGlobalRO: "已关闭（只读）",
    aiGlobalRW: "已开启（可写）",
    noSpacesHint: "还没有可用的记忆空间，请先初始化默认办公空间。",
    layerAll: "全部",
    layerL0: "待办",
    layerL1: "结论",
    layerL2: "归档",
    layerL0Full: "进行中待办",
    layerL1Full: "重要结论",
    layerL2Full: "参考归档",
    searchPlaceholder: "搜索标题、标签或正文...",
    includeInactive: "含归档/历史",
    newCard: "新建记忆",
    edit: "编辑",
    delete: "删除",
    cancel: "取消",
    save: "保存",
    saving: "保存中...",
    saved: "已保存",
    created: "已创建",
    deleted: "已移入回收站",
    undo: "撤销",
    restored: "已恢复",
    copy: "复制",
    copied: "已复制到剪贴板",
    copiedShort: "已复制",
    copyFailed: "复制失败，请手动选择复制",
    selectCardHint: "从左侧选择一条记录查看详情，或点击新建。",
    privacyBadgeLabel: "私密段已脱敏",
    privateSearchHint: "列表中已自动隐藏私密段（<private>）与敏感值，详情页内默认折叠展示，防止办公投屏误泄露。",
    privateBlockLabel: "私密内容已折叠（点击展开 / 再次点击隐藏）",
    privateBlockBadge: "含私密段",
    visPrivate: "仅自己参考",
    visShareable: "可团队共享",
    visLabel: "可见性",
    asOfLabel: "事实核实日期（可选，默认留空）",
    verifyToday: "今天核实",
    contactToday: "今天联系",
    titleLabel: "标题",
    categoryLabel: "分类",
    lifecycleLabel: "待办状态",
    validityLabel: "结论有效性",
    tagsLabel: "标签（逗号分隔）",
    peopleLinksLabel: "关联联系人",
    uncachedPersonBadge: "未缓存",
    noPeopleYet: "暂无联系人，可先前往「人脉通讯录」创建。",
    extraFieldsLabel: "空间扩展字段",
    bodyLabel: "正文（支持 Markdown）",
    markPrivateBtn: "选中内容设为私密段",
    rawPreviewLabel: "展开查看 Markdown 原文预览",
    sameSpaceRefs: "同空间引用",
    linkedPeople: "关联人脉",
    updatedAt: "更新于",
    factAsOf: "核实于",
    versionLabel: "版本",
    statusActive: "进行中",
    statusOnHold: "暂挂等待",
    statusSupportOnDemand: "按需支持",
    statusClosed: "已关闭",
    statusArchived: "已归档",
    valCurrent: "当前有效",
    valSuperseded: "已被替代",
    valHistorical: "历史记录",
    valDeprecated: "已废弃",
    confirmDeleteCard: "确定将此卡片移入回收站吗？可在回收站或点击撤销随时恢复。",
    confirmDeletePerson: "确定将此联系人移入回收站吗？",
    confirmDeleteDigest: "确定将此摘要移入回收站吗？",
    secretAlertTitle: "检测到疑似密钥或凭证，已拒绝保存",
    secretAlertDesc: "请移除真实密钥，或仅记录环境变量名称。系统不会回显检测到的敏感内容。",
    guardAlertTitle: "校验未通过，未能保存",
    conflictTitle: "检测到版本冲突",
    conflictDesc: "在你编辑期间，磁盘上的内容已被其他会话或编辑器更新。你的草稿已完整保留，请选择处理方式：",
    conflictDraftLabel: "你的当前草稿",
    conflictServerLabel: "服务器最新版本",
    conflictKeepDraft: "返回继续编辑草稿",
    conflictLoadLatest: "采用最新服务器内容",
    conflictForceSave: "基于最新版本保存我的草稿",
    peopleSearchPlaceholder: "搜索姓名、别名、机构或角色...",
    peopleAll: "全部",
    peopleVerified: "已核实",
    peopleUnverified: "待核实",
    peopleInactive: "已停用",
    newPerson: "新建联系人",
    personName: "姓名",
    personAliases: "别名（逗号分隔）",
    personDisambig: "消歧说明（如城市/部门）",
    personOrg: "机构 / 公司",
    personRole: "职位 / 角色",
    personRelationship: "关系",
    personStatus: "状态",
    personVerifiedAsOf: "身份核实日期",
    personLastContact: "最近联系日期",
    relatedCardsTitle: "跨空间关联记忆（点击跳转）",
    relatedPeopleTitle: "关联联系人",
    noRelatedCards: "暂无记忆卡片引用该联系人。",
    digestTabList: "全局摘要",
    digestTabProfile: "偏好画像（只读）",
    digestSearchPlaceholder: "搜索摘要标题或正文...",
    digestAll: "全部类型",
    digestActive: "当前摘要",
    digestPeriodic: "周期回顾",
    newDigest: "新建摘要",
    digestKind: "摘要类型",
    digestPeriod: "周期标记（如 2026-W52 / 2026-12）",
    digestCoveredSpaces: "覆盖空间（逗号分隔）",
    profileReadonlyHint: "偏好画像为只读预览；如需修改，请在授权整理工作区中通过 profile_curation 会话审核更新。",
    profileMissing: "尚未生成 user/profile.md 偏好画像。",
    profileActiveTitle: "已生效偏好",
    profilePendingTitle: "待确认 / 暂未生效条目",
    sourceValid: "来源有效",
    sourceStale: "来源已变动",
    settingsAiTitle: "允许 AI 写入权限控制",
    settingsAiSubtitle: "仅控制 AI 客户端；你在工作台里的手动修改始终可直接保存。",
    settingsGlobalAi: "全局总开关：允许 AI 写入",
    settingsGlobalAiDesc: "关闭后，所有 AI 客户端均无法修改任何空间、人脉或摘要。",
    settingsPeopleAi: "允许 AI 写入人脉通讯录",
    settingsPeopleAiDesc: "控制 external people/ 档案的 AI 写权限。",
    settingsDigestAi: "允许 AI 写入全局摘要",
    settingsDigestAiDesc: "控制 external user/digest/ 摘要的 AI 写权限。",
    settingsProfileAi: "允许 AI 写入偏好画像",
    settingsProfileAiDesc: "仅影响 profile_curation 整理会话；日常会话始终只读。",
    settingsSpacesTitle: "各空间 AI 写入与人脉访问",
    settingsSpaceAi: "允许 AI 写入此空间",
    settingsPeopleAccess: "此工作区对人脉的权限",
    accessNone: "不可访问",
    accessRO: "只读",
    accessRW: "可读写",
    settingsSaveBtn: "保存权限设置",
    settingsSaved: "权限设置已保存（已自动备份 config.toml）",
    unsavedChanges: "有未保存更改",
    missingWpTitle: "检测到以下工作区 MCP 配置缺少 --write-policy",
    missingWpDesc: "请复制修复命令在终端运行，以便启用分级写入审批。",
    copyRepairCmd: "复制修复命令",
    connectTitle: "客户端接入向导",
    connectSubtitle: "优先推荐主流办公客户端，MemDock 绝不会自动改动你的全局客户端配置。",
    connectLegacySummary: "其他兼容客户端（Claude Code / Cursor / Claude Desktop / Generic）",
    modeOfficeRW: "办公读写模式（office_rw）",
    modeHubRO: "全局只读总览（hub_ro）",
    targetPathLabel: "目标配置路径指引",
    snippetLabel: "复制以下配置片段到客户端设置",
    copySnippet: "复制配置片段",
    shortcutBtn: "生成桌面快捷方式",
    shortcutCreated: "桌面快捷方式已生成",
    shortcutUpdated: "桌面快捷方式已更新",
    trashTitle: "回收站恢复",
    trashEmpty: "回收站为空",
    backupsTitle: "备份快照与配置恢复",
    backupsEmpty: "暂无备份文件",
    restoreBtn: "恢复",
    colFile: "文件",
    colKind: "类型",
    colTarget: "来源 / 位置",
    colTime: "时间",
    colSize: "大小",
    colAction: "操作",
    restoreConfirmTitle: "确认恢复备份",
    restoreConfigNote: "将用此快照覆盖当前 config.toml（覆盖前会自动再次备份现有配置）。",
    restoreMdNote: "请确认目标类型与还原路径：",
    restoreTargetKind: "目标类型",
    restoreSpaceId: "空间 ID",
    restoreRelPath: "相对路径（如 L0/m_xxxx.md 或 p_xxxx.md）",
    restoreForceLabel: "如目标文件已存在，允许覆盖（覆盖前会自动备份）",
    restoreConfirmBtn: "确认恢复",
    overwritePromptTitle: "目标文件已存在",
    overwritePromptDesc: "是否强制覆盖现有文件？系统会在覆盖前自动创建备份。",
    overwriteConfirmBtn: "覆盖并恢复",
    close: "关闭",
    noChanges: "没有需要保存的变更",
    readonlyTag: "AI 只读",
    writableTag: "AI 可写",
    storageExternal: "外部集中",
    storageInRepo: "仓库内",
    editModeNew: "新建",
    editModeEdit: "编辑",
    untitled: "（未命名）",
    allSpaces: "全部空间",
    noConfigSettingsHint: "尚未初始化 config.toml，请先点击下方按钮一键创建默认办公空间。",
    totalPrefix: "共 ",
    totalSuffix: " 条",
  },
  en: {
    brandSub: "Memory Workbench",
    localStatus: "Local & Offline Only",
    quickSearch: "Quick jump...",
    skipToMain: "Skip to main content",
    navAuditAria: "audit items to review",
    navTrashAria: "items in trash",
    cmdPlaceholder: "Search memories, people, digests, or run an action...",
    cmdFooterNav: "↑↓ Select · Enter Open · Esc Close",
    cmdEmpty: "No matching results",
    cmdGroupActions: "Quick Actions",
    cmdGroupSpaces: "Memory Spaces",
    cmdGroupCards: "Memory Cards",
    cmdGroupPeople: "People",
    cmdGroupDigests: "Global Digests",
    cmdActNewCard: "New Memory Card",
    cmdActNewPerson: "New Contact",
    cmdActNewDigest: "New Global Digest",
    cmdActTheme: "Cycle Light / Dark Theme",
    cmdActLang: "Switch Language (EN / 中文)",
    cmdActCatalog: "Export catalog.md",
    cmdActUnlock: "Unlock Stale Locks",
    navDashboard: "Overview & Audit",
    navMemories: "Memories",
    navPeople: "People",
    navDigest: "Digest & Profile",
    navSettings: "Settings & Recovery",
    refresh: "Refresh",
    shutdownBtn: "Stop Workbench",
    themeAuto: "Auto",
    themeLight: "Light",
    themeDark: "Dark",
    langToggle: "中文",
    authTitle: "Open via Local Launcher",
    authDesc: "Run memdock ui or double-click the desktop shortcut to start the workbench with a temporary session token.",
    authHint: "The workbench binds strictly to localhost and sends zero data externally.",
    shutdownTitle: "Workbench Stopped",
    shutdownDesc: "The local server has exited safely. You may close this tab.",
    subDashboard: "Health status, lock diagnostics, and stale-item audit radar",
    subMemories: "Browse, search, and edit structured memory cards by office category",
    subPeople: "Unified contact directory with cross-space backlinks",
    subDigest: "Global digest summaries and read-only user preference profile",
    subSettings: "AI write switches, client setup wizard, trash & backup recovery",
    loading: "Loading...",
    empty: "No items yet",
    onboardTitle: "Personal Office Space Not Initialized",
    onboardDesc: "Create the default personal office space (office) with people and digest stores, then start capturing or connect WorkBuddy / Antigravity / Codex.",
    onboardBtn: "Initialize Default Office Space",
    onboardDone: "Default office space is ready",
    healthy: "Healthy",
    unhealthy: "Attention Needed",
    frozenBanner: "Memory hub is currently frozen for protection",
    unlockBtn: "Unlock Stale Locks",
    unfreezeBtn: "Unfreeze Hub",
    exportCatalogBtn: "Export catalog.md",
    catalogExported: "Exported derived view user/catalog.md",
    unlockedToast: "Stale locks cleared",
    unfrozenToast: "Hub unfrozen",
    kpiSpaces: "Spaces",
    kpiActiveTodos: "Active To-Dos",
    kpiConclArchive: "Conclusions & Archive",
    kpiPeopleDigests: "People & Digests",
    kpiConclusions: "Conclusions",
    kpiArchive: "Archives",
    kpiPeople: "People",
    kpiDigests: "Digests",
    kpiTrash: "Trash",
    kpiBackups: "Backups",
    kpiCardsUnit: "total cards",
    kpiAuditNeedAttention: "audit items to review",
    kpiAuditClear: "All audits clear",
    spacesOverview: "Memory Spaces",
    healthStatus: "Health & Locks",
    healthConfigLabel: "Configuration",
    healthAlignLabel: "Client Bindings",
    healthAiLabel: "Global AI Write",
    healthLocksLabel: "Lock Status",
    auditRadar: "Audit Radar",
    auditAllGood: "No overdue reviews, stale active to-dos, unverified contacts, or broken links found.",
    auditOverdue: "Overdue Reviews",
    auditStaleL0: "Stale Active To-Dos",
    auditMetadataReminders: "Metadata Reminders",
    auditNonDateReviewDue: "Non-ISO review_due",
    auditMissingFieldsPrefix: "Suggested",
    auditUnverifiedPeople: "Unverified People",
    auditBrokenLinks: "Broken Links",
    auditDupTitles: "Duplicate Titles / Names",
    staleDaysUnit: "days stale",
    dateSourceAsOf: "fact date",
    dateSourceUpdated: "updated",
    lockDead: "Stale Lock",
    lockLive: "Active Lock",
    noLocks: "No active locks",
    configValid: "Valid",
    configInvalid: "Invalid",
    configInvalidRestoreHint: "Restore a healthy config/*.toml snapshot under Backups & Config Restore below, or fix config.toml and click Refresh.",
    alignmentOk: "Aligned",
    alignmentDrift: "Drift detected",
    aiGlobalRO: "OFF (Read-Only)",
    aiGlobalRW: "ON (Writable)",
    noSpacesHint: "No spaces available yet. Initialize the default office space first.",
    layerAll: "All",
    layerL0: "To-Dos",
    layerL1: "Conclusions",
    layerL2: "Archive",
    layerL0Full: "Active To-Dos",
    layerL1Full: "Conclusions",
    layerL2Full: "Archive",
    searchPlaceholder: "Search titles, tags, or body...",
    includeInactive: "Include archived",
    newCard: "New Memory",
    edit: "Edit",
    delete: "Delete",
    cancel: "Cancel",
    save: "Save",
    saving: "Saving...",
    saved: "Saved",
    created: "Created",
    deleted: "Moved to trash",
    undo: "Undo",
    restored: "Restored",
    copy: "Copy",
    copied: "Copied to clipboard",
    copiedShort: "Copied",
    copyFailed: "Copy failed, please copy manually",
    selectCardHint: "Select an item on the left to view details, or create a new one.",
    privacyBadgeLabel: "Private redacted",
    privateSearchHint: "<private> blocks and credentials are redacted from snippets and collapsed by default in detail view.",
    privateBlockLabel: "Private section collapsed (click to reveal / hide)",
    privateBlockBadge: "Has private",
    visPrivate: "Private only",
    visShareable: "Shareable",
    visLabel: "Visibility",
    asOfLabel: "Fact verified date (optional, blank by default)",
    verifyToday: "Verify Today",
    contactToday: "Today",
    titleLabel: "Title",
    categoryLabel: "Category",
    lifecycleLabel: "To-Do Status",
    validityLabel: "Validity",
    tagsLabel: "Tags (comma-separated)",
    peopleLinksLabel: "Linked People",
    uncachedPersonBadge: "uncached",
    noPeopleYet: "No contacts yet. Create one in People first.",
    extraFieldsLabel: "Space Extra Fields",
    bodyLabel: "Body (Markdown supported)",
    markPrivateBtn: "Wrap Selection as Private",
    rawPreviewLabel: "Expand raw Markdown preview",
    sameSpaceRefs: "Same-Space Refs",
    linkedPeople: "Linked People",
    updatedAt: "Updated",
    factAsOf: "Verified",
    versionLabel: "Version",
    statusActive: "Active",
    statusOnHold: "On Hold",
    statusSupportOnDemand: "On-Demand Support",
    statusClosed: "Closed",
    statusArchived: "Archived",
    valCurrent: "Current",
    valSuperseded: "Superseded",
    valHistorical: "Historical",
    valDeprecated: "Deprecated",
    confirmDeleteCard: "Move this memory card to trash? You can restore it via Undo or Trash.",
    confirmDeletePerson: "Move this contact card to trash?",
    confirmDeleteDigest: "Move this digest card to trash?",
    secretAlertTitle: "Potential credential detected — save rejected",
    secretAlertDesc: "Remove the credential or reference it by environment variable name. Matched values are never echoed.",
    guardAlertTitle: "Validation guard failed — save rejected",
    conflictTitle: "Version Conflict",
    conflictDesc: "The card on disk changed while you were editing. Your draft is preserved below. Choose how to proceed:",
    conflictDraftLabel: "Your Draft",
    conflictServerLabel: "Latest Server Card",
    conflictKeepDraft: "Keep Editing Draft",
    conflictLoadLatest: "Load Latest Server Version",
    conflictForceSave: "Save Draft Over Latest Version",
    peopleSearchPlaceholder: "Search name, aliases, org, or role...",
    peopleAll: "All",
    peopleVerified: "Verified",
    peopleUnverified: "Unverified",
    peopleInactive: "Inactive",
    newPerson: "New Contact",
    personName: "Name",
    personAliases: "Aliases (comma-separated)",
    personDisambig: "Disambiguation (e.g. city/team)",
    personOrg: "Organization",
    personRole: "Role",
    personRelationship: "Relationship",
    personStatus: "Status",
    personVerifiedAsOf: "Identity Verified Date",
    personLastContact: "Last Contact Date",
    relatedCardsTitle: "Cross-Space Related Memories",
    relatedPeopleTitle: "Related People",
    noRelatedCards: "No memory cards reference this contact yet.",
    digestTabList: "Global Digests",
    digestTabProfile: "Preference Profile (Read-Only)",
    digestSearchPlaceholder: "Search digest title or body...",
    digestAll: "All Kinds",
    digestActive: "Active",
    digestPeriodic: "Periodic",
    newDigest: "New Digest",
    digestKind: "Digest Kind",
    digestPeriod: "Period (e.g. 2026-W52 / 2026-12)",
    digestCoveredSpaces: "Covered Spaces (comma-separated)",
    profileReadonlyHint: "The preference profile is read-only here. Update it via a profile_curation session in an authorized curation workspace.",
    profileMissing: "user/profile.md has not been created yet.",
    profileActiveTitle: "Active Preferences",
    profilePendingTitle: "Pending / Unverified Items",
    sourceValid: "Source valid",
    sourceStale: "Source changed",
    settingsAiTitle: "Allow AI Writes",
    settingsAiSubtitle: "Controls AI clients only; manual edits inside this workbench always save directly.",
    settingsGlobalAi: "Global Switch: Allow AI Writes",
    settingsGlobalAiDesc: "When off, no AI client can modify any space, contact, or digest.",
    settingsPeopleAi: "Allow AI to write People",
    settingsPeopleAiDesc: "Controls AI write access to external people/.",
    settingsDigestAi: "Allow AI to write Digests",
    settingsDigestAiDesc: "Controls AI write access to external user/digest/.",
    settingsProfileAi: "Allow AI to write Preference Profile",
    settingsProfileAiDesc: "Applies to profile_curation sessions only; normal sessions stay read-only.",
    settingsSpacesTitle: "Per-Space AI Write & People Access",
    settingsSpaceAi: "Allow AI writes in this space",
    settingsPeopleAccess: "Workspace people access",
    accessNone: "None",
    accessRO: "Read-only",
    accessRW: "Read & write",
    settingsSaveBtn: "Save Permissions",
    settingsSaved: "Permissions saved (config.toml backed up)",
    unsavedChanges: "Unsaved changes",
    missingWpTitle: "Workspace MCP configs missing --write-policy",
    missingWpDesc: "Copy and run the repair command in a terminal to enable tiered write approval.",
    copyRepairCmd: "Copy Repair Command",
    connectTitle: "Client Connect Wizard",
    connectSubtitle: "Tier-1 office clients first. MemDock never modifies your global client configuration automatically.",
    connectLegacySummary: "Other supported clients (Claude Code / Cursor / Claude Desktop / Generic)",
    modeOfficeRW: "Office Read-Write (office_rw)",
    modeHubRO: "Global Read-Only Hub (hub_ro)",
    targetPathLabel: "Target config path",
    snippetLabel: "Copy this snippet into your client config",
    copySnippet: "Copy Snippet",
    shortcutBtn: "Create Desktop Shortcut",
    shortcutCreated: "Desktop shortcut created",
    shortcutUpdated: "Desktop shortcut updated",
    trashTitle: "Trash Recovery",
    trashEmpty: "Trash is empty",
    backupsTitle: "Backups & Config Restore",
    backupsEmpty: "No backup snapshots yet",
    restoreBtn: "Restore",
    colFile: "File",
    colKind: "Kind",
    colTarget: "Source / Target",
    colTime: "Timestamp",
    colSize: "Size",
    colAction: "Action",
    restoreConfirmTitle: "Confirm Backup Restore",
    restoreConfigNote: "This snapshot will overwrite config.toml (the current config is automatically backed up first).",
    restoreMdNote: "Confirm target type and restore path:",
    restoreTargetKind: "Target Kind",
    restoreSpaceId: "Space ID",
    restoreRelPath: "Relative Path (e.g. L0/m_xxxx.md or p_xxxx.md)",
    restoreForceLabel: "Allow overwriting existing file (backs up current file first)",
    restoreConfirmBtn: "Restore Now",
    overwritePromptTitle: "Target File Exists",
    overwritePromptDesc: "Overwrite the existing file? A backup copy is created automatically first.",
    overwriteConfirmBtn: "Overwrite & Restore",
    close: "Close",
    noChanges: "No changes to save",
    readonlyTag: "AI RO",
    writableTag: "AI RW",
    storageExternal: "External",
    storageInRepo: "In-Repo",
    editModeNew: "New",
    editModeEdit: "Edit",
    untitled: "(Untitled)",
    allSpaces: "All spaces",
    noConfigSettingsHint: "config.toml is not initialized yet. Click below to bootstrap the default office space.",
    totalPrefix: "",
    totalSuffix: " items",
  },
};

const state = {
  token: "",
  tabId: "",
  lang: "zh",
  theme: "auto",
  view: "dashboard",
  heartbeatTimer: null,
  isShutDown: false,
  searchTimers: { memories: null, people: null, digest: null },
  searchSeq: { memories: 0, people: 0, digest: 0 },

  dashboard: null,
  settings: null,
  settingsDraft: null,
  allPeopleCache: [],

  // Memories view state
  memSpaceId: "",
  memLayer: "",
  memQuery: "",
  memIncludeInactive: true,
  memItems: [],
  memTotal: 0,
  memAllowedExtra: [],
  memSelectedId: "",
  memSelectedCard: null,
  memEditing: false,
  memEditMode: "edit",
  memDraft: null,
  memEditorError: null,

  // People view state
  peopleQuery: "",
  peopleStatus: "",
  peopleItems: [],
  peopleTotal: 0,
  peopleSelectedId: "",
  peopleSelectedCard: null,
  peopleEditing: false,
  peopleEditMode: "edit",
  peopleDraft: null,
  peopleEditorError: null,

  // Digest & Profile view state
  digestTab: "digests",
  digestQuery: "",
  digestKind: "",
  digestItems: [],
  digestTotal: 0,
  digestSelectedId: "",
  digestSelectedCard: null,
  digestEditing: false,
  digestEditMode: "edit",
  digestDraft: null,
  digestEditorError: null,
  profileData: null,

  // Settings & Recovery state
  connectClient: "workbuddy",
  connectMode: "office_rw",
  connectSpaceId: "office",
  connectSnippet: null,
  trashItems: [],
  backupItems: [],

  // Quick command palette state
  cmdOpen: false,
  cmdQuery: "",
  cmdIndex: 0,
  cmdItems: [],
};

function t(key) {
  const dict = I18N[state.lang] || I18N.zh;
  return dict[key] ?? I18N.zh[key] ?? key;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function todayIso() {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function formatBytes(bytes) {
  const n = Number(bytes) || 0;
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function parseListInput(raw) {
  return String(raw ?? "")
    .split(/[,，\n]+/)
    .map((s) => s.trim())
    .filter(Boolean);
}

function layerLabel(layer, full = false) {
  if (layer === "L0") return t(full ? "layerL0Full" : "layerL0");
  if (layer === "L1") return t(full ? "layerL1Full" : "layerL1");
  if (layer === "L2") return t(full ? "layerL2Full" : "layerL2");
  if (layer === "people") return t("navPeople");
  if (layer === "digest") return t("digestTabList");
  return layer || "";
}

function statusLabel(raw) {
  const key = String(raw ?? "").trim().toLowerCase();
  if (key === "active") return t("statusActive");
  if (key === "on_hold") return t("statusOnHold");
  if (key === "support_on_demand") return t("statusSupportOnDemand");
  if (key === "closed") return t("statusClosed");
  if (key === "archived") return t("statusArchived");
  if (key === "current") return t("valCurrent");
  if (key === "superseded") return t("valSuperseded");
  if (key === "historical") return t("valHistorical");
  if (key === "deprecated") return t("valDeprecated");
  return raw || "";
}

function renderStatusBadge(raw) {
  const key = String(raw ?? "").trim().toLowerCase();
  let cls = "badge";
  let dot = "status-dot-muted";
  if (key === "active" || key === "current") {
    cls = "badge badge-ok";
    dot = "status-dot-ok";
  } else if (key === "on_hold") {
    cls = "badge badge-warn";
    dot = "status-dot-warn";
  } else if (key === "support_on_demand") {
    cls = "badge badge-accent";
    dot = "status-dot-accent";
  } else if (key === "deprecated") {
    cls = "badge badge-danger";
    dot = "status-dot-danger";
  }
  return `<span class="${cls}"><span class="status-dot ${dot}" aria-hidden="true"></span><span>${escapeHtml(statusLabel(raw))}</span></span>`;
}

function resolvePersonName(pid) {
  const hit = state.allPeopleCache.find((p) => p.id === pid);
  return hit && hit.name ? hit.name : "";
}

function personInitials(name) {
  const cleaned = String(name ?? "").trim();
  if (!cleaned) return "?";
  // CJK name: show last 1-2 characters or first character if 2+ chars
  if (/[\u4e00-\u9fff]/.test(cleaned)) {
    const cjk = cleaned.replace(/\s+/g, "");
    return cjk.length >= 2 ? cjk.slice(-2) : cjk.slice(0, 1);
  }
  const parts = cleaned.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }
  return cleaned.slice(0, 2).toUpperCase();
}

function personAvatarTone(seed) {
  const str = String(seed ?? "");
  let hash = 0;
  for (let i = 0; i < str.length; i += 1) {
    hash = (hash * 31 + str.charCodeAt(i)) >>> 0;
  }
  return `avatar-tone-${hash % 6}`;
}

function cleanSnippetForList(raw) {
  let s = String(raw ?? "");
  // Resolve wikilinks [[p_xxxx|Label]] or [[p_xxxx]] to clean readable names
  s = s.replace(/\[\[([^\]\n]+)\]\]/g, (_, inner) => {
    const pipeIdx = inner.indexOf("|");
    const target = (pipeIdx >= 0 ? inner.slice(0, pipeIdx) : inner).split("#")[0].trim();
    const label = (pipeIdx >= 0 ? inner.slice(pipeIdx + 1) : "").trim();
    if (label) return label;
    if (/^p_[a-f0-9]+$/i.test(target)) {
      return resolvePersonName(target) || target;
    }
    return target;
  });
  // Strip raw Markdown formatting noise while preserving [private] markers
  s = s
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/(^|\s)#{1,6}\s+/g, "$1")
    .replace(/(^|\s)[-*+]\s+\[[ xX]\]\s+/g, "$1")
    .replace(/(^|\s)[-*+]\s+/g, "$1")
    .replace(/(^|\s)>\s+/g, "$1")
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/\*([^*]+)\*/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/\[([^\]\n]+)\]\([^)\n]+\)/g, "$1")
    .replace(/\s+/g, " ")
    .trim();
  return s;
}

function safeHref(rawUrl) {
  const trimmed = String(rawUrl ?? "").trim();
  if (!trimmed || /[\u0000-\u001f\u007f]/.test(trimmed)) return null;
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    return null;
  }
  const proto = parsed.protocol.toLowerCase();
  if (proto !== "http:" && proto !== "https:" && proto !== "mailto:") {
    return null;
  }
  return parsed.href;
}

function renderInlineMarkdown(text) {
  const raw = String(text ?? "");
  const tokenRe =
    /(`[^`]+`|\*\*[^*\n]+\*\*|\*[^*\n]+\*|\[[^\]\n]+\]\([^)\n]+\)|\[\[[^\]\n]+\]\])/g;
  let out = "";
  let last = 0;
  let match;
  while ((match = tokenRe.exec(raw)) !== null) {
    out += escapeHtml(raw.slice(last, match.index));
    const tok = match[0];
    if (tok.startsWith("`") && tok.endsWith("`")) {
      out += `<code>${escapeHtml(tok.slice(1, -1))}</code>`;
    } else if (tok.startsWith("**") && tok.endsWith("**")) {
      out += `<strong>${escapeHtml(tok.slice(2, -2))}</strong>`;
    } else if (tok.startsWith("*") && tok.endsWith("*")) {
      out += `<em>${escapeHtml(tok.slice(1, -1))}</em>`;
    } else if (tok.startsWith("[[") && tok.endsWith("]]")) {
      const inner = tok.slice(2, -2).trim();
      const pipeIdx = inner.indexOf("|");
      const rawTarget = (pipeIdx >= 0 ? inner.slice(0, pipeIdx) : inner).split("#")[0].trim();
      const explicitDisplay = pipeIdx >= 0 ? inner.slice(pipeIdx + 1).trim() : "";
      if (/^m_[a-f0-9]+$/i.test(rawTarget)) {
        const display = explicitDisplay || rawTarget;
        out += `<button type="button" class="wikilink-btn" data-wikilink-kind="card" data-wikilink-id="${escapeHtml(rawTarget)}">${escapeHtml(display)}</button>`;
      } else if (/^p_[a-f0-9]+$/i.test(rawTarget)) {
        const display = explicitDisplay || resolvePersonName(rawTarget) || rawTarget;
        out += `<button type="button" class="wikilink-btn" data-wikilink-kind="person" data-wikilink-id="${escapeHtml(rawTarget)}">${escapeHtml(display)}</button>`;
      } else {
        out += escapeHtml(tok);
      }
    } else {
      const mLink = /^\[([^\]\n]+)\]\(([^)\n]+)\)$/.exec(tok);
      if (mLink) {
        const href = safeHref(mLink[2]);
        if (href) {
          out += `<a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">${escapeHtml(mLink[1])}</a>`;
        } else {
          out += escapeHtml(mLink[1]);
        }
      } else {
        out += escapeHtml(tok);
      }
    }
    last = match.index + tok.length;
  }
  out += escapeHtml(raw.slice(last));
  return out;
}

function renderMarkdownBlocks(rawText) {
  const lines = String(rawText ?? "").replace(/\r\n/g, "\n").split("\n");
  const out = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    // Fenced code blocks
    const fenceMatch = /^[ ]{0,3}(`{3,}|~{3,})(.*)$/.exec(line);
    if (fenceMatch) {
      const fenceChar = fenceMatch[1][0];
      const fenceLen = fenceMatch[1].length;
      const closeRe = new RegExp(`^[ ]{0,3}${fenceChar}{${fenceLen},}[ \\t]*$`);
      const buf = [];
      i += 1;
      while (i < lines.length && !closeRe.test(lines[i])) {
        buf.push(lines[i]);
        i += 1;
      }
      if (i < lines.length) i += 1;
      out.push(`<pre><code>${escapeHtml(buf.join("\n"))}</code></pre>`);
      continue;
    }

    if (!line.trim()) {
      i += 1;
      continue;
    }

    // Horizontal rule
    if (/^[ ]{0,3}(?:[-*_][ \t]*){3,}$/.test(line)) {
      out.push("<hr>");
      i += 1;
      continue;
    }

    // ATX headings
    const headingMatch = /^[ ]{0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$/.exec(line);
    if (headingMatch) {
      const level = headingMatch[1].length;
      out.push(`<h${level}>${renderInlineMarkdown(headingMatch[2])}</h${level}>`);
      i += 1;
      continue;
    }

    // Blockquote
    if (/^[ ]{0,3}>/.test(line)) {
      const buf = [];
      while (i < lines.length && /^[ ]{0,3}>/.test(lines[i])) {
        buf.push(lines[i].replace(/^[ ]{0,3}>[ ]?/, ""));
        i += 1;
      }
      out.push(`<blockquote>${renderMarkdownBlocks(buf.join("\n"))}</blockquote>`);
      continue;
    }

    // Unordered list (including task checkboxes `- [ ]` / `- [x]`)
    if (/^[ ]{0,3}[-*+][ \t]+/.test(line)) {
      const items = [];
      let allTasks = true;
      while (i < lines.length && /^[ ]{0,3}[-*+][ \t]+/.test(lines[i])) {
        const content = lines[i].replace(/^[ ]{0,3}[-*+][ \t]+/, "");
        const taskMatch = /^\[([ xX])\][ \t]+(.*)$/.exec(content);
        if (taskMatch) {
          const checked = taskMatch[1].toLowerCase() === "x";
          items.push(
            `<li class="md-task-item"><span class="md-task-box ${checked ? "is-checked" : ""}" aria-hidden="true">${checked ? ICON_CHECK_SM : ""}</span><span class="md-task-text ${checked ? "is-checked" : ""}">${renderInlineMarkdown(taskMatch[2])}</span></li>`
          );
        } else {
          allTasks = false;
          items.push(`<li>${renderInlineMarkdown(content)}</li>`);
        }
        i += 1;
      }
      out.push(`<ul${allTasks ? ' class="md-task-list"' : ""}>${items.join("")}</ul>`);
      continue;
    }

    // Ordered list
    if (/^[ ]{0,3}\d+\.[ \t]+/.test(line)) {
      const items = [];
      while (i < lines.length && /^[ ]{0,3}\d+\.[ \t]+/.test(lines[i])) {
        items.push(`<li>${renderInlineMarkdown(lines[i].replace(/^[ ]{0,3}\d+\.[ \t]+/, ""))}</li>`);
        i += 1;
      }
      out.push(`<ol>${items.join("")}</ol>`);
      continue;
    }

    // Paragraph (stop at block boundaries)
    const para = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !/^[ ]{0,3}(`{3,}|~{3,}|#{1,6}[ \t]|>|[-*+][ \t]+|\d+\.[ \t]+|(?:[-*_][ \t]*){3,}$)/.test(lines[i])
    ) {
      para.push(lines[i]);
      i += 1;
    }
    out.push(`<p>${para.map(renderInlineMarkdown).join("<br>")}</p>`);
  }
  return out.join("");
}

function renderPrivatePanel(innerRaw) {
  const safeInner = renderMarkdownBlocks(innerRaw);
  return `<details class="private-block"><summary class="private-block-summary">${ICON_LOCK}<span>${escapeHtml(t("privateBlockLabel"))}</span></summary><div class="private-block-body">${safeInner}</div></details>`;
}

function updateSearchInputFocus(root, id, caret) {
  const next = root.querySelector(`#${id}`);
  if (!next) return;
  next.focus();
  if (typeof caret === "number") {
    try {
      next.setSelectionRange(caret, caret);
    } catch {
      // input[type=search] may ignore setSelectionRange in some browsers
    }
  }
}

function confirmAction({ title, message, confirmLabel, onConfirm }) {
  openModal({
    title,
    bodyHtml: `<p>${escapeHtml(message)}</p>`,
    buttons: [
      { label: t("cancel"), className: "btn btn-secondary", onClick: () => closeModal() },
      {
        label: confirmLabel,
        className: "btn btn-danger",
        onClick: async () => {
          closeModal();
          await onConfirm();
        },
      },
    ],
  });
}

function updateFenceState(line, fenceChar, fenceLen) {
  if (fenceChar) {
    const closeRe = new RegExp(`^[ ]{0,3}${fenceChar}{${fenceLen},}[ \\t]*$`);
    if (closeRe.test(line)) {
      return { fenceChar: "", fenceLen: 0, isFenceLine: true };
    }
    return { fenceChar, fenceLen, isFenceLine: false };
  }
  const openMatch = /^[ ]{0,3}(`{3,}|~{3,})(.*)$/.exec(line);
  if (openMatch) {
    const marker = openMatch[1];
    const info = openMatch[2] || "";
    if (marker[0] === "`" && info.includes("`")) {
      return { fenceChar: "", fenceLen: 0, isFenceLine: false };
    }
    return { fenceChar: marker[0], fenceLen: marker.length, isFenceLine: true };
  }
  return { fenceChar: "", fenceLen: 0, isFenceLine: false };
}

function clearSearchTimers(scope = null) {
  const keys = scope ? [scope] : ["memories", "people", "digest"];
  for (const key of keys) {
    if (state.searchTimers[key] !== null) {
      clearTimeout(state.searchTimers[key]);
      state.searchTimers[key] = null;
    }
    state.searchSeq[key] += 1;
  }
}

export function mergeSelectedPeople(existingPeople, renderedIds, checkedIds) {
  const existing = Array.isArray(existingPeople) ? existingPeople : [];
  const renderedSet = new Set(
    Array.isArray(renderedIds) ? renderedIds : Array.from(renderedIds || [])
  );
  const result = [];
  const seen = new Set();
  for (const rawId of existing) {
    const id = typeof rawId === "string" ? rawId.trim() : "";
    if (!id || renderedSet.has(id) || seen.has(id)) continue;
    seen.add(id);
    result.push(id);
  }
  for (const rawId of checkedIds || []) {
    const id = typeof rawId === "string" ? rawId.trim() : "";
    if (!id || seen.has(id)) continue;
    seen.add(id);
    result.push(id);
  }
  return result;
}

export function renderSafeMarkdown(rawText) {
  const src = String(rawText ?? "").replace(/\r\n/g, "\n");
  // Mirror src/memdock/cards.py::strip_private_blocks: track fenced code blocks
  // and nested <private> depth while scanning every tag on each line so no
  // private segment can ever leak uncollapsed.
  const lines = src.split("\n");
  const segments = [];
  let publicBuf = [];
  let privateBuf = [];
  let depth = 0;
  let fenceChar = "";
  let fenceLen = 0;

  const flushPublic = () => {
    if (publicBuf.length) {
      segments.push({ kind: "public", text: publicBuf.join("\n") });
      publicBuf = [];
    }
  };
  const flushPrivate = () => {
    segments.push({ kind: "private", text: privateBuf.join("\n") });
    privateBuf = [];
  };

  const tagRe = /<\/?private>/gi;
  for (const line of lines) {
    const inFence = Boolean(fenceChar);
    const nextFence = updateFenceState(line, fenceChar, fenceLen);
    fenceChar = nextFence.fenceChar;
    fenceLen = nextFence.fenceLen;

    if (inFence || nextFence.isFenceLine) {
      if (depth === 0) publicBuf.push(line);
      else privateBuf.push(line);
      continue;
    }

    let pos = 0;
    let publicLine = "";
    let privateLine = "";
    let sawTag = false;
    tagRe.lastIndex = 0;
    let match;
    while ((match = tagRe.exec(line)) !== null) {
      sawTag = true;
      const chunk = line.slice(pos, match.index);
      if (chunk) {
        if (depth === 0) publicLine += chunk;
        else privateLine += chunk;
      }
      const tag = match[0].toLowerCase();
      if (tag === "<private>") {
        if (depth === 0) {
          if (publicLine) {
            publicBuf.push(publicLine);
            publicLine = "";
          }
          flushPublic();
          privateLine = "";
        }
        depth += 1;
      } else if (depth > 0) {
        depth -= 1;
        if (depth === 0) {
          if (privateLine) {
            privateBuf.push(privateLine);
            privateLine = "";
          }
          flushPrivate();
        }
      } else {
        publicLine += match[0];
      }
      pos = match.index + match[0].length;
    }

    const tail = line.slice(pos);
    if (depth === 0) {
      publicLine += tail;
      if (publicLine || !sawTag) publicBuf.push(publicLine);
    } else {
      privateLine += tail;
      if (privateLine || !sawTag) privateBuf.push(privateLine);
    }
  }

  if (depth > 0) {
    flushPrivate();
  } else {
    flushPublic();
  }

  const html = segments
    .map((seg) =>
      seg.kind === "private" ? renderPrivatePanel(seg.text) : renderMarkdownBlocks(seg.text)
    )
    .join("");
  return `<div class="md-preview">${html || `<p class="muted">${escapeHtml(t("empty"))}</p>`}</div>`;
}

// ---------------------------------------------------------------------------
// Token Bootstrap, Theme & Lifecycle
// ---------------------------------------------------------------------------

function bootstrapToken() {
  const hash = window.location.hash || "";
  if (hash.startsWith("#")) {
    const params = new URLSearchParams(hash.slice(1));
    const hashToken = params.get("token");
    if (hashToken && hashToken.trim()) {
      const cleanToken = hashToken.trim();
      sessionStorage.setItem(TOKEN_STORAGE_KEY, cleanToken);
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
      return cleanToken;
    }
  }
  return (sessionStorage.getItem(TOKEN_STORAGE_KEY) || "").trim();
}

function getOrCreateTabId() {
  let id = sessionStorage.getItem(TAB_ID_STORAGE_KEY);
  if (id && id.trim()) return id.trim();
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    id = `tab_${crypto.randomUUID()}`;
  } else {
    const bytes = new Uint8Array(12);
    crypto.getRandomValues(bytes);
    id = `tab_${Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("")}`;
  }
  sessionStorage.setItem(TAB_ID_STORAGE_KEY, id);
  return id;
}

function updateThemeIcon(theme) {
  const iconEl = document.getElementById("theme-icon");
  if (!iconEl) return;
  if (theme === "dark") {
    iconEl.innerHTML = '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>';
  } else if (theme === "light") {
    iconEl.innerHTML =
      '<circle cx="12" cy="12" r="4"></circle><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"></path>';
  } else {
    iconEl.innerHTML =
      '<circle cx="12" cy="12" r="9"></circle><path d="M12 3a9 9 0 0 0 0 18V3z" fill="currentColor" stroke="none"></path>';
  }
}

function applyTheme(theme) {
  state.theme = theme;
  try {
    localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // ignore storage errors
  }
  if (theme === "light" || theme === "dark") {
    document.documentElement.setAttribute("data-theme", theme);
  } else {
    document.documentElement.removeAttribute("data-theme");
  }
  const labelEl = document.getElementById("theme-label");
  if (labelEl) {
    labelEl.textContent =
      theme === "light" ? t("themeLight") : theme === "dark" ? t("themeDark") : t("themeAuto");
  }
  updateThemeIcon(theme);
}

function applyChromeTranslations() {
  document.documentElement.lang = state.lang === "en" ? "en" : "zh-CN";
  document.title = state.lang === "en" ? "MemDock Workbench" : "MemDock 工作台";
  const brandSub = document.getElementById("brand-subtitle");
  if (brandSub) brandSub.textContent = t("brandSub");
  const skipLink = document.getElementById("skip-to-main");
  if (skipLink) skipLink.textContent = t("skipToMain");
  const localStatus = document.getElementById("sidebar-local-status");
  if (localStatus) localStatus.textContent = t("localStatus");
  const langBtn = document.getElementById("btn-lang");
  if (langBtn) langBtn.textContent = t("langToggle");

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (key) el.textContent = t(key);
  });

  const cmdInput = document.getElementById("cmd-palette-input");
  if (cmdInput) cmdInput.placeholder = t("cmdPlaceholder");
  const cmdFooterNav = document.getElementById("cmd-footer-nav");
  if (cmdFooterNav) cmdFooterNav.textContent = t("cmdFooterNav");

  const shortcutHint = document.getElementById("cmd-shortcut-hint");
  if (shortcutHint) {
    const isMac = typeof navigator !== "undefined" && /Mac|iPhone|iPad/i.test(navigator.platform || navigator.userAgent || "");
    shortcutHint.textContent = isMac ? "⌘K" : "Ctrl K";
  }

  const authTitle = document.getElementById("auth-gate-title");
  const authDesc = document.getElementById("auth-gate-desc");
  const authHint = document.getElementById("auth-gate-hint");
  if (authTitle) authTitle.textContent = t("authTitle");
  if (authDesc) authDesc.textContent = t("authDesc");
  if (authHint) authHint.textContent = t("authHint");

  const sdTitle = document.getElementById("shutdown-title");
  const sdDesc = document.getElementById("shutdown-desc");
  if (sdTitle) sdTitle.textContent = t("shutdownTitle");
  if (sdDesc) sdDesc.textContent = t("shutdownDesc");

  applyTheme(state.theme);
  updatePageHeader();
}

function updatePageHeader() {
  const titleMap = {
    dashboard: ["navDashboard", "subDashboard"],
    memories: ["navMemories", "subMemories"],
    people: ["navPeople", "subPeople"],
    digest: ["navDigest", "subDigest"],
    settings: ["navSettings", "subSettings"],
  };
  const [tk, sk] = titleMap[state.view] || titleMap.dashboard;
  const pt = document.getElementById("page-title");
  const ps = document.getElementById("page-subtitle");
  if (pt) pt.textContent = t(tk);
  if (ps) ps.textContent = t(sk);
}

function countAuditIssues(audit) {
  if (!audit) return 0;
  return (
    (audit.overdue_reviews?.length || 0) +
    (audit.stale_active_l0?.length || 0) +
    (audit.metadata_reminders?.length || 0) +
    (audit.unverified_people?.length || 0) +
    (audit.broken_links?.length || 0) +
    (audit.duplicate_titles?.length || 0)
  );
}

function updateSidebarBadges() {
  const auditEl = document.getElementById("nav-badge-audit");
  const trashEl = document.getElementById("nav-badge-trash");
  const homeEl = document.getElementById("sidebar-home-path");
  if (homeEl && state.dashboard?.memory_home) {
    homeEl.textContent = state.dashboard.memory_home;
    homeEl.title = state.dashboard.memory_home;
  }
  if (auditEl) {
    const count = countAuditIssues(state.dashboard?.dream_audit);
    auditEl.textContent = String(count);
    auditEl.setAttribute("aria-label", `${count} ${t("navAuditAria")}`);
    auditEl.hidden = count === 0;
  }
  if (trashEl) {
    const count = state.dashboard?.doctor?.trash_count || 0;
    trashEl.textContent = String(count);
    trashEl.setAttribute("aria-label", `${count} ${t("navTrashAria")}`);
    trashEl.hidden = count === 0;
  }
}

async function apiRequest(path, options = {}) {
  const { method = "GET", body = undefined, suppressAuthOverlay = false } = options;
  const headers = { "X-MemDock-Token": state.token };
  const init = { method, headers };
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  const resp = await fetch(path, init);
  let data = null;
  try {
    data = await resp.json();
  } catch {
    data = null;
  }
  if (!resp.ok) {
    if (resp.status === 401 && !suppressAuthOverlay) {
      showAuthGate();
    }
    const errObj = data?.error || {};
    const err = new Error(errObj.message || `HTTP ${resp.status}`);
    err.status = resp.status;
    err.code = errObj.code || `HTTP_${resp.status}`;
    err.details = errObj.details || {};
    throw err;
  }
  return data;
}

function showAuthGate() {
  clearSearchTimers();
  closeCommandPalette();
  const shell = document.getElementById("app-shell");
  const gate = document.getElementById("auth-gate");
  if (shell) shell.hidden = true;
  if (gate) gate.hidden = false;
  if (state.heartbeatTimer) {
    clearInterval(state.heartbeatTimer);
    state.heartbeatTimer = null;
  }
}

function showShutdownOverlay() {
  clearSearchTimers();
  closeCommandPalette();
  state.isShutDown = true;
  if (state.heartbeatTimer) {
    clearInterval(state.heartbeatTimer);
    state.heartbeatTimer = null;
  }
  const shell = document.getElementById("app-shell");
  const ov = document.getElementById("shutdown-overlay");
  if (shell) shell.hidden = true;
  if (ov) ov.hidden = false;
}

function sendHeartbeat() {
  if (!state.token || state.isShutDown) return;
  fetch("/api/heartbeat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-MemDock-Token": state.token,
    },
    body: JSON.stringify({ tab_id: state.tabId }),
  }).catch(() => {});
}

function sendTabClose() {
  if (!state.token || state.isShutDown) return;
  fetch("/api/tab-close", {
    method: "POST",
    keepalive: true,
    headers: {
      "Content-Type": "application/json",
      "X-MemDock-Token": state.token,
    },
    body: JSON.stringify({ tab_id: state.tabId }),
  }).catch(() => {});
}

async function copyText(text, triggerBtn = null) {
  let ok = false;
  try {
    await navigator.clipboard.writeText(String(text ?? ""));
    ok = true;
  } catch {
    try {
      const ta = document.createElement("textarea");
      ta.value = String(text ?? "");
      ta.setAttribute("readonly", "");
      ta.className = "sr-only";
      document.body.appendChild(ta);
      ta.select();
      ok = document.execCommand("copy");
      ta.remove();
    } catch {
      ok = false;
    }
  }
  if (ok) {
    showToast(t("copied"), "ok");
    if (triggerBtn && triggerBtn.isConnected) {
      const prev = triggerBtn.textContent;
      triggerBtn.textContent = `${t("copiedShort")} ✓`;
      setTimeout(() => {
        if (triggerBtn.isConnected) triggerBtn.textContent = prev;
      }, 1600);
    }
    return true;
  }
  showToast(t("copyFailed"), "error");
  return false;
}

function showToast(message, variant = "info", action = null) {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const el = document.createElement("div");
  el.className = `toast ${variant === "ok" ? "toast-ok" : variant === "error" ? "toast-error" : ""}`;
  el.setAttribute("role", variant === "error" ? "alert" : "status");
  const msg = document.createElement("span");
  msg.textContent = message;
  el.appendChild(msg);
  if (action && action.label && typeof action.onClick === "function") {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "toast-action";
    btn.textContent = action.label;
    btn.addEventListener("click", () => {
      el.remove();
      action.onClick();
    });
    el.appendChild(btn);
  }
  container.appendChild(el);
  const ttl = action ? 7000 : 3400;
  setTimeout(() => {
    if (el.parentNode) el.remove();
  }, ttl);
}

let activeModalCancel = null;
let modalReturnFocus = null;
let cmdReturnFocus = null;

function getFocusableElements(container) {
  if (!container) return [];
  return Array.from(
    container.querySelectorAll(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    )
  ).filter((el) => el.offsetParent !== null && !el.closest("[hidden]"));
}

function trapFocusInContainer(container, event) {
  if (event.key !== "Tab" || !container) return;
  const focusables = getFocusableElements(container);
  if (!focusables.length) {
    event.preventDefault();
    return;
  }
  const first = focusables[0];
  const last = focusables[focusables.length - 1];
  const active = document.activeElement;
  if (event.shiftKey) {
    if (active === first || !container.contains(active)) {
      event.preventDefault();
      last.focus();
    }
  } else if (active === last || !container.contains(active)) {
    event.preventDefault();
    first.focus();
  }
}

function restoreFocus(el) {
  if (el && el.isConnected && typeof el.focus === "function") {
    try {
      el.focus({ preventScroll: true });
    } catch {
      el.focus();
    }
  }
}

function openModal({ title, bodyHtml, buttons = [], onBind = null, onClose = null }) {
  closeCommandPalette({ restore: false });
  const backdrop = document.getElementById("modal-root");
  const titleEl = document.getElementById("modal-title");
  const bodyEl = document.getElementById("modal-body");
  const footerEl = document.getElementById("modal-footer");
  if (!backdrop || !titleEl || !bodyEl || !footerEl) return;

  modalReturnFocus = document.activeElement;
  titleEl.textContent = title;
  bodyEl.innerHTML = bodyHtml;
  footerEl.innerHTML = "";
  activeModalCancel = onClose;

  for (const cfg of buttons) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = cfg.className || "btn btn-secondary";
    btn.textContent = cfg.label;
    btn.addEventListener("click", () => cfg.onClick());
    footerEl.appendChild(btn);
  }
  backdrop.hidden = false;
  if (typeof onBind === "function") onBind(bodyEl);
  const dialog = backdrop.querySelector(".modal-dialog");
  const focusables = getFocusableElements(dialog);
  const target = focusables.find((el) => el.id !== "modal-close-btn") || focusables[0];
  if (target) target.focus();
}

function closeModal({ restore = true } = {}) {
  const backdrop = document.getElementById("modal-root");
  const wasOpen = Boolean(backdrop && !backdrop.hidden);
  if (backdrop) backdrop.hidden = true;
  if (typeof activeModalCancel === "function") {
    const fn = activeModalCancel;
    activeModalCancel = null;
    fn();
  }
  if (wasOpen && restore) {
    const prev = modalReturnFocus;
    modalReturnFocus = null;
    restoreFocus(prev);
  } else if (!restore) {
    modalReturnFocus = null;
  }
}

function renderEditorErrorBox(err) {
  if (!err) return "";
  if (err.code === "SECRET_DETECTED") {
    return `<div class="banner banner-danger">
      <div class="banner-content">
        <div class="banner-title">${escapeHtml(t("secretAlertTitle"))}</div>
        <div class="banner-desc">${escapeHtml(t("secretAlertDesc"))}<br><span class="mono small">${escapeHtml(err.message)}</span></div>
      </div>
    </div>`;
  }
  if (err.code === "GUARD_FAILED") {
    const diag = err.details?.diagnostics;
    return `<div class="banner banner-danger">
      <div class="banner-content">
        <div class="banner-title">${escapeHtml(t("guardAlertTitle"))}</div>
        <div class="banner-desc">${escapeHtml(err.message)}${diag ? `<pre>${escapeHtml(diag)}</pre>` : ""}</div>
      </div>
    </div>`;
  }
  return `<div class="banner banner-danger">
    <div class="banner-content">
      <div class="banner-title">${escapeHtml(err.code || "ERROR")}</div>
      <div class="banner-desc">${escapeHtml(err.message)}</div>
    </div>
  </div>`;
}

function bindWikilinkClicks(rootEl) {
  rootEl.querySelectorAll("[data-wikilink-id]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const kind = btn.getAttribute("data-wikilink-kind");
      const id = btn.getAttribute("data-wikilink-id");
      if (!id) return;
      if (kind === "person") {
        await navigateToPerson(id);
      } else {
        await navigateToCard(state.memSpaceId, id);
      }
    });
  });
}

function insertPrivateWrapper(textarea) {
  if (!textarea) return;
  const start = textarea.selectionStart ?? textarea.value.length;
  const end = textarea.selectionEnd ?? textarea.value.length;
  const before = textarea.value.slice(0, start);
  const selected = textarea.value.slice(start, end);
  const after = textarea.value.slice(end);
  const wrapped = selected
    ? `<private>\n${selected}\n</private>`
    : `<private>\n\n</private>`;
  textarea.value = before + wrapped + after;
  const cursorPos = selected ? before.length + wrapped.length : before.length + "<private>\n".length;
  textarea.focus();
  textarea.setSelectionRange(cursorPos, cursorPos);
  textarea.dispatchEvent(new Event("input", { bubbles: true }));
}

function formatConflictServerCard(card) {
  if (!card) return "";
  const lines = [
    `title: ${card.title || card.name || ""}`,
    `version: ${card.version || ""}`,
    `updated: ${card.updated || ""}`,
    "",
    card.body ?? card.content ?? "",
  ];
  return lines.join("\n");
}

function formatConflictDraft(draft) {
  if (!draft) return "";
  const lines = [
    `title: ${draft.title || draft.name || ""}`,
    "",
    draft.body ?? "",
  ];
  return lines.join("\n");
}

function openVersionConflictModal({ draft, serverCard, onLoadLatest, onForceSave }) {
  openModal({
    title: t("conflictTitle"),
    bodyHtml: `
      <p class="muted">${escapeHtml(t("conflictDesc"))}</p>
      <div class="conflict-compare">
        <div class="conflict-pane">
          <div class="small"><strong>${escapeHtml(t("conflictDraftLabel"))}</strong></div>
          <pre>${escapeHtml(formatConflictDraft(draft))}</pre>
        </div>
        <div class="conflict-pane">
          <div class="small"><strong>${escapeHtml(t("conflictServerLabel"))}</strong></div>
          <pre>${escapeHtml(formatConflictServerCard(serverCard))}</pre>
        </div>
      </div>
    `,
    buttons: [
      { label: t("conflictKeepDraft"), className: "btn btn-secondary", onClick: () => closeModal() },
      {
        label: t("conflictLoadLatest"),
        className: "btn btn-secondary",
        onClick: () => {
          closeModal();
          onLoadLatest(serverCard);
        },
      },
      {
        label: t("conflictForceSave"),
        className: "btn btn-primary",
        onClick: () => {
          closeModal();
          onForceSave(serverCard);
        },
      },
    ],
  });
}

// ---------------------------------------------------------------------------
// Quick Command & Search Palette (Cmd/Ctrl + K)
// ---------------------------------------------------------------------------

function buildCommandItems(rawQuery) {
  const q = String(rawQuery ?? "").trim().toLowerCase();
  const matches = (...parts) => !q || parts.some((p) => String(p ?? "").toLowerCase().includes(q));
  const groups = [];

  // 1. Spaces
  const spaces = state.dashboard?.overview?.spaces || [];
  const spaceRows = spaces
    .filter((sp) => matches(sp.space_id, sp.preset, t("spacesOverview")))
    .map((sp) => ({
      id: `space:${sp.space_id}`,
      title: sp.space_id,
      meta: `${layerLabel("L0")} ${sp.counts?.L0_active || 0} · ${layerLabel("L1")} ${sp.counts?.L1_current || 0}`,
      badge: sp.read_only ? t("readonlyTag") : t("writableTag"),
      run: async () => {
        state.memSpaceId = sp.space_id;
        state.memSelectedId = "";
        state.memSelectedCard = null;
        state.memEditing = false;
        await switchView("memories");
      },
    }));
  if (spaceRows.length) groups.push({ label: t("cmdGroupSpaces"), items: spaceRows });

  // 2. Memories (current space items)
  const cardRows = state.memItems
    .filter((c) => matches(c.title, c.id, c.snippet, (c.tags || []).join(" ")))
    .slice(0, 8)
    .map((c) => ({
      id: `card:${c.id}`,
      title: c.title || t("untitled"),
      meta: `${state.memSpaceId} · ${c.updated || ""}`,
      badge: layerLabel(c.layer),
      run: async () => {
        await navigateToCard(state.memSpaceId, c.id);
      },
    }));
  if (cardRows.length) groups.push({ label: t("cmdGroupCards"), items: cardRows });

  // 3. People
  const peopleRows = state.allPeopleCache
    .filter((p) => matches(p.name, p.id, p.org, p.role, (p.aliases || []).join(" ")))
    .slice(0, 6)
    .map((p) => ({
      id: `person:${p.id}`,
      title: p.name,
      meta: [p.org, p.role].filter(Boolean).join(" · ") || p.id,
      badge: p.status === "verified" ? t("peopleVerified") : t("peopleUnverified"),
      run: async () => {
        await navigateToPerson(p.id);
      },
    }));
  if (peopleRows.length) groups.push({ label: t("cmdGroupPeople"), items: peopleRows });

  // 4. Digests
  const digestRows = state.digestItems
    .filter((d) => matches(d.title, d.id, d.period, d.snippet))
    .slice(0, 5)
    .map((d) => ({
      id: `digest:${d.id}`,
      title: d.title,
      meta: d.period || d.updated || "",
      badge: d.digest_kind === "periodic" ? t("digestPeriodic") : t("digestActive"),
      run: async () => {
        state.digestTab = "digests";
        state.digestSelectedId = d.id;
        state.digestEditing = false;
        await switchView("digest");
      },
    }));
  if (digestRows.length) groups.push({ label: t("cmdGroupDigests"), items: digestRows });

  // 5. Actions
  const actions = [];
  if (state.dashboard?.initialized && spaces.length) {
    actions.push({
      id: "act:new-card",
      title: t("cmdActNewCard"),
      meta: state.memSpaceId || spaces[0].space_id,
      badge: t("navMemories"),
      run: async () => {
        if (!state.memSpaceId) state.memSpaceId = spaces[0].space_id;
        await switchView("memories");
        startNewCardDraft();
        renderCurrentView();
      },
    });
    actions.push({
      id: "act:new-person",
      title: t("cmdActNewPerson"),
      meta: "people/",
      badge: t("navPeople"),
      run: async () => {
        await switchView("people");
        startNewPersonDraft();
        renderCurrentView();
      },
    });
    actions.push({
      id: "act:new-digest",
      title: t("cmdActNewDigest"),
      meta: "user/digest/",
      badge: t("navDigest"),
      run: async () => {
        state.digestTab = "digests";
        await switchView("digest");
        startNewDigestDraft();
        renderCurrentView();
      },
    });
    actions.push({
      id: "act:catalog",
      title: t("cmdActCatalog"),
      meta: "user/catalog.md",
      badge: t("navDashboard"),
      run: async () => {
        try {
          await apiRequest("/api/ops/write-catalog", { method: "POST", body: {} });
          showToast(t("catalogExported"), "ok");
        } catch (err) {
          showToast(err.message, "error");
        }
      },
    });
  }
  actions.push(
    {
      id: "act:nav-dashboard",
      title: t("navDashboard"),
      meta: "",
      badge: "View",
      run: () => switchView("dashboard"),
    },
    {
      id: "act:nav-settings",
      title: t("navSettings"),
      meta: "",
      badge: "View",
      run: () => switchView("settings"),
    },
    {
      id: "act:theme",
      title: t("cmdActTheme"),
      meta: state.theme,
      badge: "UI",
      run: () => {
        const next = state.theme === "auto" ? "light" : state.theme === "light" ? "dark" : "auto";
        applyTheme(next);
      },
    },
    {
      id: "act:lang",
      title: t("cmdActLang"),
      meta: state.lang.toUpperCase(),
      badge: "UI",
      run: async () => {
        state.lang = state.lang === "zh" ? "en" : "zh";
        try {
          localStorage.setItem(LANG_STORAGE_KEY, state.lang);
        } catch {
          // ignore
        }
        applyChromeTranslations();
        if (state.view === "settings") await loadConnectSnippet();
        renderCurrentView();
      },
    },
    {
      id: "act:unlock",
      title: t("cmdActUnlock"),
      meta: "",
      badge: "Ops",
      run: async () => {
        try {
          const res = await apiRequest("/api/ops/unlock", { method: "POST", body: { force: false } });
          showToast(`${t("unlockedToast")}: ${(res.removed || []).length}`, "ok");
          await refreshCurrentView();
        } catch (err) {
          showToast(err.message, "error");
        }
      },
    }
  );
  const filteredActions = actions.filter((a) => matches(a.title, a.meta, a.badge));
  if (filteredActions.length) groups.push({ label: t("cmdGroupActions"), items: filteredActions });

  return groups;
}

function renderCommandPaletteList() {
  const listEl = document.getElementById("cmd-palette-list");
  if (!listEl) return;
  const groups = buildCommandItems(state.cmdQuery);
  const flat = [];
  let html = "";
  for (const grp of groups) {
    html += `<div class="cmd-group-label">${escapeHtml(grp.label)}</div>`;
    for (const item of grp.items) {
      const idx = flat.length;
      flat.push(item);
      html += `<button type="button" id="cmd-opt-${idx}" class="cmd-row ${idx === state.cmdIndex ? "is-active" : ""}" role="option" aria-selected="${idx === state.cmdIndex ? "true" : "false"}" data-cmd-idx="${idx}">
        <span class="cmd-row-main">
          <span class="badge">${escapeHtml(item.badge)}</span>
          <span class="cmd-row-title">${escapeHtml(item.title)}</span>
        </span>
        ${item.meta ? `<span class="cmd-row-meta">${escapeHtml(item.meta)}</span>` : ""}
      </button>`;
    }
  }
  state.cmdItems = flat;
  if (state.cmdIndex >= flat.length) state.cmdIndex = Math.max(0, flat.length - 1);
  listEl.innerHTML = html || `<div class="list-empty">${escapeHtml(t("cmdEmpty"))}</div>`;

  const inputEl = document.getElementById("cmd-palette-input");
  if (inputEl) {
    if (flat.length) {
      inputEl.setAttribute("aria-activedescendant", `cmd-opt-${state.cmdIndex}`);
    } else {
      inputEl.removeAttribute("aria-activedescendant");
    }
  }

  listEl.querySelectorAll("[data-cmd-idx]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const idx = Number(btn.getAttribute("data-cmd-idx"));
      const item = state.cmdItems[idx];
      closeCommandPalette({ restore: false });
      if (item && typeof item.run === "function") await item.run();
    });
  });

  const activeEl = listEl.querySelector(".cmd-row.is-active");
  if (activeEl && typeof activeEl.scrollIntoView === "function") {
    activeEl.scrollIntoView({ block: "nearest" });
  }
}

async function openCommandPalette() {
  const backdrop = document.getElementById("cmd-palette-root");
  const input = document.getElementById("cmd-palette-input");
  const trigger = document.getElementById("btn-cmd-palette");
  if (!backdrop || !input) return;
  closeModal({ restore: false });
  cmdReturnFocus = document.activeElement;
  state.cmdOpen = true;
  state.cmdQuery = "";
  state.cmdIndex = 0;
  input.value = "";
  backdrop.hidden = false;
  if (trigger) trigger.setAttribute("aria-expanded", "true");
  renderCommandPaletteList();
  input.focus();

  // Warm caches in background if empty so search spans cards, people, and digests
  const tasks = [];
  if (state.dashboard?.initialized) {
    if (!state.allPeopleCache.length) tasks.push(ensurePeopleCache());
    if (!state.memItems.length && state.memSpaceId) tasks.push(loadMemoriesList());
    if (!state.digestItems.length) tasks.push(loadDigestsList());
  }
  if (tasks.length) {
    await Promise.allSettled(tasks);
    if (state.cmdOpen) renderCommandPaletteList();
  }
}

function closeCommandPalette({ restore = true } = {}) {
  const backdrop = document.getElementById("cmd-palette-root");
  const trigger = document.getElementById("btn-cmd-palette");
  const wasOpen = state.cmdOpen;
  if (backdrop) backdrop.hidden = true;
  if (trigger) trigger.setAttribute("aria-expanded", "false");
  state.cmdOpen = false;
  if (wasOpen && restore) {
    const prev = cmdReturnFocus;
    cmdReturnFocus = null;
    restoreFocus(prev);
  } else if (!restore) {
    cmdReturnFocus = null;
  }
}

// ---------------------------------------------------------------------------
// Data Loaders & Cross-View Navigation
// ---------------------------------------------------------------------------

async function loadDashboard() {
  state.dashboard = await apiRequest("/api/dashboard");
  updateSidebarBadges();
  const spaces = state.dashboard?.overview?.spaces || [];
  if (!state.memSpaceId && spaces.length) {
    state.memSpaceId = spaces[0].space_id;
  } else if (state.memSpaceId && spaces.length && !spaces.some((s) => s.space_id === state.memSpaceId)) {
    state.memSpaceId = spaces[0].space_id;
  }
  if (spaces.length && !spaces.some((s) => s.space_id === state.connectSpaceId)) {
    state.connectSpaceId = spaces[0].space_id;
  }
}

async function ensurePeopleCache() {
  if (!state.dashboard?.initialized) {
    state.allPeopleCache = [];
    return;
  }
  try {
    const res = await apiRequest("/api/people?limit=200");
    state.allPeopleCache = res.items || [];
  } catch {
    state.allPeopleCache = [];
  }
}

async function loadMemoriesList() {
  if (!state.dashboard?.initialized || !state.memSpaceId) {
    state.memItems = [];
    state.memTotal = 0;
    state.memAllowedExtra = [];
    return;
  }
  const params = new URLSearchParams();
  if (state.memLayer) params.set("layer", state.memLayer);
  if (state.memQuery.trim()) params.set("q", state.memQuery.trim());
  params.set("include_inactive", state.memIncludeInactive ? "true" : "false");
  params.set("limit", "200");
  const res = await apiRequest(
    `/api/spaces/${encodeURIComponent(state.memSpaceId)}/cards?${params.toString()}`
  );
  state.memItems = res.items || [];
  state.memTotal = res.total || 0;
  state.memAllowedExtra = res.allowed_extra_fields || [];
}

async function loadCardDetail(spaceId, cardId) {
  if (!spaceId || !cardId) {
    state.memSelectedCard = null;
    return;
  }
  state.memSelectedCard = await apiRequest(
    `/api/spaces/${encodeURIComponent(spaceId)}/cards/${encodeURIComponent(cardId)}`
  );
}

async function loadPeopleList() {
  if (!state.dashboard?.initialized) {
    state.peopleItems = [];
    state.peopleTotal = 0;
    return;
  }
  const params = new URLSearchParams();
  if (state.peopleQuery.trim()) params.set("q", state.peopleQuery.trim());
  if (state.peopleStatus) params.set("status", state.peopleStatus);
  params.set("limit", "200");
  const res = await apiRequest(`/api/people?${params.toString()}`);
  state.peopleItems = res.items || [];
  state.peopleTotal = res.total || 0;
  if (!state.peopleQuery.trim() && !state.peopleStatus) {
    state.allPeopleCache = state.peopleItems;
  }
}

async function loadPersonDetail(personId) {
  if (!personId) {
    state.peopleSelectedCard = null;
    return;
  }
  state.peopleSelectedCard = await apiRequest(`/api/people/${encodeURIComponent(personId)}`);
}

async function loadDigestsList() {
  if (!state.dashboard?.initialized) {
    state.digestItems = [];
    state.digestTotal = 0;
    return;
  }
  const params = new URLSearchParams();
  if (state.digestQuery.trim()) params.set("q", state.digestQuery.trim());
  if (state.digestKind) params.set("kind", state.digestKind);
  params.set("limit", "200");
  const res = await apiRequest(`/api/digests?${params.toString()}`);
  state.digestItems = res.items || [];
  state.digestTotal = res.total || 0;
}

async function loadDigestDetail(digestId) {
  if (!digestId) {
    state.digestSelectedCard = null;
    return;
  }
  state.digestSelectedCard = await apiRequest(`/api/digests/${encodeURIComponent(digestId)}`);
}

async function loadProfileData() {
  state.profileData = await apiRequest("/api/profile");
}

function initSettingsDraftFromServer(s) {
  if (!s || !s.initialized || s.config_valid === false) {
    state.settingsDraft = null;
    return;
  }
  const spaceReadOnly = {};
  for (const sp of s.spaces || []) {
    spaceReadOnly[sp.space_id] = Boolean(sp.read_only);
  }
  const workspacePeopleAccess = {};
  for (const ws of s.workspaces || []) {
    workspacePeopleAccess[ws.workspace] = ws.people_access || "none";
  }
  state.settingsDraft = {
    global_read_only: Boolean(s.global_read_only),
    people_read_only: Boolean(s.people_read_only),
    digest_read_only: Boolean(s.digest_read_only),
    profile_read_only: Boolean(s.profile_read_only),
    space_read_only: spaceReadOnly,
    workspace_people_access: workspacePeopleAccess,
  };
}

function isSettingsDraftDirty() {
  const s = state.settings;
  const d = state.settingsDraft;
  if (!s || !d || !s.initialized || s.config_valid === false) return false;
  if (Boolean(s.global_read_only) !== Boolean(d.global_read_only)) return true;
  if (Boolean(s.people_read_only) !== Boolean(d.people_read_only)) return true;
  if (Boolean(s.digest_read_only) !== Boolean(d.digest_read_only)) return true;
  if (Boolean(s.profile_read_only) !== Boolean(d.profile_read_only)) return true;
  for (const sp of s.spaces || []) {
    if (Boolean(sp.read_only) !== Boolean(d.space_read_only[sp.space_id])) return true;
  }
  for (const ws of s.workspaces || []) {
    if ((ws.people_access || "none") !== (d.workspace_people_access[ws.workspace] || "none")) {
      return true;
    }
  }
  return false;
}

async function loadSettingsAndRecovery() {
  const [settingsRes, trashRes, backupsRes] = await Promise.allSettled([
    apiRequest("/api/settings"),
    apiRequest("/api/trash"),
    apiRequest("/api/backups"),
  ]);
  if (settingsRes.status === "fulfilled") {
    state.settings = settingsRes.value;
    initSettingsDraftFromServer(state.settings);
  } else {
    state.settings = {
      initialized: true,
      config_valid: false,
      config_error: settingsRes.reason?.message || "Failed to load settings",
      global_read_only: null,
      profile_read_only: null,
      people_read_only: null,
      digest_read_only: null,
      spaces: [],
      workspaces: [],
      missing_write_policy_bindings: [],
    };
    state.settingsDraft = null;
    showToast(settingsRes.reason?.message || "Failed to load settings", "error");
  }
  if (trashRes.status === "fulfilled") {
    state.trashItems = trashRes.value?.items || [];
  } else {
    state.trashItems = [];
    showToast(trashRes.reason?.message || "Failed to load trash", "error");
  }
  if (backupsRes.status === "fulfilled") {
    state.backupItems = backupsRes.value?.items || [];
  } else {
    state.backupItems = [];
    showToast(backupsRes.reason?.message || "Failed to load backups", "error");
  }
  if (
    state.settings?.spaces?.length &&
    !state.settings.spaces.some((s) => s.space_id === state.connectSpaceId)
  ) {
    state.connectSpaceId = state.settings.spaces[0].space_id;
  }
  await loadConnectSnippet();
}

async function loadConnectSnippet() {
  const params = new URLSearchParams({
    client: state.connectClient,
    mode: state.connectMode,
    space_id: state.connectSpaceId || "office",
    lang: state.lang,
  });
  try {
    state.connectSnippet = await apiRequest(`/api/setup/snippets?${params.toString()}`);
  } catch (err) {
    state.connectSnippet = { error: err.message };
  }
}

async function switchView(viewName, { reload = true } = {}) {
  clearSearchTimers();
  state.view = viewName;
  document.querySelectorAll(".nav-item").forEach((btn) => {
    const active = btn.getAttribute("data-view") === viewName;
    btn.classList.toggle("is-active", active);
    if (active) btn.setAttribute("aria-current", "page");
    else btn.removeAttribute("aria-current");
  });
  updatePageHeader();
  if (reload) {
    await refreshCurrentView();
  } else {
    renderCurrentView();
  }
}

async function autoSelectFirstMemoryIfNeeded() {
  if (state.memEditing || !state.memItems.length) return;
  const stillExists = state.memSelectedId && state.memItems.some((c) => c.id === state.memSelectedId);
  if (!stillExists) {
    state.memSelectedId = state.memItems[0].id;
  }
  if (state.memSelectedId) {
    try {
      await loadCardDetail(state.memSpaceId, state.memSelectedId);
    } catch {
      state.memSelectedId = "";
      state.memSelectedCard = null;
    }
  }
}

async function autoSelectFirstPersonIfNeeded() {
  if (state.peopleEditing || !state.peopleItems.length) return;
  const stillExists = state.peopleSelectedId && state.peopleItems.some((p) => p.id === state.peopleSelectedId);
  if (!stillExists) {
    state.peopleSelectedId = state.peopleItems[0].id;
  }
  if (state.peopleSelectedId) {
    try {
      await loadPersonDetail(state.peopleSelectedId);
    } catch {
      state.peopleSelectedId = "";
      state.peopleSelectedCard = null;
    }
  }
}

async function autoSelectFirstDigestIfNeeded() {
  if (state.digestEditing || !state.digestItems.length) return;
  const stillExists = state.digestSelectedId && state.digestItems.some((d) => d.id === state.digestSelectedId);
  if (!stillExists) {
    state.digestSelectedId = state.digestItems[0].id;
  }
  if (state.digestSelectedId) {
    try {
      await loadDigestDetail(state.digestSelectedId);
    } catch {
      state.digestSelectedId = "";
      state.digestSelectedCard = null;
    }
  }
}

async function refreshCurrentView() {
  clearSearchTimers();
  const root = document.getElementById("view-root");
  if (root) root.setAttribute("aria-busy", "true");
  try {
    await loadDashboard();
    if (state.view === "memories") {
      await Promise.all([loadMemoriesList(), ensurePeopleCache()]);
      if (state.memItems.length) {
        await autoSelectFirstMemoryIfNeeded();
      } else if (!state.memEditing) {
        state.memSelectedId = "";
        state.memSelectedCard = null;
      }
    } else if (state.view === "people") {
      await loadPeopleList();
      if (state.peopleItems.length) {
        await autoSelectFirstPersonIfNeeded();
      } else if (!state.peopleEditing) {
        state.peopleSelectedId = "";
        state.peopleSelectedCard = null;
      }
    } else if (state.view === "digest") {
      await Promise.all([loadDigestsList(), loadProfileData()]);
      if (state.digestItems.length) {
        await autoSelectFirstDigestIfNeeded();
      } else if (!state.digestEditing) {
        state.digestSelectedId = "";
        state.digestSelectedCard = null;
      }
    } else if (state.view === "settings") {
      await loadSettingsAndRecovery();
    }
    renderCurrentView();
  } catch (err) {
    showToast(err.message || "Error loading data", "error");
    renderCurrentView();
  } finally {
    if (root) root.removeAttribute("aria-busy");
  }
}

async function navigateToCard(spaceId, cardId) {
  if (!spaceId || !cardId) return;
  clearSearchTimers();
  state.memSpaceId = spaceId;
  state.memLayer = "";
  state.memQuery = "";
  state.memEditing = false;
  state.memEditorError = null;
  state.memSelectedId = cardId;
  state.view = "memories";
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("is-active", btn.getAttribute("data-view") === "memories");
  });
  updatePageHeader();
  try {
    await Promise.all([loadMemoriesList(), ensurePeopleCache(), loadCardDetail(spaceId, cardId)]);
  } catch (err) {
    showToast(err.message, "error");
  }
  renderCurrentView();
}

async function navigateToPerson(personId) {
  if (!personId) return;
  clearSearchTimers();
  state.peopleQuery = "";
  state.peopleStatus = "";
  state.peopleEditing = false;
  state.peopleEditorError = null;
  state.peopleSelectedId = personId;
  state.view = "people";
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("is-active", btn.getAttribute("data-view") === "people");
  });
  updatePageHeader();
  try {
    await Promise.all([loadPeopleList(), loadPersonDetail(personId)]);
  } catch (err) {
    showToast(err.message, "error");
  }
  renderCurrentView();
}

async function handleInitOfficeDefault() {
  try {
    await apiRequest("/api/setup/office-default", {
      method: "POST",
      body: { lang: state.lang },
    });
    showToast(t("onboardDone"), "ok");
    await refreshCurrentView();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ---------------------------------------------------------------------------
// View 1: Dashboard (总览与体检)
// ---------------------------------------------------------------------------

function renderDashboardSkeleton() {
  return `<div class="stack-lg">
    <div class="metric-strip">
      ${[0, 1, 2, 3]
        .map(
          () => `<div class="metric-cell">
            <div class="skeleton-line skeleton-line-sm"></div>
            <div class="skeleton-line skeleton-line-lg"></div>
            <div class="skeleton-line skeleton-line-sm"></div>
          </div>`
        )
        .join("")}
    </div>
    <div class="dashboard-grid">
      <div class="panel stack-md">
        <div class="skeleton-line skeleton-line-sm"></div>
        <div class="skeleton-line"></div>
        <div class="skeleton-line"></div>
      </div>
      <div class="panel stack-md">
        <div class="skeleton-line skeleton-line-sm"></div>
        <div class="skeleton-line"></div>
        <div class="skeleton-line"></div>
      </div>
    </div>
  </div>`;
}

function renderDashboardView(root) {
  const dash = state.dashboard;
  if (!dash) {
    root.innerHTML = renderDashboardSkeleton();
    return;
  }
  const doc = dash.doctor || {};
  const ov = dash.overview || null;
  const audit = dash.dream_audit || null;
  const spaces = ov?.spaces || [];
  const needsOnboarding = !dash.initialized || (doc.config_valid !== false && spaces.length === 0);

  let l0Active = 0;
  let l1Count = 0;
  let l2Count = 0;
  for (const sp of spaces) {
    l0Active += sp.counts?.L0_active || 0;
    l1Count += (sp.counts?.L1_current || 0) + (sp.counts?.L1_other || 0);
    l2Count += sp.counts?.L2 || 0;
  }
  const totalCards = l0Active + l1Count + l2Count;
  const peopleTotal = ov?.people?.total ?? doc.people_count ?? 0;
  const peopleVerified = ov?.people?.verified ?? 0;
  const digestTotal = ov?.digest?.total ?? doc.digest_count ?? 0;
  const auditCount = countAuditIssues(audit);

  const configErrorBanner =
    dash.initialized && doc.config_valid === false
      ? `<div class="banner banner-danger">
          <div class="banner-content">
            <div class="banner-title">${escapeHtml(t("configInvalid"))}</div>
            <div class="banner-desc mono small">${escapeHtml(doc.config_error || "")}</div>
          </div>
          <button type="button" id="btn-goto-settings-fix" class="btn btn-secondary btn-sm">${escapeHtml(t("navSettings"))}</button>
        </div>`
      : "";

  const onboardBanner = needsOnboarding
    ? `<div class="banner banner-accent">
        <div class="banner-content">
          <div class="banner-title">${escapeHtml(t("onboardTitle"))}</div>
          <div class="banner-desc">${escapeHtml(t("onboardDesc"))}</div>
        </div>
        <button type="button" id="btn-init-office" class="btn btn-primary">${escapeHtml(t("onboardBtn"))}</button>
      </div>`
    : "";

  const frozenBanner = doc.frozen
    ? `<div class="banner banner-danger">
        <div class="banner-content">
          <div class="banner-title">${escapeHtml(t("frozenBanner"))}</div>
          <div class="banner-desc">${escapeHtml(doc.frozen_reason || "")}</div>
        </div>
        <button type="button" id="btn-unfreeze-top" class="btn btn-danger">${escapeHtml(t("unfreezeBtn"))}</button>
      </div>`
    : "";

  const locksHtml = (doc.locks || []).length
    ? (doc.locks || [])
        .map(
          (lk) => `<div class="health-kv">
            <span class="mono small">${escapeHtml(lk.file)}</span>
            <span class="badge ${lk.alive === false ? "badge-danger" : "badge-ok"}">${escapeHtml(lk.alive === false ? t("lockDead") : t("lockLive"))}${lk.pid ? ` · PID ${escapeHtml(lk.pid)}` : ""}</span>
          </div>`
        )
        .join("")
    : `<div class="health-kv"><span class="health-kv-label">${escapeHtml(t("healthLocksLabel"))}</span><span class="small muted">${escapeHtml(t("noLocks"))}</span></div>`;

  const spacesHtml = spaces.length
    ? `<div class="hairline-list">${spaces
        .map(
          (sp) => `<button type="button" class="space-row" data-open-space="${escapeHtml(sp.space_id)}">
            <div class="space-row-main">
              <span class="space-row-name mono">${escapeHtml(sp.space_id)}</span>
              <span class="badge ${sp.read_only ? "" : "badge-ok"}">${escapeHtml(sp.read_only ? t("readonlyTag") : t("writableTag"))}</span>
              <span class="badge">${escapeHtml(sp.storage_mode === "in_repo" ? t("storageInRepo") : t("storageExternal"))}</span>
            </div>
            <div class="space-row-stats">
              <span class="space-row-stat"><span class="muted">${escapeHtml(t("layerL0"))}</span> <strong>${sp.counts?.L0_active || 0}</strong></span>
              <span class="space-row-stat"><span class="muted">${escapeHtml(t("layerL1"))}</span> <strong>${sp.counts?.L1_current || 0}</strong></span>
              <span class="space-row-stat"><span class="muted">${escapeHtml(t("layerL2"))}</span> <strong>${sp.counts?.L2 || 0}</strong></span>
              <span class="space-row-arrow">${ICON_ARROW_RIGHT}</span>
            </div>
          </button>`
        )
        .join("")}</div>`
    : `<div class="panel-flush-body muted">${escapeHtml(t("noSpacesHint"))}</div>`;

  let auditBodyHtml = `<div class="panel-flush-body muted">${escapeHtml(t("noSpacesHint"))}</div>`;
  if (audit) {
    const overdue = audit.overdue_reviews || [];
    const staleL0 = audit.stale_active_l0 || [];
    const metaReminders = audit.metadata_reminders || [];
    const unverified = audit.unverified_people || [];
    const broken = audit.broken_links || [];
    const dupes = audit.duplicate_titles || [];
    if (auditCount === 0) {
      auditBodyHtml = `<div class="panel-flush-body"><div class="banner banner-ok"><div class="banner-content"><div class="banner-desc">${escapeHtml(t("auditAllGood"))}</div></div></div></div>`;
    } else {
      const sections = [];
      if (overdue.length) {
        sections.push(`<div class="audit-section">
          <div class="audit-section-head"><span>${escapeHtml(t("auditOverdue"))}</span><span class="badge badge-warn">${overdue.length}</span></div>
          ${overdue
            .map(
              (item) => `<button type="button" class="audit-item" data-jump-card-space="${escapeHtml(item.space_id)}" data-jump-card-id="${escapeHtml(item.id)}">
                <span class="audit-item-title">${escapeHtml(item.title)}</span>
                <span class="audit-item-meta"><span>${escapeHtml(item.space_id)} · ${escapeHtml(item.review_due)}</span><span class="audit-item-arrow">${ICON_ARROW_RIGHT}</span></span>
              </button>`
            )
            .join("")}
        </div>`);
      }
      if (staleL0.length) {
        sections.push(`<div class="audit-section">
          <div class="audit-section-head"><span>${escapeHtml(t("auditStaleL0"))}</span><span class="badge badge-warn">${staleL0.length}</span></div>
          ${staleL0
            .map(
              (item) => {
                const srcLabel =
                  item.date_source === "business_fact_as_of"
                    ? ` · ${escapeHtml(t("dateSourceAsOf"))}`
                    : item.date_source === "updated"
                      ? ` · ${escapeHtml(t("dateSourceUpdated"))}`
                      : "";
                return `<button type="button" class="audit-item" data-jump-card-space="${escapeHtml(item.space_id)}" data-jump-card-id="${escapeHtml(item.id)}">
                <span class="audit-item-title">${escapeHtml(item.title)}</span>
                <span class="audit-item-meta"><span>${escapeHtml(item.space_id)} · ${escapeHtml(item.days_stale)} ${escapeHtml(t("staleDaysUnit"))}${srcLabel}</span><span class="audit-item-arrow">${ICON_ARROW_RIGHT}</span></span>
              </button>`;
              }
            )
            .join("")}
        </div>`);
      }
      if (metaReminders.length) {
        sections.push(`<div class="audit-section">
          <div class="audit-section-head"><span>${escapeHtml(t("auditMetadataReminders"))}</span><span class="badge">${metaReminders.length}</span></div>
          ${metaReminders
            .map((item) => {
              const detail =
                item.kind === "non_date_review_due"
                  ? `${t("auditNonDateReviewDue")}: ${item.review_due || ""}`
                  : `${t("auditMissingFieldsPrefix")}: ${(item.missing_fields || []).join(", ")}`;
              return `<button type="button" class="audit-item" data-jump-card-space="${escapeHtml(item.space_id)}" data-jump-card-id="${escapeHtml(item.id)}">
                <span class="audit-item-title">${escapeHtml(item.title)}</span>
                <span class="audit-item-meta"><span>${escapeHtml(item.space_id)} · ${escapeHtml(detail)}</span><span class="audit-item-arrow">${ICON_ARROW_RIGHT}</span></span>
              </button>`;
            })
            .join("")}
        </div>`);
      }
      if (unverified.length) {
        sections.push(`<div class="audit-section">
          <div class="audit-section-head"><span>${escapeHtml(t("auditUnverifiedPeople"))}</span><span class="badge badge-warn">${unverified.length}</span></div>
          ${unverified
            .map(
              (item) => `<button type="button" class="audit-item" data-jump-person="${escapeHtml(item.id)}">
                <span class="audit-item-title">${escapeHtml(item.name)}</span>
                <span class="audit-item-meta"><span>${escapeHtml(item.org || item.role || item.id)}</span><span class="audit-item-arrow">${ICON_ARROW_RIGHT}</span></span>
              </button>`
            )
            .join("")}
        </div>`);
      }
      if (broken.length) {
        sections.push(`<div class="audit-section">
          <div class="audit-section-head"><span>${escapeHtml(t("auditBrokenLinks"))}</span><span class="badge badge-danger">${broken.length}</span></div>
          ${broken
            .map(
              (item) => `<button type="button" class="audit-item" ${
                item.source_kind === "people"
                  ? `data-jump-person="${escapeHtml(item.source_id)}"`
                  : `data-jump-card-space="${escapeHtml(item.space_id || "")}" data-jump-card-id="${escapeHtml(item.source_id)}"`
              }>
                <span class="audit-item-title">${escapeHtml(item.source_id)} → <span class="mono">${escapeHtml(item.target)}</span></span>
                <span class="audit-item-meta">${escapeHtml(item.link_type)}</span>
              </button>`
            )
            .join("")}
        </div>`);
      }
      if (dupes.length) {
        sections.push(`<div class="audit-section">
          <div class="audit-section-head"><span>${escapeHtml(t("auditDupTitles"))}</span><span class="badge badge-warn">${dupes.length}</span></div>
          ${dupes
            .map(
              (item) => `<button type="button" class="audit-item" ${
                item.scope === "people"
                  ? `data-jump-person="${escapeHtml(item.ids?.[0] || "")}"`
                  : `data-jump-card-space="${escapeHtml(item.space_id || "")}" data-jump-card-id="${escapeHtml(item.ids?.[0] || "")}"`
              }>
                <span class="audit-item-title">${escapeHtml(item.titles?.[0] || item.normalized_title)}</span>
                <span class="audit-item-meta">${escapeHtml((item.ids || []).join(", "))}</span>
              </button>`
            )
            .join("")}
        </div>`);
      }
      auditBodyHtml = `<div class="hairline-list">${sections.join("")}</div>`;
    }
  }

  root.innerHTML = `<div class="stack-lg">
    ${configErrorBanner}
    ${onboardBanner}
    ${frozenBanner}

    <section class="metric-strip" aria-label="Summary metrics">
      <button type="button" class="metric-cell" data-metric-nav="memories">
        <div class="metric-label"><span>${escapeHtml(t("kpiSpaces"))}</span></div>
        <div class="metric-value">${spaces.length}</div>
        <div class="metric-sub">${totalCards} ${escapeHtml(t("kpiCardsUnit"))}</div>
      </button>

      <button type="button" class="metric-cell" data-metric-nav="l0">
        <div class="metric-label"><span>${escapeHtml(t("kpiActiveTodos"))}</span></div>
        <div class="metric-value">${l0Active}</div>
        <div class="metric-sub">
          <span class="status-dot ${auditCount > 0 ? "status-dot-warn" : "status-dot-ok"}" aria-hidden="true"></span>
          <span>${auditCount > 0 ? `${auditCount} ${escapeHtml(t("kpiAuditNeedAttention"))}` : escapeHtml(t("kpiAuditClear"))}</span>
        </div>
      </button>

      <button type="button" class="metric-cell" data-metric-nav="l1">
        <div class="metric-label"><span>${escapeHtml(t("kpiConclArchive"))}</span></div>
        <div class="metric-value">${l1Count + l2Count}</div>
        <div class="metric-sub">${escapeHtml(t("layerL1"))} ${l1Count} · ${escapeHtml(t("layerL2"))} ${l2Count}</div>
      </button>

      <button type="button" class="metric-cell" data-metric-nav="people">
        <div class="metric-label"><span>${escapeHtml(t("kpiPeopleDigests"))}</span></div>
        <div class="metric-value">${peopleTotal + digestTotal}</div>
        <div class="metric-sub">${escapeHtml(t("peopleVerified"))} ${peopleVerified}/${peopleTotal} · ${escapeHtml(t("kpiDigests"))} ${digestTotal}</div>
      </button>
    </section>

    <div class="dashboard-grid">
      <div class="stack-lg">
        <section class="panel panel-flush">
          <div class="panel-flush-head">
            <h2 class="panel-title">${escapeHtml(t("auditRadar"))}</h2>
            <span class="badge ${auditCount > 0 ? "badge-warn" : "badge-ok"}">${auditCount > 0 ? auditCount : escapeHtml(t("healthy"))}</span>
          </div>
          ${auditBodyHtml}
        </section>

        <section class="panel panel-flush">
          <div class="panel-flush-head">
            <h2 class="panel-title">${escapeHtml(t("spacesOverview"))}</h2>
            <span class="small muted tabular">${spaces.length}</span>
          </div>
          ${spacesHtml}
        </section>
      </div>

      <section class="panel stack-md">
        <div class="row-between">
          <h2 class="panel-title">${escapeHtml(t("healthStatus"))}</h2>
          <span class="badge ${doc.healthy ? "badge-ok" : "badge-warn"}">
            <span class="status-dot ${doc.healthy ? "status-dot-ok" : "status-dot-warn"}"></span>
            ${escapeHtml(doc.healthy ? t("healthy") : t("unhealthy"))}
          </span>
        </div>

        <div class="hairline-list">
          <div class="health-kv">
            <span class="health-kv-label">${escapeHtml(t("healthConfigLabel"))}</span>
            <span class="badge ${doc.config_valid ? "badge-ok" : "badge-danger"}">${escapeHtml(doc.config_valid ? t("configValid") : t("configInvalid"))}</span>
          </div>
          <div class="health-kv">
            <span class="health-kv-label">${escapeHtml(t("healthAlignLabel"))}</span>
            <span class="badge ${doc.alignment?.aligned ? "badge-ok" : "badge-warn"}">${escapeHtml(doc.alignment?.aligned ? t("alignmentOk") : t("alignmentDrift"))}</span>
          </div>
          <div class="health-kv">
            <span class="health-kv-label">${escapeHtml(t("healthAiLabel"))}</span>
            <span class="badge ${doc.global_read_only === false ? "badge-accent" : ""}">${escapeHtml(doc.global_read_only === false ? t("aiGlobalRW") : t("aiGlobalRO"))}</span>
          </div>
          ${locksHtml}
          <button type="button" class="health-link-row" data-goto-settings="recovery">
            <span class="health-kv-label">${escapeHtml(t("kpiTrash"))} / ${escapeHtml(t("kpiBackups"))}</span>
            <span class="small tabular muted">${doc.trash_count ?? 0} / ${doc.backup_count ?? 0} →</span>
          </button>
        </div>

        <div class="health-actions">
          <button type="button" id="btn-unlock" class="btn btn-secondary btn-sm">${escapeHtml(t("unlockBtn"))}</button>
          <button type="button" id="btn-unfreeze" class="btn btn-secondary btn-sm" ${doc.frozen ? "" : "disabled"}>${escapeHtml(t("unfreezeBtn"))}</button>
          <button type="button" id="btn-export-catalog" class="btn btn-secondary btn-sm" ${dash.initialized ? "" : "disabled"}>${escapeHtml(t("exportCatalogBtn"))}</button>
        </div>
      </section>
    </div>
  </div>`;

  root.querySelector("#btn-init-office")?.addEventListener("click", handleInitOfficeDefault);
  root.querySelector("#btn-goto-settings-fix")?.addEventListener("click", () => switchView("settings"));
  root.querySelectorAll("[data-goto-settings]").forEach((btn) => {
    btn.addEventListener("click", () => switchView("settings"));
  });
  root.querySelectorAll("[data-metric-nav]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const target = btn.getAttribute("data-metric-nav");
      if (target === "memories") {
        state.memLayer = "";
        state.memEditing = false;
        await switchView("memories");
      } else if (target === "l0") {
        state.memLayer = "L0";
        state.memEditing = false;
        await switchView("memories");
      } else if (target === "l1") {
        state.memLayer = "L1";
        state.memEditing = false;
        await switchView("memories");
      } else if (target === "people") {
        await switchView("people");
      }
    });
  });

  root.querySelector("#btn-unlock")?.addEventListener("click", async () => {
    try {
      const res = await apiRequest("/api/ops/unlock", { method: "POST", body: { force: false } });
      showToast(`${t("unlockedToast")}: ${(res.removed || []).length}`, "ok");
      await refreshCurrentView();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  const doUnfreeze = async () => {
    try {
      await apiRequest("/api/ops/unfreeze", { method: "POST", body: {} });
      showToast(t("unfrozenToast"), "ok");
      await refreshCurrentView();
    } catch (err) {
      showToast(err.message, "error");
    }
  };
  root.querySelector("#btn-unfreeze")?.addEventListener("click", doUnfreeze);
  root.querySelector("#btn-unfreeze-top")?.addEventListener("click", doUnfreeze);
  root.querySelector("#btn-export-catalog")?.addEventListener("click", async () => {
    try {
      await apiRequest("/api/ops/write-catalog", { method: "POST", body: {} });
      showToast(t("catalogExported"), "ok");
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  root.querySelectorAll("[data-open-space]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      state.memSpaceId = btn.getAttribute("data-open-space") || "";
      state.memLayer = "";
      state.memSelectedId = "";
      state.memSelectedCard = null;
      state.memEditing = false;
      await switchView("memories");
    });
  });
  root.querySelectorAll("[data-jump-card-id]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const sid = btn.getAttribute("data-jump-card-space") || "";
      const cid = btn.getAttribute("data-jump-card-id") || "";
      await navigateToCard(sid, cid);
    });
  });
  root.querySelectorAll("[data-jump-person]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const pid = btn.getAttribute("data-jump-person") || "";
      await navigateToPerson(pid);
    });
  });
}

// ---------------------------------------------------------------------------
// View 2: Memories (记忆与资料)
// ---------------------------------------------------------------------------

function startNewCardDraft() {
  const extraFields = {};
  for (const field of state.memAllowedExtra) {
    extraFields[field] = "";
  }
  state.memEditMode = "create";
  state.memEditing = true;
  state.memEditorError = null;
  state.memDraft = {
    layer: state.memLayer || "L0",
    title: "",
    lifecycle: "active",
    validity: "current",
    business_fact_as_of: "",
    visibility: "private",
    tagsText: "",
    people: [],
    extraFields,
    body: "",
    base_version: null,
  };
}

function startEditCardDraft(card) {
  const extraFields = {};
  for (const field of card.allowed_extra_fields || state.memAllowedExtra) {
    const val = card.extra_fields?.[field];
    extraFields[field] = Array.isArray(val) ? val.join(", ") : val ?? "";
  }
  state.memEditMode = "edit";
  state.memEditing = true;
  state.memEditorError = null;
  state.memDraft = {
    layer: card.layer,
    title: card.title || "",
    lifecycle: card.lifecycle || "active",
    validity: card.validity || "current",
    business_fact_as_of: card.business_fact_as_of || "",
    visibility: card.visibility || "private",
    tagsText: (card.tags || []).join(", "),
    people: [...(card.frontmatter_people || [])],
    extraFields,
    body: card.body || "",
    base_version: card.base_version || card.version,
  };
}

function renderCardDetailOrEditor() {
  if (!state.memEditing) {
    const card = state.memSelectedCard;
    if (!card) {
      return `<div class="panel list-empty">${escapeHtml(t("selectCardHint"))}</div>`;
    }
    const visBadge =
      card.visibility === "shareable"
        ? `<span class="badge badge-ok">${escapeHtml(t("visShareable"))}</span>`
        : `<span class="badge badge-private">${escapeHtml(t("visPrivate"))}</span>`;
    const peopleChips = (card.people || [])
      .map((pid) => {
        const hit = state.allPeopleCache.find((p) => p.id === pid);
        const label = hit ? hit.name : pid;
        return `<button type="button" class="chip-btn" data-open-person="${escapeHtml(pid)}" title="${escapeHtml(pid)}">${escapeHtml(label)}</button>`;
      })
      .join("");
    const refChips = (card.same_space_refs || [])
      .map(
        (cid) =>
          `<button type="button" class="chip-btn mono" data-open-card="${escapeHtml(cid)}">${escapeHtml(cid)}</button>`
      )
      .join("");
    const extraRows = Object.entries(card.extra_fields || {})
      .map(([k, v]) => {
        const display = Array.isArray(v) ? v.join(", ") : String(v);
        return `<span class="meta-kv" title="${escapeHtml(`${k}: ${display}`)}"><span class="meta-kv-key">${escapeHtml(k)}</span><span class="meta-kv-val">${escapeHtml(display)}</span></span>`;
      })
      .join("");

    return `<article class="detail-sheet">
      <div class="detail-header-bar">
        <div class="row-wrap">
          <span class="badge badge-accent">${escapeHtml(layerLabel(card.layer, true))}</span>
          ${renderStatusBadge(card.status_summary)}
          ${visBadge}
          ${card.has_private_blocks ? `<span class="badge badge-private">${ICON_LOCK} ${escapeHtml(t("privateBlockBadge"))}</span>` : ""}
        </div>
        <div class="row-wrap">
          <button type="button" id="btn-card-edit" class="btn btn-secondary btn-sm">${escapeHtml(t("edit"))}</button>
          <button type="button" id="btn-card-delete" class="btn btn-danger-outline btn-sm">${escapeHtml(t("delete"))}</button>
        </div>
      </div>

      <div class="detail-title-block">
        <h2 class="detail-title">${escapeHtml(card.title)}</h2>
        <div class="detail-meta-line">
          <span class="mono">${escapeHtml(card.space_id)}/${escapeHtml(card.id)}</span>
          ${card.updated ? `<span>· ${escapeHtml(t("updatedAt"))} ${escapeHtml(card.updated)}</span>` : ""}
          ${card.business_fact_as_of ? `<span>· ${escapeHtml(t("factAsOf"))} ${escapeHtml(card.business_fact_as_of)}</span>` : ""}
          <span>· ${escapeHtml(t("versionLabel"))} <span class="mono">${escapeHtml(card.version)}</span></span>
        </div>
        ${(card.tags || []).length || extraRows ? `<div class="row-wrap">${(card.tags || []).map((tg) => `<span class="badge">#${escapeHtml(tg)}</span>`).join("")}${extraRows}</div>` : ""}
      </div>

      ${renderSafeMarkdown(card.body || "")}

      ${peopleChips ? `<div class="detail-section-divider"><div class="detail-section-label">${escapeHtml(t("linkedPeople"))}</div><div class="row-wrap">${peopleChips}</div></div>` : ""}
      ${refChips ? `<div class="detail-section-divider"><div class="detail-section-label">${escapeHtml(t("sameSpaceRefs"))}</div><div class="row-wrap">${refChips}</div></div>` : ""}
    </article>`;
  }

  const d = state.memDraft;
  const isCreate = state.memEditMode === "create";
  const extraInputs = (Object.keys(d.extraFields || {}).length ? Object.keys(d.extraFields) : [])
    .map(
      (field) => `<div class="field">
        <label>${escapeHtml(field)}</label>
        <input type="text" class="input" data-card-extra="${escapeHtml(field)}" value="${escapeHtml(d.extraFields[field])}">
      </div>`
    )
    .join("");
  const cachedIds = new Set(state.allPeopleCache.map((p) => p.id));
  const uncachedPeopleIds = Array.from(
    new Set(
      (d.people || [])
        .map((pid) => (typeof pid === "string" ? pid.trim() : ""))
        .filter((pid) => pid && !cachedIds.has(pid))
    )
  );
  const cachedOptions = state.allPeopleCache.map((p) => {
    const checked = d.people.includes(p.id) ? "checked" : "";
    return `<label class="people-option">
      <input type="checkbox" data-card-person="${escapeHtml(p.id)}" ${checked}>
      <span>${escapeHtml(p.name)}</span>
    </label>`;
  });
  const uncachedOptions = uncachedPeopleIds.map(
    (pid) => `<label class="people-option people-option-uncached">
      <input type="checkbox" data-card-person="${escapeHtml(pid)}" data-card-person-uncached="true" checked>
      <span class="mono">${escapeHtml(pid)}</span>
      <span class="badge badge-warn">${escapeHtml(t("uncachedPersonBadge"))}</span>
    </label>`
  );
  const peopleOptions =
    cachedOptions.length || uncachedOptions.length
      ? cachedOptions.concat(uncachedOptions).join("")
      : `<span class="small muted">${escapeHtml(t("noPeopleYet"))}</span>`;

  return `<form id="card-editor-form" class="detail-sheet">
    <div class="detail-header-bar">
      <h2 class="panel-title">${escapeHtml(isCreate ? t("newCard") : t("edit"))}</h2>
      <div class="row-wrap">
        <button type="button" id="btn-card-cancel" class="btn btn-secondary btn-sm">${escapeHtml(t("cancel"))}</button>
        <button type="submit" id="btn-card-save" class="btn btn-primary btn-sm" title="Ctrl/Cmd + S">${escapeHtml(t("save"))}</button>
      </div>
    </div>

    ${renderEditorErrorBox(state.memEditorError)}

    <div class="field">
      <label for="card-title">${escapeHtml(t("titleLabel"))}</label>
      <input id="card-title" type="text" class="input" required value="${escapeHtml(d.title)}">
    </div>

    <div class="form-grid-3">
      <div class="field">
        <label for="card-layer">${escapeHtml(t("categoryLabel"))}</label>
        <select id="card-layer" class="select" ${isCreate ? "" : "disabled"}>
          <option value="L0" ${d.layer === "L0" ? "selected" : ""}>${escapeHtml(t("layerL0Full"))}</option>
          <option value="L1" ${d.layer === "L1" ? "selected" : ""}>${escapeHtml(t("layerL1Full"))}</option>
          <option value="L2" ${d.layer === "L2" ? "selected" : ""}>${escapeHtml(t("layerL2Full"))}</option>
        </select>
      </div>

      ${
        d.layer === "L0"
          ? `<div class="field">
              <label for="card-lifecycle">${escapeHtml(t("lifecycleLabel"))}</label>
              <select id="card-lifecycle" class="select">
                <option value="active" ${d.lifecycle === "active" ? "selected" : ""}>${escapeHtml(t("statusActive"))}</option>
                <option value="on_hold" ${d.lifecycle === "on_hold" ? "selected" : ""}>${escapeHtml(t("statusOnHold"))}</option>
                <option value="support_on_demand" ${d.lifecycle === "support_on_demand" ? "selected" : ""}>${escapeHtml(t("statusSupportOnDemand"))}</option>
                <option value="closed" ${d.lifecycle === "closed" ? "selected" : ""}>${escapeHtml(t("statusClosed"))}</option>
                <option value="archived" ${d.lifecycle === "archived" ? "selected" : ""}>${escapeHtml(t("statusArchived"))}</option>
              </select>
            </div>`
          : `<div class="field">
              <label for="card-validity">${escapeHtml(t("validityLabel"))}</label>
              <select id="card-validity" class="select">
                <option value="current" ${d.validity === "current" ? "selected" : ""}>${escapeHtml(t("valCurrent"))}</option>
                <option value="superseded" ${d.validity === "superseded" ? "selected" : ""}>${escapeHtml(t("valSuperseded"))}</option>
                <option value="historical" ${d.validity === "historical" ? "selected" : ""}>${escapeHtml(t("valHistorical"))}</option>
                <option value="deprecated" ${d.validity === "deprecated" ? "selected" : ""}>${escapeHtml(t("valDeprecated"))}</option>
              </select>
            </div>`
      }

      <div class="field">
        <label for="card-visibility">${escapeHtml(t("visLabel"))}</label>
        <select id="card-visibility" class="select">
          <option value="private" ${d.visibility === "private" ? "selected" : ""}>${escapeHtml(t("visPrivate"))}</option>
          <option value="shareable" ${d.visibility === "shareable" ? "selected" : ""}>${escapeHtml(t("visShareable"))}</option>
        </select>
      </div>
    </div>

    <div class="form-grid-2">
      <div class="field">
        <label for="card-as-of">${escapeHtml(t("asOfLabel"))}</label>
        <div class="input-with-btn">
          <input id="card-as-of" type="date" class="input" value="${escapeHtml(d.business_fact_as_of)}">
          <button type="button" id="btn-card-verify-today" class="btn btn-secondary btn-sm">${escapeHtml(t("verifyToday"))}</button>
        </div>
      </div>
      <div class="field">
        <label for="card-tags">${escapeHtml(t("tagsLabel"))}</label>
        <input id="card-tags" type="text" class="input" value="${escapeHtml(d.tagsText)}">
      </div>
    </div>

    <div class="field">
      <span class="field-label">${escapeHtml(t("peopleLinksLabel"))}</span>
      <div class="people-picker">${peopleOptions}</div>
    </div>

    ${extraInputs ? `<div class="stack-sm"><span class="field-label">${escapeHtml(t("extraFieldsLabel"))}</span><div class="form-grid-2">${extraInputs}</div></div>` : ""}

    <div class="field">
      <div class="row-between">
        <label for="card-body">${escapeHtml(t("bodyLabel"))}</label>
        <button type="button" id="btn-card-mark-private" class="btn btn-secondary btn-xs">${ICON_LOCK} ${escapeHtml(t("markPrivateBtn"))}</button>
      </div>
      <textarea id="card-body" class="textarea">${escapeHtml(d.body)}</textarea>
    </div>

    <details class="foldout" id="card-raw-preview-fold">
      <summary>${escapeHtml(t("rawPreviewLabel"))}</summary>
      <div class="foldout-body">
        <pre id="card-raw-preview">${escapeHtml(d.body)}</pre>
      </div>
    </details>
  </form>`;
}

function renderMemoriesView(root) {
  const spaces = state.dashboard?.overview?.spaces || [];
  if (!state.dashboard?.initialized || spaces.length === 0) {
    root.innerHTML = `<div class="banner banner-accent">
      <div class="banner-content">
        <div class="banner-title">${escapeHtml(t("onboardTitle"))}</div>
        <div class="banner-desc">${escapeHtml(t("onboardDesc"))}</div>
      </div>
      <button type="button" id="btn-init-office-mem" class="btn btn-primary">${escapeHtml(t("onboardBtn"))}</button>
    </div>`;
    root.querySelector("#btn-init-office-mem")?.addEventListener("click", handleInitOfficeDefault);
    return;
  }

  const hasRedacted = state.memItems.some(
    (it) => it.has_private_blocks || String(it.snippet || "").includes("[private]")
  );
  const spaceOpts = spaces
    .map(
      (sp) =>
        `<option value="${escapeHtml(sp.space_id)}" ${sp.space_id === state.memSpaceId ? "selected" : ""}>${escapeHtml(sp.space_id)} · ${escapeHtml(sp.read_only ? t("readonlyTag") : t("writableTag"))}</option>`
    )
    .join("");

  const listHtml = state.memItems.length
    ? state.memItems
        .map((item) => {
          const cleanSnippet = cleanSnippetForList(item.snippet || "");
          return `<button type="button" class="list-item ${item.id === state.memSelectedId && !state.memEditing ? "is-selected" : ""}" data-select-card="${escapeHtml(item.id)}">
            <div class="list-item-meta">
              <span class="badge ${item.layer === "L0" ? "badge-accent" : ""}">${escapeHtml(layerLabel(item.layer))}</span>
              <span>${escapeHtml(item.updated || "")}</span>
            </div>
            <div class="list-item-title">${escapeHtml(item.title || t("untitled"))}</div>
            ${cleanSnippet ? `<div class="list-item-snippet">${escapeHtml(cleanSnippet)}</div>` : ""}
            <div class="list-item-foot">
              <span class="badge ${item.visibility === "shareable" ? "badge-ok" : "badge-private"}">${escapeHtml(item.visibility === "shareable" ? t("visShareable") : t("visPrivate"))}</span>
              ${item.has_private_blocks ? `<span class="badge badge-private">${escapeHtml(t("privateBlockBadge"))}</span>` : ""}
              ${!item.is_active || (item.layer === "L0" && item.status_summary && item.status_summary !== "active") ? renderStatusBadge(item.status_summary) : ""}
            </div>
          </button>`;
        })
        .join("")
    : `<div class="list-empty">${escapeHtml(t("empty"))}</div>`;

  root.innerHTML = `<div class="split-layout">
    <section class="list-pane">
      <div class="list-controls">
        <div class="row-between">
          <select id="mem-space-select" class="select">${spaceOpts}</select>
          <button type="button" id="btn-mem-new" class="btn btn-primary btn-sm">${ICON_PLUS}<span>${escapeHtml(t("newCard"))}</span></button>
        </div>
        <div class="tab-bar tab-bar-full">
          ${[
            ["", t("layerAll")],
            ["L0", t("layerL0")],
            ["L1", t("layerL1")],
            ["L2", t("layerL2")],
          ]
            .map(
              ([val, label]) =>
                `<button type="button" class="tab-btn ${state.memLayer === val ? "is-active" : ""}" data-mem-layer="${escapeHtml(val)}">${escapeHtml(label)}</button>`
            )
            .join("")}
        </div>
        <div class="search-box">
          <span class="search-box-icon">${ICON_SEARCH}</span>
          <input id="mem-search-input" type="search" class="input" placeholder="${escapeHtml(t("searchPlaceholder"))}" value="${escapeHtml(state.memQuery)}">
        </div>
        <div class="list-meta-bar">
          <label class="checkbox-row small">
            <input id="mem-include-inactive" type="checkbox" ${state.memIncludeInactive ? "checked" : ""}>
            <span>${escapeHtml(t("includeInactive"))} · <span class="tabular">${escapeHtml(t("totalPrefix"))}${state.memTotal}${escapeHtml(t("totalSuffix"))}</span></span>
          </label>
          ${hasRedacted ? `<span class="privacy-pill-hint" title="${escapeHtml(t("privateSearchHint"))}">${ICON_SHIELD}<span>${escapeHtml(t("privacyBadgeLabel"))}</span></span>` : ""}
        </div>
      </div>
      <div class="list-scroll">${listHtml}</div>
    </section>

    <section id="mem-detail-pane">${renderCardDetailOrEditor()}</section>
  </div>`;

  root.querySelector("#mem-space-select")?.addEventListener("change", async (e) => {
    clearSearchTimers("memories");
    state.memSpaceId = e.target.value;
    state.memSelectedId = "";
    state.memSelectedCard = null;
    state.memEditing = false;
    state.memEditorError = null;
    await loadMemoriesList();
    await autoSelectFirstMemoryIfNeeded();
    renderMemoriesView(root);
  });
  root.querySelectorAll("[data-mem-layer]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      clearSearchTimers("memories");
      state.memLayer = btn.getAttribute("data-mem-layer") || "";
      await loadMemoriesList();
      await autoSelectFirstMemoryIfNeeded();
      renderMemoriesView(root);
    });
  });
  root.querySelector("#mem-search-input")?.addEventListener("input", (e) => {
    state.memQuery = e.target.value;
    const caret = e.target.selectionStart;
    clearSearchTimers("memories");
    const seq = state.searchSeq.memories;
    state.searchTimers.memories = setTimeout(async () => {
      state.searchTimers.memories = null;
      try {
        await loadMemoriesList();
      } catch (err) {
        if (seq === state.searchSeq.memories && state.view === "memories" && !state.memEditing) {
          showToast(err.message || "Error loading data", "error");
        }
        return;
      }
      if (seq !== state.searchSeq.memories || state.view !== "memories" || state.memEditing) {
        return;
      }
      renderMemoriesView(root);
      updateSearchInputFocus(root, "mem-search-input", caret);
    }, 220);
  });
  root.querySelector("#mem-include-inactive")?.addEventListener("change", async (e) => {
    clearSearchTimers("memories");
    state.memIncludeInactive = e.target.checked;
    await loadMemoriesList();
    await autoSelectFirstMemoryIfNeeded();
    renderMemoriesView(root);
  });
  root.querySelector("#btn-mem-new")?.addEventListener("click", () => {
    clearSearchTimers("memories");
    startNewCardDraft();
    renderMemoriesView(root);
  });
  root.querySelectorAll("[data-select-card]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      clearSearchTimers("memories");
      const cid = btn.getAttribute("data-select-card") || "";
      state.memSelectedId = cid;
      state.memEditing = false;
      state.memEditorError = null;
      try {
        await loadCardDetail(state.memSpaceId, cid);
      } catch (err) {
        showToast(err.message, "error");
      }
      renderMemoriesView(root);
    });
  });

  bindCardDetailEvents(root);
}

function bindCardDetailEvents(root) {
  const detailPane = root.querySelector("#mem-detail-pane");
  if (!detailPane) return;
  bindWikilinkClicks(detailPane);

  detailPane.querySelectorAll("[data-open-person]").forEach((btn) => {
    btn.addEventListener("click", () => navigateToPerson(btn.getAttribute("data-open-person")));
  });
  detailPane.querySelectorAll("[data-open-card]").forEach((btn) => {
    btn.addEventListener("click", () =>
      navigateToCard(state.memSpaceId, btn.getAttribute("data-open-card"))
    );
  });
  detailPane.querySelector("#btn-card-edit")?.addEventListener("click", () => {
    if (!state.memSelectedCard) return;
    clearSearchTimers("memories");
    startEditCardDraft(state.memSelectedCard);
    renderMemoriesView(root);
  });
  detailPane.querySelector("#btn-card-delete")?.addEventListener("click", () => {
    const card = state.memSelectedCard;
    if (!card) return;
    confirmAction({
      title: t("delete"),
      message: t("confirmDeleteCard"),
      confirmLabel: t("delete"),
      onConfirm: async () => {
        try {
          const res = await apiRequest(
            `/api/spaces/${encodeURIComponent(card.space_id)}/cards/${encodeURIComponent(card.id)}`,
            { method: "DELETE", body: { base_version: card.base_version || card.version } }
          );
          state.memSelectedId = "";
          state.memSelectedCard = null;
          await Promise.all([loadDashboard(), loadMemoriesList()]);
          await autoSelectFirstMemoryIfNeeded();
          renderMemoriesView(root);
          if (res.trash_file) {
            showToast(t("deleted"), "ok", {
              label: t("undo"),
              onClick: async () => {
                try {
                  await apiRequest("/api/trash/restore", {
                    method: "POST",
                    body: { filename: res.trash_file },
                  });
                  showToast(t("restored"), "ok");
                  await Promise.all([loadDashboard(), loadMemoriesList()]);
                  await autoSelectFirstMemoryIfNeeded();
                  if (state.view === "memories") renderMemoriesView(root);
                } catch (restoreErr) {
                  showToast(restoreErr.message, "error");
                }
              },
            });
          } else {
            showToast(t("deleted"), "ok");
          }
        } catch (err) {
          showToast(err.message, "error");
        }
      },
    });
  });

  const form = detailPane.querySelector("#card-editor-form");
  if (!form || !state.memDraft) return;

  const syncDraftFromDom = () => {
    const d = state.memDraft;
    d.title = form.querySelector("#card-title")?.value ?? d.title;
    const layerEl = form.querySelector("#card-layer");
    if (layerEl) d.layer = layerEl.value;
    const lcEl = form.querySelector("#card-lifecycle");
    if (lcEl) d.lifecycle = lcEl.value;
    const valEl = form.querySelector("#card-validity");
    if (valEl) d.validity = valEl.value;
    d.visibility = form.querySelector("#card-visibility")?.value ?? d.visibility;
    d.business_fact_as_of = form.querySelector("#card-as-of")?.value ?? "";
    d.tagsText = form.querySelector("#card-tags")?.value ?? "";
    d.body = form.querySelector("#card-body")?.value ?? "";
    const allPersonInputs = Array.from(form.querySelectorAll("[data-card-person]"));
    const renderedPersonIds = allPersonInputs
      .map((el) => el.getAttribute("data-card-person"))
      .filter(Boolean);
    const checkedPersonIds = allPersonInputs
      .filter((el) => el.checked)
      .map((el) => el.getAttribute("data-card-person"))
      .filter(Boolean);
    d.people = mergeSelectedPeople(d.people, renderedPersonIds, checkedPersonIds);
    form.querySelectorAll("[data-card-extra]").forEach((el) => {
      const k = el.getAttribute("data-card-extra");
      if (k) d.extraFields[k] = el.value;
    });
    const rawPre = form.querySelector("#card-raw-preview");
    if (rawPre) rawPre.textContent = d.body;
  };

  form.addEventListener("input", syncDraftFromDom);
  form.querySelector("#card-layer")?.addEventListener("change", () => {
    syncDraftFromDom();
    renderMemoriesView(root);
  });
  form.querySelector("#btn-card-verify-today")?.addEventListener("click", () => {
    const input = form.querySelector("#card-as-of");
    if (input) {
      input.value = todayIso();
      syncDraftFromDom();
    }
  });
  form.querySelector("#btn-card-mark-private")?.addEventListener("click", () => {
    insertPrivateWrapper(form.querySelector("#card-body"));
    syncDraftFromDom();
  });
  form.querySelector("#btn-card-cancel")?.addEventListener("click", () => {
    state.memEditing = false;
    state.memEditorError = null;
    renderMemoriesView(root);
  });

  const submitCard = async (overrideBaseVersion = null) => {
    syncDraftFromDom();
    const d = state.memDraft;
    const isCreate = state.memEditMode === "create";
    const changes = {
      title: d.title.trim(),
      visibility: d.visibility,
      tags: parseListInput(d.tagsText),
      body: d.body,
    };
    if (d.layer === "L0") {
      changes.lifecycle = d.lifecycle;
    } else {
      changes.validity = d.validity;
    }
    if (d.business_fact_as_of.trim()) {
      changes.business_fact_as_of = d.business_fact_as_of.trim();
    } else if (!isCreate && state.memSelectedCard?.business_fact_as_of) {
      changes.business_fact_as_of = null;
    }
    if (isCreate) {
      if (d.people.length) changes.people = d.people;
    } else {
      changes.people = d.people;
    }
    for (const [k, v] of Object.entries(d.extraFields || {})) {
      const cleaned = String(v ?? "").trim();
      if (cleaned) {
        changes[k] = cleaned;
      } else if (!isCreate && state.memSelectedCard?.extra_fields?.[k] !== undefined) {
        changes[k] = null;
      }
    }

    const saveBtn = form.querySelector("#btn-card-save");
    if (saveBtn) {
      saveBtn.disabled = true;
      saveBtn.textContent = t("saving");
    }
    try {
      state.memEditorError = null;
      if (isCreate) {
        const res = await apiRequest(
          `/api/spaces/${encodeURIComponent(state.memSpaceId)}/cards`,
          { method: "POST", body: { layer: d.layer, changes } }
        );
        state.memSelectedId = res.id;
        state.memEditing = false;
        showToast(t("created"), "ok");
      } else {
        const baseVer = overrideBaseVersion || d.base_version || state.memSelectedCard?.version;
        await apiRequest(
          `/api/spaces/${encodeURIComponent(state.memSpaceId)}/cards/${encodeURIComponent(state.memSelectedId)}`,
          { method: "PUT", body: { base_version: baseVer, changes } }
        );
        state.memEditing = false;
        showToast(t("saved"), "ok");
      }
      await Promise.all([loadDashboard(), loadMemoriesList(), loadCardDetail(state.memSpaceId, state.memSelectedId)]);
      renderMemoriesView(root);
    } catch (err) {
      if (err.code === "VERSION_CONFLICT" && !isCreate) {
        try {
          const latest = await apiRequest(
            `/api/spaces/${encodeURIComponent(state.memSpaceId)}/cards/${encodeURIComponent(state.memSelectedId)}`
          );
          openVersionConflictModal({
            draft: d,
            serverCard: latest,
            onLoadLatest: (srv) => {
              state.memSelectedCard = srv;
              startEditCardDraft(srv);
              renderMemoriesView(root);
            },
            onForceSave: (srv) => {
              state.memSelectedCard = srv;
              state.memDraft.base_version = srv.base_version || srv.version;
              submitCard(srv.base_version || srv.version);
            },
          });
        } catch {
          state.memEditorError = err;
          renderMemoriesView(root);
        }
      } else {
        state.memEditorError = err;
        renderMemoriesView(root);
      }
    } finally {
      if (saveBtn && saveBtn.isConnected) {
        saveBtn.disabled = false;
        saveBtn.textContent = t("save");
      }
    }
  };

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    submitCard(null);
  });
}

// ---------------------------------------------------------------------------
// View 3: People (人脉通讯录)
// ---------------------------------------------------------------------------

function startNewPersonDraft() {
  state.peopleEditMode = "create";
  state.peopleEditing = true;
  state.peopleEditorError = null;
  state.peopleDraft = {
    name: "",
    aliasesText: "",
    disambiguation: "",
    org: "",
    role: "",
    relationship: "",
    status: "unverified",
    identity_verified_as_of: "",
    last_contact_at: "",
    visibility: "private",
    tagsText: "",
    body: "",
    base_version: null,
  };
}

function startEditPersonDraft(p) {
  state.peopleEditMode = "edit";
  state.peopleEditing = true;
  state.peopleEditorError = null;
  state.peopleDraft = {
    name: p.name || "",
    aliasesText: (p.aliases || []).join(", "),
    disambiguation: p.disambiguation || "",
    org: p.org || "",
    role: p.role || "",
    relationship: p.relationship || "",
    status: p.status || "unverified",
    identity_verified_as_of: p.identity_verified_as_of || "",
    last_contact_at: p.last_contact_at || "",
    visibility: p.visibility || "private",
    tagsText: (p.tags || []).join(", "),
    body: p.body || p.content || "",
    base_version: p.base_version || p.version,
  };
}

function renderPersonDetailOrEditor() {
  if (!state.peopleEditing) {
    const p = state.peopleSelectedCard;
    if (!p) {
      return `<div class="panel list-empty">${escapeHtml(t("selectCardHint"))}</div>`;
    }
    const statusBadge =
      p.status === "verified"
        ? "badge-ok"
        : p.status === "unverified"
          ? "badge-warn"
          : "";
    const statusText =
      p.status === "verified"
        ? t("peopleVerified")
        : p.status === "unverified"
          ? t("peopleUnverified")
          : t("peopleInactive");
    const relatedCards = p.related_cards || [];
    const relatedCardsHtml = relatedCards.length
      ? `<div class="hairline-list">${relatedCards
          .map((rc) => {
            const rawId = String(rc.id || "");
            const cardId = rawId.includes("/") ? rawId.split("/").slice(1).join("/") : rawId;
            const spaceId = rc.space_id || (rawId.includes("/") ? rawId.split("/")[0] : "");
            return `<button type="button" class="audit-item" data-backlink-space="${escapeHtml(spaceId)}" data-backlink-card="${escapeHtml(cardId)}">
              <span class="audit-item-title"><strong>${escapeHtml(rc.title || cardId)}</strong></span>
              <span class="audit-item-meta"><span>${escapeHtml(spaceId)} · ${escapeHtml(layerLabel(rc.layer))} · ${escapeHtml(rc.updated || "")}</span><span class="audit-item-arrow">${ICON_ARROW_RIGHT}</span></span>
            </button>`;
          })
          .join("")}</div>`
      : `<div class="muted small">${escapeHtml(t("noRelatedCards"))}</div>`;

    const relatedPeopleChips = (p.related_people || [])
      .map((pid) => {
        const hit = state.allPeopleCache.find((item) => item.id === pid);
        const label = hit ? hit.name : pid;
        return `<button type="button" class="chip-btn" data-open-person="${escapeHtml(pid)}" title="${escapeHtml(pid)}">${escapeHtml(label)}</button>`;
      })
      .join("");

    return `<article class="detail-sheet">
      <div class="detail-header-bar">
        <div class="row-wrap">
          <span class="badge ${statusBadge}">${escapeHtml(statusText)}</span>
          <span class="badge ${p.visibility === "shareable" ? "badge-ok" : "badge-private"}">${escapeHtml(p.visibility === "shareable" ? t("visShareable") : t("visPrivate"))}</span>
        </div>
        <div class="row-wrap">
          <button type="button" id="btn-person-edit" class="btn btn-secondary btn-sm">${escapeHtml(t("edit"))}</button>
          <button type="button" id="btn-person-delete" class="btn btn-danger-outline btn-sm">${escapeHtml(t("delete"))}</button>
        </div>
      </div>

      <div class="detail-person-hero">
        <div class="avatar avatar-lg ${personAvatarTone(p.id || p.name)}" aria-hidden="true">${escapeHtml(personInitials(p.name))}</div>
        <div class="detail-title-block">
          <h2 class="detail-title">${escapeHtml(p.name)}</h2>
          <div class="detail-meta-line">
            <span class="mono">${escapeHtml(p.id)}</span>
            ${p.org ? `<span>· ${escapeHtml(p.org)}</span>` : ""}
            ${p.role ? `<span>· ${escapeHtml(p.role)}</span>` : ""}
            ${p.relationship ? `<span>· ${escapeHtml(p.relationship)}</span>` : ""}
            ${p.disambiguation ? `<span>· ${escapeHtml(p.disambiguation)}</span>` : ""}
          </div>
          ${p.identity_verified_as_of || p.last_contact_at || p.updated ? `<div class="detail-meta-line">
            ${p.identity_verified_as_of ? `<span>${escapeHtml(t("personVerifiedAsOf"))}: ${escapeHtml(p.identity_verified_as_of)}</span>` : ""}
            ${p.last_contact_at ? `<span>· ${escapeHtml(t("personLastContact"))}: ${escapeHtml(p.last_contact_at)}</span>` : ""}
            ${p.updated ? `<span>· ${escapeHtml(t("updatedAt"))} ${escapeHtml(p.updated)}</span>` : ""}
          </div>` : ""}
        </div>
      </div>

      ${(p.aliases || []).length || (p.tags || []).length ? `<div class="row-wrap">${(p.aliases || []).map((a) => `<span class="badge">${escapeHtml(a)}</span>`).join("")}${(p.tags || []).map((tg) => `<span class="badge">#${escapeHtml(tg)}</span>`).join("")}</div>` : ""}

      ${renderSafeMarkdown(p.body || p.content || "")}

      <div class="detail-section-divider">
        <div class="detail-section-label">${escapeHtml(t("relatedCardsTitle"))}</div>
        ${relatedCards.length ? `<div class="backlink-list">${relatedCardsHtml}</div>` : relatedCardsHtml}
      </div>

      ${relatedPeopleChips ? `<div class="detail-section-divider"><div class="detail-section-label">${escapeHtml(t("relatedPeopleTitle"))}</div><div class="row-wrap">${relatedPeopleChips}</div></div>` : ""}
    </article>`;
  }

  const d = state.peopleDraft;
  const isCreate = state.peopleEditMode === "create";
  return `<form id="person-editor-form" class="detail-sheet">
    <div class="detail-header-bar">
      <h2 class="panel-title">${escapeHtml(isCreate ? t("newPerson") : t("edit"))}</h2>
      <div class="row-wrap">
        <button type="button" id="btn-person-cancel" class="btn btn-secondary btn-sm">${escapeHtml(t("cancel"))}</button>
        <button type="submit" id="btn-person-save" class="btn btn-primary btn-sm" title="Ctrl/Cmd + S">${escapeHtml(t("save"))}</button>
      </div>
    </div>

    ${renderEditorErrorBox(state.peopleEditorError)}

    <div class="form-grid-2">
      <div class="field">
        <label for="person-name">${escapeHtml(t("personName"))}</label>
        <input id="person-name" type="text" class="input" required value="${escapeHtml(d.name)}">
      </div>
      <div class="field">
        <label for="person-aliases">${escapeHtml(t("personAliases"))}</label>
        <input id="person-aliases" type="text" class="input" value="${escapeHtml(d.aliasesText)}">
      </div>
    </div>

    <div class="form-grid-3">
      <div class="field">
        <label for="person-org">${escapeHtml(t("personOrg"))}</label>
        <input id="person-org" type="text" class="input" value="${escapeHtml(d.org)}">
      </div>
      <div class="field">
        <label for="person-role">${escapeHtml(t("personRole"))}</label>
        <input id="person-role" type="text" class="input" value="${escapeHtml(d.role)}">
      </div>
      <div class="field">
        <label for="person-rel">${escapeHtml(t("personRelationship"))}</label>
        <input id="person-rel" type="text" class="input" value="${escapeHtml(d.relationship)}">
      </div>
    </div>

    <div class="form-grid-3">
      <div class="field">
        <label for="person-disambig">${escapeHtml(t("personDisambig"))}</label>
        <input id="person-disambig" type="text" class="input" value="${escapeHtml(d.disambiguation)}">
      </div>
      <div class="field">
        <label for="person-status">${escapeHtml(t("personStatus"))}</label>
        <select id="person-status" class="select">
          <option value="unverified" ${d.status === "unverified" ? "selected" : ""}>${escapeHtml(t("peopleUnverified"))}</option>
          <option value="verified" ${d.status === "verified" ? "selected" : ""}>${escapeHtml(t("peopleVerified"))}</option>
          <option value="inactive" ${d.status === "inactive" ? "selected" : ""}>${escapeHtml(t("peopleInactive"))}</option>
        </select>
      </div>
      <div class="field">
        <label for="person-visibility">${escapeHtml(t("visLabel"))}</label>
        <select id="person-visibility" class="select">
          <option value="private" ${d.visibility === "private" ? "selected" : ""}>${escapeHtml(t("visPrivate"))}</option>
          <option value="shareable" ${d.visibility === "shareable" ? "selected" : ""}>${escapeHtml(t("visShareable"))}</option>
        </select>
      </div>
    </div>

    <div class="form-grid-2">
      <div class="field">
        <label for="person-verified-as-of">${escapeHtml(t("personVerifiedAsOf"))}</label>
        <div class="input-with-btn">
          <input id="person-verified-as-of" type="date" class="input" value="${escapeHtml(d.identity_verified_as_of)}">
          <button type="button" id="btn-person-verify-today" class="btn btn-secondary btn-sm">${escapeHtml(t("verifyToday"))}</button>
        </div>
      </div>
      <div class="field">
        <label for="person-last-contact">${escapeHtml(t("personLastContact"))}</label>
        <div class="input-with-btn">
          <input id="person-last-contact" type="date" class="input" value="${escapeHtml(d.last_contact_at)}">
          <button type="button" id="btn-person-contact-today" class="btn btn-secondary btn-sm">${escapeHtml(t("contactToday"))}</button>
        </div>
      </div>
    </div>

    <div class="field">
      <label for="person-tags">${escapeHtml(t("tagsLabel"))}</label>
      <input id="person-tags" type="text" class="input" value="${escapeHtml(d.tagsText)}">
    </div>

    <div class="field">
      <div class="row-between">
        <label for="person-body">${escapeHtml(t("bodyLabel"))}</label>
        <button type="button" id="btn-person-mark-private" class="btn btn-secondary btn-xs">${ICON_LOCK} ${escapeHtml(t("markPrivateBtn"))}</button>
      </div>
      <textarea id="person-body" class="textarea">${escapeHtml(d.body)}</textarea>
    </div>
  </form>`;
}

function renderPeopleView(root) {
  if (!state.dashboard?.initialized) {
    root.innerHTML = `<div class="banner banner-accent">
      <div class="banner-content">
        <div class="banner-title">${escapeHtml(t("onboardTitle"))}</div>
        <div class="banner-desc">${escapeHtml(t("onboardDesc"))}</div>
      </div>
      <button type="button" id="btn-init-office-ppl" class="btn btn-primary">${escapeHtml(t("onboardBtn"))}</button>
    </div>`;
    root.querySelector("#btn-init-office-ppl")?.addEventListener("click", handleInitOfficeDefault);
    return;
  }

  const listHtml = state.peopleItems.length
    ? state.peopleItems
        .map(
          (p) => `<button type="button" class="list-item ${p.id === state.peopleSelectedId && !state.peopleEditing ? "is-selected" : ""}" data-select-person="${escapeHtml(p.id)}">
            <div class="person-row-wrap">
              <div class="avatar ${personAvatarTone(p.id || p.name)}" aria-hidden="true">${escapeHtml(personInitials(p.name))}</div>
              <div class="person-row-content">
                <div class="row-between">
                  <span class="list-item-title">${escapeHtml(p.name)}</span>
                  <span class="badge ${p.status === "verified" ? "badge-ok" : p.status === "unverified" ? "badge-warn" : ""}">${escapeHtml(p.status === "verified" ? t("peopleVerified") : p.status === "unverified" ? t("peopleUnverified") : t("peopleInactive"))}</span>
                </div>
                <div class="list-item-snippet">${escapeHtml([p.org, p.role, p.disambiguation].filter(Boolean).join(" · ") || cleanSnippetForList(p.snippet || ""))}</div>
              </div>
            </div>
          </button>`
        )
        .join("")
    : `<div class="list-empty">${escapeHtml(t("empty"))}</div>`;

  root.innerHTML = `<div class="split-layout">
    <section class="list-pane">
      <div class="list-controls">
        <div class="row-between">
          <span class="small muted tabular">${escapeHtml(t("totalPrefix"))}${state.peopleTotal}${escapeHtml(t("totalSuffix"))}</span>
          <button type="button" id="btn-person-new" class="btn btn-primary btn-sm">${ICON_PLUS}<span>${escapeHtml(t("newPerson"))}</span></button>
        </div>
        <div class="tab-bar tab-bar-full">
          ${[
            ["", t("peopleAll")],
            ["verified", t("peopleVerified")],
            ["unverified", t("peopleUnverified")],
            ["inactive", t("peopleInactive")],
          ]
            .map(
              ([val, label]) =>
                `<button type="button" class="tab-btn ${state.peopleStatus === val ? "is-active" : ""}" data-ppl-status="${escapeHtml(val)}">${escapeHtml(label)}</button>`
            )
            .join("")}
        </div>
        <div class="search-box">
          <span class="search-box-icon">${ICON_SEARCH}</span>
          <input id="ppl-search-input" type="search" class="input" placeholder="${escapeHtml(t("peopleSearchPlaceholder"))}" value="${escapeHtml(state.peopleQuery)}">
        </div>
      </div>
      <div class="list-scroll">${listHtml}</div>
    </section>

    <section id="people-detail-pane">${renderPersonDetailOrEditor()}</section>
  </div>`;

  root.querySelectorAll("[data-ppl-status]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      clearSearchTimers("people");
      state.peopleStatus = btn.getAttribute("data-ppl-status") || "";
      await loadPeopleList();
      await autoSelectFirstPersonIfNeeded();
      renderPeopleView(root);
    });
  });
  root.querySelector("#ppl-search-input")?.addEventListener("input", (e) => {
    state.peopleQuery = e.target.value;
    const caret = e.target.selectionStart;
    clearSearchTimers("people");
    const seq = state.searchSeq.people;
    state.searchTimers.people = setTimeout(async () => {
      state.searchTimers.people = null;
      try {
        await loadPeopleList();
      } catch (err) {
        if (seq === state.searchSeq.people && state.view === "people" && !state.peopleEditing) {
          showToast(err.message || "Error loading data", "error");
        }
        return;
      }
      if (seq !== state.searchSeq.people || state.view !== "people" || state.peopleEditing) {
        return;
      }
      renderPeopleView(root);
      updateSearchInputFocus(root, "ppl-search-input", caret);
    }, 220);
  });
  root.querySelector("#btn-person-new")?.addEventListener("click", () => {
    clearSearchTimers("people");
    startNewPersonDraft();
    renderPeopleView(root);
  });
  root.querySelectorAll("[data-select-person]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      clearSearchTimers("people");
      const pid = btn.getAttribute("data-select-person") || "";
      state.peopleSelectedId = pid;
      state.peopleEditing = false;
      state.peopleEditorError = null;
      try {
        await loadPersonDetail(pid);
      } catch (err) {
        showToast(err.message, "error");
      }
      renderPeopleView(root);
    });
  });

  bindPersonDetailEvents(root);
}

function bindPersonDetailEvents(root) {
  const pane = root.querySelector("#people-detail-pane");
  if (!pane) return;
  bindWikilinkClicks(pane);

  pane.querySelectorAll("[data-backlink-card]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sid = btn.getAttribute("data-backlink-space") || "";
      const cid = btn.getAttribute("data-backlink-card") || "";
      navigateToCard(sid, cid);
    });
  });
  pane.querySelectorAll("[data-open-person]").forEach((btn) => {
    btn.addEventListener("click", () => navigateToPerson(btn.getAttribute("data-open-person")));
  });
  pane.querySelector("#btn-person-edit")?.addEventListener("click", () => {
    if (!state.peopleSelectedCard) return;
    clearSearchTimers("people");
    startEditPersonDraft(state.peopleSelectedCard);
    renderPeopleView(root);
  });
  pane.querySelector("#btn-person-delete")?.addEventListener("click", () => {
    const p = state.peopleSelectedCard;
    if (!p) return;
    confirmAction({
      title: t("delete"),
      message: t("confirmDeletePerson"),
      confirmLabel: t("delete"),
      onConfirm: async () => {
        try {
          const res = await apiRequest(`/api/people/${encodeURIComponent(p.id)}`, {
            method: "DELETE",
            body: { base_version: p.base_version || p.version },
          });
          state.peopleSelectedId = "";
          state.peopleSelectedCard = null;
          await Promise.all([loadDashboard(), loadPeopleList()]);
          await autoSelectFirstPersonIfNeeded();
          renderPeopleView(root);
          if (res.trash_file) {
            showToast(t("deleted"), "ok", {
              label: t("undo"),
              onClick: async () => {
                try {
                  await apiRequest("/api/trash/restore", {
                    method: "POST",
                    body: { filename: res.trash_file },
                  });
                  showToast(t("restored"), "ok");
                  await Promise.all([loadDashboard(), loadPeopleList()]);
                  await autoSelectFirstPersonIfNeeded();
                  if (state.view === "people") renderPeopleView(root);
                } catch (restoreErr) {
                  showToast(restoreErr.message, "error");
                }
              },
            });
          } else {
            showToast(t("deleted"), "ok");
          }
        } catch (err) {
          showToast(err.message, "error");
        }
      },
    });
  });

  const form = pane.querySelector("#person-editor-form");
  if (!form || !state.peopleDraft) return;

  const sync = () => {
    const d = state.peopleDraft;
    d.name = form.querySelector("#person-name")?.value ?? d.name;
    d.aliasesText = form.querySelector("#person-aliases")?.value ?? "";
    d.org = form.querySelector("#person-org")?.value ?? "";
    d.role = form.querySelector("#person-role")?.value ?? "";
    d.relationship = form.querySelector("#person-rel")?.value ?? "";
    d.disambiguation = form.querySelector("#person-disambig")?.value ?? "";
    d.status = form.querySelector("#person-status")?.value ?? d.status;
    d.visibility = form.querySelector("#person-visibility")?.value ?? d.visibility;
    d.identity_verified_as_of = form.querySelector("#person-verified-as-of")?.value ?? "";
    d.last_contact_at = form.querySelector("#person-last-contact")?.value ?? "";
    d.tagsText = form.querySelector("#person-tags")?.value ?? "";
    d.body = form.querySelector("#person-body")?.value ?? "";
  };
  form.addEventListener("input", sync);
  form.querySelector("#btn-person-verify-today")?.addEventListener("click", () => {
    const el = form.querySelector("#person-verified-as-of");
    if (el) {
      el.value = todayIso();
      sync();
    }
  });
  form.querySelector("#btn-person-contact-today")?.addEventListener("click", () => {
    const el = form.querySelector("#person-last-contact");
    if (el) {
      el.value = todayIso();
      sync();
    }
  });
  form.querySelector("#btn-person-mark-private")?.addEventListener("click", () => {
    insertPrivateWrapper(form.querySelector("#person-body"));
    sync();
  });
  form.querySelector("#btn-person-cancel")?.addEventListener("click", () => {
    state.peopleEditing = false;
    state.peopleEditorError = null;
    renderPeopleView(root);
  });

  const submitPerson = async (overrideBaseVersion = null) => {
    sync();
    const d = state.peopleDraft;
    const isCreate = state.peopleEditMode === "create";
    const changes = {
      name: d.name.trim(),
      status: d.status,
      visibility: d.visibility,
      aliases: parseListInput(d.aliasesText),
      tags: parseListInput(d.tagsText),
      body: d.body,
    };
    const setOpt = (key, val, origVal) => {
      const cleaned = String(val ?? "").trim();
      if (cleaned) changes[key] = cleaned;
      else if (!isCreate && origVal) changes[key] = null;
    };
    setOpt("disambiguation", d.disambiguation, state.peopleSelectedCard?.disambiguation);
    setOpt("org", d.org, state.peopleSelectedCard?.org);
    setOpt("role", d.role, state.peopleSelectedCard?.role);
    setOpt("relationship", d.relationship, state.peopleSelectedCard?.relationship);
    setOpt("identity_verified_as_of", d.identity_verified_as_of, state.peopleSelectedCard?.identity_verified_as_of);
    setOpt("last_contact_at", d.last_contact_at, state.peopleSelectedCard?.last_contact_at);

    const saveBtn = form.querySelector("#btn-person-save");
    if (saveBtn) {
      saveBtn.disabled = true;
      saveBtn.textContent = t("saving");
    }
    try {
      state.peopleEditorError = null;
      if (isCreate) {
        const res = await apiRequest("/api/people", { method: "POST", body: { changes } });
        state.peopleSelectedId = res.id;
        state.peopleEditing = false;
        showToast(t("created"), "ok");
      } else {
        const baseVer = overrideBaseVersion || d.base_version || state.peopleSelectedCard?.version;
        await apiRequest(`/api/people/${encodeURIComponent(state.peopleSelectedId)}`, {
          method: "PUT",
          body: { base_version: baseVer, changes },
        });
        state.peopleEditing = false;
        showToast(t("saved"), "ok");
      }
      await Promise.all([loadDashboard(), loadPeopleList(), loadPersonDetail(state.peopleSelectedId)]);
      renderPeopleView(root);
    } catch (err) {
      if (err.code === "VERSION_CONFLICT" && !isCreate) {
        try {
          const latest = await apiRequest(`/api/people/${encodeURIComponent(state.peopleSelectedId)}`);
          openVersionConflictModal({
            draft: d,
            serverCard: latest,
            onLoadLatest: (srv) => {
              state.peopleSelectedCard = srv;
              startEditPersonDraft(srv);
              renderPeopleView(root);
            },
            onForceSave: (srv) => {
              state.peopleSelectedCard = srv;
              state.peopleDraft.base_version = srv.base_version || srv.version;
              submitPerson(srv.base_version || srv.version);
            },
          });
        } catch {
          state.peopleEditorError = err;
          renderPeopleView(root);
        }
      } else {
        state.peopleEditorError = err;
        renderPeopleView(root);
      }
    } finally {
      if (saveBtn && saveBtn.isConnected) {
        saveBtn.disabled = false;
        saveBtn.textContent = t("save");
      }
    }
  };

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    submitPerson(null);
  });
}

// ---------------------------------------------------------------------------
// View 4: Digest & Read-Only Profile (摘要与画像)
// ---------------------------------------------------------------------------

function startNewDigestDraft() {
  state.digestEditMode = "create";
  state.digestEditing = true;
  state.digestEditorError = null;
  state.digestDraft = {
    title: "",
    digest_kind: "active",
    period: "",
    coveredSpacesText: "",
    business_fact_as_of: "",
    visibility: "private",
    tagsText: "",
    body: "",
    base_version: null,
  };
}

function startEditDigestDraft(d) {
  state.digestEditMode = "edit";
  state.digestEditing = true;
  state.digestEditorError = null;
  state.digestDraft = {
    title: d.title || "",
    digest_kind: d.digest_kind || "active",
    period: d.period || "",
    coveredSpacesText: (d.covered_spaces || []).join(", "),
    business_fact_as_of: d.business_fact_as_of || "",
    visibility: d.visibility || "private",
    tagsText: (d.tags || []).join(", "),
    body: d.body || d.content || "",
    base_version: d.base_version || d.version,
  };
}

function renderDigestDetailOrEditor() {
  if (!state.digestEditing) {
    const d = state.digestSelectedCard;
    if (!d) return `<div class="panel list-empty">${escapeHtml(t("selectCardHint"))}</div>`;
    return `<article class="detail-sheet">
      <div class="detail-header-bar">
        <div class="row-wrap">
          <span class="badge badge-accent">${escapeHtml(d.digest_kind === "periodic" ? t("digestPeriodic") : t("digestActive"))}</span>
          ${d.period ? `<span class="badge mono">${escapeHtml(d.period)}</span>` : ""}
          <span class="badge ${d.visibility === "shareable" ? "badge-ok" : "badge-private"}">${escapeHtml(d.visibility === "shareable" ? t("visShareable") : t("visPrivate"))}</span>
        </div>
        <div class="row-wrap">
          <button type="button" id="btn-digest-edit" class="btn btn-secondary btn-sm">${escapeHtml(t("edit"))}</button>
          <button type="button" id="btn-digest-delete" class="btn btn-danger-outline btn-sm">${escapeHtml(t("delete"))}</button>
        </div>
      </div>

      <div class="detail-title-block">
        <h2 class="detail-title">${escapeHtml(d.title)}</h2>
        <div class="detail-meta-line">
          <span class="mono">${escapeHtml(d.id)}</span>
          ${d.updated ? `<span>· ${escapeHtml(t("updatedAt"))} ${escapeHtml(d.updated)}</span>` : ""}
          ${d.business_fact_as_of ? `<span>· ${escapeHtml(t("factAsOf"))} ${escapeHtml(d.business_fact_as_of)}</span>` : ""}
        </div>
        ${(d.covered_spaces || []).length || (d.tags || []).length ? `<div class="row-wrap">${(d.covered_spaces || []).map((s) => `<span class="badge mono">${escapeHtml(s)}</span>`).join("")}${(d.tags || []).map((tg) => `<span class="badge">#${escapeHtml(tg)}</span>`).join("")}</div>` : ""}
      </div>

      ${renderSafeMarkdown(d.body || d.content || "")}
    </article>`;
  }

  const dr = state.digestDraft;
  const isCreate = state.digestEditMode === "create";
  return `<form id="digest-editor-form" class="detail-sheet">
    <div class="detail-header-bar">
      <h2 class="panel-title">${escapeHtml(isCreate ? t("newDigest") : t("edit"))}</h2>
      <div class="row-wrap">
        <button type="button" id="btn-digest-cancel" class="btn btn-secondary btn-sm">${escapeHtml(t("cancel"))}</button>
        <button type="submit" id="btn-digest-save" class="btn btn-primary btn-sm" title="Ctrl/Cmd + S">${escapeHtml(t("save"))}</button>
      </div>
    </div>

    ${renderEditorErrorBox(state.digestEditorError)}

    <div class="field">
      <label for="digest-title">${escapeHtml(t("titleLabel"))}</label>
      <input id="digest-title" type="text" class="input" required value="${escapeHtml(dr.title)}">
    </div>

    <div class="form-grid-3">
      <div class="field">
        <label for="digest-kind">${escapeHtml(t("digestKind"))}</label>
        <select id="digest-kind" class="select">
          <option value="active" ${dr.digest_kind === "active" ? "selected" : ""}>${escapeHtml(t("digestActive"))}</option>
          <option value="periodic" ${dr.digest_kind === "periodic" ? "selected" : ""}>${escapeHtml(t("digestPeriodic"))}</option>
        </select>
      </div>
      <div class="field">
        <label for="digest-period">${escapeHtml(t("digestPeriod"))}</label>
        <input id="digest-period" type="text" class="input" value="${escapeHtml(dr.period)}">
      </div>
      <div class="field">
        <label for="digest-visibility">${escapeHtml(t("visLabel"))}</label>
        <select id="digest-visibility" class="select">
          <option value="private" ${dr.visibility === "private" ? "selected" : ""}>${escapeHtml(t("visPrivate"))}</option>
          <option value="shareable" ${dr.visibility === "shareable" ? "selected" : ""}>${escapeHtml(t("visShareable"))}</option>
        </select>
      </div>
    </div>

    <div class="form-grid-3">
      <div class="field">
        <label for="digest-spaces">${escapeHtml(t("digestCoveredSpaces"))}</label>
        <input id="digest-spaces" type="text" class="input" value="${escapeHtml(dr.coveredSpacesText)}">
      </div>
      <div class="field">
        <label for="digest-as-of">${escapeHtml(t("asOfLabel"))}</label>
        <div class="input-with-btn">
          <input id="digest-as-of" type="date" class="input" value="${escapeHtml(dr.business_fact_as_of)}">
          <button type="button" id="btn-digest-verify-today" class="btn btn-secondary btn-xs">${escapeHtml(t("verifyToday"))}</button>
        </div>
      </div>
      <div class="field">
        <label for="digest-tags">${escapeHtml(t("tagsLabel"))}</label>
        <input id="digest-tags" type="text" class="input" value="${escapeHtml(dr.tagsText)}">
      </div>
    </div>

    <div class="field">
      <div class="row-between">
        <label for="digest-body">${escapeHtml(t("bodyLabel"))}</label>
        <button type="button" id="btn-digest-mark-private" class="btn btn-secondary btn-xs">${ICON_LOCK} ${escapeHtml(t("markPrivateBtn"))}</button>
      </div>
      <textarea id="digest-body" class="textarea">${escapeHtml(dr.body)}</textarea>
    </div>
  </form>`;
}

function renderProfileItems(items) {
  if (!items || !items.length) return `<div class="muted small">${escapeHtml(t("empty"))}</div>`;
  return `<div class="hairline-list">${items
    .map(
      (item) => `<div class="profile-row">
        <div class="profile-row-text">${escapeHtml(item.text)}</div>
        ${(item.sources || []).length ? `<div class="row-wrap">
          ${(item.sources || [])
            .map(
              (src) => `<button type="button" class="chip-btn" data-prof-space="${escapeHtml(src.space_id)}" data-prof-card="${escapeHtml(src.card_id)}">
                <span class="mono">${escapeHtml(src.space_id)}/${escapeHtml(src.card_id)}</span>
                <span class="badge ${src.valid ? "badge-ok" : "badge-warn"}">${escapeHtml(src.valid ? t("sourceValid") : t("sourceStale"))}</span>
              </button>`
            )
            .join("")}
        </div>` : ""}
      </div>`
    )
    .join("")}</div>`;
}

function renderDigestView(root) {
  const topTabs = `<div class="row-between">
    <div class="tab-bar">
      <button type="button" class="tab-btn ${state.digestTab === "digests" ? "is-active" : ""}" data-digest-tab="digests">${escapeHtml(t("digestTabList"))}</button>
      <button type="button" class="tab-btn ${state.digestTab === "profile" ? "is-active" : ""}" data-digest-tab="profile">${escapeHtml(t("digestTabProfile"))}</button>
    </div>
  </div>`;

  if (state.digestTab === "profile") {
    const prof = state.profileData;
    const bodyHtml = !prof || !prof.exists
      ? `<div class="panel list-empty">${escapeHtml(t("profileMissing"))}</div>`
      : `<div class="stack-lg">
          <div class="panel stack-md">
            <div class="row-between">
              <div>
                <h2 class="panel-title">${escapeHtml(prof.title || t("digestTabProfile"))}</h2>
                <div class="panel-subtitle tabular">${prof.updated ? `${escapeHtml(t("updatedAt"))} ${escapeHtml(prof.updated)} · ` : ""}${escapeHtml(t("versionLabel"))} <span class="mono">${escapeHtml(prof.version || "-")}</span></div>
              </div>
              <span class="badge">${escapeHtml(t("readonlyTag"))}</span>
            </div>
            <div class="banner banner-accent"><div class="banner-desc">${escapeHtml(t("profileReadonlyHint"))}</div></div>
          </div>

          <section class="panel stack-sm">
            <h3 class="panel-title">${escapeHtml(t("profileActiveTitle"))} <span class="muted tabular">(${(prof.active_items || []).length})</span></h3>
            ${renderProfileItems(prof.active_items)}
          </section>

          <section class="panel stack-sm">
            <h3 class="panel-title">${escapeHtml(t("profilePendingTitle"))} <span class="muted tabular">(${(prof.pending_items || []).length})</span></h3>
            ${renderProfileItems(prof.pending_items)}
          </section>
        </div>`;

    root.innerHTML = `<div class="stack-md">${topTabs}${bodyHtml}</div>`;
    root.querySelectorAll("[data-digest-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        clearSearchTimers("digest");
        state.digestTab = btn.getAttribute("data-digest-tab") || "digests";
        renderDigestView(root);
      });
    });
    root.querySelectorAll("[data-prof-card]").forEach((btn) => {
      btn.addEventListener("click", () => {
        navigateToCard(
          btn.getAttribute("data-prof-space") || "",
          btn.getAttribute("data-prof-card") || ""
        );
      });
    });
    return;
  }

  if (!state.dashboard?.initialized) {
    root.innerHTML = `<div class="stack-md">${topTabs}<div class="banner banner-accent">
      <div class="banner-content">
        <div class="banner-title">${escapeHtml(t("onboardTitle"))}</div>
        <div class="banner-desc">${escapeHtml(t("onboardDesc"))}</div>
      </div>
      <button type="button" id="btn-init-office-dg" class="btn btn-primary">${escapeHtml(t("onboardBtn"))}</button>
    </div></div>`;
    root.querySelector("#btn-init-office-dg")?.addEventListener("click", handleInitOfficeDefault);
    root.querySelectorAll("[data-digest-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        clearSearchTimers("digest");
        state.digestTab = btn.getAttribute("data-digest-tab") || "digests";
        renderDigestView(root);
      });
    });
    return;
  }

  const listHtml = state.digestItems.length
    ? state.digestItems
        .map((item) => {
          const cleanSnippet = cleanSnippetForList(item.snippet || "");
          return `<button type="button" class="list-item ${item.id === state.digestSelectedId && !state.digestEditing ? "is-selected" : ""}" data-select-digest="${escapeHtml(item.id)}">
            <div class="list-item-meta">
              <span class="badge ${item.digest_kind === "active" ? "badge-accent" : ""}">${escapeHtml(item.digest_kind === "periodic" ? t("digestPeriodic") : t("digestActive"))}</span>
              <span>${escapeHtml(item.period || item.updated || "")}</span>
            </div>
            <div class="list-item-title">${escapeHtml(item.title)}</div>
            ${cleanSnippet ? `<div class="list-item-snippet">${escapeHtml(cleanSnippet)}</div>` : ""}
          </button>`;
        })
        .join("")
    : `<div class="list-empty">${escapeHtml(t("empty"))}</div>`;

  root.innerHTML = `<div class="stack-md">
    ${topTabs}
    <div class="split-layout">
      <section class="list-pane">
        <div class="list-controls">
          <div class="row-between">
            <span class="small muted tabular">${escapeHtml(t("totalPrefix"))}${state.digestTotal}${escapeHtml(t("totalSuffix"))}</span>
            <button type="button" id="btn-digest-new" class="btn btn-primary btn-sm">${ICON_PLUS}<span>${escapeHtml(t("newDigest"))}</span></button>
          </div>
          <div class="tab-bar tab-bar-full">
            ${[
              ["", t("digestAll")],
              ["active", t("digestActive")],
              ["periodic", t("digestPeriodic")],
            ]
              .map(
                ([val, label]) =>
                  `<button type="button" class="tab-btn ${state.digestKind === val ? "is-active" : ""}" data-dg-kind="${escapeHtml(val)}">${escapeHtml(label)}</button>`
              )
              .join("")}
          </div>
          <div class="search-box">
            <span class="search-box-icon">${ICON_SEARCH}</span>
            <input id="dg-search-input" type="search" class="input" placeholder="${escapeHtml(t("digestSearchPlaceholder"))}" value="${escapeHtml(state.digestQuery)}">
          </div>
        </div>
        <div class="list-scroll">${listHtml}</div>
      </section>

      <section id="digest-detail-pane">${renderDigestDetailOrEditor()}</section>
    </div>
  </div>`;

  root.querySelectorAll("[data-digest-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      clearSearchTimers("digest");
      state.digestTab = btn.getAttribute("data-digest-tab") || "digests";
      renderDigestView(root);
    });
  });
  root.querySelectorAll("[data-dg-kind]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      clearSearchTimers("digest");
      state.digestKind = btn.getAttribute("data-dg-kind") || "";
      await loadDigestsList();
      await autoSelectFirstDigestIfNeeded();
      renderDigestView(root);
    });
  });
  root.querySelector("#dg-search-input")?.addEventListener("input", (e) => {
    state.digestQuery = e.target.value;
    const caret = e.target.selectionStart;
    clearSearchTimers("digest");
    const seq = state.searchSeq.digest;
    state.searchTimers.digest = setTimeout(async () => {
      state.searchTimers.digest = null;
      try {
        await loadDigestsList();
      } catch (err) {
        if (
          seq === state.searchSeq.digest &&
          state.view === "digest" &&
          state.digestTab === "digests" &&
          !state.digestEditing
        ) {
          showToast(err.message || "Error loading data", "error");
        }
        return;
      }
      if (
        seq !== state.searchSeq.digest ||
        state.view !== "digest" ||
        state.digestTab !== "digests" ||
        state.digestEditing
      ) {
        return;
      }
      renderDigestView(root);
      updateSearchInputFocus(root, "dg-search-input", caret);
    }, 220);
  });
  root.querySelector("#btn-digest-new")?.addEventListener("click", () => {
    clearSearchTimers("digest");
    startNewDigestDraft();
    renderDigestView(root);
  });
  root.querySelectorAll("[data-select-digest]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      clearSearchTimers("digest");
      const did = btn.getAttribute("data-select-digest") || "";
      state.digestSelectedId = did;
      state.digestEditing = false;
      state.digestEditorError = null;
      try {
        await loadDigestDetail(did);
      } catch (err) {
        showToast(err.message, "error");
      }
      renderDigestView(root);
    });
  });

  bindDigestDetailEvents(root);
}

function bindDigestDetailEvents(root) {
  const pane = root.querySelector("#digest-detail-pane");
  if (!pane) return;
  bindWikilinkClicks(pane);

  pane.querySelector("#btn-digest-edit")?.addEventListener("click", () => {
    if (!state.digestSelectedCard) return;
    clearSearchTimers("digest");
    startEditDigestDraft(state.digestSelectedCard);
    renderDigestView(root);
  });
  pane.querySelector("#btn-digest-delete")?.addEventListener("click", () => {
    const d = state.digestSelectedCard;
    if (!d) return;
    confirmAction({
      title: t("delete"),
      message: t("confirmDeleteDigest"),
      confirmLabel: t("delete"),
      onConfirm: async () => {
        try {
          const res = await apiRequest(`/api/digests/${encodeURIComponent(d.id)}`, {
            method: "DELETE",
            body: { base_version: d.base_version || d.version },
          });
          state.digestSelectedId = "";
          state.digestSelectedCard = null;
          await Promise.all([loadDashboard(), loadDigestsList()]);
          await autoSelectFirstDigestIfNeeded();
          renderDigestView(root);
          if (res.trash_file) {
            showToast(t("deleted"), "ok", {
              label: t("undo"),
              onClick: async () => {
                try {
                  await apiRequest("/api/trash/restore", {
                    method: "POST",
                    body: { filename: res.trash_file },
                  });
                  showToast(t("restored"), "ok");
                  await Promise.all([loadDashboard(), loadDigestsList()]);
                  await autoSelectFirstDigestIfNeeded();
                  if (state.view === "digest") renderDigestView(root);
                } catch (restoreErr) {
                  showToast(restoreErr.message, "error");
                }
              },
            });
          } else {
            showToast(t("deleted"), "ok");
          }
        } catch (err) {
          showToast(err.message, "error");
        }
      },
    });
  });

  const form = pane.querySelector("#digest-editor-form");
  if (!form || !state.digestDraft) return;
  const sync = () => {
    const dr = state.digestDraft;
    dr.title = form.querySelector("#digest-title")?.value ?? dr.title;
    dr.digest_kind = form.querySelector("#digest-kind")?.value ?? dr.digest_kind;
    dr.period = form.querySelector("#digest-period")?.value ?? "";
    dr.visibility = form.querySelector("#digest-visibility")?.value ?? dr.visibility;
    dr.coveredSpacesText = form.querySelector("#digest-spaces")?.value ?? "";
    dr.business_fact_as_of = form.querySelector("#digest-as-of")?.value ?? "";
    dr.tagsText = form.querySelector("#digest-tags")?.value ?? "";
    dr.body = form.querySelector("#digest-body")?.value ?? "";
  };
  form.addEventListener("input", sync);
  form.querySelector("#btn-digest-verify-today")?.addEventListener("click", () => {
    const el = form.querySelector("#digest-as-of");
    if (el) {
      el.value = todayIso();
      sync();
    }
  });
  form.querySelector("#btn-digest-mark-private")?.addEventListener("click", () => {
    insertPrivateWrapper(form.querySelector("#digest-body"));
    sync();
  });
  form.querySelector("#btn-digest-cancel")?.addEventListener("click", () => {
    state.digestEditing = false;
    state.digestEditorError = null;
    renderDigestView(root);
  });

  const submitDigest = async (overrideBaseVersion = null) => {
    sync();
    const dr = state.digestDraft;
    const isCreate = state.digestEditMode === "create";
    const changes = {
      title: dr.title.trim(),
      digest_kind: dr.digest_kind,
      visibility: dr.visibility,
      covered_spaces: parseListInput(dr.coveredSpacesText),
      tags: parseListInput(dr.tagsText),
      body: dr.body,
    };
    if (dr.period.trim()) changes.period = dr.period.trim();
    else if (!isCreate && state.digestSelectedCard?.period) changes.period = null;
    if (dr.business_fact_as_of.trim()) changes.business_fact_as_of = dr.business_fact_as_of.trim();
    else if (!isCreate && state.digestSelectedCard?.business_fact_as_of) changes.business_fact_as_of = null;

    const saveBtn = form.querySelector("#btn-digest-save");
    if (saveBtn) {
      saveBtn.disabled = true;
      saveBtn.textContent = t("saving");
    }
    try {
      state.digestEditorError = null;
      if (isCreate) {
        const res = await apiRequest("/api/digests", { method: "POST", body: { changes } });
        state.digestSelectedId = res.id;
        state.digestEditing = false;
        showToast(t("created"), "ok");
      } else {
        const baseVer = overrideBaseVersion || dr.base_version || state.digestSelectedCard?.version;
        await apiRequest(`/api/digests/${encodeURIComponent(state.digestSelectedId)}`, {
          method: "PUT",
          body: { base_version: baseVer, changes },
        });
        state.digestEditing = false;
        showToast(t("saved"), "ok");
      }
      await Promise.all([loadDashboard(), loadDigestsList(), loadDigestDetail(state.digestSelectedId)]);
      renderDigestView(root);
    } catch (err) {
      if (err.code === "VERSION_CONFLICT" && !isCreate) {
        try {
          const latest = await apiRequest(`/api/digests/${encodeURIComponent(state.digestSelectedId)}`);
          openVersionConflictModal({
            draft: dr,
            serverCard: latest,
            onLoadLatest: (srv) => {
              state.digestSelectedCard = srv;
              startEditDigestDraft(srv);
              renderDigestView(root);
            },
            onForceSave: (srv) => {
              state.digestSelectedCard = srv;
              state.digestDraft.base_version = srv.base_version || srv.version;
              submitDigest(srv.base_version || srv.version);
            },
          });
        } catch {
          state.digestEditorError = err;
          renderDigestView(root);
        }
      } else {
        state.digestEditorError = err;
        renderDigestView(root);
      }
    } finally {
      if (saveBtn && saveBtn.isConnected) {
        saveBtn.disabled = false;
        saveBtn.textContent = t("save");
      }
    }
  };

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    submitDigest(null);
  });
}

// ---------------------------------------------------------------------------
// View 5: Settings, Connect Wizard & Recovery (设置与恢复)
// ---------------------------------------------------------------------------

function renderSwitchRow(id, title, desc, checked) {
  return `<div class="switch-row">
    <div class="switch-info">
      <div class="switch-title">${escapeHtml(title)}</div>
      ${desc ? `<div class="switch-desc">${escapeHtml(desc)}</div>` : ""}
    </div>
    <label class="switch">
      <input type="checkbox" id="${escapeHtml(id)}" ${checked ? "checked" : ""}>
      <span class="switch-slider"></span>
    </label>
  </div>`;
}

function clientDisplayName(id) {
  if (id === "workbuddy") return "WorkBuddy";
  if (id === "antigravity") return "Antigravity";
  if (id === "codex") return "Codex";
  if (id === "claude-code") return "Claude Code";
  if (id === "cursor") return "Cursor";
  if (id === "claude-desktop") return "Claude Desktop";
  return "Generic";
}

function openRestoreBackupModal(item, root) {
  const isConfig = String(item.filename || "").startsWith("config/") && String(item.filename).endsWith(".toml");
  const spaces = state.settings?.spaces || [];
  const spaceOpts = spaces
    .map((sp) => `<option value="${escapeHtml(sp.space_id)}">${escapeHtml(sp.space_id)}</option>`)
    .join("");

  openModal({
    title: t("restoreConfirmTitle"),
    bodyHtml: isConfig
      ? `<div class="stack-sm">
          <div class="mono small">${escapeHtml(item.filename)}</div>
          <p class="muted">${escapeHtml(t("restoreConfigNote"))}</p>
        </div>`
      : `<div class="stack-sm">
          <div class="mono small">${escapeHtml(item.filename)}</div>
          <p class="muted">${escapeHtml(t("restoreMdNote"))}</p>
          <div class="field">
            <label for="restore-kind">${escapeHtml(t("restoreTargetKind"))}</label>
            <select id="restore-kind" class="select">
              <option value="space">space</option>
              <option value="people">people</option>
              <option value="digest">digest</option>
            </select>
          </div>
          <div class="field" id="restore-space-field">
            <label for="restore-space-id">${escapeHtml(t("restoreSpaceId"))}</label>
            ${spaces.length ? `<select id="restore-space-id" class="select">${spaceOpts}</select>` : `<input id="restore-space-id" type="text" class="input" value="office">`}
          </div>
          <div class="field">
            <label for="restore-rel-path">${escapeHtml(t("restoreRelPath"))}</label>
            <input id="restore-rel-path" type="text" class="input" placeholder="L0/m_xxxx.md">
          </div>
          <label class="checkbox-row small">
            <input id="restore-force" type="checkbox">
            <span>${escapeHtml(t("restoreForceLabel"))}</span>
          </label>
        </div>`,
    onBind: (bodyEl) => {
      const kindSel = bodyEl.querySelector("#restore-kind");
      const spaceField = bodyEl.querySelector("#restore-space-field");
      const relInput = bodyEl.querySelector("#restore-rel-path");
      kindSel?.addEventListener("change", () => {
        const isSpace = kindSel.value === "space";
        if (spaceField) spaceField.hidden = !isSpace;
        if (relInput) {
          relInput.placeholder =
            kindSel.value === "people"
              ? "p_xxxx.md"
              : kindSel.value === "digest"
                ? "d_xxxx.md"
                : "L0/m_xxxx.md";
        }
      });
    },
    buttons: [
      { label: t("cancel"), className: "btn btn-secondary", onClick: () => closeModal() },
      {
        label: t("restoreConfirmBtn"),
        className: "btn btn-primary",
        onClick: async () => {
          const payload = { filename: item.filename };
          if (isConfig) {
            payload.target_kind = "config";
            payload.force = true;
          } else {
            const modalBody = document.getElementById("modal-body");
            const targetKind = modalBody?.querySelector("#restore-kind")?.value || "space";
            payload.target_kind = targetKind;
            if (targetKind === "space") {
              payload.space_id = modalBody?.querySelector("#restore-space-id")?.value || "";
            }
            payload.rel_path = modalBody?.querySelector("#restore-rel-path")?.value?.trim() || "";
            payload.force = Boolean(modalBody?.querySelector("#restore-force")?.checked);
          }
          try {
            await apiRequest("/api/backups/restore", { method: "POST", body: payload });
            closeModal();
            showToast(t("restored"), "ok");
            await refreshCurrentView();
          } catch (err) {
            showToast(err.message, "error");
          }
        },
      },
    ],
  });
}

async function restoreTrashItem(filename, force = false, root = null) {
  try {
    await apiRequest("/api/trash/restore", {
      method: "POST",
      body: { filename, force },
    });
    showToast(t("restored"), "ok");
    await refreshCurrentView();
  } catch (err) {
    if (err.code === "GUARD_FAILED" && !force) {
      openModal({
        title: t("overwritePromptTitle"),
        bodyHtml: `<p>${escapeHtml(t("overwritePromptDesc"))}</p><div class="mono small">${escapeHtml(filename)}</div>`,
        buttons: [
          { label: t("cancel"), className: "btn btn-secondary", onClick: () => closeModal() },
          {
            label: t("overwriteConfirmBtn"),
            className: "btn btn-danger",
            onClick: async () => {
              closeModal();
              await restoreTrashItem(filename, true, root);
            },
          },
        ],
      });
      return;
    }
    showToast(err.message, "error");
  }
}

function updateSettingsDirtyIndicator(root) {
  const dirtyEl = root.querySelector("#settings-dirty-pill");
  if (!dirtyEl) return;
  dirtyEl.hidden = !isSettingsDraftDirty();
}

function renderSettingsView(root) {
  const s = state.settings;
  if (!s) {
    root.innerHTML = renderDashboardSkeleton();
    return;
  }
  const d = state.settingsDraft;
  const tier1 = s.tier1_clients || ["workbuddy", "antigravity", "codex"];
  const legacyClients = (s.all_clients || ["claude-code", "cursor", "claude-desktop", "generic"]).filter(
    (c) => !tier1.includes(c)
  );
  const spaces = s.spaces || [];
  const workspaces = s.workspaces || [];
  const missingWp = s.missing_write_policy_bindings || [];

  const missingWpHtml = missingWp.length
    ? `<div class="stack-sm">
        <div class="banner banner-warn">
          <div class="banner-content">
            <div class="banner-title">${escapeHtml(t("missingWpTitle"))}</div>
            <div class="banner-desc">${escapeHtml(t("missingWpDesc"))}</div>
          </div>
        </div>
        ${missingWp
          .map(
            (m, idx) => `<div class="repair-item">
              <div class="row-between">
                <div><strong class="mono">${escapeHtml(m.space_id)}</strong> · <span>${escapeHtml(clientDisplayName(m.client))}</span> · <span class="mono small">${escapeHtml(m.config_rel_path)}</span></div>
                <button type="button" class="btn btn-secondary btn-xs" data-copy-repair="${idx}">${escapeHtml(t("copyRepairCmd"))}</button>
              </div>
              <pre>${escapeHtml(m.repair_command)}</pre>
              ${m.global_read_only_warning ? `<div class="small"><strong>!</strong> ${escapeHtml(m.global_read_only_warning)}</div>` : ""}
            </div>`
          )
          .join("")}
      </div>`
    : "";

  const spacesAiHtml = spaces
    .map((sp) => {
      const boundWs = workspaces.filter((w) => w.space_id === sp.space_id);
      const spReadOnly = d ? d.space_read_only[sp.space_id] : sp.read_only;
      const wsRows = boundWs
        .map((w) => {
          const acc = d ? d.workspace_people_access[w.workspace] || w.people_access : w.people_access;
          return `<div class="ws-access-row">
            <span class="mono small muted">${escapeHtml(w.workspace)}</span>
            <label class="row-wrap small">
              <span>${escapeHtml(t("settingsPeopleAccess"))}</span>
              <select class="select" data-ws-people-access="${escapeHtml(w.workspace)}">
                <option value="none" ${acc === "none" ? "selected" : ""}>${escapeHtml(t("accessNone"))}</option>
                <option value="read_only" ${acc === "read_only" ? "selected" : ""}>${escapeHtml(t("accessRO"))}</option>
                <option value="read_write" ${acc === "read_write" ? "selected" : ""}>${escapeHtml(t("accessRW"))}</option>
              </select>
            </label>
          </div>`;
        })
        .join("");
      return `<div class="setting-space-row">
        <div class="row-between">
          <div class="row-wrap">
            <strong class="mono">${escapeHtml(sp.space_id)}</strong>
            <span class="badge">${escapeHtml(sp.preset || "general")}</span>
            <span class="badge">${escapeHtml(sp.storage_mode === "in_repo" ? t("storageInRepo") : t("storageExternal"))}</span>
          </div>
          <label class="row-wrap small">
            <span>${escapeHtml(t("settingsSpaceAi"))}</span>
            <span class="switch">
              <input type="checkbox" data-space-ai="${escapeHtml(sp.space_id)}" ${spReadOnly ? "" : "checked"}>
              <span class="switch-slider"></span>
            </span>
          </label>
        </div>
        ${wsRows}
      </div>`;
    })
    .join("");

  const snippet = state.connectSnippet;
  const snippetHtml = !snippet
    ? `<div class="muted small">${escapeHtml(t("loading"))}</div>`
    : snippet.error
      ? `<div class="banner banner-danger"><div class="banner-desc">${escapeHtml(snippet.error)}</div></div>`
      : `<div class="connect-snippet-box">
          <div class="small"><strong>${escapeHtml(t("targetPathLabel"))}</strong>: <code class="mono">${escapeHtml(snippet.target_path_hint || "")}</code></div>
          ${(snippet.instructions || []).length ? `<ol class="connect-steps small muted">${snippet.instructions.map((step) => `<li>${escapeHtml(step)}</li>`).join("")}</ol>` : ""}
          ${(snippet.security_notes || []).map((n) => `<div class="banner banner-warn"><div class="banner-desc small">${escapeHtml(n)}</div></div>`).join("")}
          <div class="row-between">
            <span class="small"><strong>${escapeHtml(t("snippetLabel"))}</strong></span>
            <button type="button" id="btn-copy-snippet" class="btn btn-primary btn-xs">${escapeHtml(t("copySnippet"))}</button>
          </div>
          <pre id="connect-snippet-pre">${escapeHtml(snippet.snippet || "")}</pre>
        </div>`;

  const trashRows = state.trashItems.length
    ? `<div class="table-wrap"><table class="data-table">
        <thead><tr>
          <th>${escapeHtml(t("colFile"))}</th>
          <th>${escapeHtml(t("colKind"))}</th>
          <th>${escapeHtml(t("colTarget"))}</th>
          <th>${escapeHtml(t("colTime"))}</th>
          <th>${escapeHtml(t("colSize"))}</th>
          <th>${escapeHtml(t("colAction"))}</th>
        </tr></thead>
        <tbody>${state.trashItems
          .map(
            (it) => `<tr>
              <td class="mono small">${escapeHtml(it.filename)}</td>
              <td><span class="badge">${escapeHtml(it.entity_kind || "space")}</span></td>
              <td class="mono small">${escapeHtml(it.space_id ? `${it.space_id}/${it.rel_path || it.card_id || ""}` : it.rel_path || it.card_id || "")}</td>
              <td class="small muted">${escapeHtml(it.deleted_at || "-")}</td>
              <td class="small muted">${escapeHtml(formatBytes(it.size_bytes))}</td>
              <td><button type="button" class="btn btn-secondary btn-xs" data-restore-trash="${escapeHtml(it.filename)}">${escapeHtml(t("restoreBtn"))}</button></td>
            </tr>`
          )
          .join("")}</tbody>
      </table></div>`
    : `<div class="muted small">${escapeHtml(t("trashEmpty"))}</div>`;

  const backupRows = state.backupItems.length
    ? `<div class="table-wrap"><table class="data-table">
        <thead><tr>
          <th>${escapeHtml(t("colFile"))}</th>
          <th>${escapeHtml(t("colTime"))}</th>
          <th>${escapeHtml(t("colSize"))}</th>
          <th>${escapeHtml(t("colAction"))}</th>
        </tr></thead>
        <tbody>${state.backupItems
          .map(
            (it, idx) => `<tr>
              <td class="mono small">${escapeHtml(it.filename)}</td>
              <td class="small muted">${escapeHtml(it.mtime || "-")}</td>
              <td class="small muted">${escapeHtml(formatBytes(it.size_bytes))}</td>
              <td><button type="button" class="btn btn-secondary btn-xs" data-restore-backup="${idx}">${escapeHtml(t("restoreBtn"))}</button></td>
            </tr>`
          )
          .join("")}</tbody>
      </table></div>`
    : `<div class="muted small">${escapeHtml(t("backupsEmpty"))}</div>`;

  const isConfigInvalid = Boolean(s.initialized && s.config_valid === false);
  const globalChecked = d ? !d.global_read_only : !s.global_read_only;
  const peopleChecked = d ? !d.people_read_only : !s.people_read_only;
  const digestChecked = d ? !d.digest_read_only : !s.digest_read_only;
  const profileChecked = d ? !d.profile_read_only : !s.profile_read_only;
  const dirty = isSettingsDraftDirty();

  root.innerHTML = `<div class="stack-lg">
    <section class="panel stack-md">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">${escapeHtml(t("settingsAiTitle"))}</h2>
          <p class="panel-subtitle">${escapeHtml(t("settingsAiSubtitle"))}</p>
        </div>
        ${s.initialized && !isConfigInvalid ? `<div class="row-wrap">
          <span id="settings-dirty-pill" class="dirty-pill" ${dirty ? "" : "hidden"}><span class="status-dot status-dot-warn"></span>${escapeHtml(t("unsavedChanges"))}</span>
          <button type="button" id="btn-save-settings" class="btn btn-primary btn-sm">${escapeHtml(t("settingsSaveBtn"))}</button>
        </div>` : ""}
      </div>

      ${
        isConfigInvalid
          ? `<div class="banner banner-danger">
              <div class="banner-content">
                <div class="banner-title">${escapeHtml(t("configInvalid"))}</div>
                <div class="banner-desc">
                  <div class="mono small">${escapeHtml(s.config_error || "")}</div>
                  <div>${escapeHtml(t("configInvalidRestoreHint"))}</div>
                </div>
              </div>
            </div>`
          : s.initialized
            ? `<div class="hairline-list">
                ${renderSwitchRow("set-global-ai", t("settingsGlobalAi"), t("settingsGlobalAiDesc"), globalChecked)}
                ${renderSwitchRow("set-people-ai", t("settingsPeopleAi"), t("settingsPeopleAiDesc"), peopleChecked)}
                ${renderSwitchRow("set-digest-ai", t("settingsDigestAi"), t("settingsDigestAiDesc"), digestChecked)}
                ${renderSwitchRow("set-profile-ai", t("settingsProfileAi"), t("settingsProfileAiDesc"), profileChecked)}
              </div>
              ${missingWpHtml}
              <div class="detail-section-divider">
                <div class="detail-section-label">${escapeHtml(t("settingsSpacesTitle"))}</div>
                <div class="hairline-list">${spacesAiHtml || `<div class="muted small">${escapeHtml(t("noSpacesHint"))}</div>`}</div>
              </div>`
            : `<div class="banner banner-accent">
                <div class="banner-content"><div class="banner-desc">${escapeHtml(t("noConfigSettingsHint"))}</div></div>
                <button type="button" id="btn-init-office-set" class="btn btn-primary btn-sm">${escapeHtml(t("onboardBtn"))}</button>
              </div>`
      }
    </section>

    <section class="panel stack-md">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">${escapeHtml(t("connectTitle"))}</h2>
          <p class="panel-subtitle">${escapeHtml(t("connectSubtitle"))}</p>
        </div>
        <div class="row-wrap">
          <button type="button" id="btn-connect-init-office" class="btn btn-secondary btn-sm">${escapeHtml(t("onboardBtn"))}</button>
          <button type="button" id="btn-create-shortcut" class="btn btn-secondary btn-sm">${escapeHtml(t("shortcutBtn"))}</button>
        </div>
      </div>

      <div class="connect-toolbar">
        <div class="tab-bar">
          ${tier1
            .map(
              (c) =>
                `<button type="button" class="tab-btn ${state.connectClient === c ? "is-active" : ""}" data-connect-client="${escapeHtml(c)}">${escapeHtml(clientDisplayName(c))}</button>`
            )
            .join("")}
        </div>
        <div class="tab-bar">
          <button type="button" class="tab-btn ${state.connectMode === "office_rw" ? "is-active" : ""}" data-connect-mode="office_rw">${escapeHtml(t("modeOfficeRW"))}</button>
          <button type="button" class="tab-btn ${state.connectMode === "hub_ro" ? "is-active" : ""}" data-connect-mode="hub_ro">${escapeHtml(t("modeHubRO"))}</button>
        </div>
      </div>

      ${
        state.connectMode === "office_rw" && spaces.length > 1
          ? `<div class="field"><label for="connect-space-sel">${escapeHtml(t("restoreSpaceId"))}</label><select id="connect-space-sel" class="select select-compact">${spaces.map((sp) => `<option value="${escapeHtml(sp.space_id)}" ${sp.space_id === state.connectSpaceId ? "selected" : ""}>${escapeHtml(sp.space_id)}</option>`).join("")}</select></div>`
          : ""
      }

      ${snippetHtml}

      <details class="foldout">
        <summary>${escapeHtml(t("connectLegacySummary"))}</summary>
        <div class="foldout-body">
          <div class="row-wrap">
            ${legacyClients
              .map(
                (c) =>
                  `<button type="button" class="btn ${state.connectClient === c ? "btn-primary" : "btn-secondary"} btn-xs" data-connect-client="${escapeHtml(c)}">${escapeHtml(clientDisplayName(c))}</button>`
              )
              .join("")}
          </div>
        </div>
      </details>
    </section>

    <section class="panel stack-sm">
      <div class="row-between">
        <h2 class="panel-title">${escapeHtml(t("trashTitle"))}</h2>
        <span class="badge tabular">${state.trashItems.length}</span>
      </div>
      ${trashRows}
    </section>

    <section class="panel stack-sm">
      <div class="row-between">
        <h2 class="panel-title">${escapeHtml(t("backupsTitle"))}</h2>
        <span class="badge tabular">${state.backupItems.length}</span>
      </div>
      ${backupRows}
    </section>
  </div>`;

  root.querySelector("#btn-init-office-set")?.addEventListener("click", handleInitOfficeDefault);
  root.querySelector("#btn-connect-init-office")?.addEventListener("click", handleInitOfficeDefault);

  const syncSettingsDraft = () => {
    if (!state.settingsDraft) return;
    state.settingsDraft.global_read_only = !root.querySelector("#set-global-ai")?.checked;
    state.settingsDraft.people_read_only = !root.querySelector("#set-people-ai")?.checked;
    state.settingsDraft.digest_read_only = !root.querySelector("#set-digest-ai")?.checked;
    state.settingsDraft.profile_read_only = !root.querySelector("#set-profile-ai")?.checked;
    root.querySelectorAll("[data-space-ai]").forEach((el) => {
      const sid = el.getAttribute("data-space-ai");
      if (sid) state.settingsDraft.space_read_only[sid] = !el.checked;
    });
    root.querySelectorAll("[data-ws-people-access]").forEach((el) => {
      const ws = el.getAttribute("data-ws-people-access");
      if (ws) state.settingsDraft.workspace_people_access[ws] = el.value;
    });
    updateSettingsDirtyIndicator(root);
  };

  root.querySelectorAll("#set-global-ai, #set-people-ai, #set-digest-ai, #set-profile-ai, [data-space-ai], [data-ws-people-access]").forEach((el) => {
    el.addEventListener("change", syncSettingsDraft);
  });

  root.querySelector("#btn-save-settings")?.addEventListener("click", async (e) => {
    syncSettingsDraft();
    const saveBtn = e.currentTarget;
    const spaceReadOnly = {};
    root.querySelectorAll("[data-space-ai]").forEach((el) => {
      const sid = el.getAttribute("data-space-ai");
      if (sid) spaceReadOnly[sid] = !el.checked;
    });
    const workspacePeopleAccess = {};
    root.querySelectorAll("[data-ws-people-access]").forEach((el) => {
      const ws = el.getAttribute("data-ws-people-access");
      if (ws) workspacePeopleAccess[ws] = el.value;
    });
    const payload = {
      global_read_only: !root.querySelector("#set-global-ai")?.checked,
      people_read_only: !root.querySelector("#set-people-ai")?.checked,
      digest_read_only: !root.querySelector("#set-digest-ai")?.checked,
      profile_read_only: !root.querySelector("#set-profile-ai")?.checked,
    };
    if (Object.keys(spaceReadOnly).length) payload.space_read_only = spaceReadOnly;
    if (Object.keys(workspacePeopleAccess).length) {
      payload.workspace_people_access = workspacePeopleAccess;
    }
    if (saveBtn) {
      saveBtn.disabled = true;
      saveBtn.textContent = t("saving");
    }
    try {
      const res = await apiRequest("/api/settings", { method: "PUT", body: payload });
      showToast(`${t("settingsSaved")}: ${res.backup_file || ""}`, "ok");
      await refreshCurrentView();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      if (saveBtn && saveBtn.isConnected) {
        saveBtn.disabled = false;
        saveBtn.textContent = t("settingsSaveBtn");
      }
    }
  });

  root.querySelectorAll("[data-copy-repair]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.getAttribute("data-copy-repair"));
      const item = missingWp[idx];
      if (item?.repair_command) copyText(item.repair_command, btn);
    });
  });

  root.querySelectorAll("[data-connect-client]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      syncSettingsDraft();
      state.connectClient = btn.getAttribute("data-connect-client") || "workbuddy";
      await loadConnectSnippet();
      renderSettingsView(root);
    });
  });
  root.querySelectorAll("[data-connect-mode]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      syncSettingsDraft();
      state.connectMode = btn.getAttribute("data-connect-mode") || "office_rw";
      await loadConnectSnippet();
      renderSettingsView(root);
    });
  });
  root.querySelector("#connect-space-sel")?.addEventListener("change", async (e) => {
    syncSettingsDraft();
    state.connectSpaceId = e.target.value;
    await loadConnectSnippet();
    renderSettingsView(root);
  });
  root.querySelector("#btn-copy-snippet")?.addEventListener("click", (e) => {
    if (state.connectSnippet?.snippet) copyText(state.connectSnippet.snippet, e.currentTarget);
  });
  root.querySelector("#btn-create-shortcut")?.addEventListener("click", async () => {
    try {
      const res = await apiRequest("/api/setup/shortcut", { method: "POST", body: {} });
      const msg = res.status === "updated" ? t("shortcutUpdated") : t("shortcutCreated");
      showToast(`${msg}: ${res.path || ""}`, "ok");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  root.querySelectorAll("[data-restore-trash]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const fn = btn.getAttribute("data-restore-trash");
      if (fn) restoreTrashItem(fn, false, root);
    });
  });
  root.querySelectorAll("[data-restore-backup]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.getAttribute("data-restore-backup"));
      const item = state.backupItems[idx];
      if (item) openRestoreBackupModal(item, root);
    });
  });
}

function renderCurrentView() {
  const root = document.getElementById("view-root");
  if (!root) return;
  if (state.view === "dashboard") renderDashboardView(root);
  else if (state.view === "memories") renderMemoriesView(root);
  else if (state.view === "people") renderPeopleView(root);
  else if (state.view === "digest") renderDigestView(root);
  else if (state.view === "settings") renderSettingsView(root);
}

// ---------------------------------------------------------------------------
// App Initialization & Global Keyboard Shortcuts
// ---------------------------------------------------------------------------

function initApp() {
  try {
    const savedLang = localStorage.getItem(LANG_STORAGE_KEY);
    if (savedLang === "zh" || savedLang === "en") state.lang = savedLang;
    const savedTheme = localStorage.getItem(THEME_STORAGE_KEY);
    if (savedTheme === "auto" || savedTheme === "light" || savedTheme === "dark") {
      state.theme = savedTheme;
    }
  } catch {
    // ignore storage errors
  }

  state.token = bootstrapToken();
  state.tabId = getOrCreateTabId();
  applyChromeTranslations();

  if (!state.token) {
    showAuthGate();
    return;
  }

  const shell = document.getElementById("app-shell");
  if (shell) shell.hidden = false;

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-view");
      if (target) switchView(target);
    });
  });

  document.getElementById("btn-cmd-palette")?.addEventListener("click", () => {
    if (state.cmdOpen) closeCommandPalette();
    else openCommandPalette();
  });
  document.getElementById("cmd-palette-root")?.addEventListener("click", (e) => {
    if (e.target && e.target.id === "cmd-palette-root") closeCommandPalette();
  });
  document.getElementById("cmd-palette-input")?.addEventListener("input", (e) => {
    state.cmdQuery = e.target.value;
    state.cmdIndex = 0;
    renderCommandPaletteList();
  });

  document.getElementById("btn-refresh")?.addEventListener("click", () => refreshCurrentView());
  document.getElementById("btn-theme")?.addEventListener("click", () => {
    const next = state.theme === "auto" ? "light" : state.theme === "light" ? "dark" : "auto";
    applyTheme(next);
  });
  document.getElementById("btn-lang")?.addEventListener("click", async () => {
    state.lang = state.lang === "zh" ? "en" : "zh";
    try {
      localStorage.setItem(LANG_STORAGE_KEY, state.lang);
    } catch {
      // ignore
    }
    applyChromeTranslations();
    if (state.view === "settings") await loadConnectSnippet();
    renderCurrentView();
  });
  document.getElementById("btn-shutdown")?.addEventListener("click", async () => {
    try {
      await apiRequest("/api/shutdown", { method: "POST", body: {} });
      showShutdownOverlay();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  document.getElementById("modal-close-btn")?.addEventListener("click", closeModal);
  document.getElementById("modal-root")?.addEventListener("click", (e) => {
    if (e.target && e.target.id === "modal-root") closeModal();
  });

  document.addEventListener("keydown", async (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (state.cmdOpen) closeCommandPalette();
      else await openCommandPalette();
      return;
    }

    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
      const activeForm =
        document.getElementById("card-editor-form") ||
        document.getElementById("person-editor-form") ||
        document.getElementById("digest-editor-form");
      if (activeForm) {
        e.preventDefault();
        if (typeof activeForm.requestSubmit === "function") {
          activeForm.requestSubmit();
        } else {
          activeForm.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
        }
        return;
      }
    }

    if (state.cmdOpen) {
      if (e.key === "Tab") {
        trapFocusInContainer(document.querySelector("#cmd-palette-root .cmd-dialog"), e);
        return;
      }
      if (e.key === "Escape") {
        e.preventDefault();
        closeCommandPalette();
        return;
      }
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (state.cmdItems.length) {
          state.cmdIndex = (state.cmdIndex + 1) % state.cmdItems.length;
          renderCommandPaletteList();
        }
        return;
      }
      if (e.key === "ArrowUp") {
        e.preventDefault();
        if (state.cmdItems.length) {
          state.cmdIndex = (state.cmdIndex - 1 + state.cmdItems.length) % state.cmdItems.length;
          renderCommandPaletteList();
        }
        return;
      }
      if (e.key === "Enter") {
        const item = state.cmdItems[state.cmdIndex];
        if (item && typeof item.run === "function") {
          e.preventDefault();
          closeCommandPalette({ restore: false });
          await item.run();
        }
        return;
      }
    }

    const modalBackdrop = document.getElementById("modal-root");
    const modalOpen = Boolean(modalBackdrop && !modalBackdrop.hidden);
    if (modalOpen) {
      if (e.key === "Tab") {
        trapFocusInContainer(modalBackdrop.querySelector(".modal-dialog"), e);
        return;
      }
      if (e.key === "Escape") {
        e.preventDefault();
        closeModal();
        return;
      }
      return;
    }

    const tag = (e.target && e.target.tagName ? e.target.tagName.toLowerCase() : "");
    const inEditable =
      tag === "input" ||
      tag === "textarea" ||
      tag === "select" ||
      Boolean(e.target && e.target.isContentEditable);

    if (!inEditable && !e.metaKey && !e.ctrlKey && !e.altKey) {
      if (e.key === "/") {
        const searchId =
          state.view === "memories"
            ? "mem-search-input"
            : state.view === "people"
              ? "ppl-search-input"
              : state.view === "digest"
                ? "dg-search-input"
                : "";
        const searchEl = searchId ? document.getElementById(searchId) : null;
        if (searchEl) {
          e.preventDefault();
          searchEl.focus();
          searchEl.select?.();
          return;
        }
        e.preventDefault();
        await openCommandPalette();
        return;
      }

      const inListPane = Boolean(e.target && e.target.closest && e.target.closest(".list-pane"));
      const stepDelta =
        e.key === "j" || (inListPane && e.key === "ArrowDown")
          ? 1
          : e.key === "k" || (inListPane && e.key === "ArrowUp")
            ? -1
            : 0;
      if (stepDelta !== 0) {
        const selector =
          state.view === "memories" && !state.memEditing
            ? "[data-select-card]"
            : state.view === "people" && !state.peopleEditing
              ? "[data-select-person]"
              : state.view === "digest" && !state.digestEditing
                ? "[data-select-digest]"
                : "";
        if (selector) {
          const items = Array.from(document.querySelectorAll(selector));
          if (items.length) {
            e.preventDefault();
            const curIdx = items.findIndex((el) => el.classList.contains("is-selected"));
            const nextIdx =
              curIdx < 0
                ? 0
                : Math.max(0, Math.min(items.length - 1, curIdx + stepDelta));
            if (nextIdx !== curIdx || curIdx < 0) {
              items[nextIdx].click();
              items[nextIdx].scrollIntoView?.({ block: "nearest" });
            }
          }
          return;
        }
      }
    }

    if (e.key === "Escape") {
      closeModal();
    }
  });

  window.addEventListener("pagehide", sendTabClose);
  sendHeartbeat();
  state.heartbeatTimer = setInterval(sendHeartbeat, HEARTBEAT_INTERVAL_MS);

  refreshCurrentView();
}

if (typeof document !== "undefined") {
  initApp();
}
