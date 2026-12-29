"""A local edit retains the original native CALL and introduces only verified slots."""

import pytest
from test_pdw import synthetic_template

from winproladder_mcp.ir import (
    ComparisonContact,
    ComparisonMove,
    Network,
    PIDControl,
    ProcessFunction,
    ProgramControl,
    SampleCall,
    SampleFlow,
    TableCall,
    compile_network,
    decode_network,
)
from winproladder_mcp.pdw_edit import edit_main_section
from winproladder_mcp.pdw_project import PdwSection, build, parse, weekday_call_directory


def test_append_relocates_nested_calls_without_moving_original_sections():
    def transfer(target, destination):
        return Network(
            action=TableCall(target=target, source="R50", destination=destination, length=3)
        )

    def routine(target, body):
        return [
            Network(action=SampleFlow(type="lbl", target=target)),
            *body,
            Network(action=ProgramControl(type="return")),
        ]

    empty = Network(empty=True)
    end = Network(action=ProgramControl(type="program_end"))
    main = [transfer("OLD", "R100"), *([empty] * 12)]
    old = routine("OLD", [])
    networks = [*main, end, *old, empty]
    source, _ = build(
        synthetic_template(),
        [compile_network(n) for n in networks],
        [
            PdwSection(network_index=0, name="MAIN"),
            PdwSection(network_index=len(main) + 1, name="OLD", subprogram=True),
        ],
        [""] * len(networks),
        [],
    )
    baseline = parse(source, inspection=True)
    export = [compile_network(n) for n in main]
    result, emitted = edit_main_section(
        baseline,
        "MAIN",
        export,
        1,
        12,
        [
            Network(
                action=SampleCall(
                    type="call",
                    target="NEW",
                    relocation=0xA7FE,
                    guard=ComparisonContact(sa="D202", operation="eq", sb=3),
                )
            )
        ],
        [
            routine(
                "NEW",
                [Network(action=SampleCall(type="call", target="MORE", relocation=0xA7FE))],
            ),
            routine(
                "MORE",
                [Network(action=ProcessFunction(type="move_word", source=1, destination="R121"))],
            ),
        ],
    )
    candidate = parse(result, inspection=True)
    old_call = weekday_call_directory(baseline)
    new_calls = weekday_call_directory(candidate)
    assert old_call is not None and new_calls is not None
    assert all(entry in new_calls for entry in old_call)
    assert {entry["symbol"] for entry in new_calls} == {"OLD", "NEW", "MORE"}
    guarded = next(entry for entry in new_calls if entry["symbol"] == "NEW")
    assert (guarded["call_type"], guarded["selector"], guarded["equals"]) == ("equality", "D202", 3)
    assert next(entry for entry in new_calls if entry["symbol"] == "MORE")["call_type"] == (
        "unconditional"
    )
    assert candidate.program[:20] == baseline.program[:20]
    assert candidate.program[44 : len(baseline.program)] == baseline.program[44:]
    assert baseline.raw == source
    assert len(emitted) == 7

    with pytest.raises(ValueError, match="exceeds its fixed"):
        edit_main_section(
            baseline,
            "MAIN",
            export,
            1,
            1,
            [transfer("NEW", "R110")],
            [routine("NEW", [])],
        )
    with pytest.raises(ValueError, match="Cannot replace an original"):
        edit_main_section(baseline, "MAIN", export, 0, 1, [empty], [])


def test_compact_pid_running_rail_round_trip_preserves_output_clause():
    payload = bytes.fromhex(
        "48158fe3f67f002141940003c4008fe264009fe264009fe2"
        "f41710a410b810cc10e010f46400ee81f4ac10cc0184"
    )
    network = decode_network(payload)
    assert network is not None and isinstance(network.action, PIDControl)
    assert network.action == PIDControl(
        encoding="running_rail",
        mode_register="D202",
        auto_value=3,
        running="M5",
        interval="R850",
        setting="R860",
        destination="R870",
        parameters="R880",
        work="R890",
        command="R870",
        output="R3906",
        direction_inverted=True,
    )
    assert compile_network(network) == payload


def test_native_comparison_move_with_linked_coil_can_be_relocated_losslessly():
    payload = bytes.fromhex("f67f0015419400018fe4f4ac10a40184c844")
    network = decode_network(payload)
    assert network is not None and isinstance(network.action, ComparisonMove)
    assert network.action.source == "R850"
    assert network.action.destination == "R3906"
    assert network.action.linked_coil is not None
    assert network.action.linked_coil.address == 52
    assert compile_network(network) == payload
