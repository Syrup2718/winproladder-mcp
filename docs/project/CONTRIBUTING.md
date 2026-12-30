# 貢獻指南

**繁體中文** | [English](CONTRIBUTING.en.md)

[首頁](../../README.md) · [開發指南](../development.md)

## 回報問題

提供版本、環境、最小重現、預期結果與實際錯誤。涉及 `.ldr`／`.pdw` 時，優先提供可公開的
最小 Ladder IR／需求 JSON、機型、WinProLadder 版本及工具回應；PDW 問題請註明直接生成或
範本模式。原始工程、受限制匯出與私人截圖留在私有證據區，不放入公開 issue 或 repository。

## 修改與檢查

遵守 [AGENTS.md](../../AGENTS.md)，修改後執行：

```powershell
uv sync --locked
uv run python scripts/validate.py --quick
```

合併前執行 `uv run python scripts/validate.py --full`，加入 coverage、MCP self-check 與
workspace audit。Pull Request 說明改了什麼、如何驗證，以及仍有什麼限制。

## 新增指令

手冊證據、編解碼、I/O 檢查與測試要求見[開發指南](../development.md#新增指令)。
支援或限制有變更時，同步更新 MCP 能力回報與 [FUNC 支援表](../supported-functions.md)。

## 提交原則

SPF 問題請提供可公開的頁面 JSON、機型與工具回應，並分開描述監視地址及儲存顯示值。
原生 `.spf` 匯出留在私有證據中，不附到公開 issue 或測試 fixture。

- 保留原始樣本，生成檔另存。
- 文件使用儲存庫相對連結；本機產物與原廠 PDF 不隨 Git 提交。
- 手冊引用保留標題及頁碼。
- 只有使用者明確要求時才升版或打包。
