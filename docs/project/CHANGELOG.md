# 變更紀錄

**繁體中文** | [English](CHANGELOG.en.md)

本文件只保留對使用者有影響的版本變更。細部實作由 Git 歷史及自動測試追蹤；
涉及 `.ldr` 編碼時，仍會註明證據範圍，避免把單一 GUI 匯出樣本誤解為所有變體皆已驗證。

## Unreleased

### 新增 / Added

- `get_design_guide(schema=...)` 可單獨查詢 Ladder、常用 FUN 或 PDW 狀態頁 schema；回傳工具清單時省略自動產生的重複標題。

## 1.3.5 — 2026-12-29

### 新增 / Added

- **PDW 局部改寫**：`patch_pdw_section` 用相符的原生 LDR 核對邊界，在原位替換已解碼的主程式網路，並可附加具名副程式，配置與核對新 CALL 的目標。原有區段位址和呼叫目標會保留。
- **原生 PID 回讀**：支援取樣的運轉條件複合網路，回讀 PID 的模式、參數區、工作區及接續的輸出 MOV。
- **條件式 CALL**：`patch_pdw_section` 支援在主程式以單一暫存器等值比較啟用新副程式。回讀檢查會核對條件、CALL 槽位與標籤位址，並驗證原有呼叫目標保留。合成測試涵蓋等值呼叫與巢狀回讀。
- **原生 MOV 與線圈回讀**：支援已驗證的單一等值比較接 MOV 和相連普通線圈，可在局部改寫時原樣重編碼。

### 變更 / Changed

- **短參數傳送**：新局部改寫採 MOV 加一般 CALL 傳遞一至兩字，BT_M 用於三字以上。

## 1.3.4 — 2026-12-28

### 新增 / Added

- **PDW 分區核對**：`inspect_pdw` 新增選用的 `section_exports`，以相符的原生 LDR 匯出核對網路邊界，並辨識未知網路後方的已支援指令。
- **副程式呼叫檢查**：核對原生 RTC 週碼 CALL 與取樣的無條件標籤 `8` CALL。報告分別標示呼叫目標驗證與標籤目錄的生成支援。

### 變更 / Changed

- **發布流程**：版號由單一來源管理，發布閘門在同一輪測試產生摘要，並可用中英文變更紀錄與驗收結果建立發布說明。

### 修正 / Fixed

- **FBs-20MC 原生 LDR 匯出**：讀取含長度前綴 CP950 網路註解的記錄，驗證 CRC 並保留原始資料；此匯出變體維持唯讀。

## 1.3.3 — 2026-12-24

### 新增 / Added

- **一行更新**：Git 安裝可執行 `update.ps1`／`update.sh`，同步 main、鎖定依賴與 MCP 自檢，
  保留既有工作區及 client 設定；本機修改或版本分歧會停止更新。
- **帶符號暫存器表**：動態／固定表支援 16-bit -32768～32767 與 32-bit -2147483648～2147483647，
  含混合位寬、配置與 CP950 註解；固定全 16-bit 可使用既有帶符號顯示模式。
- **FBs-24MA**：支援檢查、保留程式的 metadata 編輯及依原生範本重編譯；無範本初始化仍未開放。
- **6NTC 指南**：整理六通道 MLC、校正表、範本與模組組態邊界；模組參數維持原樣保留。

### 變更 / Changed

- **文件導覽**：精簡三語首頁，統一功能與操作說明；版本差異集中於 changelog，
  TAB 測試檔與 hashes 集中於驗證紀錄，補齊 Git／ZIP 安裝更新入口。
- **驗證紀錄**：使用者已確認特定 24MA LDR／帶 6NTC 模組 PDW／固定 9-word 混合負數 TAB 可用。
  確切 hashes 與證據層級記入驗證文件；未擴張為所有變體、另存回讀、GUI 編譯或實體 PLC 驗證。
- **發布文件**：固定中英文 Release 範本與分類順序，歷史版本同步整理；Release title 只保留版本號。

### 修正 / Fixed

- **Codex 安裝設定**：包含 emoji 等非 BMP 字元的 Python／工作區路徑改用合法 TOML Unicode
  escape，並維持 ASCII 輸出以相容舊版 Windows 終端。
