# Changelog

[繁體中文](CHANGELOG.md) | **English**

This file lists only user-facing changes. Git history and automated tests retain implementation
details. Entries involving `.ldr` encoding still state their evidence boundary so that a single GUI
export is not mistaken for verification of every generated variant.

## 1.3.2 — Release preparation

- Added SPF monitor-page and single/multi-table TAB generation/inspection: **29 tools**, up
  from 25, with 131 Common evidence keys and no new runtime dependency.
- TAB supports 1..100 tables, dynamic/fixed allocation, nonnegative 16/32-bit values and multiline
  CP950 comments. Fixed size must equal word count. Single-object calls remain supported;
  inspection reports every table and the table count.
- Existing PDW register tables retain types/comments through value edits, or accept explicit
  items and fixed-size correction. Program, both memories and unrelated records stay unchanged.
  New PDW table creation remains unsupported.
- User-confirmed GUI import/display covers four single TAB files and their four-table combined
  file. Native multi-table export retains two generated table records exactly. Other artifacts,
  saved-back comparisons and physical PLC verification retain separate evidence scopes.
- SPF remains limited to the observed FBs-20MC header and one page. References and stored text
  are separate; generated cached text is `0`/`OFF`. No PLC access or Ladder simulation for TAB/SPF.
- Aligned multilingual home pages, usage, format, verification and release documents; video
  previews use high-resolution 16:9 thumbnails. Main pushes can refresh TDQS reports/badges.
  Native SPF/TAB files remain excluded from public source evidence.
- Removed code indentation and redundant schema titles while retaining descriptions, constraints,
  payload-size gates and all validation checks.

## 1.3.1 — 2026-12-08

- `generate_project_pdw` can omit `template_path` to create FBs-10MC/14MC/20MC/24MC/32MC/40MC/60MC
  and 44MN projects using shared v3.32 empty defaults, explicit container fields and a fresh seed; no private
  template or mask is distributed or read at runtime.
- Retains template mode and source/lowered/emitted, I/O, writer, policy and acceptance checks.
  Templates optionally retain existing configuration; unsupported CPUs remain rejected.
- The user reported normal opening/display of the eight direct empty-network artifacts in
  WinProLadder v3.32. No save/reopen, GUI compilation or PLC evidence was reported for this set;
  the shared 20MC initialization inference is documented in the PDW guide.
- Align bilingual usage, verification and release documentation. Project capability status
  reflects supported bounded forms; `generate_pdw` is labelled as a legacy compatibility tool.
  Retains 25 tools and 131 Common evidence keys.

## 1.3.0 — 2026-12-04

### PDW projects

- Add `rewrite_pdw_metadata` for safe project-name, paired status-page and existing same-count Modbus command edits, or explicit table removal.
  Sections and network/component comments are generated through `generate_project_pdw`; metadata rewrites retain unrelated annotations and instructions.
- Extend sampled layouts with FBs-10MC/14MC/24MC/44MN alongside 20MC/32MC/40MC/60MC.
  The 10MC/14MC/24MC profiles are PDW-only and never substitute another CPU's LDR header.
- Edit known Modbus Master command fields without changing command count; preserve unknown fields.
- Add typed instruction inspection, unknown-range and annotation diagnostics, plus parameter-copy/named-CALL subprograms with LBL, RTS and rebuilt relocation slots.
- Default project names to output filename stems, allow explicit names, and support bounded legacy component-name padding normalization.

### Native instructions and policy

- Extend register-PV timers, comparison-to-MOV, register-interval and connected PID, M-BUS ports 1–4,
  comparison selection/holding and weekly schedules with multiple direct outputs. Add regression coverage for supported offline models.
- Distinguish meaningful M1952/M1957 hardware-mode controls from meaningless relay copies while retaining source, lowered and emitted-byte policy gates.

### Verification boundaries

- Expose 25 MCP tools; retain 131 Common FUN evidence keys.
- Private manual GUI evidence covers opening, displaying and saving a test project: all 1,032 instruction bytes,
  subprogram links, status pages and communication tables survive unchanged. The GUI removes an implicit main-END comment,
  sorts component comments and retains the internal project title during Save As.
