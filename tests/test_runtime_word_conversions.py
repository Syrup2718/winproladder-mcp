"""Independent numeric oracles for advertised BCD and inverse-word scan behavior."""

import pytest

from winproladder_mcp.ir import Ladder, Network, compile_network, decode_network
from winproladder_mcp.runtime import simulate_runtime


def replay(action, scans, initial):
    source = Network.model_validate({"action": action})
    decoded = decode_network(compile_network(source))
    assert decoded is not None
    original = simulate_runtime(Ladder(networks=[source]), scans, initial)
    assert simulate_runtime(Ladder(networks=[decoded]), scans, initial) == original
    return original


@pytest.mark.parametrize(
    ("decimal", "bcd"), [(0, 0), (9, 9), (10, 0x10), (1234, 0x1234), (9999, 0x9999)]
)
@pytest.mark.parametrize("operation", ["to_bcd", "to_bin"])
def test_bcd_conversions_match_known_decimal_digits(decimal, bcd, operation):
    result = replay(
        {
            "type": "word_conversion",
            "operation": operation,
            "source": decimal if operation == "to_bcd" else "R0",
            "destination": "R1",
            "enable": "X0",
        },
        [{}, {"X0": True}, {}],
        {"R0": bcd, "R1": 42},
    )
    expected = bcd if operation == "to_bcd" else decimal
    assert [state["R1"] for state in result] == [42, expected, expected]


@pytest.mark.parametrize("bcd", [0x000A, 0xA000, 0xFFFF])
def test_invalid_bcd_is_rejected_only_when_the_instruction_runs(bcd):
    source = Network.model_validate(
        {
            "action": {
                "type": "word_conversion",
                "operation": "to_bin",
                "source": "R0",
                "destination": "R1",
                "enable": "X0",
            }
        }
    )
    for network in (source, decode_network(compile_network(source))):
        ladder = Ladder(networks=[network])
        initial = {"R0": bcd, "R1": 42}
        assert simulate_runtime(ladder, [{}], initial)[0]["R1"] == 42
        with pytest.raises(ValueError, match="Invalid BCD source"):
            simulate_runtime(ladder, [{"X0": True}], initial)
        assert initial == {"R0": bcd, "R1": 42}


@pytest.mark.parametrize(
    ("value", "inverse"), [(0, 65535), (65535, 0), (0x8000, 0x7FFF), (0x1234, 0xEDCB)]
)
def test_inverse_word_uses_sixteen_bits_and_preserves_disabled_output(value, inverse):
    trace = replay(
        {"type": "move_inverse", "source": "R0", "destination": "R1", "enable": "X0"},
        [{}, {"X0": True}, {}],
        {"R0": value, "R1": 42},
    )
    assert [state["R1"] for state in trace] == [42, inverse, inverse]
    assert all(state["R0"] == value for state in trace)
