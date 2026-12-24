"""Synthetic TAB exports verify typed cells, allocation contracts and real MCP delivery."""

import asyncio
import base64
import hashlib
import struct
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import BlobResourceContents, EmbeddedResource
from pydantic import ValidationError
from test_pdw import synthetic_template

from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw_project import Record, parse, rewrite_metadata
from winproladder_mcp.pdw_tables import encode_tables
from winproladder_mcp.register_tables import RegisterTableSpec
from winproladder_mcp.service import Service
from winproladder_mcp.tab import parse_tab, render_tab


def spec(*, fixed=False):
    return RegisterTableSpec(
        name="合成",
        start_ref="R30",
        allocation="fixed" if fixed else "dynamic",
        allocation_size=4 if fixed else None,
        items=[
            {"value": 13, "comment": "行一\r\nNOTE"},
            {"value": 70000, "bits": 32},
            {"value": 13},
        ],
    )


def independent_resource(*, fixed=False, wrong_size=False, name="合成"):
    header = bytearray(256)
    header[:29] = b"Fatek Resource File Format 1\x16"
    header[128:134] = b"FB-RES"
    header[144:156] = b"WinProladder"
    header[160:168] = b"FBs-20MC"
    header[176:178] = b"@@"
    header[192:194] = b"J\x01"
    payload = b""
    for text in (name, "", "R30"):
        data = text.encode("cp950") + b"\0"
        payload += struct.pack("<H", len(data)) + data
    size = 3 if wrong_size else 4
    payload += struct.pack(
        "<IHHH", 64, 0x1001 if fixed else 0x1000, size if fixed else 0, size if fixed else 3810
    )
    raw_words = struct.pack("<HIH", 13, 70000, 13)
    cells = struct.pack("<H", 3)
    for value, kind, text in [(13, 64, "行一\r\nNOTE"), (70000, 96, ""), (13, 64, "")]:
        data = text.encode("cp950") + b"\0"
        cells += struct.pack("<H", len(data)) + data + struct.pack("<HI", kind, value)
    for body in (raw_words, cells):
        buffer = struct.pack("<I", len(body)) + body
        payload += struct.pack("<I", len(buffer)) + buffer
    return bytes(header) + struct.pack("<HH", 0x1015, len(payload)) + payload + b"\0\0" + FOOTER


@pytest.mark.parametrize("fixed", [False, True])
def test_typed_comments_and_allocation_match_independent_bytes(fixed):
    expected = independent_resource(fixed=fixed)
    assert render_tab(spec(fixed=fixed)) == expected
    decoded = parse_tab(expected)
    assert decoded.raw == expected
    assert decoded.details["items"] == [item.model_dump() for item in spec().items]
    assert decoded.details["allocation_valid"] is True
    assert decoded.details["entries"] == [
        {"ref": "R30", "value": 13},
        {"ref": "R31", "value": 70000},
        {"ref": "R33", "value": 13},
    ]
    assert decoded.details["value_word_count"] == 4


def test_inconsistent_fixed_source_is_inspected_without_silent_correction():
    raw = independent_resource(fixed=True, wrong_size=True)
    decoded = parse_tab(raw)
    assert decoded.raw == raw
    assert decoded.details["allocation_size"] == 3
    assert decoded.details["allocation_valid"] is False
    assert decoded.details["allocation_warnings"]
    with pytest.raises(ValidationError, match="word count"):
        RegisterTableSpec.model_validate(spec(fixed=True).model_dump() | {"allocation_size": 3})
    with pytest.raises(ValidationError, match="word count"):
        RegisterTableSpec.model_validate(spec(fixed=True).model_dump() | {"allocation_size": 5})


