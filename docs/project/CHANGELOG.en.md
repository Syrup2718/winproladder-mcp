# Changelog

[繁體中文](CHANGELOG.md) | **English**

This file lists only user-facing changes. Git history and automated tests retain implementation
details. Entries involving `.ldr` encoding still state their evidence boundary so that a single GUI
export is not mistaken for verification of every generated variant.

## Unreleased

### Added

- `get_design_guide(schema=...)` fetches one Ladder, common FUN, or PDW status-page schema. The tool catalog omits redundant generated titles.

## 1.3.5 — 2026-12-29

### Added

- **Local PDW edits**: `patch_pdw_section` verifies matching native LDR boundaries, replaces decoded main networks within their existing span, and can append named routines with checked CALL targets. Existing section addresses and CALL targets are preserved.
- **Native PID inspection**: Decode the sampled running-rail network with its PID mode, register blocks, and connected output MOV.
- **Conditional CALL**: `patch_pdw_section` can gate a newly appended routine with one direct register equality in the main program. Read-back checks the condition, CALL slot and label address, and verifies preservation of original call targets. Synthetic tests cover linked equality calls and nested read-back.
- **Native MOV and coil inspection**: Decode and re-encode the verified single-equality network with a connected MOV and normal coil.

### Changed

- **Short parameter transfers**: In local edits, use MOV plus direct CALL for one or two words and BT_M for three or more.

## 1.3.4 — 2026-12-28

### Added

- **PDW section inspection**: Optional `section_exports` in `inspect_pdw` verifies network boundaries against matching native LDR exports and identifies supported instructions after opaque networks.
- **Subprogram call inspection**: Verify native RTC weekday calls and the sampled unconditional call to label `8`. The report distinguishes verified call targets from generator support for the label directory.

### Changed

- **Release workflow**: One source defines the version. The release gate summarizes a single test run, and release notes can reuse bilingual changelogs and recorded acceptance results.

### Fixed

- **Native FBs-20MC LDR exports**: Read records with length-prefixed CP950 network comments, verify their CRCs, and retain the original bytes. This export variant stays read-only.

## 1.3.3 — 2026-12-24

### Added

- **One-command updates**: Git installations can run `update.ps1` / `update.sh` to fast-forward main,
  sync locked dependencies and self-check while preserving workspace and client settings.
  Local changes or divergent history stop the update.
- **Signed register tables**: Dynamic/fixed 16-bit -32768..32767 and 32-bit -2147483648..2147483647
  cells, including mixed widths, allocation and CP950 comments. Fixed all-16-bit tables retain the legacy signed-display mode.
- **FBs-24MA**: Inspection, program-preserving metadata edits and native-template recompilation;
  direct initialization remains disabled.
- **6NTC guide**: Six-channel MLC, calibration tables, templates and configuration boundaries;
  internal module parameters remain preserved rather than freely edited.

### Changed

- **Documentation**: Simplify all three READMEs and align capability/usage guides. Version
  differences live in the changelog, TAB artifacts and hashes in verification records, and
  installation instructions distinguish Git and ZIP updates.
- **Verification records**: The user confirmed usability of exact 24MA LDR, module-preserving PDW
  and fixed nine-word mixed-negative TAB artifacts. Hashes and evidence levels are recorded without
  claiming all variants, save/read-back, GUI compilation or physical PLC verification.
- **Release documentation**: A consistent bilingual template and category order, normalized historical
  notes, and version-only Release titles.

### Fixed

- **Codex setup**: Python/workspace paths containing emoji or other non-BMP characters use valid
  TOML Unicode escapes while retaining ASCII output for legacy Windows terminals.
- **PDW instruction inspection**: Port comments are matched to their own instruction instead of
  other networks. Fully decoded recovery after recursion exhaustion no longer reports an empty
  unknown range.
- **Out-of-width values**: Preserve source cells and report warnings, requiring explicit corrected
  items instead of silently truncating values.
- **Capabilities and source identity**: Distinguish 24MA templates from eight directly initialized
  CPUs, and correctly identify Git worktrees and packed refs as source checkouts.

See the [v1.3.3 release notes](RELEASE_NOTES_1.3.3.md) for upgrade steps, limits and validation.

## 1.3.2 — 2026-12-23

### Added

- Added SPF monitor-page and single/multi-table TAB generation/inspection, increasing MCP tools from 25 to **29**.
- TAB supports 1..100 tables per file, dynamic/fixed allocation, nonnegative 16/32-bit values and multiline CP950 comments.
  Fixed size must equal word count; existing single-table object calls remain supported.
- Existing PDW register tables support edits retaining types/comments, explicit items and fixed-allocation correction,
  preserving the program, both memory blocks and unrelated records.

### Changed

