# SPF 監視頁

**繁體中文** | [English](spf-format.en.md)

[文件索引](README.md) · [功能總覽](project/FEATURES.md)

`generate_status_page` 產生獨立的 WinProLadder `.spf` 監視頁，與 `.ldr`、`.pdw` 分開交付。
這是離線檔案工具，不讀取或修改 PLC；快取的 `0`／`OFF` 只是初始顯示值。

自然語言需求範例：「產生 FBs-20MC 的 watch.spf，監視 R300～R308，排成三欄」。
`generate_status_page` 只接受頁面與監視項目；以下為對應的 MCP 請求範例。

```json
{
  "output_name": "watch.spf",
  "page": {
    "name": "製程監視",
    "items": [
      {"ref": "R300", "column_raw": 0, "row": 1, "display_format": "decimal"},
      {"ref": "R301", "column_raw": 3, "row": 1, "display_format": "hex"}
    ]
  }
}
```

頁面與項目沿用 PDW 的 `PdwStatusPage`／`PdwStatusItem` schema：

- 頁名須能以 CP950/Big5 表示，最多 100 bytes，不能含控制字元。
- `column_raw` 為原始欄座標 0、3、6、9；`row` 從 1 開始。同一格不能重複。
- 顯示格式為 `decimal`、`binary`、`hex`、`text`、`unsigned`、`float`。
- 裝置沿用既有監視頁範圍與跨 bank／對齊檢查，並非對所有 CPU 的硬體合法性保證。
- 每檔一頁，最多 1000 項，payload 最多 65535 bytes。這些是實作限制。

工具寫檔前會解析實際輸出 bytes 並比對輸入頁面，使用安全檔名及 exclusive write，
不覆寫既有檔案。回傳 SHA-256、MCP 下載連結與內嵌二進位資源。
`inspect_status_page(path)` 可檢查工作區內相容的 `.spf`，包含快取顯示文字與原始 trailer。

目前只支援觀察到的 FBs-20MC resource header、單一 `0x1014` record 及標準 footer。
不借用其他機型 header，也不新增 legacy PDW record。未知 header、flags、顯示碼或額外
record 明確拒絕；解析結果保留完整輸入 bytes，不提供有損改寫。
原生 v3.32 SPF 匯出程式在 record 後寫入未初始化的兩個 bytes；這不是內容 checksum。
檢查器將其視為 opaque trailer，保留原值；產生器固定寫零以保持可重現。
原生匯出可包含多頁，目前工具刻意只提供單頁生成與檢查，多頁檔案明確拒絕。

使用者提供的 FBs-20MC 匯出確認了單頁容器、CP950 頁名、R 暫存器與三欄座標布局。
其他項目及顯示格式沿用既有 PDW codec，屬推導支援，需要各自的 GUI 匯入確認。
公開測試使用合成資料，不散布原始匯出。

## 監視地址與儲存顯示值

每個項目分別儲存裝置參照與顯示文字，例如 `ref=R300`、`cached_text=101`。
另一份使用者提供的原生匯出確認 R300～R308 可分別儲存文字 `101`～`109`；
這不會把裝置地址改成 R310，也不是 PLC 初始化或寫入指令。

`inspect_status_page` 在 `page.items` 回傳地址、座標與顯示格式，在
`display.items[].cached_text` 回傳檔案內的儲存顯示文字。
目前正式生成介面固定使用 `0`／`OFF`，尚未提供自訂 `cached_text` 的參數。
個別修改過的測試檔不代表 MCP 介面已開放此能力；亦未確認 GUI 匯入後是否保留或刷新這些值。

離線檢查只確認檔案結構與欄位。監視頁沒有 Ladder 執行，MCP simulation 不適用；
新產物的 WinProLadder GUI 匯入與實體 PLC 驗證尚未完成。
