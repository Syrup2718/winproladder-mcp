"""Explain supported networks and expose incomplete analysis explicitly."""

from typing import Any

from .floating import float_source_reads, float_span
from .ir import (
    PID,
    AccumulativeTimer,
    AnalogConversion,
    Arithmetic,
    BitAccess,
    Bitwise,
    BreakLoop,
    Compare,
    ComparisonMove,
    ComparisonSelect,
    Differential,
    Divide48,
    ExclusiveLogic,
    FloatCompare,
    FloatOperation,
    FloatZoneCompare,
    ForLoop,
    HighSpeedCounter,
    ImmediateIO,
    IntegerFunction,
    LinearConversion,
    MasterControl,
    MasterEnd,
    ModbusMaster,
    Network,
    NextLoop,
    PeripheralIO,
    PIDControl,
    ProcessFunction,
    ProgramControl,
    RegisterOr,
    RegisterStep,
    SampleCall,
    SampleFlow,
    SumWords,
    TableCall,
    TemperatureControl,
    Timer,
    UpDownCounter,
    Watchdog,
    WeeklySchedule,
    WeeklyWindow,
    WordConversion,
    ZoneCompare,
    comparison_reads,
    network_coils,
    network_expression,
)
from .logic import contacts, expression_text, parse_expression
from .peripheral import peripheral_words
from .registers import register_span, word_references


