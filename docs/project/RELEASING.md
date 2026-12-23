# 發布流程

本流程適用於目前的 v1.3.2 發布準備。版本內容見
[CHANGELOG](CHANGELOG.md) 與 [v1.3.2 發布說明](RELEASE_NOTES_1.3.2.md)。
本流程不建立 wheel、sdist 或安裝程式；需要時須另外明確安排。

## 1. 整理與審核

確認 `git status --short`、`git diff --check` 與全部差異，保留現有工作。
版本須在 `pyproject.toml`、`src/winproladder_mcp/__init__.py` 及 `uv.lock` 一致。
同步中英文首頁、功能總覽、CHANGELOG、發布說明、工具數與能力限制。
1.3.2 應包含 SPF、單／多表 TAB 與 PDW 暫存器表編輯，共 29 個工具；固定配置依
word 長度驗證。核對單表與合併 TAB 的 GUI 證據，勿將部分回讀或顯示成功擴大為實機驗證。

私人 PDW、LDR、SPF、TAB、截圖、原生匯出與私人研究腳本必須留在 Git 外；公開測試使用合成資料。
只 stage 經複核的原始碼、測試、設定與文件，不使用 `git add -A`。
遵守 [公開發布安全](../release-security.md)：發布須從隔離公開 checkout 進行，
只移植已審核的檔案，不合併私人 Git 歷史或複製 `.git`。

## 2. 必要檢查

```powershell
uv sync --locked
uv run python scripts/validate.py --full
New-Item -ItemType Directory -Force -Path tmp | Out-Null
New-Item -ItemType Directory -Path tmp/release-check-new -ErrorAction Stop
Copy-Item -LiteralPath .winproladder-policy.json -Destination tmp/release-check-new/.winproladder-policy.json
uv run python scripts/verify_release.py --root tmp/release-check-new
```

完整驗證涵蓋 Ruff format/lint、strict mypy、測試、90% coverage、實際 stdio MCP
self-check 與 workspace audit。另檢查發布 manifest 的狀態及逐案例產物與回讀結果。
上述 `tmp/release-check-new` 必須是新的空目錄；驗證器不會替呼叫者建立 root，也不會
自動複製工作區政策。已有產物時請換一個新名稱。
日誌與產物留在 Git 外或被忽略的本機目錄。

對乾淨、已標記的公開 checkout 執行：

```powershell
pwsh -File scripts/check_public_release.ps1
```

不得使用 `-AllowDirty` 作為發布結果，不得略過或降低任何檢查。
遠端跨平台 CI 亦須通過；本機 Windows 檢查不能替代 Linux/macOS CI。
GUI 開啟、GUI 另存回讀、離線模擬、GUI 編譯與實體 PLC 驗證須分別記錄。

`main` push 會啟動 TDQS 工作流程；GitHub Actions 需設定 repository secret
`TDQS_API_KEY` 並允許 bot 回寫徽章。成功後建立新報告、更新三語 README 的連結；
原始工具 JSON 與評分報告留在 Actions artifacts。評分不取代上述任何專案驗證。

## 3. 合併 main

在同一暫時分支完成同一任務的實作、測試及 review 修正。
使用者授權合併後，確認遠端 main 沒有新變更，再合併已驗證的提交。
需要獨立 CI 或 review 時建立以 main 為 base 的 PR；不可 force push、重寫歷史或刪除分支。
合併後確認已更新的本機 main 包含該提交，再考慮清理分支；清理仍須使用者明確授權。

## 4. 標籤與 GitHub Release

準備版本及合併 main 與公開 Release 是不同動作。使用者要求正式發布後，
確認 main 乾淨、發布閘門與 CI 成功，且同名標籤不存在，再建立指向已驗證 main 的
`v1.3.2` 標籤及 GitHub Release。不得移動或覆寫既有標籤。
發布說明沿用本版 release notes，原始碼封存不含私人範本與驗證證據。
