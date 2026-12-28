# 維護腳本

[首頁](../README.md) · [文件索引](../docs/README.md)

Python 腳本在專案根目錄以 `uv run python scripts/<名稱>.py` 執行；PowerShell 閘門使用
`pwsh -File scripts/check_public_release.ps1`。生成腳本可能寫入 artifacts，先看 `--help`
並使用新名稱；一般開發不需要逐一執行。

| 腳本 | 用途 |
| --- | --- |
| [validate.py](validate.py) | 統一執行格式、lint、型別、測試、coverage、MCP 與 workspace 驗證並保留 redacted logs |
| [audit_workspace.py](audit_workspace.py) | 盤點檔案、文件連結、JSON／Python 語法及 LDR CRC，輸出報告 |
| [verify_release.py](verify_release.py) | 真實 MCP 生成、下載與驗收；root 必須先建立並放入政策，命令見開發指南；名稱不表示會打包 |
| [prepare_release.py](prepare_release.py) | 同步版號、產生發布說明及同步定稿日期 |
| [check_public_release.ps1](check_public_release.ps1) | 隔離公開 checkout 的內容、歷史與完整測試閘門，自動彙整同次發布驗收證據 |
| [generate_control_examples.py](generate_control_examples.py) | 控制配方範例產檔 |
| [generate_design_examples.py](generate_design_examples.py) | 自訂 IR 範例產檔 |
| [smoke_mcp.py](smoke_mcp.py) | 本機 MCP 設定診斷 |
| [tdqs_report.py](tdqs_report.py) | 匯出完整 MCP 定義、提交 TDQS hosted 評分與更新徽章 |

一次性研究工具、原始匯出與受限制的互通證據不納入公開 repository。公開測試使用合成或
專案自行產生的 fixtures；完整原生 byte-anchor suite 另存於私有封存。

測試與型別檢查命令見[開發指南](../docs/development.md)。安裝包與版本變更須由使用者明確要求。

Workspace audit 只寫入新報告，不搬移或刪除檔案；source 與 `artifacts/`、`dist/`、`tmp/`
本機產物的問題分開記錄：

```powershell
uv run python scripts/audit_workspace.py --output tmp/workspace-audit-new.json
```

加入 `--check` 時，source content errors、source broken links 或 tracked LDR 錯誤會回傳
非零狀態；`artifacts/`、`dist/`、`tmp/` 內的本機歷史問題只會記錄，不會阻擋。

兩支範例生成腳本使用明確的示範 I/O 契約；不代表使用者實際接線。受政策拒絕的配方會回報 `policy_rejected`，不會停用政策。
