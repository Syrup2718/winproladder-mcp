# WinProLadder MCP v1.2.2

- Release date: 2026-12-01 (UTC)
- Tag: [`v1.2.2`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.2.2)
- Commit: [`61100bc`](https://github.com/Syrup2718/winproladder-mcp/commit/61100bc3ca78429c3235b35d1b933513df8b850d)
- Compare: [v1.2.1 → v1.2.2](https://github.com/Syrup2718/winproladder-mcp/compare/v1.2.1...v1.2.2)

## 繁體中文

本版修正網路修改的安全檢查與離線模型，並改善原生 FUN 選用引導。

### 變更內容

#### 變更 / Changed

- **修改契約**：`modify_network` 必須提供完整 `io_contract`，`strict_writers` 預設改為 `true`；未知網路保留時拒絕寫檔。
- **原生 FUN 引導**：指南與查詢提供需求對照，優先檢查 LCNV、INC／DEC；相接的偏移／縮放算術提供 LCNV 提示，不自動重寫或宣稱語意等價。

#### 修正 / Fixed

- **編輯驗證**：來源、lowered program 及實際輸出 bytes 都檢查 I/O／writer；失敗不產檔，來源保留。
- **整數模擬**：修正負除數的商／餘數，以及無號運算負常數的 16-bit 解讀。
- **比較停用**：CMP／ZNCMP 停用時保留目前輸出，不覆寫初始值或其他網路的更新。

### 升級與相容性

- **必要操作**：更新至本版來源並同步鎖定依賴，重新連接 MCP client。歷史版本不包含後續版本才新增的功能。
- **必要遷移**：為 `modify_network` 補齊 `io_contract`；需要允許重複普通線圈時，明確設 `strict_writers=false` 並檢查回報。SET/RESET-only sharing 沿用原規則。
- **驗證選項**：`allow_unverified` 不會跳過 I/O、writer、政策或其他驗證；維持 24 個工具與 131 keys，未新增指令編碼形式。

### 已知限制

- **離線範圍**：本工具不連線、下載或控制 PLC；離線檢查不能代替 GUI 匯入、GUI 編譯及實體 PLC 驗證。
- **LCNV**：仍需明確初始化的參數表，沒有完整離線執行模型；不能只因缺少模擬便換成算術。
- **GUI 證據**：本版未新增 GUI 匯入、另存回讀、GUI 編譯或 PLC 證據。

### 驗證結果

- **跨平台 CI**：原發布文字未附可核對的跨平台 CI run，本次僅整理歷史文字，不補列通過結果。
- **公開發布閘門**：原發布文字未記錄完整閘門結果、測試數或 coverage；未以新版數字回填。
- **發布驗收**：原發布文字未列 manifest 狀態或發布驗收案例數；本次未重新執行舊版。

## English

This release fixes network-edit safety and offline simulation, and improves native FUN selection guidance.

### Changes

#### Changed

- **Edit contract**: `modify_network` requires a complete `io_contract`; `strict_writers` defaults to `true`, and remaining opaque networks cause rejection.
- **Native FUN guidance**: Guides/queries map tasks to LCNV, INC/DEC and other native functions; connected offset/scaling arithmetic gets an advisory LCNV hint without rewriting or claiming equivalence.

#### Fixed

- **Edit validation**: Check I/O/writers in source, lowered programs and emitted bytes; failures write no output and preserve the source.
- **Integer simulation**: Corrected quotient/remainder for negative divisors and 16-bit interpretation of negative constants in unsigned operations.
- **Disabled comparisons**: Disabled CMP/ZNCMP retain current outputs without overwriting initial values or other networks’ updates.

### Upgrade and compatibility

- **Required action**: Update to this version’s source and synchronize locked dependencies, then reconnect the MCP client. Later features are not included in historical versions.
- **Required migration**: Supply `io_contract` to `modify_network`. To allow duplicate normal coils, explicitly set `strict_writers=false` and inspect the report; SET/RESET-only sharing keeps its existing rules.
- **Validation options**: `allow_unverified` never bypasses I/O, writer, policy or other checks. Retains 24 tools and 131 keys without new encoding forms.

### Known limitations

- **Offline scope**: The tool does not connect to, download to or control a PLC. Offline checks do not replace GUI import, GUI compilation or physical PLC verification.
- **LCNV**: Requires an explicitly initialized parameter table and lacks a complete offline execution model; missing simulation alone is not grounds for arithmetic substitution.
- **GUI evidence**: No new GUI import, save/read-back, compilation or PLC evidence is established by this release.

### Validation

- **Cross-platform CI**: The original notes did not link a verifiable cross-platform run; this editorial update does not add a success claim.
- **Public release gate**: Complete gate results, test count or coverage were not recorded in the original notes; no newer figures are substituted.
- **Release acceptance**: The original notes did not list manifest status or a release-scenario count; historical code was not rerun for this edit.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.2.2.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.2.2.tar.gz)
- 本版僅有 GitHub 原始碼封存，沒有附加安裝包。 / GitHub source archives only; no attached installers.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.2.2/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.2.2/docs/README.md)