- **PDW 指令檢查**：通訊埠註解只比對所屬指令，避免跨網路誤報；遞迴保護後完整解碼時，
  不再回報不存在的 0-byte 未知區段。
- **位寬不符**：來源資料超出宣告位寬時保留原始內容並回報警告，須明確以 items 修正型態，避免靜默截值。
- **能力與來源識別**：能力清單區分 24MA 範本與八種無範本機型；Git worktree 與 packed refs 正確識別為來源 checkout。

升級步驟、支援限制與驗證結果見 [v1.3.3 發布說明](RELEASE_NOTES_1.3.3.md)。

## 1.3.2 — 2026-12-23

### 新增 / Added

- 新增 SPF 監視頁產生／檢查，以及單／多表 TAB 產生／檢查，MCP 工具由 25 個增至 **29 個**。
- TAB 支援每檔 1～100 張表、動態／固定配置、非負 16／32-bit 值與 CP950 多行註解。
  固定配置須等於 word 長度；既有單表物件呼叫仍可使用。
- 既有 PDW 暫存器表支援保留型態／註解改值、明確指定 items 與固定配置修正，保留原程式、兩塊記憶體及無關記錄。

### 變更 / Changed

- 精簡 MCP 描述的多餘縮排及重複 schema titles，保留說明、約束、大小限制及所有驗證閘門。
- 同步三語首頁及中英文使用／格式／驗證文件，影片預覽改用高解析 16:9 縮圖。
- main push 可自動更新 TDQS 報告與徽章，需設定 API key 及 bot 回寫權限。

本版維持 131 個 Common FUN evidence keys，無新增執行期依賴。
SPF／TAB 使用已觀察到的 FBs-20MC header；不連線 PLC。從零新增 PDW 表格仍不支援。
完整支援限制、GUI 證據與發布驗證結果見 [v1.3.2 發布說明](RELEASE_NOTES_1.3.2.md)。

## 1.3.1 — 2026-12-08

本版讓 `generate_project_pdw` 可直接建立八種 FBs 專案，不再必須提供範本。

### 新增 / Added

- **無範本 PDW**：省略 `template_path`，提供完整 Ladder IR、對應 profile 與 I/O 契約，即可生成 FBs-10MC／14MC／20MC／24MC／32MC／40MC／60MC 及 44MN。
- **原生初始化**：自行序列化檔頭、名稱、初始記憶體與設定並產生新 seed；執行時不需 WinProLadder 或私人範本／遮罩。
- **產檔檢查**：沿用共用編譯器及來源／lowered／輸出 bytes 的政策、I/O、writer、acceptance 檢查；合成測試涵蓋八種機型、獨立讀取算法、註解、狀態頁、副程式標籤、交付及拒絕／不覆寫。

### 變更 / Changed

- **文件與能力**：同步中英文操作、驗證與發布說明；舊 `generate_pdw` 標為 legacy 相容介面。

升級要求、已知限制與歷史驗證見 [v1.3.1 發布說明](RELEASE_NOTES_1.3.1.md)。

## 1.3.0 — 2026-12-04

本版擴充 PDW 專案與原生指令工作流程，共 25 個 MCP 工具。

### 新增 / Added

- **Metadata 改寫**：新增 `rewrite_pdw_metadata`，可改專案名稱、成對狀態頁、既有等筆數 Modbus Master 命令，或明確移除表格；保留程式與無關資料。
- **PDW 型號**：整合 FBs-10MC／14MC／24MC／44MN 與既有 20MC／32MC／40MC／60MC 範本版面。
- **分析與副程式**：提供具型別指令分析、未知範圍／註解矛盾診斷，以及參數複製、CALL／LBL／RTS 具名副程式與連結位置重建。
- **原生指令**：擴充暫存器 PV 計時器、比較接 MOV、PID 取樣／接線、M-BUS Port 1–4、比較選擇／保持、多輸出七日排程；有離線模型的形式加入回歸檢查。

### 變更 / Changed

