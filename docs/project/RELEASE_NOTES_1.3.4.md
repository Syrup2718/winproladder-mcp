# WinProLadder MCP v1.3.4

- Release date: 2026-12-28 (UTC)
- Tag: [`v1.3.4`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.4)
- Code commit: [`29d2559`](https://github.com/Syrup2718/winproladder-mcp/commit/29d25595df9f0ac05785c6d23d728df2b6dbe414)
- Compare: [v1.3.3 → v1.3.4](https://github.com/Syrup2718/winproladder-mcp/compare/v1.3.3...v1.3.4)

## 繁體中文

本版擴充 FBs-20MC 原生 LDR 的讀取，以及以分區匯出核對 PDW 程式的能力。

### 變更內容

#### 新增 / Added

- **`inspect_pdw`**：新增選用參數 `section_exports`，以同工作區的相符 LDR 檔核對網路邊界，在未知網路後繼續辨識已支援的指令。
- **副程式呼叫檢查**：核對原生 RTC 週碼 CALL 與取樣的無條件標籤 `8` CALL，並分別回報呼叫目標是否驗證及標籤目錄是否支援生成。

#### 變更 / Changed

- **發布流程**：版號由單一來源管理，發布閘門在同一輪測試產生摘要，並可用中英文變更紀錄與驗收結果建立發布說明。

#### 修正 / Fixed

- **FBs-20MC 原生 LDR 匯出**：帶有長度前綴 CP950 網路註解的記錄現在可讀取，會驗證 CRC 並保留原始資料。此匯出變體維持唯讀。

### 升級與相容性

- **必要操作**：停止舊的 MCP server。Git 安裝使用 `update.ps1` 或 `update.sh`；ZIP 安裝解壓至新資料夾後，以原工作區重跑安裝。重連後呼叫 `get_capabilities` 確認版本是 `1.3.4`。詳見[更新說明](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.4/docs/installation.md#更新與移除)。
- **破壞性變更**：無。舊的 `inspect_pdw` 呼叫仍有效；新增的 `section_exports` 為選用參數。
- **依賴**：無新增執行期依賴。

### 已知限制

- **PDW 生成**：分區與 CALL 核對屬唯讀檢查。既有任意程式改寫、一般 CALL 生成及 FUNC199 仍超出支援範圍。
- **驗證邊界**：新增功能的合成測試涵蓋離線讀取、CRC 和程式位址核對。發布驗收另執行已支援的 MCP 離線模擬。WinProLadder 匯入、另存回讀、GUI 編譯與實體 PLC 未驗證。

### 驗證結果

- **跨平台 CI**：[Windows、macOS 與 Linux 全數通過](https://github.com/Syrup2718/winproladder-mcp/actions/runs/52249716330)，驗證提交為 [`3d516ee`](https://github.com/Syrup2718/winproladder-mcp/commit/3d516ee9f14813925142181629182b515d512024)。從該提交到發布標籤僅更新發布文件與 README 徽章。
- **公開發布閘門**：Windows 隔離公開 checkout 通過格式、lint、strict mypy、workspace audit 與 stdio 自檢。**1,618 項測試通過、13 項跳過，覆蓋率 91.22%，29 個 MCP 工具**。本機閘門驗證提交為 [`3d516ee`](https://github.com/Syrup2718/winproladder-mcp/commit/3d516ee9f14813925142181629182b515d512024)。程式提交為 `29d2559`，其後至發布標籤僅更新文件。
- **發布驗收**：本機 manifest 通過，**17 個案例、5 項拒絕檢查**與 **29 個工具**均已核對。

## English

This release extends native FBs-20MC LDR inspection and lets matching section exports verify PDW program boundaries.

### Changes

#### Added

- **`inspect_pdw`**: The optional `section_exports` parameter checks network boundaries against matching LDR files in the same workspace and identifies supported instructions after opaque networks.
- **Subprogram call inspection**: Verify native RTC weekday calls and the sampled unconditional call to label `8`. The report distinguishes verified call targets from generator support for the label directory.

#### Changed

- **Release workflow**: One source defines the version. The release gate summarizes a single test run, and release notes can reuse bilingual changelogs and recorded acceptance results.

#### Fixed

- **Native FBs-20MC LDR exports**: Records with length-prefixed CP950 network comments now read successfully, with CRC validation and byte preservation. This export variant remains read-only.

### Upgrade and compatibility

- **Required action**: Stop the old MCP server. Use `update.ps1` or `update.sh` for Git installs. For ZIP installs, extract to a new directory and reinstall with the existing workspace. Reconnect and use `get_capabilities` to confirm version `1.3.4`. See the [update instructions](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.4/docs/installation.en.md#updating-and-removing).
- **Breaking changes**: None. Existing `inspect_pdw` calls remain valid. The new `section_exports` parameter is optional.
- **Dependencies**: No new runtime dependencies.

### Known limitations

- **PDW generation**: Section and CALL matching are read-only checks. Arbitrary edits to existing programs, general CALL generation and FUNC199 remain unsupported.
- **Verification scope**: Synthetic tests of the new features cover offline reads, CRCs and program addresses. Release acceptance also runs supported MCP offline simulations. WinProLadder import, GUI save/read-back, GUI compilation and physical PLC behavior are unverified.

### Validation

- **Cross-platform CI**: [Windows, macOS, and Linux all passed](https://github.com/Syrup2718/winproladder-mcp/actions/runs/52249716330) on [`3d516ee`](https://github.com/Syrup2718/winproladder-mcp/commit/3d516ee9f14813925142181629182b515d512024). Only release documents and README badges changed between that commit and the release tag.
- **Public release gate**: The isolated Windows checkout passed formatting, lint, strict mypy, workspace audit and the stdio self-check. **1,618 tests passed, 13 skipped, 91.22% coverage, and 29 MCP tools**. The local gate verified [`3d516ee`](https://github.com/Syrup2718/winproladder-mcp/commit/3d516ee9f14813925142181629182b515d512024). The code commit is `29d2559`. Subsequent commits through the release tag update documentation only.
- **Release acceptance**: The local manifest passed with **17 cases**, **5 rejection checks** and **29 tools**.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.4.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.4.tar.gz)
- 本版僅提供原始碼。 / Source archives only.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.4/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.4/docs/README.md)
- [PDW 檢查 / PDW inspection](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.4/docs/pdw-format.md)
