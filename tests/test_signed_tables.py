"""Synthetic signed tables exercise native zero-extension and display-mode framing."""

import asyncio
import base64
import struct
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from test_pdw import synthetic_template
from test_tab import independent_resource

from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw_project import Record, parse, rewrite_metadata
from winproladder_mcp.pdw_tables import encode_tables, read_table
from winproladder_mcp.register_tables import RegisterTableSpec
from winproladder_mcp.tab import parse_tab, render_tab

VALUES = [-32768, -500, -1, 0, 32767]


def signed_fixture(values=VALUES, *, flags=0x9001, sign_extend=False, mismatch=False):
    payload = b""
    for text in ("SIGNED_TEST", "", "R30"):
        encoded = text.encode() + b"\0"
        payload += struct.pack("<H", len(encoded)) + encoded
    payload += struct.pack("<IHHH", 64, flags, len(values), len(values))
    words = struct.pack(f"<{len(values)}h", *values)
    if mismatch:
        words = bytes([words[0] ^ 1]) + words[1:]
    cells = struct.pack("<H", len(values))
    for value in values:
        stored = value & (0xFFFFFFFF if sign_extend else 0xFFFF)
        cells += b"\x01\0\0" + struct.pack("<HI", 64, stored)
    for body in (words, cells):
        buffer = struct.pack("<I", len(body)) + body
        payload += struct.pack("<I", len(buffer)) + buffer
    return (
        independent_resource()[:256]
        + struct.pack("<HH", 0x1015, len(payload))
        + payload
        + b"\0\0"
        + FOOTER
    )


def signed_spec(values=VALUES, **changes):
    return RegisterTableSpec.model_validate(
        {
            "name": "SIGNED_TEST",
            "start_ref": "R30",
            "allocation": "fixed",
            "allocation_size": len(values),
            "items": [{"value": value} for value in values],
        }
        | changes
    )


def test_signed_fixed_words_and_zero_extended_cells_match_independent_bytes():
    raw = signed_fixture()
    model = signed_spec()
    assert model.signed is True
    assert render_tab(model) == raw
    table = parse_tab(raw).details
    assert table["values"] == VALUES
    assert table["signed"] is True
    assert table["value_encoding"] == "signed_int16"
    assert table["flags_raw"] == 0x9001
    assert table["allocation_valid"] is True
    assert table["entries"][-1] == {"ref": "R34", "value": 32767}
    positive = signed_spec([0, 17], signed=True)
    assert render_tab(positive) == signed_fixture([0, 17])


@pytest.mark.parametrize("kwargs", [{"sign_extend": True}, {"mismatch": True}])
def test_noncanonical_or_disagreeing_negative_representations_are_rejected(kwargs):
    with pytest.raises(ValueError):
        parse_tab(signed_fixture(**kwargs))


@pytest.mark.parametrize(
    "changes",
    [
        {"allocation": "dynamic", "allocation_size": None, "signed": True},
        {"items": [{"value": -32769}]},
        {"items": [{"value": 32768}]},
        {"items": [{"value": -1, "bits": 32}], "signed": True},
        {"items": [{"value": -2147483648, "bits": 32}], "signed": True},
        {"items": [{"value": -1}, {"value": 1, "bits": 32}], "signed": True},
        {"signed": 1},
        {"items": [{"value": True}]},
    ],
)
def test_signed_generation_rejects_unverified_modes_and_invalid_boundaries(changes):
    with pytest.raises(ValueError):
        signed_spec(**changes)


def test_signed_dynamic_mode_remains_opaque_without_native_evidence():
    assert parse_tab(signed_fixture(flags=0x9000)).details["data_interpretation"] == "opaque"


