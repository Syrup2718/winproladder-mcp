# Feature overview

[繁體中文](FEATURES.md) | **English**

[Home](README.en.md) · [Supported FUNC instructions](../supported-functions.md)

This page summarizes the public capabilities and boundaries of the current source. For exact schemas and operand restrictions, use `get_capabilities` and `get_instruction_capabilities`; omit `family` to list the available instruction families.

v1.3.1 supports template-free generation for FBs-10MC/14MC/20MC/24MC/32MC/40MC/60MC and 44MN.
Omit `template_path` and use the matching profile to create shared v3.32 empty defaults and a
fresh encoding seed. No installed WinProLadder or private template is needed; an optional
local template retains existing configuration.

Inspection, project names, sections, CP950 comments, status pages, existing communication-table
fields and bounded named subprograms remain available. The eight direct empty-network artifacts
have user-reported GUI opening/display evidence; save/reopen and PLC evidence remain separate.
General control flow and FUNC199 remain restricted. See [PDW scope](../pdw-format.md) and
[verification](../verification.en.md). No vendor or customer templates are distributed.

## Outputs

| Artifact | Purpose |
| --- | --- |
| `.ldr` | WinProLadder ladder-diagram file |
| `.pdw` | Direct FBs or optional local-template generation with sections, comments, and module records |
| `.ldr.design.json` | Design decisions, assumptions, and device allocation from high-level generators |
| `.txt` | Optional component-comment table generated only when explicitly requested |

Component-comment files use `REF`, `COMMENT`, and `DESCRIPTION` columns with tab delimiters, CRLF newlines, and CP950/Big5 encoding. `COMMENT` is limited to 16 encoded bytes (spaces use 1 byte and Chinese characters typically use 2 bytes).

## Generation methods

| Method | Intended use |
| --- | --- |
| Control recipe | Start/stop, SET/RESET, toggle, edge, delay, pulse, counter, forward/reverse, and star-delta controls |
| Sequence | Up to 16 steps using ordinary timers, native FUN87 pause/resume, or an explicitly supplied external pulse |
| System composition | Up to 24 independent control recipes with internal device allocation |
| Common FUN composition | Parameterized move, integer math, logic, comparison, conversion, Timer/Counter, and PID; one network plus an evidence level per entry |
| Custom Ladder IR | Boolean conditions, timers/counters, registers, and supported native instructions |

All primary generators require an explicit `io_contract`. The MCP server does not invent physical X/Y devices, external clocks, or field wiring.

## Native instruction support

Supported forms are grouped as follows:

| Family | FUNC ranges and examples |
| --- | --- |
| Basic control | MC/MCE, DIFU/DIFD, UDCTR, MOV, TOGG |
| Integer and comparison | FUN11–37, arithmetic, CMP, BCD/BIN, PID, and zone comparison |
| Bit and data conversion | FUN40–65, bit/byte/nibble operations, shifts, Gray code, ASCII, and time conversion |
| Flow and peripherals | FOR/NEXT, IMDIO, keyboards, seven-segment display, PWM, and speed detection |
| Timing and hardware | FUN86–98, accumulative timers, WDT, HSC, and RAMP; some forms are encoding-only |
| Tables and matrices | FUN100–130, transfers, searches, queues/stacks, and matrix operations |
| Memory and status | FUN160–162 and FUN190 |
| Comparison contacts and floating point | FUN170–175 and FUN200–220 |

Support applies only to the documented operand combinations and modes. Unlisted D/P forms, indirect addressing, CPU-specific variants, and other combinations are not implied. Named parameter-copy/CALL with explicit subprogram sections is supported; general CALL/JMP forms remain restricted.

See the [supported FUNC table](../supported-functions.md) for instruction numbers and high-level status. Use `get_instruction_capabilities` for exact operands, modes, limits, and evidence.

## Reading and analysis

- Validate `.ldr` structure, CRC, raw payloads, and headers.
- Decode recognized networks in display order and preserve unknown records as opaque data.
- Report device reads and writes, timer settings, duplicate writers, and resource spans.
- Compare added, removed, and replaced networks between two files.
- Write modifications and exports to new files without overwriting the source.

## Safety and quality checks

- Permit only physical X/Y devices declared in the requirement.
- Reject meaningless M-to-M relay copies, redundant relay chains, and automatic relay helpers.
- Allow M devices to control native functions and receive native function results or status bits.
- Reject duplicate normal-coil writers across networks in high-level generators.
- Inspect the source, lowered program, and decoded emitted bytes before writing.
- Do not create a file when acceptance fails; `require_acceptance=true` can require explicit cases.
- Report generation failures with one of eight `generation_code` values, pipeline stage,
  Network/operand context, evidence gaps, and safe retry conditions. Automatic recovery is limited
  to the existing validated IR normalization and lowering paths.

Workspace rules are defined by `.winproladder-policy.json`; this repository enables the strict policy by default.

## MCP tools

The current source provides 25 tools in five groups:

- Generation: `generate_common_fun_ldr`, `generate_control_ldr`, `generate_sequence_ldr`, `generate_system_ldr`, `generate_ldr`, `generate_component_comments`
- Validation: `validate_ladder`, `simulate_ladder`
- PDW: `inspect_pdw`, `rewrite_pdw_metadata`, `generate_pdw`, `generate_project_pdw`, `get_pdw_artifact`
- Reading and modification: `inspect_ldr`, `read_ldr`, `analyze_ldr`, `compare_ldr`, `modify_network`, `export_ldr`, `get_ldr_artifact`
- Help and discovery: `get_capabilities`, `get_design_guide`, `get_instruction_capabilities`, `get_manual_reference`, `inspect_rtc_snapshot`

## Known limitations

- This is not a complete PLC emulator. Only listed Boolean, numeric, timer/counter, and native-function subsets have an offline model.
- The server does not operate WinProLadder, connect to a PLC, download programs, or control hardware.
- An `.ldr` file alone cannot prove the target CPU, time base, or hardware configuration.
- Some instructions support only sampled forms, decoding, or encoding.
- Component comments are a separate `.txt` file and are not embedded in `.ldr`.

Public tests use synthetic and programmatically generated fixtures. Original WinProLadder exports,
GUI screenshots, and the full native byte-anchor suite are retained privately and are not distributed.