def describe(network: Network) -> str:
    if isinstance(network.action, (ProgramControl, TableCall)):
        return f"Native program control: {network.action.model_dump()}"
    if isinstance(network.action, ModbusMaster):
        return f"FUN150 Modbus master: {network.action.model_dump()}"
    if isinstance(network.action, PIDControl):
        return f"Connected native PID/control: {network.action.model_dump()}"
    if isinstance(network.action, ComparisonMove):
        return f"Comparison contacts enable MOV: {network.action.model_dump()}"
    if isinstance(network.action, WeeklySchedule):
        return f"Seven day-specific schedule windows: {network.action.model_dump()}"
    if isinstance(network.action, ComparisonSelect):
        selection = network.action
        return (
            f"Native comparison selection: {selection.selector}={selection.forced_value} OR "
            f"({selection.selector}={selection.gated_value} AND {selection.gate})"
        )
    if isinstance(network.action, WeeklyWindow):
        w = network.action
        return (
            f"Native weekday/window: {w.weekday}=0..6 selected by {w.day_gates}; "
            f"{w.start} <= {w.clock} < {w.end}"
        )
    if isinstance(network.action, ProcessFunction):
        return f"Native {network.action.type}: {network.action.model_dump(exclude_none=True)}"
    if isinstance(
        network.action,
        (
            AnalogConversion,
            BitAccess,
            SampleFlow,
            SampleCall,
            AccumulativeTimer,
            TemperatureControl,
        ),
    ):
        return f"Native {network.action.type}: {network.action.model_dump(exclude_none=True)}"
    if isinstance(network.action, IntegerFunction):
        return f"Integer {network.action.type}: {network.action.model_dump(exclude_none=True)}"
    if isinstance(network.action, (Watchdog, HighSpeedCounter, Divide48, SumWords, PID)):
        return f"Native {network.action.type}: {network.action.model_dump(exclude_none=True)}"

    if isinstance(network.action, PeripheralIO):
        return f"Peripheral {network.action.type}: {network.action.model_dump(exclude_none=True)}"
    if isinstance(network.action, ImmediateIO):
        immediate = network.action
        return (
            f"FUN74 IMDIO: refresh {immediate.start} + {immediate.count} points; "
            f"EN={immediate.enable}"
        )
    if isinstance(network.action, FloatCompare):
        fc = network.action
        return f"FUN206 FCMP: Sa={fc.sa}, Sb={fc.sb}; EN={fc.enable}"
    if isinstance(network.action, FloatZoneCompare):
        fz = network.action
        return f"FUN207 FZCP: S={fz.source}, Su={fz.upper}, Sl={fz.lower}; EN={fz.enable}"
    if network.comparison_chain:
        conditions = " AND ".join(f"{c.sa} {c.operation} {c.sb}" for c in network.comparison_chain)
        outputs = ", ".join(f"{c.mode} {c.device}{c.address}" for c in network.coils)
        return f"Signed 16-bit comparison contacts: {conditions} -> {outputs}"
    if isinstance(network.action, FloatOperation):
        fp = network.action
        if fp.operation == "pow":
            return (
                f"FUN217 FPOW: Sx(base)={fp.sb} ** Sy(exponent)={fp.sa} -> {fp.destination}; "
                f"EN={fp.enable}; ERR={fp.error}"
            )
        if fp.operation in {"neg", "abs"}:
            return (
                f"Float {fp.operation}: in-place read/write {fp.destination} (2 words); "
                f"EN={fp.enable}"
            )
        return (
            f"Float {fp.operation}: Sa={fp.sa}, Sb={fp.sb}, D={fp.destination}; "
            f"source_words={fp.source_words}, destination_words={fp.destination_words}; "
            f"EN={fp.enable}"
        )
    if isinstance(network.action, ExclusiveLogic):
        word_action = network.action
        return (
            f"FUN{35 if word_action.operation == 'xor' else 36} {word_action.operation.upper()}: "
            + (
                f"Sa={word_action.sa}, Sb={word_action.sb}, D={word_action.destination}; "
                f"EN={word_action.enable}"
            )
        )
    if isinstance(network.action, WordConversion):
        conversion_action = network.action
        return (
            f"{conversion_action.operation}: S={conversion_action.source}, "
            f"D={conversion_action.destination}; EN={conversion_action.enable}"
        )
    if isinstance(network.action, ZoneCompare):
        z = network.action
        return f"FUN37 ZNCMP: S={z.source}, Su={z.upper}, Sl={z.lower}; EN={z.enable}; " + (
            f"INZ={[f'{c.device}{c.address}' for c in z.within]}, "
            f"S>U={[f'{c.device}{c.address}' for c in z.above]}, "
            f"S<L={[f'{c.device}{c.address}' for c in z.below]}"
        )
    if isinstance(network.action, MasterControl):
        return f"FUN00 MC {network.action.number}; EN/={network.action.enable}; 1 permits execution"
    if isinstance(network.action, MasterEnd):
        return f"FUN01 MCE {network.action.number}"
    if isinstance(network.action, Differential):
        pulse = network.action
        return f"{pulse.type.upper()}: TG={pulse.trigger} -> {pulse.destination}"
    if isinstance(network.action, UpDownCounter):
        u = network.action
        return f"07P.UDCTR: CV={u.cv}, PV={u.preset}; PLS={u.pulse}, U/D={u.up}, CLR={u.clear}"
    if isinstance(network.action, RegisterStep):
        step = network.action
        return (
            f"FUN{15 if step.type == 'increment' else 16} {step.type}: "
            f"D={step.destination}; EN={step.enable}"
        )
    if isinstance(network.action, Bitwise):
        bitwise = network.action
        return (
            f"16-bit {bitwise.operation.upper()}: Sa={bitwise.sa}, Sb={bitwise.sb}, "
            f"D={bitwise.destination}; EN={bitwise.enable}"
        )
    if isinstance(network.action, Compare):
        compare = network.action
        outputs = "; ".join(
            f"{label} -> {','.join(f'{c.device}{c.address}' for c in coils) or 'unconnected'}"
            for label, coils in [
                ("a=b", compare.equal),
                ("a>b", compare.greater),
                ("a<b", compare.less),
            ]
        )
        return (
            f"FUN17 CMP: Sa={compare.sa}, Sb={compare.sb}; EN={compare.enable}; "
            f"U/S={compare.unsigned_when}; {outputs}"
        )
    if isinstance(network.action, Arithmetic):
        arithmetic = network.action
        writes = sorted(register_span(arithmetic.destination, arithmetic.destination_words))
        return (
            f"16-bit {arithmetic.operation.upper()}: Sa={arithmetic.sa}, Sb={arithmetic.sb}, "
            f"D={arithmetic.destination}; writes={','.join(writes)}; "
            f"EN={arithmetic.enable}, U/S={arithmetic.unsigned_when} (FALSE=signed, TRUE=unsigned)"
        )
    if isinstance(network.action, LinearConversion):
        conversion = network.action
        return (
            f"FUN33 LCNV: Md={conversion.mode}, S={conversion.source}, Ts={conversion.table}, "
            f"D={conversion.destination}, L={conversion.length}; "
            f"table_words={conversion.table_words}; EN={conversion.enable}"
        )
    if isinstance(network.action, RegisterOr):
        a = network.action
        return f"16-bit OR R{a.sa}, R{a.sb} -> R{a.destination}; EN={a.enable}"
    if isinstance(network.action, ForLoop):
        return f"FOR {network.action.count} iterations"
    if isinstance(network.action, NextLoop):
        return "NEXT"
    if isinstance(network.action, BreakLoop):
        return f"BREAK; EN={network.action.enable}"
    if network.empty:
        return "Empty network"
    outputs = ", ".join(
        (c.mode + " " if c.mode != "normal" else "inverted " if c.inverted else "")
        + f"{c.device}{c.address}"
        for c in network.coils
    )
    if network.edge is not None:
        return f"Native {network.edge.kind} edge {network.edge.input} -> {outputs}"
    if isinstance(network.block, Timer):
        block = network.block
        return (
            f"Timer T{block.address}: assumed base={block.time_base}, "
            f"preset={block.preset} ticks, "
            + (
                f"nominal_duration={block.preset * block.base_ms} ms, "
                if isinstance(block.preset, int)
                and (block.address < 50 or block.time_base != "0.01s")
                else ""
            )
            + f"EN={block.enable}"
            + (f"; TUP -> {outputs}" if outputs else "; TUP unconnected")
        )
    if network.block is not None:
        counter = network.block
        return (
            f"Counter C{counter.address}: preset={counter.preset}, "
            f"PLS={counter.pulse}, CLR={counter.clear}; "
            + (f"CUP -> {outputs}" if outputs else "CUP unconnected")
        )
    return f"{expression_text(network_expression(network))} -> {outputs}"


