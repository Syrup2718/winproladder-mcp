# WinProLadder MCP v1.0.0

- Release date: 2026-10-21 (UTC)
- Tag: [`v1.0.0`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.0.0)
- Commit: [`ac874cf`](https://github.com/Syrup2718/winproladder-mcp/commit/ac874cff72dd476fe852e67e870ea9ba781908c2)
- Compare: 首次穩定版，無前版比較。 / First stable release; no previous release.

## 繁體中文

首次穩定版提供離線 LDR 檔案工作流程，共 22 個 MCP 工具。

### 變更內容

#### 新增 / Added

- **LDR 工作流程**：產生、解析、檢查、分析、修改、驗證及二進位下載 WinProLadder `.ldr`。
- **Ladder 產生**：支援高階控制配方、順序控制、自訂 Ladder IR 與原生指令。
- **產檔檢查**：檢查 schema、I/O 契約、資源跨度、工作區政策、writer 及解碼後輸出，提供 compact 能力查詢與 acceptance 報告。
- **元件註解**：產生 CP950／Big5 元件註解 `.txt`。
- **安裝與授權**：提供 Windows、macOS、Linux 安裝入口及鎖定依賴，採用 MIT License；公開範例與測試 fixture 分開。

### 升級與相容性

- **必要操作**：更新至本版來源並同步鎖定依賴，重新連接 MCP client。歷史版本不包含後續版本才新增的功能。
- **相容性**：首次穩定發布，沒有前一個穩定版的遷移步驟；本版為 22 個工具。

### 已知限制

- **離線範圍**：本工具不連線、下載或控制 PLC；離線檢查不能代替 GUI 匯入、GUI 編譯及實體 PLC 驗證。
- **GUI／PLC**：原紀錄未宣稱所有產物已完成 GUI 匯入、另存回讀、GUI 編譯或 PLC 驗證。

### 驗證結果

- **跨平台 CI**：原發布文字未附可核對的跨平台 CI run，本次僅整理歷史文字，不補列通過結果。
- **歷史檢查**：原發布記錄為 **1537 項測試**、Ruff、strict mypy、樣本完整性、CRC、解碼及 byte round-trip 通過；未列 coverage 或完整公開發布閘門結果。
- **發布驗收**：原發布文字未列 manifest 狀態或發布驗收案例數；本次未重新執行舊版。

## English

The first stable release provides an offline LDR file workflow with 22 MCP tools.

### Changes

#### Added

- **LDR workflow**: Generate, parse, inspect, analyze, modify, validate and download WinProLadder `.ldr` files.
- **Ladder generation**: High-level control recipes, sequences, custom Ladder IR and native instructions.
- **Generation checks**: Validate schemas, I/O contracts, resource spans, workspace policy, writers and decoded output, with compact capability queries and acceptance reports.
- **Component comments**: Generate CP950/Big5 component-comment `.txt` files.
- **Installation and license**: Windows, macOS and Linux installation entry points, locked dependencies and the MIT License; public examples are separated from test fixtures.

### Upgrade and compatibility

- **Required action**: Update to this version’s source and synchronize locked dependencies, then reconnect the MCP client. Later features are not included in historical versions.
- **Compatibility**: First stable release, with no earlier stable-version migration; 22 tools are exposed.

### Known limitations

- **Offline scope**: The tool does not connect to, download to or control a PLC. Offline checks do not replace GUI import, GUI compilation or physical PLC verification.
- **GUI/PLC**: The original record does not establish GUI import, save/read-back, compilation or PLC verification for every artifact.

### Validation

- **Cross-platform CI**: The original notes did not link a verifiable cross-platform run; this editorial update does not add a success claim.
- **Historical checks**: The original release records **1537 tests**, Ruff, strict mypy, sample integrity, CRC, decoding and byte round trips as passed; coverage and a complete public release-gate result were not listed.
- **Release acceptance**: The original notes did not list manifest status or a release-scenario count; historical code was not rerun for this edit.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.0.0.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.0.0.tar.gz)
- 本版僅有 GitHub 原始碼封存，沒有附加安裝包。 / GitHub source archives only; no attached installers.
- 本版 tag 未保留文件頁，歷史功能依本頁紀錄；不提供指向不存在頁面的連結。 / This tag does not retain documentation pages; this release page records historical behavior.
