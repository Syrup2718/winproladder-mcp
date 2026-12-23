# 變更紀錄

**繁體中文** | [English](CHANGELOG.en.md)

本文件只保留對使用者有影響的版本變更。細部實作由 Git 歷史及自動測試追蹤；
涉及 `.ldr` 編碼時，仍會註明證據範圍，避免把單一 GUI 匯出樣本誤解為所有變體皆已驗證。

## 1.3.2 — 發布準備

- 新增 `generate_status_page` 與 `inspect_status_page`，支援獨立 `.spf` 監視頁的
  產生、離線檢查與 MCP 下載。首批限觀察到的 FBs-20MC header 及單頁格式；
  頁名、裝置、座標及顯示格式沿用 PDW status-page schema。新產物尚待 GUI 匯入確認。
- 檢查器分別回傳裝置參照與儲存顯示文字；生成介面固定使用 `0`／`OFF`，不寫入 PLC，
  尚未提供自訂儲存顯示值。原生匯出已確認 R300～R308 與 `101`～`109` 是分開的欄位。
- 工具數由 25 增至 27，維持 131 個 Common evidence keys，沒有新增執行期依賴。
- 同步各語系首頁、快速開始、功能／格式／驗證文件及發布流程；首頁加入演示影片。
- 公開發布閘門排除原生 `.spf` 檔，並縮短重複的 MCP schema 說明以保留既有大小限制。

## 1.3.1 — 2026-12-08

- `generate_project_pdw` 可省略 `template_path`，以 v3.32 共用空白預設值直接產生
  FBs-10MC／14MC／20MC／24MC／32MC／40MC／60MC 及 44MN；自行序列化容器與新 seed，
  不散布或讀取私人範本／遮罩。
- 保留既有範本模式與來源／lowered／輸出 bytes、I/O、writer、政策及 acceptance 檢查。
  可選用相容範本沿用既有設定；不支援的 CPU 仍拒絕。
- 八份直接生成的空白網路檔由使用者回報在 WinProLadder v3.32 開啟／顯示正常。
  本批尚無另存回讀、GUI 編譯或實機證據；20MC 共用初始化的推導依據見 PDW 文件。
- 統一中英文操作文件、驗證紀錄與發布說明；PDW 專案能力標示為已支援的限定範圍，
  舊 `generate_pdw` 另標為 legacy 相容介面。版本維持 25 個工具及 131 個 Common evidence keys。

## 1.3.0 — 2026-12-04

### PDW 專案

- 新增 `rewrite_pdw_metadata`，安全改寫專案名稱、成對狀態頁與既有等筆數 Modbus 命令，或明確移除表格。
  分區及網路／元件註解由 `generate_project_pdw` 生成；metadata 改寫保留無關註解與指令。
- 擴充 FBs-10MC／14MC／24MC／44MN 版面，沿用既有 20MC／32MC／40MC／60MC；
  10MC／14MC／24MC 的 profile 僅供 PDW，不冒用其他 CPU 的 LDR header。
- 支援既有 Modbus Master 表格的等筆數語意編輯，保留未知欄位；不支援任意表格種類或變更筆數。
- 新增具型別指令分析、未知範圍與註解矛盾診斷；具名副程式支援參數區塊複製、CALL、LBL、RTS 與標籤位置重建。
- 生成的專案名稱預設與輸出檔名相同，可明確指定；支援受限的舊元件名稱 padding 正規化。

### 原生指令與政策

- 擴充暫存器 PV 計時器、比較接 MOV、PID 暫存器取樣時間與連接式輸出、M-BUS Port 1–4、
  比較選擇／保持及多輸出的七日排程；有離線模型的形式加入對應回歸測試。
- 區別有意義的 M1952／M1957 硬體模式控制與無意義 M-to-M 複製；來源、lowered program 與輸出 bytes 的政策檢查持續生效。

### 驗證邊界

- 提供 25 個 MCP tools，維持 131 個 Common FUN evidence keys。
- 私有 GUI 測試涵蓋產生檔開啟、顯示及另存回讀：1,032 bytes 指令、副程式連結、狀態頁及通訊表格保持不變。
  GUI 移除隱含主程式 END 的註解並重排元件註解；另存新檔不自動更改內部專案名稱。
- 原始樣本、截圖與私人分析資料不散布。通用控制流程、未知編碼、其他表格形式與硬體執行不在已驗證範圍。
  PID、LCNV 與通訊指令未宣稱具完整離線執行模型，亦未宣稱實體 PLC 或離線 GUI 編譯驗證。

## 1.2.2 — 2026-12-01

