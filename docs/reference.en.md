# Usage Reference

[繁體中文](reference.md) | **English**

[Documentation index](README.md) · [Features](project/FEATURES.en.md)

For standalone resources, see [SPF monitor pages](spf-format.en.md) and
[TAB register tables](tab-format.md) for parameters and examples.

## Look up MCP details on demand

| Need | Call |
| --- | --- |
| Workspace, output directory, and support summary | `get_capabilities()` |
| Full generation and simulation capabilities | `get_capabilities(detail=true)` |
| Native FUN by task | `get_instruction_capabilities()`, then pass a returned `family` for operand limits and evidence |
| Workflow, recipes, and policy | `get_design_guide()` |
| One JSON Schema | `get_design_guide(schema="ladder")`, `schema="common_fun"`, or `schema="pdw_status_page"` |
| All schemas, notes, and examples | `get_design_guide(detail=true)` |

`schema` takes precedence over `detail` and returns only the corresponding `ladder_schema`,
`common_fun_schema`, or `pdw_status_page_schema` field. The full response remains available for
cross-referencing schemas and troubleshooting.

## Control Recipes

`generate_control_ldr` supports:

- `start_stop`, `set_reset`, and `toggle`
- `rising_edge` and `falling_edge`
- `on_delay`, `off_delay`, `pulse`, and `counter`
- `forward_reverse` and `star_delta`

`signal` and `output` are required. Recipes that need `stop`, `reset`, or `reverse` also require the corresponding condition. Every Y address used by a multi-output recipe must appear in `io_contract.outputs`.

`generate_system_ldr` can combine up to 24 independent recipes and allocate internal M/T/C devices. It does not coordinate a process across recipes.

## Sequence Control

`generate_sequence_ldr` supports 1–16 steps. Each step may define outputs, duration, a completion condition, and a timeout.

- Native T devices are used by default, and durations must be multiples of 10 ms.
- If pause is required without an external clock, FUN87 and register state are used.
- External pulse mode is used only when the requirement explicitly supplies a clock.
- At most one transition occurs per scan. Completion takes priority when completion and timeout occur together.

## Custom Ladder IR

Minimal example:

```json
{"networks": [{"condition": "(Y0 OR X0) AND NOT X1", "coils": [{"device": "Y", "address": 0}]}]}
```

Conditions support AND/OR/NOT, `&`/`|`/`!`, parentheses, and TRUE/FALSE. All primary generation tools require an I/O contract. The source, lowered program, and emitted bytes are checked separately.

Timer example:

```json
{"networks": [{"block": {"type": "timer", "address": 0, "preset": 100, "enable": "X0"}}]}
```

Timer `preset` is measured in time-base ticks, not milliseconds. With a `.01S` time base, `preset=100` means one second. The MCP cannot determine the target project's time base from the `.ldr` file alone.

Use `get_design_guide(schema="ladder")` for the Ladder schema and
`get_instruction_capabilities` for operands and modes of individual native FUNC instructions. To
avoid repeating five large unions in `tools/list`, tools that accept complete Ladder or Network IR
publish a lightweight object schema; calls are still fully validated by the same Pydantic models.

## Component Comments

When the user explicitly asks to “add component comments,” call `generate_component_comments`. Each item contains:

| Field | Description |
| --- | --- |
| `ref` | Device reference, such as X0, Y0, M0, or D1 |
| `comment` | Short comment; may be empty; at most 16 bytes in CP950/Big5 (spaces use 1 byte and Chinese characters typically use 2 bytes, so at most 8 Chinese characters) |
| `description` | Additional description; may be empty |

The result is a separate `.txt` file with `REF`, `COMMENT`, and `DESCRIPTION` columns, separated by tabs and encoded as CP950/Big5 with CRLF line endings. A `COMMENT` over 16 encoded bytes, duplicate references, control characters, and text that cannot be represented in CP950 are rejected.

## Simulation and Acceptance

`simulate_ladder` runs up to 256 scans. Boolean and supported direct-R/D numeric operations do
not require `scan_ms`; Timer/Counter and FUN87–89 execution do. Ordinary timers also require
`time_base` to match factory bands: T0–49 use 0.01s, T50–199 use 0.1s, and T200–255 use 1s.

Generation tools may include 1–32 acceptance cases. Each case checks the source model and then replays the emitted bytes. No file is written if an assertion fails. Set `require_acceptance=true` to require cases.

