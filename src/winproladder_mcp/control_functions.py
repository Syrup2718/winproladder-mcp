"""test16 control instructions. Unknown counter selectors stay opaque."""

from typing import TYPE_CHECKING

from .logic import compile_expression, decode_expression, expression_text, parse_expression
from .registers import decode_register, encode_register

if TYPE_CHECKING:
    from .ir import (
        PID,
        Divide48,
        HighSpeedCounter,
        ModbusMaster,
        Network,
        PIDControl,
        SumWords,
        Watchdog,
    )


HSC_SELECTORS = {"HSC0": 0, "HSC1": 1, "HSC2": 2, "HSC3": 3, "HSTA": 4}
HSC_BY_SELECTOR = {selector: counter for counter, selector in HSC_SELECTORS.items()}


def compile_control(
    action: "Watchdog | HighSpeedCounter | Divide48 | SumWords | PID | PIDControl | ModbusMaster",
) -> bytes:
    from .ir import (
        PID,
        Divide48,
        HighSpeedCounter,
        ModbusMaster,
        PIDControl,
        SumWords,
        Watchdog,
        compile_coils,
    )

    if isinstance(action, ModbusMaster):
        raw = compile_expression(parse_expression(action.enable))
        raw += compile_expression(parse_expression(action.pause), nested=True)
        raw += compile_expression(parse_expression(action.abort), nested=True)
        raw += (
            bytes((0xF0 + (action.port % 4), 0x1B))
            + encode_register(action.source)
            + encode_register(action.work)
        )
        for index, outputs in enumerate((action.active, action.error, action.done)):
            if outputs:
                raw += (0x6FFC + index).to_bytes(2, "big") + compile_coils(outputs)
        return raw

    if isinstance(action, PIDControl):
        from .logic import bit_address

        bit = bit_address(action.running)
        if action.encoding == "running_rail":
            return (
                (0x4000 + bit).to_bytes(2, "big")
                + bytes.fromhex("8fe3f67f0021")
                + encode_register(action.mode_register)
                + action.auto_value.to_bytes(2, "big")
                + bytes.fromhex("c4008fe264009fe264009fe2f417")
                + b"".join(
                    encode_register(ref)
                    for ref in (
                        action.interval,
                        action.setting,
                        action.destination,
                        action.parameters,
                        action.work,
                    )
                )
                + bytes.fromhex("6400ee81f4ac")
                + encode_register(action.destination)
                + encode_register(action.output)
            )
        run = bytes((0x80 + (bit >> 8), bit & 255))
        stop = bytes((0x90 + (bit >> 8), bit & 255))
        raw = (
            b"\x4f\xe2\xf6\x7f\0\x21"
            + encode_register(action.mode_register)
            + action.auto_value.to_bytes(2, "big")
        )
        raw += b"\xc4\0" + run + b"\xc4\x01\x8f\xe2\xc4\x02\x8f\xe2\x64\x02\x8f\xe2\x64\x02"
        if action.direction_inverted:
            raw += b"\x9f\xe2"
        raw += b"\xf4\x17" + b"".join(
            encode_register(ref)
            for ref in (
                action.interval,
                action.setting,
                action.destination,
                action.parameters,
                action.work,
            )
        )
        raw += (
            b"\x64\x01\xf4\xac"
            + encode_register(action.destination)
            + encode_register(action.command)
        )
        raw += (
            b"\x64\x01\xf4\xac" + encode_register(action.command) + encode_register(action.output)
        )
        raw += b"\x64\0" + stop + b"\xf5\xac\0\0" + encode_register(action.command)
        return raw + b"\xf4\xac" + encode_register(action.command) + encode_register(action.output)

    raw = compile_expression(parse_expression(action.enable))
    groups = []
    if isinstance(action, Watchdog):
        raw += bytes.fromhex("f5d1" if action.type == "wdt" else "f4f2")
        if action.setting is not None:
            raw += action.setting.to_bytes(2, "big")
    elif isinstance(action, HighSpeedCounter):
        raw += (
            bytes.fromhex("f4e5") + HSC_SELECTORS[action.counter].to_bytes(2, "big")
            if action.type == "hsctr"
            else bytes.fromhex("f7e7010000000000")
        )
    elif isinstance(action, SumWords):
        raw += bytes.fromhex("f5c0") + action.count.to_bytes(2, "big")
        raw += encode_register(action.source) + encode_register(action.destination)
    elif isinstance(action, Divide48):
        if action.encoding == "two_inputs":
            raw += compile_expression(parse_expression(action.unsigned_when), nested=True)
        raw += bytes.fromhex("f46c" if action.encoding == "two_inputs" else "f474")
        raw += b"".join(encode_register(v) for v in [action.sa, action.sb, action.destination])
        groups = [action.zero, action.error]
    elif isinstance(action, PID):
        raw += compile_expression(parse_expression(action.bumpless), nested=True)
        raw += compile_expression(parse_expression(action.direction), nested=True)
        raw += (
            b"\xf4\x17" + encode_register(action.interval)
            if isinstance(action.interval, str)
            else b"\xf5\x17" + action.interval.to_bytes(2, "big")
        )
        raw += b"".join(
            encode_register(v)
            for v in [action.setting, action.destination, action.parameters, action.work]
        )
        groups = [action.error, action.high, action.low]
    for i, coils in enumerate(groups):
        if coils:
            raw += (0x6FFC + i).to_bytes(2, "big") + compile_coils(coils)
    return raw


