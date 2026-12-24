"""Inspection distinguishes lossless typed decoding from workspace-policy approval."""

import hashlib

import pytest
from test_pdw import synthetic_template

from winproladder_mcp import pdw_analysis
from winproladder_mcp.architecture import ArchitecturePolicy
from winproladder_mcp.ir import Coil, ModbusMaster, Network, compile_network
from winproladder_mcp.pdw_analysis import inspect_instructions
from winproladder_mcp.pdw_project import PdwSection, build, parse


def test_full_decode_reports_existing_forbidden_relay_without_approving_generation():
    network = Network(condition="M60", coils=[Coil(device="M", address=61)])
    data, _ = build(
        synthetic_template(),
        [compile_network(network)],
        [PdwSection(network_index=0, name="MAIN")],
        [""],
        [],
    )
    project = parse(data)
    result = inspect_instructions(
        project, ArchitecturePolicy(forbid_m_to_m=True, allow_function_m_to_m=True)
    )
    assert result["fully_decoded"]
    assert result["decoded_bytes"] == len(project.program) == 4
    assert result["decoded_networks"] == 1
    assert not result["architecture"]["valid"]
    assert result["architecture"]["m_to_m_networks"] == [
        {"network": 0, "reads": ["M60"], "writes": ["M61"], "address": 512}
    ]


def test_unknown_instructions_retain_explicit_ranges_and_no_func199_false_positive():
    data, _ = build(
        synthetic_template(),
        [bytes.fromhex("f67f0000deadbeef")],
        [PdwSection(network_index=0, name="MAIN")],
        [""],
        [],
    )
    project = parse(data)
    result = inspect_instructions(project, ArchitecturePolicy())
    assert not result["fully_decoded"]
    assert result["unknown_ranges"][0]["address"] == 512
    assert result["unknown_ranges"][0]["bytes"] == 8
    assert project.describe()["func199_candidate_addresses"] == []


@pytest.mark.parametrize("recover_from_recursion", [False, True])
@pytest.mark.parametrize("unknown_suffix", [b"", bytes.fromhex("f67f0000deadbeef")])
def test_partial_decode_reports_only_actual_unknown_bytes(
    monkeypatch: pytest.MonkeyPatch, recover_from_recursion: bool, unknown_suffix: bytes
) -> None:
    known = compile_network(Network(condition="X0", coils=[Coil(address=0)]))
    data, _ = build(
        synthetic_template(),
        [known + unknown_suffix],
        [PdwSection(network_index=0, name="MAIN")],
        [""],
        [],
    )
    original = parse(data)
    if recover_from_recursion:
        decode = pdw_analysis.decode_network
        first = True

        def exhaust_stack_once(raw: bytes) -> Network | None:
            nonlocal first
            if first:
                first = False
                raise RecursionError("Simulated instruction segmentation stack exhaustion")
            return decode(raw)

        monkeypatch.setattr(pdw_analysis, "decode_network", exhaust_stack_once)
    result = inspect_instructions(original, ArchitecturePolicy())
    assert original.raw == data
    assert result["decoded_networks"] == 1
    assert result["decoded_bytes"] == len(known)
    assert result["fully_decoded"] == (not unknown_suffix)
    assert result["sections"][0]["fully_decoded"] == (not unknown_suffix)
    assert result["unknown_ranges"] == (
        [
            {
                "address": 512 + len(known),
                "bytes": len(unknown_suffix),
                "sha256": hashlib.sha256(unknown_suffix).hexdigest(),
                "unit": "MAIN",
            }
        ]
        if unknown_suffix
        else []
    )


@pytest.mark.parametrize(
    ("comments", "conflicts"),
    [
        (["PORT1", "PORT2"], []),
        (["PORT1", ""], []),
        (["port 2", "PORT1"], [(2, 1), (1, 2)]),
        (["", "PORT1"], [(1, 2)]),
    ],
)
def test_modbus_comments_belong_to_their_own_instruction(comments, conflicts):
    networks = [
        Network(action=ModbusMaster(port=port, source="R500", work="R520")) for port in (1, 2)
    ]
    data, _ = build(
        synthetic_template(),
        [compile_network(network) for network in networks],
        [PdwSection(network_index=0, name="MAIN")],
        comments,
        [],
    )
    result = inspect_instructions(parse(data), ArchitecturePolicy())
    assert result["fully_decoded"]
    assert [
        (note["comment_port"], note["instruction_port"])
        for note in result["annotation_diagnostics"]
    ] == conflicts


@pytest.mark.parametrize(
    ("unit_name", "comment", "conflict"),
    [("進水", "出水動作", True), ("閥", "濕度控制", True), ("溫度", "溫度及濕度", False)],
)
def test_conflicting_unit_annotation_is_advisory(unit_name, comment, conflict):
    data, _ = build(
        synthetic_template(),
        [compile_network(Network(empty=True))],
        [PdwSection(network_index=0, name=unit_name)],
        [comment],
        [],
    )
    result = inspect_instructions(parse(data), ArchitecturePolicy())
    assert result["fully_decoded"]
    assert result["architecture"]["valid"]
    assert bool(result["annotation_diagnostics"]) == conflict
    if conflict:
        assert result["annotation_diagnostics"][0]["issue"] == "annotation_conflict"
        assert result["annotation_diagnostics"][0]["network_comment"] == comment