def test_fixed_pdw_correction_is_explicit_and_preserves_every_other_record():
    original = parse(synthetic_template())
    raw_tab = independent_resource(fixed=True, wrong_size=True)
    source = (0x1015, raw_tab[260:-8], b"\0\0")
    records = (*original.records, Record(*source))
    raw = original.raw[: original.tail_start] + b"".join(r.encode() for r in records) + FOOTER
    values = {"template_name": "合成", "values": [13, 70000, 13]}
    assert encode_tables([values], [source]) == [source]
    with pytest.raises(ValueError, match="word count"):
        encode_tables([values | {"values": [15, 70000, 13]}], [source])
    updated = rewrite_metadata(raw, "COPY", tables=[values | {"allocation_size": 4}])
    project = parse(updated)
    table = project.describe()["tables"][0]
    assert table["allocation_valid"] is True
    assert table["allocation_size"] == 4
    assert table["items"] == parse_tab(raw_tab).details["items"]
    assert project.plain == original.plain and project.secondary == original.secondary
    assert project.records[:-1] == original.records


@pytest.mark.parametrize(
    "change",
    [
        {"start_ref": "R3838"},
        {"start_ref": "D30"},
        {"allocation_size": 4},
        {"items": [{"value": True}]},
        {"items": [{"value": -32769}]},
        {"items": [{"value": 32768}]},
        {"items": [{"value": 2147483648, "bits": 32}]},
        {"items": [{"value": 1, "comment": "bad\0text"}]},
        {"name": "🙂"},
    ],
)
def test_unverified_values_and_fields_are_rejected(change):
    with pytest.raises(ValueError):
        RegisterTableSpec.model_validate(spec().model_dump() | change)


def test_tab_rejects_bad_framing_and_preserves_unknown_trailers(tmp_path):
    raw = independent_resource()
    for size in range(len(raw)):
        with pytest.raises(ValueError):
            parse_tab(raw[:size])
    for offset in (0, 160, 256, 258, -1):
        changed = bytearray(raw)
        changed[offset] ^= 1
        with pytest.raises(ValueError):
            parse_tab(bytes(changed))
    opaque = raw[:-8] + b"\x12\x34" + raw[-6:]
    assert parse_tab(opaque).raw == opaque
    assert parse_tab(opaque).details["data_interpretation"] == "opaque"
    service = Service(tmp_path)
    for name in ("../escape.tab", "values.pdw", "bad:name.tab"):
        with pytest.raises(ValueError):
            service.write_register_table(name, spec())
    huge = spec().model_dump() | {"items": [{"value": 1, "comment": "x" * 1000}] * 70}
    with pytest.raises(ValueError, match="65535"):
        render_tab(RegisterTableSpec.model_validate(huge))


def test_tab_tools_deliver_exact_binary_over_stdio_without_overwriting(tmp_path):
    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            args = {"output_name": "生成.tab", "table": spec(fixed=True).model_dump()}
            result = await session.call_tool("generate_register_table", args)
            assert not result.isError, result.content
            data = result.structuredContent
            raw = (tmp_path / "artifacts/生成.tab").read_bytes()
            assert raw == independent_resource(fixed=True)
            assert data["artifact"]["sha256"] == hashlib.sha256(raw).hexdigest()
            embedded = next(c for c in result.content if isinstance(c, EmbeddedResource))
            assert isinstance(embedded.resource, BlobResourceContents)
            assert base64.b64decode(embedded.resource.blob) == raw
            resource = await session.read_resource(embedded.resource.uri)
            assert base64.b64decode(resource.contents[0].blob) == raw
            inspected = await session.call_tool(
                "inspect_register_table", {"path": "artifacts/生成.tab"}
            )
            assert not inspected.isError
            assert inspected.structuredContent["table"]["allocation_size"] == 4
            duplicate = await session.call_tool("generate_register_table", args)
            assert duplicate.isError
            assert (tmp_path / "artifacts/生成.tab").read_bytes() == raw
            rejected = await session.call_tool("inspect_register_table", {"path": "../outside.tab"})
            assert rejected.isError

    asyncio.run(run())