- Removed excess indentation and redundant schema titles while retaining descriptions, constraints, payload-size limits and validation gates.
- Updated multilingual home pages and bilingual usage/format/verification guides; video previews use high-resolution 16:9 thumbnails.
- Main pushes can refresh TDQS reports/badges when API credentials and bot write permissions are configured.

Retains 131 Common FUN evidence keys with no new runtime dependencies.
SPF/TAB use the observed FBs-20MC header and do not connect to a PLC. New PDW table creation remains unsupported.
See the [v1.3.2 release notes](RELEASE_NOTES_1.3.2.md) for limits, GUI evidence and release validation results.

## 1.3.1 — 2026-12-08

This release lets `generate_project_pdw` create eight FBs project models without requiring a template.

### Added

- **Template-free PDW**: Omit `template_path` and supply complete Ladder IR, its profile and I/O contract to generate FBs-10MC/14MC/20MC/24MC/32MC/40MC/60MC or 44MN.
- **Initialization**: Serialize headers, identity, initial memories and settings with a fresh seed; runtime requires neither WinProLadder nor private templates/masks.
- **Generation checks**: Retain the shared compiler and source/lowered/emitted policy, I/O, writer and acceptance checks; synthetic tests cover eight models, an independent reader, comments, status pages, subprogram labels, delivery, rejection and no-overwrite behavior.

### Changed

- **Documentation and capabilities**: Aligned bilingual usage, verification and release notes; old `generate_pdw` is labeled as a legacy compatibility interface.

See [v1.3.1 release notes](RELEASE_NOTES_1.3.1.md) for migration, limits and historical verification.

## 1.3.0 — 2026-12-04

This release expands PDW project and native-instruction workflows, exposing 25 MCP tools.

### Added

- **Metadata rewriting**: Added `rewrite_pdw_metadata` for project names, paired status pages, existing same-count Modbus Master commands or explicit table removal, preserving programs and unrelated data.
- **PDW models**: Integrated FBs-10MC/14MC/24MC/44MN alongside existing 20MC/32MC/40MC/60MC template layouts.
- **Analysis and subprograms**: Typed instruction analysis, unknown-range/comment-conflict diagnostics, parameter copying, named CALL/LBL/RTS subprograms and rebuilt relocation slots.
- **Native instructions**: Extended register-PV timers, comparison-to-MOV, PID sampling/wiring, M-BUS ports 1–4, comparison selection/holding and multi-output weekly schedules, with regressions where offline models exist.

### Changed

- **Project identity**: Defaults to the output filename, with explicit `project_name` override; omitted new options retain template data, with bounded legacy component-name padding normalization.
- **Hardware-mode policy**: Allow meaningful M1952/M1957 mode controls while rejecting meaningless M-to-M copies and hidden helpers, retaining source/lowered/emitted checks.

See [v1.3.0 release notes](RELEASE_NOTES_1.3.0.md) for migration, limits and historical verification.

## 1.2.2 — 2026-12-01

This release fixes network-edit safety and offline simulation, and improves native FUN selection guidance.

### Changed

- **Edit contract**: `modify_network` requires a complete `io_contract`; `strict_writers` defaults to `true`, and remaining opaque networks cause rejection.
- **Native FUN guidance**: Guides/queries map tasks to LCNV, INC/DEC and other native functions; connected offset/scaling arithmetic gets an advisory LCNV hint without rewriting or claiming equivalence.

### Fixed

- **Edit validation**: Check I/O/writers in source, lowered programs and emitted bytes; failures write no output and preserve the source.
- **Integer simulation**: Corrected quotient/remainder for negative divisors and 16-bit interpretation of negative constants in unsigned operations.
- **Disabled comparisons**: Disabled CMP/ZNCMP retain current outputs without overwriting initial values or other networks’ updates.

See [v1.2.2 release notes](RELEASE_NOTES_1.2.2.md) for migration, limits and historical verification.

## 1.2.1 — 2026-11-24

This patch fixes constant operands in FUN170–175 comparison contacts, retaining 24 tools.

### Fixed

- **Comparison constants**: First and subsequent series positions in FUN170–175 accept constant `Sb` values 0..32767 across all six signed 16-bit relations.
- **Direct chains**: Emit `R100 > 0 AND R100 < 100 AND D1 = 1 -> Y0` without helper registers or FUN37 ZNCMP substitution; the bounded offline model executes direct R/D comparison chains.

See [v1.2.1 release notes](RELEASE_NOTES_1.2.1.md) for migration, limits and historical verification.

## 1.2.0 — 2026-11-23

This release adds parameterized Common FUN generation and structured diagnostics, exposing 24 MCP tools.

### Added

