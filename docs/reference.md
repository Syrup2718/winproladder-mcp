# 使用參考

**繁體中文** | [English](reference.en.md)

[文件索引](README.md) · [功能總覽](project/FEATURES.md)

獨立資源的參數與範例見 [SPF 監視頁](spf-format.md)與 [TAB 暫存器表](tab-format.md)。

## 按需查詢 MCP

| 需要 | 呼叫 |
| --- | --- |
| 工作區、輸出目錄與支援摘要 | `get_capabilities()` |
| 模擬與生成的完整能力 | `get_capabilities(detail=true)` |
| 依用途找原生 FUN | `get_instruction_capabilities()`，再傳回傳的 `family` 查運算元與證據 |
| 設計流程、配方與政策 | `get_design_guide()` |
| 單一 JSON Schema | `get_design_guide(schema="ladder")`、`schema="common_fun"` 或 `schema="pdw_status_page"` |
| 全部 schema、說明與範例 | `get_design_guide(detail=true)` |

`schema` 優先於 `detail`，只回傳對應的 `ladder_schema`、`common_fun_schema` 或
`pdw_status_page_schema` 欄位。既有的完整回應仍可用於需要對照多個 schema 或除錯的情況。

## 控制配方

`generate_control_ldr` 支援：

- `start_stop`、`set_reset`、`toggle`
- `rising_edge`、`falling_edge`
- `on_delay`、`off_delay`、`pulse`、`counter`
- `forward_reverse`、`star_delta`

`signal` 與 `output` 必填。需要 `stop`、`reset` 或 `reverse` 的配方也必須明確提供相應條件。多輸出配方使用的每個 Y 都要列入 `io_contract.outputs`。

`generate_system_ldr` 可組合最多 24 個獨立配方並配置內部 M/T/C；它不負責跨配方的製程協調。

## 順序控制

`generate_sequence_ldr` 支援 1～16 步，每步可設定輸出、時間、完成條件及逾時。

- 預設使用原生 T，時間須為 10 ms 的倍數。
- 有 pause 且沒有外部 clock 時，使用 FUN87 與暫存器狀態。
- 只有需求明確指定 clock 時，才使用外部脈波模式。
- 每次掃描最多轉移一步；完成與逾時同時發生時，完成優先。

## 自訂 Ladder IR

最小範例：

```json
{"networks": [{"condition": "(Y0 OR X0) AND NOT X1", "coils": [{"device": "Y", "address": 0}]}]}
```

條件支援 AND／OR／NOT、`&`／`|`／`!`、括號與 TRUE／FALSE。所有主要產生工具都要提供 I/O 契約；來源、lowered program 與輸出 bytes 會分別檢查。

Timer 範例：

```json
{"networks": [{"block": {"type": "timer", "address": 0, "preset": 100, "enable": "X0"}}]}
```

Timer `preset` 是時基刻度，不是毫秒。`.01S` 時基下 `preset=100` 代表 1 秒；MCP 無法單靠 `.ldr` 確認目標工程的時間基準。

Ladder schema 由 `get_design_guide(schema="ladder")` 提供；個別原生 FUNC 的 operand 與模式請用
`get_instruction_capabilities` 查詢。為避免在 `tools/list` 重複五份大型 union，接受完整
Ladder／Network IR 的工具只公開輕量 object schema，但呼叫時仍以同一套 Pydantic 模型完整驗證。

## 元件註解

使用者明確要求「新增元件註解」時，呼叫 `generate_component_comments`。每筆資料包含：

| 欄位 | 說明 |
| --- | --- |
| `ref` | 元件編號，例如 X0、Y0、M0、D1 |
| `comment` | 短註解，可留空；CP950／Big5 編碼後最多 16 bytes（空白 1 byte，一般中文字 2 bytes，最多 8 個中文字） |
| `description` | 補充說明，可留空 |

輸出是獨立 `.txt`：`REF`／`COMMENT`／`DESCRIPTION`、Tab 分隔、CRLF、CP950／Big5。`COMMENT` 超過 16 個編碼 bytes、重複 REF、控制字元或無法以 CP950 表示的文字會被拒絕。

## 模擬與 acceptance

`simulate_ladder` 最多執行 256 次掃描。未提供 `scan_ms` 時可執行布林與已支援的直接
R/D 數值模型；Timer/Counter 與 FUN87～89 必須提供 `scan_ms`。普通 Timer 模型還要求
`time_base` 符合出廠區段：T0～49 為 0.01s、T50～199 為 0.1s、T200～255 為 1s。

產生工具可附 1～32 個 acceptance cases。案例會先檢查來源模型，再重播實際輸出 bytes；任何斷言失敗都不寫檔。`require_acceptance=true` 可強制要求案例。

