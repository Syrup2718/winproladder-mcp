# WinProLadder MCP v1.3.0

- Release date: 2026-12-04 (UTC)
- Tag: [`v1.3.0`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.0)
- Commit: [`aade73c`](https://github.com/Syrup2718/winproladder-mcp/commit/aade73ca59da1fb6bc7ab8a082bf58fe6da86325)
- Compare: [v1.2.2 → v1.3.0](https://github.com/Syrup2718/winproladder-mcp/compare/v1.2.2...v1.3.0)

## 繁體中文

本版擴充 PDW 專案與原生指令工作流程，共 25 個 MCP 工具。

### 變更內容

#### 新增 / Added

- **Metadata 改寫**：新增 `rewrite_pdw_metadata`，可改專案名稱、成對狀態頁、既有等筆數 Modbus Master 命令，或明確移除表格；保留程式與無關資料。
- **PDW 型號**：整合 FBs-10MC／14MC／24MC／44MN 與既有 20MC／32MC／40MC／60MC 範本版面。
- **分析與副程式**：提供具型別指令分析、未知範圍／註解矛盾診斷，以及參數複製、CALL／LBL／RTS 具名副程式與連結位置重建。
- **原生指令**：擴充暫存器 PV 計時器、比較接 MOV、PID 取樣／接線、M-BUS Port 1–4、比較選擇／保持、多輸出七日排程；有離線模型的形式加入回歸檢查。

#### 變更 / Changed

- **專案名稱**：預設使用輸出檔名，可明確指定 `project_name`；省略新選項時保留對應範本資料，並支援受限舊元件名稱 padding 正規化。
- **硬體控制政策**：允許具實際硬體意義的 M1952／M1957 模式控制，持續拒絕無意義 M-to-M 複製及隱藏 helper，來源／lowered／輸出檢查保留。

### 升級與相容性

- **必要操作**：更新至本版來源並同步鎖定依賴，重新連接 MCP client。歷史版本不包含後續版本才新增的功能。
- **相容性**：須提供相容本機範本；新欄位可省略以保留資料。Modbus 命令只可在已支援形式內等筆數編輯；維持 131 個 Common FUN evidence keys。

### 已知限制

- **離線範圍**：本工具不連線、下載或控制 PLC；離線檢查不能代替 GUI 匯入、GUI 編譯及實體 PLC 驗證。
- **CPU／資料**：10MC／14MC／24MC profile 僅供 PDW，尚無已驗證 LDR header。一般控制流程、未知編碼、任意表格種類／筆數與未知模組初始化仍受限制。
- **離線模型**：PID、LCNV 與通訊指令不具完整離線執行模型；未知設定只保留，不推定硬體語意。
- **GUI 範圍**：限定測試專案開啟、顯示、另存後保留 1032 bytes 指令、兩個副程式連結、狀態頁、通訊表與元件註解內容。GUI 移除隱含主程式 END 註解、重排元件註解，另存保留內部名稱；不代表所有 CPU／版本／指令、GUI 編譯或 PLC 驗證。

### 驗證結果

- **跨平台 CI**：原發布文字未附可核對的跨平台 CI run，本次僅整理歷史文字，不補列通過結果。
- **公開發布閘門**：原發布文字未記錄完整閘門結果、測試數或 coverage；未以新版數字回填。
- **GUI 歷史紀錄**：原發布文字確認上述限定專案的開啟、顯示及另存比較；未列獨立發布 manifest 或案例數，本次未重跑。

## English

This release expands PDW project and native-instruction workflows, exposing 25 MCP tools.

### Changes

#### Added

- **Metadata rewriting**: Added `rewrite_pdw_metadata` for project names, paired status pages, existing same-count Modbus Master commands or explicit table removal, preserving programs and unrelated data.
- **PDW models**: Integrated FBs-10MC/14MC/24MC/44MN alongside existing 20MC/32MC/40MC/60MC template layouts.
- **Analysis and subprograms**: Typed instruction analysis, unknown-range/comment-conflict diagnostics, parameter copying, named CALL/LBL/RTS subprograms and rebuilt relocation slots.
- **Native instructions**: Extended register-PV timers, comparison-to-MOV, PID sampling/wiring, M-BUS ports 1–4, comparison selection/holding and multi-output weekly schedules, with regressions where offline models exist.

#### Changed

- **Project identity**: Defaults to the output filename, with explicit `project_name` override; omitted new options retain template data, with bounded legacy component-name padding normalization.
- **Hardware-mode policy**: Allow meaningful M1952/M1957 mode controls while rejecting meaningless M-to-M copies and hidden helpers, retaining source/lowered/emitted checks.

### Upgrade and compatibility

- **Required action**: Update to this version’s source and synchronize locked dependencies, then reconnect the MCP client. Later features are not included in historical versions.
- **Compatibility**: Supply a compatible local template; omit new fields to retain data. Modbus edits are same-count within supported forms; 131 Common FUN evidence keys remain.

### Known limitations

- **Offline scope**: The tool does not connect to, download to or control a PLC. Offline checks do not replace GUI import, GUI compilation or physical PLC verification.
- **CPU/data**: 10MC/14MC/24MC profiles are PDW-only without verified LDR headers. General control flow, unknown encodings, arbitrary table types/counts and unknown-module initialization remain restricted.
- **Offline models**: PID, LCNV and communication lack complete offline execution models; unknown settings are preserved without inferred hardware semantics.
- **GUI scope**: A bounded test project retained 1032 instruction bytes, two subprogram links, status pages, communication tables and component-comment contents after opening/display/saving. The GUI removes the implicit main-END comment, sorts component comments and retains internal names; this does not verify all CPUs/versions/instructions, GUI compilation or PLC behavior.

### Validation

- **Cross-platform CI**: The original notes did not link a verifiable cross-platform run; this editorial update does not add a success claim.
- **Public release gate**: Complete gate results, test count or coverage were not recorded in the original notes; no newer figures are substituted.
- **Historical GUI record**: The original notes confirm opening, display and saved-project comparison for the bounded project above. No separate release manifest or scenario count is listed; it was not rerun for this edit.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.0.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.0.tar.gz)
- 本版僅有 GitHub 原始碼封存，沒有附加安裝包。 / GitHub source archives only; no attached installers.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.0/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.0/docs/README.md)