- **Common FUN generator**: Added `generate_common_fun_ldr` for 131 evidence keys through Production codecs, policy, I/O, CRC, emitted-byte read-back and writer checks.
- **Generation diagnostics**: Eight `generation_code` categories, pipeline stage, network/operand context, evidence gaps, retry conditions and verification levels, plus safe recovery actually applied on success.
- **Operands**: Signed 16-bit constant `Sb` for FUN11–14 and sampled direct-register `Sb` for FUN11 ADD; FUN8 MOV/shared direct-register codecs support OR R3904..R3967.
- **High-speed counters**: FUN92 HSCTR supports HSC1, HSC2, HSC3 and HSTA; non-HSC0 forms require an explicit compatible CPU profile.
- **Public release gate**: Check restricted evidence paths, common credentials and private paths before full validation; public tests do not depend on private evidence.

### Fixed

- **MOV constants**: Corrected the FUN8 MOV signed 16-bit constant-source opcode from native exports; four sampled operands establish `F5AC`.
- **Invalid inferred forms**: Reject ADCNV `Pl=1` and non-HSC0 FUN93D before writing: GUI probes showed FUN161P for the former and altered 32-bit source values for the latter. Sampled ADCNV `Pl=0` and FUN93D HSC0 forms remain.
- **Download errors**: Missing artifacts return `ARTIFACT_NOT_FOUND` and `written=false` instead of a generic MCP exception.
- **Component comments**: Check the 16-byte CP950/Big5 `COMMENT` limit before writing.

See [v1.2.0 release notes](RELEASE_NOTES_1.2.0.md) for migration, limits and historical verification.

## 1.1.1 — 2026-11-10

This release aligns compact responses, verification evidence and tool boundaries, and integrates FBs-32MC PDW support.

### Added

- **PDW model**: Integrated the saved FBs-32MC layout with `FBs-32MC-test30` and parse/rebuild/project-generation regressions.
- **Diagnostics and profiles**: Stable error codes, `written=false` and alternate-name suggestions; high-level generation accepts `target_profile` and reports recipe-relevant fields, assumed profiles and applicable timer warnings.

### Changed

- **Response default**: Compact responses expose `response_mode`; use `--full-responses` for full output.
- **Evidence levels**: Distinguish exact-artifact, prior-payload-anchor and physical-PLC evidence instead of ambiguous `import_verified` claims.
- **Schemas and guidance**: Shorter global instructions and `tools/list`; full Ladder/Network schemas move to `get_design_guide(detail=true)` while runtime Pydantic checks remain. RTC fields gain named ranges, and PDW create/revise and tool-selection boundaries are clarified.
- **Workspace audit**: Report broken source links separately from local-output links.

### Removed

- **Legacy tools**: Removed `create_ldr` and `create_start_stop` in favor of high-level generators; family listing moves into `get_instruction_capabilities`. The revised surface exposes 19 base plus four experimental PDW tools, totaling **23**.

### Fixed

- **Validation warnings**: Fixed missing nested LDR warnings in compact artifacts; text, top-level `warnings` and `validation.warnings` agree, with an arithmetic-warning stdio regression.

### Security

- **Transitive dependencies**: Updated locked `certifi` and `PyJWT` for then-known security advisories; advisory identifiers were not listed in the original record.

See [v1.1.1 release notes](RELEASE_NOTES_1.1.1.md) for migration, limits and historical verification.

## 1.1.0 — 2026-11-05

This release adds an experimental template-based PDW workflow, increasing MCP tools from 22 to 26.

### Added

- **PDW tools**: Added `.pdw` inspection, local-template generation and binary download.
- **Project generation**: The shared Ladder compiler supports variable-length programs using local FBs-20MC/40MC/60MC templates.
- **Sections and comments**: Named main-program sections, section/network comments, and CP950/Big5 component comments and descriptions.
- **Expansion modules**: Preserve, select, order and reuse existing template module records while leaving unknown parameters opaque.
- **Generation validation**: Check source, lowered programs and decoded output before writing, with I/O, workspace-policy and optional acceptance checks.
- **English documentation**: Added English home, feature and usage guides, plus a shared bilingual FUNC support table.

See [v1.1.0 release notes](RELEASE_NOTES_1.1.0.md) for migration, limits and historical verification.

## 1.0.0 — 2026-10-21

The first stable release provides an offline LDR file workflow with 22 MCP tools.

### Added

- **LDR workflow**: Generate, parse, inspect, analyze, modify, validate and download WinProLadder `.ldr` files.
- **Ladder generation**: High-level control recipes, sequences, custom Ladder IR and native instructions.
- **Generation checks**: Validate schemas, I/O contracts, resource spans, workspace policy, writers and decoded output, with compact capability queries and acceptance reports.
- **Component comments**: Generate CP950/Big5 component-comment `.txt` files.
- **Installation and license**: Windows, macOS and Linux installation entry points, locked dependencies and the MIT License; public examples are separated from test fixtures.

See [v1.0.0 release notes](RELEASE_NOTES_1.0.0.md) for migration, limits and historical verification.
