"""Synthetic identity records and variable-length project-name regressions."""

import pytest
from test_pdw import synthetic_template

from winproladder_mcp.io_contract import IOContract
from winproladder_mcp.ir import Coil, Ladder, Network
from winproladder_mcp.pdw import PdwRung
from winproladder_mcp.pdw_project import parse, project_identity, rename_project
from winproladder_mcp.service import Service


@pytest.mark.parametrize("name", ["A", "long_project_title", "\u4e2d\u6587\u5c08\u6848"])
def test_rename_preserves_every_nonidentity_byte(name):
    raw = synthetic_template()
    original = parse(raw)
    result = rename_project(raw, name)
    emitted = parse(result)
    assert emitted.describe()["project_name"] == name
    assert emitted.plain == original.plain
    assert emitted.secondary == original.secondary
    assert emitted.records == original.records
    assert result[emitted.memory_start - 4 :] == raw[original.memory_start - 4 :]
    assert result[:256] == raw[:256]
    assert rename_project(result, "Project0") == raw
    assert emitted.describe()["records"][0]["offset"] == emitted.tail_start


@pytest.mark.parametrize("name", ["", "x" * 101, "bad\nname", "\U0001f600"])
def test_invalid_names_fail(name):
    with pytest.raises(ValueError):
        rename_project(synthetic_template(), name)


def test_identity_checksum_and_model_fail_closed():
    raw = bytearray(synthetic_template())
    raw[0x10C] ^= 1
    with pytest.raises(ValueError, match="checksum"):
        parse(bytes(raw))
    raw = bytearray(synthetic_template())
    raw[160] ^= 1
    with pytest.raises(ValueError, match="model"):
        project_identity(bytes(raw))


def test_service_default_and_explicit_project_names(tmp_path):
    (tmp_path / "template.pdw").write_bytes(synthetic_template())
    service = Service(tmp_path)
    contract = IOContract(inputs=["X0"], outputs=["Y0"])
    ladder = Ladder(
        profile="FBs-60MC-test16", networks=[Network(condition="X0", coils=[Coil(address=0)])]
    )
    result = service.generate_project_pdw("filename_title.pdw", "template.pdw", ladder, contract)
    assert result["project"]["project_name"] == "filename_title"
    result = service.generate_project_pdw(
        "another.pdw", "template.pdw", ladder, contract, project_name="\u6307\u5b9a\u540d\u7a31"
    )
    assert result["project"]["project_name"] == "\u6307\u5b9a\u540d\u7a31"
    legacy = service.generate_pdw(
        "simple.pdw", "template.pdw", [PdwRung(input="X0", output="Y0")], contract
    )
    assert legacy["project_name"] == "simple"
    assert service.inspect_pdw("artifacts/simple.pdw")["rungs"] is not None
    (tmp_path / "renamed.pdw").write_bytes(
        rename_project(synthetic_template(), "long_template_title")
    )
    legacy = service.generate_pdw(
        "explicit.pdw",
        "renamed.pdw",
        [PdwRung(input="X0", output="Y0")],
        contract,
        project_name="CUSTOM",
    )
    assert legacy["project_name"] == "CUSTOM"