- Original samples, screenshots and private analysis are not distributed. General control flow, unknown encodings,
  other table forms and hardware execution remain outside the verified scope. PID, LCNV and communication are not
  claimed to have complete offline models; GUI compilation and physical PLC execution were not verified.

## 1.2.2 — 2026-12-01

### Compatibility changes

- `modify_network` now requires a complete `io_contract` and defaults `strict_writers` to `true`.
  Existing callers must supply the contract. Explicit `false` permits duplicate normal coils but
  still reports conflicts in `writer_policy`. Remaining opaque networks are rejected;
  `allow_unverified` does not bypass I/O, writer, or workspace-policy checks.

### Fixed

- Network edits check I/O and writers on the source model, lowered program, and exact emitted bytes,
  returning reports and validation warnings. Failed checks write no output and leave the source intact.
- Fixed signed division with negative divisors and inconsistent unsigned interpretation of negative
  constants versus register operands in the offline model.
- Disabled CMP/ZNCMP instructions retain current outputs, including initial values and updates from
  other networks.

### Improved

- Compact guidance and instruction discovery map tasks to native FUN: consider LCNV for linear
  scaling and native INC/DEC for stepping. Removed conflicting guidance and arithmetic substitutes.
- Connected offset/scaling arithmetic receives an advisory LCNV hint. This does not rewrite logic
  or prove equivalence. LCNV still needs an explicitly initialized table and has no offline runtime
  model; missing simulation alone does not justify substitution.

The public surface remains 24 tools and 131 Common FUN evidence keys. This release adds no GUI
import, save/reopen, or physical-PLC verification evidence.

## 1.2.1 — 2026-11-24

### Fixed

- Fixed FUN170–175 comparison contacts rejecting ordinary legal constant operands. Constant `Sb`
  values from 0 through 32767 are now accepted in first or series position, with bounded direct-R/D
  comparison-chain simulation. The FUN175 series constant
  form is sample-backed; other relation and position combinations reuse the same F6 constant marker
  and opcode family as inferred forms. The exact
  `R100 > 0 AND R100 < 100 AND D1 = 1 -> Y0` artifact has user-confirmed GUI display evidence, but
  no GUI save/reopen or physical-PLC verification.

## 1.2.0 — 2026-11-23

### Fixed

- `.ldr` and `.pdw` artifact download tools now return a stable structured
  `ARTIFACT_NOT_FOUND` error with `written=false` instead of falling through to a generic MCP
  exception when the requested artifact does not exist.
- Component-comment `COMMENT` values are now checked before writing against WinProLadder's
  16-byte CP950/Big5 limit. Spaces typically use 1 byte and Chinese characters typically use 2.
- Corrected the FUN8 MOV signed 16-bit constant-source encoding. Four sampled operand sets in the
  user-supplied WinProLadder `MOV.ldr` export establish `F5AC`, not the earlier `F6AC` inference.
  Other constant values use the same operand form but have not each been GUI-exported or executed
  on a physical PLC.
- GUI probes proved that the previous ADCNV `Pl=1` inference displays as FUN161P and that placing a
  non-HSC0 selector in FUN93D changes its 32-bit `S` value. Both invalid forms were removed from the
  schema and encoder and now fail before writing; sampled ADCNV `Pl=0` and FUN93D
  `S=0/CN=HSC0/D=PV` remain unchanged.

### Added

- Added LDR generation-failure diagnostics with eight `generation_code` categories, pipeline
  stage, Network/operand context, evidence gaps, retry conditions, and verification levels;
  successful generation now reports safe recovery actually applied by the existing lowering path.
- Added FUN11 ADD register-`Sb` encode/decode support from the user-supplied WinProLadder
  `private native export` export, and enabled the common direct-register codec and FUN8 MOV to use the OR
  bank `R3904..R3967`. The export anchors `R3904`; the remaining OR addresses extend the same
  address formula. Newly generated variants still require separate GUI-import and physical-PLC
  verification.
