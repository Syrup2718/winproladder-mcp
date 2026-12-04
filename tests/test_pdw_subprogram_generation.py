"""Synthetic subprogram entries and relocation slots; no private projects."""

from pathlib import Path

import pytest
from test_pdw import synthetic_template

from winproladder_mcp.acceptance import AcceptanceCase
from winproladder_mcp.io_contract import IOContract
from winproladder_mcp.ir import (
    Coil,
    Ladder,
    Network,
    ProgramControl,
    SampleFlow,
    TableCall,
    WeeklySchedule,
    compile_network,
)
from winproladder_mcp.pdw_project import PdwSection, known_label_directory, parse
from winproladder_mcp.runtime import simulate_runtime
from winproladder_mcp.service import Service


def ladder(extra=False):
    main = [
        Network(action=TableCall(source="R50", destination="R100", length=14, target="WEEK")),
        Network(action=ProgramControl(type="program_end")),
    ]
    if extra:
        main.insert(0, Network(condition="X0", coils=[Coil(address=3)]))
    sub = [
        Network(action=SampleFlow(type="lbl", target="WEEK")),
        Network(
            action=WeeklySchedule(
                weekday="R20",
                clock="R21",
                starts=[f"R{i}" for i in range(100, 107)],
                ends=[f"R{i}" for i in range(107, 114)],
                result=Coil(device="M", address=44),
            )
        ),
        Network(action=ProgramControl(type="return")),
        Network(empty=True),
    ]
    return Ladder(profile="FBs-60MC-test16", networks=main + sub), len(main)


def generate(service, source, name, extra=False):
    ir, index = ladder(extra)
    result = service.generate_project_pdw(
        name,
        source,
        ir,
        IOContract(inputs=["X0"] if extra else [], outputs=["Y3"] if extra else []),
        [
            AcceptanceCase.model_validate(
                {
                    "name": "copy before call and return",
                    "initial": {
                        "R20": 0,
                        "R21": 1000,
                        **{f"R{i}": 800 for i in range(50, 57)},
                        **{f"R{i}": 1800 for i in range(57, 64)},
                    },
                    "scans": [{"expected": {"M44": True, "R100": 800, "R107": 1800}}],
                }
            )
        ],
        require_acceptance=True,
        sections=[
            PdwSection(network_index=0, name="MAIN"),
            PdwSection(network_index=index, name="SUB", subprogram=True),
        ],
    )
    project = parse(Path(result["path"]).read_bytes(), inspection=True)
    assert project.program == b"".join(compile_network(n) for n in ir.networks)
    target = result["network_offsets"][index]
    assert int.from_bytes(project.plain[0x10C:0x10E], "little") == target
    assert int.from_bytes(project.secondary[0x7FE:0x800], "little") == target
    assert known_label_directory(project)
    assert not project.inspection_warnings
    return result, project, target


def test_subprogram_relocation_updates_when_main_network_is_inserted(tmp_path):
    (tmp_path / "template.pdw").write_bytes(synthetic_template())
    service = Service(tmp_path)
    _, p, first = generate(service, "template.pdw", "first.pdw")
    b, q, second = generate(service, "artifacts/first.pdw", "second.pdw", True)
    assert second == first + 4
    assert p.program[:20] == q.program[4:24]
    assert [x["region"] for x in b["project"]["units"]] == ["main", "subprogram"]


def test_missing_subprogram_metadata_target_and_return_are_rejected(tmp_path):
    (tmp_path / "template.pdw").write_bytes(synthetic_template())
    service = Service(tmp_path)
    ir, index = ladder()
    with pytest.raises(ValueError, match="explicit subprogram"):
        service.generate_project_pdw(
            "bad.pdw", "template.pdw", ir, IOContract(inputs=[], outputs=[])
        )
    ir.networks[0].action.target = "MISSING"
    sections = [
        PdwSection(network_index=0, name="MAIN"),
        PdwSection(network_index=index, name="SUB", subprogram=True),
    ]
    with pytest.raises(ValueError, match="target"):
        service.generate_project_pdw(
            "bad.pdw", "template.pdw", ir, IOContract(inputs=[], outputs=[]), sections=sections
        )
    assert not (tmp_path / "artifacts/bad.pdw").exists()


def test_recursive_call_and_missing_return_fail_before_any_trace():
    ir, index = ladder()
    ir.networks.insert(
        index + 1,
        Network(action=TableCall(source="R50", destination="R100", length=14, target="WEEK")),
    )
    with pytest.raises(ValueError, match="recursive"):
        simulate_runtime(ir, [{}], {})
    ir, index = ladder()
    ir.networks[index + 2] = Network(empty=True)
    with pytest.raises(ValueError, match="Missing RETURN"):
        simulate_runtime(ir, [{}], {})
