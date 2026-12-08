"""Template-free PDW creation; no vendor files, private masks or GUI dependency."""

import asyncio
import base64
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import EmbeddedResource
from test_pdw_project import acceptance, cycle_ladder
from test_pdw_subprogram_generation import ladder as subprogram_ladder

from winproladder_mcp.component_comments import ComponentComment
from winproladder_mcp.io_contract import IOContract
from winproladder_mcp.ir import Coil, Ladder, Network
from winproladder_mcp.pdw_project import (
    DIRECT_PROFILES,
    PdwSection,
    PdwStatusPage,
    known_label_directory,
    new_project,
    parse,
)
from winproladder_mcp.service import Service


@pytest.mark.parametrize("profile,model", DIRECT_PROFILES.items())
def test_native_reader_decodes_fresh_seed_without_parser_mask_recovery(monkeypatch, profile, model):
    seed = bytes(range(256))
    monkeypatch.setattr("winproladder_mcp.pdw_project.secrets.token_bytes", lambda n: seed)
    raw = new_project(profile)
    # Independent native-reader algorithm: seed follows the two stored memory blocks.
    identity_end = 0x104 + int.from_bytes(raw[0x102:0x104], "little") + 2
    start = identity_end + 4
    second = start + 0xA000 + 4
    stored = raw[start : start + 0xA000] + raw[second : second + 0x6000]
    assert raw[second + 0x6000 : second + 0x6100] == seed
    decoded = bytes(value ^ seed[i % 256] ^ b"FATEK"[i % 5] for i, value in enumerate(stored))
    assert decoded[:8] == b"FBS40003"
    assert decoded[0x200 : 0x10000 - 2] == b"\xff" * (0x10000 - 2 - 0x200)
    assert decoded[-2:] == b"\0\xff"
    assert int.from_bytes(decoded[0x1E0:0x1E2], "little") == 3000
    project = parse(raw)
    assert project.plain + project.secondary[:0x6000] == decoded
    assert project.model == model
    assert project.program == b""
    assert all(not any(r.payload) for r in project.records if r.tag in {0x1050, 0x1040, 0x1042})


@pytest.mark.parametrize("profile", DIRECT_PROFILES)
def test_direct_project_uses_full_validation_and_embedded_metadata(tmp_path, profile):
    ladder = cycle_ladder().model_copy(update={"profile": profile})
    ladder.networks[0].comment = "直接生成"
    service = Service(tmp_path)
    result = service.generate_project_pdw(
        "direct.pdw",
        None,
        ladder,
        IOContract(inputs=["X0"], outputs=["Y0", "Y1", "Y2"]),
        acceptance(),
        require_acceptance=True,
        comments=[ComponentComment(ref="R20", comment="數值", description="直接建立")],
        status_pages=[
            PdwStatusPage.model_validate(
                {
                    "name": "監看",
                    "items": [{"ref": "R20", "column_raw": 3, "row": 1}],
                }
            )
        ],
    )
    assert result["project_source"] == "direct"
    assert result["experimental"] is False
    assert result["acceptance"]["passed"] and result["compiled_acceptance"]["passed"]
    saved = parse(Path(result["path"]).read_bytes())
    info = saved.describe()
    assert info["project_name"] == "direct"
    assert info["network_comments"][0]["comment"] == "直接生成"
    assert info["component_comments"][0]["comment"] == "數值"
    assert info["status_pages"][0]["name"] == "監看"
    assert info["modules"] == []
    with pytest.raises(FileExistsError):
        service.generate_project_pdw(
            "direct.pdw", None, ladder, IOContract(inputs=["X0"], outputs=["Y0", "Y1", "Y2"])
        )


@pytest.mark.parametrize("failure", ["profile", "io", "policy", "writers", "acceptance", "modules"])
def test_direct_failures_never_write(tmp_path, failure):
    ladder = Ladder(
        profile="FBs-40MC-test27", networks=[Network(condition="X0", coils=[Coil(address=0)])]
    )
    contract = IOContract(inputs=["X0"], outputs=["Y0"])
    if failure == "profile":
        ladder.profile = "FBs-24MA"
    elif failure == "io":
        contract = IOContract(inputs=[], outputs=[])
    elif failure == "policy":
        (tmp_path / ".winproladder-policy.json").write_text('{"forbid_m_to_m": true}')
        ladder = Ladder(
            profile="FBs-40MC-test27",
            networks=[Network(condition="M0", coils=[Coil(device="M", address=1)])],
        )
    elif failure == "writers":
        ladder.networks *= 2
    with pytest.raises(ValueError):
        Service(tmp_path).generate_project_pdw(
            "rejected.pdw",
            None,
            ladder,
            contract,
            require_acceptance=failure == "acceptance",
            module_order=["UNSUPPLIED"] if failure == "modules" else None,
        )
    assert not (tmp_path / "artifacts" / "rejected.pdw").exists()


def test_direct_subprogram_label_relocation(tmp_path):
    ladder, index = subprogram_ladder()
    ladder.profile = "FBs-40MC-test27"
    result = Service(tmp_path).generate_project_pdw(
        "subprogram.pdw",
        None,
        ladder,
        IOContract(inputs=[], outputs=[]),
        sections=[
            PdwSection(network_index=0, name="MAIN"),
            PdwSection(network_index=index, name="SUB", subprogram=True),
        ],
    )
    project = parse(Path(result["path"]).read_bytes(), inspection=True)
    assert known_label_directory(project)
    target = result["network_offsets"][index]
    assert int.from_bytes(project.secondary[0x7FE:0x800], "little") == target


def test_direct_stdio_schema_and_delivery(tmp_path):
    async def run():
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)]
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            schema = next(t.inputSchema for t in tools.tools if t.name == "generate_project_pdw")
            assert "template_path" not in schema["required"]
            result = await session.call_tool(
                "generate_project_pdw",
                {
                    "output_name": "direct.pdw",
                    "ladder": {"profile": "FBs-40MC-test27", "networks": [{"empty": True}]},
                    "io_contract": {"inputs": [], "outputs": []},
                },
            )
            assert not result.isError, result.content
            assert result.structuredContent["project_source"] == "direct"
            embedded = next(c for c in result.content if isinstance(c, EmbeddedResource))
            raw = base64.b64decode(embedded.resource.blob)
            assert parse(raw).program == b"\x5f\xeb"
            assert raw == (tmp_path / "artifacts/direct.pdw").read_bytes()

    asyncio.run(run())
