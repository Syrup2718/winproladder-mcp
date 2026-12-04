"""Artificial M-BUS buffers verify reserved bytes survive semantic table edits."""

import struct

import pytest
from test_pdw import synthetic_template

from winproladder_mcp.pdw_project import Record, parse, rewrite_metadata
from winproladder_mcp.pdw_tables import encode_tables, read_table


def fixture():
    strings = [b"BUS\0", b"NOTE\0", b"R5020\0"]
    prefix = b"".join(len(s).to_bytes(2, "little") + s for s in strings)
    prefix += struct.pack("<IHHH", 0xA0000080, 0xA001, 0, 3072)
    words = [0xAA50, 0xBB01, 0xCC03, 0xDD01, 0xEE02, 0xFF0C, 50, 0x1104, 11, 0x2468]
    data = struct.pack("<10H", *words)
    buffer = len(data).to_bytes(4, "little") + data
    payload = prefix + (len(buffer).to_bytes(4, "little") + buffer) * 2
    return (0x1015, payload, b"\0\0")


def command():
    return {
        "station": 3,
        "command": 1,
        "length": 2,
        "master_ref": "R50",
        "slave_type": 4,
        "slave_address": 11,
    }


def test_modbus_table_decodes_fields_and_identity_edit_preserves_every_byte():
    source = fixture()
    decoded = read_table(*source)
    assert decoded["data_interpretation"] == "modbus_commands"
    assert decoded["buffers"][0]["commands"] == [command()]
    assert decoded["buffers"][0]["reserved_tail_hex"] == "6824"
    assert encode_tables([{"template_name": "BUS", "commands": [command()]}], [source]) == [source]


def test_modbus_semantic_edit_keeps_reservations_and_program():
    source = fixture()
    changed = command() | {"station": 7, "slave_address": 30, "master_ref": "D60"}
    result = encode_tables([{"template_name": "BUS", "commands": [changed]}], [source])[0]
    before, after = read_table(*source), read_table(*result)
    assert after["buffers"][0]["commands"] == [changed]
    for key in ("reserved_header_hex", "reserved_tail_hex"):
        assert before["buffers"][0][key] == after["buffers"][0][key]
    assert [(a & 0xFF00) for a in before["buffers"][0]["commands_raw"][0]][:4] == [
        (a & 0xFF00) for a in after["buffers"][0]["commands_raw"][0]
    ][:4]
    template = parse(synthetic_template())
    raw = (
        template.raw[: template.tail_start]
        + b"".join(r.encode() for r in (*template.records, Record(*source)))
        + bytes.fromhex("ffff00000000")
    )
    edited = rewrite_metadata(
        raw, "CHANGED", tables=[{"template_name": "BUS", "commands": [changed]}]
    )
    emitted = parse(edited)
    assert emitted.plain == template.plain and emitted.secondary == template.secondary
    assert emitted.describe()["tables"][0]["buffers"][0]["commands"] == [changed]


@pytest.mark.parametrize(
    "update",
    [
        {"station": 0},
        {"command": 3, "length": 2},
        {"length": 126},
        {"master_ref": "R3840"},
        {"slave_address": 65535},
        {"station": True},
        {"slave_type": 7},
    ],
)
def test_invalid_modbus_register_transactions_are_rejected(update):
    with pytest.raises(ValueError):
        encode_tables([{"template_name": "BUS", "commands": [command() | update]}], [fixture()])


def test_modbus_count_and_duplicate_buffers_cannot_be_silently_changed():
    with pytest.raises(ValueError, match="transaction count"):
        encode_tables([{"template_name": "BUS", "commands": []}], [fixture()])
    tag, payload, checksum = fixture()
    changed = bytearray(payload)
    changed[-1] ^= 1
    with pytest.raises(ValueError, match="buffers disagree"):
        encode_tables(
            [{"template_name": "BUS", "commands": [command()]}], [(tag, bytes(changed), checksum)]
        )
