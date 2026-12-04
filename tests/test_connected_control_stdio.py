"""Real MCP clients exercise new populated subprograms and metadata normalization."""

import asyncio
import base64
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import EmbeddedResource
from test_modbus_tables import command, fixture
from test_pdw_name_padding import padded_names
from test_pdw_subprogram_generation import ladder

from winproladder_mcp.pdw_project import Record, parse


def artifact(result):
    assert not result.isError, result.content
    resource = next(c.resource for c in result.content if isinstance(c, EmbeddedResource))
    return base64.b64decode(resource.blob)


def test_stdio_subprogram_generation_inspection_and_modbus_table_edit(tmp_path):
    original = parse(padded_names(11, 9), inspection=True)
    source = original.raw[:-6] + Record(*fixture()).encode() + original.raw[-6:]
    (tmp_path / "source.pdw").write_bytes(source)
    (tmp_path / ".winproladder-policy.json").write_text(
        '{"forbid_m_to_m":true,"allow_function_m_to_m":true}', encoding="utf-8"
    )

    async def run():
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)]
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            changed = command() | {"station": 5, "master_ref": "R70"}
            result = await session.call_tool(
                "rewrite_pdw_metadata",
                {
                    "output_name": "normalized.pdw",
                    "source_path": "source.pdw",
                    "normalize_component_names": True,
                    "tables": [{"template_name": "BUS", "commands": [changed]}],
                },
            )
            normalized = parse(artifact(result), inspection=True)
            assert normalized.program == original.program
            assert not normalized.inspection_warnings
            assert normalized.describe()["tables"][0]["buffers"][0]["commands"] == [changed]
            ir, index = ladder()
            result = await session.call_tool(
                "generate_project_pdw",
                {
                    "output_name": "subprogram.pdw",
                    "template_path": "artifacts/normalized.pdw",
                    "ladder": ir.model_dump(),
                    "io_contract": {"inputs": [], "outputs": []},
                    "sections": [
                        {"network_index": 0, "name": "MAIN"},
                        {"network_index": index, "name": "SUB", "subprogram": True},
                    ],
                    "acceptance": [
                        {
                            "name": "bounded subroutine execution",
                            "initial": {
                                "R20": 0,
                                "R21": 1000,
                                **{f"R{i}": 800 for i in range(50, 57)},
                                **{f"R{i}": 1800 for i in range(57, 64)},
                            },
                            "scans": [{"expected": {"M44": True, "R100": 800}}],
                        }
                    ],
                    "require_acceptance": True,
                },
            )
            generated = parse(artifact(result), inspection=True)
            assert generated.describe()["units"][-1]["region"] == "subprogram"
            inspected = await session.call_tool("inspect_pdw", {"path": "artifacts/subprogram.pdw"})
            assert not inspected.isError, inspected.content
            assert inspected.structuredContent["instruction_report"]["fully_decoded"]
            assert inspected.structuredContent["instruction_report"]["architecture"]["valid"]
            assert inspected.structuredContent["instruction_report"]["label_directory"]["verified"]

    asyncio.run(run())
    assert (tmp_path / "source.pdw").read_bytes() == source
