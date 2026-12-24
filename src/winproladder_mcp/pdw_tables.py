"""PDW table framing; complex table buffers remain opaque, never guessed."""

import hashlib
import struct
from typing import Any

from .register_tables import (
    RegisterTableItem,
    RegisterTableSpec,
    RegisterValueRangeError,
    decode_register_buffers,
    register_buffers,
)
from .registers import register_span


def _edit_register_words(
    payload: bytes, checksum: bytes, values: Any, *, items: Any = None, allocation_size: Any = None
) -> tuple[int, bytes, bytes]:
    decoded = read_table(0x1015, payload, checksum)
    if decoded["data_interpretation"] not in {
        "dynamic_register_words",
        "fixed_register_words",
        "invalid_register_values",
    }:
        raise ValueError("Value edits require a supported register-table template")
    if decoded["data_interpretation"] == "invalid_register_values" and items is None:
        raise ValueError("Out-of-range source cells require explicit items to correct bit widths")
    if items is None:
        if not isinstance(values, list) or not 1 <= len(values) <= 1000:
            raise ValueError("Dynamic register values require 1..1000 integers within capacity")
        previous = decoded["items"]
        items = [
            {**(previous[i] if i < len(previous) else {}), "value": value}
            for i, value in enumerate(values)
        ]
    if not isinstance(items, list) or not 1 <= len(items) <= 1000:
        raise ValueError("Register edits require 1..1000 typed items")
    checked_items = [RegisterTableItem.model_validate(item) for item in items]
    if (
        allocation_size is None
        and [item.model_dump() for item in checked_items] == decoded["items"]
    ):
        return 0x1015, payload, checksum
    if allocation_size is not None and decoded["allocation"] != "fixed":
        raise ValueError("Only fixed tables accept an explicit allocation_size correction")
    table = RegisterTableSpec.model_validate(
        {
            "name": decoded["name"],
            "comment": decoded["comment"],
            "start_ref": decoded["start_ref"],
            "allocation": decoded["allocation"],
            "allocation_size": decoded["allocation_size"]
            if allocation_size is None
            else allocation_size,
            "items": checked_items,
            "signed": decoded["signed"],
        }
    )
    _, pos = _strings(payload, 3, terminated=True)
    # Retain the exact sampled name/reference/allocation header and trailer.
    prefix = bytearray(payload[: pos + 10])
    if table.signed:
        struct.pack_into("<H", prefix, pos + 4, decoded["flags_raw"] | 0x8000)
    if allocation_size is not None:
        struct.pack_into("<HH", prefix, pos + 6, allocation_size, allocation_size)
    result = bytes(prefix)
    if (
        table.allocation == "dynamic"
        and sum(i.bits // 16 for i in table.items) > decoded["capacity_words"]
    ):
        raise ValueError("Dynamic register values exceed stored capacity")
    for buffer in register_buffers(table.items, signed=table.signed):
        result += len(buffer).to_bytes(4, "little") + buffer
    if len(result) > 65535:
        raise ValueError("Register table record exceeds 65535 bytes")
    encoded = (0x1015, result, checksum)
    if read_table(*encoded)["items"] != [item.model_dump() for item in table.items]:
        raise ValueError("Register emitted-value verification failed")
    return encoded


def _strings(payload: bytes, count: int, *, terminated: bool) -> tuple[list[bytes], int]:
    pos = 0
    result = []
    for _ in range(count):
        if pos + 2 > len(payload):
            raise ValueError("Truncated PDW table string length")
        length = int.from_bytes(payload[pos : pos + 2], "little")
        pos += 2
        if pos + length > len(payload):
            raise ValueError("Truncated PDW table string")
        value = payload[pos : pos + length]
        pos += length
        if terminated:
            if not value or value[-1] != 0:
                raise ValueError("PDW table string requires a null terminator")
            value = value[:-1]
        if b"\0" in value:
            raise ValueError("PDW table text contains an embedded null")
        value.decode("cp950", errors="strict")
        result.append(value)
    return result, pos


def read_table(tag: int, payload: bytes, checksum: bytes) -> dict[str, Any]:
    if tag == 0x1015:
        strings, pos = _strings(payload, 3, terminated=True)
        if pos + 10 > len(payload):
            raise ValueError("Truncated PDW table parameters")
        kind, flags, requested, capacity = struct.unpack_from("<IHHH", payload, pos)
        connection_table = kind == 0x20000002
        pos += 10
        buffers = []
        raw_buffers = []
        for _ in range(2):
            if pos + 4 > len(payload):
                raise ValueError("Truncated PDW table buffer length")
            length = int.from_bytes(payload[pos : pos + 4], "little")
            pos += 4
            if pos + length > len(payload):
                raise ValueError("Truncated PDW table buffer")
            data = payload[pos : pos + length]
            pos += length
            raw_buffers.append(data)
            info: dict[str, Any] = {"bytes": length, "sha256": hashlib.sha256(data).hexdigest()}
            if connection_table:
                if len(data) < 4:
                    raise ValueError("Truncated PDW connection-table buffer")
                size = int.from_bytes(data[:4], "little")
                if size != len(data) - 4 or size % 2:
                    raise ValueError("PDW connection-table buffer length mismatch")
                info["raw_word_count"] = size // 2
                info["data_sha256"] = hashlib.sha256(data[4:]).hexdigest()
                info["raw_word_preview"] = list(
                    struct.unpack(f"<{min(size // 2, 64)}H", data[4 : 4 + min(size, 128)])
                )
                if size < 2:
                    raise ValueError("Truncated PDW connection command header")
                header = int.from_bytes(data[4:6], "little")
                count = header & 255
                if size != 2 + count * 14:
                    raise ValueError("PDW connection command count does not match buffer length")
                info["command_count"] = count
                info["command_flags_raw"] = header >> 8
                info["commands_raw"] = [
                    list(struct.unpack_from("<7H", data, 6 + index * 14)) for index in range(count)
                ]
            if kind == 0xA0000080 and len(data) >= 8 and data[4] == 0x50:
                size = int.from_bytes(data[:4], "little")
                count = data[6]
                end = 8 + 14 * count
                if size != len(data) - 4 or len(data) - end not in {0, 2}:
                    raise ValueError("PDW Modbus command buffer length/count mismatch")
                rows = [list(struct.unpack_from("<7H", data, 8 + 14 * i)) for i in range(count)]
                info["command_count"] = count
                info["commands_raw"] = rows
                info["commands"] = [decode_modbus_command(row) for row in rows]
                info["reserved_header_hex"] = bytes((data[5], data[7])).hex()
                info["reserved_tail_hex"] = data[end:].hex()
            buffers.append(info)
        if pos != len(payload):
            raise ValueError("Unexpected bytes after PDW table buffers")
        register_data: dict[str, Any] = {}
        dynamic = (flags, requested) == (0x1000, 0)
        signed = flags == 0x9001
        fixed = flags in {0x1001, 0x9001} and requested == capacity and requested > 0
        if kind == 0x40 and checksum == b"\0\0" and (dynamic or fixed):
            ref = strings[2].decode("ascii")
            try:
                items = decode_register_buffers(raw_buffers, signed=signed)
            except RegisterValueRangeError as error:
                return {
                    "name": strings[0].decode("cp950"),
                    "comment": strings[1].decode("cp950"),
                    "start_ref": ref,
                    "type_code": kind,
                    "flags_raw": flags,
                    "data_interpretation": "invalid_register_values",
                    "allocation": "dynamic" if dynamic else "fixed",
                    "allocation_size": None if dynamic else requested,
                    "requested_words": requested,
                    "capacity_words": capacity,
                    "signed": signed,
                    "items": error.items,
                    "values": [item["value"] for item in error.items],
                    "value_warnings": [str(error)],
                    "buffers": buffers,
                    "representation": "modern",
                    "checksum": "not_verified",
                }
            word_count = sum(item.bits // 16 for item in items)
            RegisterTableSpec(
                name=strings[0].decode("cp950"),
                comment=strings[1].decode("cp950"),
                start_ref=ref,
                items=items,
                allocation="fixed" if signed else "dynamic",
                allocation_size=word_count if signed else None,
                signed=signed,
            )
            if dynamic and word_count > capacity:
                raise ValueError("Register values exceed stored capacity")
            address = int(ref[1:])
            entries = []
            for item in items:
                entries.append({"ref": f"R{address}", "value": item.value})
                address += item.bits // 16
            register_data = {
                "allocation": "dynamic" if dynamic else "fixed",
                "allocation_size": None if dynamic else requested,
                "allocation_valid": dynamic or requested == word_count,
                "allocation_warnings": []
                if dynamic or requested == word_count
                else [
                    f"Fixed allocation {requested} differs from serialized word count {word_count}"
                ],
                "value_encoding": "signed_int16"
                if signed
                else "signed_int16_int32_cells"
                if any(item.value < 0 for item in items)
                else "nonnegative_int16_int32",
                "signed": signed,
                "values": [item.value for item in items],
                "items": [item.model_dump() for item in items],
                "value_word_count": word_count,
                "entries": entries,
            }
        return {
            "name": strings[0].decode("cp950"),
            "comment": strings[1].decode("cp950"),
            "start_ref": strings[2].decode("ascii"),
            "type_code": kind,
            "flags_raw": flags,
            "data_interpretation": "general_connection_commands"
            if connection_table
            else f"{register_data['allocation']}_register_words"
            if register_data
            else "modbus_commands"
            if buffers and "commands" in buffers[0]
            else "opaque",
            "requested_words": requested,
            "capacity_words": capacity,
            "buffers": buffers,
            "representation": "modern",
            "checksum": "not_verified",
            **register_data,
        }
    if tag != 0x1005:
        raise ValueError("Unsupported PDW table record")
    strings, pos = _strings(payload, 2, terminated=False)
    expected = (
        sum(
            sum(len(x).to_bytes(2, "little")) + sum(b if b < 128 else b - 256 for b in x)
            for x in strings
        )
        & 65535
    )
    if checksum != expected.to_bytes(2, "little"):
        raise ValueError("PDW legacy table text checksum mismatch")
    if pos + 10 > len(payload):
        raise ValueError("Truncated PDW legacy table parameters")
    kind, mode, reference, requested, count = struct.unpack_from("<5H", payload, pos)
    pos += 10
    if len(payload) != pos + count * 2:
        raise ValueError("PDW legacy table length mismatch")
    return {
        "name": strings[0].decode("cp950"),
        "comment": strings[1].decode("cp950"),
        "kind_raw": kind,
        "mode_raw": mode,
        "reference_raw": reference,
        "requested_words": requested,
        "word_count": count,
        "data_sha256": hashlib.sha256(payload[pos:]).hexdigest(),
        "raw_word_preview": list(
            struct.unpack(f"<{min(count, 64)}H", payload[pos : pos + min(count * 2, 128)])
        ),
        "representation": "legacy",
        "checksum": "text_only_verified",
    }


def check_table_records(records: list[tuple[int, bytes, bytes]]) -> None:
    decoded = [(tag, read_table(tag, data, checksum)) for tag, data, checksum in records]
    for tag in (0x1015, 0x1005):
        names = [table["name"] for kind, table in decoded if kind == tag]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate PDW table name")
    old = {table["name"]: table for tag, table in decoded if tag == 0x1005}
    for tag, table in decoded:
        if tag != 0x1015 or table["data_interpretation"] != "general_connection_commands":
            continue
        previous = old.get(table["name"])
        if previous is None or (previous["kind_raw"], previous["mode_raw"]) != (1, 0):
            raise ValueError("PDW connection table requires its legacy representation")
        ref = table["start_ref"]
        if not ref.startswith(("R", "D")) or not ref[1:].isdigit():
            raise ValueError("Unsupported PDW connection-table storage reference")
        address = (0x4000 if ref[0] == "R" else 0x3000) + int(ref[1:])
        buffer = table["buffers"][0]
        if (
            previous["comment"] != table["comment"]
            or previous["reference_raw"] != address
            or previous["requested_words"] != table["requested_words"]
            or previous["word_count"] != buffer["raw_word_count"]
            or previous["data_sha256"] != buffer["data_sha256"]
        ):
            raise ValueError("PDW connection-table representations disagree")


def decode_modbus_command(words: list[int]) -> dict[str, Any]:
    station, command, length, master, address, slave, remote = words
    station, command, length, master, slave = (
        v & 255 for v in (station, command, length, master, slave)
    )
    if (
        station > 247
        or command not in {1, 2, 3}
        or not 1 <= length <= 125
        or master not in {12, 13}
        or slave not in {3, 4}
        or remote < 1
        or remote + length - 1 > 65535
    ):
        raise ValueError("Unsupported Modbus register transaction")
    if (
        (command != 1 and (slave != 4 or (station == 0 and command == 3)))
        or (command == 1 and station == 0)
        or (command == 3 and length != 1)
    ):
        raise ValueError("Invalid Modbus transaction direction/broadcast/length")

    ref = f"{'R' if master == 12 else 'D'}{address}"
    register_span(ref, length, writable=command == 1)
    return {
        "station": station,
        "command": command,
        "length": length,
        "master_ref": ref,
        "slave_type": slave,
        "slave_address": remote,
    }


def encode_tables(
    tables: list[dict[str, Any]], templates: list[tuple[int, bytes, bytes]] | None = None
) -> list[tuple[int, bytes, bytes]]:
    if tables and templates:
        sources = {
            read_table(tag, data, checksum)["name"]: (tag, data, checksum)
            for tag, data, checksum in templates
            if tag == 0x1015
        }
        output = []
        for table in tables:
            if isinstance(table, dict) and set(table) - {"allocation_size"} in (
                {"template_name", "values"},
                {"template_name", "items"},
            ):
                name = table["template_name"]
                if not isinstance(name, str) or name not in sources:
                    raise ValueError("Dynamic register edits require an existing template_name")
                _, payload, checksum = sources[name]
                if "allocation_size" in table and type(table["allocation_size"]) is not int:
                    raise ValueError("Explicit allocation_size correction requires an integer")
                output.append(
                    _edit_register_words(
                        payload,
                        checksum,
                        table.get("values"),
                        items=table.get("items"),
                        allocation_size=table.get("allocation_size"),
                    )
                )
                continue
            if (
                not isinstance(table, dict)
                or set(table) != {"template_name", "commands"}
                or not isinstance(table["template_name"], str)
                or table["template_name"] not in sources
            ):
                raise ValueError(
                    "Modbus table edits require template_name and commands; "
                    "general connection tables are not integer lists"
                )
            tag, payload, checksum = sources[table["template_name"]]
            decoded = read_table(tag, payload, checksum)
            if decoded["data_interpretation"] != "modbus_commands":
                raise ValueError("Only decoded Modbus register tables can be edited")
            commands = table["commands"]
            if (
                not isinstance(commands, list)
                or len(commands) != decoded["buffers"][0]["command_count"]
            ):
                raise ValueError(
                    "Modbus template edits preserve transaction count and reserved framing"
                )
            if decoded["buffers"][0]["sha256"] != decoded["buffers"][1]["sha256"]:
                raise ValueError("Modbus duplicate buffers disagree")
            rows = []
            for command in commands:
                if not isinstance(command, dict) or set(command) != {
                    "station",
                    "command",
                    "length",
                    "master_ref",
                    "slave_type",
                    "slave_address",
                }:
                    raise ValueError("Invalid Modbus transaction fields")
                ref = command["master_ref"]
                if (
                    not isinstance(ref, str)
                    or not ref.startswith(("R", "D"))
                    or not ref[1:].isdigit()
                ):
                    raise ValueError("Modbus master_ref must be a direct R/D register")
                row = [
                    command["station"],
                    command["command"],
                    command["length"],
                    12 if ref[0] == "R" else 13,
                    int(ref[1:]),
                    command["slave_type"],
                    command["slave_address"],
                ]
                if any(type(v) is not int or not 0 <= v <= 65535 for v in row):
                    raise ValueError("Modbus transaction fields must be unsigned words")
                if decode_modbus_command(row) != command:
                    raise ValueError("Modbus fields require canonical values")
                rows.append(row)
            _, pos = _strings(payload, 3, terminated=True)
            pos += 10
            result = bytearray(payload)
            for _ in range(2):
                size = int.from_bytes(payload[pos : pos + 4], "little")
                for index, row in enumerate(rows):
                    original = struct.unpack_from("<7H", payload, pos + 12 + 14 * index)
                    preserved = [
                        ((original[i] & 0xFF00) | v if i in {0, 1, 2, 3, 5} else v)
                        for i, v in enumerate(row)
                    ]
                    struct.pack_into("<7H", result, pos + 12 + 14 * index, *preserved)
                pos += 4 + size
            encoded = (tag, bytes(result), checksum)
            read_table(*encoded)
            output.append(encoded)
        return output
    if tables:
        raise ValueError(
            "PDW table creation is not implemented: type 0x20000002 is a general connection "
            "command table, not an integer-value table. Use null to preserve or [] to remove."
        )
    return []