def test_multi_table_order_comments_and_framing_match_independent_records():
    first = independent_resource()
    second = independent_resource(fixed=True, name="另一表")
    expected = first[:-6] + second[256:]
    model = RegisterTableSpec.model_validate(spec(fixed=True).model_dump() | {"name": "另一表"})
    assert render_tab([spec(), model]) == expected
    parsed = parse_tab(expected)
    assert [table["name"] for table in parsed.tables] == ["合成", "另一表"]
    assert [table["allocation"] for table in parsed.tables] == ["dynamic", "fixed"]
    assert parsed.tables[1]["items"] == [item.model_dump() for item in model.items]
    assert parsed.tables[1]["record_offset"] == len(first) - 6
    with pytest.raises(ValueError, match="tables collection"):
        _ = parsed.details
    opaque = expected[:-8] + b"\x12\x34" + expected[-6:]
    inspected = parse_tab(opaque)
    assert inspected.raw == opaque
    assert inspected.tables[0]["values"] == [13, 70000, 13]
    assert inspected.tables[1]["data_interpretation"] == "opaque"
    assert inspected.tables[1]["record_trailer_hex"] == "1234"


def test_multi_table_limits_duplicate_names_and_bad_second_record_are_rejected(tmp_path):
    first = independent_resource()
    duplicate = first[:-6] + first[256:]
    with pytest.raises(ValueError, match="Duplicate"):
        parse_tab(duplicate)
    with pytest.raises(ValueError, match="Duplicate"):
        render_tab([spec(), spec()])
    for tables in ([], [spec()] * 101):
        with pytest.raises(ValueError, match=r"1\.\.100"):
            render_tab(tables)
    with pytest.raises(ValueError, match="at least one"):
        parse_tab(first[:256] + FOOTER)
    combined = first[:-6] + independent_resource(name="SECOND")[256:]
    changed = bytearray(combined)
    changed[len(first) - 6] ^= 1
    with pytest.raises(ValueError, match="bounded"):
        parse_tab(bytes(changed))
    changed = bytearray(combined)
    changed[len(first) - 4 : len(first) - 2] = b"\xff\xff"
    with pytest.raises(ValueError, match="Truncated"):
        parse_tab(bytes(changed))
    too_many = (
        first[:256]
        + b"".join(independent_resource(name=f"T{i}")[256:-6] for i in range(101))
        + FOOTER
    )
    with pytest.raises(ValueError, match="100-table"):
        parse_tab(too_many)
    service = Service(tmp_path)
    invalid = spec(fixed=True).model_copy(update={"allocation_size": 3})
    with pytest.raises(ValueError, match="word count"):
        service.write_register_table("invalid.tab", [spec(), invalid])
    assert not (tmp_path / "artifacts/invalid.tab").exists()


def test_multi_table_generation_and_inspection_over_stdio(tmp_path):
    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            capabilities = await session.call_tool("get_capabilities", {})
            assert not capabilities.isError
            assert capabilities.structuredContent["register_table"]["generate_tool"] == (
                "generate_register_table"
            )
            assert ".tab" in capabilities.structuredContent["writes"]
            second = spec(fixed=True).model_dump() | {"name": "另一表"}
            result = await session.call_tool(
                "generate_register_table",
                {
                    "output_name": "multi.tab",
                    "table": [spec().model_dump(), second],
                },
            )
            assert not result.isError, result.content
            assert result.structuredContent["table_count"] == 2
            assert result.structuredContent["table"] is None
            raw = (tmp_path / "artifacts/multi.tab").read_bytes()
            assert (
                raw
                == independent_resource()[:-6]
                + independent_resource(fixed=True, name="另一表")[256:]
            )
            metadata = result.structuredContent["artifact"]
            resource = await session.read_resource(metadata["uri"])
            assert base64.b64decode(resource.contents[0].blob) == raw
            inspected = await session.call_tool(
                "inspect_register_table",
                {
                    "path": "artifacts/multi.tab",
                },
            )
            assert not inspected.isError
            assert inspected.structuredContent["table_count"] == 2
            assert [table["name"] for table in inspected.structuredContent["tables"]] == [
                "合成",
                "另一表",
            ]
            failed = await session.call_tool(
                "generate_register_table",
                {
                    "output_name": "bad_multi.tab",
                    "table": [second, second],
                },
            )
            assert failed.isError
            assert not (tmp_path / "artifacts/bad_multi.tab").exists()

    asyncio.run(run())
