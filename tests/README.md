# 測試

[首頁](../README.md) · [驗證範圍](../docs/verification.md)

完整開發驗證包含格式、lint、型別、測試、coverage、MCP 自檢與 workspace audit：

```powershell
uv run python scripts/validate.py --full
```

只執行 pytest：

```powershell
uv run python -m pytest -q
```

產檔與改寫測試使用本機暫存工作區；其他測試也會檢查原始碼、文件與發布設定。
所有測試均不連線或下載程式到 PLC。

| 分類 | 內容 |
| --- | --- |
| 容器格式 | 合成 LDR／PDW、CRC／checksum、容器解析與逐 byte 往返 |
| PDW 專案 | 八種機型無範本生成、獨立原生讀取算法、註解、狀態頁、表格與限定副程式 |
| SPF 監視頁 | 合成單頁容器、座標與顯示格式、未知欄位拒絕及原始 trailer 保留 |
| TAB 暫存器表 | 合成單／多表、動態／固定配置、16／32-bit、CP950 註解、雙 buffer 與長度檢查 |
| 編譯與政策 | Ladder IR、接圖、I/O 契約、M→M 政策、writer 檢查 |
| 配方與模型 | 控制配方、順序控制、Timer/Counter、acceptance |
| 原生指令 | 參數化 operand、邊界、反例、CRC 與解碼回讀 |
| MCP 與交付 | stdio 工具、ResourceLink、`.ldr`／`.pdw`／`.spf`／`.tab` 與元件註解下載 |
| 檔案邊界 | 路徑越界、symlink／junction、大小限制、讀取中增長、失敗時保留原檔 |
| 安裝與更新 | 設定合併／備份、Unicode 路徑、並行修改、Git fast-forward 與拒絕不安全狀態 |
| 文件與發布 | 文件連結、範例、能力描述及發布設定 |

`fixtures/` 只保存可公開、專案自行建立的結構資料。原始 WinProLadder 匯出、客戶檔案、
截圖及 byte-anchor 測試保存在 repository 外的 private evidence suite。

測試通過只代表所測的編碼、政策及模型成立，不會自動取得 WinProLadder GUI 或實體 PLC 驗證狀態。
Coverage 的判讀與檢查要求見 [開發指南](../docs/development.md#必要檢查)。