- **專案名稱**：預設使用輸出檔名，可明確指定 `project_name`；省略新選項時保留對應範本資料，並支援受限舊元件名稱 padding 正規化。
- **硬體控制政策**：允許具實際硬體意義的 M1952／M1957 模式控制，持續拒絕無意義 M-to-M 複製及隱藏 helper，來源／lowered／輸出檢查保留。

升級要求、已知限制與歷史驗證見 [v1.3.0 發布說明](RELEASE_NOTES_1.3.0.md)。

## 1.2.2 — 2026-12-01

本版修正網路修改的安全檢查與離線模型，並改善原生 FUN 選用引導。

### 變更 / Changed

- **修改契約**：`modify_network` 必須提供完整 `io_contract`，`strict_writers` 預設改為 `true`；未知網路保留時拒絕寫檔。
- **原生 FUN 引導**：指南與查詢提供需求對照，優先檢查 LCNV、INC／DEC；相接的偏移／縮放算術提供 LCNV 提示，不自動重寫或宣稱語意等價。

### 修正 / Fixed

- **編輯驗證**：來源、lowered program 及實際輸出 bytes 都檢查 I/O／writer；失敗不產檔，來源保留。
- **整數模擬**：修正負除數的商／餘數，以及無號運算負常數的 16-bit 解讀。
- **比較停用**：CMP／ZNCMP 停用時保留目前輸出，不覆寫初始值或其他網路的更新。

升級要求、已知限制與歷史驗證見 [v1.2.2 發布說明](RELEASE_NOTES_1.2.2.md)。

## 1.2.1 — 2026-11-24

本版修正 FUN170～175 比較接點的常數 operand，工具數維持 24 個。

### 修正 / Fixed

- **比較常數**：FUN170～175 的首段及串聯位置可接受 0～32767 常數 `Sb`，涵蓋六種有號 16-bit 關係，不再拒絕一般合法常數。
- **直接比較鏈**：可直接產生 `R100 > 0 AND R100 < 100 AND D1 = 1 -> Y0`，不以 helper 暫存器或 FUN37 ZNCMP 取代；有限離線模型可執行直接 R/D 比較鏈。

升級要求、已知限制與歷史驗證見 [v1.2.1 發布說明](RELEASE_NOTES_1.2.1.md)。

## 1.2.0 — 2026-11-23

本版新增參數化 Common FUN 產生器與結構化診斷，共 24 個 MCP 工具。

### 新增 / Added

- **Common FUN 產生器**：新增 `generate_common_fun_ldr`，支援 131 個 evidence keys，沿用 Production codec、政策、I/O、CRC、輸出回讀與 writer 檢查。
- **產檔診斷**：回報八類 `generation_code`、pipeline stage、網路／operand、證據缺口、重試條件與驗證層級；成功回報已套用的安全恢復。
- **Operand 支援**：FUN11～14 支援有號 16-bit 常數 `Sb`；FUN11 ADD 支援取樣的直接暫存器 `Sb`。FUN8 MOV 與共用直接暫存器 codec 支援 OR 區 R3904～R3967。
- **高速計數器**：FUN92 HSCTR 支援 HSC1、HSC2、HSC3、HSTA，非 HSC0 形式須明確指定相容 CPU profile。
- **公開發布閘門**：檢查受限證據路徑、常見憑證與私人路徑，再執行完整驗證；公開測試不依賴私人證據。

### 修正 / Fixed

- **MOV 常數**：依原生匯出修正 FUN8 MOV 有號 16-bit 常數來源 opcode；四組取樣 operand 支持 `F5AC`。
- **不成立的編碼形式**：撤回 ADCNV `Pl=1` 與 FUN93D 非 HSC0 推定形式，寫檔前拒絕；前者 GUI 顯示為 FUN161P，後者改變 32-bit 來源值。已取樣的 ADCNV `Pl=0` 與 FUN93D HSC0 形式保留。
- **下載錯誤**：檔案不存在時回傳 `ARTIFACT_NOT_FOUND` 及 `written=false`，避免一般 MCP 例外。
- **元件註解**：寫檔前檢查 `COMMENT` 不超過 16 bytes CP950／Big5 長度。

