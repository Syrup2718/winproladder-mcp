# LDR codec boundary

[文件索引](README.md) · [驗證範圍](verification.md)

The public codec implements the container operations required by the MCP tools without
publishing private reverse-engineering records or third-party samples.

## Public guarantees

- Input size and record framing are bounded before allocation.
- Record CRC is validated by default; forensic reads must opt out explicitly.
- Known records decode to typed Ladder IR and re-encode deterministically.
- Read and inspect support length-prefixed CP950 network comments in native exports.
  The sampled FBs-20MC export header variant and annotated records remain read-only.
- Unknown records remain opaque on lossless read/export paths.
- Semantic edits are rejected when the document contains unsupported framing or networks.
- Generated files are parsed and decoded from the exact emitted bytes before the final write gate.
- Writes create a new artifact and never overwrite the source.

The supported CPU headers and instruction forms are implementation details exposed through
`get_capabilities` and `get_instruction_capabilities`. A recognized header or valid CRC does not
prove GUI importability, CPU suitability, or PLC behavior.

Original exports, vendor binaries, manuals and private investigative notes, including full byte
maps and disassembly addresses, are maintained outside the public repository. Implemented format
fields may be documented here. Public tests use synthetic containers and generated
programs; the private interoperability suite is not a runtime dependency.

## RTC source operands

Direct read operands R4128..R4135 use word IDs 0x0340..0x034E in steps of two. The RTC manual
defines their second/minute/hour/day/month/year/weekday/packed-time meanings; native descriptor
mapping and local project operands establish serialization separately. This small read bank
does not open other special registers or enable writes to the RTC. Existing typed instructions
may read it when their operand form accepts direct words. Complete spans must stay within the
bank. Offline arithmetic uses caller-supplied register snapshots and does not advance a clock
or assume RTC hardware is present.

## Bounded native schedule layouts

`comparison_select` encodes selector=forced OR (selector=gated AND gate) using two F170
constant comparisons and one normal bit contact. `weekly_window` encodes seven weekday
equality/gate branches followed by start<=clock<end comparisons. Both have one normal result
coil. Reserved comparison layout markers are not user M devices. These parameterized forms
do not enable arbitrary mixed comparison graphs, overnight windows or RTC writes.

`branch_encoding=parallel_pairs` supports 2..16 OR rows with two contacts each, using explicit
native row/column joins without relay helpers; coil and Timer networks are supported.
Timer opcodes FD80/FD81/FDBE carry the declared .01s/.1s/1s forms. Offline timing accepts only
matching factory bands T0..49/T50..199/T200..255; project-specific allocation is not inferred.
