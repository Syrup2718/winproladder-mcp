# SPF monitor pages

[繁體中文](spf-format.md) | **English**

[Documentation](README.md) · [Features](project/FEATURES.en.md)

`generate_status_page` creates a standalone WinProLadder `.spf` monitor page, separately from
`.ldr` and `.pdw` files. It operates offline; stored `0`/`OFF` text is an initial display value,
not a live PLC reading. For example, ask the agent to create an FBs-20MC `watch.spf` monitoring
R300–R308 in three columns.

```json
{
  "output_name": "watch.spf",
  "page": {
    "name": "Process watch",
    "items": [
      {"ref": "R300", "column_raw": 0, "row": 1, "display_format": "decimal"},
      {"ref": "R301", "column_raw": 3, "row": 1, "display_format": "hex"}
    ]
  }
}
```

The page uses the existing PDW `PdwStatusPage`/`PdwStatusItem` schema:

- Page names use CP950/Big5, up to 100 bytes, without control characters.
- `column_raw` is 0, 3, 6 or 9; `row` starts at 1. Duplicate cells are rejected.
- Display formats are `decimal`, `binary`, `hex`, `text`, `unsigned` and `float`.
- References use existing status-page range, alignment and bank-boundary validation.
  This is not proof of hardware suitability for every CPU.
- Each file contains one page, with up to 1000 items and a payload of at most 65535 bytes.
  These are implementation bounds.

Generation decodes the exact emitted bytes and compares the typed page before an exclusive write.
Outputs include SHA-256, an MCP ResourceLink and an embedded binary resource; files are never
overwritten. `inspect_status_page(path)` reads compatible files inside the workspace.

## Format and evidence boundary

Support is limited to the observed FBs-20MC resource header, one `0x1014` record and the standard
footer. Unknown headers, flags, display codes or additional records are rejected. Parsing retains
the entire input, including the opaque trailer; no lossy editing interface is provided.

Native v3.32 SPF export writes an uninitialized two-byte record trailer, rather than a content
checksum. Inspection retains it; generation writes deterministic zeros. Native export can contain
multiple pages, but this implementation deliberately accepts only a single page.

User-supplied exports establish the single-page framing, CP950 name, R references and three-column
layout. Other references and formats reuse the PDW codec and require their own GUI checks.
Public tests use synthetic data and do not distribute original exports.

## References and stored display values

The reference and stored display text are separate fields: for example, `ref=R300` and
`cached_text=101`. A second user-supplied native export confirms stored strings `101`–`109`
for R300–R308. This does not change the addresses or initialize/write PLC registers.

Inspection returns typed references, coordinates and formats in `page.items`, and stored display
text in `display.items[].cached_text`. The generation API currently writes `0`/`OFF` placeholders;
it has no custom `cached_text` parameter. Individually modified test artifacts do not extend that
API. Whether GUI import retains or refreshes stored values has not been verified.

Offline checks establish framing and fields only. Ladder simulation does not apply to monitor
pages. GUI import of generated artifacts, save/reopen and physical PLC behavior remain unverified.
