# PDW support

[文件索引](README.md) · [功能總覽](project/FEATURES.md)

PDW inspection and generation cover the supported layouts and forms documented here.
Standalone `.spf` monitor-page resources have a separate container and narrower support;
see [SPF support](spf-format.en.md). PDW status-page support does not imply support for every SPF.
The public repository contains the parser and generator code, but does not distribute vendor or
customer project files, manuals, or private templates.

## Supported workflow

- Inspect a user-supplied local PDW within the configured workspace.
- Generate equal-length replacements through `generate_pdw`.
- Generate any supported FBs project directly through `generate_project_pdw` without `template_path`,
  using its matching Ladder profile and a complete I/O contract.
- Optionally supply a compatible local template to retain existing configuration.
- Use `patch_pdw_section` with a matching native LDR export for fixed-span typed edits.
- Use `rewrite_pdw_metadata` for program-preserving metadata edits.
- Preserve supported sections, CP950 comments, and selected module records.
- Write to a new file and return it through the MCP artifact resource.

For request examples and the status-page schema lookup, see the [usage reference](reference.en.md).

Both generation tools set the project-tree title to `project_name` when supplied,
otherwise to the output filename without `.pdw`. Names require 1..100 CP950 bytes
without controls (an implementation bound, not a PLC limit). `inspect_pdw` reports
`project_name`. The identity record checksum and following block offsets are updated;
program memory, status pages and settings are unchanged by renaming. Name-length
changes move file offsets, so offsets must be read from the actual returned artifact.

## Limits

- PDW is not a general project editor and does not inherit every LDR instruction capability.
- Unsupported control flow, opaque sections, or incompatible templates are rejected.
- No bundled template implies compatibility with every CPU or WinProLadder version.
- Offline validation does not establish GUI round-trip or physical PLC behavior.

Keep local templates outside the repository and ensure that you have permission to use them.

FBs-24MA is additionally supported for inspection and program-preserving metadata edits
using a user-supplied native file. Template-based recompilation additionally supports the
matching `FBs-24MA` Ladder profile through the same source/lowered/emitted checks. Direct
initialization remains disabled: an existing module record is not evidence for empty CPU defaults.

## Direct generation (v1.3.1)

Omit `template_path` to create a supported FBs project from explicit WinProLadder v3.32 empty-project
defaults. No installed WinProLadder, vendor project, private mask or runtime template is needed.
The container header, identity, memories, empty settings/module records and fresh 256-byte
encoding seed are serialized by the codec. The native memory reader applies XOR with that seed
and the five-byte format key; the stored seed is independent of the user's private exports.
The existing compiler then writes sections, network/component comments, status pages and
supported named subprograms through the same source/lowered/emitted checks and optional acceptance.

Direct generation supports FBs-10MC/14MC/20MC/24MC/32MC/40MC/60MC and 44MN with the same matching
profiles listed below. Other profiles fail rather than inventing their CPU configuration.
New projects have no expansion modules or communication tables; module catalogs can still be
supplied explicitly through the existing module selection interface. Existing-table edits
require template mode.

Defaults match a user-created v3.32 empty FBs-40MC export: the header, decoded primary memory,
secondary data and settings records agree. Existing native 10MC/14MC/24MC/32MC/44MN/60MC exports
confirm the shared initialization fields, and a populated 20MC export confirms its header and
non-program defaults. Applying the shared empty initialization to 20MC is derived from these
exports and the native initializer, which selects these memory defaults by family/version,
not individual model. The newer container revision is applied to older exports' shared layouts;
these are serialization evidence and derivations. Public tests independently
apply the native-reader algorithm using a synthetic seed, and exercise MCP delivery, validation,
comments and bounded scan acceptance. On 2026-12-08 the user reported that all eight generated
empty-network artifacts opened/displayed normally in WinProLadder v3.32. This is GUI display
evidence for those artifacts; no save/reopen comparison, GUI compilation or physical PLC
execution was reported. New program forms require their own checks.

