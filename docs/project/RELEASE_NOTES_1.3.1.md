# WinProLadder MCP v1.3.1

- Release date: 2026-12-08 (UTC)
- Tag: [`v1.3.1`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.1)
- Commit: [`654ecf6`](https://github.com/Syrup2718/winproladder-mcp/commit/654ecf673e1a79cd1fbac2df4e0a940c0655ad0d)
- Compare: [v1.3.0 → v1.3.1](https://github.com/Syrup2718/winproladder-mcp/compare/v1.3.0...v1.3.1)

## 繁體中文

本版讓 `generate_project_pdw` 可直接建立八種 FBs 專案，不再必須提供範本。

### 變更內容

#### 新增 / Added

- **無範本 PDW**：省略 `template_path`，提供完整 Ladder IR、對應 profile 與 I/O 契約，即可生成 FBs-10MC／14MC／20MC／24MC／32MC／40MC／60MC 及 44MN。
- **原生初始化**：自行序列化檔頭、名稱、初始記憶體與設定並產生新 seed；執行時不需 WinProLadder 或私人範本／遮罩。
- **產檔檢查**：沿用共用編譯器及來源／lowered／輸出 bytes 的政策、I/O、writer、acceptance 檢查；合成測試涵蓋八種機型、獨立讀取算法、註解、狀態頁、副程式標籤、交付及拒絕／不覆寫。

#### 變更 / Changed

- **文件與能力**：同步中英文操作、驗證與發布說明；舊 `generate_pdw` 標為 legacy 相容介面。

### 升級與相容性

- **必要操作**：更新至本版來源並同步鎖定依賴，重新連接 MCP client。歷史版本不包含後續版本才新增的功能。
- **相容性**：既有 `template_path` 呼叫仍可沿用設定與模組。工具數維持 25 個、Common FUN evidence keys 維持 131 個，無新增執行期依賴。

### 已知限制

- **離線範圍**：本工具不連線、下載或控制 PLC；離線檢查不能代替 GUI 匯入、GUI 編譯及實體 PLC 驗證。
- **預設專案**：新專案使用共用 v3.32 空白預設值，沒有擴充模組或通訊表。任意模組初始化、新表格與其他 CPU 不支援；10MC／14MC／24MC profile 仍僅供 PDW。
- **證據推導**：20MC 共用初始化由既有原生專案及共用流程推導，新程式形式仍須個別驗收。
- **GUI 範圍**：2026-12-08 使用者確認八份空白網路產物在 WinProLadder v3.32 開啟／顯示正常；不包含另存回讀、GUI 編譯或實體 PLC。

### 驗證結果

- **跨平台 CI**：原發布文字未附可核對的跨平台 CI run，本次僅整理歷史文字，不補列通過結果。
- **公開發布閘門**：原發布文字未記錄完整閘門結果、測試數或 coverage；未以新版數字回填。
- **GUI 歷史紀錄**：原發布文字記錄八份空白網路的使用者顯示確認；未列獨立發布 manifest 或案例數，本次未重跑。

## English

This release lets `generate_project_pdw` create eight FBs project models without requiring a template.

### Changes

#### Added

- **Template-free PDW**: Omit `template_path` and supply complete Ladder IR, its profile and I/O contract to generate FBs-10MC/14MC/20MC/24MC/32MC/40MC/60MC or 44MN.
- **Initialization**: Serialize headers, identity, initial memories and settings with a fresh seed; runtime requires neither WinProLadder nor private templates/masks.
- **Generation checks**: Retain the shared compiler and source/lowered/emitted policy, I/O, writer and acceptance checks; synthetic tests cover eight models, an independent reader, comments, status pages, subprogram labels, delivery, rejection and no-overwrite behavior.

#### Changed

- **Documentation and capabilities**: Aligned bilingual usage, verification and release notes; old `generate_pdw` is labeled as a legacy compatibility interface.

### Upgrade and compatibility

- **Required action**: Update to this version’s source and synchronize locked dependencies, then reconnect the MCP client. Later features are not included in historical versions.
- **Compatibility**: Existing `template_path` calls retain configuration/modules. Remains at 25 tools and 131 Common FUN evidence keys, with no new runtime dependencies.

### Known limitations

- **Offline scope**: The tool does not connect to, download to or control a PLC. Offline checks do not replace GUI import, GUI compilation or physical PLC verification.
- **Project defaults**: Direct projects use shared v3.32 empty defaults without expansion modules or communication tables. Arbitrary module initialization, new tables and other CPUs are unsupported; 10MC/14MC/24MC profiles remain PDW-only.
- **Derived evidence**: The shared 20MC initializer is derived from existing native projects and the common initialization path; new program forms require individual acceptance.
- **GUI scope**: On 2026-12-08 the user confirmed opening/display of eight empty-network artifacts in WinProLadder v3.32, without save/read-back, GUI compilation or physical PLC execution.

### Validation

- **Cross-platform CI**: The original notes did not link a verifiable cross-platform run; this editorial update does not add a success claim.
- **Public release gate**: Complete gate results, test count or coverage were not recorded in the original notes; no newer figures are substituted.
- **Historical GUI record**: The original notes record user display confirmation for eight empty-network artifacts; no separate release manifest or scenario count is listed, and they were not rerun for this edit.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.1.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.3.1.tar.gz)
- 本版僅有 GitHub 原始碼封存，沒有附加安裝包。 / GitHub source archives only; no attached installers.
- [完整變更紀錄 / Changelog](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.1/docs/project/CHANGELOG.md)
- [使用文件 / Documentation](https://github.com/Syrup2718/winproladder-mcp/blob/v1.3.1/docs/README.md)
