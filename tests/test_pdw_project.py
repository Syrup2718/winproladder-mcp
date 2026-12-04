"""Synthetic PDW project regressions; no machine-specific or private sample access."""

import asyncio
import base64
import hashlib
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import EmbeddedResource
from test_pdw import synthetic_template

from winproladder_mcp.acceptance import AcceptanceCase
from winproladder_mcp.component_comments import ComponentComment
from winproladder_mcp.io_contract import IOContract
from winproladder_mcp.ir import Coil, Ladder, Network, Timer, decode_network
from winproladder_mcp.pdw_project import PdwSection, build, parse
from winproladder_mcp.pdw_project import Record as PdwRecord
from winproladder_mcp.service import Service


def cycle_ladder():
    return Ladder(
        profile="FBs-60MC-test16",
        networks=[
            Network(
                condition="X0 AND ((NOT Y1 AND NOT Y2 AND NOT T0) OR T2)", coils=[Coil(address=0)]
            ),
            Network(condition="X0 AND (Y1 OR T0) AND NOT T1", coils=[Coil(address=1)]),
            Network(condition="X0 AND (Y2 OR T1) AND NOT T2", coils=[Coil(address=2)]),
            *(Network(block=Timer(address=i, preset=10, enable=f"X0 AND Y{i}")) for i in range(3)),
        ],
    )


@pytest.mark.parametrize("opaque_header", [False, True])
def test_opaque_initial_memory_only_recompiled_in_identical_context(tmp_path, opaque_header):
    from winproladder_mcp.pdw_project import word_sum, xor

    original = parse(synthetic_template())
    raw = bytearray(original.raw)
    secondary = bytearray(original.secondary)
    secondary[12:14] = b"\x12\x34"
    plain = bytearray(original.plain)
    if opaque_header:
        plain[0x114:0x116] = b"\xfe\xa7"
        plain[0xC8:0xCA] = ((word_sum(plain[0x100:0x200]) - 24) & 65535).to_bytes(2, "little")
        raw[original.memory_start : original.memory_start + len(plain)] = xor(
            bytes(plain), original.mask
        )
    start = original.memory_start + len(original.plain) + 4
    raw[start : start + len(secondary)] = xor(bytes(secondary), original.secondary_mask)
    template = bytes(raw)
    with pytest.raises(ValueError, match="secondary data"):
        parse(template)
    payload = original.program
    result, _ = build(template, [payload], [PdwSection(network_index=0, name="RENAMED")], [""], [])
    emitted = parse(result, inspection=True)
    assert emitted.plain == bytes(plain)
    assert emitted.secondary == bytes(secondary)
    for changed in (bytes.fromhex("4001c100"), payload * 2):
        with pytest.raises(ValueError, match="byte-identical"):
            build(template, [changed], [PdwSection(network_index=0, name="MAIN")], [""], [])
    with pytest.raises(ValueError, match="component records"):
        build(
            template,
            [payload],
            [PdwSection(network_index=0, name="MAIN")],
            [""],
            [ComponentComment(ref="M33", comment="FLAG")],
        )
    (tmp_path / "source.pdw").write_bytes(template)
    result = Service(tmp_path).generate_project_pdw(
        "regenerated.pdw",
        "source.pdw",
        Ladder(
            profile="FBs-60MC-test16", networks=[Network(condition="X0", coils=[Coil(address=0)])]
        ),
        IOContract(inputs=["X0"], outputs=["Y0"]),
    )
    from pathlib import Path

    saved = parse(Path(result["path"]).read_bytes(), inspection=True)
    assert saved.secondary == bytes(secondary)
    assert saved.plain == bytes(plain)