The model is not a PLC simulator. Unsupported native functions are rejected explicitly instead of returning a partial trace.

## File Operations

- `inspect_ldr`: inspect structure, payloads, and CRCs
- `read_ldr`: decode records in display order
- `analyze_ldr`: explain networks and cross-reference devices
- `compare_ldr`: compare two files
- `modify_network`: insert, replace, or delete a network and save as a new file
- `export_ldr`: preserve unknown data and save as a new file

All writes are restricted to the workspace output directory, and existing files are not overwritten. Unknown records can be preserved and analyzed; they are not regenerated when compliance with the current policy cannot be proven.

`modify_network` requires a complete `io_contract` and checks I/O and writers on the source,
lowered program, and exact emitted bytes. `strict_writers` defaults to `true`, rejecting duplicate
normal-coil writers across networks. Explicit `false` still reports conflicts in `writer_policy`.
Edits leaving opaque networks are rejected. `allow_unverified=true` acknowledges missing GUI import
verification; it does not bypass these checks.

Handled artifact-generation and download failures return a structured `error` with
`written=false`. Existing output names use `ARTIFACT_ALREADY_EXISTS`; missing download names use
`ARTIFACT_NOT_FOUND`, without returning a server-side file path as a successful result.

LDR generation failures also provide `generation_code` and `diagnosis`, including the failed
stage, Network, instruction, operands, retry condition, evidence gap, and verification levels. See
[generation failure diagnostics](generation-diagnostics.en.md) for the exact eight-code scope and
safe-recovery rules.

## PDW workflow

| Tool | When to use it |
| --- | --- |
| `inspect_pdw` | Inspect CPU, sections, instruction coverage, annotations, pages, tables and subprogram labels. Accepts matching exports to verify section boundaries |
| `patch_pdw_section` | Replace decoded main networks within a fixed span using a matching LDR export. Append routines and link direct CALLs gated by register equality. See [PDW format](pdw-format.md#populated-project-inspection) |
| `generate_project_pdw` | Compile Ladder and an I/O contract for eight direct FBs CPUs; 24MA requires a native template, retaining existing configuration |
| `rewrite_pdw_metadata` | Retain instructions while editing names, pages, register values, same-count Modbus commands or removing tables |
| `generate_pdw` | Legacy one/two-rung equal-length X-to-Y replacement; use the project generator for general supported projects |
| `get_pdw_artifact` | Download the new PDW |

The optional `section_exports` maps PDW unit names to LDR paths in the same workspace. See the
[tool request example](pdw-format.md#populated-project-inspection).
Each export must match the CPU, pass CRC validation and match the section program.
`instruction_report.sections` marks verified sections with `boundaries: "matched_section_export"`.
Unsupported instructions remain in `unknown_ranges`. `label_directory.verified` reports a checked
directory or recognized call targets. `label_directory.supported_for_generation` reports whether the
directory is supported by the generator.

For direct generation omit `template_path` and use a matching profile, e.g. `FBs-40MC-test27`.
This initializes shared v3.32 empty defaults with no expansion modules and supports sections,
comments, status pages and bounded named subprograms through the existing compiler.
Generation and metadata rewrites default `project_name` to the output filename stem.
For `status_pages`, omitted/null preserves, `[]` removes and a list replaces pages. For `tables`,
omitted/null preserves and `[]` removes. A nonempty list replaces the table set: use
`template_name` plus `values` to retain register-cell types/comments, or `items` to specify
signed 16/32-bit values and CP950 comments in dynamic/fixed allocation. Fixed size must match
word count; explicit
`allocation_size` corrects a fixed template. Alternatively, edit known Modbus tables by
`template_name` plus `commands` without changing transaction count. Metadata rewrites do not rebuild sections or
network/component comments; use project generation for those. `normalize_component_names=true`
only normalizes verified matching legacy FF padding; conflicting text is rejected.

For standalone TAB creation and inspection, use `generate_register_table` and
`inspect_register_table`; see [TAB files](tab-format.md).

Templates and sources must be inside the configured workspace. Outputs are new files and never
overwrite sources. See [PDW format](pdw-format.md) for CPU/profile, `subprogram=true`, LBL/RTS/END,
status coordinates and supported modes. Distinguish GUI, offline-model and physical PLC evidence
as described in [verification scope](verification.en.md).
