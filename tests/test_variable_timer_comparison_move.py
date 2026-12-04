"""Synthetic variable timing and connected comparison-to-MOV networks."""

import pytest

from winproladder_mcp.analysis import device_references, timer_settings
from winproladder_mcp.ir import (
    Coil,
    ComparisonContact,
    ComparisonMove,
    Ladder,
    Network,
    Timer,
    compile_network,
    decode_network,
)
from winproladder_mcp.runtime import simulate_runtime


def emitted(n):
    raw = compile_network(n)
    decoded = decode_network(raw)
    assert decoded is not None
    assert compile_network(decoded) == raw
    return decoded


@pytest.mark.parametrize(
    "address,unit,base,code",
    [(7, "0.01s", 10, 0x80), (70, "0.1s", 100, 0x81), (225, "1s", 1000, 0xBE)],
)
@pytest.mark.parametrize("pv", ["R31", "D43"])
def test_register_preset_timer_roundtrip_dynamic_threshold_and_reset(address, unit, base, code, pv):
    n = Network(
        block=Timer(address=address, time_base=unit, preset=pv, enable="X2"),
        coils=[Coil(address=3)],
    )
    assert bytes((0xFC, code)) in compile_network(n)
    for network in (n, emitted(n)):
        trace = simulate_runtime(
            Ladder(networks=[network]), [{"X2": True}] * 3 + [{}], {pv: 3}, base
        )
        assert [s["Y3"] for s in trace] == [False, False, True, False]
        assert timer_settings([(0, network)])["timers"][0]["nominal_duration_ms"] is None
        assert pv in device_references([(0, network)])["devices"]
    with pytest.raises(ValueError, match="dynamic presets"):
        simulate_runtime(Ladder(networks=[n]), [{}], {pv: 65535}, base)


def test_preset_reads_updated_register_in_same_scan():
    move = Network(
        action=ComparisonMove(
            conditions=[ComparisonContact(operation="eq", sa="D7", sb=0)],
            source=0,
            destination="D8",
        )
    )
    timer = Network(
        block=Timer(address=213, time_base="1s", preset="D8", enable="X1"), coils=[Coil(address=2)]
    )
    state = simulate_runtime(
        Ladder(networks=[emitted(move), emitted(timer)]), [{"X1": True}], {"D8": 100}, 1
    )[0]
    assert state["D8"] == 0 and state["Y2"]


@pytest.mark.parametrize("operation", ["eq", "gt", "lt", "ne", "ge", "le"])
@pytest.mark.parametrize("source", [17, "R50"])
def test_comparison_move_signed_truth_table_retention_and_resources(operation, source):
    n = Network(
        action=ComparisonMove(
            conditions=[ComparisonContact(operation=operation, sa="R30", sb=5)],
            source=source,
            destination="D20",
        )
    )
    for network in (n, emitted(n)):
        for value in (-1, 4, 5, 6):
            enabled = {
                "eq": value == 5,
                "gt": value > 5,
                "lt": value < 5,
                "ne": value != 5,
                "ge": value >= 5,
                "le": value <= 5,
            }[operation]
            state = simulate_runtime(
                Ladder(networks=[network]), [{}], {"R30": value, "R50": 21, "D20": 99}
            )[0]
            assert state["D20"] == ((17 if isinstance(source, int) else 21) if enabled else 99)
    refs = device_references([(0, n)])["devices"]
    assert set(refs) == ({"R30", "D20"} if isinstance(source, int) else {"R30", "D20", "R50"})


def test_multiple_comparison_contacts_and_destination_boundary():
    n = Network(
        action=ComparisonMove(
            conditions=[
                ComparisonContact(operation="gt", sa="D0", sb="D1"),
                ComparisonContact(operation="le", sa="D2", sb=8),
            ],
            source="R0",
            destination="R1",
        )
    )
    state = simulate_runtime(
        Ladder(networks=[emitted(n)]), [{}], {"D0": 3, "D1": 2, "D2": 8, "R0": 41}
    )[0]
    assert state["R1"] == 41
    with pytest.raises(ValueError, match="write serialization"):
        ComparisonMove(conditions=n.action.conditions, source=0, destination="R4130")
