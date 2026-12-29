"""test19 accumulative timers, temperature control and opaque CALL anchor."""

from typing import TYPE_CHECKING

from .logic import bit_address, compile_expression, device_name, expression_text, parse_expression
from .native_codec import sample_backed_opcode
from .registers import decode_register, decode_word, encode_register, encode_word

if TYPE_CHECKING:
    from .ir import AccumulativeTimer, Network, SampleCall, TemperatureControl

CALL_ANCHOR = bytes.fromhex("4fe8f78d672e188000000000")
PDW_CALL_PREFIX = bytes.fromhex("4fe8f78d")
PDW_EQUAL_CALL_PREFIX = bytes.fromhex("4fe3f67f0021")
TIMER_CODES = {
    unit: int.from_bytes(sample_backed_opcode("accumulative_timer", f"unit_{unit}_ms"), "big")
    for unit in (10, 100, 1000)
}
TP_FIELDS = ("setpoint", "offset", "proportional", "integral", "derivative", "destination", "work")


def compile_thermal(action: "AccumulativeTimer | TemperatureControl | SampleCall") -> bytes:
    from .ir import AccumulativeTimer, SampleCall, compile_coils

    if isinstance(action, SampleCall):
        if action.target == "1" and action.relocation is None:
            return CALL_ANCHOR
        slot = 0xA7FE if action.relocation is None else action.relocation
        name = action.target.encode("ascii").ljust(6, b"\0")
        packed = b"".join(((name[i] << 7) | name[i + 1]).to_bytes(2, "big") for i in (0, 2, 4))
        prefix = PDW_CALL_PREFIX
        if action.guard:
            assert isinstance(action.guard.sb, int)
            prefix = (
                PDW_EQUAL_CALL_PREFIX
                + encode_register(action.guard.sa)
                + action.guard.sb.to_bytes(2, "big")
                + b"\xf7\x8d"
            )
        return prefix + slot.to_bytes(2, "big") + packed
    if isinstance(action, AccumulativeTimer):
        raw = compile_expression(parse_expression(action.timing))
        raw += compile_expression(parse_expression(action.enable), nested=True)
        raw += TIMER_CODES[action.unit_ms].to_bytes(2, "big")
        raw += encode_register(action.pv) + encode_word(action.cv)
        groups = [action.done, action.not_done]
    else:
        raw = compile_expression(parse_expression(action.enable))
        raw += compile_expression(parse_expression(action.heat_cool), nested=True)
        raw += bytes.fromhex("f454") + bit_address(action.output).to_bytes(2, "big")
        raw += bytes([action.start, action.zones])
        raw += b"".join(encode_register(getattr(action, name)) for name in TP_FIELDS)
        groups = [action.error, action.alarm]
    for index, coils in enumerate(groups):
        if coils:
            raw += (0x6FFC + index).to_bytes(2, "big") + compile_coils(coils)
    return raw


def decode_thermal(payload: bytes) -> "Network | None":
    from .ir import (
        AccumulativeTimer,
        ComparisonContact,
        Network,
        SampleCall,
        TemperatureControl,
        decode_status_coils,
        decode_two_inputs,
    )

    direct_call = len(payload) == 12 and payload[:4] == PDW_CALL_PREFIX
    equal_call = (
        len(payload) == 20
        and payload.startswith(PDW_EQUAL_CALL_PREFIX)
        and payload[6:8] != b"\x03\x4c"
        and payload[10:12] == b"\xf7\x8d"
    )
    if direct_call or equal_call:
        slot = int.from_bytes(payload[-8:-6], "big")
        if 0xA000 <= slot <= 0xA7FE and slot % 2 == 0:
            chars: list[int] = []
            try:
                packed = payload[-6:]
                for i in (0, 2, 4):
                    word = int.from_bytes(packed[i : i + 2], "big")
                    chars.extend((word >> 7, word & 127))
                target = bytes(chars).rstrip(b"\0").decode("ascii")
                direct = SampleCall(
                    type="call",
                    target=target,
                    relocation=None if direct_call and target == "8" and slot == 0xA7FE else slot,
                    guard=ComparisonContact(
                        operation="eq",
                        sa=decode_register(payload[6:8]),
                        sb=int.from_bytes(payload[8:10], "big"),
                    )
                    if equal_call
                    else None,
                )
                if compile_thermal(direct) == payload:
                    return Network(action=direct)
            except ValueError:
                return None
    if payload == CALL_ANCHOR:
        return Network(action=SampleCall(type="call"))
    for i in range(2, len(payload), 2):
        code = int.from_bytes(payload[i : i + 2], "big")
        if code not in {*TIMER_CODES.values(), 0xF454}:
            continue
        try:
            first, second = map(expression_text, decode_two_inputs(payload[:i]))
            tail = payload[i + 2 :]
            action: AccumulativeTimer | TemperatureControl
            if code in TIMER_CODES.values():
                groups = decode_status_coils(tail[4:])
                if groups[2]:
                    continue
                action = AccumulativeTimer.model_validate(
                    dict(
                        type="accumulative_timer",
                        timing=first,
                        enable=second,
                        unit_ms=next(k for k, v in TIMER_CODES.items() if v == code),
                        pv=decode_register(tail[:2]),
                        cv=decode_word(tail[2:4]),
                        done=groups[0],
                        not_done=groups[1],
                    )
                )
            else:
                if len(tail) < 18:
                    continue
                groups = decode_status_coils(tail[18:])
                if groups[2]:
                    continue
                action = TemperatureControl.model_validate(
                    dict(
                        type="tpctl",
                        enable=first,
                        heat_cool=second,
                        output=device_name(int.from_bytes(tail[:2], "big")),
                        start=tail[2],
                        zones=tail[3],
                        **{
                            name: decode_register(tail[4 + j * 2 : 6 + j * 2])
                            for j, name in enumerate(TP_FIELDS)
                        },
                        error=groups[0],
                        alarm=groups[1],
                    )
                )
            if compile_thermal(action) == payload:
                return Network(action=action)
        except ValueError:
            continue
    return None
