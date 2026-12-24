# WinProLadder MCP v1.3.2

- Release date: 2026-12-23 (UTC)
- Tag: [`v1.3.2`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.2)
- Commit: [`27140dd`](https://github.com/Syrup2718/winproladder-mcp/commit/27140dd4ed1cd539d5faea935b2b8d1d7ba6d780)
- Compare: [v1.3.1 → v1.3.2](https://github.com/Syrup2718/winproladder-mcp/compare/v1.3.1...v1.3.2)

## 繁體中文

本版新增 SPF 監視頁、單／多表 TAB 暫存器表，以及既有 PDW 暫存器表編輯，MCP 工具由 25 個增至 **29 個**。

### 變更內容

#### 新增 / Added

- **SPF 監視頁**：新增 `generate_status_page`、`inspect_status_page`，可直接產生及檢查單頁 `.spf`，支援 CP950 頁名、裝置地址、座標與六種顯示格式。
- **TAB 暫存器表**：新增 `generate_register_table`、`inspect_register_table`，無須 PDW 範本即可產生及檢查 `.tab`；同一檔案支援 1～100 張不同名稱的表。
- **TAB 資料配置**：支援動態／固定配置、非負 16／32-bit 值與 CP950 多行註解。固定配置必須等於 word 長度，例如 16/32/16-bit 三筆資料占 4 words。
- **PDW 既有表格編輯**：`rewrite_pdw_metadata` 可用 `template_name+values` 保留型態／註解改值，或用 `items` 明確指定值、位寬與註解；可明確傳入 `allocation_size` 修正配置。保留程式、兩塊記憶體與無關記錄。

#### 變更 / Changed

- **MCP 描述**：移除多餘縮排與重複 schema titles，保留欄位說明、約束、大小限制與驗證閘門。
- **文件與預覽**：同步三語首頁及中英文使用／格式／驗證文件，影片預覽改用高解析 16:9 縮圖。
- **TDQS 更新**：main push 可重新評分並回寫報告徽章；維護者須設定 `TDQS_API_KEY` 及 bot 回寫權限。

### 升級與相容性

- **必要操作**：依原安裝方式更新來源環境，重新連接 MCP client，確認列出 **29 個工具**。從原始碼更新時執行 `uv sync --locked`。
- **破壞性變更**：既有單表物件呼叫仍可使用；本版未移除既有 MCP 工具。使用固定配置時須填入 word 長度，不能以資料筆數替代。
- **依賴**：無新增執行期依賴；維持 131 個 Common FUN evidence keys，此數字不代表 131 個完整 FUN 或所有變體皆已支援。

### 已知限制

- **SPF／TAB**：限已觀察到的 FBs-20MC resource header；SPF 每檔一頁。TAB 限 R0～3839，16-bit 值為 0～32767、32-bit 值為 0～2147483647；不支援負數、浮點及其他 bank／CPU。
- **PDW**：可編輯既有暫存器表；不支援從零新增 PDW 表格。需要獨立新表時可使用 `.tab`。
- **離線工具**：不連線 PLC。SPF 生成的 `0`／`OFF` 是儲存顯示快取，並非即時值；SPF／TAB 不執行 Ladder，MCP simulation 不適用。
- **GUI 證據**：使用者確認四份單表與四表合併 TAB 匯入／顯示正常；原生多表匯出的兩張生成表記錄逐 byte 一致。合併檔尚無另存匯出回讀，其他新產物及 SPF 仍需個別 GUI 驗證。
- **GUI 編譯／PLC**：本版未新增 GUI 編譯或實體 PLC 驗證；私人樣本、截圖及原始匯出不隨版本發布。

### 驗證結果

- **跨平台 CI**：Windows、Linux、macOS 全部通過；[CI run](https://github.com/Syrup2718/winproladder-mcp/actions/runs/51272482453) 驗證 `61bce46`，發布提交 `27140dd` 僅額外更新三語 README 的 TDQS 徽章。
- **公開發布閘門**：隔離公開工作樹 `27140dd` 通過格式、lint、strict mypy、**1479 項測試**、**90.41% coverage**、29 工具 stdio MCP self-check 及 workspace audit。
- **發布驗收**：manifest 為 `passed`，**17 個案例**全部通過；覆寫保護、失敗不產檔、未宣告 I/O 及不支援時間解析度的拒絕檢查均通過。

## English

This release adds SPF monitor pages, single/multi-table TAB files and existing PDW register-table edits, increasing MCP tools from 25 to **29**.

### Changes

#### Added

- **SPF monitor pages**: `generate_status_page` and `inspect_status_page` create and inspect one-page `.spf` files with CP950 names, device references, coordinates and six display formats.
- **TAB register tables**: `generate_register_table` and `inspect_register_table` create and inspect `.tab` files without a PDW template, supporting 1..100 uniquely named tables per file.
- **TAB allocation**: Dynamic/fixed allocation, nonnegative 16/32-bit values and multiline CP950 comments. Fixed size must equal word count; three 16/32/16-bit cells occupy four words.
- **Existing PDW tables**: `rewrite_pdw_metadata` accepts `template_name+values` to retain types/comments, or explicit `items` for values, widths and comments. Explicit `allocation_size` corrects fixed allocation while preserving the program, both memory blocks and unrelated records.

#### Changed

- **MCP descriptions**: Removed excess indentation and redundant schema titles while retaining descriptions, constraints, payload-size limits and validation gates.
- **Documentation and previews**: Updated multilingual home pages and bilingual usage/format/verification guides; video previews use high-resolution 16:9 thumbnails.
- **TDQS updates**: Main pushes can refresh reports and badges when maintainers configure `TDQS_API_KEY` and bot write permissions.

### Upgrade and compatibility

- **Required action**: Update using the existing installation method, reconnect the MCP client and confirm **29 tools**. Source installations should run `uv sync --locked` after updating.
- **Breaking changes**: Existing single-table object calls remain supported; no existing MCP tools were removed. Fixed allocation requires word count rather than item count.
- **Dependencies**: No new runtime dependencies. The 131 Common FUN evidence keys remain unchanged; they do not represent 131 complete FUN instructions or every variant.

### Known limitations

- **SPF/TAB**: Limited to the observed FBs-20MC resource header; one page per SPF. TAB supports R0..3839 and values 0..32767 (16-bit) or 0..2147483647 (32-bit), excluding negative/floating-point values and other banks/CPUs.
- **PDW**: Existing register tables can be edited; creating new PDW tables is unsupported. Use standalone `.tab` files for new independent tables.
- **Offline operation**: No PLC connection. SPF `0`/`OFF` is cached display text, not live data. SPF/TAB do not execute Ladder, so MCP simulation is not applicable.
- **GUI evidence**: The user confirmed import/display of four single-table TAB files and their combined file. Native multi-table export preserved two generated table records byte-for-byte. The combined file has no saved-back export comparison; SPF and other new artifacts require individual GUI checks.
- **GUI compilation/PLC**: No new GUI compilation or physical PLC verification. Private samples, screenshots and native exports are excluded from the release.

### Validation

- **Cross-platform CI**: Windows, Linux and macOS passed [CI run](https://github.com/Syrup2718/winproladder-mcp/actions/runs/51272482453) at `61bce46`; release commit `27140dd` only adds TDQS badge updates in three READMEs.
- **Public release gate**: Isolated public checkout `27140dd` passed formatting, lint, strict mypy, **1479 tests**, **90.41% coverage**, the 29-tool stdio MCP self-check and workspace audit.
- **Release acceptance**: Manifest status `passed`; all **17 scenarios** passed. Overwrite protection and rejection checks for failed acceptance, undeclared I/O and unsupported timing resolution also passed.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.2.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.2.tar.gz)
- 本版僅提供原始碼，未另附 wheel、sdist 或安裝程式。 / Source archives only; no separately built distributions or installers.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.2/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.2/docs/README.md)
- [TAB 格式 / TAB format](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.2/docs/tab-format.md) · [SPF 格式 / SPF format](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.2/docs/spf-format.md) · [PDW 格式 / PDW format](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.2/docs/pdw-format.md#tables-and-program-preserving-metadata-edits)
