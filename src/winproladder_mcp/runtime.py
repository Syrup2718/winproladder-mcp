"""Bounded scan model for direct words and native control instructions.

Words are unsigned 16-bit storage; signed arithmetic interprets bit 15. This is
an offline model, not a PLC emulator. Hardware functions and control flow fail
closed. Disabled comparison flags assume M1919=0 (retain previous result).
"""

from typing import Annotated, Any

from pydantic import Field

from .ir import (
    AccumulativeTimer,
    Arithmetic,
    Bitwise,
    Coil,
    Compare,
    ComparisonContact,
    ComparisonMove,
    ComparisonSelect,
    Counter,
    Differential,
    ExclusiveLogic,
    Ladder,
    ProcessFunction,
    ProgramControl,
    RegisterStep,
    SampleFlow,
    TableCall,
    Timer,
    WeeklySchedule,
    WeeklyWindow,
    WordConversion,
    ZoneCompare,
    apply_coils,
    network_expression,
    validation,
)
from .logic import Expr, bit_address, evaluate, parse_expression
from .registers import register_span

Scalar = Annotated[bool, Field(strict=True)] | Annotated[int, Field(strict=True)]
State = dict[str, bool | int]
SUPPORTED_ACTIONS = (
    ProgramControl,
    TableCall,
    WeeklySchedule,
    ComparisonMove,
    ComparisonSelect,
    WeeklyWindow,
    Arithmetic,
    RegisterStep,
    Bitwise,
    ExclusiveLogic,
    Compare,
    ZoneCompare,
    Differential,
    AccumulativeTimer,
    WordConversion,
)
SUPPORTED_PROCESS = {"toggle_bit", "move_word", "move_inverse"}
MODEL_SCOPE = (
    "Offline scan model, not PLC emulation or GUI verification. Direct R/D words are "
    "unsigned 16-bit storage (signed interpretation for signed operations); missing words "
    "start at zero. Missing X inputs are false per scan. Timer scans use a deterministic "
    "scan-boundary clock with factory bands T0..49 .01s, T50..199 .1s, T200..255 1s; "
    "accumulative timers retain sub-tick "
    "remainder on pause. Disabled comparison flags assume M1919=0. No hardware timing, "
    "power-loss retention, loops, jumps or peripheral execution is modeled."
)


def check_value(name: str, value: bool | int) -> bool | int:
    if name.startswith(("R", "D")):
        register_span(name, 1)
        if type(value) is not int or not -32768 <= value <= 65535:
            raise ValueError("Register values require integers -32768..65535")
        return value & 0xFFFF
    bit_address(name)
    if type(value) is not bool or name != f"{name[0]}{int(name[1:])}":
        raise ValueError("Bit devices require canonical names and boolean values")
    return value


def signed(value: int) -> int:
    return value - 65536 if value & 0x8000 else value


def execution_order(ladder: Ladder) -> list[int]:
    """Expand unconditional named calls; reject recursion before producing any trace."""
    if not any(isinstance(n.action, (TableCall, ProgramControl)) for n in ladder.networks):
        return list(range(len(ladder.networks)))
    labels = {}
    for i, n in enumerate(ladder.networks):
        if isinstance(n.action, SampleFlow) and n.action.type == "lbl":
            if n.action.target in labels:
                raise ValueError("Duplicate subprogram label")
            labels[n.action.target] = i

    def expand(start: int, stack: tuple[str, ...], subprogram: bool) -> list[int]:
        result: list[int] = []
        for i in range(start, len(ladder.networks)):
            action = ladder.networks[i].action
            if isinstance(action, ProgramControl):
                if (action.type == "return") != subprogram:
                    raise ValueError("RETURN/END outside its program region")
                return result
            if isinstance(action, SampleFlow) and action.type == "lbl":
                raise ValueError("Program region reached another label without RETURN/END")
            result.append(i)
            if isinstance(action, TableCall):
                if action.target not in labels or action.target in stack or len(stack) >= 8:
                    raise ValueError("Undefined, recursive or excessively nested subroutine target")
                result.extend(expand(labels[action.target] + 1, (*stack, action.target), True))
            if len(result) > 4096:
                raise ValueError("Expanded scan exceeds 4096 instruction networks")
        raise ValueError("Missing RETURN/END")

    return expand(0, (), False)


