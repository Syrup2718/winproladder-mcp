"""Synthetic standalone monitor resources and real MCP artifact delivery."""

import asyncio
import base64
import hashlib
import struct
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import BlobResourceContents, EmbeddedResource, ResourceLink
from pydantic import AnyUrl, ValidationError

from winproladder_mcp.capabilities import capabilities
from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw_project import PdwStatusItem, PdwStatusPage
from winproladder_mcp.service import Service
from winproladder_mcp.spf import HEADER, parse_spf, render_spf


def page() -> PdwStatusPage:
    return PdwStatusPage(
        name="測試監視",
        items=[
            PdwStatusItem(ref="R17", column_raw=0, row=1),
            PdwStatusItem(ref="M23", column_raw=3, row=2, display_format="binary"),
            PdwStatusItem(ref="D19", column_raw=9, row=4, display_format="hex"),
        ],
    )


def synthetic_resource(page_name: str = "測試監視") -> bytes:
    # Independent construction: no vendor export or generator used as the expected bytes.
    header = bytearray(256)
    header[:29] = b"Fatek Resource File Format 1\x16"
    header[128:134] = b"FB-RES"
    header[144:156] = b"WinProladder"
    header[160:168] = b"FBs-20MC"
    header[176:178] = b"@@"
    header[192:194] = b"J\x01"
    name = page_name.encode("cp950")
    payload = struct.pack("<H", len(name) + 1) + name + b"\0" + b"\0" * 4 + b"\3\0"
    for col, row, display, ref, cached in (
        (0, 1, 0, b"R17", b"0"),
        (3, 2, 1, b"M23", b"OFF"),
        (9, 4, 2, b"D19", b"0"),
    ):
        payload += struct.pack("<HHH", col, row, display)
        for value in (ref, cached):
            payload += struct.pack("<H", len(value) + 1) + value + b"\0"
    return bytes(header) + struct.pack("<HH", 0x1014, len(payload)) + payload + b"\0\0" + FOOTER


def test_independent_framing_and_opaque_trailer() -> None:
    data = render_spf(page())
    assert data == synthetic_resource()
    assert parse_spf(data).page == page()
    changed = data[:-8] + b"\x4b\x07" + data[-6:]
    assert parse_spf(changed).raw == changed
    assert parse_spf(changed).details["items"][1]["cached_text"] == "OFF"
    assert capabilities()["status_page"]["generate_tool"] == "generate_status_page"


def test_stored_numeric_text_is_separate_from_the_reference() -> None:
    original = synthetic_resource()
    payload = original[260:-8].replace(b"\x02\x000\0", b"\x04\x00101\0")
    data = original[:258] + len(payload).to_bytes(2, "little") + payload + original[-8:]
    decoded = parse_spf(data)
    assert decoded.page == page()
    assert [(item["ref"], item["cached_text"]) for item in decoded.details["items"]] == [
        ("R17", "101"),
        ("M23", "OFF"),
        ("D19", "101"),
    ]
    assert decoded.raw == data


def test_multiple_records_preserve_order_and_trailers() -> None:
    first = synthetic_resource()
    second = synthetic_resource("第二頁")
    second_page = page().model_copy(update={"name": "第二頁"})
    emitted = render_spf([page(), second_page])
    assert emitted == first[:-6] + second[256:]

    second_offset = len(first) - len(FOOTER)
    raw = first[:-8] + b"\x12\x34" + second[256:-8] + b"\x56\x78" + FOOTER
    decoded = parse_spf(raw)
    assert decoded.raw == raw
    assert decoded.pages == [page(), second_page]
    assert [display["record_offset"] for display in decoded.displays] == [256, second_offset]
    assert [display["record_trailer_hex"] for display in decoded.displays] == ["1234", "5678"]
    with pytest.raises(ValueError, match="Multiple"):
        _ = decoded.page
    with pytest.raises(ValueError, match="Multiple"):
        _ = decoded.details

    with pytest.raises(ValueError, match="Truncated SPF"):
        parse_spf(raw[:-9] + FOOTER)
    with pytest.raises(ValueError, match="Duplicate"):
        parse_spf(first[:-6] + first[256:])
    with pytest.raises(ValueError, match="Duplicate"):
        render_spf([page(), page()])


def test_page_count_bounds() -> None:
    pages = [PdwStatusPage(name=f"Watch {number}") for number in range(101)]
    assert parse_spf(render_spf(pages[:100])).pages == pages[:100]
    with pytest.raises(ValueError, match="100 pages"):
        render_spf(pages)
    with pytest.raises(ValueError, match="at least one"):
        parse_spf(HEADER + FOOTER)
    with pytest.raises(ValueError, match=r"1\.\.100 pages"):
        render_spf([])
    oversized = render_spf(pages[:100])[:-6] + render_spf(pages[-1])[256:]
    with pytest.raises(ValueError, match="100-page"):
        parse_spf(oversized)


@pytest.mark.parametrize("display", ["decimal", "binary", "hex", "text", "unsigned", "float"])
def test_formats(display: str) -> None:
    value = PdwStatusPage.model_validate(
        {
            "name": "Watch",
            "items": [{"ref": "DR20", "column_raw": 6, "row": 1, "display_format": display}],
        }
    )
    assert parse_spf(render_spf(value)).page == value
    assert parse_spf(render_spf(PdwStatusPage(name="Empty"))).page.items == []


