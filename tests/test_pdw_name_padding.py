"""Invented name-memory padding; no private PDW input or customer annotations."""

import pytest
from test_pdw import synthetic_template
from test_pdw_inspection import populated_project

from winproladder_mcp.component_comments import ComponentComment
from winproladder_mcp.pdw import SIZE
from winproladder_mcp.pdw_project import (
    PdwSection,
    build,
    parse,
    repair_component_name_padding,
    word_sum,
    xor,
)


def padded_names(gap, trailing):
    raw, _ = build(
        synthetic_template(),
        [b""],
        [PdwSection(network_index=0, name="MAIN")],
        [""],
        [ComponentComment(ref="R17", comment="ALPHA")],
    )
    project = parse(raw)
    plain, secondary = bytearray(project.plain), bytearray(project.secondary)
    pointer = int.from_bytes(plain[0x11E:0x120], "little") - 0xA000
    blob = secondary[pointer:0x5FFE] + b"\xff" * trailing
    pointer -= gap + trailing
    secondary[pointer:0x5FFE] = b"\xff" * gap + blob
    plain[0x11E:0x120] = (0xA000 + pointer).to_bytes(2, "little")
    plain[0xC8:0xCA] = ((word_sum(plain[0x100:0x200]) - 24) & 65535).to_bytes(2, "little")
    changed = bytearray(raw)
    changed[project.memory_start : project.memory_start + SIZE] = xor(bytes(plain), project.mask)
    start = project.memory_start + SIZE + 4
    changed[start : start + len(secondary)] = xor(bytes(secondary), project.secondary_mask)
    return bytes(changed)


@pytest.mark.parametrize("gap,trailing", [(5, 0), (0, 7), (17, 13)])
def test_extended_padding_inspected_but_only_explicit_repair_canonicalizes(gap, trailing):
    raw = padded_names(gap, trailing)
    original = parse(raw, inspection=True)
    assert original.inspection_warnings == (
        "Component-name storage uses extended FF padding; inspection only",
    )
    assert original.describe()["integrity"]["component_name_memory"] is False
    with pytest.raises(ValueError):
        parse(raw)
    repaired = repair_component_name_padding(raw)
    emitted = parse(repaired)
    assert emitted.program == original.program
    assert emitted.records == original.records
    assert emitted.describe()["component_comments"] == original.describe()["component_comments"]
    assert emitted.inspection_warnings == ()
    assert repair_component_name_padding(repaired) == repaired
    assert len(repaired) == len(raw)


def test_actual_text_disagreement_cannot_be_repaired_as_padding():
    raw = padded_names(5, 7)
    p = parse(raw, inspection=True)
    changed = bytearray(raw)
    start = p.memory_start + SIZE + 4
    changed[start + p.secondary.index(b"ALPHA")] ^= 1
    with pytest.raises(ValueError, match="disagree"):
        parse(bytes(changed), inspection=True)
    with pytest.raises(ValueError):
        repair_component_name_padding(bytes(changed))
    raw = populated_project(True)
    p = parse(raw, inspection=True)
    changed = bytearray(raw)
    changed[p.memory_start + SIZE + 4 + p.secondary.index(b"LABEL")] ^= 1
    with pytest.raises(ValueError, match="differing"):
        repair_component_name_padding(bytes(changed))


def test_padding_inside_text_is_not_ignored():
    raw = padded_names(5, 7)
    p = parse(raw, inspection=True)
    changed = bytearray(raw)
    changed[p.memory_start + SIZE + 4 + p.secondary.index(b"ALPHA") + 2] ^= 0xFF ^ ord("P")
    with pytest.raises(ValueError, match="disagree"):
        parse(bytes(changed), inspection=True)


def test_repair_keeps_opaque_secondary_data_and_strict_generation_gate():
    raw = populated_project(True)
    original = parse(raw, inspection=True)
    fixed = repair_component_name_padding(raw)
    inspected = parse(fixed, inspection=True)
    assert inspected.secondary[0x800:0x802] == original.secondary[0x800:0x802] == b"AB"
    assert inspected.program == original.program
    assert inspected.records == original.records
    assert inspected.inspection_warnings == ()
    with pytest.raises(ValueError):
        parse(fixed)
