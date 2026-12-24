# WinProLadder MCP v1.1.1

- Release date: 2026-11-10 (UTC)
- Tag: [`v1.1.1`](https://github.com/Syrup2718/winproladder-mcp/releases/tag/v1.1.1)
- Commit: [`69afeef`](https://github.com/Syrup2718/winproladder-mcp/commit/69afeef3b8e5967948ed64e670689eb85839f62b)
- Compare: [v1.1.0 → v1.1.1](https://github.com/Syrup2718/winproladder-mcp/compare/v1.1.0...v1.1.1)

## 繁體中文

本版統一精簡回應、驗證證據及工具界線，並整合 FBs-32MC PDW。

### 變更內容

#### 新增 / Added

- **PDW 型號**：整合 FBs-32MC 回存樣本版面，對應 `FBs-32MC-test30`，加入解析、重建與專案產生回歸檢查。
- **診斷與 profile**：產檔失敗提供穩定錯誤碼、`written=false` 及同名建議名稱；高階產生接受 `target_profile`，顯示實際 recipe 欄位、假設 profile 與適用的 timer 警告。

#### 變更 / Changed

- **回應預設**：預設採 compact 並標示 `response_mode`；以 `--full-responses` 取得完整回應。
- **證據分級**：區分本次 artifact、既有 payload anchor 與實體 PLC 證據，取代含糊的 `import_verified`。
- **Schema 與說明**：精簡全域 instructions 及 `tools/list`；完整 Ladder／Network schema 改由 `get_design_guide(detail=true)` 提供，執行期 Pydantic 驗證保留。RTC schema 加入具名範圍，PDW 新建／另存與工具選用界線更清楚。
- **工作區稽核**：分開回報原始內容與本機產物的失效連結。

#### 移除 / Removed

- **舊工具**：移除 `create_ldr`、`create_start_stop`，改用高階產生器；指令族群列表併入 `get_instruction_capabilities`。介面整理後為 19 個基礎工具加 4 個實驗性 PDW 工具，共 **23 個**。

#### 修正 / Fixed

- **驗證警告**：修正 compact artifact 漏掉巢狀 LDR 警告；文字、頂層 `warnings` 與 `validation.warnings` 一致，加入 arithmetic 警告的 stdio 回歸檢查。

#### 安全性 / Security

- **傳遞依賴**：更新鎖定的 `certifi` 與 `PyJWT` 以處理當時已知安全公告；原紀錄未列公告編號。

### 升級與相容性

- **必要操作**：更新至本版來源並同步鎖定依賴，重新連接 MCP client。歷史版本不包含後續版本才新增的功能。
- **呼叫遷移**：改用高階產生器及 `get_instruction_capabilities`；需要完整 schema 時呼叫 `get_design_guide(detail=true)`。需要完整回應時使用 `--full-responses`，不要依賴舊 `import_verified` 欄位。

### 已知限制

- **離線範圍**：本工具不連線、下載或控制 PLC；離線檢查不能代替 GUI 匯入、GUI 編譯及實體 PLC 驗證。
- **PDW／計時**：PDW 仍屬實驗功能；未指定 profile 時的假設與 timer 時間基準警告須逐項確認。未提供全產物 GUI 另存回讀、編譯或 PLC 驗證。

### 驗證結果

- **跨平台 CI**：原發布文字未附可核對的跨平台 CI run，本次僅整理歷史文字，不補列通過結果。
- **公開發布閘門**：原發布文字未記錄完整閘門結果、測試數或 coverage；未以新版數字回填。
- **發布驗收**：原發布文字未列 manifest 狀態或發布驗收案例數；本次未重新執行舊版。

## English

This release aligns compact responses, verification evidence and tool boundaries, and integrates FBs-32MC PDW support.

### Changes

#### Added

- **PDW model**: Integrated the saved FBs-32MC layout with `FBs-32MC-test30` and parse/rebuild/project-generation regressions.
- **Diagnostics and profiles**: Stable error codes, `written=false` and alternate-name suggestions; high-level generation accepts `target_profile` and reports recipe-relevant fields, assumed profiles and applicable timer warnings.

#### Changed

- **Response default**: Compact responses expose `response_mode`; use `--full-responses` for full output.
- **Evidence levels**: Distinguish exact-artifact, prior-payload-anchor and physical-PLC evidence instead of ambiguous `import_verified` claims.
- **Schemas and guidance**: Shorter global instructions and `tools/list`; full Ladder/Network schemas move to `get_design_guide(detail=true)` while runtime Pydantic checks remain. RTC fields gain named ranges, and PDW create/revise and tool-selection boundaries are clarified.
- **Workspace audit**: Report broken source links separately from local-output links.

#### Removed

- **Legacy tools**: Removed `create_ldr` and `create_start_stop` in favor of high-level generators; family listing moves into `get_instruction_capabilities`. The revised surface exposes 19 base plus four experimental PDW tools, totaling **23**.

#### Fixed

- **Validation warnings**: Fixed missing nested LDR warnings in compact artifacts; text, top-level `warnings` and `validation.warnings` agree, with an arithmetic-warning stdio regression.

#### Security

- **Transitive dependencies**: Updated locked `certifi` and `PyJWT` for then-known security advisories; advisory identifiers were not listed in the original record.

### Upgrade and compatibility

- **Required action**: Update to this version’s source and synchronize locked dependencies, then reconnect the MCP client. Later features are not included in historical versions.
- **Call migration**: Use high-level generators and `get_instruction_capabilities`; request complete schemas with `get_design_guide(detail=true)`. Use `--full-responses` when needed and migrate away from `import_verified`.

### Known limitations

- **Offline scope**: The tool does not connect to, download to or control a PLC. Offline checks do not replace GUI import, GUI compilation or physical PLC verification.
- **PDW/timing**: PDW remains experimental; review assumed-profile and timer-time-base warnings individually. Universal GUI save/read-back, compilation and PLC verification are not established.

### Validation

- **Cross-platform CI**: The original notes did not link a verifiable cross-platform run; this editorial update does not add a success claim.
- **Public release gate**: Complete gate results, test count or coverage were not recorded in the original notes; no newer figures are substituted.
- **Release acceptance**: The original notes did not list manifest status or a release-scenario count; historical code was not rerun for this edit.

## 下載與連結 / Downloads and links

- [Source ZIP](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.1.1.zip)
- [Source tar.gz](https://github.com/Syrup2718/winproladder-mcp/archive/refs/tags/v1.1.1.tar.gz)
- 本版僅有 GitHub 原始碼封存，沒有附加安裝包。 / GitHub source archives only; no attached installers.
- 本版 tag 未保留文件頁，歷史功能依本頁紀錄；不提供指向不存在頁面的連結。 / This tag does not retain documentation pages; this release page records historical behavior.
