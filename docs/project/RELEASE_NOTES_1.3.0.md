# WinProLadder MCP v1.3.0

## 繁體中文

本版完善已支援範圍內的 PDW 離線工作流程：讀取與指令分析、依本機範本生成、
專案名稱、分區與中文註解、狀態頁、既有 Modbus Master 表格欄位編輯，
以及參數複製加具名副程式呼叫。提供 25 個 MCP tools，Common FUN evidence keys 維持 131 個。

新增 `rewrite_pdw_metadata`；既有呼叫可省略新選項以保留對應資料。
生成時內部專案名稱預設為輸出檔名，或採用明確指定的 `project_name`。
CPU 版面包含 FBs-10MC／14MC／20MC／24MC／32MC／40MC／60MC 與 44MN，
須提供相容本機範本；10MC／14MC／24MC 尚無已驗證 LDR header，僅支援 PDW。

擴充暫存器 PV 計時器、比較接 MOV、PID 取樣時間與接線形式、M-BUS Port 1–4、
比較選擇／保持、七日排程多輸出及有實際硬體意義的 M1952／M1957 控制。
無意義的 M-to-M 複製及隱藏 helper 仍受政策拒絕。

使用者在 WinProLadder 開啟、檢視並另存的測試專案，其 1,032 bytes 指令、
兩個副程式連結、狀態頁、通訊表格及元件註解內容均保持一致。
GUI 會移除隱含主程式 END 的註解、重排元件註解，另存時保留原內部專案名稱。
這是限定形式的 GUI 證據；沒有宣稱所有 CPU／版本／指令、GUI 編譯或實體 PLC 驗證。

一般控制流程、未知編碼、任意表格種類／筆數變更仍受限制。
PID、LCNV、通訊指令沒有完整離線執行模型；未知設定只保留，不推定硬體語意。
原始樣本、私人範本、截圖與研究資料不隨版本散布。

## English

Version 1.3.0 extends the supported offline PDW workflow: typed inspection, local-template
project generation, names, sections, CP950 comments, status pages, existing Modbus Master
command-field edits and parameter-copy/named-call subprograms. It exposes 25 MCP tools
and retains 131 Common FUN evidence keys.

The new `rewrite_pdw_metadata` tool preserves program bytes. Optional generation fields
retain corresponding template data when omitted. Project titles default to output filename
stems unless `project_name` is explicit. Sampled CPU layouts cover FBs-10MC/14MC/20MC/24MC/
32MC/40MC/60MC and 44MN; 10MC/14MC/24MC are PDW-only without verified LDR headers.

Native extensions include register-PV timers, comparison-to-MOV, PID interval/wiring forms,
M-BUS ports 1–4, comparison selection/holding, multi-output weekly schedules and meaningful
M1952/M1957 hardware-mode controls. Meaningless relay copies and hidden helpers remain rejected.

Private user-operated WinProLadder checks confirm opening, display and saving of a test
project without changing its 1,032 instruction bytes, two subprogram links, status pages,
communication tables or component-comment contents. The GUI removes an implicit main-END
comment, sorts component comments and retains the internal title during Save As.
These checks do not establish universal CPU/version/instruction compatibility, GUI compilation
or physical PLC execution. General control flow, unknown encodings and arbitrary table
kinds/count changes remain restricted; PID, LCNV and communication lack complete offline models.
Original samples, templates, screenshots and private research are not distributed.