def timer_settings(networks: list[tuple[int, Network | None]]) -> dict[str, Any] | None:
    """Keep preset counts separate from milliseconds and disclose the profile assumption.

    The supported LDR timer payload contains a preset, not a verified destination
    project's timer allocation. Do not present inferred timing as measured runtime.
    """
    accumulative = [
        {
            "network_index": index,
            "cv": network.action.cv,
            "pv_register": network.action.pv,
            "time_base_ms": network.action.unit_ms,
            "nominal_duration_ms": None,
            "behavior": "EN=0 clears CV; EN=1/TIM=0 retains CV; EN=1/TIM=1 counts",
            "runtime_verified": False,
        }
        for index, network in networks
        if network is not None and isinstance(network.action, AccumulativeTimer)
    ]
    timers = [
        {
            "network_index": index,
            "device": f"T{network.block.address}",
            "preset_ticks": network.block.preset if isinstance(network.block.preset, int) else None,
            "preset_register": network.block.preset
            if isinstance(network.block.preset, str)
            else None,
            "assumed_time_base_ms": network.block.base_ms
            if network.block.address < 50 or network.block.time_base != "0.01s"
            else None,
            "nominal_duration_ms": network.block.preset * network.block.base_ms
            if isinstance(network.block.preset, int)
            and (network.block.address < 50 or network.block.time_base != "0.01s")
            else None,
        }
        for index, network in networks
        if network is not None and isinstance(network.block, Timer)
    ]
    if not accumulative and not timers:
        return None
    return {
        "configuration_verified": False,
        "scope": "Uses declared .01S/.1S/1S time bases; default T0..T49 assumes .01S (10 ms); "
        "destination project configuration is not verified from this LDR.",
        "formula": "nominal_duration_ms = preset_ticks * time_base_ms",
        "accumulative_timers": accumulative,
        "timers": timers,
    }