def acceptance():
    scans = []
    for enabled, count in [(False, 3), (True, 60), (False, 4), (True, 60)]:
        for t in range(count):
            scans.append(
                {
                    "inputs": {"X0": enabled},
                    "expected": {f"Y{i}": enabled and i == (t // 10) % 3 for i in range(3)},
                }
            )
    return [AcceptanceCase.model_validate({"name": "cycle restart", "scan_ms": 10, "scans": scans})]


def test_variable_program_sections_unicode_and_comments(tmp_path):
    template = synthetic_template()
    (tmp_path / "template.pdw").write_bytes(template)
    ladder = cycle_ladder()
    ladder.networks[0].comment = "中文網路\r\n第二行"
    result = Service(tmp_path).generate_project_pdw(
        "cycle.pdw",
        "template.pdw",
        ladder,
        IOContract(inputs=["X0"], outputs=["Y0", "Y1", "Y2"]),
        acceptance(),
        sections=[
            PdwSection(network_index=0, name="AREA", comment="NOTE", embed_comment=True),
            PdwSection(network_index=3, name="計時區", comment="計時設定\r\n測試"),
        ],
        comments=[
            ComponentComment(ref=f"Y{i}", comment=t, description="中文說明")
            for i, t in enumerate(["RED", "YELLOW", "GREEN"])
        ],
        require_acceptance=True,
    )
    assert result["compiled_acceptance"]["passed"]
    description = Service(tmp_path).inspect_pdw("artifacts/cycle.pdw")
    assert [u["name"] for u in description["units"]] == ["AREA", "計時區", "SUB00001"]
    assert description["network_comments"][0]["comment"] == ladder.networks[0].comment
    assert description["component_comments"][2]["description"] == "中文說明"
    assert description["integrity"]["header_checksum"]
    assert {r["tag"] for r in description["records"] if r["checksum_status"] == "verified"} == {
        "0x1001",
        "0x1002",
        "0x1003",
    }
    assert description["rungs"] is None
    from pathlib import Path

    emitted = parse(Path(result["path"]).read_bytes())
    assert emitted.program.startswith(b"\xf0\x7f\x07\x2dSECT:AREA:NOTE")
    for offset in result["network_offsets"]:
        assert offset in range(0x200, 0x200 + len(emitted.program))
    with pytest.raises(FileExistsError):
        Service(tmp_path).generate_project_pdw(
            "cycle.pdw",
            "template.pdw",
            ladder,
            IOContract(inputs=["X0"], outputs=["Y0", "Y1", "Y2"]),
        )


@pytest.mark.parametrize("offset", [0x1023A, 0x1022C, 0x122 + 0x120, 0x122 + 0xCA, 0x122 + 0x203])
def test_reject_integrity_mutations_previously_accepted(offset):
    raw = bytearray(synthetic_template())
    raw[offset] ^= 1
    with pytest.raises(ValueError):
        parse(bytes(raw))


def test_metadata_limits_and_duplicates():
    template = synthetic_template()
    payload = bytes.fromhex("4000c100")
    for sections in [
        [],
        [PdwSection(network_index=1, name="A")],
        [PdwSection(network_index=0, name="A"), PdwSection(network_index=0, name="B")],
        [PdwSection(network_index=0, name="A", embed_comment=True)],
    ]:
        with pytest.raises(ValueError):
            build(template, [payload], sections, [""], [])
    with pytest.raises(ValueError, match="Duplicate"):
        build(
            template,
            [payload],
            [PdwSection(network_index=0, name="A")],
            [""],
            [ComponentComment(ref="Y0", comment="A"), ComponentComment(ref="Y0", comment="B")],
        )
    with pytest.raises(ValueError, match="CP950"):
        build(template, [payload], [PdwSection(network_index=0, name="😀")], [""], [])
    with pytest.raises(ValueError, match="extent"):
        build(template, [payload] * 1100, [PdwSection(network_index=0, name="A")], [""] * 1100, [])


def test_name_memory_disagreement_rejected():
    raw, _ = build(
        synthetic_template(),
        [bytes.fromhex("4000c100")],
        [PdwSection(network_index=0, name="A")],
        [""],
        [ComponentComment(ref="Y0", comment="RED")],
    )
    changed = bytearray(raw)
    changed[0xA126 + 0x5FFB] ^= 1
    with pytest.raises(ValueError, match="disagree"):
        parse(bytes(changed))
    with pytest.raises(ValueError, match="disagree"):
        parse(bytes(changed), inspection=True)


def test_opaque_instruction_inspection_not_semantic_success():
    raw, _ = build(
        synthetic_template(),
        [bytes.fromhex("f67f0000deadbeef")],
        [PdwSection(network_index=0, name="A")],
        [""],
        [],
    )
    project = parse(raw)
    assert project.describe()["func199_candidate_addresses"] == []
    assert decode_network(project.program) is None


def test_record_inventory_preserves_unknown_records_and_file_offsets(tmp_path):
    from winproladder_mcp.ldr import FOOTER
    from winproladder_mcp.pdw_project import TAIL_START

    original = parse(synthetic_template())
    unknown = PdwRecord(0x1234, b"opaque\x00\xff", b"\x12\x34")
    records = (*original.records, unknown, unknown)
    raw = original.raw[:TAIL_START] + b"".join(r.encode() for r in records) + FOOTER
    (tmp_path / "inventory.pdw").write_bytes(raw)
    description = Service(tmp_path).inspect_pdw("inventory.pdw")
    inventory = description["records"]
    assert len(inventory) == len(records)
    offset = TAIL_START
    for index, (entry, record) in enumerate(zip(inventory, records, strict=True)):
        assert entry == {
            "index": index,
            "tag": f"0x{record.tag:04X}",
            "offset": offset,
            "payload_bytes": len(record.payload),
            "record_bytes": len(record.encode()),
            "checksum_hex": record.checksum.hex(),
            "checksum_status": "verified" if record.tag == 0x1001 else "not_verified",
            "payload_sha256": hashlib.sha256(record.payload).hexdigest(),
        }
        assert raw[offset : offset + entry["record_bytes"]] == record.encode()
        offset += entry["record_bytes"]
    assert raw[offset:] == FOOTER
    assert parse(raw).records == records
    assert (tmp_path / "inventory.pdw").read_bytes() == raw
    with pytest.raises(ValueError, match="unknown record"):
        build(raw, [bytes.fromhex("4000c100")], [PdwSection(network_index=0, name="A")], [""], [])


def test_source_checks_and_no_output_on_failure(tmp_path):
    (tmp_path / "template.pdw").write_bytes(synthetic_template())
    service = Service(tmp_path)
    ladder = cycle_ladder()
    contract = IOContract(inputs=["X0"], outputs=["Y0", "Y1", "Y2"])
    with pytest.raises(ValueError, match="Undeclared"):
        service.generate_project_pdw(
            "bad.pdw", "template.pdw", ladder, IOContract(inputs=[], outputs=[])
        )
    with pytest.raises(ValueError, match="acceptance"):
        service.generate_project_pdw(
            "bad.pdw", "template.pdw", ladder, contract, require_acceptance=True
        )
    ladder.networks[1].coils = [Coil(address=0)]
    with pytest.raises(ValueError):
        service.generate_project_pdw("bad.pdw", "template.pdw", ladder, contract)
    assert not (tmp_path / "artifacts/bad.pdw").exists()


def test_project_tool_stdio(tmp_path):
    (tmp_path / "template.pdw").write_bytes(synthetic_template())

    async def run():
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)]
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "generate_project_pdw",
                {
                    "output_name": "project.pdw",
                    "template_path": "template.pdw",
                    "ladder": cycle_ladder().model_dump(),
                    "io_contract": {"inputs": ["X0"], "outputs": ["Y0", "Y1", "Y2"]},
                    "acceptance": [a.model_dump() for a in acceptance()],
                    "require_acceptance": True,
                    "status_pages": [
                        {
                            "name": "SYNTHETIC_WATCH",
                            "items": [{"ref": "D19", "column_raw": 3, "row": 2}],
                        }
                    ],
                    "comments": [{"ref": "Y0", "comment": "紅燈"}],
                    "sections": [{"network_index": 0, "name": "測試區", "comment": "測試\r\n說明"}],
                },
            )
            assert not result.isError, result.content
            embedded = next(c for c in result.content if isinstance(c, EmbeddedResource))
            raw = base64.b64decode(embedded.resource.blob)
            assert parse(raw).describe()["status_pages"][0]["name"] == "SYNTHETIC_WATCH"
            assert parse(raw).describe()["component_comments"][0]["comment"] == "紅燈"

    asyncio.run(run())


