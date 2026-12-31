# SPF monitor pages

[繁體中文](spf-format.md) | **English**

[Documentation](README.md) · [Features](project/FEATURES.en.md)

`generate_status_page` creates a standalone WinProLadder `.spf` file with one or more monitor
pages. It operates offline; stored `0`/`OFF` text is an initial display value,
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

To put multiple pages in one file, pass an array to the same `page` parameter. The file stores
pages in the order given. Each page uses the existing PDW `PdwStatusPage`/`PdwStatusItem` schema:

- Page names use CP950/Big5, up to 100 bytes, without control characters.
- `column_raw` is 0, 3, 6 or 9; `row` starts at 1. Duplicate cells are rejected.
- Display formats are `decimal`, `binary`, `hex`, `text`, `unsigned` and `float`.
- References use existing status-page range, alignment and bank-boundary validation.
  This is not proof of hardware suitability for every CPU.
- Each file contains 1..100 uniquely named pages, with up to 1000 items and a 65535-byte payload
  per page. These are implementation bounds.

Generation decodes the exact emitted bytes and compares all typed pages before an exclusive write.
Outputs include SHA-256, an MCP ResourceLink and an embedded binary resource; files are never
overwritten. `inspect_status_page(path)` reads compatible files inside the workspace.

## Format and evidence boundary

Support is limited to the observed FBs-20MC resource header, ordered `0x1014` records and the
standard footer. Unknown headers, flags, display codes or record types are rejected. Parsing
retains the entire input, including the opaque record trailers.

Native v3.32 SPF export writes an uninitialized two-byte record trailer, rather than a content
checksum. Inspection retains it for each record; generation writes deterministic zeros.

User-supplied exports establish single- and two-page framing, CP950 names, R references and three-column
layout. Other references and formats reuse the PDW codec and require their own GUI checks.
Public tests use synthetic data and do not distribute original exports.

## References and stored display values

The reference and stored display text are separate fields: for example, `ref=R300` and
`cached_text=101`. A second user-supplied native export confirms stored strings `101`–`109`
for R300–R308. This does not change the addresses or initialize/write PLC registers.

Inspection returns typed references, coordinates and formats in `pages`. Each corresponding entry
in `displays` contains `items[].cached_text`, `record_offset` and `record_trailer_hex`. Generation
and inspection return `page_count`. The original `page` field and inspection fields `display` and
`record_trailer_hex` are populated for single-page files and are `null` for multi-page files.
The generation API currently writes `0`/`OFF` placeholders;
it has no custom `cached_text` parameter. Individually modified test artifacts do not extend that
API. Whether GUI import retains or refreshes stored values has not been verified.

Offline checks establish framing and fields only. Ladder simulation does not apply to monitor
pages. GUI import of generated artifacts, save/reopen and physical PLC behavior remain unverified.
