"""Inspection distinguishes lossless typed decoding from workspace-policy approval."""

import hashlib
from dataclasses import replace

import pytest
from test_pdw import synthetic_template

from winproladder_mcp import pdw_analysis
from winproladder_mcp.architecture import ArchitecturePolicy
from winproladder_mcp.ir import (
    Coil,
    ModbusMaster,
    Network,
    SampleCall,
    compile_network,
    decode_network,
)
from winproladder_mcp.pdw_analysis import inspect_instructions
from winproladder_mcp.pdw_project import PdwSection, build, parse, weekday_call_directory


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


def test_matching_export_recovers_networks_after_opaque_instruction():
    opaque = bytes.fromhex("f67f0000deadbeef")
    known = compile_network(Network(condition="X0", coils=[Coil(address=0)]))
    data, _ = build(
        synthetic_template(),
        [opaque, known],
        [PdwSection(network_index=0, name="MAIN")],
        ["", ""],
        [],
    )
    project = parse(data)
    report = inspect_instructions(project, ArchitecturePolicy(), {"MAIN": [opaque, known]})
    assert report["decoded_networks"] == 1
    assert report["unknown_ranges"][0]["bytes"] == len(opaque)
    assert report["sections"][0]["boundaries"] == "matched_section_export"
    assert report["sections"][0]["networks"][0]["address"] == 0x200 + len(opaque)
    assert not report["fully_decoded"]
    with pytest.raises(ValueError, match="differs from PDW"):
        inspect_instructions(project, ArchitecturePolicy(), {"MAIN": [known, opaque]})


def test_native_call_directory_requires_matching_interior_label_symbol():
    project = parse(synthetic_template())
    plain, secondary = bytearray(project.plain), bytearray(project.secondary)
    plain[0x10C:0x110] = bytes.fromhex("16022402")
    plain[0x110:0x116] = bytes.fromhex("00a0ffa7fea7")
    plain[0x11E:0x120] = bytes.fromhex("feff")
    plain[0x200:0x214] = bytes.fromhex("4fe3f67f0021034c0001f78da7fe20c100000000")
    plain[0x218:0x220] = bytes.fromhex("ef41208000000000")
    secondary[:0x5FFE] = b"\xff" * 0x5FFE
    secondary[0x7FE:0x800] = bytes.fromhex("1802")
    candidate = replace(project, plain=bytes(plain), secondary=bytes(secondary))
    assert weekday_call_directory(candidate) == [
        {"slot": 0xA7FE, "address": 0x218, "symbol": "AA", "call_address": 0x200, "weekday_code": 1}
    ]
    plain[0x219] = 0x42
    assert weekday_call_directory(replace(candidate, plain=bytes(plain))) is None


def test_sampled_unconditional_call_has_verified_local_slot():
    project = parse(synthetic_template())
    plain, secondary = bytearray(project.plain), bytearray(project.secondary)
    plain[0x10C:0x110] = bytes.fromhex("0e021802")
    plain[0x110:0x116] = bytes.fromhex("00a0ffa7fea7")
    plain[0x11E:0x120] = bytes.fromhex("feff")
    call = Network(action=SampleCall(type="call", target="8", relocation=0xA7FC))
    assert decode_network(compile_network(call)) == call
    plain[0x110:0x116] = bytes.fromhex("00a0ffa7fca7")
    plain[0x200:0x20C] = compile_network(call)
    plain[0x20E:0x216] = bytes.fromhex("ef38000000000000")
    secondary[:0x5FFE] = b"\xff" * 0x5FFE
    secondary[0x7FC:0x7FE] = bytes.fromhex("0e02")
    assert weekday_call_directory(
        replace(project, plain=bytes(plain), secondary=bytes(secondary))
    ) == [
        {
            "slot": 0xA7FC,
            "address": 0x20E,
            "symbol": "8",
            "call_address": 0x200,
            "call_type": "unconditional",
        }
    ]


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