def test_annotation_groups_and_old_data_are_not_carried_to_new_program(tmp_path):
    (tmp_path / "template.pdw").write_bytes(synthetic_template())
    service = Service(tmp_path)
    source = Ladder(
        profile="FBs-60MC-test16",
        networks=[Network(empty=True, comment="FIRST"), Network(empty=True, comment="SECOND")],
    )
    result = service.generate_project_pdw(
        "annotated.pdw",
        "template.pdw",
        source,
        IOContract(inputs=[], outputs=[]),
        sections=[
            PdwSection(network_index=0, name="AREA_A", comment="AREA_NOTE"),
            PdwSection(network_index=1, name="AREA_B"),
        ],
        comments=[ComponentComment(ref="R17", comment="WORD")],
    )
    description = result["project"]
    assert [n["unit_name"] for n in description["network_comments"]] == ["AREA_A", "AREA_B"]
    assert [n["byte_offset_in_unit"] for n in description["network_comments"]] == [0, 0]
    assert description["annotation_counts"]["unit_comments"] == 1
    assert description["annotation_counts"]["component_comments"] == 1
    fresh = Ladder(profile="FBs-60MC-test16", networks=[Network(empty=True)])
    result = service.generate_project_pdw(
        "fresh.pdw", "artifacts/annotated.pdw", fresh, IOContract(inputs=[], outputs=[])
    )
    description = result["project"]
    assert description["network_comments"] == []
    assert description["component_comments"] == []
    assert description["units"][0]["name"] == "MAIN"
    assert all(u["comment"] == "" for u in description["units"])
    assert description["annotation_counts"]["network_comments"] == 0