| CPU | `ladder.profile` |
| --- | --- |
| FBs-10MC | `FBs-10MC` |
| FBs-14MC | `FBs-14MC` |
| FBs-20MC | `FBs-20MC` |
| FBs-24MC | `FBs-24MC` |
| FBs-32MC | `FBs-32MC-test30` |
| FBs-40MC | `FBs-40MC-test27` |
| FBs-60MC | `FBs-60MC-test16` |
| FBs-44MN | `FBs-44MN-test13` |

Templates with opaque secondary initialization bytes may be recompiled only when the entire
compiled program and component records are byte-identical to the template. Both original
memory blocks then remain byte-identical, including the unknown bytes. Any changed program
or component context is rejected. This bounded path does not interpret initialization data
or permit edits to it; templates with inspection warnings still require repair first.

## Current implementation scope

`generate_project_pdw` supports the eight model/profile pairs listed above, directly or with
an optional compatible template. It compiles variable-length programs through
the shared Ladder compiler, with a 4094-byte implementation limit protecting mask recovery.
This is not a PLC capacity limit or a claim that every LDR instruction works in PDW.

FBs-44MN requires `FBs-44MN-test13`. FBs-10MC, FBs-14MC and FBs-24MC use matching
PDW-only Ladder profile names. They compile into the actual CPU's new project or local template;
they do not invent or substitute an LDR header. LDR generation for these three profile names
is rejected because its CPU-specific header has not been verified. New outputs need GUI checks.

Main sections, network comments and component comments use CP950/Big5. Component names
are checked against their duplicate secondary-memory representation. Known program/header
and text-record checksums are validated. Generated instruction bytes are decoded again and
checked against workspace policy, I/O declarations and writer rules. Optional acceptance
cases run against the source and emitted program in the MCP offline model.

Module records are 76 bytes each. Direct mode starts without modules; template mode retains
their exact bytes by default. Explicit
`module_order` selects existing local records, including duplicates, and
`module_template_paths` supplies additional local catalogs. Missing or conflicting records
are rejected. Parameter meanings, hardware compatibility and I/O allocation are not inferred.

General JMP/CALL, FOR/NEXT/BREAK, MC/MCE and FUNC199 generation remain unsupported. The bounded
`table_call` form supports a parameter-block copy followed by a named call, with explicit
labelled subprogram sections, RETURN and main END. Label-slot contents are rebuilt from the
actual emitted entry offsets. FUNC199 candidates require extension byte 0x2D; ordinary F67F
comparison extensions are not FUNC199 candidates. Unknown tail records are preserved
when parsing but prevent project regeneration. Supported paired status pages are retained by default. Historical private GUI evidence applies only
to its exact examples; the public synthetic tests do not establish GUI compatibility.

## Tail-record inventory

`inspect_pdw` returns a `records` list in physical file order, including duplicate tags and
unknown records. Each entry contains:

| Field | Meaning |
| --- | --- |
| `index` | Zero-based position in the tail-record list |
| `tag` | Four-digit hexadecimal record tag, such as `0x1001` |
| `offset` | Absolute byte offset of the record tag in the original file |
| `payload_bytes` | Payload length, excluding framing and checksum |
| `record_bytes` | Total size: tag, length, payload and two checksum bytes |
| `checksum_hex` | The two stored checksum bytes in file order |
| `checksum_status` | `verified` for validated text records; otherwise `not_verified` |
| `payload_sha256` | SHA-256 of payload bytes only |

The footer is not a record. Matching payload hashes allow comparisons even when preceding
variable-length text shifts a record's file offset. A zero trailer on a module or settings
record does not establish checksum validity. The inventory exposes no raw opaque payloads
and does not enable edits to unknown records. It is also included in generation's `project`
description through the same inspection code.

## Status-page inspection

