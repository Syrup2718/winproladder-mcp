# Agent 操作指南

[文件索引](README.md) · [專案架構](../ARCHITECTURE.md) · [使用參考](reference.md)

## 工作區不可違反的契約

- 每次 Ladder 操作都必須讀取根目錄 `.winproladder-policy.json`，不可為了產檔而停用、
  繞過或放寬政策。
- 禁止無意義的 M→M relay 複製、冗餘中繼鏈、自保持／複製 SET/RESET 目的地，以及
  lowering 自動產生的 relay helper。M 控制原生 function，且該 function 產生 M 結果或
  狀態位元則允許；普通 relay rung 不會因位於 MC 內或被命名為 function 而取得例外。
- 已確認硬體用途的 M1952（RTC 模式）及 M1957（計時器 CV 模式）可由 M 條件控制，
  另列為 system flag control。此分類不適用一般 M relay，亦不可用這些旗標掩飾 helper 鏈。
- 數值與步序狀態使用原生暫存器。無條件比較可產生供 Y 輸出或 timer/register EN 使用的
  M 狀態位元；不可用改名或等價 relay 鏈掩飾被禁止的設計。
- 保留使用者現有的 I/O、極性、優先權、復歸與時間契約，不可自行增加輸入、輸出或
  外部時脈。
- 必須分別檢查來源 IR、lowered program，以及實際輸出 bytes 重新解碼後的程式。

數字倒數顯示的每個 50 ms digit slot 必須維持亮 40 ms、滅 10 ms，順序為秒、十分之一秒。
即使相鄰數字相同（例如 9.9 或 0.0），也不可省略 blank interval。

## 指令與格式證據

判斷 instruction mode、operand 範圍、單位、D/P 變體或 PLC 行為前，先查閱有權使用的
官方文件。手冊、客戶檔案與 GUI 匯出證據不得提交到公開 repository；若證據有差異，
在 private evidence suite 記錄版本、頁碼與 bytes。

PLC 文件語意與本專案 `.ldr` serialization 是兩個不同層級。缺少 encoder 只能表示目前
實作不支援產檔，不能推論 PLC operand、mode 或 instruction 本身不合法。

## 建議流程

1. 讀取 `get_capabilities`；需要特定指令時再查 `get_instruction_capabilities`。
2. 從需求整理 I/O、有效極性、優先權、時間、復歸與驗收條件。
3. 只把使用者指定的 X/Y 放入 `io_contract`，不可自行增加 I/O 或外部時脈。
4. 優先使用高階配方；自訂 IR 可先執行 `validate_ladder`。
5. 把 acceptance 與產檔放在同一次請求，回傳實際檔案連結與驗證狀態。
6. 使用者明確要求元件註解時，再呼叫 `generate_component_comments` 並交付獨立 `.txt`。
7. 要求獨立監視頁時，使用 `generate_status_page` 交付 `.spf`；檢查既有頁面使用
   `inspect_status_page`。`ref` 是裝置地址，`cached_text` 是檔案內的顯示文字，不能混為
   一個欄位或宣稱已寫入 PLC。正式生成目前只填入 `0`／`OFF`；限制見 [SPF 文件](spf-format.md)。

## 原生 FUN 優先選用

設計前先呼叫 `get_instruction_capabilities`（不指定 family），依
`native_function_selection` 的用途對照查找，再查對應 family 的 operand、設定及證據限制。
需求能以原生 FUN 正確表達時優先使用，透過 `generate_common_fun_ldr` 產檔；不要直接拆成算術或中繼鏈。

例如線性換算、比例縮放、兩點校正先檢查 `LCNV`；遞增／遞減先檢查原生 INC／DEC，
平均值、加總、字內位元讀寫及暫停續跑計時也先查對應原生指令。
LCNV 需要使用者指定的參數表位置與已初始化內容；不能猜測校正值。
若缺少必要設定，先指出缺口；若原生指令確實不符合需求，說明改用算術組合的原因，
並核對捨入、溢位、中間結果位寬、EN 與掃描時序。

LCNV 沒有 MCP 執行模型，不代表不能編碼，也不能僅為通過 acceptance 而偷偷換成加減乘除。
應保留原生指令並分開回報離線編碼檢查、未執行的模擬、GUI 匯入及實體 PLC 驗證狀態；
`require_acceptance=true` 等現有驗證要求不得略過。
驗證工具對部分相接的偏移／縮放算術會提示檢查 LCNV，該提示不是語意等價證明，也不自動重寫。

## 工具選擇