def test_native_schedule_tool_stdio(tmp_path):
    from winproladder_mcp.ir import ComparisonSelect, WeeklyWindow, compile_network

    (tmp_path / "template.pdw").write_bytes(synthetic_template())
    (tmp_path / ".winproladder-policy.json").write_text(
        '{"forbid_m_to_m":true,"allow_function_m_to_m":true}', encoding="utf-8"
    )
    ladder = Ladder(
        profile="FBs-60MC-test16",
        networks=[
            Network(
                action=ComparisonSelect(
                    selector="D33",
                    forced_value=5,
                    gated_value=2,
                    gate="M74",
                    result=Coil(device="M", address=75),
                )
            ),
            Network(
                action=WeeklyWindow(
                    weekday="R24",
                    day_gates=[f"M{i}" for i in range(80, 87)],
                    clock="R26",
                    start="D40",
                    end="D41",
                    result=Coil(device="M", address=90),
                )
            ),
            Network(
                block=Timer(
                    address=220,
                    time_base="1s",
                    preset=0,
                    enable=" OR ".join(f"(M90 AND X{i})" for i in range(5)),
                ),
                branch_encoding="parallel_pairs",
                coils=[Coil(address=4)],
            ),
        ],
    )
    case = AcceptanceCase.model_validate(
        {
            "name": "native schedule integration",
            "initial": {
                "D33": 2,
                "M74": True,
                "R24": 0,
                "M80": True,
                "R26": 450,
                "D40": 300,
                "D41": 500,
            },
            "scan_ms": 10,
            "scans": [
                {"inputs": {"X0": True}, "expected": {"M75": True, "M90": True, "Y4": True}},
                {"expected": {"Y4": False}},
            ],
        }
    )

    async def run():
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "winproladder_mcp.server", "--root", str(tmp_path)]
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "generate_project_pdw",
                {
                    "output_name": "schedule.pdw",
                    "template_path": "template.pdw",
                    "ladder": ladder.model_dump(),
                    "io_contract": {"inputs": [f"X{i}" for i in range(5)], "outputs": ["Y4"]},
                    "acceptance": [case.model_dump()],
                    "require_acceptance": True,
                },
            )
            assert not result.isError, result.content
            embedded = next(c for c in result.content if isinstance(c, EmbeddedResource))
            emitted = parse(base64.b64decode(embedded.resource.blob))
            assert emitted.program == b"".join(compile_network(n) for n in ladder.networks)
            assert emitted.describe()["project_name"] == "schedule"

    asyncio.run(run())
