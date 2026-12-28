# 驗證範圍

**繁體中文** | [English](verification.en.md)

[文件索引](README.md) · [功能清單](project/FEATURES.md)

本專案分開記錄序列化、離線模型、WinProLadder GUI 與實體 PLC 驗證。任何一層通過都
不會自動證明下一層。

| 層級 | 公開專案確認內容 | 不代表 |
| --- | --- | --- |
| Schema／政策 | IR、I/O contract、writer 與 workspace policy 合法 | WinProLadder 會接受檔案 |
| 容器與編碼 | framing、CRC、解碼回讀及參數語意一致 | 指令在 PLC 上執行正確 |
| 離線模型 | 支援子集的 acceptance case 通過 | 完整 PLC scan 或硬體語意 |
| GUI 顯示 | 特定產物由使用者在 GUI 開啟並顯示 | 另存再開啟或所有參數變體 |
| GUI round-trip | 特定產物另存並重新開啟 | 實體 PLC 行為 |
| PLC | 指定機型與現場條件的實測 | 未測組合或其他 CPU |

## 公開測試與私有證據

公開測試只使用合成或由本專案程式化產生的資料，涵蓋 CRC、容器往返、Common FUN
參數化生成、解碼語意、MCP stdio、ResourceLink 與安全拒絕。原始 WinProLadder 匯出、
客戶檔案、GUI 截圖、手冊及 native byte-anchor suite 保存在 repository 外，不是安裝、
執行或公開測試的依賴。

`sample-backed` 只表示該形式曾與私有原生匯出比對；`inferred` 表示依已知編碼規則延伸；
`GUI display verified` 只涵蓋特定產物的顯示。除非另有明確紀錄，本專案不宣稱 GUI
round-trip 或 PLC verified。

目前私有驗證紀錄涵蓋 **131 個 Common evidence keys** 的至少一個代表 form，均曾由
WinProLadder GUI 顯示；這不是 131 個不同 FUN 編號，也不涵蓋每一種合法參數。尚無公開
證據可宣稱這些產物完成 GUI 另存再開啟，亦無實體 PLC 執行驗證。

精確支援範圍請看 [FUNC 支援表](supported-functions.md)，並以執行中的
`get_instruction_capabilities` 回應為準。

## v1.3.4 原生匯出與 PDW 檢查

公開合成測試涵蓋含 CP950 網路註解的 LDR 回讀、損壞註解拒絕、分區匯出比對、
未知網路後的已知指令辨識，以及 CALL slot 與目標標籤的對照。本版新增項目屬離線檔案
與編碼檢查，尚無 GUI 匯入、另存回讀、GUI 編譯或實體 PLC 測試。發布驗證數字見
[1.3.4 發布說明](project/RELEASE_NOTES_1.3.4.md)。

## v1.3.0 PDW GUI 驗證

另有一份 FBs-40MC 測試專案經使用者在 WinProLadder 開啟、檢視並另存，
再由 MCP 離線回讀比對。1,032 bytes 指令、兩個副程式連結、兩張狀態頁、
11 筆 Modbus 命令及元件註解內容保持一致；GUI 移除隱含主程式 END 的註解，
並重排元件註解。另存新檔保留內部專案名稱，MCP 生成時則明確設定名稱。

涵蓋暫存器 PV 計時器、六種比較接 MOV、PID 接線形式、LCNV Md=0/L=1、
M-BUS Port 1–4、M1952／M1957 控制及週排程多輸出。原始檔與截圖留在 Git 外。
這不會把前述 131 個 Common evidence keys 全部升級為 GUI round-trip verified，
也不代表 GUI 編譯、實體 PLC 或 PID／LCNV／通訊數值行為已驗證。

## v1.3.1 無範本 PDW 驗證

2026-12-08，使用者回報直接生成的 FBs-10MC／14MC／20MC／24MC／32MC／40MC／60MC
及 44MN 八份空白網路測試檔，在 WinProLadder v3.32 開啟／顯示正常。這是這批檔案的
使用者 GUI 顯示回報；尚未取得本批另存回讀檔案，亦未進行 GUI 編譯或實體 PLC 測試。

離線比對涵蓋既有原生檔的檔頭、非程式初始欄位、次記憶體與設定紀錄；20MC 的空白
初始化依已有程式的原生專案及共用初始化流程推導。編碼使用新 seed，不複製私人遮罩。
公開測試逐機型檢查原生讀取算法與 acceptance，另檢查註解、狀態頁、副程式標籤、
MCP 下載、政策與拒絕覆寫。這些檢查不涵蓋所有合法指令、參數、模組或硬體設定。

## v1.3.2 SPF 監視頁驗證

使用者提供的兩份 FBs-20MC 原生匯出確認單頁 `.spf` 的 CP950 名稱、三欄座標、
R300～R308 地址及儲存文字 `0`／`101`～`109`。地址與儲存值是分開的欄位。
原生匯出程式觀察另確認 record 的兩個 trailer bytes 未初始化，不能當作內容 checksum。

公開合成測試驗證已知 header、record 長度、footer、顯示格式、原始 bytes 保留、
反例、安全路徑、不覆寫與實際 stdio MCP 下載。生成前後的 typed page 必須一致；
目前 MCP 生成介面使用 `0`／`OFF`，沒有自訂儲存顯示值參數。

