# Verification scope

[繁體中文](verification.md) | **English**

[Documentation](README.md) · [Features](project/FEATURES.en.md)

Serialization, offline-model, WinProLadder GUI, and physical PLC verification are tracked
separately. Passing one layer never proves the next layer.

| Level | What the public project establishes | What it does not establish |
| --- | --- | --- |
| Schema and policy | Valid IR, I/O contract, writer rules, and workspace policy | GUI acceptance |
| Container and encoding | Framing, CRC, decode round-trip, and operand semantics | PLC execution |
| Offline model | Acceptance cases within the supported subset | Complete PLC scan semantics |
| GUI display | A specific artifact was opened and displayed by the user | Save/reopen or all variants |
| GUI round-trip | A specific artifact was saved and reopened | Physical PLC behavior |
| PLC | A specific CPU and site configuration was tested | Untested CPUs or forms |

## Public tests and private evidence

Public tests use only synthetic or programmatically generated data. They cover CRC, container
round-trips, parameterized Common FUN generation, decoded semantics, MCP stdio, ResourceLink
delivery, and safety rejections. Original WinProLadder exports, customer files, GUI screenshots,
manuals, and the native byte-anchor suite are retained outside the repository and are not needed
to install, run, or test the public project.

`sample-backed` means a form was compared with a privately retained native export. `inferred`
means it extends a known encoding rule. `GUI display verified` applies only to the specific
artifact observed. GUI save/reopen and PLC verification are not claimed unless explicitly stated.

Private verification records currently cover at least one representative form for each of the
**131 Common evidence keys** displayed by WinProLadder. This is not 131 distinct FUN numbers and
does not cover every valid parameter combination. No GUI save/reopen or physical PLC execution is
claimed for that set.

## v1.3.4 native exports and PDW inspection

Public synthetic tests cover reading LDRs with CP950 network comments, rejecting malformed
comments, matching section exports, identifying known instructions after opaque networks,
and resolving CALL slots to target labels. The new coverage is for offline file and encoding
checks. GUI import, save/reopen, GUI compilation, and physical PLC tests are unverified for
these features. See the [1.3.4 release notes](project/RELEASE_NOTES_1.3.4.md) for release metrics.

See [supported FUNC instructions](supported-functions.md) and query the running server with
`get_instruction_capabilities` for the exact current scope.

## v1.3.0 PDW GUI evidence

A separate FBs-40MC test project was opened, inspected and saved by the user in WinProLadder,
then decoded and compared offline. All 1,032 instruction bytes, two subprogram links, two status
pages, eleven Modbus commands and component-comment contents remained identical. The GUI
removed an implicit main-END comment, reordered component comments and retained the internal
project title during Save As; MCP generation explicitly sets the requested name.

Covered forms include register-PV timers, six comparison-to-MOV relations, PID wiring,
LCNV Md=0/L=1, M-BUS ports 1–4, M1952/M1957 controls and multi-output weekly schedules.
Original files and screenshots remain outside Git. This does not upgrade all 131 Common evidence
keys to GUI round-trip verified, or establish GUI compilation, physical PLC execution or
PID/LCNV/communication numerical behavior.

## v1.3.1 template-free PDW evidence

On 2026-12-08 the user reported normal opening/display of all eight directly generated
empty-network artifacts for FBs-10MC/14MC/20MC/24MC/32MC/40MC/60MC and 44MN in WinProLadder
v3.32. This is user-reported GUI display evidence for that set. No saved-back files were
provided for comparison; GUI compilation and physical PLC execution were not tested.

Offline comparisons cover existing native headers, non-program initial fields, secondary data
and settings records. The shared 20MC empty initialization is derived from a populated native
project and the common initializer. Encoding uses a fresh seed rather than a private mask.
Public tests check each model's native-reader decoding and acceptance, plus annotations,
status pages, label relocation, MCP delivery, policy and no-overwrite behavior. This does not
cover every legal instruction, operand, expansion module or hardware setting.

## v1.3.2 SPF monitor-page evidence

Two user-supplied FBs-20MC native exports establish single-page SPF framing, CP950 names,
three-column coordinates, R300–R308 references and stored text `0`/`101`–`109`. References and
stored display values are separate fields. Static observations of native export also establish
that the two record trailer bytes are uninitialized, rather than a content checksum.

Synthetic public tests cover the known header, record lengths, footer, display formats, raw-byte
retention, rejections, scoped paths, no-overwrite writes and real stdio MCP delivery. Generation
compares the typed page with decoded emitted bytes. The API uses `0`/`OFF` placeholders and has no
custom cached-text parameter.

These are offline framing and field checks. They do not establish GUI import, save/reopen or
physical PLC behavior for generated artifacts. Ladder simulation does not apply to monitor pages.
Other CPUs, multiple pages and unknown flags remain unsupported; existing PDW status-page support
does not extend those SPF boundaries. See [SPF support](spf-format.en.md).

## TAB register-table GUI display evidence

On 2026-12-23 the user supplied WinProLadder screenshots of four generated TAB artifacts:
dynamic 16-bit cells, fixed mixed 16/32-bit cells (six words), dynamic 32-bit cells (eight
words), and a four-word fixed table ending at R3839. Values, widths, Chinese comments,
allocation lengths and address ranges matched, including 32767, 65535, 65536 and 2147483647.
Exact filenames and SHA-256 hashes are maintained in the shared
[TAB artifact record](verification.md#tab-暫存器表-gui-顯示驗證).

This establishes user-reported GUI import/display for those artifacts. A subsequently supplied
three-table `w.tab` retains exactly the dynamic-16 and fixed-mixed table record bytes from two
test artifacts, establishing native export/read-back for those two records. No exported
comparison was supplied for the other two cases. The user also confirmed normal GUI import/display
of the combined four-table file by text; no saved-back export was provided for that file.
There is no physical PLC evidence. Ladder
simulation does not apply. Screenshots/exports remain outside Git; new artifacts need GUI checks.
The shared record also identifies the native export hash, table order and exact matched records.
See [TAB support](tab-format.md) for format and display fields.

## 6NTC, FBs-24MA and signed tables

On 2026-12-24 the user reported all three generated 24MA LDR, module-preserving PDW and fixed
nine-word mixed-negative TAB artifacts as usable. This is recorded as user-confirmed GUI
usability, without a separate GUI compilation, saved-back comparison or physical PLC result.
The exact filenames and SHA-256 hashes are listed in the shared [artifact record](verification.md).

The PDW retained the native 24MA 256-byte header and complete 76-byte 6NTC module record while
recompiling a four-byte program into a 30-byte MOV/MLC program. Two calibration tables retain
400 values matching the verified native table records. Source/lowered/emitted checks, policy,
I/O/writers, checksums and MCP binary delivery passed. Direct 24MA initialization remains disabled.

The fixed table combines observed allocation framing and signed cells, with 16-bit -1/-500/-32768
and 32-bit -1/-65536/-2147483648. That exact composition now also has GUI usability evidence;
new variants are not automatically verified. The separate fixed all-16-bit signed-display mode
has a byte-identical reconstruction of a native 200-word record.

MLC has no MCP scan execution model, so this does not establish full executable acceptance or
PLC behavior. Module parameters are retained, not interpreted field by field. Private templates,
manuals, spreadsheets and artifacts remain outside Git. See the [6NTC guide](6ntc.md) and
[TAB reference](tab-format.md) for usage, signed formats and explicit out-of-width corrections.
