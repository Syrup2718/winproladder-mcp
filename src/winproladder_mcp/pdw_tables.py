"""PDW table framing; complex table buffers remain opaque, never guessed."""

import hashlib
import struct
from typing import Any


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
        for _ in range(2):
            if pos + 4 > len(payload):
                raise ValueError("Truncated PDW table buffer length")
            length = int.from_bytes(payload[pos : pos + 4], "little")
            pos += 4
            if pos + length > len(payload):
                raise ValueError("Truncated PDW table buffer")
            data = payload[pos : pos + length]
            pos += length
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
        return {
            "name": strings[0].decode("cp950"),
            "comment": strings[1].decode("cp950"),
            "start_ref": strings[2].decode("ascii"),
            "type_code": kind,
            "flags_raw": flags,
            "data_interpretation": "general_connection_commands"
            if connection_table
            else "modbus_commands"
            if buffers and "commands" in buffers[0]
            else "opaque",
            "requested_words": requested,
            "capacity_words": capacity,
            "buffers": buffers,
            "representation": "modern",
            "checksum": "not_verified",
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
    from .registers import register_span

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
