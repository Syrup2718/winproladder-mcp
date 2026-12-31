# 快速開始

**繁體中文** | [English](quickstart.en.md)

[首頁](../README.md) · [安裝指南](installation.md) · [功能總覽](project/FEATURES.md)

## 1. 安裝

在專案目錄執行對應腳本：

```powershell
# Windows
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

```sh
# macOS / Linux
sh install.sh
```

自我檢查顯示 `PASS` 後，依選單選擇要使用的 MCP client，安裝器會備份並合併設定。
看到 `Configured` 或 `Already configured` 後，重新啟動或重新連接 client。
若選擇 `0`，請自行將 `.install/mcp-config.json` 或 `.install/mcp-config.toml`
中的 `winproladder` 設定加入 client。

## 2. 描述需求

說清楚 I/O、有效極性、優先權與時間：

> X0 啟動 Y0，放開後保持；X1=1 時停止，停止優先。驗證後產生 motor.ldr。

MCP 會檢查需求中允許的 X/Y，不會自行增加輸入、輸出或外部時脈。

## 3. 下載檔案

結果會提供 `.ldr` 下載連結，預設也存入 `artifacts/`。高階配方另有
`.ldr.design.json`，記錄設計假設與元件配置。同名檔不會被覆寫。

需要元件註解時明確提出：

> 新增元件註解：X0 是啟動按鈕，Y0 是馬達輸出。

此時會另外收到 CP950／Big5 編碼的 `.txt`，不會修改 `.ldr`。

## 4. 使用端驗收

將 `.ldr` 匯入 WinProLadder，核對機型、I/O 與時間設定，再依需要下載至 PLC 測試。這些步驟由使用者完成；離線 acceptance 不等於 GUI 或實機驗證。

## 5. 直接產生 PDW 專案

需要完整專案時，請 Agent 使用 `generate_project_pdw`，提供已確認的 Ladder IR、
I/O 契約與對應 profile，並省略 `template_path`。例如 FBs-40MC 使用 `FBs-40MC-test27`；
八種機型的完整對照見 [PDW 格式](pdw-format.md#direct-generation-v131)。
不需另外提供空白範本或安裝 WinProLadder。新專案預設沒有擴充模組或通訊表格；
需要沿用既有設定時，仍可指定本機相容範本。產物需依前述使用端流程驗收。

## 6. 產生獨立 SPF 監視頁

> 產生 FBs-20MC 的 watch.spf，監視 R300～R308，排成三欄，以十進位顯示。

Agent 使用 `generate_status_page`，回傳獨立 `.spf` 下載連結。這項操作只建立監視頁，
不需要 Ladder 的 `io_contract`，也不讀寫 PLC。產生器填入的 `0`／`OFF` 是顯示快取，
不是 PLC 實際值。需要讀取既有頁面時使用 `inspect_status_page`。
可把多張監視頁放進同一個檔案，每檔 1～100 頁。格式限 FBs-20MC 已知 header，詳見 [SPF 文件](spf-format.md)。

## 7. 產生單／多表 TAB

> 把兩張 R100、R200 的暫存器表放進同一個 values.tab，第二張使用 32-bit 數值及中文註解。

Agent 使用 `generate_register_table`，`table` 可傳單張表物件或多張表的清單；用
`inspect_register_table` 回讀全部表格。每檔最多 100 表，名稱不可重複。動態配置省略
固定長度；固定配置需明確給出與 word 長度一致的 `allocation_size`，每個 32-bit 值
佔兩個 word。這是檔案資料，不會初始化或讀寫 PLC；完整範例見 [TAB 文件](tab-format.md)。

## 常見問題

| 問題 | 建議 |
| --- | --- |
| Client 看不到工具 | 重新執行安裝腳本，更新設定後重新連線 |
| I/O 檢查失敗 | 核對位址、極性及 `io_contract` |
| 指令不能產生或模擬 | 用 `get_instruction_capabilities` 查該族群的編碼與模擬範圍 |
| 同名檔已存在 | 使用新的輸出檔名 |

配方、參數與個別 schema 的查詢方式見[使用參考](reference.md)。
