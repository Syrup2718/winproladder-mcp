import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import ResourceLink


def test_compact_stdio_preserves_evidence_and_binary(tmp_path):
    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            for tool in ("get_capabilities", "get_design_guide"):
                brief = await session.call_tool(tool, {})
                full = await session.call_tool(tool, {"detail": True})
                assert not brief.isError and not full.isError
                assert len(brief.model_dump_json()) < len(full.model_dump_json()) / 2
                assert (
                    brief.structuredContent["architecture_policy"]
                    == full.structuredContent["architecture_policy"]
                )
                assert brief.structuredContent["response_mode"] == "compact"
                assert full.structuredContent["response_mode"] == "full"
                if tool == "get_design_guide":
                    selection = brief.structuredContent["native_function_selection"]
                    assert selection == full.structuredContent["native_function_selection"]
                    assert selection["lcnv"]["family"] == "LCNV"
                    assert "initialized" in selection["lcnv"]["required_setup"]
                    for schema in ("ladder", "common_fun", "pdw_status_page"):
                        focused = await session.call_tool(tool, {"schema": schema, "detail": True})
                        key = f"{schema}_schema"
                        assert not focused.isError
                        assert focused.structuredContent == {key: full.structuredContent[key]}
                    invalid = await session.call_tool(tool, {"schema": "unknown"})
                    assert invalid.isError
            discovery = await session.call_tool("get_instruction_capabilities", {})
            assert not discovery.isError
            assert discovery.structuredContent["native_function_selection"] == selection
            result = await session.call_tool(
                "generate_control_ldr",
                {
                    "output_name": "compact.ldr",
                    "spec": {
                        "kind": "start_stop",
                        "requirement": "start stop",
                        "signal": "X0",
                        "stop": "X1",
                        "output": 0,
                    },
                    "io_contract": {"inputs": ["X0", "X1"], "outputs": ["Y0"]},
                    "acceptance": [
                        {
                            "name": "start",
                            "scans": [{"inputs": {"X0": True}, "expected": {"Y0": True}}],
                        }
                    ],
                },
            )
            assert not result.isError
            brief = result.structuredContent
            full = json.loads((tmp_path / "artifacts/compact.ldr.design.json").read_text())
            for key in (
                "validation",
                "acceptance",
                "compiled_acceptance",
                "io_contract",
                "architecture",
                "artifact_validation",
                "timer_settings",
                "sha256",
            ):
                assert brief[key] == full[key]
            assert "design" not in brief and "network_notes" not in brief
            assert brief["timer_settings"] is None
            assert brief["assumed_profile"] == "FBs-20MC"
            assert brief["response_mode"] == "compact"
            assert "timer" not in full["design"]["resolved_spec"]
            assert "count" not in full["design"]["resolved_spec"]
            if full["design"].get("assumptions"):
                assert brief["design_assumptions"] == full["design"]["assumptions"]
            assert any(isinstance(c, ResourceLink) for c in result.content)
            assert len(result.content[0].text) < 1200
            download = await session.call_tool("get_ldr_artifact", {"output_name": "compact.ldr"})
            assert not download.isError
            assert download.structuredContent["sha256"] == brief["sha256"]

            arithmetic = await session.call_tool(
                "generate_ldr",
                {
                    "output_name": "arithmetic.ldr",
                    "ladder": {
                        "networks": [
                            {
                                "action": {
                                    "type": "arithmetic",
                                    "operation": "add",
                                    "sa": "R0",
                                    "sb": 5,
                                    "destination": "R1",
                                }
                            }
                        ]
                    },
                    "io_contract": {"inputs": [], "outputs": []},
                },
            )
            assert not arithmetic.isError
            arithmetic_summary = json.loads(arithmetic.content[0].text)
            arithmetic_metadata = arithmetic.structuredContent
            validation_warnings = arithmetic_metadata["validation"]["warnings"]
            assert len(validation_warnings) == 2
            assert arithmetic_summary["warnings"] == validation_warnings
            assert arithmetic_metadata["warnings"] == validation_warnings
            assert "WinProLadder import" in validation_warnings[0]
            assert "Arithmetic" in validation_warnings[1]

            duplicate = await session.call_tool(
                "generate_control_ldr",
                {
                    "output_name": "compact.ldr",
                    "spec": {
                        "kind": "start_stop",
                        "requirement": "start stop",
                        "signal": "X0",
                        "stop": "X1",
                        "output": 0,
                    },
                    "io_contract": {"inputs": ["X0", "X1"], "outputs": ["Y0"]},
                },
            )
            assert duplicate.isError
            assert duplicate.structuredContent["error"] == {
                "code": "ARTIFACT_ALREADY_EXISTS",
                "message": "Will not overwrite existing artifact compact.ldr",
                "suggested_name": "compact-2.ldr",
                "written": False,
            }

            io_error = await session.call_tool(
                "generate_control_ldr",
                {
                    "output_name": "bad-io.ldr",
                    "spec": {
                        "kind": "start_stop",
                        "requirement": "start stop",
                        "signal": "X0",
                        "stop": "X1",
                        "output": 0,
                    },
                    "io_contract": {"inputs": ["X0"], "outputs": ["Y0"]},
                },
            )
            assert io_error.isError
            assert io_error.structuredContent["error"]["code"] == "IO_CONTRACT_VIOLATION"
            assert io_error.structuredContent["error"]["written"] is False
            assert not (tmp_path / "artifacts/bad-io.ldr").exists()

    asyncio.run(run())
