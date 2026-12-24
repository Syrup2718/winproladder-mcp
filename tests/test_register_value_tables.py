"""Synthetic dynamic register tables keep duplicate values and project bytes consistent."""

import asyncio
import struct
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from test_pdw import synthetic_template

from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw_project import Record, parse, rewrite_metadata
from winproladder_mcp.pdw_tables import encode_tables, read_table


def table_record(values=(11, 23, 47), *, flags=0x1000, ref=b"R20", capacity=3820):
    texts = (b"VALUES", b"SYNTHETIC", ref)
    payload = b"".join(struct.pack("<H", len(text) + 1) + text + b"\0" for text in texts)
    payload += struct.pack("<IHHH", 0x40, flags, 0, capacity)
    words = struct.pack(f"<{len(values)}H", *values)
    cells = struct.pack("<H", len(values))
    for value in values:
        cells += struct.pack("<BHHI", 1, 0, 0x40, value)
    for body in (words, cells):
        data = struct.pack("<I", len(body)) + body
        payload += struct.pack("<I", len(data)) + data
    return 0x1015, payload, b"\0\0"


def test_dynamic_register_values_are_not_communication_commands():
    source = table_record()
    decoded = read_table(*source)
    assert decoded["data_interpretation"] == "dynamic_register_words"
    assert decoded["allocation"] == "dynamic"
    assert decoded["values"] == [11, 23, 47]
    assert decoded["entries"] == [
        {"ref": "R20", "value": 11},
        {"ref": "R21", "value": 23},
        {"ref": "R22", "value": 47},
    ]
    assert encode_tables([{"template_name": "VALUES", "values": [11, 23, 47]}], [source]) == [
        source
    ]
    assert read_table(*table_record(flags=0))["data_interpretation"] == "opaque"
    assert read_table(source[0], source[1], b"\x12\x34")["data_interpretation"] == "opaque"


@pytest.mark.parametrize("values", [[0], [32767, 0], [7, 9, 11, 13]])
def test_dynamic_value_resize_preserves_configuration_and_program(values):
    original = parse(synthetic_template())
    source = table_record()
    records = (*original.records, Record(*source))
    raw = original.raw[: original.tail_start] + b"".join(r.encode() for r in records) + FOOTER
    edited = rewrite_metadata(
        raw, "UPDATED", tables=[{"template_name": "VALUES", "values": values}]
    )
    emitted = parse(edited)
    assert emitted.plain == original.plain
    assert emitted.secondary == original.secondary
    assert emitted.records[:-1] == original.records
    result = emitted.describe()["tables"][0]
    assert result["values"] == values
    for key in ("name", "comment", "start_ref", "type_code", "flags_raw", "capacity_words"):
        assert result[key] == read_table(*source)[key]
    assert result["allocation"] == "dynamic"


@pytest.mark.parametrize("values", [[], [True], [-32769], [32768], [1.5], ["1"], [1] * 1001])
def test_invalid_or_unverified_values_fail_before_writing(values):
    with pytest.raises(ValueError):
        encode_tables([{"template_name": "VALUES", "values": values}], [table_record()])


def test_register_table_bounds_and_duplicate_representation_mismatches_are_rejected():
    with pytest.raises(ValueError, match="capacity"):
        read_table(*table_record(capacity=2))
    with pytest.raises(ValueError, match="bank boundary"):
        read_table(*table_record(ref=b"R3838"))
    with pytest.raises(ValueError, match="observed R0"):
        read_table(*table_record(ref=b"D20"))
    source = table_record(ref=b"R3838", values=(1,))
    with pytest.raises(ValueError, match="bank boundary"):
        encode_tables([{"template_name": "VALUES", "values": [1, 2, 3]}], [source])
    tag, payload, checksum = table_record()
    for size in range(len(payload)):
        with pytest.raises(ValueError):
            read_table(tag, payload[:size], checksum)
    for offset, message in [(-4, "representations disagree"), (-9, "comment framing")]:
        damaged = bytearray(payload)
        damaged[offset] ^= 1
        with pytest.raises(ValueError, match=message):
            read_table(tag, bytes(damaged), checksum)
    with pytest.raises(ValueError, match="template_name"):
        encode_tables([{"template_name": "MISSING", "values": [1]}], [table_record()])


def test_dynamic_register_tables_over_real_stdio_preserve_source_and_reject_bad_values(tmp_path):
    original = parse(synthetic_template())
    records = (*original.records, Record(*table_record()))
    raw = original.raw[: original.tail_start] + b"".join(r.encode() for r in records) + FOOTER
    source = tmp_path / "source.pdw"
    source.write_bytes(raw)

    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            inspected = await session.call_tool("inspect_pdw", {"path": "source.pdw"})
            assert not inspected.isError
            assert inspected.structuredContent["tables"][0]["values"] == [11, 23, 47]
            arguments = {
                "source_path": "source.pdw",
                "output_name": "updated.pdw",
                "tables": [{"template_name": "VALUES", "values": [19, 29]}],
            }
            result = await session.call_tool("rewrite_pdw_metadata", arguments)
            assert not result.isError, result.content
            project = parse((tmp_path / "artifacts/updated.pdw").read_bytes())
            assert project.describe()["tables"][0]["values"] == [19, 29]
            assert project.plain == original.plain and project.secondary == original.secondary
            duplicate = await session.call_tool("rewrite_pdw_metadata", arguments)
            assert duplicate.isError
            arguments["output_name"] = "invalid.pdw"
            arguments["tables"] = [{"template_name": "VALUES", "values": [True]}]
            failed = await session.call_tool("rewrite_pdw_metadata", arguments)
            assert failed.isError
            assert not (tmp_path / "artifacts/invalid.pdw").exists()

    asyncio.run(run())
    assert source.read_bytes() == raw
