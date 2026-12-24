# WinProLadder MCP v1.3.3

- Release date: 2026-12-24 (UTC)
- Tag: [`v1.3.3`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.3)
- Code commit: [`fa6e389`](https://github.com/Syrup2718/winproladder-mcp/commit/fa6e38995ecacd600be6771736633d87f7438069)
- Compare: [v1.3.2 → v1.3.3](https://github.com/Syrup2718/winproladder-mcp/compare/v1.3.2...v1.3.3)

## 繁體中文

本版加入一行更新、24MA 範本重編譯與帶符號暫存器表，並修正安裝設定及 PDW 檢查問題。

### 變更內容

#### 新增 / Added

- **一行更新**：Git 安裝可使用 `update.ps1`／`update.sh` 更新 main、同步鎖定依賴並執行 MCP 自檢，保留原本工作區、client 設定與產物；本機修改或版本分歧會停止更新。
- **帶符號暫存器表**：動態／固定配置支援 16-bit -32768～32767 與 32-bit -2147483648～2147483647，包含混合位寬與 CP950 註解；固定配置使用實際 word 長度。
- **FBs-24MA**：支援原生專案檢查、保留指令的 metadata 編輯及使用匹配範本重編譯，保留既有模組與設定。
- **6NTC 指南**：整理六通道 FUN34 MLC、雙校正表、負數溫度及 24MA 產檔流程。

#### 變更 / Changed

- **文件導覽**：精簡三語首頁，整理安裝／更新、功能、使用參考與格式文件；版本差異集中於 changelog，產物 hashes 與 GUI 證據集中於驗證紀錄。
- **驗證與發布**：擴充檔案邊界、安裝更新、帶符號表與行為測試；統一中英文發布格式，Release title 只保留版本號。

#### 修正 / Fixed

- **Codex 設定**：Python 或工作區路徑含 emoji 等非 BMP 字元時，產生合法 TOML Unicode escape，並保持舊版 Windows 終端可輸出的 ASCII 格式。
- **PDW 指令檢查**：Modbus 通訊埠註解只比對所屬指令，避免跨網路誤報；遞迴保護後完全解碼時，不再回報 0-byte 未知區段。
- **表格位寬**：超出宣告位寬的來源值保留原始內容並回報警告；修正時必須明確提供正確型態的 `items`，避免靜默截值。
- **能力與來源識別**：區分 24MA 範本與八種無範本機型，正確辨識 Git worktree 與 packed refs。

### 升級與相容性

- **必要操作**：先停止 MCP。舊 Git 安裝依[首次更新步驟](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.3/docs/installation.md#舊版首次更新)取得更新器；之後可直接執行 `update.ps1`／`update.sh`。ZIP 安裝請解壓至新資料夾，以原工作區重跑安裝腳本。完成後重連 client，確認 **29 個工具**。
- **破壞性變更**：無。保留既有單／多表與非負數呼叫方式。`signed=true` 專指固定全 16-bit 顯示模式；動態或混合位寬表使用預設 `false` 仍可包含負值。固定配置必須等於 word 長度。
- **依賴**：無新增執行期依賴；維持 **131 個 Common FUN evidence keys**，不代表所有 FUNC 變體均已支援。

### 已知限制

- **24MA／6NTC**：24MA 需要匹配的原生範本，沒有無範本初始化；模組參數以原樣保留，沒有任意逐欄編輯或自動 I/O 配置。
- **表格**：TAB 限已知 FBs-20MC framing 與 R0～3839，不支援浮點；PDW 只能編輯既有表格，建立新表請使用獨立 `.tab` 後自行匯入。
- **MLC 模擬**：尚無 MLC 掃描執行模型；`require_acceptance=true` 仍會強制檢查，要求無法支援的執行驗收時會拒絕產檔。
- **驗證邊界**：使用者確認特定 24MA LDR、含 6NTC 模組 PDW 與固定 9-word 混合負數 TAB 可用；確切 hashes 見[驗證紀錄](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.3/docs/verification.md)。這不涵蓋所有變體、另存回讀、GUI 編譯或實體 PLC 行為。本工具不連線 PLC。

### 驗證結果

- **跨平台 CI**：Windows、Linux、macOS 15 Intel 全部通過。[CI run](https://github.com/Syrup2718/winproladder-mcp/actions/runs/51540143170) 驗證 [`86a3c9b`](https://github.com/Syrup2718/winproladder-mcp/commit/86a3c9b848ad816daf0f2f128f1502b2cffb02bf)，tag 另包含發布文件與 TDQS 徽章更新。
- **公開發布閘門**：本版程式／版本提交在隔離公開工作區通過格式、lint、strict mypy、**1,627 項測試**、**91.42% coverage**、29 工具 stdio MCP 自檢及 workspace audit。
- **發布驗收**：manifest 為 `passed`，**17 個案例**全部通過；覆寫保護、驗收失敗不產檔、未宣告 I/O 與不支援時間解析度的拒絕檢查均通過。此結果屬離線模型與二進位交付驗證。

## English

This release adds one-command updates, FBs-24MA template recompilation and signed register tables, and fixes setup and PDW inspection defects.

### Changes

#### Added

- **One-command updates**: Git installations can use `update.ps1` / `update.sh` to fast-forward main, sync locked dependencies and self-check while preserving the workspace, client settings and artifacts. Local changes or divergent history stop the update.
- **Signed register tables**: Dynamic/fixed 16-bit -32768..32767 and 32-bit -2147483648..2147483647 values, including mixed widths and CP950 comments. Fixed allocation uses actual word count.
- **FBs-24MA**: Native-project inspection, program-preserving metadata edits and matching-template recompilation while retaining modules/settings.
- **6NTC guide**: Six-channel FUN34 MLC, two calibration tables, negative temperatures and the 24MA generation workflow.

#### Changed

- **Documentation**: Simplify all three READMEs and align installation, update, capability, usage and format guides. Version differences live in the changelog; artifact hashes and GUI evidence live in verification records.
- **Validation and releases**: Extend filesystem-boundary, setup/update, signed-table and behavioral tests; standardize bilingual release notes with version-only titles.

#### Fixed

- **Codex setup**: Python/workspace paths containing emoji or other non-BMP characters produce valid TOML Unicode escapes while retaining ASCII output for legacy Windows terminals.
- **PDW inspection**: Match Modbus port comments to their own instruction, avoiding cross-network warnings. Fully decoded recovery after recursion exhaustion no longer reports an empty unknown range.
- **Table widths**: Retain out-of-width source values with warnings; require explicitly corrected `items` instead of silently truncating values.
- **Capabilities and source identity**: Distinguish 24MA templates from eight directly initialized models and correctly identify Git worktrees and packed refs.

### Upgrade and compatibility

- **Required action**: Stop the MCP. Older Git installations should follow the [first-update procedure](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.3/docs/installation.en.md#first-update-from-an-older-version) to obtain the updater; subsequent updates use `update.ps1` / `update.sh`. For ZIP installations, extract into a new folder and reinstall with the original workspace. Reconnect and confirm **29 tools**.
- **Breaking changes**: None. Existing single/multi-table and nonnegative calls remain supported. `signed=true` selects fixed all-16-bit display mode; dynamic/mixed-width tables retain the default `false` even with negative values. Fixed allocation must equal word count.
- **Dependencies**: No new runtime dependencies. Retains **131 Common FUN evidence keys**, which do not represent every FUNC variant.

### Known limitations

- **24MA/6NTC**: FBs-24MA requires a matching native template; direct initialization is unavailable. Module parameters remain preserved rather than freely edited. No automatic I/O allocation.
- **Tables**: TAB uses the known FBs-20MC framing and R0..3839 bank without floating point. PDW supports existing-table edits; create new independent tables as `.tab` and import them separately.
- **MLC simulation**: No MLC scan execution model. Requested `require_acceptance=true` requirements remain enforced rather than bypassed.
- **Verification scope**: The user confirmed usability of exact 24MA LDR, module-preserving PDW and fixed nine-word mixed-negative TAB artifacts in the [verification record](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.3/docs/verification.en.md). This does not establish all variants, save/read-back, GUI compilation or physical PLC behavior. No PLC connection.

### Validation

- **Cross-platform CI**: Windows, Linux and macOS 15 Intel passed. The [CI run](https://github.com/Syrup2718/winproladder-mcp/actions/runs/51540143170) validated [`86a3c9b`](https://github.com/Syrup2718/winproladder-mcp/commit/86a3c9b848ad816daf0f2f128f1502b2cffb02bf). The tag also contains release documentation and TDQS badge updates.
- **Public release gate**: The code/version commit passed formatting, lint, strict mypy, **1,627 tests**, **91.42% coverage**, the 29-tool stdio MCP self-check and workspace audit in the isolated public checkout.
- **Release acceptance**: Manifest status `passed`; all **17 scenarios** passed, including overwrite protection and rejection checks for failed acceptance, undeclared I/O and unsupported timing resolution. These results establish offline-model and binary-delivery checks.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.3.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.3.tar.gz)
- 本版僅提供原始碼，未另附 wheel、sdist 或安裝程式。 / Source archives only; no separately built distributions or installers.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.3/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.3/docs/README.md)
- [6NTC 指南 / 6NTC guide](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.3/docs/6ntc.md) · [TAB](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.3/docs/tab-format.md)
