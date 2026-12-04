"""Hardware-mode control is meaningful; ordinary relay aliases remain forbidden."""

import itertools

import pytest
from test_pdw_subprogram_generation import ladder

from winproladder_mcp.architecture import (
    ArchitecturePolicy,
    architecture_report,
    enforce_architecture,
)
from winproladder_mcp.ir import Coil, Ladder, Network, compile_network, decode_network
from winproladder_mcp.runtime import simulate_runtime


@pytest.mark.parametrize("address", [1952, 1957])
def test_system_mode_control_is_allowed_but_cannot_hide_ordinary_copies(address):
    policy = ArchitecturePolicy(forbid_m_to_m=True)
    n = Network(condition="M60", coils=[Coil(device="M", address=address)])
    for network in (n, decode_network(compile_network(n))):
        report = enforce_architecture(Ladder(networks=[network]), policy)
        assert report["allowed_system_flag_controls"][0]["writes"] == [f"M{address}"]
    n.coils.append(Coil(device="M", address=61))
    with pytest.raises(ValueError, match="M61"):
        enforce_architecture(Ladder(networks=[n]), policy)
    hidden = Network(condition=f"M{address}", coils=[Coil(device="M", address=61)])
    assert not architecture_report(Ladder(networks=[hidden]), policy)["valid"]


def test_direct_schedule_results_preserve_scan_state_without_relay_alias():
    source, index = ladder()
    source.networks.insert(1, Network(condition="M44", coils=[Coil(device="M", address=45)]))
    optimized, index = ladder()
    optimized.networks[index + 1].action.additional_results = [Coil(device="M", address=45)]
    policy = ArchitecturePolicy(forbid_m_to_m=True, allow_function_m_to_m=True)
    assert not architecture_report(source, policy)["valid"]
    assert architecture_report(optimized, policy)["valid"]
    raw = compile_network(optimized.networks[index + 1])
    decoded = decode_network(raw)
    assert decoded is not None and compile_network(decoded) == raw
    assert [decoded.action.result, *decoded.action.additional_results] == [
        Coil(device="M", address=44),
        Coil(device="M", address=45),
    ]
    for day, clock, old_first, old_second in itertools.product(
        range(8), [799, 800, 1799, 1800], [False, True], [False, True]
    ):
        initial = {
            "R20": day,
            "R21": clock,
            "M44": old_first,
            "M45": old_second,
            **{f"R{i}": 800 for i in range(50, 57)},
            **{f"R{i}": 1800 for i in range(57, 64)},
        }
        a = simulate_runtime(source, [{}, {}], initial)
        b = simulate_runtime(optimized, [{}, {}], initial)
        assert a == b