def decode_control(payload: bytes) -> "Network | None":
    from .ir import (
        PID,
        Divide48,
        HighSpeedCounter,
        ModbusMaster,
        Network,
        PIDControl,
        SumWords,
        Watchdog,
        decode_status_coils,
        decode_two_inputs,
    )

    if len(payload) == 46 and payload[2:8] == bytes.fromhex("8fe3f67f0021"):
        from .logic import device_name

        try:
            interval, setting, destination, parameters, work = [
                decode_register(payload[i : i + 2]) for i in range(26, 36, 2)
            ]
            compact = PIDControl(
                encoding="running_rail",
                mode_register=decode_register(payload[8:10]),
                auto_value=int.from_bytes(payload[10:12], "big"),
                running=device_name(int.from_bytes(payload[:2], "big") - 0x4000),
                interval=interval,
                setting=setting,
                destination=destination,
                parameters=parameters,
                work=work,
                command=destination,
                output=decode_register(payload[-2:]),
                direction_inverted=True,
            )
            if compile_control(compact) == payload:
                return Network(action=compact)
        except ValueError:
            pass

    if len(payload) in {72, 74} and payload[:6] == b"\x4f\xe2\xf6\x7f\0\x21":
        from .logic import device_name

        try:
            offset = 30 if len(payload) == 74 else 28
            refs = [decode_register(payload[i : i + 2]) for i in range(offset + 2, offset + 12, 2)]
            control = PIDControl(
                mode_register=decode_register(payload[6:8]),
                auto_value=int.from_bytes(payload[8:10], "big"),
                running=device_name(((payload[12] & 15) << 8) + payload[13]),
                interval=refs[0],
                setting=refs[1],
                destination=refs[2],
                parameters=refs[3],
                work=refs[4],
                command=decode_register(payload[offset + 18 : offset + 20]),
                output=decode_register(payload[offset + 26 : offset + 28]),
                direction_inverted=len(payload) == 74,
            )
            network = Network(action=control)
            if compile_control(control) == payload:
                return network
        except (ValueError, IndexError):
            return None

    for i in range(2, len(payload), 2):
        code, tail = payload[i : i + 2].hex(), payload[i + 2 :]
        if code in {"f01b", "f11b", "f21b", "f31b"}:
            try:
                candidates = []
                for split in range(4, i, 2):
                    if payload[split] & 0xE0 != 0x60:
                        continue
                    try:
                        en, pause = decode_two_inputs(payload[:split])
                        abort = decode_expression(
                            bytes([payload[split] - 0x20]) + payload[split + 1 : i]
                        )
                        candidates.append((en, pause, abort))
                    except ValueError:
                        continue
                if len(candidates) != 1:
                    continue
                en, pause, abort = candidates[0]
                groups = decode_status_coils(tail[4:])
                modbus = ModbusMaster(
                    port=(payload[i] & 3) or 4,
                    source=decode_register(tail[:2]),
                    work=decode_register(tail[2:4]),
                    enable=expression_text(en),
                    pause=expression_text(pause),
                    abort=expression_text(abort),
                    active=groups[0],
                    error=groups[1],
                    done=groups[2],
                )
                if compile_control(modbus) == payload:
                    return Network(action=modbus)
            except (ValueError, IndexError):
                continue
        if code not in {"f5d1", "f4f2", "f4e5", "f7e7", "f517", "f417", "f46c", "f474", "f5c0"}:
            continue
        try:
            action: Watchdog | HighSpeedCounter | Divide48 | SumWords | PID
            prefix = payload[:i]
            if code in {"f46c", "f474"}:
                en, us = (
                    decode_two_inputs(prefix)
                    if code == "f46c"
                    else (decode_expression(prefix), parse_expression("FALSE"))
                )
                outputs = decode_status_coils(tail[6:])
                if outputs[2]:
                    continue
                action = Divide48(
                    encoding="two_inputs" if code == "f46c" else "single_input",
                    enable=expression_text(en),
                    unsigned_when=expression_text(us),
                    sa=decode_register(tail[:2]),
                    sb=decode_register(tail[2:4]),
                    destination=decode_register(tail[4:6]),
                    zero=outputs[0],
                    error=outputs[1],
                )
            elif code in {"f517", "f417"}:
                candidates = []
                for split in range(4, len(prefix), 2):
                    if prefix[split] & 0xE0 != 0x60:
                        continue
                    try:
                        en, bum = decode_two_inputs(prefix[:split])
                        dr = decode_expression(bytes([prefix[split] - 0x20]) + prefix[split + 1 :])
                        candidates.append((en, bum, dr))
                    except ValueError:
                        continue
                if len(candidates) != 1:
                    continue
                en, bum, dr = candidates[0]
                outputs = decode_status_coils(tail[10:])
                action = PID(
                    enable=expression_text(en),
                    bumpless=expression_text(bum),
                    direction=expression_text(dr),
                    interval=decode_register(tail[:2])
                    if code == "f417"
                    else int.from_bytes(tail[:2], "big"),
                    setting=decode_register(tail[2:4]),
                    destination=decode_register(tail[4:6]),
                    parameters=decode_register(tail[6:8]),
                    work=decode_register(tail[8:10]),
                    error=outputs[0],
                    high=outputs[1],
                    low=outputs[2],
                )
            else:
                enable = expression_text(decode_expression(prefix))
                if code == "f5d1" and len(tail) == 2:
                    action = Watchdog.model_validate(
                        dict(type="wdt", enable=enable, setting=int.from_bytes(tail, "big"))
                    )
                elif code == "f4f2" and not tail:
                    action = Watchdog(type="rswdt", enable=enable)
                elif code == "f4e5" and len(tail) == 2:
                    counter = HSC_BY_SELECTOR.get(int.from_bytes(tail, "big"))
                    if counter is None:
                        continue
                    action = HighSpeedCounter.model_validate(
                        {"type": "hsctr", "enable": enable, "counter": counter}
                    )
                elif code == "f7e7" and tail == bytes.fromhex("010000000000"):
                    action = HighSpeedCounter(
                        type="hsctw", enable=enable, counter="HSC0", source=0, target="PV"
                    )
                elif code == "f5c0" and len(tail) == 6:
                    action = SumWords(
                        enable=enable,
                        count=int.from_bytes(tail[:2], "big"),
                        source=decode_register(tail[2:4]),
                        destination=decode_register(tail[4:6]),
                    )
                else:
                    continue
            if compile_control(action) == payload:
                return Network(action=action)
        except ValueError:
            continue
    return None
