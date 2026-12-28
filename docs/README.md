# 文件

[回到首頁](../README.md)

## 使用

| 文件 | English | 內容 |
| --- | --- | --- |
| [快速開始](quickstart.md) | [Quick start](quickstart.en.md) | 產生第一個 `.ldr` 與元件註解檔 |
| [安裝指南](installation.md) | [Installation](installation.en.md) | 平台、MCP client 設定、一行更新與疑難排解 |
| [功能總覽](project/FEATURES.md) | [Features](project/FEATURES.en.md) | 支援能力、限制與工具分組 |
| [FUNC 支援表](supported-functions.md) | 同頁中英對照 | 原生指令的解析、產生與模擬狀態 |
| [使用參考](reference.md) | [Usage reference](reference.en.md) | 配方、順序控制、自訂 IR 與驗收 |
| [PDW 專案](pdw-format.md) | [PDW support](pdw-format.md) | CPU／profile、直接／範本生成、分區匯出核對、註解與既有表格 |
| [SPF 監視頁](spf-format.md) | [SPF monitor pages](spf-format.en.md) | 獨立監視頁、欄位範例與儲存顯示值的限制 |
| [TAB 暫存器表](tab-format.md) | 同頁中英對照 | 單／多表匯出、動態／固定配置、16／32-bit 與註解 |
| [6NTC 使用與產檔](6ntc.md) | 同頁中英對照 | 24MA 範本、MLC、校正表、負數與模組組態邊界 |
| [驗證範圍](verification.md) | [Verification](verification.en.md) | 離線、GUI 與實體 PLC 驗證的差異 |
| [產生失敗診斷](generation-diagnostics.md) | [Generation diagnostics](generation-diagnostics.en.md) | `.ldr` 失敗分類、證據缺口與安全恢復 |

## 開發

| 文件 | 內容 |
| --- | --- |
| [專案架構](../ARCHITECTURE.md) | 系統邊界、模組責任、依賴方向與產檔驗證管線 |
| [Agent 指南](agent-guide.md) | MCP 工具選擇與交付規則 |
| [開發指南](development.md) | 環境、測試與新增指令流程 |
| [公開發布安全](release-security.md) | 私人／公開資料隔離、同步閘門與 GitHub 殘留風險 |
| [發布流程](project/RELEASING.md) | 版本整理、完整檢查、合併 main、標籤與 GitHub Release 流程 |
| [Release 固定範本](project/RELEASE_TEMPLATE.md) | 每版一致的中英文分類、升級、限制、驗證與下載格式 |
| [LDR 格式](ldr-format.md) | 容器、record、CRC、原生匯出註解與未知資料保留 |
| [邏輯最佳化](logic-optimization.md) | 接圖簡化及安全限制 |
| [手冊與 RTC](manual-limits-rtc.md) | 運算元範圍與萬年曆參考 |

本目錄說明目前原始碼的功能與用法。各正式版本的交付內容依
[發布說明](project/RELEASING.md#歷史發布說明)；版本差異集中於
[CHANGELOG](project/CHANGELOG.md)（[English](project/CHANGELOG.en.md)）。
細部指令能力請使用 MCP 的 `get_instruction_capabilities` 查詢；未指定 family 時會先列出可用族群。
公開回歸測試位於 `tests/`，受限制的互通證據另存於 repository 外。
