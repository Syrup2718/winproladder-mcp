"""Inspection distinguishes lossless typed decoding from workspace-policy approval."""

from test_pdw import synthetic_template

from winproladder_mcp.architecture import ArchitecturePolicy
from winproladder_mcp.ir import Coil, Network, compile_network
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