`inspect_pdw` also reports `status_pages` from sampled `0x1014` records in file order.
Each page exposes its name, record index, reserved header bytes and items containing
`ref`, `column_raw`, `row`, `display_code` and `cached_text`. Observed columns 0/3/6/9 correspond to
the four visible component groups; rows start at 1. Cached text is saved project data,
not a live PLC reading. The native GUI stores column, row and display code as three
separate 16-bit fields; display code is not part of the row number.

Unrecognized status-page layouts remain opaque and return an `unsupported` description.
The companion `0x1004` records are checked against page names, counts, coordinates and references;
its name-header checksum is verified separately from item data. Legacy-only `0x1004` pages
are supported without inventing cached display values. The native `0x1014` writer leaves its
two trailer bytes uninitialized. Sampled zero/FFFF trailers are retained and accepted, not
treated as full-data checksums; new records use zero. Other trailers remain unsupported for
strict regeneration and can be retained by program-preserving metadata copies.
The four header bytes contain a reserved zero word and a byte-sized global view flag stored
as a word. Inspection exposes `view_flags_raw`; paired records must agree on it. Existing flags
are preserved without assigning unverified UI meanings; newly created pages use zero.
`status_page_integrity` reports the paired-coordinate and name-checksum checks.

## Populated-project inspection

MCP `inspect_pdw` uses an explicit read-only container inspection mode. In addition to generated main-only
layouts it accepts the sampled populated main/subprogram layout: distinct ordered end addresses,
an extent two bytes beyond the counted program length, its full-extent word sum, consistent
length metadata and FF padding. Header and known text checksums remain mandatory. This mode
does not itself decode instructions or simulate the program. The MCP additionally returns
`instruction_report`, described below, with bounded typed decoding, unknown ranges and policy
diagnostics; successful container inspection alone does not certify the program's policy.

`program_regions` reports start, main end, full end and counted byte length. For populated
layouts `program_bytes` includes the full stored extent, including program-ending words.
Ordered coincident unit addresses can be inspected as empty sections; no network boundaries
are inferred from section names.

Pass `section_exports` to `inspect_pdw` as a map from unit name to workspace LDR path
to verify original network boundaries. For example, pass these tool arguments:

```json
{
  "path": "project.pdw",
  "section_exports": {"MAIN": "main.ldr"}
}
```

The MCP validates the LDR header and record CRCs, then compares each network with the PDW.
The native RTC-guarded CALL layout permits differences
in the export's slot word only when the PDW slot and packed target symbol have been verified.
Known instructions after an opaque network can then be reported individually.
Inspection likewise checks the sampled unconditional CALL to label `8` when its explicit PDW
slot resolves to that label. Linked named direct CALLs and typed table CALLs are checked
in either program region. A main-program direct CALL can use one direct register-equality
condition, using the same native comparison framing as the sampled RTC calls. Supply
`action.type="call"`, `target`, an explicit aligned `relocation` and a `guard` with
`operation="eq"`, a direct R/D address in `sa`, and a nonnegative constant in `sb`.
The linker replaces the supplied slot with its allocated slot. An example main network:

```json
{
  "action": {
    "type": "call",
    "target": "AUTO",
    "relocation": 43006,
    "guard": {"operation": "eq", "sa": "D100", "sb": 3}
  }
}
```

Declare `AUTO` as an appended LBL/RETURN routine in the same request. On read-back,
`inspect_pdw` reports this call as `call_type="equality"` with `selector`, `equals`,
slot and target address. Generic LDR generation and the scan model do not cover this
linked form.

`patch_pdw_section` edits a consecutive range of typed main networks identified by a matching LDR.
The replacement must fit the original span; unused words become empty networks. The tool does
not move existing units, program addresses or CALL targets. It can append new labelled routines
and bind their direct or table CALLs to unused directory slots. For local edits, use MOV followed
by a direct CALL for one or two words, and reserve BT_M for three or more words.
New routines must be reachable, acyclic and
end in RETURN. It rejects selected opaque networks and original native CALLs, unknown records,
ambiguous label directories and edits that do not round-trip. Source and emitted edits pass the
workspace policy, writer and I/O checks. Existing program bytes outside the edit and preserved
configuration records are checked independently of the new program. The tool does not simulate
the original project or verify WinProLadder import or PLC behavior.