### 相容性變更

- `modify_network` 現在必須提供完整 `io_contract`；`strict_writers` 預設為 `true`。
  舊呼叫需新增契約；需要允許重複普通線圈時，可明確設為 `false` 並檢查 `writer_policy`。
  修改後仍有未知網路時拒絕寫檔，`allow_unverified` 不會略過 I/O、writer 或工作區政策。

### 修正

- 修改網路的來源模型、lowered program 及實際輸出 bytes 都檢查 I/O 與 writer，
  並回報檢查結果和驗證警告；檢查失敗不產生檔案，來源不變。
- 修正離線模型遇到負除數時的商／餘數，以及無號運算負常數與暫存器解讀不一致。
- CMP／ZNCMP 停用時保留當前輸出，不再覆寫初始值或其他網路更新。

### 改善

- 精簡指南與指令查詢新增需求到原生 FUN 的用途對照；線性換算優先檢查 LCNV，
  遞增／遞減優先檢查原生 INC／DEC。移除矛盾舊說明與算術替代範例。
- 相接的偏移／縮放算術會提示檢查 LCNV；提示不自動重寫，也不證明語意等價。
  LCNV 仍需明確初始化的參數表，仍無離線執行模型，不可僅為通過模擬而替換指令。

仍提供 24 個工具與 131 個 Common FUN evidence keys。本版未新增 GUI 匯入、
另存再開啟或實體 PLC 驗證證據。

## 1.2.1 — 2026-11-24

### 修正

- 修正 FUN170～175 比較接點未能產生一般合法常數 operand 的問題。首段或串聯位置現在
  可使用 `0..32767` 常數 `Sb`，並可在有限離線模型中執行直接 R/D 比較鏈。FUN175 串聯
  常數形式有原生樣本；其他關係／位置沿用
  相同 F6 constant marker 與既有 opcode family，證據等級為 inferred。精確的
  `R100 > 0 AND R100 < 100 AND D1 = 1 -> Y0` 產物已由使用者確認 GUI 顯示正確；尚未完成
  GUI 另存再開啟或 PLC 實機驗證。

## 1.2.0 — 2026-11-23

### 修正

- `.ldr`／`.pdw` artifact 下載工具在檔案不存在時，現在回傳穩定的
  `ARTIFACT_NOT_FOUND` 結構化錯誤與 `written=false`，不再落入一般 MCP 例外。
- 元件註解的 `COMMENT` 現在會在寫檔前依 WinProLadder 限制檢查 CP950／Big5 編碼長度，
  超過 16 bytes 便拒絕；空白通常為 1 byte，中文字通常為 2 bytes。
- 修正 FUN8 MOV 有號 16 位元常數來源的編碼：使用者提供的 WinProLadder `MOV.ldr`
  匯出確認 4 組取樣 operand 使用 `F5AC`，而非先前推估的 `F6AC`。其他常數值沿用同一
  operand form 產生，尚未逐值取得 GUI 匯出或實體 PLC 執行證據。
- GUI 探測證實先前推導的 ADCNV `Pl=1` opcode 實際顯示為 FUN161P，FUN93D 非 HSC0 的
  selector bytes 則會改變 32-bit `S`。兩種錯誤形式均已從 schema 與 encoder 撤回，現在
  會在寫檔前拒絕；既有 ADCNV `Pl=0` 與 FUN93D `S=0/CN=HSC0/D=PV` 保持不變。

### 新增

- 新增 LDR 產生失敗診斷：八類 `generation_code`、pipeline stage、Network／operand、
  證據缺口、重試條件與驗證層級；成功時另回報既有 lowering 實際套用的安全恢復。
- 依使用者提供的 WinProLadder `private native export` 匯出，補上 FUN11 ADD 的暫存器 `Sb`
  編解碼，並讓 FUN8 MOV 與共用直接暫存器編碼可使用 OR 區 `R3904～R3967`。
  `R3904` 由 GUI 匯出錨定，其餘 OR 位址依同一位址公式延伸；新產生的變體仍需另行
  GUI 匯入與實體 PLC 驗證。
- 新增參數化 `generate_common_fun_ldr`，目前包含 131 個 Common evidence keys，沿用同一套
  Production codec、policy、I/O contract、CRC、解碼回讀與 writer 檢查；這個數字不代表
  131 個完整 FUN 或所有 operand/mode 均已支援。
- FUN11～14 支援有號 16 位元常數 `Sb`；負常數以及 FUN92 HSCTR 的 HSC1、HSC2、HSC3、
  HSTA 已由使用者確認可在 WinProLadder GUI 正確顯示。它們尚未完成 GUI 另存再開啟或
  PLC 實機驗證，非 HSC0 selector 仍要求明確 CPU profile。

