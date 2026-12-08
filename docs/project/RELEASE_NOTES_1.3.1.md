# WinProLadder MCP v1.3.1

## 繁體中文

本版讓 `generate_project_pdw` 不需使用者提供範本，即可產生 FBs-10MC／14MC／20MC／
24MC／32MC／40MC／60MC 及 44MN 專案。工具數維持 25 個，Common FUN evidence keys
維持 131 個，沒有新增執行期依賴。

呼叫時省略 `template_path`，提供完整 Ladder IR、對應 `profile` 與 I/O 契約即可。
例如 FBs-40MC 使用 `FBs-40MC-test27`；完整對照見 [PDW 格式](../pdw-format.md)。
程式自行序列化檔頭、專案名稱、初始記憶體與設定紀錄，並產生新的編碼 seed；執行時
不需安裝 WinProLadder，也不讀取或散布私人範本、遮罩與原生匯出檔。

新專案使用 v3.32 共用空白預設值，預設沒有擴充模組或通訊表格。既有 `template_path`
呼叫保持相容，可沿用已驗證的專案設定與模組；任意模組參數或新表格生成仍未開放。
10MC／14MC／24MC 的 profile 仍僅供 PDW，沒有因此新增 LDR header 支援。

直接生成沿用既有編譯器與來源 IR、lowered program、解碼後輸出 bytes 的政策、I/O、
writer 與 acceptance 檢查。公開合成測試涵蓋八種機型的原生讀取算法、註解、狀態頁、
副程式標籤、MCP 交付、拒絕違規輸出與禁止覆寫。

2026-12-08，使用者回報八份直接生成的空白網路測試檔在 WinProLadder v3.32
開啟／顯示正常。這次紀錄不包含 GUI 另存回讀、GUI 編譯或實體 PLC 執行。
20MC 的共用空白初始化依既有原生專案與共用初始化流程推導；詳細證據分級見
[驗證範圍](../verification.md)。新程式形式仍須個別驗收。

## English

`generate_project_pdw` now creates FBs-10MC/14MC/20MC/24MC/32MC/40MC/60MC and 44MN projects
without a user-supplied template. The release retains 25 MCP tools and 131 Common FUN
evidence keys, with no new runtime dependency.

Omit `template_path` and provide complete Ladder IR, its matching profile and an I/O contract.
The codec serializes headers, identity, initial memories and settings with a fresh encoding
seed. No installed WinProLadder, private template, mask or native export is required at runtime.
See [PDW format](../pdw-format.md) for CPU/profile pairs and format limits.

Direct projects start with shared v3.32 empty defaults and no expansion modules or communication
tables. Existing template calls remain compatible for retaining validated configuration and
module records. Arbitrary module initialization and new tables remain unsupported;
10MC/14MC/24MC profiles remain PDW-only without verified LDR headers.

Both modes use the existing compiler and source/lowered/emitted policy, I/O, writer and
acceptance checks. Synthetic public tests cover all eight model encodings, an independent
native-reader algorithm, annotations, status pages, subprogram labels, MCP delivery,
rejections and no-overwrite behavior.

On 2026-12-08 the user reported normal opening/display of the eight direct empty-network
artifacts in WinProLadder v3.32. This report does not establish GUI save/reopen, GUI compilation
or physical PLC execution. The shared 20MC empty initialization is derived from existing native
exports and the common initializer; see [verification scope](../verification.en.md).
New program forms require individual acceptance.
