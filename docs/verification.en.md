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