@pytest.mark.parametrize(
    "mutation",
    ["header", "tag", "length", "footer", "extra", "short", "flags", "display", "count", "text"],
)
def test_rejects_malformed_resources(mutation: str) -> None:
    data = bytearray(synthetic_resource())
    pos = 260 + 2 + len("測試監視".encode("cp950")) + 1
    if mutation == "header":
        data[192] ^= 1
    elif mutation == "tag":
        data[256] ^= 1
    elif mutation == "length":
        data[258] ^= 1
    elif mutation == "footer":
        data[-1] = 1
    elif mutation == "extra":
        data += b"extra"
    elif mutation == "short":
        data = data[:259]
    elif mutation == "flags":
        data[pos] = 1
    elif mutation == "display":
        data[pos + 10] = 6
    elif mutation == "count":
        data[pos + 4] = 4
    else:
        data[pos - 1] = 1
    with pytest.raises(ValueError):
        parse_spf(bytes(data))


@pytest.mark.parametrize(
    "item",
    [
        {"ref": "R9999", "column_raw": 0, "row": 1},
        {"ref": "R0", "column_raw": 1, "row": 1},
        {"ref": "R0", "column_raw": 0, "row": 0},
        {"ref": "R0", "column_raw": 0, "row": 1, "display_format": "unknown"},
    ],
)
def test_invalid_items(item: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        PdwStatusPage.model_validate({"name": "Watch", "items": [item]})


def test_duplicate_cells_and_invalid_name() -> None:
    value = page().model_dump()
    value["items"] *= 2
    with pytest.raises(ValidationError, match="Duplicate"):
        PdwStatusPage.model_validate(value)
    for name in ("😀", "bad\nname", "中" * 51):
        with pytest.raises((ValueError, UnicodeError)):
            PdwStatusPage(name=name)


def test_service_safe_write_and_inspection(tmp_path: Path) -> None:
    service = Service(tmp_path)
    result = service.write_status_page("watch.spf", page())
    target = Path(result["path"])
    assert target.read_bytes() == synthetic_resource()
    assert result["sha256"] == hashlib.sha256(target.read_bytes()).hexdigest()
    assert service.inspect_status_page(str(target))["page"] == page().model_dump()
    with pytest.raises(FileExistsError):
        service.write_status_page("watch.spf", page())
    for name in ("../escape.spf", "wrong.ldr", "sub/watch.spf", "C:watch.spf"):
        with pytest.raises(ValueError, match=r"plain \.spf filename"):
            service.write_status_page(name, page())
    outside = tmp_path.parent / "outside.spf"
    outside.write_bytes(synthetic_resource())
    with pytest.raises(ValueError):
        service.inspect_status_page(str(outside))
    # A caller can mutate nested models; generation must validate again before writing.
    invalid = page()
    invalid.items[0].row = 0
    with pytest.raises(ValueError):
        service.write_status_page("invalid.spf", invalid)
    assert not (service.output / "invalid.spf").exists()


def test_stdio_generation_inspection_and_download(tmp_path: Path) -> None:
    async def run() -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            names = {tool.name for tool in (await session.list_tools()).tools}
            assert {"generate_status_page", "inspect_status_page"} <= names
            brief = await session.call_tool("get_capabilities", {})
            assert brief.structuredContent is not None
            assert brief.structuredContent["status_page"]["generate_tool"] == "generate_status_page"
            args = {"output_name": "監視.spf", "page": page().model_dump()}
            result = await session.call_tool("generate_status_page", args)
            assert not result.isError, result.content
            metadata = result.structuredContent
            assert metadata is not None
            assert metadata["page"] == page().model_dump()
            link = next(item for item in result.content if isinstance(item, ResourceLink))
            assert link.name == "監視.spf"
            embedded = next(item for item in result.content if isinstance(item, EmbeddedResource))
            assert isinstance(embedded.resource, BlobResourceContents)
            assert base64.b64decode(embedded.resource.blob) == synthetic_resource()
            downloaded = await session.read_resource(AnyUrl(metadata["artifact"]["uri"]))
            assert isinstance(downloaded.contents[0], BlobResourceContents)
            assert base64.b64decode(downloaded.contents[0].blob) == synthetic_resource()
            inspected = await session.call_tool("inspect_status_page", {"path": metadata["path"]})
            assert not inspected.isError
            assert inspected.structuredContent is not None
            assert inspected.structuredContent["page"] == page().model_dump()

            pages = [page().model_dump(), PdwStatusPage(name="第二頁").model_dump()]
            multi = await session.call_tool(
                "generate_status_page", {"output_name": "multi.spf", "page": pages}
            )
            assert not multi.isError, multi.content
            assert multi.structuredContent is not None
            assert multi.structuredContent["page"] is None
            assert multi.structuredContent["pages"] == pages
            assert multi.structuredContent["page_count"] == 2
            inspected_multi = await session.call_tool(
                "inspect_status_page", {"path": multi.structuredContent["path"]}
            )
            assert not inspected_multi.isError
            assert inspected_multi.structuredContent is not None
            assert inspected_multi.structuredContent["pages"] == pages
            displays = inspected_multi.structuredContent["displays"]
            assert [display["record_trailer_hex"] for display in displays] == ["0000", "0000"]
            assert displays[0]["items"][1]["cached_text"] == "OFF"
            assert displays[1]["items"] == []

            invalid = await session.call_tool(
                "generate_status_page", {"output_name": "duplicate.spf", "page": [pages[0]] * 2}
            )
            assert invalid.isError
            assert not (tmp_path / "artifacts/duplicate.spf").exists()

            rejected = await session.call_tool("generate_status_page", args)
            assert rejected.isError
            rejected = await session.call_tool(
                "generate_status_page", {**args, "output_name": "../escape.spf"}
            )
            assert rejected.isError

    asyncio.run(asyncio.wait_for(run(), timeout=60))


def test_size_bound() -> None:
    with pytest.raises(ValueError, match="header"):
        parse_spf(HEADER + b"\0" * (16 * 1024 * 1024))
