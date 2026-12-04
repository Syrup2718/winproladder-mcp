"""Synthetic connected control layouts, independent of private files."""

import itertools

import pytest

from winproladder_mcp.analysis import describe, device_references
from winproladder_mcp.architecture import ArchitecturePolicy, architecture_report
from winproladder_mcp.ir import (
    PID,
    Coil,
    ComparisonContact,
    ComparisonSelect,
    Ladder,
    ModbusMaster,
    Network,
    PIDControl,
    Timer,
    WeeklySchedule,
    compile_network,
    decode_network,
)
from winproladder_mcp.layout import lower_ladder
from winproladder_mcp.runtime import simulate_runtime


def roundtrip(n):
    raw = compile_network(n)
    d = decode_network(raw)
    assert d is not None
    assert compile_network(d) == raw
    assert describe(d)
    lowered, layout = lower_ladder(Ladder(networks=[n]))
    assert not layout["helper_devices"]
    assert compile_network(lowered.networks[0]) == raw
    return d


def test_comparison_enabled_dynamic_timer_resets_on_condition_change():
    n = Network(
        block=Timer(
            address=223,
            time_base="1s",
            preset="D60",
            comparisons=[ComparisonContact(operation="gt", sa="R10", sb="R11")],
        ),
        coils=[Coil(address=5)],
    )
    for network in (n, roundtrip(n)):
        trace = simulate_runtime(
            Ladder(networks=[network]), [{}] * 3, {"D60": 2, "R10": 5, "R11": 4}, 1000
        )
        assert [s["Y5"] for s in trace] == [False, True, True]
    assert {"D60", "R10", "R11", "Y5", "T223"} <= set(device_references([(0, n)])["devices"])


def test_holding_selector_all_modes_feedback_stop_and_force_priority():
    n = Network(
        action=ComparisonSelect(
            selector="D34",
            forced_value=5,
            gated_value=2,
            gate="M72",
            result=Coil(device="M", address=73),
            hold=True,
            off_delay="T210",
        )
    )
    for network in (n, roundtrip(n)):
        for mode, start, prior, stop in itertools.product(
            [0, 2, 5], [False, True], [False, True], [False, True]
        ):
            actual = simulate_runtime(
                Ladder(networks=[network]),
                [{}],
                {"D34": mode, "M72": start, "M73": prior, "T210": stop},
            )[0]["M73"]
            assert actual == (mode == 5 or (mode == 2 and (start or prior) and not stop))
    assert {"M72", "M73", "D34", "T210"} == set(device_references([(0, n)])["devices"])
    assert architecture_report(
        Ladder(networks=[n]), ArchitecturePolicy(forbid_m_to_m=True, allow_function_m_to_m=True)
    )["valid"]
    assert not architecture_report(Ladder(networks=[n]), ArchitecturePolicy(forbid_m_to_m=True))[
        "valid"
    ]


def test_day_specific_weekly_windows_boundaries_and_inactive_days():
    n = Network(
        action=WeeklySchedule(
            weekday="R30",
            clock="R31",
            starts=[f"D{i}" for i in range(7)],
            ends=[f"D{i}" for i in range(10, 17)],
            result=Coil(device="M", address=90),
        )
    )
    for network in (n, roundtrip(n)):
        for day in range(8):
            for clock in (99, 100 + day, 199 + day, 200 + day):
                initial = {
                    "R30": day,
                    "R31": clock,
                    **{f"D{i}": 100 + i for i in range(7)},
                    **{f"D{i + 10}": 200 + i for i in range(7)},
                }
                state = simulate_runtime(Ladder(networks=[network]), [{}], initial)[0]
                assert state["M90"] == (day < 7 and 100 + day <= clock < 200 + day)
    raw = bytearray(compile_network(n))
    raw[27] ^= 1
    assert decode_network(bytes(raw)) is None


@pytest.mark.parametrize("inverted", [False, True])
def test_pid_connected_inputs_register_interval_and_memory_spans(inverted):
    n = Network(
        action=PIDControl(
            mode_register="D33",
            running="M71",
            interval="R20",
            setting="R40",
            destination="R60",
            parameters="R80",
            work="R100",
            command="R120",
            output="R3906",
            direction_inverted=inverted,
        )
    )
    d = roundtrip(n)
    assert d.action.direction_inverted == inverted
    refs = device_references([(0, d)])["devices"]
    assert {
        "D33",
        "M71",
        "R20",
        "R40",
        "R47",
        "R60",
        "R80",
        "R86",
        "R100",
        "R104",
        "R120",
        "R3906",
    } <= set(refs)
    simple = Network(
        action=PID(interval="D30", setting="R40", destination="R60", parameters="R80", work="R100")
    )
    assert roundtrip(simple).action.interval == "D30"
    with pytest.raises(ValueError, match="cannot execute"):
        simulate_runtime(Ladder(networks=[d]), [{}], {})


@pytest.mark.parametrize("port", range(1, 5))
def test_modbus_port_modes_status_and_references(port):
    n = Network(
        action=ModbusMaster(
            port=port,
            source="R5030",
            work="D90",
            enable={1: "M1960", 2: "M1962", 3: "M1936", 4: "M1938"}[port],
            active=[Coil(device="M", address=70)],
            error=[Coil(address=3)],
            done=[Coil(address=4)],
        )
    )
    assert roundtrip(n).action.port == port
    refs = device_references([(0, n)])["devices"]
    assert {"R5030", "D90", "D97", "M70", "Y3", "Y4"} <= set(refs)
    with pytest.raises(ValueError, match="read-only"):
        Coil(device="M", address=1938)
    with pytest.raises(ValueError, match="overlaps"):
        ModbusMaster(port=port, source="D92", work="D90")