def dynamic_fixture(rows, *, fixed=False):
    payload = b""
    for text in ("SIGNED_TEST", "", "R30"):
        encoded = text.encode() + b"\0"
        payload += struct.pack("<H", len(encoded)) + encoded
    count = sum(bits // 16 for _, bits in rows)
    payload += struct.pack(
        "<IHHH", 64, 0x1001 if fixed else 0x1000, count if fixed else 0, count if fixed else 3810
    )
    words = b"".join(
        (value & ((1 << bits) - 1)).to_bytes(bits // 8, "little") for value, bits in rows
    )
    cells = struct.pack("<H", len(rows))
    for value, bits in rows:
        cells += b"\x01\0\0" + struct.pack("<HI", 64 if bits == 16 else 96, value & 0xFFFFFFFF)
    for body in (words, cells):
        buffer = struct.pack("<I", len(body)) + body
        payload += struct.pack("<I", len(buffer)) + buffer
    return (
        independent_resource()[:256]
        + struct.pack("<HH", 0x1015, len(payload))
        + payload
        + b"\0\0"
        + FOOTER
    )


def test_dynamic_mixed_negative_cells_match_independent_native_representation():
    rows = [(-2147483648, 32), (-65536, 32), (-1, 16), (0, 16), (32767, 16), (2147483647, 32)]
    model = RegisterTableSpec(
        name="SIGNED_TEST", start_ref="R30", items=[{"value": v, "bits": b} for v, b in rows]
    )
    raw = dynamic_fixture(rows)
    assert render_tab(model) == raw
    decoded = parse_tab(raw).details
    assert decoded["values"] == [v for v, _ in rows]
    assert decoded["entries"][-1]["ref"] == "R37"
    assert decoded["flags_raw"] == 0x1000


def test_out_of_width_cells_are_preserved_and_need_explicit_type_correction():
    rows = [(-10000, 32), (-123, 16), (0, 32), (151515, 16), (1231451251, 32)]
    raw = dynamic_fixture(rows)
    inspected = parse_tab(raw)
    assert inspected.raw == raw
    assert inspected.details["data_interpretation"] == "invalid_register_values"
    assert inspected.details["values"][3] == 151515
    source = (0x1015, raw[260:-8], b"\0\0")
    with pytest.raises(ValueError, match="explicit items"):
        encode_tables([{"template_name": "SIGNED_TEST", "values": [v for v, _ in rows]}], [source])
    items = [{"value": v, "bits": 32 if v == 151515 else b} for v, b in rows]
    corrected = encode_tables([{"template_name": "SIGNED_TEST", "items": items}], [source])[0]
    decoded = read_table(*corrected)
    assert decoded["values"] == [v for v, _ in rows]
    assert decoded["value_word_count"] == 9
    assert decoded["items"][3]["bits"] == 32
    damaged = bytearray(raw)
    # The word buffer is independently checked even when the typed value is invalid.
    marker = struct.pack("<I", 16) + struct.pack("<i", -10000)
    pos = damaged.find(marker)
    assert pos > 0
    damaged[pos + 4] ^= 1
    with pytest.raises(ValueError, match="representations disagree"):
        parse_tab(bytes(damaged))


def test_24ma_metadata_and_template_generation_preserve_modules_without_direct_initialization(
    tmp_path,
):
    from test_pdw_modules import module_template

    from winproladder_mcp.io_contract import IOContract
    from winproladder_mcp.ir import Ladder, Network
    from winproladder_mcp.pdw_project import new_project
    from winproladder_mcp.service import Service

    original = parse(module_template("FBs-24MA"))
    raw = dynamic_fixture([(-10000, 32), (-123, 16), (151515, 16)])
    records = (*original.records, Record(0x1015, raw[260:-8], b"\0\0"))
    source = original.raw[: original.tail_start] + b"".join(r.encode() for r in records) + FOOTER
    output = rewrite_metadata(
        source,
        "COPY",
        tables=[
            {
                "template_name": "SIGNED_TEST",
                "items": [
                    {"value": -10000, "bits": 32},
                    {"value": -123},
                    {"value": 151515, "bits": 32},
                ],
            }
        ],
    )
    emitted = parse(output)
    assert emitted.model == "FBs-24MA"
    assert emitted.plain == original.plain and emitted.secondary == original.secondary
    assert emitted.module_payload == original.module_payload
    assert emitted.records[:-1] == original.records
    with pytest.raises(ValueError, match="supported FBs profile"):
        new_project("FBs-24MA")
    (tmp_path / "source.pdw").write_bytes(output)
    assert Service(tmp_path).inspect_pdw("source.pdw")["model"] == "FBs-24MA"
    result = Service(tmp_path).generate_project_pdw(
        "recompiled.pdw",
        "source.pdw",
        Ladder(profile="FBs-24MA", networks=[Network(empty=True)]),
        IOContract(inputs=[], outputs=[]),
    )
    rebuilt = parse((tmp_path / "artifacts/recompiled.pdw").read_bytes())
    assert result["project_source"] == "template"
    assert rebuilt.model == "FBs-24MA"
    assert rebuilt.module_payload == original.module_payload
    assert rebuilt.describe()["tables"][0]["values"] == [-10000, -123, 151515]


def test_fixed_mixed_negative_combination_matches_independent_bytes_and_reports_inference(tmp_path):
    from winproladder_mcp.service import Service

    rows = [(-1, 16), (-500, 16), (-32768, 16), (-1, 32), (-65536, 32), (-2147483648, 32)]
    model = RegisterTableSpec(
        name="SIGNED_TEST",
        start_ref="R30",
        allocation="fixed",
        allocation_size=9,
        items=[{"value": v, "bits": b} for v, b in rows],
    )
    assert model.signed is False
    raw = render_tab(model)
    assert raw == dynamic_fixture(rows, fixed=True)
    detail = parse_tab(raw).details
    assert detail["values"] == [v for v, _ in rows]
    assert detail["flags_raw"] == 0x1001 and detail["value_word_count"] == 9
    result = Service(tmp_path).write_register_table("fixed.tab", model)
    assert any("combine observed formats" in warning for warning in result["warnings"])


def test_value_edits_preserve_signed_display_and_enable_it_for_negative_fixed_values():
    raw = signed_fixture()
    source = (0x1015, raw[260:-8], b"\0\0")
    assert encode_tables([{"template_name": "SIGNED_TEST", "values": VALUES}], [source]) == [source]
    positive = encode_tables([{"template_name": "SIGNED_TEST", "values": [1] * 5}], [source])[0]
    detail = read_table(*positive)
    assert detail["signed"] is True and detail["values"] == [1] * 5
    unsigned = signed_fixture([1] * 5, flags=0x1001)
    source = (0x1015, unsigned[260:-8], b"\0\0")
    negative = encode_tables([{"template_name": "SIGNED_TEST", "values": VALUES}], [source])[0]
    assert negative == (0x1015, raw[260:-8], b"\0\0")


def test_signed_tab_stdio_delivery_and_no_overwrite(tmp_path):
    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            arguments = {"output_name": "signed.tab", "table": signed_spec().model_dump()}
            result = await session.call_tool("generate_register_table", arguments)
            assert not result.isError, result.content
            raw = (tmp_path / "artifacts/signed.tab").read_bytes()
            assert raw == signed_fixture()
            resource = await session.read_resource(result.structuredContent["artifact"]["uri"])
            assert base64.b64decode(resource.contents[0].blob) == raw
            inspected = await session.call_tool(
                "inspect_register_table", {"path": "artifacts/signed.tab"}
            )
            assert not inspected.isError
            assert inspected.structuredContent["table"]["values"] == VALUES
            assert (await session.call_tool("generate_register_table", arguments)).isError
            assert (tmp_path / "artifacts/signed.tab").read_bytes() == raw

    asyncio.run(run())


def test_signed_pdw_edit_preserves_program_memories_and_unrelated_records():
    project = parse(synthetic_template())
    table = signed_fixture()
    records = (*project.records, Record(0x1015, table[260:-8], b"\0\0"))
    source = project.raw[: project.tail_start] + b"".join(r.encode() for r in records) + FOOTER
    values = [-10, -20, -30, -40, -50]
    updated = rewrite_metadata(
        source, "SIGNED_COPY", tables=[{"template_name": "SIGNED_TEST", "values": values}]
    )
    emitted = parse(updated)
    assert emitted.plain == project.plain
    assert emitted.secondary == project.secondary
    assert emitted.records[:-1] == project.records
    assert emitted.describe()["tables"][0]["values"] == values
    assert emitted.describe()["tables"][0]["signed"] is True