R/D annotations use PDW IDs `0x4000 + R index` and `0x3000 + D index`, separate from
instruction register encoding. Supported annotation ranges are R0..8071 and D0..4095; this is
not a claim of instruction operand or CPU compatibility. Their table names are checked against
secondary memory, including FF gaps at the name pointer. Inspection can recognize extended FF
gaps and trailing FF name padding only when every address/name matches the independent annotation
table after removing that trailing padding. It reports an inspection-only padding warning and
does not silently rewrite bytes. Embedded FF bytes, duplicate addresses, pointer errors and real
text differences are not normalized. Inspection retains
additional secondary data without interpreting or rewriting it. Generation still requires the
known clean secondary layout. Duplicate references fail. Populated inspection reports differing
name copies as a warning and sets `integrity.component_name_memory=false`; strict generation
still rejects that inconsistency. It does not pick a winning copy or silently repair private data.
`secondary_memory` provides size and SHA-256 without claiming to interpret all its contents.

The codec's explicit `repair_component_name_padding` operation compacts only such verified name
padding, preserves entry order and all unrelated secondary bytes, and updates the name pointer
and header checksum. Reparse must confirm matching annotations and an unchanged program and
tail records. It rejects conflicting texts rather than selecting a preferred copy. This repairs
name storage only; it does not decode or rebuild unsupported instructions. Strict generation
keeps requiring canonical name storage and the known clean secondary layout.

Each reported unit now includes `end_address`, `stored_bytes`, `region` (main/subprogram) and
`empty`. These are container spans and include stored ending words; they are not decoded network
boundaries. Coincident addresses produce empty spans instead of invented instructions.

The codec's `parse` defaults to strict mode. Service inspection and metadata operations opt into
the expanded inspection layout. Generation also inspects templates, then rejects warnings,
unknown record types or changed contexts with unverified initialization bytes. Inspection
success alone does not authorize rebuilding a populated program or rewriting opaque memory. Public
tests use invented project-owned examples and exercise both stdio inspection and write rejection.

## Status-page generation and preservation

`generate_project_pdw` accepts `status_pages`: omitted/null preserves validated paired records
byte for byte, `[]` removes them, and a list replaces them. Page definitions contain `name` and
`items`; each item has `ref`, `column_raw` (0/3/6/9), one-based `row`, and optional `display_format`.
Names use CP950 (up to 100 encoded bytes). Formats are decimal (default), binary, hex, text,
unsigned and float, mapped to native codes 0..5. Native X/Y/M/S/T/C/R/D, grouped bit words and
double words are range-checked against the GUI parser, including bank boundaries; this does
not broaden instruction operands or establish CPU hardware capacity. Cached strings
start as OFF/0. They do not initialize registers or operate PLC I/O. Duplicate page names and
occupied cells are rejected. Unsupported page framing or mismatched representations prevent
rewriting rather than dropping pages. Unknown format codes remain unsupported for regeneration.

R/D component names and descriptions can be generated through the existing `comments` parameter;
the project table and secondary name memory are updated and compared after serialization.
Populated subprogram inspection and the bounded named-subprogram generation described below
are supported. Arbitrary imported subprograms are not automatically reconstructed; generation
still requires supported typed IR and verified label-directory and initialization layouts.

## Annotation ownership and older projects

`sections[].name/comment`, `Network.comment`, and `comments` populate the program-area,
network-comment and component-comment tables respectively. Newly compiled programs replace
these annotations rather than inheriting old program names or address-bound comments.
Missing optional annotations in older projects are reported as empty lists/zero counts.
`annotation_counts` summarizes coverage; network comments include `unit_index`, `unit_name`
and `byte_offset_in_unit`. These are section associations, not inferred network numbers.

