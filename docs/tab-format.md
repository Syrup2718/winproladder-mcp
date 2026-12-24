# TAB 暫存器表 / Register tables

[文件索引](README.md) · [PDW 表格](pdw-format.md#tables-and-program-preserving-metadata-edits)

`generate_register_table` 直接產生單表或多表 `.tab`，不需要 PDW 範本；
`inspect_register_table` 檢查工作區內現有的 `.tab`。兩者都不連線 PLC。

`table` 可傳單一物件（原有用法）或依序排列的物件清單。每檔最多 100 張表，表名不可
重複。多表共用一個資源檔頭與 footer，中間是各表完整的 `0x1015` 記錄；不串接多個
完整 `.tab` 檔頭。每張表可各自選擇動態／固定配置、起始地址、型態及註解。

```json
{
  "output_name": "tables.tab",
  "table": [
    {"name": "A", "start_ref": "R100", "items": [{"value": 10}]},
    {"name": "B", "start_ref": "R200", "allocation": "fixed", "allocation_size": 2,
     "items": [{"value": 70000, "bits": 32, "comment": "第二張表"}]}
  ]
}
```

產生及檢查回應包含 `table_count`、依原順序的 `tables`；單表仍保留 `table` 欄位，
多表時 `table=null`，避免誤把第一張當成全部。每張表附原始 trailer 與 record offset，
未知型態的內容仍保留於讀取結果的原始 bytes，不會被轉成已支援的數值型態。

```json
{
  "output_name": "values.tab",
  "table": {
    "name": "VALUES",
    "start_ref": "R200",
    "allocation": "fixed",
    "allocation_size": 4,
    "items": [
      {"value": 1000, "bits": 16, "comment": "第一筆\r\n說明"},
      {"value": 1200, "bits": 32},
      {"value": 1400, "bits": 16}
    ]
  }
}
```

動態配置使用 `allocation="dynamic"`（預設），省略 `allocation_size`；固定配置必須
明確填入 `allocation_size` 並等於實際 word 長度。三筆 16/32/16-bit 資料共 4 words，
起始地址依序為 R200、R201、R203，所以固定值應為 4。來源範例曾設為 3，使用者已確認
這是設定疏失；唯讀檢查保留原值並回報 `allocation_valid=false` 與警告。
新生成或修改數值時會拒絕長度不一致，不靜默修正；原始輸入 bytes 保留供無損檢查。

- 目前只支援觀察到的 FBs-20MC 資源 header、連續 `0x1015` 表記錄及 R0～3839。
- 非負表支援 `bits=16` 的 0～32767 與 `bits=32` 的 0～2147483647。
  **固定配置、全 16-bit 表**另支援 -32768～32767：負值自動啟用 `signed=true`，也可明確
  指定帶符號顯示。動態表另支援混合 16/32-bit 負數（32-bit 為 -2147483648～2147483647），
  沿用 `0x1000` 及 signed 32-bit cells。固定混合／32-bit 負數來自已知結構組合推導，
  已有特定產物的使用者 GUI 確認；浮點與其他格式不自行轉型。最多 1000 項，
  所有資料不能跨出支援 bank。
- 表名最多 100 CP950 bytes；表格與逐項註解最多各 1000 bytes，支援 CR/LF／Tab。
  不可編碼字元、NUL、無效控制字元或超過 65535 bytes 的整筆記錄會拒絕產生。
- 相同值可以重複；檔案中的 raw word buffer 與 typed cell buffer 必須互相一致。
- 輸出不覆寫，回傳 artifact link、二進位資源、SHA-256 與驗證警告。

### 尚未發布：固定 16-bit 帶符號表

```json
{
  "output_name": "signed.tab",
  "table": {
    "name": "SIGNED",
    "start_ref": "R2200",
    "allocation": "fixed",
    "allocation_size": 3,
    "items": [{"value": 250}, {"value": 0}, {"value": -500}]
  }
}
```

負值會自動啟用 `signed=true`；全部是正值時也可明確指定，以保留帶符號顯示。
檢查結果新增 `signed`，帶符號表的 `value_encoding` 為 `signed_int16`。
原生固定表記錄的 flags 為 `0x9001`，負值以 16-bit 補數存入 raw words，typed cells
將相同 word 零擴展為四個 bytes，不是 32-bit 符號擴展。解碼後仍會比對兩份 buffer。

私人 200-word 溫度表記錄確認正、零及負值混合，範圍為 1490～-500；完整記錄重建逐 byte
一致。公開測試使用獨立合成資料，涵蓋 -32768、-500、-1、0、32767、錯誤符號擴展、
兩 buffer 不一致、既有 PDW 無關記錄保留及 stdio MCP 交付。這些是離線／記錄證據，
不代表新 TAB 已完成 GUI 匯入、另存回讀或實體 PLC 測試。
`0x9000` 動態 signed 模式維持 opaque；未取得原生匯出前，不開放生成。

原生匯出確認了動態 16-bit 及固定配置、16/32/16-bit、逐項多行註解的結構。
對應 PDW 和 TAB 的表記錄一致。私人原始檔不納入公開 fixtures；公開測試以程式獨立
建立合成資料。新產物會回讀並比較全部生成欄位，但 WinProLadder GUI 匯入／另存與
實體 PLC 行為仍需各自驗證；MCP simulation 不適用於表檔。

### 尚未發布：動態混合 16/32-bit 負數

動態表的 `signed` 保持 `false`，可直接在 items 傳入 16-bit 的 -32768～32767，
或 `bits=32` 的 -2147483648～2147483647。這裡的 `signed` 欄位指固定表的 `0x9001`
顯示模式，不是所有負值的必要開關。動態 `0x1000` cells 以 signed 32-bit 儲存，
16-bit 負值的 cell 會符號擴展；其 raw word buffer 則只占宣告位寬。

來源若把 151515 存為 16-bit，實際 word 為 20443；檢查保留原始 cells 與 bytes，回報
`data_interpretation=invalid_register_values` 及 `value_warnings`，不把 151515 靜默當作 20443。
修正時需明確傳 `items` 並把該筆改為 `bits=32`；後續地址按新 word 長度重算。
固定混合位寬／32-bit 負數可用相同 cell 編碼搭配 `0x1001` 及正確固定 word 長度；此組合最初屬推導，特定 9-word 產物已獲使用者 GUI 確認；新產物仍附未驗證警告。原始匯出留在私人工作區，公開測試使用合成記錄。

## 已確認的 GUI 顯示 / Confirmed GUI display

2026-12-23，使用者提供以下四份生成檔的 WinProLadder 畫面。資料、16/32-bit 寬度、
註解、配置長度及地址範圍均與生成規格相符。動態表顯示容量 2840／1840、資料長度
4／8 words；固定表設定與資料長度分別為 6／4 words。32-bit 項目以 `DR` 顯示，
例如 DR1201 佔 R1201、R1202；檢查回應的 `entries.ref` 表示起始 word 地址，
`items.bits` 表示寬度。清單將 CR/LF 註解顯示為單行，不代表檔案內的換行已被刪除。

| 生成檔 | 配置／word 範圍 | SHA-256 |
| --- | --- | --- |
| `01_dynamic16.tab` | 動態；R1000–R1003 | `1f541216c7ad81c57029607a22f4cb7fdbe9ea3de32aa5152c318977325bb796` |
| `02_fixed_mixed6.tab` | 固定 6；R1200–R1205 | `469e3fd9c053db4f7bbcfd33a496c1802f501063dd08991e2545b3c16ba98ecd` |
| `03_dynamic32.tab` | 動態；R2000–R2007 | `d57f864b851581d91380558a91565353567b707389cef28fa6be94cce69e4589` |
| `04_fixed_bank_end4.tab` | 固定 4；R3836–R3839 | `bcd649d99b3a837567509192d912dcb0a197612c55d5f5a9d8a1e3ddd54b0a12` |
| `05_all_four_tables_20261223_142036_003107.tab` | 前四張表，保留原順序 | `1e2eae0c1cbdd21b8e8cca605d0e1b5900dae035fa990dd2646dfa8d5caf9cdd` |

使用者隨後確認第五份四表合併檔匯入／顯示也正常；第五份依文字回報，前四份有截圖。
這些確切檔案的 GUI 證據涵蓋零值、16-bit 正數上限、32-bit 跨 word 值與正數上限、
中文註解及 R bank 尾端。01／02 的原生匯出回讀見下節；03／04 與合併檔沒有另存匯出
比較，亦無 PLC 實機證據。私人證據留在 Git 外，不擴張為所有表格參數均已驗證。

User screenshots confirm normal GUI import/display of the first four exact hashes, including
allocation lengths, typed values, comments and bank-end addresses. Native `DR` labels denote
32-bit cells over two R words. The user also confirmed the combined four-table file by text.
Native export/read-back covers records 01/02 below; no saved-back comparison was supplied for
03/04 or the combined file. Physical PLC behavior remains unverified.

### 原生多表匯出

使用者另提供多表 `w.tab`（SHA-256
`a22b9d1b7c7e6d86570d6f39fa83d268d19643b59b6f65573c2cc7d08f78f4c1`），依序包含
`test`、`測試_固定混合`、`測試_動態16`。其中後兩張表的 record bytes 與上述
`02_fixed_mixed6.tab`、`01_dynamic16.tab` 相同，可作為這兩張表的原生匯出回讀證據。
檔頭、表順序、配置、註解及型態均重新編碼比對。第五份合併檔的 GUI 匯入另由使用者
確認；兩張表記錄的原生匯出回讀，不擴張為全部四張或合併檔已完成另存回讀。

TAB trailer 保留／產生已觀察到的零值，不宣稱已驗證未知 checksum 語意。
未知 table type 可在唯讀檢查中保留為 opaque，沒有未知格式的有損改寫工具。

## PDW 中的既有表格

`rewrite_pdw_metadata` 或 `generate_project_pdw(template_path=...)` 可使用：

```json
{"tables": [{"template_name": "VALUES", "items": [{"value": 10, "bits": 32, "comment": "NOTE"}]}]}
```

`items` 明確指定值、型態與註解；`values` 簡式只換數值，保留對應舊項目的型態與註解，
新增項目預設 16-bit、空註解。兩種寫法皆保留原表名稱、起始地址、配置值及未知 header
欄位；固定模式需與 word 長度一致，動態模式限既有容量與支援 bank。固定設定有誤時，
可在同一表格定義明確加入 `allocation_size`，例如 4，修正兩個對應配置欄位。
`tables` 清單替換全部表格；`null` 才是完整保留。從零新增 PDW 表格仍未開放，
`.tab` 可獨立生成後交由使用者在 WinProLadder 匯入。

## English

Generate a standalone TAB with `generate_register_table`, using explicit `items` containing
`value`, `bits` (16 or 32), and optional CP950 `comment`. Dynamic allocation omits
`allocation_size`; fixed allocation requires an explicit matching word count.
Three 16/32/16-bit items occupy four words, so fixed size must be 4.
Fixed all-16-bit tables also accept -32768..32767. Negative values automatically enable
`signed=true`; explicit signed display is also supported for positive-only fixed 16-bit tables.
Dynamic tables also support mixed signed 16/32-bit cells (-2147483648..2147483647 for 32-bit),
using flags `0x1000` with signed 32-bit cell storage. Fixed mixed-width/32-bit negative tables combine observed fixed allocation and signed cells;
the exact nine-word sample has user-confirmed GUI usability. New outputs retain a GUI-unverified warning. Nonnegative behavior is unchanged.
The source setting 3 was confirmed as a user configuration error; inspection retains it with
warnings, while generation requires explicit matching size. No silent correction is performed.
Only the observed FBs-20MC framing and R0..3839 bank are supported. `table` accepts one object
or an ordered list of 1..100 uniquely named tables; inspection returns all `tables` and their
`table_count`, retaining the old `table` field only for a single table. Unsupported
types are rejected for generation. Inspect existing TAB files with `inspect_register_table`.
Duplicate buffers are checked, source files are never overwritten, and GUI/PLC verification
remains separate from offline round-trip checks. Existing PDW tables may be updated using
`template_name` plus `items`, or `values` to retain item types/comments.
