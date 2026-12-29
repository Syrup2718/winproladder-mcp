"""Fixed-address program edits on a verified populated PDW layout."""

from collections.abc import Sequence
from functools import cache

from .ir import Network, SampleCall, SampleFlow, TableCall, compile_network, decode_network
from .ldr import FOOTER
from .pdw import SIZE
from .pdw_analysis import exported_networks
from .pdw_project import (
    MAX_PROGRAM,
    SECOND_SIZE,
    Project,
    Record,
    label_symbol,
    parse,
    record,
    text_bytes,
    unit,
    weekday_call_directory,
    word_sum,
    xor,
)


def edit_main_section(
    project: Project,
    section: str,
    export: list[bytes],
    first: int,
    count: int,
    replacement: Sequence[Network],
    routines: Sequence[Sequence[Network]],
) -> tuple[bytes, list[tuple[int, Network]]]:
    """Replace verified networks in place and append named, typed subprograms."""
    main_end = int.from_bytes(project.plain[0x10C:0x10E], "little")
    end = 0x200 + len(project.program)
    original_calls = weekday_call_directory(project)
    if project.inspection_warnings or original_calls is None or main_end >= end:
        raise ValueError(
            "A clean populated project with a verified native CALL directory is required"
        )
    if any(
        row.tag
        not in {0x1001, 0x1002, 0x1003, 0x1004, 0x1005, 0x1014, 0x1015, 0x1040, 0x1042, 0x1050}
        for row in project.records
    ):
        raise ValueError("Cannot edit a project containing unknown PDW record types")
    units = project.describe()["units"]
    candidates = [u for u in units if u["name"] == section and u["region"] == "main"]
    if len(candidates) != 1:
        raise ValueError("The edit must name one existing main PDW section")
    start, stop = candidates[0]["address"], candidates[0]["end_address"]
    boundaries = exported_networks(
        project.plain[start:stop], start, export, {call["call_address"] for call in original_calls}
    )
    if first < 0 or count < 1 or first + count > len(export):
        raise ValueError("The edit must select a nonempty range of LDR network indexes")
    selected = boundaries[first : first + count]
    begin, limit = start + selected[0][0], start + selected[-1][1]
    if any(begin <= call["call_address"] < limit for call in original_calls):
        raise ValueError("Cannot replace an original native CALL")
    if any(network is None for _, _, network in selected):
        raise ValueError("Cannot replace an opaque native network")

    old_bottom = int.from_bytes(project.plain[0x114:0x116], "little") - 0xA000
    slots: dict[str, int] = {}
    labels = {call["symbol"].casefold() for call in original_calls}
    unit_names = {u["name"].casefold() for u in units}
    for routine in routines:
        label = routine[0].action if len(routine) >= 2 else None
        trailer = routine[-1].action if len(routine) >= 2 else None
        if (
            not isinstance(label, SampleFlow)
            or label.type != "lbl"
            or (trailer is None or trailer.type != "return")
        ):
            raise ValueError("Each appended routine must begin with LBL and end with RETURN")
        name = label.target.casefold()
        if name in labels or name in unit_names:
            raise ValueError("Appended routine conflicts with an existing label or unit")
        labels.add(name)
        slots[label.target] = 0xA000 + old_bottom - 2 * (len(slots) + 1)
    if slots and min(slots.values()) < 0xA000:
        raise ValueError("Not enough free PDW CALL directory slots")

    emitted: list[tuple[int, Network]] = []
    comments: list[Record] = []
    call_graph: dict[str, set[str]] = {"": set(), **{name: set() for name in slots}}

    def emit(networks: Sequence[Network], address: int, owner: str) -> bytes:
        output = bytearray()
        for index, network in enumerate(networks):
            action = network.action
            if isinstance(action, (SampleCall, TableCall)):
                if action.target not in slots:
                    raise ValueError("New CALLs must target an appended routine")
                if isinstance(action, TableCall) and action.length <= 2:
                    raise ValueError("Use MOV plus direct CALL for one or two words")
                if isinstance(action, SampleCall) and action.relocation is None:
                    raise ValueError("New direct CALLs require an explicit slot for linking")
                if isinstance(action, SampleCall) and action.guard and owner:
                    raise ValueError("Linked equality CALLs are supported in main sections only")
                call_graph[owner].add(action.target)
                network = network.model_copy(
                    update={
                        "action": action.model_copy(update={"relocation": slots[action.target]})
                    }
                )
            elif action is not None:
                boundary = owner and (
                    (index == 0 and action.type == "lbl")
                    or (index == len(networks) - 1 and action.type == "return")
                )
                if not boundary and action.type in {
                    "jmp",
                    "lbl",
                    "return",
                    "call",
                    "for",
                    "next",
                    "break",
                    "program_end",
                    "mc",
                    "mce",
                }:
                    raise ValueError("Unverified control flow in local PDW edit")
            offset = address + len(output)
            emitted.append((offset, network))
            if network.comment:
                note = text_bytes(network.comment)
                comments.append(
                    record(
                        0x1002,
                        offset.to_bytes(2, "little") + len(note).to_bytes(2, "little") + note,
                    )
                )
            output.extend(compile_network(network))
        return bytes(output)

    patch = emit(replacement, begin, "")
    if len(patch) > limit - begin:
        raise ValueError("Replacement exceeds its fixed PDW program span")
    # Existing code and original call targets never move. Fill unused words with native
    # empty networks so downstream absolute addresses and section tails stay unchanged.
    patch += compile_network(Network(empty=True)) * ((limit - begin - len(patch)) // 2)
    addresses: dict[str, int] = {}
    extra = bytearray()
    for name, routine in zip(slots, routines, strict=True):
        address = end + len(extra)
        addresses[name] = address
        extra.extend(emit(routine, address, name))

    reachable: set[str] = set()
    visiting: set[str] = set()

    @cache
    def depth(name: str) -> int:
        if name in visiting or len(visiting) > 8:
            raise ValueError("Recursive or too deeply nested appended PDW routines")
        visiting.add(name)
        level = 1 + max((depth(target) for target in call_graph[name]), default=0)
        visiting.remove(name)
        reachable.add(name)
        return level

    if depth("") > 9 or reachable != {"", *slots}:
        raise ValueError("All appended routines must be reachable from the replacement")
    if extra:
        extra.extend(compile_network(Network(empty=True)))
    program = project.plain[0x200:begin] + patch + project.plain[limit:end] + extra
    length = len(program) - 2
    if length > MAX_PROGRAM:
        raise ValueError("Edited program exceeds the supported PDW program extent")
    plain = bytearray(project.plain)
    plain[0x200:] = program + b"\xff" * (SIZE - 0x200 - len(program))
    count_words = length // 2
    plain[0x106:0x10A] = count_words.to_bytes(2, "little") + (0x4EFF - count_words).to_bytes(
        2, "little"
    )
    plain[0x10E:0x110] = (0x200 + len(program)).to_bytes(2, "little")
    secondary = bytearray(project.secondary)
    if slots:
        plain[0x114:0x116] = min(slots.values()).to_bytes(2, "little")
    for name, slot in slots.items():
        pos = slot - 0xA000
        if secondary[pos : pos + 2] != b"\xff\xff":
            raise ValueError("New routine would overwrite occupied secondary memory")
        secondary[pos : pos + 2] = addresses[name].to_bytes(2, "little")
    plain[0xC8:0xCA] = ((word_sum(plain[0x100:0x200]) - 24) & 65535).to_bytes(2, "little")
    plain[0xCA:0xCC] = (word_sum(program) & 65535).to_bytes(2, "little")

    records = [r for r in project.records if r.tag not in {0x1001, 0x1002}]
    units_out = [r for r in project.records if r.tag == 0x1001]
    units_out.extend(unit(address, name) for name, address in addresses.items())
    comments.extend(
        r
        for r in project.records
        if r.tag == 0x1002 and not begin <= int.from_bytes(r.payload[:2], "little") < limit
    )
    comments.sort(key=lambda r: int.from_bytes(r.payload[:2], "little"))
    raw = bytearray(project.raw[: project.tail_start])
    memory = project.memory_start
    raw[memory : memory + SIZE] = xor(bytes(plain), project.mask)
    second = memory + SIZE + 4
    raw[second : second + SECOND_SIZE] = xor(bytes(secondary), project.secondary_mask)
    result = bytes(raw) + b"".join(r.encode() for r in [*units_out, *comments, *records]) + FOOTER

    checked = parse(result, inspection=True)
    if checked.inspection_warnings or checked.plain != plain or checked.secondary != secondary:
        raise ValueError("Edited PDW failed memory read-back")
    if [r for r in checked.records if r.tag not in {0x1001, 0x1002}] != records:
        raise ValueError("Edited PDW did not preserve project records")
    final_calls = weekday_call_directory(checked)
    if final_calls is None or any(call not in final_calls for call in original_calls):
        raise ValueError("Edited PDW did not preserve original CALL targets")
    for address, expected in emitted:
        payload = compile_network(expected)
        actual = decode_network(checked.plain[address : address + len(payload)])
        if actual is None or compile_network(actual) != payload:
            raise ValueError("Edited PDW failed emitted network decode")
        if isinstance(actual.action, (SampleCall, TableCall)):
            slot_index = slots[actual.action.target] - 0xA000
            target = int.from_bytes(checked.secondary[slot_index : slot_index + 2], "little")
            if (
                target != addresses[actual.action.target]
                or label_symbol(checked.plain[target : target + 8]) != actual.action.target
            ):
                raise ValueError("Edited PDW failed CALL relocation read-back")
    return result, emitted