- Added parameterized `generate_common_fun_ldr` generation for 131 Common evidence keys through the
  same Production codec, policy, I/O contract, CRC, decode-readback, and writer checks. This count
  does not mean 131 fully supported FUN instructions or every operand/mode combination.
- Added signed 16-bit constant `Sb` for FUN11–14. Negative constants and FUN92 HSCTR selectors
  HSC1, HSC2, HSC3, and HSTA have user-confirmed WinProLadder GUI display evidence, but not GUI
  save/reopen or physical-PLC verification. Non-HSC0 selectors still require an explicit CPU profile.

## 1.1.1 — 2026-11-10

- Made compact responses the program default and exposed `response_mode`; added
  `--full-responses` for explicit full diagnostics.
- Split validation evidence into exact artifact, prior payload anchor, and physical PLC levels.
- Added stable structured generation errors, recipe-relevant resolved fields and assumptions,
  optional high-level `target_profile`, and prominent assumed-profile/timer warnings.
- Integrated the user-supplied FBs-32MC saved-project layout into the PDW model allowlist and
  mapped it to the existing `FBs-32MC-test30` Ladder profile, with parse, rebuild, and full
  project-generation regressions.
- Fixed compact artifact summaries dropping nested `.ldr` validation warnings. Text summaries,
  top-level structured `warnings`, and `validation.warnings` now agree, with an arithmetic-warning
  stdio regression.
- Shortened global MCP instructions and completed tool purposes, selection boundaries, parameter
  semantics, and output schemas. `get_design_guide(detail=true)` now owns the full Ladder/Network
  IR schema instead of repeating large unions in `tools/list`; runtime Pydantic validation remains.
- Added a named, range-constrained RTC register schema to `inspect_rtc_snapshot`, and clarified
  design-guide detail defaults, full examples, and intended usage.
- Clarified non-overwriting PDW creation and template-revision workflows and sharpened tool
  boundaries used to avoid false shadowing matches.
- Split workspace-audit reporting between broken source links and local-output links.
- Updated the locked `certifi` and `PyJWT` transitive dependencies for known security advisories.
- Reduced the public MCP surface from 22 to 19 base tools: removed `create_ldr` and
  `create_start_stop`, which are superseded by high-level generators, and folded instruction-family
  listing into `get_instruction_capabilities`. With four experimental PDW tools, 23 are exposed.

## 1.1.0 — 2026-11-05

- Added experimental `.pdw` inspection, template-based generation, and binary delivery, bringing the MCP tool count to 26.
- Added variable-length PDW generation through the shared Ladder compiler for local FBs-20MC/40MC/60MC templates.
- Added main-program sections, section/network comments, and CP950/Big5 component comments and descriptions.
- Added preservation, selection, ordering, and duplication of existing local expansion-module records; unknown parameters remain opaque.
- Check source, lowered programs, and decoded emitted bytes before writing, including I/O contracts, workspace policy, and acceptance cases.
- Private PDW templates are supplied locally; the repository includes no private PDW samples or masks.
- Added an English README, feature overview, core usage documentation, and the shared bilingual FUNC support table.

At the 1.1.0 release, PDW remained experimental: supplied 24MC/32MC samples were not yet
integrated. FUNC199 was opaque inspection only. Control-flow generation, initialization of unknown
module parameters, and hardware compatibility checks were not provided. User-reported GUI checks
applied to specific artifacts, not all new outputs; physical PLC verification was pending.

## 1.0.0 — 2026-10-21

- Added generation, parsing, analysis, modification, and binary download of WinProLadder `.ldr` files.
- Added high-level control recipes, sequence control, custom Ladder IR, and 22 MCP tools.
- Added pre-write checks for schemas, I/O contracts, resource spans, workspace policy, and decoded output.
- Added compact capability queries, acceptance reports, and strict writer checks.
- Added CP950/Big5 component-comment `.txt` generation.
- Added Windows, macOS, and Linux installation entry points with locked dependencies.
- Adopted the MIT License, copyright syrup2718.
- Streamlined public examples and moved test-only IR into test fixtures.

Tests, static checks, and MCP integration passed for this release. These are offline verification results; they do not mean that every output has been imported into the WinProLadder GUI or tested on a physical PLC.