這些是離線結構與欄位證據，不構成新產物的 GUI 匯入／另存回讀或實體 PLC 證據。
監視頁沒有 Ladder 執行，MCP simulation 不適用。其他 CPU、多頁或未知 flags 不在支援範圍，
不因既有 PDW 狀態頁支援而自動開放；詳見 [SPF 範圍](spf-format.md)。

## TAB 暫存器表 GUI 顯示驗證

2026-12-23，使用者提供四份生成 TAB 的 WinProLadder 畫面：動態 16-bit、固定混合
16/32-bit（6 words）、動態 32-bit（8 words）及 R3836–R3839 尾端固定 4 words。
資料、型態、中文註解、配置與地址皆符合預期，包括 32767、65535、65536、2147483647
等邊界值。動態表顯示容量 2840／1840、資料長度 4／8 words；固定表設定與資料長度
分別為 6／4 words。

| 生成檔 | 配置／word 範圍 | SHA-256 |
| --- | --- | --- |
| `01_dynamic16.tab` | 動態；R1000–R1003 | `1f541216c7ad81c57029607a22f4cb7fdbe9ea3de32aa5152c318977325bb796` |
| `02_fixed_mixed6.tab` | 固定 6；R1200–R1205 | `469e3fd9c053db4f7bbcfd33a496c1802f501063dd08991e2545b3c16ba98ecd` |
| `03_dynamic32.tab` | 動態；R2000–R2007 | `d57f864b851581d91380558a91565353567b707389cef28fa6be94cce69e4589` |
| `04_fixed_bank_end4.tab` | 固定 4；R3836–R3839 | `bcd649d99b3a837567509192d912dcb0a197612c55d5f5a9d8a1e3ddd54b0a12` |
| `05_all_four_tables_20261223_142036_003107.tab` | 前四張表，保留原順序 | `1e2eae0c1cbdd21b8e8cca605d0e1b5900dae035fa990dd2646dfa8d5caf9cdd` |

這些是使用者 GUI 匯入／顯示證據。後續提供的三表 `w.tab` 中，動態 16-bit 與固定混合
16/32-bit 兩張表的 record bytes 與原測試檔完全一致，已確認這兩張表的原生匯出回讀。
使用者亦確認四表合併檔匯入／顯示正常，此項為文字回報。
其餘兩張表與合併檔尚無另存匯出比較，亦未進行 PLC 實機驗證。表檔不執行 Ladder，
MCP simulation 不適用。原始截圖及匯出留在 Git 外。

原生多表匯出 `w.tab` 的 SHA-256 為
`a22b9d1b7c7e6d86570d6f39fa83d268d19643b59b6f65573c2cc7d08f78f4c1`，依序包含
`test`、`測試_固定混合`、`測試_動態16`。後兩張表分別對應 02／01 的完整 record bytes；
檔頭、表順序、配置、註解與型態亦經重新編碼比對。這不擴張為全部四張或合併檔已完成
另存回讀。TAB 格式與顯示欄位見 [TAB 文件](tab-format.md)。

## 6NTC／24MA 與負數表

2026-12-24，使用者對下列三份生成物文字回報「都可以用」。本批記為使用者 GUI
使用確認，沒有另外取得 GUI 編譯、另存後回讀或實體 PLC 測試結果。

| 生成物 / Artifact | 範圍 / Scope | SHA-256 |
| --- | --- | --- |
| `6NTC_24MA_MLC.ldr` | 24MA；MOV＋六通道 MLC | `aa2e0c3c7da2add3c3bd47b0acfab434635ec01cbfb1d8e8b6a3ad8873878eb3` |
| `6NTC_24MA_with_module.pdw` | 原生 24MA 範本；保留 6NTC 模組與雙校正表 | `65795a607df619c58715f1ee2b066acbb7560f363849ce86045282552e6d3ba1` |
| `fixed_negative_9words.tab` | 固定 9 words；混合 16／32-bit 負數 | `0904875366ff4246d0c14b41803c0269a0a85f4471d8d453d7cb42fa7a78bffc` |

PDW 重編譯保留原生 24MA 的 256-byte 檔頭及完整 76-byte 6NTC 模組紀錄，程式由
4 bytes 改為 30 bytes；兩張表共 400 個校正值與已核對的原生表記錄一致。
編譯經來源／lowered／實際輸出回讀、政策、I/O／writer、checksum 與 MCP 二進位交付檢查。
24MA 仍須原生範本；無範本初始化沒有因此開放。

固定混合負數表包含 16-bit 的 -1、-500、-32768 及 32-bit 的 -1、-65536、-2147483648。
其結構由已知固定配置及 signed cells 組合推導；此確切產物現在另有 GUI 使用確認，
不把所有新參數組合自動標為 GUI verified。`signed=true` 的固定全 16-bit 模式另有
原生 200-word 表記錄的逐 byte 重建證據。

MLC 尚無 MCP 掃描執行模型，這批沒有完整 execution acceptance 或 PLC 執行證據。
模組參數以原樣保留，尚未逐欄解碼；原始範本、手冊、試算表及生成物保存在 Git 外。
使用流程見 [6NTC 指南](6ntc.md)，負數格式與越界修正見 [TAB 文件](tab-format.md)。
