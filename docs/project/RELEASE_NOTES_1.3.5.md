# WinProLadder MCP v1.3.5

- Release date: 2026-12-29 (UTC)
- Tag: [`v1.3.5`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.5)
- Code commit: [`9159acb`](https://github.com/Syrup2718/winproladder-mcp/commit/9159acb34040e1652d0be09affe31e708f7d4a40)
- Compare: [v1.3.4 → v1.3.5](https://github.com/Syrup2718/winproladder-mcp/compare/v1.3.4...v1.3.5)

## 繁體中文

本版可用相符的原生 LDR 安全地局部改寫既有 PDW，並新增依暫存器條件呼叫的副程式。

### 變更內容

#### 新增 / Added

- **PDW 局部改寫**：`patch_pdw_section` 用相符的原生 LDR 核對邊界，在原位替換已解碼的主程式網路，並可附加具名副程式，配置與核對新 CALL 的目標。原有區段位址和呼叫目標會保留。
- **原生 PID 回讀**：支援取樣的運轉條件複合網路，回讀 PID 的模式、參數區、工作區及接續的輸出 MOV。
- **條件式 CALL**：`patch_pdw_section` 支援在主程式以單一暫存器等值比較啟用新副程式。回讀檢查會核對條件、CALL 槽位與標籤位址，並驗證原有呼叫目標保留。合成測試涵蓋等值呼叫與巢狀回讀。
- **原生 MOV 與線圈回讀**：支援已驗證的單一等值比較接 MOV 和相連普通線圈，可在局部改寫時原樣重編碼。

#### 變更 / Changed

- **短參數傳送**：新局部改寫採 MOV 加一般 CALL 傳遞一至兩字，BT_M 用於三字以上。

### 升級與相容性

- **必要操作**：Git 安裝執行更新腳本，ZIP 安裝解壓到新資料夾後沿用原工作區重跑安裝。重連 MCP，呼叫 `get_capabilities` 確認 `1.3.5`。詳見[更新說明](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.5/docs/installation.md#更新與移除)。
- **破壞性變更**：相較於 1.3.4 無遷移步驟。
- **依賴**：無新增執行期依賴。

### 已知限制

- **PDW 局部改寫**：僅改寫相符原生 LDR 已核對的連續主程式網路。新內容須放得進原範圍。條件式 CALL 僅支援直接暫存器與常數的單一等值比較，目標為同次附加的副程式。
- **驗證邊界**：條件式 CALL 已做離線編碼、槽位與標籤回讀檢查，尚無 MCP 掃描模擬。發布驗收只模擬現有支援的案例。WinProLadder 匯入、GUI 另存回讀、GUI 編譯和實體 PLC 均未驗證。

### 驗證結果

- **跨平台 CI**：[Windows、Linux、macOS 均通過](https://github.com/Syrup2718/winproladder-mcp/actions/runs/52466647040)。驗證的程式提交為 [`9159acb`](https://github.com/Syrup2718/winproladder-mcp/commit/9159acb34040e1652d0be09affe31e708f7d4a40)，到正式標籤之間只有發布文件和 README 徽章變更。
- **公開發布閘門**：win32 離線驗證通過。1,621 項通過、13 項跳過。覆蓋率 90.52%。共 30 個 MCP 工具。
- **發布驗收**：17 個案例通過。5 項拒絕檢查通過。

## English

This release adds bounded edits to existing PDW projects using matching native LDR exports and lets register comparisons select appended subroutines.

### Changes

#### Added

- **Local PDW edits**: `patch_pdw_section` verifies matching native LDR boundaries, replaces decoded main networks within their existing span, and can append named routines with checked CALL targets. Existing section addresses and CALL targets are preserved.
- **Native PID inspection**: Decode the sampled running-rail network with its PID mode, register blocks, and connected output MOV.
- **Conditional CALL**: `patch_pdw_section` can gate a newly appended routine with one direct register equality in the main program. Read-back checks the condition, CALL slot and label address, and verifies preservation of original call targets. Synthetic tests cover linked equality calls and nested read-back.
- **Native MOV and coil inspection**: Decode and re-encode the verified single-equality network with a connected MOV and normal coil.

#### Changed

- **Short parameter transfers**: In local edits, use MOV plus direct CALL for one or two words and BT_M for three or more.

### Upgrade and compatibility

- **Required action**: For Git installs, run the update script. For ZIP installs, extract into a new folder and reinstall with the existing workspace. Reconnect MCP and call `get_capabilities` to confirm `1.3.5`. See the [update instructions](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.5/docs/installation.en.md#updating-and-removing).
- **Breaking changes**: None relative to 1.3.4.
- **Dependencies**: No new runtime dependencies.

### Known limitations

- **Local PDW edits**: Only consecutive main networks verified by a matching native LDR can be replaced, and the replacement must fit the original span. Conditional CALL supports one direct register-to-constant equality and targets a routine appended by the same edit.
- **Verification scope**: Conditional CALL has offline encoding and slot/label read-back checks. It is outside the MCP scan model, which covers the existing supported acceptance cases. WinProLadder import, GUI save/read-back, GUI compilation, and physical PLC behavior are unverified.

### Validation

- **Cross-platform CI**: [Windows, Linux, and macOS all passed](https://github.com/Syrup2718/winproladder-mcp/actions/runs/52466647040) on [`9159acb`](https://github.com/Syrup2718/winproladder-mcp/commit/9159acb34040e1652d0be09affe31e708f7d4a40). Only release documentation and README badges changed between this commit and the release tag.
- **Public release gate**: Offline validation passed (win32) with 1,621 passed, 13 skipped, 90.52% coverage and 30 MCP tools.
- **Release acceptance**: 17 cases and 5 rejection checks passed.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.5.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.5.tar.gz)
- 本版提供原始碼封存。 / Source archives only.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.5/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.5/docs/README.md)
- [PDW 局部改寫與條件式呼叫 / PDW inspection and conditional CALL](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.5/docs/pdw-format.md#populated-project-inspection)
