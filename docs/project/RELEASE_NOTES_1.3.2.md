# WinProLadder MCP v1.3.2

## 繁體中文

本版整合獨立 SPF 監視頁、TAB 暫存器表與既有 PDW 表格編輯，提供 **29 個 MCP 工具**，
維持 131 個 Common FUN evidence keys，沒有新增執行期依賴。版本維持 1.3.2。

### 新增功能

- `generate_status_page`／`inspect_status_page`：產生與檢查單頁 `.spf`，使用 CP950 頁名、
  監視地址、座標與六種顯示格式。儲存顯示文字與 PLC 即時值分開，生成值為 `0`／`OFF`。
- `generate_register_table`／`inspect_register_table`：直接產生與檢查 `.tab`，不需 PDW
  範本。同一檔案可包含 1～100 張具不同名稱的表，保留順序、各表配置、型態與註解。
- TAB 支援動態／固定配置、非負 16／32-bit 數值及 CP950 多行註解。固定配置須明確等於
  word 長度；16/32/16-bit 三筆資料合計 4 words，不能以三筆誤填配置 3。
- 既有 PDW 暫存器表可透過 `template_name+values` 保留型態／註解並改值，或用 `items`
  明確改值、位寬與註解。固定配置錯誤可明確傳入 `allocation_size` 修正；不靜默改動。
  程式、兩塊記憶體及無關記錄維持 byte-identical；從零新增 PDW 表格仍未開放。

範例：「把兩張 R100、R200 的暫存器表放進同一個 values.tab，其中第二張包含 32-bit
數值與中文註解。」完整參數見 [TAB 文件](../tab-format.md)、[SPF 文件](../spf-format.md)
與 [PDW 表格](../pdw-format.md#tables-and-program-preserving-metadata-edits)。

### 支援與驗證範圍

- SPF／TAB 目前只使用已觀察到的 FBs-20MC resource header；SPF 每檔一頁，TAB 每檔
  1～100 表。TAB 限 R0～3839，16-bit 為 0～32767、32-bit 為 0～2147483647。
  負數、浮點、其他 bank／CPU 及未知格式不自行推定；原始未知資料保留或拒絕編輯。
- 生成前回讀實際 bytes，比對型態、註解、配置與兩份數值 buffer；安全路徑、不覆寫、
  SHA-256、下載連結與 MCP 內嵌二進位交付均保留。
- 使用者已確認四份單表及四表合併 TAB 的 GUI 匯入／顯示正常；原生三表匯出 `w.tab`
  另確認其中動態 16-bit、固定混合兩張表的記錄逐 byte 保持一致。
- 其他新產物仍需各自 GUI 驗證。合併檔未取得另存匯出回讀，SPF 新產物亦不因此升級為
  GUI verified。SPF／TAB 不執行 Ladder，MCP simulation 不適用；沒有 PLC 實機驗證。
- 本機完整檢查涵蓋格式、lint、strict mypy、1479 項測試、90% coverage 閘門、真實 stdio
  MCP self-check 與 workspace audit；遠端跨平台 CI 仍須於推送後確認。

確切 artifact hashes 與證據層級見 [TAB 文件](../tab-format.md) 及
[驗證範圍](../verification.md)。原生匯出、截圖及私人來源不隨 Git 發布。

### 文件與維護

同步三語首頁、中英文功能／快速開始／參數文件、格式說明、測試與發布流程。
首頁演示影片改用 16:9 高解析縮圖。TDQS 在 main push 後重新評分並更新徽章，需設定
`TDQS_API_KEY`；每次建立新報告。原生 `.spf`／`.tab` 納入發布排除規則。
MCP 描述移除 Python 縮排與重複自動 schema titles，保留所有欄位說明、約束及既有大小閘門。

更新來源環境後重新連接 MCP client，確認列出 **29 個工具**。
本文件為 1.3.2 的整合與發布準備；commit／push、標籤、GitHub Release 與安裝包需依
[發布流程](RELEASING.md) 分別安排，不會因整理文件自動執行。

## English

Version 1.3.2 integrates standalone SPF monitor pages, TAB register tables and existing PDW
register-table edits. It provides **29 MCP tools**, retains 131 Common FUN evidence keys and
adds no runtime dependency. The version remains 1.3.2.

### Features

- `generate_status_page` / `inspect_status_page`: one-page SPF resources with CP950 names,
  device references, coordinates and six display formats. Generated `0`/`OFF` text is cached
  display content, not live PLC data.
- `generate_register_table` / `inspect_register_table`: template-free TAB creation and inspection,
  with 1..100 uniquely named tables per file. Order, allocation settings, types and comments survive.
- Dynamic/fixed allocation, nonnegative 16/32-bit values and multiline CP950 comments. Fixed size
  must explicitly equal word count; three 16/32/16-bit cells occupy four words.
- Existing PDW register tables accept `template_name+values` to retain cell types/comments, or
  `items` to specify values, widths and comments. An explicit `allocation_size` corrects fixed
  settings. Program/other records and both memory blocks remain byte-identical. Creating new
  PDW tables remains unsupported; standalone TAB generation requires no template.

See [TAB support](../tab-format.md), [SPF support](../spf-format.en.md), and
[PDW tables](../pdw-format.md#tables-and-program-preserving-metadata-edits) for requests and limits.

### Verification and boundaries

SPF/TAB use the observed FBs-20MC resource header. TAB supports R0..3839 and nonnegative values
up to 32767 (16-bit) or 2147483647 (32-bit). Unsupported types/banks/CPUs are not inferred.
Generation decodes emitted fields and both value buffers before writing; no-overwrite paths,
SHA-256, resource links and embedded binary delivery remain enforced.

The user confirmed GUI import/display of four single-table TAB artifacts and their combined
four-table file. The native three-table `w.tab` retains exactly two generated table records,
establishing export/read-back for those records. No saved-back export was supplied for the
combined file. SPF and other new artifacts need separate GUI checks. Ladder simulation does
not apply to these resources; physical PLC behavior was not verified.

Local full validation covers formatting/lint, strict mypy, 1479 tests, the 90% coverage gate,
real stdio MCP self-check and workspace audit. Remote cross-platform CI still requires checking
after push. Exact hashes and evidence scope are in [TAB support](../tab-format.md) and
[verification](../verification.en.md); private exports/screenshots stay outside Git.

### Documentation and maintenance

Updated multilingual home pages, quick starts, references, format/evidence documents and release
instructions. Video previews use a high-resolution 16:9 thumbnail. Main pushes refresh TDQS
reports and badges after `TDQS_API_KEY` is configured. Native SPF/TAB files are excluded from
public source evidence. Tool descriptions omit code indentation and redundant generated schema
titles while retaining descriptions, constraints and existing payload-size gates.

Reconnect the client after updating and confirm **29 tools**. These notes prepare 1.3.2; commits,
pushes, tags, GitHub Releases and distribution builds are separate actions under the
[release process](RELEASING.md).
