# WinProLadder MCP v1.3.2

## 繁體中文

本版新增獨立 `.spf` 監視頁，MCP 工具數由 25 增至 27，維持 131 個 Common FUN
evidence keys，沒有新增執行期依賴。既有 LDR／PDW 生成功能與政策檢查保留。

- `generate_status_page`：使用 CP950 頁名、監視地址、座標與六種顯示格式生成單頁 `.spf`。
- `inspect_status_page`：檢查工作區內相容的監視頁，分別回傳地址與儲存顯示文字。
- 寫檔前解析實際輸出 bytes 並比對頁面，使用安全檔名、不覆寫，回傳 SHA-256、
  MCP 下載連結與內嵌二進位資源。

例如要求：「產生 FBs-20MC 的 watch.spf，監視 R300～R308，排成三欄」。
完整請求與限制見 [SPF 監視頁](../spf-format.md)。

目前只支援觀察到的 FBs-20MC header 及每檔一頁；未知 header、flags、顯示碼或額外
record 明確拒絕。生成器使用 `0`／`OFF` 顯示快取，尚未提供自訂儲存值參數。
例如 R300 與儲存文字 `101` 是兩個欄位；監視頁不會初始化或寫入 PLC 暫存器。

原生匯出與程式檢查確認單頁結構、裝置／顯示欄位、CP950 名稱及 opaque trailer；
公開合成測試另驗證拒絕規則、欄位回讀及實際 stdio MCP 下載。這些不代表所有參數的
GUI 匯入、另存回讀或實體 PLC 已驗證。監視頁沒有 Ladder 執行，MCP simulation 不適用。
詳見 [驗證範圍](../verification.md)。

本版同步各語系首頁、功能、快速開始、格式與發布文件，並加入
[演示影片](https://youtu.be/Ca4wp7I-jjk)。公開發布閘門新增 `.spf` 私人原始檔排除，
MCP 重複 schema 說明縮短，原有大小與驗證門檻保留。

更新後請重新安裝或更新原始碼環境，並重新連接 MCP client，確認列出 27 個工具。
發布前仍須依 [發布流程](RELEASING.md) 完成乾淨公開 checkout、完整檢查及跨平台 CI。
版本資料與 release notes 的準備不代表已建立標籤、GitHub Release 或安裝包。

## English

This release adds standalone `.spf` monitor pages, increasing the MCP tool count from 25 to 27
while retaining 131 Common FUN evidence keys and the existing runtime dependencies. Existing
LDR/PDW generation and policy checks remain in place.

- `generate_status_page` creates a single-page `.spf` with a CP950 name, device references,
  coordinates and six display formats.
- `inspect_status_page` reads compatible workspace files and reports references separately
  from stored display text.
- Generation decodes and compares emitted fields before an exclusive write, returning SHA-256,
  an MCP download link and embedded binary bytes.

Ask the agent to create an FBs-20MC `watch.spf` monitoring R300–R308 in three columns.
See [SPF support](../spf-format.en.md) for the request schema and limits.

Initial support is limited to the observed FBs-20MC header and one page per file. Unknown framing,
flags, display codes and additional records are rejected. Generation uses `0`/`OFF` placeholders;
the API has no custom cached-text parameter. A reference such as R300 and stored text such as
`101` are separate fields. Creating a monitor page does not initialize or write PLC registers.

Native exports and static observations establish the supported framing, CP950 name, item fields
and opaque trailer. Synthetic tests cover offline validation, rejection rules and real stdio MCP
delivery. GUI import, save/reopen and physical PLC behavior remain separate and unverified for
generated SPF artifacts. Ladder simulation does not apply; see [verification](../verification.en.md).

The release updates multilingual home pages, quick starts, feature/format references and release
instructions, adds the [demo video](https://youtu.be/Ca4wp7I-jjk), excludes native `.spf` files from
public releases, and shortens repeated MCP schema descriptions without relaxing existing gates.

Update the source environment or reinstall, then reconnect the MCP client and confirm 27 tools.
Before publication, follow the [release process](RELEASING.md): a clean isolated public checkout,
full validation and cross-platform CI are still required. Preparing version metadata and notes
does not create a tag, GitHub Release or installation package.
