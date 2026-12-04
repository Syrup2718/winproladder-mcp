"""Metadata edits retain invented populated instructions and unknown records exactly."""

import asyncio
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from test_pdw_inspection import populated_project

from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw_project import PdwStatusPage, Record, parse, rewrite_metadata
from winproladder_mcp.service import Service


def test_populated_metadata_edit_preserves_memory_and_unknown_records(tmp_path):
    raw = populated_project(True)
    source = parse(raw, inspection=True)
    unknown = Record(0x7777, b"private unknown bytes", b"\x12\x34")
    raw = raw[: -len(FOOTER)] + unknown.encode() + FOOTER
    changed = rewrite_metadata(
        raw,
        "新名稱",
        status_pages=[PdwStatusPage(name="監看")],
    )
    emitted = parse(changed, inspection=True)
    assert (emitted.plain, emitted.secondary) == (source.plain, source.secondary)
    assert unknown in emitted.records
    assert emitted.describe()["project_name"] == "新名稱"
    assert emitted.describe()["status_pages"][0]["name"] == "監看"
    assert rewrite_metadata(raw, source.describe()["project_name"]) == raw
    (tmp_path / "source.pdw").write_bytes(raw)
    service = Service(tmp_path)
    result = service.rewrite_pdw_metadata("new.pdw", "source.pdw")
    assert result["project"]["project_name"] == "new"
    assert result["project"]["program_bytes"] == source.describe()["program_bytes"]
    with pytest.raises(FileExistsError):
        service.rewrite_pdw_metadata("new.pdw", "source.pdw")
    assert (tmp_path / "source.pdw").read_bytes() == raw
    with pytest.raises(ValueError):
        rewrite_metadata(raw[:-1], "BAD")


def test_metadata_and_table_parameters_via_stdio(tmp_path):
    (tmp_path / "source.pdw").write_bytes(populated_project())

    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "winproladder_mcp.server", "--root", str(tmp_path), "--compact-responses"],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "rewrite_pdw_metadata",
                {
                    "output_name": "copy.pdw",
                    "source_path": "source.pdw",
                    "status_pages": [
                        {
                            "name": "WATCH",
                            "items": [
                                {
                                    "ref": "DD20",
                                    "column_raw": 3,
                                    "row": 7,
                                    "display_format": "float",
                                }
                            ],
                        }
                    ],
                    "tables": [],
                },
            )
            assert not result.isError, result.content
            data = result.structuredContent
            assert data["project"]["project_name"] == "copy"
            assert data["project"]["status_pages"][0]["items"][0]["display_code"] == 5
            assert data["project"]["tables"] == []
            failed = await session.call_tool(
                "rewrite_pdw_metadata",
                {
                    "output_name": "bad.pdw",
                    "source_path": "source.pdw",
                    "tables": [{"name": "BAD", "start_ref": "D4095", "values": [1, 2]}],
                },
            )
            assert failed.isError
            assert "general connection" in str(failed.content)
            assert not (tmp_path / "artifacts/bad.pdw").exists()

    asyncio.run(run())