模型不是 PLC 模擬器。不支援的原生 function 會明確拒絕，不會回傳部分 trace。

## 檔案操作

- `inspect_ldr`：結構、payload、CRC
- `read_ldr`：依顯示順序解碼
- `analyze_ldr`：網路說明與元件交叉引用
- `compare_ldr`：比較兩份檔案
- `modify_network`：插入、替換或刪除網路並另存
- `export_ldr`：保留未知資料並另存

所有寫入都限制在工作區輸出目錄，且不覆寫既有檔案。未知記錄可保留與分析；無法證明符合目前政策時不會重新生成。

`modify_network` 必須提供完整的 `io_contract`，來源、lowered program 及實際輸出 bytes 都會檢查 I/O
與 writer。`strict_writers` 預設為 `true`，拒絕跨網路重複 normal-coil writer；設為
`false` 時仍會在 `writer_policy` 回報衝突。修改後仍有未知網路時拒絕寫檔；
`allow_unverified=true` 僅確認尚未進行 GUI 匯入驗證，不會略過上述檢查。

產生或下載 artifact 的已處理錯誤會回傳結構化 `error`，並固定標示 `written=false`。
同名輸出使用 `ARTIFACT_ALREADY_EXISTS`；下載名稱不存在時使用 `ARTIFACT_NOT_FOUND`，
不會把伺服器端檔案路徑當成成功結果回傳。

LDR 產生失敗另提供 `generation_code` 與 `diagnosis`，包含失敗階段、Network、指令、
operand、重試條件、證據缺口及驗證等級。安全恢復與八類錯誤的精確範圍見
[產生失敗診斷](generation-diagnostics.md)。

## PDW 工作流程

| 工具 | 選擇時機 |
| --- | --- |
| `inspect_pdw` | 檢查主機、分區、指令覆蓋、註解、狀態頁、表格與副程式標籤。可附分區匯出核對網路邊界 |
| `patch_pdw_section` | 依相符的 LDR 原地替換已解碼的主程式網路，可附加副程式並使用暫存器等值條件呼叫。見 [PDW 格式](pdw-format.md#populated-project-inspection) |
| `generate_project_pdw` | 八種 FBs 機型可直接生成；24MA 須原生範本。接受完整 Ladder 與 I/O 契約，可沿用模組設定 |
| `rewrite_pdw_metadata` | 不重編指令，改寫名稱、狀態頁、既有暫存器表值／等筆數 Modbus 命令或移除表格 |
| `generate_pdw` | 舊的一／兩列等長 X→Y 相容介面；一般專案使用 `generate_project_pdw` |
| `get_pdw_artifact` | 下載新產生的 PDW |

`section_exports` 是選用的「PDW 單元名稱 → 同工作區 LDR 路徑」對照，見
[工具請求範例](pdw-format.md#populated-project-inspection)。
匯出檔須符合機型、CRC 和分區程式內容。核對成功後，`instruction_report.sections`
以 `boundaries: "matched_section_export"` 標記該分區。未支援的指令仍列入 `unknown_ranges`。
`label_directory.verified` 表示目錄或已知 CALL 目標通過核對，
`label_directory.supported_for_generation` 則指出目錄是否符合生成器的支援範圍。

直接生成省略 `template_path`，指定對應 profile，例如 `FBs-40MC-test27`，使用 v3.32 共用
空白預設值且無擴充模組。可嵌入分區、註解、狀態頁與限定具名副程式。
生成與 metadata 改寫的 `project_name` 省略時使用輸出檔名主體。
`status_pages`：省略／null 保留、`[]` 移除、清單替換；`tables`：省略／null 保留、
`[]` 移除；非空清單依 `template_name` 指定既有表格，以 `values`／`items` 編輯暫存器表，
或以 `commands` 編輯等筆數 Modbus 表格。清單替換全部表格，不會自動保留未列出的表格。
暫存器表保留地址與配置模式，支援動態／固定、帶符號 16／32-bit 值及逐項 CP950 註解。
`values` 保留原型態／註解，`items` 可明確指定。固定配置必須等於 word 長度，需修正時明確傳入
`allocation_size`。獨立輸出使用 `generate_register_table`，讀取使用 `inspect_register_table`；
參數與範例見 [TAB 文件](tab-format.md)。
metadata 改寫不接受分區或網路／元件註解重建；需要重建時使用專案生成工具。
`normalize_component_names=true` 僅正規化已確認一致的舊 FF padding，不能修復互相矛盾的文字。

範本與來源須在設定的 workspace 內，輸出建立新檔且不覆蓋來源。型號、profile、
`subprogram=true`、LBL／RTS／END、狀態頁座標與模式限制詳見 [PDW 格式](pdw-format.md)。
GUI／離線模型／實體 PLC 的證據須分開判讀，見 [驗證範圍](verification.md)。
