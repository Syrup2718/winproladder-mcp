"""Synthetic populated-program inspection; no private project dependencies."""

import asyncio
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from test_pdw import synthetic_template

from winproladder_mcp.io_contract import IOContract
from winproladder_mcp.ir import Coil, Ladder, Network
from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw import SIZE
from winproladder_mcp.pdw_project import parse, record, unit, word_sum, xor
from winproladder_mcp.service import Service


def populated_project(register_comments=False, duplicate_ref=False):
    base = parse(synthetic_template())
    plain = bytearray(base.plain)
    program = bytes.fromhex("4000c1005feb4001c1015feb")
    count = len(program) // 2 - 1
    plain[0x106:0x10A] = count.to_bytes(2, "little") + (0x4EFF - count).to_bytes(2, "little")
    plain[0x10C:0x110] = (0x206).to_bytes(2, "little") + (0x20C).to_bytes(2, "little")
    plain[0x200:] = program + b"\xff" * (SIZE - 0x200 - len(program))
    plain[0xCA:0xCC] = word_sum(program).to_bytes(2, "little")
    plain[0xC8:0xCA] = ((word_sum(plain[0x100:0x200]) - 24) & 65535).to_bytes(2, "little")
    records = [unit(0x200, "MAIN"), unit(0x206, "SUB")]
    if register_comments:
        for ref in ["R17", "D19", "R17"] if duplicate_ref else ["R17", "D19"]:
            chunks = [ref.encode(), b"LABEL", b"Description"]
            records.append(
                record(0x1003, b"".join(len(x).to_bytes(2, "little") + x for x in chunks))
            )
    records.extend(r for r in base.records if r.tag != 0x1001)
    secondary = bytearray(base.secondary)
    if register_comments:
        blob = (
            b"\0"
            + (0x4011).to_bytes(2, "little")
            + b"LABEL"
            + b"\0"
            + (0x3013).to_bytes(2, "little")
            + b"LABEL"
        )
        secondary[0x5FFE - len(blob) : 0x5FFE] = blob
        secondary[0x800:0x802] = b"AB"
        plain[0x11E:0x120] = (0xFFFE - len(blob) - 2).to_bytes(2, "little")
        plain[0xC8:0xCA] = ((word_sum(plain[0x100:0x200]) - 24) & 65535).to_bytes(2, "little")
    raw = bytearray(base.raw[: base.tail_start])
    raw[base.memory_start : base.memory_start + SIZE] = xor(bytes(plain), base.mask)
    second_start = base.memory_start + SIZE + 4
    raw[second_start : second_start + len(secondary)] = xor(bytes(secondary), base.secondary_mask)
    return bytes(raw) + b"".join(r.encode() for r in records) + FOOTER


def test_inspect_populated_program_and_register_comments(tmp_path):
    raw = populated_project(True)
    with pytest.raises(ValueError):
        parse(raw)
    inspected = parse(raw, inspection=True)
    description = inspected.describe()
    assert len(inspected.program) == 12
    assert description["program_regions"]["main_end"] == 0x206
    assert description["program_regions"]["full_end"] == 0x20C
    assert description["integrity"]["program_checksum"] is True
    assert description["integrity"]["component_name_memory"] is True
    assert description["inspection_warnings"] == []
    assert [x["ref"] for x in description["component_comments"]] == ["R17", "D19"]
    (tmp_path / "project.pdw").write_bytes(raw)
    service = Service(tmp_path)
    assert service.inspect_pdw("project.pdw")["program_regions"] == description["program_regions"]
    ladder = Ladder(
        profile="FBs-60MC-test16", networks=[Network(condition="X0", coils=[Coil(address=0)])]
    )
    with pytest.raises(ValueError):
        service.generate_project_pdw(
            "no.pdw", "project.pdw", ladder, IOContract(inputs=["X0"], outputs=["Y0"])
        )
    assert not (tmp_path / "artifacts/no.pdw").exists()
    assert (tmp_path / "project.pdw").read_bytes() == raw


def test_inspection_does_not_skip_checksums_padding_or_duplicate_refs():
    raw = populated_project()
    base = parse(raw, inspection=True)
    for relative in [0xCA, 0xC8, 0x203, 0x20F]:
        changed = bytearray(raw)
        changed[base.memory_start + relative] ^= 1
        with pytest.raises(ValueError):
            parse(bytes(changed), inspection=True)
    assert base.describe()["integrity"]["component_name_memory"] is True
    with pytest.raises(ValueError, match="Duplicate"):
        parse(populated_project(True, True), inspection=True)


def test_populated_conflicting_name_copy_is_diagnostic_not_silently_repaired():
    raw = populated_project(True)
    project = parse(raw, inspection=True)
    changed = bytearray(raw)
    second_start = project.memory_start + SIZE + 4
    changed[second_start + project.secondary.index(b"LABEL")] ^= 1
    inspected = parse(bytes(changed), inspection=True)
    assert inspected.describe()["integrity"]["component_name_memory"] is False
    assert inspected.describe()["inspection_warnings"] == [
        "Stored component-name copies disagree; inspection only"
    ]
    with pytest.raises(ValueError):
        parse(bytes(changed))


def test_inspection_via_stdio(tmp_path):
    (tmp_path / "project.pdw").write_bytes(populated_project(True))

    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "winproladder_mcp.server", "--root", str(tmp_path), "--compact-responses"],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("inspect_pdw", {"path": "project.pdw"})
            assert not result.isError, result.content
            data = result.structuredContent
            assert data["program_regions"]["full_end"] == 0x20C
            assert len(data["component_comments"]) == 2
            assert data["integrity"]["component_name_memory"] is True

    asyncio.run(run())
