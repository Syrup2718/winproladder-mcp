"""RTC reads use documented fields and synthetic arithmetic, never private programs."""

import pytest

from winproladder_mcp.acceptance import AcceptanceCase, check_acceptance
from winproladder_mcp.ir import Arithmetic, Ladder, Network, compile_network, decode_network
from winproladder_mcp.registers import decode_register, encode_register, register_span


@pytest.mark.parametrize("index", range(4128, 4136))
def test_rtc_read_word_roundtrip_and_writes_remain_unsupported(index):
    ref = f"R{index}"
    encoded = (0x340 + 2 * (index - 4128)).to_bytes(2, "big")
    assert encode_register(ref) == encoded
    assert decode_register(encoded) == ref
    assert register_span(ref, 1) == {ref}
    with pytest.raises(ValueError, match="write serialization"):
        register_span(ref, 1, writable=True)
    with pytest.raises(ValueError):
        Arithmetic(operation="add", sa="R20", sb=1, destination=ref)


@pytest.mark.parametrize("ref", ["R4127", "R4136"])
def test_rtc_bank_does_not_open_other_special_registers(ref):
    with pytest.raises(ValueError):
        encode_register(ref)
    with pytest.raises(ValueError, match="boundary"):
        register_span("R4135", 2)


def test_rtc_arithmetic_source_and_emitted_snapshot_acceptance():
    networks = [
        Network(action=Arithmetic(operation="mul", sa="R4130", sb=100, destination="R100")),
        Network(action=Arithmetic(operation="add", sa="R4129", sb="R100", destination="R102")),
    ]
    emitted = []
    for n in networks:
        payload = compile_network(n)
        decoded = decode_network(payload)
        assert decoded is not None and compile_network(decoded) == payload
        emitted.append(decoded)
    cases = [
        AcceptanceCase(
            name="explicit snapshot",
            initial={"R4130": 23, "R4129": 59},
            scans=[{"inputs": {}, "expected": {"R100": 2300, "R101": 0, "R102": 2359}}],
        )
    ]
    for program in [networks, emitted]:
        assert check_acceptance(Ladder(networks=program), cases)["passed"]
