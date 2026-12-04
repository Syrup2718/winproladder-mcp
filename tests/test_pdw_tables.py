"""Synthetic connection-table framing; never substitute integers for communication commands."""

import struct

import pytest
from test_pdw import synthetic_template

from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw_project import PdwSection, Record, build, parse
from winproladder_mcp.pdw_tables import check_table_records, encode_tables, read_table
from winproladder_mcp.service import Service


def connection_records(flags=0x2000):
    name, comment, ref = b"COMMANDS", b"SYNTHETIC", b"D250"
    words = struct.pack("<8H", 1, 17, 18, 19, 20, 21, 22, 23)
    data = struct.pack("<I", len(words)) + words
    modern = b"".join(struct.pack("<H", len(s) + 1) + s + b"\0" for s in (name, comment, ref))
    modern += struct.pack("<IHHH", 0x20000002, flags, 8, 8)
    modern += (struct.pack("<I", len(data)) + data) * 2
    legacy = b"".join(struct.pack("<H", len(s)) + s for s in (name, comment))
    legacy += struct.pack("<5H", 1, 0, 0x3000 + 250, 8, 8) + words
    checksum = sum(sum(struct.pack("<H", len(s))) + sum(s) for s in (name, comment))
    return [(0x1015, modern, b"\0\0"), (0x1005, legacy, struct.pack("<H", checksum))]


@pytest.mark.parametrize("flags", [0, 0x2000])
def test_type_code_selects_connection_commands_independently_of_flags(flags):
    records = connection_records(flags)
    check_table_records(records)
    modern, old = [read_table(*r) for r in records]
    assert modern["data_interpretation"] == "general_connection_commands"
    assert modern["buffers"][0]["command_count"] == 1
    assert modern["buffers"][0]["commands_raw"] == [[17, 18, 19, 20, 21, 22, 23]]
    assert "word_preview" not in modern["buffers"][0]
    assert old["reference_raw"] == 0x3000 + 250
    assert old["data_sha256"] == modern["buffers"][0]["data_sha256"]
    for size in range(len(records[0][1])):
        with pytest.raises(ValueError):
            read_table(0x1015, records[0][1][:size], b"\0\0")
    with pytest.raises(ValueError, match="checksum"):
        read_table(0x1005, records[1][1], b"\xff\xff")
    damaged = bytearray(records[0][1])
    damaged[-16:-14] = b"\x02\0"
    with pytest.raises(ValueError, match="command count"):
        read_table(0x1015, bytes(damaged), b"\0\0")


def test_connection_tables_preserved_removed_and_numeric_creation_rejected(tmp_path):
    original = parse(synthetic_template())
    records = tuple(Record(*r) for r in connection_records())
    raw = (
        original.raw[: original.tail_start]
        + b"".join(r.encode() for r in (*original.records, *records))
        + FOOTER
    )
    args = ([b""], [PdwSection(network_index=0, name="MAIN")], [""], [])
    preserved, _ = build(raw, *args)
    assert tuple(r for r in parse(preserved).records if r.tag in {0x1015, 0x1005}) == records
    removed, _ = build(raw, *args, tables=[])
    assert parse(removed).describe()["tables"] == []
    assert encode_tables([]) == []
    definitions = [{"name": "VALUES", "start_ref": "D200", "values": [1, 2, 3, 4]}]
    with pytest.raises(ValueError, match="general connection"):
        build(raw, *args, tables=definitions)
    (tmp_path / "source.pdw").write_bytes(raw)
    with pytest.raises(ValueError, match="general connection"):
        Service(tmp_path).rewrite_pdw_metadata("bad.pdw", "source.pdw", tables=definitions)
    assert not (tmp_path / "artifacts/bad.pdw").exists()
    assert (tmp_path / "source.pdw").read_bytes() == raw


def test_complex_table_buffers_are_inspected_without_assigning_semantics():
    payload = b"".join(
        struct.pack("<H", len(s) + 1) + s + b"\0" for s in (b"OPAQUE", b"", b"R5000")
    )
    payload += struct.pack("<IHHH", 0xA0000080, 0x2000, 0, 3072)
    payload += struct.pack("<I", 3) + b"abc" + struct.pack("<I", 2) + b"de"
    decoded = read_table(0x1015, payload, b"\x12\x34")
    assert decoded["buffers"][0]["bytes"] == 3
    assert decoded["data_interpretation"] == "opaque"
    check_table_records([(0x1015, payload, b"\x12\x34")])
