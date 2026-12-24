# WinProLadder MCP v1.1.0

- Release date: 2026-11-05 (UTC)
- Tag: [`v1.1.0`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.1.0)
- Commit: [`d72b0b1`](https://github.com/Syrup2718/winproladder-mcp/commit/d72b0b16ee6b2d21a9280012d018d3fd18802869)
- Compare: [v1.0.0 → v1.1.0](https://github.com/Syrup2718/winproladder-mcp/compare/v1.0.0...v1.1.0)

## 繁體中文

本版加入實驗性 PDW 範本工作流程，MCP 工具由 22 個增至 26 個。

### 變更內容

#### 新增 / Added

- **PDW 工具**：新增 `.pdw` 檢查、本機範本產生與二進位下載。
- **完整專案產生**：共用 Ladder 編譯器支援可變長度程式，適用 FBs-20MC／40MC／60MC 本機範本。
- **分區與註解**：支援具名主程式分區、分區／網路註解，以及 CP950／Big5 元件註解與說明。
- **擴充模組**：可保留、選用、排序及重複使用範本已有的模組紀錄，未知參數保持原樣。
- **產檔驗證**：寫檔前檢查來源、lowered program 與解碼後輸出，保留 I/O、工作區政策及選用 acceptance 檢查。
- **英文文件**：新增英文首頁、功能總覽、使用文件與中英共用 FUNC 支援表。

### 升級與相容性

- **必要操作**：更新至本版來源並同步鎖定依賴，重新連接 MCP client。歷史版本不包含後續版本才新增的功能。
- **PDW 輸入**：須提供相容本機範本；不隨專案散布私人範本或遮罩。既有 LDR 與獨立註解 TXT 工作流程保留。

### 已知限制

- **離線範圍**：本工具不連線、下載或控制 PLC；離線檢查不能代替 GUI 匯入、GUI 編譯及實體 PLC 驗證。
- **實驗功能**：24MC／32MC 樣本當時尚未整合；FUNC199 僅不透明辨識。流程控制生成、未知模組初始化與硬體相容性驗證尚未提供。
- **GUI 證據**：僅有特定產物的使用者 GUI 開啟回報，不能推及所有新產物；未建立普遍的另存回讀、GUI 編譯或 PLC 驗證。

### 驗證結果

- **跨平台 CI**：原發布文字未附可核對的跨平台 CI run，本次僅整理歷史文字，不補列通過結果。
- **歷史檢查**：原發布記錄為 **1569 項測試**、lint 與型別檢查通過；未列 coverage 或完整公開發布閘門結果。
- **發布驗收**：原發布文字未列 manifest 狀態或發布驗收案例數；本次未重新執行舊版。

## English

This release adds an experimental template-based PDW workflow, increasing MCP tools from 22 to 26.

### Changes

#### Added

- **PDW tools**: Added `.pdw` inspection, local-template generation and binary download.
- **Project generation**: The shared Ladder compiler supports variable-length programs using local FBs-20MC/40MC/60MC templates.
- **Sections and comments**: Named main-program sections, section/network comments, and CP950/Big5 component comments and descriptions.
- **Expansion modules**: Preserve, select, order and reuse existing template module records while leaving unknown parameters opaque.
- **Generation validation**: Check source, lowered programs and decoded output before writing, with I/O, workspace-policy and optional acceptance checks.
- **English documentation**: Added English home, feature and usage guides, plus a shared bilingual FUNC support table.

### Upgrade and compatibility

- **Required action**: Update to this version’s source and synchronize locked dependencies, then reconnect the MCP client. Later features are not included in historical versions.
- **PDW input**: Supply a compatible local template; private templates and masks are not distributed. Existing LDR and standalone comment-TXT workflows remain available.

### Known limitations

- **Offline scope**: The tool does not connect to, download to or control a PLC. Offline checks do not replace GUI import, GUI compilation or physical PLC verification.
- **Experimental support**: 24MC/32MC samples were not yet integrated; FUNC199 was opaque inspection only. Control-flow generation, unknown-module initialization and hardware compatibility checks were not provided.
- **GUI evidence**: User-reported opening applies to specific artifacts, not all outputs; general save/read-back, GUI compilation and PLC verification were not established.

### Validation

- **Cross-platform CI**: The original notes did not link a verifiable cross-platform run; this editorial update does not add a success claim.
- **Historical checks**: The original release records **1569 tests**, lint and type checks as passed; coverage and a complete public release-gate result were not listed.
- **Release acceptance**: The original notes did not list manifest status or a release-scenario count; historical code was not rerun for this edit.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.1.0.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.1.0.tar.gz)
- 本版僅有 GitHub 原始碼封存，沒有附加安裝包。 / GitHub source archives only; no attached installers.
- 本版 tag 未保留文件頁，歷史功能依本頁紀錄；不提供指向不存在頁面的連結。 / This tag does not retain documentation pages; this release page records historical behavior.