def device_references(networks: list[tuple[int, Network | None]]) -> dict[str, Any]:
    references: dict[str, dict[str, list[int]]] = {}
    unknown = []
    for index, network in networks:
        if network is None:
            unknown.append(index)
            continue
        if isinstance(
            network.action,
            (
                RegisterOr,
                BreakLoop,
                LinearConversion,
                PID,
                Divide48,
                HighSpeedCounter,
                IntegerFunction,
                SumWords,
                Watchdog,
                AnalogConversion,
                BitAccess,
                Arithmetic,
                RegisterStep,
                Bitwise,
                Compare,
                MasterControl,
                FloatOperation,
                ImmediateIO,
                PeripheralIO,
                FloatCompare,
                FloatZoneCompare,
                ExclusiveLogic,
                WordConversion,
                ZoneCompare,
            ),
        ):
            reads = contacts(parse_expression(network.action.enable))
            if isinstance(network.action, PeripheralIO):
                per = network.action
                reads |= per.input_devices() | per.work_devices()
                if per.source:
                    reads |= peripheral_words(per.source)
                if per.type in {"tkey", "hkey"}:
                    reads |= per.destination_devices()
            if isinstance(network.action, ImmediateIO):
                reads |= network.action.devices()
            if isinstance(network.action, FloatOperation):
                if network.action.operation in {"neg", "abs"}:
                    reads |= float_span(network.action.destination, 2)
                if isinstance(network.action.sa, str):
                    reads |= float_span(network.action.sa, network.action.source_words)
                if network.action.sb is not None:
                    reads |= float_source_reads(network.action.sb)
            elif isinstance(network.action, FloatCompare):
                reads |= float_source_reads(network.action.sa) | float_source_reads(
                    network.action.sb
                )
            elif isinstance(network.action, FloatZoneCompare):
                reads |= float_span(network.action.source, 2)
                reads |= float_source_reads(network.action.upper)
                reads |= float_source_reads(network.action.lower)
            elif isinstance(network.action, ExclusiveLogic):
                reads |= word_references(network.action.sa) | word_references(network.action.sb)
            elif isinstance(network.action, WordConversion):
                if isinstance(network.action.source, str):
                    reads |= word_references(network.action.source)
            elif isinstance(network.action, ZoneCompare):
                reads.add(network.action.source)
            elif isinstance(network.action, RegisterOr):
                reads |= {f"R{network.action.sa}", f"R{network.action.sb}"}
            elif isinstance(network.action, LinearConversion):
                reads |= register_span(network.action.source, network.action.length)
                reads |= register_span(network.action.table, network.action.table_words)
            elif isinstance(network.action, Arithmetic):
                reads |= {network.action.sa}
                if isinstance(network.action.sb, str):
                    reads.add(network.action.sb)
                reads |= contacts(parse_expression(network.action.unsigned_when))
            elif isinstance(network.action, RegisterStep):
                reads.add(network.action.destination)
            elif isinstance(network.action, (Bitwise, Compare)):
                reads |= {network.action.sa, network.action.sb}
                if isinstance(network.action, Compare):
                    reads |= contacts(parse_expression(network.action.unsigned_when))
        elif isinstance(network.action, TableCall):
            reads = register_span(network.action.source, network.action.length)
        elif isinstance(network.action, ModbusMaster):
            mbus = network.action
            reads = (
                {mbus.source}
                | set().union(
                    *(
                        contacts(parse_expression(expr))
                        for expr in (mbus.enable, mbus.pause, mbus.abort)
                    )
                )
                | register_span(mbus.work, 8)
            )
        elif isinstance(network.action, PIDControl):
            pid_control = network.action
            reads = {
                pid_control.mode_register,
                pid_control.running,
                pid_control.interval,
                pid_control.command,
            }
            reads |= (
                register_span(pid_control.setting, 8)
                | register_span(pid_control.parameters, 7)
                | register_span(pid_control.work, 5)
            )
        elif isinstance(network.action, WeeklySchedule):
            reads = comparison_reads(network)
        elif isinstance(network.action, ComparisonMove):
            reads = comparison_reads(network)
            if isinstance(network.action.source, str):
                reads.add(network.action.source)
        elif isinstance(network.action, (ComparisonSelect, WeeklyWindow)):
            gates = (
                [network.action.gate]
                if isinstance(network.action, ComparisonSelect)
                else network.action.day_gates
            )
            if (
                isinstance(network.action, ComparisonSelect)
                and network.action.off_delay is not None
            ):
                gates.extend(
                    [
                        network.action.off_delay,
                        f"{network.action.result.device}{network.action.result.address}",
                    ]
                )
            reads = comparison_reads(network) | set(gates)
        elif network.comparison_chain:
            reads = comparison_reads(network)
        elif network.action is not None:
            if isinstance(network.action, Differential):
                reads = contacts(parse_expression(network.action.trigger))
            elif isinstance(network.action, UpDownCounter):
                u = network.action
                reads = {u.cv} | set().union(
                    *(contacts(parse_expression(e)) for e in (u.pulse, u.up, u.clear))
                )
            else:
                reads = set()
        elif isinstance(network.block, Timer):
            reads = contacts(parse_expression(network.block.enable)) | comparison_reads(network)
            if isinstance(network.block.preset, str):
                reads.add(network.block.preset)
        elif network.block is not None:
            reads = contacts(parse_expression(network.block.pulse)) | contacts(
                parse_expression(network.block.clear)
            )
        elif network.edge is not None:
            reads = {network.edge.input}
        else:
            reads = contacts(network_expression(network)) if not network.empty else set()
        if isinstance(network.action, (Watchdog, HighSpeedCounter, Divide48, SumWords, PID)):
            from .layout import expressions

            reads = set().union(*(contacts(expr) for expr in expressions(network)))
            a16 = network.action
            if isinstance(a16, Divide48):
                reads |= register_span(a16.sa, 3) | register_span(a16.sb, 3)
            elif isinstance(a16, SumWords):
                reads |= register_span(a16.source, a16.count)
            elif isinstance(a16, PID):
                reads |= (
                    register_span(a16.setting, 8)
                    | register_span(a16.parameters, 7)
                    | a16.work_devices()
                    | {a16.destination, "D4005"}
                )
                if isinstance(a16.interval, str):
                    reads.add(a16.interval)
            elif isinstance(a16, HighSpeedCounter) and a16.type == "hsctr":
                reads.add(f"{a16.counter}.CV")
        if isinstance(network.action, IntegerFunction):
            reads = (
                contacts(parse_expression(network.action.enable)) | network.action.source_devices()
            )
        if isinstance(network.action, (AnalogConversion, BitAccess)):
            from .layout import expressions

            reads = set().union(*(contacts(e) for e in expressions(network)))
            if isinstance(network.action, AnalogConversion):
                reads |= network.action.source_devices()
            else:
                reads.add(network.action.word)
                if network.action.type == "bitrd":
                    reads.add("M1919")
        if isinstance(network.action, (AccumulativeTimer, TemperatureControl)):
            from .layout import expressions

            reads = set().union(*(contacts(e) for e in expressions(network)))
            if isinstance(network.action, AccumulativeTimer):
                reads |= {network.action.cv, network.action.pv}
            else:
                reads |= network.action.source_devices() | network.action.work_devices()
                # Conservative references across the supplied FBs/FB manual editions.
                reads |= {f"R{i}" for i in [4003, 4004, 4005, 4006, 4007, 4008, 4012, 4013]}
        if isinstance(network.action, ProcessFunction):
            from .layout import expressions

            reads = set().union(*(contacts(e) for e in expressions(network)))
            reads |= network.action.source_devices() | network.action.work_devices()
            if network.action.type == "ramp":
                reads |= {network.action.operand("timer"), network.action.operand("destination")}
        writes = {f"{c.device}{c.address}" for c in network_coils(network)}
        if isinstance(network.action, ProcessFunction):
            writes |= network.action.destination_devices()
        if isinstance(network.action, AccumulativeTimer):
            writes.add(network.action.cv)
        elif isinstance(network.action, TemperatureControl):
            writes |= network.action.destination_devices() | network.action.output_devices()
        if isinstance(network.action, AnalogConversion):
            writes |= network.action.destination_devices()
        elif isinstance(network.action, BitAccess) and network.action.type == "bitwr":
            writes.add(network.action.word)
        if isinstance(network.action, IntegerFunction):
            writes |= network.action.destination_devices()
        if isinstance(network.action, Divide48):
            writes |= register_span(network.action.destination, 3, writable=True)
        elif isinstance(network.action, SumWords):
            writes.add(network.action.destination)
        elif isinstance(network.action, PID):
            writes |= {network.action.destination} | network.action.work_devices()
        elif isinstance(network.action, HighSpeedCounter):
            writes |= (
                {"R4096", "R4097"}
                if network.action.type == "hsctr"
                else {"R4098", "R4099", f"{network.action.counter}.PV"}
            )
        elif isinstance(network.action, Watchdog):
            writes.add("WDT.setting" if network.action.type == "wdt" else "WDT.elapsed")
        if isinstance(network.action, TableCall):
            writes |= register_span(
                network.action.destination, network.action.length, writable=True
            )
        if isinstance(network.action, ModbusMaster):
            writes |= register_span(network.action.work, 8, writable=True)
        if isinstance(network.action, PIDControl):
            pid_control = network.action
            writes |= {pid_control.destination, pid_control.command, pid_control.output}
            writes |= (
                register_span(pid_control.setting, 8)
                | register_span(pid_control.parameters, 7)
                | register_span(pid_control.work, 5)
            )
        if isinstance(network.action, ComparisonMove):
            writes.add(network.action.destination)
        if isinstance(network.action, PeripheralIO):
            per = network.action
            writes |= per.output_devices() | per.destination_devices() | per.work_devices()
        if isinstance(network.action, FloatOperation):
            writes |= float_span(network.action.destination, network.action.destination_words)
        elif isinstance(network.action, (ExclusiveLogic, WordConversion)):
            writes |= word_references(network.action.destination)
        elif isinstance(network.action, RegisterOr):
            writes.add(f"R{network.action.destination}")
        elif isinstance(network.action, LinearConversion):
            writes |= register_span(
                network.action.destination, network.action.length, writable=True
            )
        elif isinstance(network.action, Arithmetic):
            writes |= register_span(
                network.action.destination, network.action.destination_words, writable=True
            )
        elif isinstance(network.action, (RegisterStep, Bitwise)):
            writes.add(network.action.destination)
        elif isinstance(network.action, UpDownCounter):
            writes.add(network.action.cv)
        if isinstance(network.action, ImmediateIO) and network.action.start.startswith("Y"):
            writes |= network.action.devices()
        if network.block is not None:
            family = "T" if isinstance(network.block, Timer) else "C"
            writes.add(f"{family}{network.block.address}")
        for kind, devices in [("reads", reads), ("writes", writes)]:
            for device in sorted(devices):
                references.setdefault(device, {"reads": [], "writes": []})[kind].append(index)
    uncertain = [
        i
        for i, n in networks
        if n is not None and isinstance(n.action, IntegerFunction) and n.action.type == "crc16"
    ]
    process_uncertain = [
        i
        for i, n in networks
        if n is not None and isinstance(n.action, ProcessFunction) and n.action.type == "ascwr"
    ]
    display_uncertain = [
        i
        for i, n in networks
        if n is not None
        and isinstance(n.action, ProcessFunction)
        and n.action.type == "text_display"
    ]
    memory_uncertain = [
        i
        for i, n in networks
        if n is not None
        and isinstance(n.action, ProcessFunction)
        and n.action.type
        in {"file_register", "memory_pack_write", "memory_pack_read", "system_status"}
    ]
    thermal_uncertain = [
        i for i, n in networks if n is not None and isinstance(n.action, TemperatureControl)
    ]
    return {
        "reference_uncertainties": [
            {
                "network": i,
                "reason": "CRC16 MD=1 is reserved in "
                "the supplied manual; spans conservatively use MD=0 rules",
            }
            for i in uncertain
        ]
        + [
            {
                "network": i,
                "reason": "TPCTL temperature source requires PLC temperature "
                "planning or runtime R4003/R4004; actual temperature registers unresolved",
            }
            for i in thermal_uncertain
        ]
        + [
            {
                "network": i,
                "reason": "ASCWR MD=1 is reserved in manual 7-87; "
                "ASCII file length/embedded operands unresolved. Only S start and Pt8 "
                "conservative work span tracked, not a complete device-reference analysis",
            }
            for i in process_uncertain
        ]
        + [
            {"network": i, "reason": "TDSP dynamic Ns/Nl footprint unknown; decode-only anchor"}
            for i in display_uncertain
        ]
        + [
            {
                "network": i,
                "reason": "Memory-pack external state is not enumerated; "
                "RWFR file references and STAT destination references are conservative bank spans, "
                "not actual runtime pointer/hardware footprints.",
            }
            for i in memory_uncertain
        ],
        "devices": dict(sorted(references.items())),
        "complete": not unknown
        and not uncertain
        and not thermal_uncertain
        and not process_uncertain
        and not display_uncertain
        and not memory_uncertain,
        "opaque_networks": unknown,
        "multiple_writers": {d: v["writes"] for d, v in references.items() if len(v["writes"]) > 1},
        "note": "Decoded structural references only, not control-flow reachability. "
        "MLC/MEAN register lengths use maximum possible spans. "
        "T/C block writes denote device state, not raw registers.",
    }