## Tables and program-preserving metadata edits

`tables=null` preserves original records byte for byte; `tables=[]` removes them. Nonempty
new definitions are rejected. Earlier integer-table generation was based on a wrong type
interpretation and has been withdrawn after GUI feedback and native editor-dispatch analysis.

Type `0x20000002` opens the general connection-command editor regardless of the `0x2000` flag.
Changing that flag alone does not turn it into an integer-value table. Its data buffer contains
a length prefix, a 16-bit command-count/flags header, then 14 bytes per communication command.
Inspection reports `general_connection_commands`, command counts, raw seven-word command fields,
buffer lengths and hashes. These are structural fields, not validated command semantics or
user-authorized physical I/O. Legacy `0x1005` checksums cover text only; paired stored data must
agree. Raw words are not represented as a generic numeric data table.

Known M-BUS register buffers expose station, command, length, master R/D reference and slave
type/address. `tables=[{"template_name":"existing name","commands":[...]}]` edits those fields
in both duplicate buffers, retaining header high bytes, trailers, flags and record framing.
The transaction count must remain unchanged; bit transactions and arbitrary table creation
remain unsupported. Semantics follow [FATEK FBs communication manual, section 13.2](https://resource.fatek.com/index.php/2026/11/17/fbs-hw-zh-013/?lang=zh);
native FUN150 port mode 0 means Port4, modes 1..3 select Port1..3. SR is followed by eight WR
words; no communication behavior is emulated. Source comments do not override encoded ports.

Dynamic register-value tables use a separate observed type `0x40`, flags `0x1000` and zero
requested-word field. Inspection reports `dynamic_register_words`, allocation `dynamic`,
`values` and consecutive `entries` with R references. The stored word buffer and typed-cell
buffer must agree; malformed lengths, counts, cell markers or values are rejected.

To edit an existing supported dynamic table, supply:

```json
{"tables": [{"template_name": "VALUES", "values": [11, 23, 47]}]}
```

This works through `rewrite_pdw_metadata`, or `generate_project_pdw` with a compatible
`template_path`. The list replaces the table set; `null` preserves every original table.
Edits retain the table name, comment, starting address, allocation flags, capacity fields and
record trailer. Both buffers and their length/count fields are updated and decoded again.
Dynamic resizing is bounded by the stored capacity, the R0..3839 bank and a 1000-item
implementation limit. Known cells support nonnegative 16-bit `0..32767`, 32-bit
`0..2147483647`, and per-cell CP950 comments with CR/LF. `values` retains each existing type
and comment; `items` explicitly sets `value`, `bits` and `comment`. Fixed allocation uses
flags `0x1001` and matching size fields, which must equal the serialized word count for new
outputs. Inspection retains inconsistent source settings with `allocation_valid=false` and
warnings. An explicit `allocation_size` correction is permitted for fixed templates; no silent
correction is made. Fixed all-16-bit tables additionally support signed values -32768..32767
with flags `0x9001`; negative values enable this display flag, and edits retain an existing signed
flag even when all new values are nonnegative. The cell buffer zero-extends the 16-bit two's-complement
word to four bytes, rather than sign-extending it. Fixed mixed-width/32-bit negative tables combine the observed `0x1001` allocation framing
with signed cells; the exact nine-word sample now has user-confirmed GUI usability, while
new variants still need separate checks. Float/unsigned-high
values and other banks remain unsupported.
Dynamic tables additionally support signed 16/32-bit cells with flags `0x1000`. Their cell values
are signed 32-bit integers, including sign extension for negative 16-bit values. Source values
outside their declared width are reported as `invalid_register_values`; raw bytes are preserved,
and edits require explicit corrected `items` rather than silently wrapping the value.
New PDW tables, changed starting addresses and allocation-mode conversion are unsupported;
standalone [TAB generation](tab-format.md) needs no project template.

The user-confirmed FBs-20MC example contains R200=1000, R201=1200 and R202=1400 with dynamic
allocation. Public tests use independently constructed synthetic values; the original export
stays outside the repository. Offline round-trip and preservation checks do not establish
WinProLadder GUI import/save behavior for edited or resized tables. These are project table
values, not PLC writes or modifications to the stored PLC-memory blocks.

Other specialized tables retain opaque buffers. No BTU, positioning or module parameter
semantics are inferred from names or storage width. Live R/D initialization remains unsupported.

`rewrite_pdw_metadata` creates a new PDW with a changed project title, status pages, dynamic
register-table values, known same-count Modbus command fields or explicit table removal.
It supports inspected populated programs without recompiling their instructions. Both stored
memories and every unrelated tail record (including unknown records and annotations) must remain
byte-identical after reparse. Omitted page/table arguments preserve even opaque source records.
The title defaults to the output filename stem or an explicit `project_name`. Source files and
existing outputs are never overwritten. This path verifies preservation rather than claiming to
validate the original program's instruction semantics, policy compliance or hardware behavior.

`normalize_component_names=true` additionally canonicalizes FF name padding only after the
independent component-name copies agree. The program and unrelated data remain unchanged;
the known name-memory area, pointer and header checksum may change. Real text conflicts fail.

## Instruction inspection and connected generation

`inspect_pdw.instruction_report` tries typed decode/re-encode segmentation of each program
unit. It reports covered bytes, unknown ranges, label slots, annotation conflicts and workspace
policy violations separately. Complete byte coverage does not establish GUI geometry or PLC
execution. Unknown data is never skipped and called decoded. Segmentation candidates are
bounded to 512 bytes each; complex larger networks remain explicit unknown ranges.

Timer PV accepts a constant or direct R/D register and optional comparison-contact enable.
`comparison_move` connects native comparisons directly to MOV. Holding `comparison_select`
uses `(gate OR previous result) AND NOT off_delay` on its gated branch, preserving forced-mode
priority. `weekly_schedule` has seven separate start-inclusive/end-exclusive windows.
`pid_control` serializes connected register-interval PID inputs and output/zero MOVs; PID
numerical behavior is not simulated. Special M1936/M1938/M1960/M1962 port-availability contacts
are read-only. M1952/M1957 mode controls are meaningful hardware operations, reported separately
from relay copies. Their encoding does not imply hardware simulation or permit generic M aliases.

Subprogram sections use `subprogram=true`, begin with an ASCII LBL and end with RETURN; main
ends with `program_end`, and the entire stored program has a final empty network. Embedded
SECT prefixes at subprogram entry are rejected. The bounded call model copies direct words,
executes named subprograms and returns; it rejects undefined labels, recursion, depth over
eight and scans expanded beyond 4096 networks. Other control-flow forms remain unsupported.
Label-directory words occupy the declared interval ending at secondary offset 0x800; non-null
entries must resolve to known LBL unit entries. Unknown initialization bytes outside that
verified directory still require byte-identical context and are never cleared to permit edits.

## v1.3.0 manual GUI round-trip evidence

A private user-operated FBs-40MC test project was opened, inspected and saved through
WinProLadder. All 1,032 instruction bytes remained identical, including register-PV timers,
six comparison-to-MOV relations, PID forms, LCNV Md=0/L=1, M-BUS ports 1–4,
M1952/M1957 controls and two linked weekly-schedule subprograms with multiple outputs.
Two status pages (six numeric/text display formats and sparse cell positions), eleven read
commands in an existing Modbus Master table, and component-comment contents survived.
The GUI removed only the implicit main-END network comment and reordered component comments.
Save As retained the original internal project title; generation explicitly sets the requested
name or output filename stem. Original files and screenshots remain outside Git.

This evidence applies to those forms only. GUI compilation, PID/LCNV numerical execution,
live Modbus transactions and physical PLC behavior were not verified.
