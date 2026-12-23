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
等邊界值。確切檔名及 SHA-256 見 [TAB GUI 證據](tab-format.md#已確認的-gui-顯示--confirmed-gui-display)。

這些是使用者 GUI 匯入／顯示證據。後續提供的三表 `w.tab` 中，動態 16-bit 與固定混合
16/32-bit 兩張表的 record bytes 與原測試檔完全一致，已確認這兩張表的原生匯出回讀。
使用者亦確認四表合併檔（SHA-256 見 TAB 文件）匯入／顯示正常，此項為文字回報。
其餘兩張表與合併檔尚無另存匯出比較，亦未進行 PLC 實機驗證。表檔不執行 Ladder，
MCP simulation 不適用。原始截圖及匯出留在 Git 外。