## 1.1.1 — 2026-11-10

- compact 回應改為程式預設，並在能力、設計與 artifact 回應標示 `response_mode`；
  可用 `--full-responses` 明確要求完整內容。
- 驗證證據拆分為本次 artifact、既有 payload anchor 與實體 PLC 三個層級，移除容易
  誤讀的泛稱 `import_verified`。
- 產檔錯誤提供穩定錯誤碼與 `written=false`；同名檔案另提供建議名稱。
- 高階控制回報只列出該 recipe 實際參與編譯的欄位與假設；無 timer 時不再回傳
  timer 設定警語。
- 高階產生工具接受 `target_profile`；未指定時在精簡摘要前置顯示假設 profile，timer
  程式另標示時間基準尚未驗證。
- 將使用者提供的 FBs-32MC 回存樣本版面整合至 PDW 型號白名單，並對應既有
  `FBs-32MC-test30` Ladder profile；新增解析、重建及完整專案產生回歸測試。
- 修正 compact artifact 摘要漏掉 `.ldr` 巢狀驗證警告的問題；文字摘要、頂層結構化
  `warnings` 與 `validation.warnings` 現在一致，並加入含 arithmetic 警告的 stdio 回歸測試。
- 精簡 MCP server 全域 instructions，補齊工具用途、選用界線、參數語意與 output schema；
  完整 Ladder／Network IR schema 改由 `get_design_guide(detail=true)` 提供，避免在
  `tools/list` 重複大型 union，同時保留執行期 Pydantic 驗證。
- `inspect_rtc_snapshot` 改用具名且有範圍說明的 RTC register schema；設計指南也明確說明
  `detail` 預設值、完整範例與適用時機。
- 明確區分 PDW 新建與以既有範本另存修改的非覆寫流程，並改善工具間 shadowing 判斷所需的
  描述界線。
- 工作區稽核摘要分開顯示原始內容與本機產物的失效連結。
- 更新鎖定的 `certifi` 與 `PyJWT` 傳遞依賴，以修正已知安全公告。
- 將公開 MCP 介面由 22 項精簡為 19 項基礎工具：移除已被高階產生器取代的
  `create_ldr`、`create_start_stop`，並將指令族群列表合併到
  `get_instruction_capabilities`；加上 4 項實驗性 PDW 工具，目前共 23 項。

## 1.1.0 — 2026-11-05

- 新增實驗性 `.pdw` 檢查、範本生成與二進位下載，共提供 26 項 MCP 工具。
- 新增共用 Ladder 編譯器的可變長度 PDW 產生器，支援 FBs-20MC／40MC／60MC 本機範本。
- 支援主程式分區、區域／網路註解及 CP950／Big5 元件註解與說明。
- 支援保留、選用、排序及重複使用本機樣本已有的擴充模組紀錄；未知參數保持原樣。
- 寫檔前檢查來源、lowered program 與解碼後的實際輸出，保留 I/O、政策及 acceptance 檢查。
- 私人範本由使用者本機提供；repository 不包含私人 PDW 樣本或遮罩。
- 新增英文 README、英文功能總覽、英文使用文件及中英共用的 FUNC 支援表。

在 1.1.0 發布時，PDW 仍為實驗功能：24MC／32MC 已有樣本但尚未整合；FUNC199 僅不透明辨識，
流程控制生成、未知模組參數初始化及硬體相容性驗證尚未提供。
特定輸出已有使用者 GUI 開啟回報，不能推及所有新輸出；未完成實體 PLC 驗證。

## 1.0.0 — 2026-10-21

- 提供 WinProLadder `.ldr` 的產生、解析、分析、修改與二進位下載。
- 支援高階控制配方、順序控制、自訂 Ladder IR 與 22 項 MCP 工具。
- 寫檔前檢查 schema、I/O 契約、資源跨度、工作區政策及解碼後輸出。
- 新增 compact 能力查詢、acceptance 報告與嚴格 writer 檢查。
- 新增 CP950／Big5 元件註解 `.txt` 產生功能。
- 完成 Windows、macOS、Linux 安裝入口與鎖定依賴。
- 專案採用 MIT License，版權持有人為 syrup2718。
- 精簡公開範例，將測試專用 IR 移至測試 fixtures。

此版本的測試、靜態檢查與 MCP 整合均已通過。這些結果屬於離線驗證，
不代表所有輸出都已完成 WinProLadder GUI 匯入或實體 PLC 驗證。
