# Supported native instructions / 原生指令支援表

[繁體中文首頁](../README.md) · [English home](project/README.en.md) · [中文功能總覽](project/FEATURES.md) · [English features](project/FEATURES.en.md)

本表是 GitHub 訪客可直接閱讀的精簡清單。`✅` 只表示目前 schema 與驗證允許的形式，不代表該 FUNC 的所有 D/P、間接定址、CPU 或 operand 變體。

This is a compact public list. `✅` means only the forms accepted by the current schema and validation; it does not imply every D/P, indirect, CPU-specific, or operand variant.

本表概述 LDR／IR 指令能力，不能直接當成 PDW 的完整支援表；例如 MC/MCE、FOR/NEXT 等
在 PDW 生成路徑仍會拒絕。PDW 的限定具名副程式與接線形式見 [PDW 格式](pdw-format.md)。

This table summarizes LDR/IR instruction capabilities, not unrestricted PDW generation.
PDW still rejects general MC/MCE and loop forms; see [PDW scope](pdw-format.md) for bounded
named subprograms and connected layouts.

`generate_common_fun_ldr` provides a focused parameterized path for MOV, ADD/SUB/MUL/DIV,
INC/DEC, AND/OR/XOR/XNR, CMP/ZNCMP, DIV48/SUM, MEAN/SQRT/NEG/ABS/EXT, ADCNV/MLC,
BITRD/BITWR, all currently supported float operations, FCMP/FZCP, BCD/BIN, LCNV, ordinary
Timer/Counter/UDCTR, accumulative Timer, PID, watchdog/HSCTR selectors, ENCOD/7SG/ASC/HEX conversions,
file/memory-pack operations, system status, comparison contacts, explicit-profile peripheral,
pulse and TPCTL forms, and the sampled table/matrix/packing/shift families.
Each entry becomes one network; EN fields support
basic Boolean expressions including series wiring. Its design sidecar records the evidence source,
FUN number, supported operand form, and verification boundary for every entry. The tool uses the same Production codec
and source/lowered/emitted-byte validation as `generate_ldr`.