升級要求、已知限制與歷史驗證見 [v1.2.0 發布說明](RELEASE_NOTES_1.2.0.md)。

## 1.1.1 — 2026-11-10

本版統一精簡回應、驗證證據及工具界線，並整合 FBs-32MC PDW。

### 新增 / Added

- **PDW 型號**：整合 FBs-32MC 回存樣本版面，對應 `FBs-32MC-test30`，加入解析、重建與專案產生回歸檢查。
- **診斷與 profile**：產檔失敗提供穩定錯誤碼、`written=false` 及同名建議名稱；高階產生接受 `target_profile`，顯示實際 recipe 欄位、假設 profile 與適用的 timer 警告。

### 變更 / Changed

- **回應預設**：預設採 compact 並標示 `response_mode`；以 `--full-responses` 取得完整回應。
- **證據分級**：區分本次 artifact、既有 payload anchor 與實體 PLC 證據，取代含糊的 `import_verified`。
- **Schema 與說明**：精簡全域 instructions 及 `tools/list`；完整 Ladder／Network schema 改由 `get_design_guide(detail=true)` 提供，執行期 Pydantic 驗證保留。RTC schema 加入具名範圍，PDW 新建／另存與工具選用界線更清楚。
- **工作區稽核**：分開回報原始內容與本機產物的失效連結。

### 移除 / Removed

- **舊工具**：移除 `create_ldr`、`create_start_stop`，改用高階產生器；指令族群列表併入 `get_instruction_capabilities`。介面整理後為 19 個基礎工具加 4 個實驗性 PDW 工具，共 **23 個**。

### 修正 / Fixed

- **驗證警告**：修正 compact artifact 漏掉巢狀 LDR 警告；文字、頂層 `warnings` 與 `validation.warnings` 一致，加入 arithmetic 警告的 stdio 回歸檢查。

### 安全性 / Security

- **傳遞依賴**：更新鎖定的 `certifi` 與 `PyJWT` 以處理當時已知安全公告；原紀錄未列公告編號。

升級要求、已知限制與歷史驗證見 [v1.1.1 發布說明](RELEASE_NOTES_1.1.1.md)。

## 1.1.0 — 2026-11-05

本版加入實驗性 PDW 範本工作流程，MCP 工具由 22 個增至 26 個。

### 新增 / Added

- **PDW 工具**：新增 `.pdw` 檢查、本機範本產生與二進位下載。
- **完整專案產生**：共用 Ladder 編譯器支援可變長度程式，適用 FBs-20MC／40MC／60MC 本機範本。
- **分區與註解**：支援具名主程式分區、分區／網路註解，以及 CP950／Big5 元件註解與說明。
- **擴充模組**：可保留、選用、排序及重複使用範本已有的模組紀錄，未知參數保持原樣。
- **產檔驗證**：寫檔前檢查來源、lowered program 與解碼後輸出，保留 I/O、工作區政策及選用 acceptance 檢查。
- **英文文件**：新增英文首頁、功能總覽、使用文件與中英共用 FUNC 支援表。

升級要求、已知限制與歷史驗證見 [v1.1.0 發布說明](RELEASE_NOTES_1.1.0.md)。

## 1.0.0 — 2026-10-21

首次穩定版提供離線 LDR 檔案工作流程，共 22 個 MCP 工具。

### 新增 / Added

- **LDR 工作流程**：產生、解析、檢查、分析、修改、驗證及二進位下載 WinProLadder `.ldr`。
- **Ladder 產生**：支援高階控制配方、順序控制、自訂 Ladder IR 與原生指令。
- **產檔檢查**：檢查 schema、I/O 契約、資源跨度、工作區政策、writer 及解碼後輸出，提供 compact 能力查詢與 acceptance 報告。
- **元件註解**：產生 CP950／Big5 元件註解 `.txt`。
- **安裝與授權**：提供 Windows、macOS、Linux 安裝入口及鎖定依賴，採用 MIT License；公開範例與測試 fixture 分開。

升級要求、已知限制與歷史驗證見 [v1.0.0 發布說明](RELEASE_NOTES_1.0.0.md)。
