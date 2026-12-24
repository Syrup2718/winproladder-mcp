# WinProLadder MCP v1.2.1

- Release date: 2026-11-24 (UTC)
- Tag: [`v1.2.1`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.2.1)
- Commit: [`72d6606`](https://github.com/Syrup2718/winproladder-mcp/commit/72d6606c95ae24ca335e03786fccb408f6cc604e)
- Compare: [v1.2.0 → v1.2.1](https://github.com/Syrup2718/winproladder-mcp/compare/v1.2.0...v1.2.1)

## 繁體中文

本版修正 FUN170～175 比較接點的常數 operand，工具數維持 24 個。

### 變更內容

#### 修正 / Fixed

- **比較常數**：FUN170～175 的首段及串聯位置可接受 0～32767 常數 `Sb`，涵蓋六種有號 16-bit 關係，不再拒絕一般合法常數。
- **直接比較鏈**：可直接產生 `R100 > 0 AND R100 < 100 AND D1 = 1 -> Y0`，不以 helper 暫存器或 FUN37 ZNCMP 取代；有限離線模型可執行直接 R/D 比較鏈。

### 升級與相容性

- **必要操作**：更新至本版來源並同步鎖定依賴，重新連接 MCP client。歷史版本不包含後續版本才新增的功能。
- **相容性**：保留有效 v1.2.0 呼叫，僅擴大原先被拒絕的常數形式；仍為 24 個工具及 131 個 Common FUN evidence keys。

### 已知限制

- **離線範圍**：本工具不連線、下載或控制 PLC；離線檢查不能代替 GUI 匯入、GUI 編譯及實體 PLC 驗證。
- **比較形式**：不接受負比較常數；限串聯鏈，不新增任意 OR 分支或混合接線。離線比較鏈限直接 R/D word operand。
- **GUI 證據**：精確的三接點範例已有使用者顯示確認。其他常數／關係／位置仍屬 inferred，未完成個別 GUI 檢查、另存回讀或 PLC 驗證。

### 驗證結果

- **跨平台 CI**：原發布文字未附可核對的跨平台 CI run，本次僅整理歷史文字，不補列通過結果。
- **公開發布閘門**：原發布記錄為 **1197 項測試**、**90.46% coverage**、Ruff、strict mypy（50 個來源檔）、24 工具 MCP self-check、公開發布安全閘門與 workspace audit 通過。
- **案例範圍**：既有 notes 記錄八個比較 acceptance 案例，涵蓋邊界、負暫存器與 D1 不匹配；未列獨立發布 manifest 狀態，本次未重跑。

## English

This patch fixes constant operands in FUN170–175 comparison contacts, retaining 24 tools.

### Changes

#### Fixed

- **Comparison constants**: First and subsequent series positions in FUN170–175 accept constant `Sb` values 0..32767 across all six signed 16-bit relations.
- **Direct chains**: Emit `R100 > 0 AND R100 < 100 AND D1 = 1 -> Y0` without helper registers or FUN37 ZNCMP substitution; the bounded offline model executes direct R/D comparison chains.

### Upgrade and compatibility

- **Required action**: Update to this version’s source and synchronize locked dependencies, then reconnect the MCP client. Later features are not included in historical versions.
- **Compatibility**: Valid v1.2.0 calls remain; only previously rejected constant forms are widened. Retains 24 tools and 131 Common FUN evidence keys.

### Known limitations

- **Offline scope**: The tool does not connect to, download to or control a PLC. Offline checks do not replace GUI import, GUI compilation or physical PLC verification.
- **Comparison forms**: Negative comparison constants, arbitrary OR branching and mixed wiring are unsupported; the offline chain model is limited to direct R/D word operands.
- **GUI evidence**: The exact three-contact example has user-confirmed display evidence. Other constants/relations/positions remain inferred pending individual GUI checks, save/read-back or PLC verification.

### Validation

- **Cross-platform CI**: The original notes did not link a verifiable cross-platform run; this editorial update does not add a success claim.
- **Public release gate**: The original release records **1197 tests**, **90.46% coverage**, Ruff, strict mypy (50 source files), the 24-tool MCP self-check, public release safety gate and workspace audit as passed.
- **Scenario scope**: Existing notes describe eight comparison acceptance cases covering boundaries, negative register values and D1 mismatches. No separate release-manifest status is listed; these cases were not rerun for this edit.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.2.1.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.2.1.tar.gz)
- 本版僅有 GitHub 原始碼封存，沒有附加安裝包。 / GitHub source archives only; no attached installers.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.2.1/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.2.1/docs/README.md)
