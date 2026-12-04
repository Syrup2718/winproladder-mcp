"""Synthetic native comparison branches and timer topology; no private project data."""

import itertools

import pytest

from winproladder_mcp.analysis import device_references, timer_settings
from winproladder_mcp.architecture import ArchitecturePolicy, architecture_report
from winproladder_mcp.ir import (
    Coil,
    ComparisonSelect,
    Ladder,
    Network,
    Timer,
    WeeklyWindow,
    compile_network,
    decode_network,
)
from winproladder_mcp.layout import lower_ladder
from winproladder_mcp.logic import compile_parallel_pairs, decode_parallel_pairs, parse_expression
from winproladder_mcp.runtime import simulate_runtime


def roundtrip(network):
    raw = compile_network(network)
    decoded = decode_network(raw)
    assert decoded is not None
    assert compile_network(decoded) == raw
    return decoded


@pytest.mark.parametrize("count", [2, 5, 16])
def test_parallel_rows_roundtrip_and_no_helpers(count):
    condition = " OR ".join(f"(X{i * 2} AND X{i * 2 + 1})" for i in range(count))
    expr = parse_expression(condition)
    raw = compile_parallel_pairs(expr)
    assert compile_parallel_pairs(decode_parallel_pairs(raw)) == raw
    n = Network(condition=condition, branch_encoding="parallel_pairs", coils=[Coil(address=4)])
    emitted = roundtrip(n)
    lowered, _ = lower_ladder(Ladder(networks=[n]))
    assert len(lowered.networks) == 1
    assert compile_network(lowered.networks[0]) == compile_network(n)
    for program in (n, emitted):
        for branch in range(count):
            trace = simulate_runtime(
                Ladder(networks=[program]),
                [{f"X{2 * branch}": True, f"X{2 * branch + 1}": True}, {f"X{2 * branch}": True}],
                {},
            )
            assert [s["Y4"] for s in trace] == [True, False]
    damaged = bytearray(raw)
    damaged[-1] ^= 1
    with pytest.raises(ValueError):
        decode_parallel_pairs(bytes(damaged))


@pytest.mark.parametrize(
    "address,unit,ms,opcode",
    [(8, "0.01s", 10, b"\xfd\x80"), (65, "0.1s", 100, b"\xfd\x81"), (220, "1s", 1000, b"\xfd\xbe")],
)
def test_timer_units_threshold_zero_and_reset(address, unit, ms, opcode):
    n = Network(
        block=Timer(address=address, time_base=unit, preset=2, enable="X3"), coils=[Coil(address=7)]
    )
    assert opcode in compile_network(n)
    for network in (n, roundtrip(n)):
        states = simulate_runtime(
            Ladder(networks=[network]), [{"X3": True}] * 4 + [{}], {}, ms // 2
        )
        assert [s["Y7"] for s in states] == [False, False, False, True, False]
        assert timer_settings([(0, network)])["timers"][0]["nominal_duration_ms"] == 2 * ms
    n.block.preset = 0
    states = simulate_runtime(Ladder(networks=[roundtrip(n)]), [{"X3": True}, {}], {}, 1)
    assert [s["Y7"] for s in states] == [True, False]


def selection():
    return Network(
        action=ComparisonSelect(
            selector="D33",
            forced_value=5,
            gated_value=2,
            gate="M74",
            result=Coil(device="M", address=75),
        )
    )


def window():
    return Network(
        action=WeeklyWindow(
            weekday="R24",
            day_gates=[f"M{i}" for i in range(80, 87)],
            clock="R26",
            start="D40",
            end="D41",
            result=Coil(device="M", address=90),
        )
    )


def test_selection_truth_table_policy_and_resources():
    n = selection()
    for network in (n, roundtrip(n)):
        for value, gate in itertools.product([0, 2, 5, 65535], [False, True]):
            state = simulate_runtime(Ladder(networks=[network]), [{}], {"D33": value, "M74": gate})[
                0
            ]
            assert state["M75"] == (value == 5 or (value == 2 and gate))
    refs = device_references([(0, n)])["devices"]
    assert set(refs) == {"D33", "M74", "M75"}
    for network in (n, window()):
        ladder = Ladder(networks=[network])
        assert architecture_report(
            ladder, ArchitecturePolicy(forbid_m_to_m=True, allow_function_m_to_m=True)
        )["valid"]
        assert not architecture_report(ladder, ArchitecturePolicy(forbid_m_to_m=True))["valid"]
        lowered, _ = lower_ladder(ladder)
        assert compile_network(lowered.networks[0]) == compile_network(network)


def test_weekly_window_all_days_boundaries_and_disabled_gates():
    n = window()
    for network in (n, roundtrip(n)):
        for day, clock, enabled in itertools.product(range(8), [299, 300, 499, 500], [False, True]):
            initial = {
                "R24": day,
                "R26": clock,
                "D40": 300,
                "D41": 500,
                **{f"M{i}": enabled for i in range(80, 87)},
            }
            state = simulate_runtime(Ladder(networks=[network]), [{}], initial)[0]
            assert state["M90"] == (day < 7 and enabled and 300 <= clock < 500)
    assert set(device_references([(0, n)])["devices"]) == {
        "R24",
        "R26",
        "D40",
        "D41",
        "M90",
        *(f"M{i}" for i in range(80, 87)),
    }


@pytest.mark.parametrize("factory", [selection, window])
def test_comparison_structure_corruption_is_not_silently_decoded(factory):
    raw = compile_network(factory())
    for pos in [0, 2, 4, 6, 10, 22, len(raw) - 4]:
        damaged = bytearray(raw)
        damaged[pos] ^= 0x10
        assert decode_network(bytes(damaged)) is None


def test_parallel_timer_roundtrip_and_boolean_behavior():
    n = Network(
        block=Timer(
            address=218,
            time_base="1s",
            preset=0,
            enable=" OR ".join(f"(M{i} AND M{i + 20})" for i in range(5)),
        ),
        branch_encoding="parallel_pairs",
        coils=[Coil(device="M", address=60)],
    )
    for network in (n, roundtrip(n)):
        state = simulate_runtime(Ladder(networks=[network]), [{}], {"M2": True, "M22": True}, 1)[0]
        assert state["M60"]


def test_nonfactory_timer_is_decodable_but_runtime_requires_configuration():
    raw = bytes.fromhex("4fe8fd8101010392")
    network = decode_network(raw)
    assert network is not None
    assert network.block.time_base == "0.1s"
    assert compile_network(network) == raw
    with pytest.raises(ValueError, match="factory timer-band"):
        simulate_runtime(Ladder(networks=[network]), [{}], {}, 100)
