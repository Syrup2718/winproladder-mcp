<p align="center">
  <img src="assets/banner.png" alt="WinProLadder MCP" width="100%">
</p>

<div align="center">
  <h1>WinProLadder MCP</h1>
  <p>讓 AI 將控制需求轉成 WinProLadder 階梯圖與專案檔</p>
  <p>
    <a href="https://github.com/Syrup2718/winproladder-mcp/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=356f9e"></a>
    <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat&amp;labelColor=555&amp;color=526d82&amp;logo=python&amp;logoColor=white"></a>
    <a href="LICENSE"><img alt="License" src="https://img.shields.io/github/license/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=c4a7ff"></a>
    <a href="https://tdqs.dev/reports/luvubb7ayw"><img alt="TDQS" src="https://tdqs.dev/reports/luvubb7ayw/badge.svg"></a>
    <a href="https://github.com/Syrup2718/winproladder-mcp"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=f2cc60"></a>
  </p>
  <p><strong>繁體中文</strong> · <a href="docs/project/README.zh-CN.md">简体中文</a> · <a href="docs/project/README.en.md">English</a></p>
</div>

透過 MCP 連接 AI Agent，用自然語言描述需求，即可產生 `.ldr` 階梯圖、`.pdw` 專案、`.spf` 監視頁或 `.tab` 暫存器表。

> [!IMPORTANT]
> 本專案是非官方的離線工具，不會連線或下載程式到 PLC。

目前原始碼另含尚未發布的 24MA 範本重編譯與帶符號混合表支援；
使用流程見 [6NTC 指南](docs/6ntc.md)，版本狀態見 [Unreleased](docs/project/CHANGELOG.md#unreleased)。

## 演示影片

<p align="center">
  <a href="https://youtu.be/Ca4wp7I-jjk">
    <img src="https://i.ytimg.com/vi/Ca4wp7I-jjk/maxresdefault.jpg" alt="觀看 3 分鐘演示" width="800">
    <br>
    <strong>▶ 觀看 3 分鐘演示</strong>
  </a>
</p>

## 功能

- 產生啟停、自保持、計時、計數與順序控制，支援多種原生 FUNC。
- 為已支援的 FBs 機型直接產生 `.pdw`，可內嵌分區、網路與元件註解。
- 讀取、分析、比較與修改 `.ldr`；依要求產生元件註解。
- 產生獨立 `.spf` 監視頁，支援頁名、裝置、座標與顯示格式，詳見 [SPF 範圍](docs/spf-format.md)。
- 產生單／多表 `.tab`，支援動態／固定配置、16／32-bit 值與中文註解，見 [TAB 文件](docs/tab-format.md)。
- 寫檔前檢查 I/O、工作區政策與輸出資料，可附離線驗收案例。

支援範圍見 [功能總覽](docs/project/FEATURES.md)與 [PDW 說明](docs/pdw-format.md)。

## 安裝

下載原始碼，在專案目錄執行：

**Windows PowerShell**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

**macOS / Linux**

```sh
sh install.sh
```

安裝時從清單選擇 Codex、Claude、Cursor、Gemini CLI、VS Code 等 client，安裝器會備份並合併設定，再依提示重新連線。
也可選擇只產生設定檔，手動加入其他 MCP client。詳細步驟見 [安裝指南](docs/installation.md)。

Git 安裝可在停止 MCP server 後，用 `powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1`
（macOS／Linux：`sh update.sh`）一行更新並保留設定。舊版首次更新與 ZIP 安裝見 [更新說明](docs/installation.md#更新與移除)。

## 使用

把控制條件與 I/O 告訴 Agent，例如：

> X0 啟動、X1=1 停止、Y0 自保持，停止優先。驗證後產生 motor.ldr。

需要完整專案時，可指定機型並改為產生 `.pdw`；需要元件註解時一併提出。
需要獨立監視頁時，可要求「產生 FBs-20MC 的 watch.spf，監視 R300～R308，排成三欄」。
需要暫存器表時，可要求「把兩張 R100、R200 的資料表放進同一個 values.tab，包含
32-bit 數值與中文註解」。固定配置請明確指定 word 長度。
輸出預設存於 `artifacts/`，不覆寫同名檔案。

產生後仍需在 WinProLadder 核對，再進行實機測試；離線驗收不代表設備行為已驗證。

## 文件

[快速開始](docs/quickstart.md) · [FUNC 支援表](docs/supported-functions.md) ·
[驗證範圍](docs/verification.md) · [完整文件](docs/README.md)

版本變更見 [CHANGELOG](docs/project/CHANGELOG.md)，參與開發請看 [貢獻指南](docs/project/CONTRIBUTING.md)。

## 授權

原創程式碼與文件採用 [MIT License](LICENSE)，Copyright © 2026 syrup2718。