| FUNC | Instruction / 指令 | Decode / 解析 | Generate / 產生 | Offline model / 離線模型 | Main boundary / 主要邊界 |
| --- | --- | :---: | :---: | :---: | --- |
| — | Ordinary Timer / 一般計時器 | ✅ | ✅ | ✅ | Constant or direct R/D PV; comparison enable; model requires matching factory timer bands / PV 為常數或直接 R/D，可接比較 EN；模型須符合出廠計時器時基區段 |
| — | MC / MCE | ✅ | ✅ | — | Matched, non-overlapping regions / 區域必須配對且不可重疊 |
| — | DIFU / DIFD | ✅ | ✅ | ✅ | Y/M destinations / Y、M 目的元件 |
| — | FOR / BREAK / NEXT | ✅ | ✅ | — | Matched loop structure / 迴圈結構必須配對 |
| 07P | UDCTR | ✅ | ✅ | — | 16-bit sampled form / 已取樣的 16 位元形式 |
| 06 | Bit shift / 位元移位 | ✅ | ✅ | — | Direct sampled form / 直接定址取樣形式 |
| 08–10 | MOV, MOV/, TOGG | ✅ | ✅ | ✅ | MOV direct/signed constant source; OR destination; TOGG Y/M / MOV 直接或有號常數來源、OR 目的地；TOGG 使用 Y/M |
| 11–14 | ADD, SUB, MUL, DIV | ✅ | ✅ | ✅ | Register or signed constant Sb; SUB/MUL/DIV register and negative-constant forms are inferred / 支援暫存器或有號常數 Sb；SUB/MUL/DIV 暫存器及負常數形式為 inferred |
| 15–16 | INC, DEC | ✅ | ✅ | ✅ | Direct R/D destination / 直接 R/D 目的元件 |
| 17 | CMP | ✅ | ✅ | ✅ | Direct register comparison / 直接暫存器比較 |
| 18–19 | AND, OR | ✅ | ✅ | ✅ | Direct R/D operands / 直接 R/D 運算元 |
| 20–21 | BCD, BIN | ✅ | ✅ | ✅ | Sampled 16-bit forms / 已取樣的 16 位元形式 |
| 23–24 | DIV48, SUM | ✅ | ✅ | — | Fixed multiword and length rules / 固定多字組與長度規則 |
| 25–29 | MEAN, SQRT, NEG, ABS, EXT | ✅ | ✅ | — | Direct R/D forms; MEAN register N is sampled and constant N=2..256 is inferred / 直接 R/D；MEAN 暫存器 N 有樣本，常數 N=2..256 為 inferred |
| 30 | PID | ✅ | ✅ | — | Constant/direct R/D Ts in 10 ms units; connected `pid_control`; no numerical model / Ts 為常數或直接 R/D、單位 10 ms；支援連接式 `pid_control`，無數值執行模型 |
| 31 | CRC16 | ✅ | ⚠️ | — | Sampled MD=1 encoding; manual marks it reserved / 僅 MD=1 取樣編碼，手冊標為保留 |
| 32–34 | ADCNV, LCNV, MLC | ✅ | ✅ | — | ADCNV Pl=0 sampled; Pl=1 is rejected after a failed GUI probe / ADCNV Pl=0 有樣本；Pl=1 經 GUI 探測證實錯誤後已拒絕 |
| 35–37 | XOR, XNR, ZNCMP | ✅ | ✅ | ✅ | Sampled 16-bit forms / 已取樣的 16 位元形式 |
| 40–49 | BITRD, BITWR, bit/nibble/byte move and pack / 位元、半位元組與 byte 搬移組合 | ✅ | ✅ | — | Direct supported word banks / 支援的直接 word bank |
| 50–59 | BDIST, shifts, rotates, Gray/BIN, DECOD, ENCOD, 7SG | ✅ | ✅ | — | Sampled non-P forms and bounded lengths / 已取樣非 P 形式與有限長度 |
| 60–65 | ASC, SEC, HMS, HEX, ASCII, LBL | ✅ | ✅ | — | ASCII is limited; labels are 1–6 alphanumeric characters / ASCII 有限；標籤為 1–6 位英數字 |
| 66 | JMP | ✅ | ⚠️ | — | Exact complete sampled program only / 僅限完整且逐 byte 相同的取樣程式 |
| 67 | CALL | ✅ | ⚠️ | ⚠️ | PDW inspection checks native RTC weekday targets and the sampled unconditional call to label `8`. Generation and simulation remain limited to named parameter-copy `table_call` with LBL/RTS / PDW 可核對原生 RTC 週碼呼叫及取樣的無條件標籤 `8` 呼叫；生成與模擬限搭配 LBL／RTS 的具名參數複製 `table_call` |
| 68 | RTS | ✅ | ⚠️ | ⚠️ | Explicit `return` in linked named subprograms; bounded depth, no recursion / 限連結具名副程式的明確 `return`，深度有界且禁止遞迴 |
| 74 | IMDIO | ✅ | ✅ | — | Main-unit I/O with explicit contract / 主機 I/O 且必須明確宣告契約 |
| 76–80 | TKEY, HKEY, DSW, 7SGDL, MUXI | ✅ | ✅ | — | Explicit physical I/O and exclusive work areas / 明確實體 I/O 與獨占工作區 |
| 81–83 | PLSO, PWM, SPD | ✅ | ✅ | — | Sampled modes and hardware-dependent outputs / 已取樣模式，輸出受硬體限制 |
| 84 | TDSP | ✅ | — | — | Exact sample is decode-only / 僅解析精確樣本 |
| 86 | TPCTL | ✅ | ✅ | — | Temperature source depends on PLC configuration / 溫度來源取決於 PLC 設定 |
| 87–89 | Accumulative timers / 積算型計時器 | ✅ | ✅ | ✅ | 10, 100, or 1000 ms time base / 10、100 或 1000 ms 時基 |
| 90–93 | WDT, RSWDT, HSCTR, HSCTW | ✅ | ✅ | — | FUN92 HSC1–3/HSTA is GUI-display verified with explicit CPU profile; FUN93D remains sampled HSC0 only / FUN92 HSC1–3/HSTA 已通過 GUI 顯示驗證且須指定 CPU；FUN93D 僅支援取樣的 HSC0 |
| 94P | ASCWR | ✅ | ⚠️ | — | MD=1 encoding only; runtime semantics unresolved / 僅 MD=1 編碼，執行語意未解決 |
| 95, 98 | RAMP, RAMP2 | ✅ | ✅ | — | Exclusive timer/work-register resources / 計時器與工作暫存器須獨占 |
| 100–104 | Register/table transfers and swap / 暫存器與表格搬移交換 | ✅ | ✅ | — | Direct R/D and supported constant lengths / 直接 R/D 與支援的固定長度 |
| 105–114 | Search, compare, fill, shift, rotate, queue, stack, SORT, Z-WR | ✅ | ✅ | — | Sampled 16-bit non-P forms / 已取樣的 16 位元非 P 形式 |
| 120–130 | Matrix logic, compare, bit read/write/shift/rotate/count / 矩陣邏輯、比較與位元操作 | ✅ | ✅ | — | Direct R/D matrices and bounded lengths / 直接 R/D 矩陣與有限長度 |
| 150P | M-BUS | ✅ | ✅ | — | Ports 1–4, direct SR and exclusive eight-word WR; no live communication model / 埠 1–4、直接 SR 與獨占八字 WR，無實際通訊模型 |
| 160, 161P, 162 | File register and memory pack read/write / 檔案暫存器與記憶體封包讀寫 | ✅ | ✅ | — | Sampled banks, offsets, and lengths / 已取樣 bank、offset 與長度 |
| 170–175 | Comparison contacts / 比較接點 | ✅ | ✅ | ✅ | Register forms confirmed in first/series positions; constant Sb 0..32767 is inferred except sampled FUN175 series; exact R100 > 0 / < 100 / D1 = 1 chain is GUI-display verified; no OR form / 暫存器形式已確認首段／串聯位置；常數 Sb 0..32767 除 FUN175 串聯樣本外為 inferred；指定三段鏈已通過 GUI 顯示驗證；不支援 OR |
| 190 | System status / 系統狀態 | ✅ | ✅ | — | Hardware-dependent extent / 範圍取決於硬體 |
| 200–208 | I→F, F→I, FADD, FSUB, FMUL, FDIV, FCMP, FZCP, FSQR | ✅ | ✅ | — | Supported float banks and finite binary32 constants / 支援的浮點 bank 與有限 binary32 常數 |
| 209–220 | FSIN, FCOS, FTAN, FNEG, FABS, FLN, FEXP, FLOG, FPOW, FASIN, FACOS, FATAN | ✅ | ✅ | — | Sampled direct forms; angle and error rules vary / 已取樣直接形式；角度與錯誤規則依指令而異 |

## Status notes / 狀態說明

- `✅`: supported within the documented subset / 在文件所述子集內支援。
- `⚠️`: generation is deliberately restricted or encoding-only / 產生受到刻意限制或僅保證編碼。
- `—`: not implemented for that stage / 該階段尚未實作。
- Offline model means a bounded deterministic scan model, not PLC emulation / 離線模型是有限且確定性的掃描模型，不是 PLC 模擬器。
- GUI import and physical PLC execution remain user verification steps / GUI 匯入與實體 PLC 執行仍由使用者驗證。

For exact operands, device ranges, status pins, work areas, and evidence, call `get_instruction_capabilities` without a family to list choices, then call it again with the selected family.

若要查詢精確運算元、元件範圍、狀態腳位、工作區與證據，請先不指定 family 呼叫 `get_instruction_capabilities` 列出族群，再指定族群查詢詳細資料。
