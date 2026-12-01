import pytest

from winproladder_mcp.capabilities import (
    capability_summary,
    instruction_capabilities,
    instruction_families,
)
from winproladder_mcp.common_functions import CommonFunSpec, common_fun_ladder
from winproladder_mcp.control import ControlSpec, control_ladder
from winproladder_mcp.design import native_function_guide
from winproladder_mcp.generation_quality import writer_report
from winproladder_mcp.io_contract import IOContract
from winproladder_mcp.ir import Coil, Ladder, Network, validation
from winproladder_mcp.service import Service


def test_instruction_capabilities_are_queryable_without_full_document():
    summary = capability_summary()
    families = instruction_families()
    assert summary["instruction_family_count"] == len(families)
    assert summary["instruction_discovery"]["tool"] == "get_instruction_capabilities"
    assert "schema" not in summary and "design_guide" not in summary
    selected = instruction_capabilities(families[0]["family"])
    assert selected["family"] == families[0]["family"]
    with pytest.raises(ValueError, match="Unknown instruction family"):
        instruction_capabilities("missing")


def test_native_selection_routes_tasks_to_real_families_and_keeps_lcnv_native(tmp_path):
    guide = native_function_guide()
    families = {item["family"]: item for item in instruction_families()}
    for task in guide["tasks"]:
        assert task["task"] in families[task["family"]]["preferred_for"]
        assert instruction_capabilities(task["family"])["details"]
    assert families["LCNV"]["actions"] == "lcnv"
    ladder, _ = common_fun_ladder(CommonFunSpec.model_validate(guide["lcnv"]["example"]))
    service = Service(tmp_path)
    result = service.generate("native.ldr", ladder, io_contract=IOContract(inputs=[], outputs=[]))
    decoded = service.read(result["path"])["ladder"]
    assert [network["action"]["type"] for network in decoded["networks"]] == ["lcnv"]
    assert result["behavior_verification"]["level"] == "not_run"
    assert any(
        "No LCNV runtime simulation" in warning for warning in result["validation"]["warnings"]
    )
    with pytest.raises(ValueError, match="acceptance cases are required"):
        service.generate("required.ldr", ladder, require_acceptance=True)
    assert not (tmp_path / "artifacts/required.ldr").exists()


@pytest.mark.parametrize(
    "first,second,source,enable,expected",
    [
        ("sub", "mul", "R2", "X0", True),
        ("div", "add", "R2", "X0", True),
        ("sub", "mul", "R8", "X0", False),
        ("sub", "mul", "R2", "X1", False),
        ("mul", "div", "R2", "X0", False),
    ],
)
def test_scaling_hint_is_advisory_and_ignores_unrelated_arithmetic(
    first, second, source, enable, expected
):
    ladder = Ladder.model_validate(
        {
            "networks": [
                {
                    "action": {
                        "type": "arithmetic",
                        "operation": first,
                        "sa": "R0",
                        "sb": 2,
                        "destination": "R2",
                        "enable": "X0",
                    }
                },
                {
                    "action": {
                        "type": "arithmetic",
                        "operation": second,
                        "sa": source,
                        "sb": 3,
                        "destination": "R4",
                        "enable": enable,
                    }
                },
            ]
        }
    )
    before = ladder.model_dump()
    report = validation(ladder)
    assert report["valid"]
    assert any("Native FUN selection:" in warning for warning in report["warnings"]) == expected
    assert ladder.model_dump() == before


def test_generation_discloses_missing_acceptance_and_can_require_it(tmp_path):
    service = Service(tmp_path)
    ladder = Ladder(networks=[Network(condition="X0", coils=[Coil(address=0)])])
    contract = IOContract(inputs=["X0"], outputs=["Y0"])
    result = service.generate("candidate.ldr", ladder, io_contract=contract)
    assert result["behavior_verification"] == {
        "level": "not_run",
        "required": False,
        "passed": False,
        "source_checked": False,
        "emitted_checked": False,
        "warning": "No executable acceptance cases were supplied.",
    }
    with pytest.raises(ValueError, match="acceptance cases are required"):
        service.generate("denied.ldr", ladder, io_contract=contract, require_acceptance=True)
    assert not (tmp_path / "artifacts/denied.ldr").exists()


def test_strict_writer_policy_rejects_normal_duplicates_but_reports_set_reset(tmp_path):
    duplicate = Ladder(
        networks=[
            Network(condition="X0", coils=[Coil(address=0)]),
            Network(condition="X1", coils=[Coil(address=0)]),
        ]
    )
    with pytest.raises(ValueError, match="Strict single-writer policy failed"):
        writer_report(duplicate, strict=True)
    set_reset = Ladder(
        networks=[
            Network(condition="X0", coils=[Coil(address=0, mode="set")]),
            Network(condition="X1", coils=[Coil(address=0, mode="reset")]),
        ]
    )
    report = writer_report(set_reset, strict=True)
    assert report["valid"]
    assert "Y0" in report["multiple_writers"]
    assert not report["strict_violations"]


@pytest.mark.parametrize("kind", ["off_delay", "pulse"])
def test_stateful_control_recipes_use_distinct_entry_and_updated_status_bits(kind):
    ladder, _ = control_ladder(
        ControlSpec(kind=kind, requirement="single writer", signal="X0", output=0)
    )
    report = writer_report(ladder, strict=True)
    assert report["valid"]
    assert "M0" not in report["multiple_writers"]
    assert ladder.symbols["M3"] == "Control state at scan entry"
