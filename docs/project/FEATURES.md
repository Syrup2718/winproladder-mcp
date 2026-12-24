# 功能總覽

**繁體中文** | [English](FEATURES.en.md)

[首頁](../../README.md) · [快速開始](../quickstart.md) · [參數參考](../reference.md)

本頁說明目前原始碼的公開能力與邊界。精確 schema 與個別指令限制請查詢 MCP 的
`get_capabilities` 和 `get_instruction_capabilities`；後者未指定 family 時會列出族群。

v1.3.2 新增獨立 `.spf` 監視頁及單／多表 `.tab` 生成與檢查，均限 FBs-20MC 已知 header。
SPF 每檔一頁，TAB 每檔 1～100 張表。表格支援動態／固定配置、非負 16／32-bit 值及
CP950 註解；檔案儲存值與 PLC 即時值分開。詳見 [SPF](../spf-format.md) 與 [TAB](../tab-format.md)。

自 v1.3.1 起支援 FBs-10MC／14MC／20MC／24MC／32MC／40MC／60MC 及 44MN 無範本直接生成：
省略 `template_path` 並使用對應 profile，自行建立 v3.32 共用空白設定與編碼 seed，
不需安裝 WinProLadder 或提供私人範本。需要沿用既有設定時可提供相容本機範本。

同時保留檢查、專案名稱、分區、中文註解、狀態頁、既有通訊表格欄位與具名副程式功能。
暫存器表可依範本更新非負 16／32-bit 值與註解，並直接產生動態／固定配置 `.tab`；
固定全 16-bit 表支援帶符號顯示，動態混合 16/32-bit 表另支援負值（尚未發布）；固定配置需與 word 長度一致。限制見 [TAB 文件](../tab-format.md)。
八份直接生成的空白網路檔已有使用者 GUI 開啟／顯示確認；另存回讀與實機證據另行記錄。
副程式僅限參數區塊複製加具名呼叫形式；一般控制流程與 FUNC199 仍有限制。
詳見 [PDW 範圍](../pdw-format.md)與 [驗證紀錄](../verification.md)。

尚未發布的來源更新另支援原生 FBs-24MA 範本重編譯，保留既有模組與設定；
24MA 不提供無範本初始化。固定混合 16/32-bit 負數表可依已知結構組合生成，
特定 9-word 表與 24MA／6NTC 產物已有使用者 GUI 確認；新變體及實機仍需另驗。

## 產出內容

| 產物 | 用途 |
| --- | --- |
| `.ldr` | WinProLadder 階梯圖檔案 |
| `.pdw` | 已支援 FBs 機型直接生成或本機範本生成，含分區、註解及模組紀錄 |
| `.spf` | 獨立監視頁；`generate_status_page` 產生、`inspect_status_page` 檢查，見 [SPF 範圍](../spf-format.md) |
| `.tab` | 獨立單／多表暫存器資料；`generate_register_table` 產生、`inspect_register_table` 檢查 |
| `.ldr.design.json` | 高階產生器的設計、假設與元件配置 |
| `.txt` | 使用者明確要求時產生的元件註解表 |

元件註解檔固定使用 `REF`、`COMMENT`、`DESCRIPTION` 三欄，Tab 分隔、CRLF 換行及 CP950／Big5 編碼；`COMMENT` 編碼後最多 16 bytes（空白 1 byte，一般中文字 2 bytes）。

## 產生方式

| 類型 | 適合情境 |
| --- | --- |
| 單一控制配方 | 啟停、SET/RESET、切換、邊沿、延遲、脈衝、計數、正反轉、星三角 |
| 順序控制 | 最多 16 步，支援普通 T、FUN87 暫停續跑或明確指定的外部脈波 |
| 系統組合 | 最多 24 個彼此獨立的控制配方，自動配置內部資源 |
| 常用 FUN 組合 | 參數化搬移、整數運算、邏輯、比較、轉換、Timer/Counter 與 PID；每項一個網路並記錄證據等級 |
| 自訂 Ladder IR | 布林條件、Timer/Counter、暫存器及已支援的原生 FUNC |

所有 Ladder 產生工具都要求明確的 `io_contract`。MCP 不會自行新增 X/Y、外部時脈或現場接線。

## 原生指令支援

目前支援的形式分布於下列家族：

