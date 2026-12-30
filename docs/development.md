# 開發指南

[文件索引](README.md) · [專案架構](../ARCHITECTURE.md) · [Agent 指南](agent-guide.md) · [貢獻指南](project/CONTRIBUTING.md)

## 開發環境

```powershell
uv sync --locked
```

主要目錄：

```text
src/winproladder_mcp/  MCP、IR、編解碼、配方與模擬
tests/                 單元、合成 fixtures 與 stdio MCP 整合測試
examples/              IR JSON 範例
scripts/               驗證、診斷與範例工具
docs/                  使用與工程文件
```

本機產物放在 `artifacts/`、`tmp/`、`.venv/` 或 `.install/`，不應混入原始樣本。

## Git 工作流程

分支與 Pull Request 規範以 [AGENTS.md 的 Git workflow](../AGENTS.md#git-workflow) 為唯一依據。
日常小型修改不強制建立分支或 PR；同一任務若已使用暫時分支，後續修改、測試與 review
修正沿用該分支。是否使用分支不影響下列驗證要求。

## 必要檢查

一般修改執行統一的快速驗證。專案目前沒有可靠的受影響測試選擇器，因此 `--quick`
仍會執行完整測試：

```powershell
uv run python scripts/validate.py --quick
```

合併前或 CI 的 Linux job 執行完整驗證：

```powershell
uv run python scripts/validate.py --full
```

兩種模式都會檢查 Ruff format、Ruff lint、strict mypy 與測試。`--full` 另要求 90%
總 coverage、啟動真實 stdio MCP self-check，並以 workspace audit `--check` 阻擋原始碼、
文件與公開測試 fixture 的完整性錯誤。本機輸出中的歷史 broken links 不會阻擋驗證。

Coverage 同時計算程式行與條件分支；它代表測試執行範圍，不是功能正確率或 PLC 驗證結果。
補測試時優先處理檔案／工作區邊界、失敗時保留原始資料、來源與輸出驗證，以及已公開支援的
行為模型。使用獨立預期值、合成 fixtures 與必要的故障注入；不要為拉高百分比改動排除項目或
降低門檻。完整驗證的 `coverage.json` 位於該次 `tmp/validation/<run-id>/`，可查看未覆蓋行與分支。

每一步的命令、結果、耗時及 log 路徑會寫入 `tmp/validation/latest.json`；各步驟的
redacted logs 位於同一次 run 的子目錄。即使其中一步失敗，驗證仍會完成其餘步驟並以
非零狀態結束。`setup check` 會驗證工具列舉、`.ldr` 產生、acceptance、SHA-256、資源下載
及元件註解檔。

公開發布閘門會直接保留 pytest 中的發布驗收證據，操作見[發布流程](project/RELEASING.md#2-驗證與發布說明)。
需要單獨診斷發布驗收時，先建立新的空工作目錄並放入工作區政策；驗證器要求 root 已存在。
以下命令在 repository 根目錄執行，目錄名稱須尚未使用：

```powershell
New-Item -ItemType Directory -Force -Path tmp | Out-Null
New-Item -ItemType Directory -Path tmp/release-check-new -ErrorAction Stop
Copy-Item -LiteralPath .winproladder-policy.json -Destination tmp/release-check-new/.winproladder-policy.json
uv run python scripts/verify_release.py --root tmp/release-check-new
```

## 架構與生成契約

模組責任、依賴方向、LDR 產生管線與驗證層級以根目錄
[ARCHITECTURE.md](../ARCHITECTURE.md) 為唯一架構依據。Ladder 生成限制、手冊證據與交付規則
以 [Agent 操作指南](agent-guide.md) 為準，本頁只記錄開發與驗證流程。

調整 MCP 說明時，以 [使用參考](reference.md#按需查詢-mcp)集中記錄查詢入口。
`tools/list` 保留參數描述、必要欄位、預設值與限制。細部 IR schema 由模型產生，避免在工具說明或文件手動複製。
`tests/test_mcp.py` 驗證工具探索，`tests/test_compact_responses.py` 比對精簡回應、單一 schema 與完整回應。

## 新增指令

1. 先核對手冊的 operand、模式、單位及 CPU 差異。
2. 使用有權處理、且只保存在 private evidence suite 的匯出確認實際 bytes，不以 FUNC 編號猜 opcode。
3. 實作 schema、編碼、解碼、資源引用與 I/O 檢查。
4. 公開測試加入參數化 round-trip、邊界、反例及 MCP 交付；私有 suite 保留原始 bytes 比對。
5. 更新 capabilities 與對應工程證據文件。

PLC 語意與 serialization 支援的區分以 [Agent 操作指南](agent-guide.md#指令與格式證據) 為準。

## 私有互通證據

原始匯出、截圖、手冊與逆向工具位於 repository 外的 private evidence suite。公開專案不得
依賴該目錄才能安裝或測試。未知 header、trailer 或 opcode 必須保留或明確拒絕。

## 發布

日常修改不升版、不打包。只有明確安排發布時才更新版本；只有明確要求安裝包時才執行 `uv build`。發布前應在乾淨環境安裝產物並重新執行 MCP 自我檢查。