def simulate_runtime(
    ladder: Ladder,
    inputs: list[dict[str, bool]],
    initial: State,
    scan_ms: int | None = None,
) -> list[State]:
    if scan_ms is not None and (type(scan_ms) is not int or not 1 <= scan_ms <= 60000):
        raise ValueError("scan_ms must be an integer in 1..60000")
    report = validation(ladder)
    if not report["valid"]:
        raise ValueError(str(report["errors"]))
    if len(inputs) > 256 or len(initial) > 128:
        raise ValueError("Simulation limited to 256 scans and 128 initial devices")
    order = execution_order(ladder)
    state = {name: check_value(name, value) for name, value in initial.items()}
    for scan in inputs:
        if len(scan) > 256:
            raise ValueError("At most X0..X255 per scan")
        for name, input_value in scan.items():
            check_value(name, input_value)
            if not name.startswith("X") or type(input_value) is not bool:
                raise ValueError("Scan inputs must be canonical boolean X devices")
    timer_keys: set[str] = set()
    for n in ladder.networks:
        a = n.action
        if isinstance(a, ComparisonMove) and a.linked_coil:
            raise ValueError("Linked comparison MOV/coil is unavailable in the scan model")
        conditions = a.conditions if isinstance(a, ComparisonMove) else n.comparison_chain
        if isinstance(n.block, Timer):
            conditions = n.block.comparisons
        if conditions:
            for contact in conditions:
                operands = [contact.sa]
                if isinstance(contact.sb, str):
                    operands.append(contact.sb)
                if any(not operand.startswith(("R", "D")) for operand in operands):
                    raise ValueError("Comparison-contact model supports direct R/D operands only")
        if a is not None:
            if (
                not isinstance(a, SUPPORTED_ACTIONS)
                and not (isinstance(a, SampleFlow) and a.type == "lbl")
                and not (isinstance(a, ProcessFunction) and a.type in SUPPORTED_PROCESS)
            ):
                raise ValueError(f"Runtime model cannot execute {a.type}; no partial trace")
            if isinstance(a, AccumulativeTimer):
                if scan_ms is None:
                    raise ValueError("Accumulative timer execution requires scan_ms")
                if a.cv in timer_keys:
                    raise ValueError("Runtime model requires a single writer per timer/counter")
                timer_keys.add(a.cv)
            # Keep the numeric model separate from packed I/O and timer-word semantics.
            for field in ("sa", "sb", "source", "destination", "cv", "pv"):
                operand = getattr(a, field, None)
                if (
                    isinstance(operand, str)
                    and not isinstance(a, Differential)
                    and not operand.startswith(("R", "D"))
                ):
                    raise ValueError(
                        f"Runtime model cannot execute non-R/D numeric operands: {operand}"
                    )
        b = n.block
        if b is not None:
            if scan_ms is None:
                raise ValueError("Timer/Counter execution requires scan_ms")
            name = f"{'T' if isinstance(b, Timer) else 'C'}{b.address}"
            if name in timer_keys:
                raise ValueError("Timed model requires a single writer per timer/counter")
            timer_keys.add(name)
            if isinstance(b.preset, int) and b.preset > 32767:
                raise ValueError("Timed model supports presets 0..32767 only")
            if isinstance(b, Timer) and b.base_ms != (
                10 if b.address < 50 else 100 if b.address < 200 else 1000
            ):
                raise ValueError("Timed model requires the factory timer-band configuration")
            if name in initial:
                raise ValueError(
                    "Generated T/C blocks start reset; no initial block state supported"
                )

    expressions: dict[str, Expr] = {}

    def test(expression: str) -> bool:
        if expression not in expressions:
            expressions[expression] = parse_expression(expression)
        return evaluate(expressions[expression], state)

    def word(name: str) -> int:
        return int(state.get(name, 0)) & 0xFFFF

    def comparisons(items: list[ComparisonContact]) -> bool:
        for contact in items:
            left = signed(word(contact.sa))
            right = signed(word(contact.sb)) if isinstance(contact.sb, str) else contact.sb
            if not {
                "eq": left == right,
                "gt": left > right,
                "lt": left < right,
                "ne": left != right,
                "ge": left >= right,
                "le": left <= right,
            }[contact.operation]:
                return False
        return True

    def put(name: str, value: int) -> None:
        state[name] = value & 0xFFFF

    def coils(items: list[Coil], power: bool) -> None:
        if not items:
            return
        b = {
            f"{c.device}{c.address}": bool(state.get(f"{c.device}{c.address}", False))
            for c in items
        }
        apply_coils(items, power, b)
        state.update(b)

    previous: dict[int, bool] = {}
    elapsed: dict[int, int] = {}
    counts: dict[int, int] = {}
    rung_expressions = {
        i: network_expression(n)
        for i, n in enumerate(ladder.networks)
        if not n.empty
        and not n.comparison_chain
        and n.action is None
        and n.block is None
        and n.edge is None
    }
    for i, n in enumerate(ladder.networks):
        if n.edge is not None:
            previous[i] = bool(state.get(n.edge.input, False))
        elif isinstance(n.action, Differential) or (
            isinstance(n.action, ProcessFunction) and n.action.type == "toggle_bit"
        ):
            previous[i] = test(n.action.trigger)
    trace = []
    for scan in inputs:
        for name in list(state):
            if name.startswith("X"):
                state[name] = False
        state.update(scan)
        for i in order:
            n = ladder.networks[i]
            if n.empty:
                continue
            a, b = n.action, n.block
            if isinstance(a, TableCall):
                values = [
                    word(f"{a.source[0]}{int(a.source[1:]) + offset}") for offset in range(a.length)
                ]
                for offset, value in enumerate(values):
                    put(f"{a.destination[0]}{int(a.destination[1:]) + offset}", value)
                continue
            if isinstance(a, WeeklySchedule):
                day = signed(word(a.weekday))
                enabled = 0 <= day < 7 and signed(word(a.starts[day])) <= signed(
                    word(a.clock)
                ) < signed(word(a.ends[day]))
                coils([a.result, *a.additional_results], enabled)
                continue
            if isinstance(a, ComparisonSelect):
                value = signed(word(a.selector))
                gate = test(a.gate)
                if a.hold:
                    gate = (
                        gate or bool(state.get(f"{a.result.device}{a.result.address}", False))
                    ) and not bool(state.get(a.off_delay or "", False))
                coils([a.result], value == a.forced_value or (value == a.gated_value and gate))
                continue
            if isinstance(a, WeeklyWindow):
                day = signed(word(a.weekday))
                enabled = 0 <= day < 7 and test(a.day_gates[day])
                coils(
                    [a.result],
                    enabled
                    and signed(word(a.start)) <= signed(word(a.clock)) < signed(word(a.end)),
                )
                continue
            conditions = a.conditions if isinstance(a, ComparisonMove) else n.comparison_chain
            if conditions:
                power = True
                for contact in conditions:
                    left = signed(word(contact.sa))
                    right = signed(word(contact.sb)) if isinstance(contact.sb, str) else contact.sb
                    power = (
                        power
                        and {
                            "eq": left == right,
                            "gt": left > right,
                            "lt": left < right,
                            "ne": left != right,
                            "ge": left >= right,
                            "le": left <= right,
                        }[contact.operation]
                    )
                if isinstance(a, ComparisonMove):
                    if power:
                        put(
                            a.destination, word(a.source) if isinstance(a.source, str) else a.source
                        )
                else:
                    coils(n.coils, power)
                continue
            if isinstance(b, Timer):
                assert scan_ms is not None
                enabled = comparisons(b.comparisons) if b.comparisons else test(b.enable)
                elapsed[i] = elapsed.get(i, 0) + scan_ms if enabled else 0
                preset = word(b.preset) if isinstance(b.preset, str) else b.preset
                if preset > 32767:
                    raise ValueError("Timed model supports dynamic presets 0..32767 only")
                power = enabled and elapsed[i] >= preset * b.base_ms
                state[f"T{b.address}"] = power
            elif isinstance(b, Counter):
                pulse, clear = test(b.pulse), test(b.clear)
                counts[i] = (
                    0
                    if clear
                    else min(32767, counts.get(i, 0) + int(pulse and not previous.get(i, False)))
                )
                previous[i] = pulse
                power = not clear and counts[i] >= b.preset
                state[f"C{b.address}"] = power
            elif isinstance(a, Differential):
                current = test(a.trigger)
                state[a.destination] = (
                    (current and not previous[i])
                    if a.type == "difu"
                    else (previous[i] and not current)
                )
                previous[i] = current
                continue
            elif isinstance(a, AccumulativeTimer):
                assert scan_ms is not None
                preset, current_word = word(a.pv), word(a.cv)
                if preset > 32767 or current_word > 32767:
                    raise ValueError("Accumulative timer model requires CV/PV 0..32767")
                enabled = test(a.enable)
                if not enabled:
                    current_word, elapsed[i] = 0, 0
                elif test(a.timing):
                    ticks, elapsed[i] = divmod(elapsed.get(i, 0) + scan_ms, a.unit_ms)
                    current_word = min(32767, current_word + ticks)
                put(a.cv, current_word)
                coils(a.done, enabled and current_word >= preset)
                coils(a.not_done, enabled and current_word < preset)
                continue
            elif isinstance(a, (Compare, ZoneCompare)):
                if not test(a.enable):
                    continue
                groups = (
                    [a.equal, a.greater, a.less]
                    if isinstance(a, Compare)
                    else [a.within, a.above, a.below]
                )
                if isinstance(a, Compare):
                    left, right = word(a.sa), word(a.sb)
                    if not test(a.unsigned_when):
                        left, right = signed(left), signed(right)
                    result_flags = (left == right, left > right, left < right)
                else:
                    value = signed(word(a.source))
                    result_flags = (a.lower <= value <= a.upper, value > a.upper, value < a.lower)
                for group, flag in zip(groups, result_flags, strict=True):
                    coils(group, flag)
                continue
            elif isinstance(a, ProcessFunction) and a.type == "toggle_bit":
                current = test(a.trigger)
                destination = a.operand("bit_destination")
                if current and not previous[i]:
                    state[destination] = not bool(state.get(destination, False))
                state.setdefault(destination, False)
                previous[i] = current
                continue
            elif a is not None:
                if not test(getattr(a, "enable", "TRUE")):
                    continue
                if isinstance(a, Arithmetic):
                    left = word(a.sa)
                    right = word(a.sb) if isinstance(a.sb, str) else a.sb & 0xFFFF
                    if not test(a.unsigned_when):
                        left = signed(left)
                        right = signed(right)
                    if a.operation == "add":
                        value = left + right
                    elif a.operation == "sub":
                        value = left - right
                    elif a.operation == "mul":
                        value = left * right
                        put(f"{a.destination[0]}{int(a.destination[1:]) + 1}", value >> 16)
                    else:
                        value = (abs(left) // abs(right)) * (-1 if (left < 0) != (right < 0) else 1)
                        put(f"{a.destination[0]}{int(a.destination[1:]) + 1}", left - value * right)
                    put(a.destination, value)
                elif isinstance(a, RegisterStep):
                    put(a.destination, word(a.destination) + (1 if a.type == "increment" else -1))
                elif isinstance(a, (Bitwise, ExclusiveLogic)):
                    left, right = word(a.sa), word(a.sb)
                    value = {
                        "and": left & right,
                        "or": left | right,
                        "xor": left ^ right,
                        "xnr": ~(left ^ right),
                    }[a.operation]
                    put(a.destination, value)
                elif isinstance(a, WordConversion):
                    if a.operation == "to_bcd":
                        assert isinstance(a.source, int)
                        value = int(str(a.source), 16)
                    else:
                        assert isinstance(a.source, str)
                        digits = f"{word(a.source):04x}"
                        if any(c not in "0123456789" for c in digits):
                            raise ValueError("Invalid BCD source; error flags are not modeled")
                        value = int(digits)
                    put(a.destination, value)
                elif isinstance(a, ProcessFunction):
                    value = (
                        a.source & 0xFFFF
                        if isinstance(a.source, int)
                        else word(a.operand("source"))
                    )
                    put(a.operand("destination"), ~value if a.type == "move_inverse" else value)
                continue
            elif n.edge is not None:
                current = bool(state.get(n.edge.input, False))
                power = (
                    (current and not previous[i])
                    if n.edge.kind == "rising"
                    else (previous[i] and not current)
                )
                previous[i] = current
            else:
                power = evaluate(rung_expressions[i], state)
            coils(n.coils, power)
        trace.append(dict(state))
    return trace


def simulation_capabilities() -> dict[str, Any]:
    return {
        "scope": MODEL_SCOPE,
        "actions": [
            "arithmetic",
            "increment",
            "decrement",
            "bitwise",
            "exclusive_logic",
            "compare",
            "zone_compare",
            "comparison_chain",
            "comparison_move",
            "comparison_select",
            "weekly_window",
            "weekly_schedule",
            "table_call",
            "return",
            "program_end",
            "difu",
            "difd",
            "accumulative_timer",
            "word_conversion",
            *sorted(SUPPORTED_PROCESS),
        ],
        "word_operands": "direct R/D only",
        "max_scans": 256,
        "unsupported_behavior": "Explicit error before execution; no success or partial trace",
    }
