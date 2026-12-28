# 發布流程

本流程適用於每一版正式發布。版本歷史見 [CHANGELOG](CHANGELOG.md)，
發布說明使用 [固定範本](RELEASE_TEMPLATE.md)；已發布範例見
[v1.3.3 發布說明](RELEASE_NOTES_1.3.3.md)。
本流程不建立 wheel、sdist 或安裝程式；需要時須另外明確安排。

## 發布說明規格

- **標題**：GitHub 的 `Release title` 只填版本號 `X.Y.Z`（例如 `1.3.3`），tag 使用 `vX.Y.Z`。
  不在標題加入專案名稱、功能摘要或其他前後綴；notes 本文的完整專案名稱不受影響。
- **檔案**：每版以 `docs/project/RELEASE_NOTES_X.Y.Z.md` 作為發布文字的唯一來源。
  以腳本從範本產生並填完所有 `{{...}}`；GitHub Release body 直接使用該檔全文。
- **開頭資訊**：依序列出實際 UTC 發布日期、tag、程式／版本提交的完整 commit 連結與前版比較連結。
  草稿日期可暫留佔位；正式發布前必須填入實際日期，不以開發或測試日期替代。
  `Code commit` 記錄最後的程式或版本提交；tag 若另含其後的發布文件／徽章更新，須在驗證
  結果交代差異並確認沒有執行期變更。發布後另以 GitHub API 核對 tag 的完整 SHA。
- **語言順序**：先繁體中文，再 English，最後共用「下載與連結 / Downloads and links」。
  中英文的變更、數字、限制與驗證狀態必須相同。
- **固定章節**：每種語言依序保留「變更內容、升級與相容性、已知限制、驗證結果」；
  開頭只用一句話交代本版重點，其餘使用條列。沒有必要操作或已知限制時明寫「無」／`None`。
- **變更分類**：依 Added、Changed、Deprecated、Removed、Fixed、Security 排列。
  空分類整段移除，不留空標題或為湊分類編造修正。繁中標題保留英文分類名，便於跨版本比對。
- **條列寫法**：每項以 `**功能或工具名稱**：` 開始，交代使用者可觀察到的結果；
  修正項寫清楚觸發條件與前後行為，棄用／移除項提供替代方式。不要貼完整 git log、研究過程或重複規劃敘述。
- **相容性**：說明更新／重連方式、破壞性變更及遷移步驟、執行期依賴變化。
  不以「沒有移除工具」推論所有輸入格式均相容；欄位、預設值及限制變更須明列。
- **驗證**：列出有連結的跨平台 CI、公開發布閘門、實測 coverage、測試／工具／驗收案例數。
  結果須來自本版實際紀錄，不能複製前版數字。CI SHA 與 tag SHA 不同時交代差異及為何適用；
  不能把執行期程式變更當成文件差異。GUI 匯入、另存回讀、GUI 編譯、MCP 模擬及 PLC 分開記錄。
- **下載與文件**：只列實際存在的附件；僅提供 GitHub 原始碼 ZIP／tar.gz 時明說。
  所有公開說明連結使用絕對 URL，文件固定指向本版 tag，避免相對路徑在 Release 頁失效或內容隨 main 漂移。
- **CHANGELOG**：中英文同步採用 `## X.Y.Z — YYYY-MM-DD`，最新版本在上，按同一套分類保留使用者變更。
  驗證細節與下載說明放在 release notes，不在兩處維護完整重複報告。未發布版本使用 `Unreleased`，正式發布後不得仍寫「發布準備」。
- **既有版本修訂**：文字排版或勘誤可更新 Release body 與對應 notes；保留原 tag、commit、發布日期與驗證證據。
  不為文字修訂移動 tag，也不把發布後新增的文件規範列為原版已交付功能。歷史版本不必為套版改寫技術事實。
  原文未記錄的 CI、coverage、閘門或 manifest 必須明寫「未記錄」，不得當成失敗或以新版結果回填。
  本版 tag 沒有文件頁時保留缺口說明，不建立失效的版本文件連結；首次穩定版的 Compare 欄明寫無前版。

### 歷史發布說明

下列 notes 與對應 GitHub Release 使用相同版面；歷史整理不代表重新執行舊版驗證。

