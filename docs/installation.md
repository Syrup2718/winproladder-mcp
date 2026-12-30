# 安裝指南

**繁體中文** | [English](installation.en.md)

[首頁](../README.md) · [快速開始](quickstart.md)

## 系統需求

- Windows、macOS 或 Linux
- 可寫入的專案目錄
- 安裝與更新需要網路；MCP 執行時可離線使用

安裝腳本會準備 uv、Python 3.12、獨立環境與鎖定依賴；不需要管理員權限，也不修改系統 PATH。

## 取得專案

需要之後使用一行更新時，以 Git 取得專案：

```sh
git clone https://github.com/Syrup2718/winproladder-mcp.git
cd winproladder-mcp
```

也可從 [GitHub Releases](https://github.com/Syrup2718/winproladder-mcp/releases) 下載原始碼 ZIP，
解壓縮後進入專案目錄。ZIP 安裝的更新方式見 [更新與移除](#更新與移除)。

## 自動安裝

Windows PowerShell：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

macOS / Linux：

```sh
sh install.sh
```

安裝完成前會執行真實 stdio MCP 自我檢查，包括工具清單、`.ldr` 產生、acceptance、SHA-256、檔案下載及元件註解輸出。

## 連接 MCP client

安裝時會顯示完整選單，輸入編號選擇：

```text
1) Codex
2) Claude Desktop
3) Cursor
4) Claude Code
5) Gemini CLI
6) VS Code / Insiders (Copilot)
7) Windsurf (legacy)
8) Devin Local
0) 只產生設定檔（預設）
```

選擇 client 後會新增或更新使用者層級的 `winproladder` 設定，保留其他 MCP 與應用程式設定。
既有檔案變更前會在同一目錄建立唯一的 `.bak` 備份；無法安全解析或合併時不會覆寫原檔。
重複安裝相同設定不會額外建立備份。

| Client | 預設設定位置 |
| --- | --- |
| [Codex](https://developers.openai.com/codex/mcp/) | `~/.codex/config.toml`；有設定 `CODEX_HOME` 時使用該目錄 |
| [Claude Desktop](https://modelcontextprotocol.io/docs/develop/connect-local-servers) | Windows：`%APPDATA%/Claude/claude_desktop_config.json`；macOS：`~/Library/Application Support/Claude/claude_desktop_config.json` |
| [Cursor](https://cursor.com/docs/context/mcp) | `~/.cursor/mcp.json` |
| [Claude Code](https://code.claude.com/docs/en/mcp) | `~/.claude.json` 的使用者層級 `mcpServers` |
| [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/) | `~/.gemini/settings.json` |
| [VS Code / Insiders（Copilot）](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) | `~/.copilot/mcp-config.json`；有設定 `COPILOT_HOME` 時使用該目錄 |
| Windsurf（舊版） | `~/.codeium/windsurf/mcp_config.json` |
| [Devin Local](https://docs.devin.ai/cli/extensibility/mcp/configuration) | Windows：`%APPDATA%/devin/mcp_config.json`；macOS / Linux：`~/.config/devin/mcp_config.json` |

`vscode` 使用目前 Copilot 的原生設定格式，不會寫入舊版 Local harness 的 `servers` 格式。
舊版 VS Code、portable 安裝或其他 profile 請依該版本文件手動設定。
Windsurf 舊版與 Devin Local 使用不同路徑，請依實際應用程式選擇。

安裝完成會顯示設定與備份路徑。請重新啟動或重新連接 client，並依 client 提示啟用／核准
`winproladder`。server 自我檢查通過不代表 client 已載入設定。

不使用選單時可直接指定，例如：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Client codex
```

```sh
sh install.sh "." codex
```

可選值為 `codex`、`claude`、`cursor`、`claude-code`、`gemini`、`vscode`、`windsurf`、`devin`、`manual` 或 `ask`。沒有互動終端機且未指定 client 時，
只產生設定檔，不會自動選擇應用程式。若 client 使用非標準路徑（例如不同的 Claude 安裝版本），
使用 PowerShell 的 `-ClientConfig "設定檔路徑"`，或 shell 的第三個參數指定。
Linux 上的 Claude Desktop 必須指定設定檔路徑。

不論選擇哪個 client，安裝器都會保留兩份手動設定片段：

- `.install/mcp-config.json`：`mcpServers` 格式
- `.install/mcp-config.toml`：`mcp_servers` 格式

選擇 `manual` 時，使用符合 client 的格式，只合併 `winproladder` 項目，不要覆蓋原有設定。
設定含本機絕對路徑；移動專案或換電腦後必須重新安裝並更新設定。

## 自訂工作資料夾

預設輸出到專案的 `artifacts/`。也可指定獨立工作資料夾：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Workspace "C:\Ladder Work"
```

```sh
sh install.sh "$HOME/Ladder Work"
```

新工作區會建立嚴格的 `.winproladder-policy.json`；既有政策不會被覆寫或放寬。

## 手動安裝

已安裝 uv 的開發者可使用：

```sh
uv sync --locked --python 3.12
uv run python -m winproladder_mcp.setup check
uv run python -m winproladder_mcp.setup config --format json
```

## 更新與移除

### Git 安裝

先停止這份安裝的 MCP server，再於原本的 **Git clone** 資料夾執行一行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1
```

```sh
sh update.sh
```

更新器從已設定的 `origin/main` 取得最新開發版本，以 fast-forward 更新原始碼，再以
`uv sync --locked --no-dev` 同步環境並執行 MCP 自檢。成功後重新連接 client。
既有 client、工作區、政策與產物保留，不會再顯示 client 選單。
若有已追蹤檔案的修改、本機額外 commit、其他分支或 detached tag，更新器會停止，不會 reset、stash 或切換分支。
網路／依賴／自檢失敗會回報失敗；原始碼若已更新不會自動退版，排除原因後重跑同一指令。

### 舊版首次更新

還沒有 `update.ps1`／`update.sh` 的 Git 安裝，第一次使用以下一行取得更新器並更新：

```powershell
git pull --ff-only origin main; if ($LASTEXITCODE -eq 0) { powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1 }
```

```sh
git pull --ff-only origin main && sh update.sh
```

第一次的 bootstrap 請先確認位於 `main`，沒有本機 commit 或已追蹤檔案的修改。

### ZIP 與手動安裝

ZIP 下載不含 Git 歷史，不能使用此更新器；請下載新版到新資料夾，使用原本工作區重新安裝，
確認 client 設定改為新路徑後再重新連線。手動 uv 安裝則沿用上方手動流程。

### 移動與移除

- 移動專案時不要複製舊 `.install/venv`；在新位置重新安裝。
- 移除時先刪除 client 設定中的 `winproladder`，再刪除 `.install`。使用者產物請自行保留。

## 疑難排解

| 問題 | 處理方式 |
| --- | --- |
| 網路、Proxy 或憑證錯誤 | 使用組織核准的代理與憑證後重試，不要關閉 TLS 驗證 |
| PowerShell 腳本被封鎖 | 依組織政策執行，或改用上方 uv 手動流程 |
| `--locked` 失敗 | 確認 `pyproject.toml` 與 `uv.lock` 來自同一版本 |
| Client 無法啟動 | 確認設定中的絕對路徑仍存在，重新安裝並連線 |
| 中文顯示異常 | 設定檔為 UTF-8；請用支援 UTF-8 的編輯器查看 |

安裝設定使用預設的 compact 回應，並明確帶入 `--compact-responses`。
需要完整診斷時可使用 `--full-responses`；單次查詢可依[參數參考](reference.md#按需查詢-mcp)選取詳細資料或個別 schema。
