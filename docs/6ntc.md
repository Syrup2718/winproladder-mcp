# FBs-6NTC 使用與產檔 / Usage and generation

[文件索引](README.md) · [PDW](pdw-format.md) · [TAB](tab-format.md) · [驗證紀錄](verification.md)

本頁說明尚未發布的來源功能；正式 v1.3.2 的範圍以該版 release notes 為準。
MCP 是離線檔案工具，不會設定、連線或寫入實體 PLC。

## 工作流程

1. 使用者提供實際主機型號、NTC 感測器曲線，以及含 FBs-6NTC 模組組態的原生 PDW。
2. 先用 `inspect_pdw` 核對主機、模組、表格、未知範圍與檢查警告。
3. 依感測器的溫度／阻值資料建立原始 A/D 對照表與溫度表；同為 10K NTC 不代表曲線相同。
4. 以 FUN34 `MLC` 多段線性轉換處理六通道；它使用兩張表，不以單一線性換算替代非線性曲線。
5. FBs-24MA 使用匹配的 `FBs-24MA` profile 與本機範本重編譯，保留模組設定。
   24MA 無範本初始化仍未開放；不可改成 MC 型號代替。
6. 在 WinProLadder 匯入、核對組態與表格，再依需求執行編譯、另存回讀及硬體測試。

模組的 76-byte 紀錄可原樣保留或依本機 catalog 選用；目前不任意修改內部參數。
讀值區、工作區、平均次數及更新速率依實際組態核對，不由模組名稱推定。
原生範本與感測器原始資料留在私人工作區，不隨專案散布。

## 六通道範例配置

以下沿用已測範例的地址；整合既有專案時須先核對占用與實際模組映射。

| 用途 / Purpose | 範例地址 / Example | 說明 / Meaning |
| --- | --- | --- |
| 原始讀值 / Raw input | R10～R15 | 六個通道，並非已換算溫度 |
| 溫度輸出 / Temperature | R20～R25 | 範例單位 0.1°C，250 = 25.0°C，-500 = -50.0°C |
| 表長 / Table length | R1000 | MOV 初始化為 200，供 MLC 的 Tl 使用 |
| Tx 對照表 | R2000～R2199 | 200 個原始 A/D 點，依實際感測器曲線提供 |
| Ty 溫度表 | R2200～R2399 | 200 個溫度 x10 點，與 Tx 一對一對應 |
| 超範圍 / Overflow | M0 | 任一輸入超出對照範圍；不能只憑此訊號認定斷線 |

範例的 -50～149°C 是表格涵蓋範圍，並非模組在全範圍的精度保證。
完整曲線、取樣條件、建議阻值及可接受誤差仍須核對實際感測器與模組規格。

## PDW 產生請求

`template_path` 指向使用者已有的原生 24MA 專案，範本內須先具備正確模組與兩張校正表。
以下省略 `tables`，因此完整保留範本中的表格。完整參數見 [使用參考](reference.md)。

```json
{
  "output_name": "ntc_demo.pdw",
  "template_path": "local_24ma_6ntc.pdw",
  "io_contract": {"inputs": [], "outputs": []},
  "ladder": {
    "profile": "FBs-24MA",
    "networks": [
      {"action": {"type": "move_word", "source": 200, "destination": "R1000"}},
      {"action": {
        "type": "mlc", "enable": "TRUE", "selector": "FALSE",
        "source": "R10", "count": 6, "destination": "R20",
        "x_table": "R2000", "y_table": "R2200", "table_length": "R1000",
        "overflow": [{"device": "M", "address": 0}]
      }}
    ]
  }
}
```

這個請求使用 `generate_project_pdw`。無物理 X/Y 的範例仍明列空 `io_contract`。
模組映射不包含在該契約中，必須與原生組態另外對照；R1000 也須保留供本程式使用。

獨立表格可用 `generate_register_table` 生成 TAB，再於 GUI 匯入專案；公開 PDW 介面目前
不直接接收任意新表定義。修改已有表格可使用 `template_name+items`，或用 `values` 保留位寬／註解。
TAB 匯入只是專案資料，不能視為已初始化實體 PLC 的暫存器。

## 負數、位寬與配置

- 16-bit：-32768～32767；32-bit：-2147483648～2147483647。
- 動態／固定配置皆支援混合位寬負數；固定 `allocation_size` 必須等於 word 數。
- 三筆 16-bit 加三筆 32-bit 為 9 words；32-bit 項目占連續兩個 R。
- `signed=true` 是固定全 16-bit 的既有顯示模式，並非所有負值必須啟用的開關。
  混合位寬表使用預設 `signed=false`，cell 仍可儲存負數。
- 超出宣告位寬的原始資料保留並警告；例如 151515 必須改成 32-bit，不能靜默截成 16-bit。

固定混合負數格式最初由已知配置結構與 signed cells 組合推導。
使用者已確認特定 9-word TAB 範例可用；新參數組合仍需個別核對。

## 驗證範圍

- **離線**：來源 IR、lowered program、輸出回讀、政策、I/O／writer 與已知 checksum 檢查。
- **MCP simulation**：MLC 尚無執行模型；完整掃描 acceptance 未執行。
  `require_acceptance=true` 的要求仍必須遵守，不能為了產檔略過。
- **GUI**：使用者已確認特定 24MA LDR／帶模組 PDW／固定負數 TAB 可用；確切 hashes 見
  [驗證紀錄](verification.md#尚未發布6ntc24ma-與負數表)。
- **另存回讀、GUI 編譯、PLC**：本批尚無分項確認，不從「可用」回報推定全部完成。

## English

This guide covers unreleased source. FBs-6NTC supplies raw readings; FUN34 MLC converts them
using sensor-specific A/D and temperature tables. A nominal 10K rating does not establish a
shared calibration curve. The example address table and JSON above are shared by both languages.

Use `inspect_pdw` first. FBs-24MA recompilation requires a matching native template and the
`FBs-24MA` profile; direct initialization remains disabled. Existing module bytes/settings are
preserved, while internal module-parameter editing and automatic I/O allocation remain unsupported.
Verify the configured reading/work areas, averaging and update rate in the native project.

The example reserves R1000 for 200 table points, reads R10..R15, converts through R2000/R2200
and writes temperature x10 to R20..R25, with M0 as a range indicator. The template must already
contain the two calibration tables. TAB can be generated separately and imported through the GUI;
importing project tables does not initialize physical PLC memory. Check address ownership and
the real module mapping before integrating the example.

Signed 16/32-bit mixed tables support dynamic/fixed allocation. Fixed size is word count, not
item count. Explicit `signed=true` selects the legacy fixed all-16-bit display mode; mixed
tables use the default `false` even when cells contain negatives. Out-of-width source values
remain intact with warnings until corrected explicitly.

The user confirmed usability of the exact 24MA LDR, module-preserving PDW and fixed nine-word
negative TAB artifacts recorded in [verification](verification.en.md). This does not establish
all variants, save/read-back, GUI compilation or physical PLC operation. MLC execution simulation
is not implemented; executable acceptance requirements remain enforced when requested.