| 版本 | 發布日期（UTC） | 本機說明 |
| --- | --- | --- |
| [v1.3.3](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.3) | 2026-12-24 | [Release notes](RELEASE_NOTES_1.3.3.md) |
| [v1.3.2](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.2) | 2026-12-23 | [Release notes](RELEASE_NOTES_1.3.2.md) |
| [v1.3.1](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.1) | 2026-12-08 | [Release notes](RELEASE_NOTES_1.3.1.md) |
| [v1.3.0](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.3.0) | 2026-12-04 | [Release notes](RELEASE_NOTES_1.3.0.md) |
| [v1.2.2](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.2.2) | 2026-12-01 | [Release notes](RELEASE_NOTES_1.2.2.md) |
| [v1.2.1](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.2.1) | 2026-11-24 | [Release notes](RELEASE_NOTES_1.2.1.md) |
| [v1.2.0](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.2.0) | 2026-11-23 | [Release notes](RELEASE_NOTES_1.2.0.md) |
| [v1.1.1](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.1.1) | 2026-11-10 | [Release notes](RELEASE_NOTES_1.1.1.md) |
| [v1.1.0](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.1.0) | 2026-11-05 | [Release notes](RELEASE_NOTES_1.1.0.md) |
| [v1.0.0](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.0.0) | 2026-10-21 | [Release notes](RELEASE_NOTES_1.0.0.md) |

分類參考 [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)；
分類下用短條列呈現功能與修正的實例見 [Ruff Release](https://github.com/astral-sh/ruff/releases/tag/0.17.8)。
本專案另固定升級、限制與驗證章節，保留離線 PLC 檔案工具的證據邊界。

## 1. 整理與審核

確認 `git status --short`、`git diff --check` 與全部差異，保留現有工作。
`pyproject.toml` 是唯一手動維護的版本來源。下列命令只填一次目標版號，
腳本會更新該欄位並執行 `uv lock`。MCP 從安裝套件的 metadata 取得版本，
三語首頁的版本徽章則直接讀 GitHub Latest Release。

```powershell
uv run --no-project python scripts/prepare_release.py version 1.3.4
```

將使用者可見的變更整理到中英文 CHANGELOG 的 `Unreleased`，發布說明直接引用這兩段。
功能總覽和 API 文件只更新實際變更的內容。
工具數、支援範圍及驗證紀錄依本版實際結果填寫，勿將部分回讀或顯示成功擴大為實機驗證。

私人 PDW、LDR、SPF、TAB、截圖、原生匯出與私人研究腳本必須留在 Git 外；公開測試使用合成資料。
只 stage 經複核的原始碼、測試、設定與文件，不使用 `git add -A`。
遵守 [公開發布安全](../release-security.md)：發布須從隔離公開 checkout 進行，
只移植已審核的檔案，不合併私人 Git 歷史或複製 `.git`。

## 2. 驗證與發布說明

對乾淨、已標記的公開 checkout 執行：

```powershell
pwsh -File scripts/check_public_release.ps1
```

閘門執行一次 Ruff format/lint、strict mypy、測試、90% coverage、stdio MCP
self-check 與 workspace audit。它直接收集該次 pytest 執行的發布驗收 manifest，
無須另跑 `validate.py` 或 `verify_release.py`。終端顯示各步結果和摘要，
完整日誌及 `release-evidence.json` 留在同次 `tmp/validation/<run-id>/`。

以通過的驗證摘要產生發布說明。預設用目前 HEAD 作為程式提交；若已新增文件提交，
用 `--code-ref` 指向原程式提交，並提供同提交的摘要：

```powershell
uv run --no-project python scripts/prepare_release.py notes --evidence tmp/validation/<run-id>/release-evidence.json
```

草稿會自動填版本、前版、提交、變更條目與本機數據，並保留需人工填寫的內容。
每版草稿只建立一次。日後編修原檔，填入跨平台 CI、相容性、適用範圍與實際驗證限制。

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
`vX.Y.Z` 標籤及 GitHub Release。不得移動或覆寫既有標籤。

- 填完草稿後，使用 `uv run --no-project python scripts/prepare_release.py finalize --date YYYY-MM-DD`
  寫入當日 UTC 日期，並將中英文 `Unreleased` 同步移入版本段落。複核再提交文件。
- 發布前依上述規格逐項複核，確認 notes 無佔位文字、失效連結、過期「發布準備」或未確認的成功宣稱。
- GitHub Release body 使用本版 release notes 全文，原始碼封存不含私人範本與驗證證據。
- 發布後重新讀取 GitHub Release，核對 body 與 notes 一致、tag 指向預期 commit、日期及附件正確。
- 確認 GitHub Latest 指向預期版本；預發布版本不得標為正式最新版。