| 工具 | 用途 |
| --- | --- |
| `get_manual_reference` | 手冊範圍、版本差異與 RTC 程序 |
| `inspect_rtc_snapshot` | 檢查提供的 RTC 值，不連線 PLC |
| `get_capabilities` | 能力、限制與工作區政策 |
| `get_instruction_capabilities` | 未指定 family 時列出族群；指定後查詢詳細限制 |
| `get_design_guide` | 設計流程、範例與 schema |
| `get_ldr_artifact` | 下載生成的 `.ldr` |
| `get_pdw_artifact` | 下載生成或改寫的 `.pdw` |
| `inspect_pdw` | 檢查主機、模組、分區、註解、狀態頁、表格、指令覆蓋與標籤連結；可傳 `section_exports` 核對分區的網路邊界 |
| `patch_pdw_section` | 以相符的原生 LDR 核對後，定址替換已解碼的主程式網路，附加副程式並驗證無條件或單一暫存器等值 CALL；其他原有位址保留 |
| `rewrite_pdw_metadata` | 修改名稱、狀態頁、既有暫存器表值／等筆數 Modbus 命令，或移除表格；保留原指令與無關資料，可要求舊名稱 padding 正規化 |
| `generate_pdw` | 舊版相容介面：範本一／兩列 X→Y 等長替換 |
| `generate_project_pdw` | 八種已支援 FBs 機型可無範本直接生成；保留既有設定時可提供本機範本，沿用共用 Ladder 編譯器與驗證 |
| `generate_component_comments` | 產生元件註解 `.txt` |
| `generate_status_page` | 產生獨立 `.spf` 監視頁，參數與限制見 [SPF 文件](spf-format.md) |
| `inspect_status_page` | 檢查工作區內相容的 `.spf` 監視頁 |
| `generate_register_table` | 直接產生單／多表 `.tab`，支援動態／固定配置、16／32-bit 數值與 CP950 註解 |
| `inspect_register_table` | 檢查 `.tab` 的配置、型態、註解與值；限制見 [TAB 文件](tab-format.md) |
| `generate_control_ldr` | 單一控制配方 |
| `generate_system_ldr` | 多個獨立配方 |
| `generate_sequence_ldr` | 順序控制 |
| `generate_common_fun_ldr` | 參數化常用 FUN 清單，支援基本配置、串聯 EN 與逐項樣本證據 |
| `generate_ldr` | 自訂 Ladder IR |
| `validate_ladder` | 預覽結構、資源與政策結果 |
| `simulate_ladder` | 執行支援範圍內的掃描模型 |
| `inspect_ldr` | 查看容器、payload 與 CRC |
| `read_ldr` | 解碼網路 |
| `analyze_ldr` | 說明網路與元件引用 |
| `compare_ldr` | 比較兩份檔案 |
| `modify_network` | 修改網路並另存 |
| `export_ldr` | 無損另存 |

## 交付規則

使用 FBs-6NTC 前先讀 [6NTC 使用與產檔](6ntc.md)：依實際感測器曲線準備 Tx／Ty 表，
使用原生 MLC；24MA 須提供匹配範本。模組紀錄保留不代表可任意編輯參數或推定 I/O 映射。

完整 Ladder 的 PDW 使用 `generate_project_pdw`，舊 `generate_pdw` 保留簡單等長介面；
兩者支援範圍見 [PDW 文件](pdw-format.md)。
直接生成省略 `template_path` 並指定對應 profile，例如 `FBs-40MC-test27`；使用 v3.32 共用
空白預設值、不含擴充模組。支援 FBs-10MC／14MC／20MC／24MC／32MC／40MC／60MC 及 44MN；
不得任意延伸至其他 CPU。需要沿用既有設定時使用相容範本。GUI 與實機驗證另外回報。
私人範本留在 repository 外，將 MCP 的 root 設為私人資料夾；不要為了讀取範本
放寬路徑限制，也不要把 `.ldr` 的指令支援範圍套用到 PDW。

- `.ldr`、設計 sidecar 與元件註解檔都使用新的檔名，不覆寫。
- 使用 MCP 回傳的 ResourceLink，不自行拼接下載 URI。
- 高階 sidecar 中的 `symbols` 與 `network_notes` 不是 `.ldr` 內嵌註解。
- acceptance 通過只代表支援模型與輸出 bytes 一致，不代表 GUI 或 PLC 已驗證。
- 未知網路不猜測語意；若無法證明符合政策，拒絕修改或重新生成。
- 交付新產生的 `.ldr` 時，檔案連結放在回覆最前面，並分別標示獨立離線模型、MCP
  內建模擬、WinProLadder GUI 匯入與實體 PLC 驗證狀態。

停止按鈕的「實體常閉」與 PLC 讀值極性是不同概念。條件必須依使用者描述的 PLC 值建立，不能自行反轉。