| 家族 | FUNC 範圍與範例 |
| --- | --- |
| 基本控制 | MC/MCE、DIFU/DIFD、UDCTR、MOV、TOGG |
| 整數與比較 | FUN11～37，加減乘除、CMP、BCD/BIN、PID、區間比較 |
| 位元與資料轉換 | FUN40～65，位元／byte／nibble 操作、移位、Gray、ASCII、時間轉換 |
| 流程與周邊 | FOR/NEXT、IMDIO、鍵盤、七段顯示、PWM、速度偵測 |
| 計時與硬體功能 | FUN86～98，積算計時、WDT、HSC、RAMP；部分功能僅編碼 |
| 表格與矩陣 | FUN100～130，搬移、搜尋、QUEUE/STACK、矩陣運算 |
| 記憶體與狀態 | FUN160～162、190 |
| 比較接點與浮點 | FUN170～175、200～220 |

「支援」只代表列出的 operand 與模式已有編解碼或模型。未列出的 D/P、間接定址、CPU 專用形式及其他運算元組合不會自動視為可用。已支援帶參數區塊複製及明確副程式分區的具名 CALL；一般 CALL／JMP 形式仍受限制。

已支援的編號與主要狀態見 [FUNC 支援表](../supported-functions.md)。精確 operand、模式與證據狀態請查詢 `get_instruction_capabilities`。

## 讀取與分析

- 檢查 `.ldr` 結構、CRC、原始 payload 與檔頭。
- 以顯示順序解碼可辨識的網路，未知記錄保留為 opaque。
- 列出元件讀寫、Timer 設定、重複 writer 及資源範圍。
- 比較兩份 `.ldr` 的新增、刪除與替換網路。
- 修改或匯出時一律建立新檔，不覆寫來源。

## 安全與品質檢查

- 僅允許需求中宣告的實體 X/Y。
- 禁止無意義的 M→M relay copies、冗餘中繼與自動 relay helpers。
- 允許 M 控制原生 function，並由 function 產生 M 結果或狀態。
- 高階工具預設拒絕跨網路重複 normal coil writer。
- 寫檔前檢查來源、lowered program 及解碼後輸出。
- acceptance 失敗時不建立檔案；可用 `require_acceptance=true` 強制要求案例。
- 產生失敗提供八類 `generation_code`、pipeline stage、Network／operand、證據缺口與安全
  重試條件；只自動套用既有、已驗證的 IR 正規化與 lowering。

工作區規則由 `.winproladder-policy.json` 控制，本儲存庫預設啟用嚴格政策。

## MCP 工具

目前原始碼提供 29 個工具，分為七組：

- 產生：`generate_common_fun_ldr`、`generate_control_ldr`、`generate_sequence_ldr`、`generate_system_ldr`、`generate_ldr`、`generate_component_comments`
- 驗證：`validate_ladder`、`simulate_ladder`
- 監視頁：`generate_status_page`、`inspect_status_page`
- 暫存器表：`generate_register_table`、`inspect_register_table`，交付獨立 `.tab`
- PDW：`inspect_pdw`、`rewrite_pdw_metadata`、`generate_pdw`、`generate_project_pdw`、`get_pdw_artifact`
- 讀取與修改：`inspect_ldr`、`read_ldr`、`analyze_ldr`、`compare_ldr`、`modify_network`、`export_ldr`、`get_ldr_artifact`
- 說明與查詢：`get_capabilities`、`get_design_guide`、`get_instruction_capabilities`、`get_manual_reference`、`inspect_rtc_snapshot`

詳細參數與選用方式見 [Agent 操作指南](../agent-guide.md)。

## 已知限制

- 不是完整 PLC 模擬器；只有列出的布林、數值、Timer/Counter 與部分原生功能具模型。
- 不操作 WinProLadder GUI，也不連線、下載或控制 PLC。
- `.ldr` 無法完整證明目標工程的 CPU、時間基準及硬體配置。
- 部分指令只支援特定樣本形式、只解析或只編碼。
- 元件註解是獨立 `.txt`，不會嵌入 `.ldr`。

公開測試使用合成與程式化生成的 fixtures。原始 WinProLadder 匯出、GUI 截圖和完整
byte-anchor regression suite 不隨 repository 發布；驗證層級見[驗證說明](../verification.md)。
