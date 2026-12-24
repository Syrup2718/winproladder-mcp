# WinProLadder MCP v1.2.0

- Release date: 2026-11-23 (UTC)
- Tag: [`v1.2.0`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.2.0)
- Commit: [`af36f99`](https://github.com/Syrup2718/winproladder-mcp/commit/af36f99763261d33d272c107f7a1b3f62de098a7)
- Compare: [v1.1.1 → v1.2.0](https://github.com/Syrup2718/winproladder-mcp/compare/v1.1.1...v1.2.0)

## 繁體中文

本版新增參數化 Common FUN 產生器與結構化診斷，共 24 個 MCP 工具。

### 變更內容

#### 新增 / Added

- **Common FUN 產生器**：新增 `generate_common_fun_ldr`，支援 131 個 evidence keys，沿用 Production codec、政策、I/O、CRC、輸出回讀與 writer 檢查。
- **產檔診斷**：回報八類 `generation_code`、pipeline stage、網路／operand、證據缺口、重試條件與驗證層級；成功回報已套用的安全恢復。
- **Operand 支援**：FUN11～14 支援有號 16-bit 常數 `Sb`；FUN11 ADD 支援取樣的直接暫存器 `Sb`。FUN8 MOV 與共用直接暫存器 codec 支援 OR 區 R3904～R3967。
- **高速計數器**：FUN92 HSCTR 支援 HSC1、HSC2、HSC3、HSTA，非 HSC0 形式須明確指定相容 CPU profile。
- **公開發布閘門**：檢查受限證據路徑、常見憑證與私人路徑，再執行完整驗證；公開測試不依賴私人證據。

#### 修正 / Fixed

- **MOV 常數**：依原生匯出修正 FUN8 MOV 有號 16-bit 常數來源 opcode；四組取樣 operand 支持 `F5AC`。
- **不成立的編碼形式**：撤回 ADCNV `Pl=1` 與 FUN93D 非 HSC0 推定形式，寫檔前拒絕；前者 GUI 顯示為 FUN161P，後者改變 32-bit 來源值。已取樣的 ADCNV `Pl=0` 與 FUN93D HSC0 形式保留。
- **下載錯誤**：檔案不存在時回傳 `ARTIFACT_NOT_FOUND` 及 `written=false`，避免一般 MCP 例外。
- **元件註解**：寫檔前檢查 `COMMENT` 不超過 16 bytes CP950／Big5 長度。

### 升級與相容性

- **必要操作**：更新至本版來源並同步鎖定依賴，重新連接 MCP client。歷史版本不包含後續版本才新增的功能。
- **相容性**：保留既有有效 v1.1.1 呼叫；依賴已撤回 ADCNV／FUN93D 推定形式的請求會改為拒絕，須使用已支援形式。

### 已知限制

- **離線範圍**：本工具不連線、下載或控制 PLC；離線檢查不能代替 GUI 匯入、GUI 編譯及實體 PLC 驗證。
- **指令範圍**：131 keys 不代表 131 個完整 FUN 或所有 operand／模式／CPU／接線形式；SUB／MUL／DIV 暫存器形式與未逐項取樣的 OR 位址保留 inferred 分級。PDW 仍為範本實驗功能。
- **GUI 證據**：負常數及 FUN92 新 selector 有使用者顯示確認；不代表所有變體、另存回讀、GUI 編譯或 PLC 驗證。

### 驗證結果

- **跨平台 CI**：原發布文字未附可核對的跨平台 CI run，本次僅整理歷史文字，不補列通過結果。
- **公開發布閘門**：原紀錄為 Ruff、strict mypy（50 個來源檔）、**1143 項測試**、**90.34% coverage**、24 工具 MCP self-check、131 keys、CRC／輸出回讀、workspace audit 與公開內容安全檢查通過。
- **發布驗收**：原發布文字未列 manifest 狀態或發布驗收案例數；本次未重新執行舊版。

## English

This release adds parameterized Common FUN generation and structured diagnostics, exposing 24 MCP tools.

### Changes

#### Added

- **Common FUN generator**: Added `generate_common_fun_ldr` for 131 evidence keys through Production codecs, policy, I/O, CRC, emitted-byte read-back and writer checks.
- **Generation diagnostics**: Eight `generation_code` categories, pipeline stage, network/operand context, evidence gaps, retry conditions and verification levels, plus safe recovery actually applied on success.
- **Operands**: Signed 16-bit constant `Sb` for FUN11–14 and sampled direct-register `Sb` for FUN11 ADD; FUN8 MOV/shared direct-register codecs support OR R3904..R3967.
- **High-speed counters**: FUN92 HSCTR supports HSC1, HSC2, HSC3 and HSTA; non-HSC0 forms require an explicit compatible CPU profile.
- **Public release gate**: Check restricted evidence paths, common credentials and private paths before full validation; public tests do not depend on private evidence.

#### Fixed

- **MOV constants**: Corrected the FUN8 MOV signed 16-bit constant-source opcode from native exports; four sampled operands establish `F5AC`.
- **Invalid inferred forms**: Reject ADCNV `Pl=1` and non-HSC0 FUN93D before writing: GUI probes showed FUN161P for the former and altered 32-bit source values for the latter. Sampled ADCNV `Pl=0` and FUN93D HSC0 forms remain.
- **Download errors**: Missing artifacts return `ARTIFACT_NOT_FOUND` and `written=false` instead of a generic MCP exception.
- **Component comments**: Check the 16-byte CP950/Big5 `COMMENT` limit before writing.

### Upgrade and compatibility

- **Required action**: Update to this version’s source and synchronize locked dependencies, then reconnect the MCP client. Later features are not included in historical versions.
- **Compatibility**: Existing valid v1.1.1 calls remain; requests relying on withdrawn ADCNV/FUN93D inferences are rejected and must use supported forms.

### Known limitations

- **Offline scope**: The tool does not connect to, download to or control a PLC. Offline checks do not replace GUI import, GUI compilation or physical PLC verification.
- **Instruction scope**: 131 keys do not mean 131 complete FUNs or every operand/mode/CPU/wiring form. SUB/MUL/DIV register forms and unsampled OR addresses retain inferred status; PDW remains experimental and template-based.
- **GUI evidence**: User display checks cover negative constants and the new FUN92 selectors, not every variant, save/read-back, GUI compilation or PLC verification.

### Validation

- **Cross-platform CI**: The original notes did not link a verifiable cross-platform run; this editorial update does not add a success claim.
- **Public release gate**: The original record reports Ruff, strict mypy (50 source files), **1143 tests**, **90.34% coverage**, the 24-tool MCP self-check, 131 keys, CRC/read-back, workspace audit and public-content safety checks as passed.
- **Release acceptance**: The original notes did not list manifest status or a release-scenario count; historical code was not rerun for this edit.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.2.0.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.2.0.tar.gz)
- 本版僅有 GitHub 原始碼封存，沒有附加安裝包。 / GitHub source archives only; no attached installers.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.2.0/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.2.0/docs/README.md)
