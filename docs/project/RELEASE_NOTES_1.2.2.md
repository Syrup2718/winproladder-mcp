# WinProLadder MCP v1.2.2

修正網路修改的安全檢查、三項離線模擬錯誤，並改善原生 FUN 選用引導。
本專案仍為離線檔案工具，不連線、下載或控制 PLC。

## 升級注意

- `modify_network` 現在必須提供完整 `io_contract`。
- `strict_writers` 預設為 `true`，拒絕跨網路重複 normal-coil writer；明確設為
  `false` 時仍會回報衝突。SET/RESET-only sharing 沿用原有規則。
- 修改後仍有未知網路時拒絕寫檔；`allow_unverified=true` 只確認缺少 GUI 匯入驗證，
  不會略過 I/O、writer、工作區政策或其他驗證。

## 修正與改善

- 編輯路徑檢查來源、lowered program 及實際輸出 bytes 的 I/O／writer。
- 修正負除數的商／餘數，以及無號運算負常數的 16-bit 解讀。
- CMP／ZNCMP 停用時保留當前輸出。
- 預設指南與指令查詢提供需求到原生 FUN 的對照，優先檢查 LCNV、INC／DEC 等指令；
  使用算術替代時應說明原因，不能只因缺少模擬就替換。
- 對相接的偏移／縮放算術提供 LCNV 提示，不自動重寫，也不保證語意等價。
  LCNV 需要明確初始化的參數表，仍無離線執行模型。

仍提供 24 個 MCP tools 與 131 個 Common FUN evidence keys，未新增指令編碼形式或
GUI／PLC 驗證證據。本版不建立 wheel、sdist 或安裝程式，僅發布原始碼。

## English

v1.2.2 fixes edit-path safety checks and offline simulation, and improves native FUN selection.
It remains an offline file tool with 24 MCP tools and 131 Common FUN evidence keys.

**Migration:** supply `io_contract` to `modify_network`. Its `strict_writers` default is now
`true`; explicit `false` reports duplicate normal-coil writers without rejecting them.
SET/RESET-only sharing retains its existing rules. Remaining opaque networks are rejected.
`allow_unverified` never bypasses I/O, writer, or policy checks.

Edits validate source, lowered, and emitted-byte I/O/writers. The offline model now handles
negative divisors and unsigned negative constants consistently, and disabled CMP/ZNCMP retains
current outputs. Task-to-FUN guidance prefers appropriate native instructions, including LCNV;
connected scaling arithmetic gets an advisory hint without automatic rewriting.

LCNV still requires an initialized parameter table and has no offline runtime model. No new
encoding forms, GUI import/save-reopen evidence, or physical-PLC verification are claimed.
Only source archives are published; no wheel, sdist, or installer is produced.

See the [Chinese changelog](CHANGELOG.md) and [English changelog](CHANGELOG.en.md).
