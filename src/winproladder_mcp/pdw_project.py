"""Variable-length PDW container and direct initialization grounded in native evidence.

Project metadata is not executable PLC logic. Unknown instructions are inspectable
as bytes, never silently copied into a newly compiled program. No private templates
or masks are included in this module.
"""

import hashlib
import re
import secrets
import struct
from bisect import bisect_right
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator, model_validator

from .component_comments import ComponentComment
from .ldr import FOOTER, MAX_SIZE
from .logic import bit_address
from .pdw import MAGIC, PERIOD, SIZE
from .pdw import TAIL_START as TAIL_START
from .pdw_modules import parse_modules
from .pdw_tables import check_table_records, encode_tables, read_table

MAX_PROGRAM = 4094  # Keep the mask-recovery region outside compiled code.
SECOND_START, SECOND_SIZE = 0xA126, 0x6100
MODEL_PROFILES = {
    "FBs-10MC": "FBs-10MC",
    "FBs-14MC": "FBs-14MC",
    "FBs-24MC": "FBs-24MC",
    "FBs-20MC": "FBs-20MC",
    "FBs-32MC": "FBs-32MC-test30",
    "FBs-40MC": "FBs-40MC-test27",
    "FBs-60MC": "FBs-60MC-test16",
    "FBs-44MN": "FBs-44MN-test13",
    "FBs-24MA": "FBs-24MA",
}
INSPECTION_MODELS = set(MODEL_PROFILES)
# shortcut: sampled FBs layouts only; extend after checking another CPU's header and defaults.
DIRECT_PROFILES = {
    profile: model for model, profile in MODEL_PROFILES.items() if model != "FBs-24MA"
}


def new_project(profile: str) -> bytes:
    """Serialize v3.32 empty-project defaults without a private template or mask."""
    if profile not in DIRECT_PROFILES:
        raise ValueError("Direct PDW generation requires a supported FBs profile")
    model = DIRECT_PROFILES[profile].encode("ascii")
    header = bytearray(256)
    header[: len(MAGIC) + 1] = MAGIC + b"\x16"
    header[128:134] = b"FB-PLC"
    header[144:156] = b"WinProladder"
    header[160 : 160 + len(model)] = model
    struct.pack_into("<H", header, 176, 0x4040)
    struct.pack_into("<H", header, 192, 330)
    name = b"Project"
    identity = struct.pack("<4H", 1, len(name), len(model), 0) + name + model
    identity_record = Record(0x1006, identity, sum(identity).to_bytes(2, "little"))

    plain = bytearray(b"\xff" * SIZE)
    plain[:8] = b"FBS40003"
    struct.pack_into("<H", plain, 0x80, 0x6944)
    struct.pack_into(
        "<16H",
        plain,
        0x100,
        0x143,
        0x40,
        0x4F00,
        0,
        0x4EFF,
        0x200,
        0x202,
        0x202,
        0xA000,
        0xA7FF,
        0xA800,
        0xA800,
        0xBFFF,
        0xC000,
        0xFFFF,
        0xFFFE,
    )
    plain[0x1B0:0x1D0] = bytes(32)
    # Native empty-project configuration, independent of the compiled program.
    for offset, value in (
        (0x1DA, 50),
        (0x1DC, 150),
        (0x1DE, 0),
        (0x1E0, 3000),
        (0x1E2, 600),
        (0x1E4, 500),
        (0x1E8, 0x288C),
        (0x1EC, 0),
        (0x1F4, 0x2F2F),
        (0x1F6, 0x2F2F),
        (0x1F8, 0x202),
        (0x1FC, 0xAA55),
        (0x1FE, 0xFF00),
    ):
        struct.pack_into("<H", plain, offset, value)
    struct.pack_into("<H", plain, 0xC8, (word_sum(plain[0x100:0x200]) - 24) & 65535)
    secondary = bytearray(b"\xff" * 0x6000)
    secondary[0x5FFE] = 0
    # Native reader XORs all 64 KiB with FATEK and a stored 256-byte seed.
    seed = secrets.token_bytes(256)
    key = b"FATEK"
    mask = bytes(seed[i % 256] ^ key[i % len(key)] for i in range(PERIOD))
    records = [unit(0x200, "MAIN"), unit(0x202, "SUB00001")]
    records += [
        Record(tag, bytes(size), b"\0\0")
        for tag, size in ((0x1050, 32528), (0x1040, 0), (0x1042, 188))
    ]
    raw = (
        bytes(header)
        + identity_record.encode()
        + bytes.fromhex("0a1800a0")
        + xor(bytes(plain), mask)
        + bytes.fromhex("0b180061")
        + xor(bytes(secondary), mask)
        + seed
        + b"\0\0"
        + b"".join(r.encode() for r in records)
        + FOOTER
    )
    parse(raw)
    return raw


def word_sum(data: bytes | bytearray) -> int:
    if len(data) % 2:
        raise ValueError("PDW word data must have even byte length")
    return sum(int.from_bytes(data[i : i + 2], "little") for i in range(0, len(data), 2)) & 65535


def text_bytes(text: str) -> bytes:
    if any(ord(c) < 32 and c not in "\r\n" for c in text) or "\x7f" in text:
        raise ValueError("PDW text allows CR/LF but no other control characters")
    try:
        data = text.encode("cp950", errors="strict")
    except UnicodeEncodeError as error:
        raise ValueError("PDW text must be representable in CP950/Big5") from error
    if len(data) > 4096:
        raise ValueError("PDW text exceeds 4096 encoded bytes")
    return data


def signed_sum(data: bytes) -> int:
    return sum(x if x < 128 else x - 256 for x in data)


class PdwSection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    network_index: int = Field(strict=True, ge=0, le=999)
    name: str = Field(min_length=1, max_length=100)
    comment: str = Field(default="", max_length=2000)
    embed_comment: StrictBool = False
    subprogram: StrictBool = False


class PdwStatusItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ref: str = Field(
        min_length=2,
        max_length=11,
        description="Device address, e.g. R300; not its value.",
    )
    column_raw: int = Field(strict=True, description="Column: 0, 3, 6 or 9.")
    row: int = Field(strict=True, ge=1, le=65535, description="One-based row; unique cell.")
    display_format: Literal["decimal", "binary", "hex", "text", "unsigned", "float"] = Field(
        default="decimal", description="Display only; no device write."
    )

    @model_validator(mode="after")
    def check(self) -> "PdwStatusItem":
        status_ref_kind(self.ref)
        if self.column_raw not in {0, 3, 6, 9}:
            raise ValueError("PDW status column must be 0, 3, 6 or 9")
        return self


class PdwStatusPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(
        min_length=1,
        max_length=100,
        description="1..100 CP950 bytes; no controls.",
    )
    items: list[PdwStatusItem] = Field(
        default_factory=list,
        max_length=1000,
        description="Monitor cells; empty page allowed.",
    )

    @field_validator("name")
    @classmethod
    def cp950_name(cls, value: str) -> str:
        data = text_bytes(value)
        if len(data) > 100 or any(ord(c) < 32 for c in value):
            raise ValueError("Status-page names require at most 100 CP950 bytes without controls")
        return value

    @model_validator(mode="after")
    def distinct_cells(self) -> "PdwStatusPage":
        cells = [(i.column_raw, i.row) for i in self.items]
        if len(set(cells)) != len(cells):
            raise ValueError("Duplicate PDW status cell")
        return self


@dataclass(frozen=True)
class Record:
    tag: int
    payload: bytes
    checksum: bytes

    def encode(self) -> bytes:
        return (
            self.tag.to_bytes(2, "little")
            + len(self.payload).to_bytes(2, "little")
            + self.payload
            + self.checksum
        )


def fields(payload: bytes, count: int) -> list[bytes]:
    result = []
    pos = 0
    for _ in range(count):
        if pos + 2 > len(payload):
            raise ValueError("Truncated PDW text field")
        length = int.from_bytes(payload[pos : pos + 2], "little")
        pos += 2
        if pos + length > len(payload):
            raise ValueError("Truncated PDW text")
        data = payload[pos : pos + length]
        data.decode("cp950", errors="strict")
        result.append(data)
        pos += length
    if pos != len(payload):
        raise ValueError("Unexpected bytes after PDW text fields")
    return result


def record_checksum(tag: int, payload: bytes) -> int | None:
    if tag == 0x1001:
        if len(payload) < 6:
            raise ValueError("Truncated PDW unit")
        a = int.from_bytes(payload[2:4], "little")
        b = int.from_bytes(payload[4:6], "little")
        if len(payload) != 6 + a + b:
            raise ValueError("PDW unit text lengths mismatch")
        payload[6 : 6 + a].decode("cp950", errors="strict")
        payload[6 + a :].decode("cp950", errors="strict")
        return (sum(payload[:6]) + signed_sum(payload[6:])) & 65535
    if tag == 0x1002:
        if len(payload) < 4 or int.from_bytes(payload[2:4], "little") != len(payload) - 4:
            raise ValueError("PDW network comment length mismatch")
        payload[4:].decode("cp950", errors="strict")
        return (sum(payload[:4]) + signed_sum(payload[4:])) & 65535
    if tag == 0x1003:
        chunks = fields(payload, 3)
        return sum(sum(len(x).to_bytes(2, "little")) + signed_sum(x) for x in chunks) & 65535
    return None


def record(tag: int, payload: bytes) -> Record:
    checksum = record_checksum(tag, payload)
    if checksum is None:
        raise ValueError("Cannot synthesize unknown PDW record")
    return Record(tag, payload, checksum.to_bytes(2, "little"))


def unit(address: int, name: str, comment: str = "") -> Record:
    a, b = text_bytes(name), text_bytes(comment)
    return record(
        0x1001,
        address.to_bytes(2, "little")
        + len(a).to_bytes(2, "little")
        + len(b).to_bytes(2, "little")
        + a
        + b,
    )


def xor(data: bytes, mask: bytes) -> bytes:
    return bytes(x ^ mask[i % PERIOD] for i, x in enumerate(data))


def project_identity(raw: bytes) -> tuple[str, int]:
    """Read the variable-length 0x1006 project identity before memory blocks."""
    if raw[0x100:0x102] != b"\x06\x10":
        raise ValueError("Unsupported PDW project identity record")
    size = int.from_bytes(raw[0x102:0x104], "little")
    payload = raw[0x104 : 0x104 + size]
    if len(payload) != size or size < 8:
        raise ValueError("Truncated PDW project identity")
    name_size = int.from_bytes(payload[2:4], "little")
    model_size = int.from_bytes(payload[4:6], "little")
    if size != 8 + name_size + model_size:
        raise ValueError("PDW project identity text lengths mismatch")
    checksum = (sum(payload[:8]) + signed_sum(payload[8:])) & 65535
    end = 0x104 + size
    if raw[end : end + 2] != checksum.to_bytes(2, "little"):
        raise ValueError("PDW project identity checksum mismatch")
    name = payload[8 : 8 + name_size].decode("cp950", errors="strict")
    if payload[8 + name_size :] != raw[160:176].rstrip(b"\0"):
        raise ValueError("PDW project identity model mismatch")
    return name, end + 6


def rename_project(raw: bytes, name: str, *, inspection: bool = False) -> bytes:
    original = parse(raw, inspection=inspection)
    _, start = project_identity(raw)
    encoded = text_bytes(name)
    if not encoded or len(encoded) > 100 or any(ord(c) < 32 for c in name):
        raise ValueError("PDW project name requires 1..100 CP950 bytes without controls")
    old_size = int.from_bytes(raw[0x102:0x104], "little")
    old = raw[0x104 : 0x104 + old_size]
    model = raw[160:176].rstrip(b"\0")
    payload = old[:2] + len(encoded).to_bytes(2, "little") + old[4:8] + encoded + model
    checksum = (sum(payload[:8]) + signed_sum(payload[8:])) & 65535
    result = (
        raw[:0x100]
        + b"\x06\x10"
        + len(payload).to_bytes(2, "little")
        + payload
        + checksum.to_bytes(2, "little")
        + raw[start - 4 :]
    )
    emitted = parse(result, inspection=inspection)
    if (emitted.plain, emitted.secondary, emitted.records) != (
        original.plain,
        original.secondary,
        original.records,
    ) or project_identity(result)[0] != name:
        raise ValueError("PDW project rename verification failed")
    return result


def rewrite_metadata(
    raw: bytes,
    name: str,
    *,
    status_pages: list[PdwStatusPage] | None = None,
    tables: list[dict[str, Any]] | None = None,
) -> bytes:
    """Edit independent metadata while retaining all stored program and memory bytes."""
    original = parse(raw, inspection=True)
    replacements = {}
    if status_pages is not None:
        replacements[frozenset({0x1014, 0x1004})] = encode_status_pages(status_pages)
    if tables is not None:
        replacements[frozenset({0x1015, 0x1005})] = [
            Record(*r)
            for r in encode_tables(
                tables,
                [
                    (r.tag, r.payload, r.checksum)
                    for r in original.records
                    if r.tag in {0x1015, 0x1005}
                ],
            )
        ]
    records = []
    inserted = set()
    for record in original.records:
        group = next((tags for tags in replacements if record.tag in tags), None)
        if group is None:
            records.append(record)
        elif group not in inserted:
            records.extend(replacements[group])
            inserted.add(group)
    for tags, replacement in replacements.items():
        if tags not in inserted:
            records.extend(replacement)
    result = raw[: original.tail_start] + b"".join(r.encode() for r in records) + FOOTER
    result = rename_project(result, name, inspection=True)
    emitted = parse(result, inspection=True)
    if (emitted.plain, emitted.secondary) != (original.plain, original.secondary):
        raise ValueError("PDW metadata edit changed stored memory")
    changed_tags = set().union(*replacements) if replacements else set()
    if [r for r in emitted.records if r.tag not in changed_tags] != [
        r for r in original.records if r.tag not in changed_tags
    ]:
        raise ValueError("PDW metadata edit changed unrelated records")
    if status_pages is not None:
        check_status_records(emitted.records)
    if tables is not None:
        check_table_records(
            [(r.tag, r.payload, r.checksum) for r in emitted.records if r.tag in {0x1015, 0x1005}]
        )
    return result


def status_page(payload: bytes) -> dict[str, Any]:
    """Inspect sampled 0x1014 pages; retain raw coordinates and cached display text."""
    pos = 0

    def text() -> str:
        nonlocal pos
        if pos + 2 > len(payload):
            raise ValueError("Truncated PDW status text length")
        length = int.from_bytes(payload[pos : pos + 2], "little")
        pos += 2
        if not length or pos + length > len(payload) or payload[pos + length - 1] != 0:
            raise ValueError("Unsupported PDW status text framing")
        value = payload[pos : pos + length - 1]
        if b"\0" in value:
            raise ValueError("Embedded null in PDW status text")
        pos += length
        return value.decode("cp950", errors="strict")

    name = text()
    if pos + 6 > len(payload):
        raise ValueError("Truncated PDW status page header")
    reserved = payload[pos : pos + 4].hex()
    count = int.from_bytes(payload[pos + 4 : pos + 6], "little")
    pos += 6
    items = []
    for _ in range(count):
        if pos + 6 > len(payload):
            raise ValueError("Truncated PDW status item")
        column, row, display = struct.unpack_from("<HHH", payload, pos)
        pos += 6
        ref, value = text(), text()
        items.append(
            {
                "column_raw": column,
                "row": row,
                "display_code": display,
                "ref": ref,
                "cached_text": value,
            }
        )
    if pos != len(payload):
        raise ValueError("Unexpected bytes after PDW status page")
    return {
        "name": name,
        "reserved_hex": reserved,
        "view_flags_raw": int.from_bytes(bytes.fromhex(reserved)[2:], "little"),
        "items": items,
    }


def status_ref_kind(ref: str) -> int:
    """Sampled native GUI reference families, not instruction operand encodings."""
    match = re.fullmatch(
        r"(DWX|DWY|DWM|DWS|WX|WY|WM|WS|DR|DD|X|Y|M|S|T|C|R|D)(0|[1-9][0-9]{0,3})", ref
    )
    if not match:
        raise ValueError("Unsupported status-page reference")
    prefix, number = match[1], int(match[2])
    if prefix in {"R", "DR"}:
        if prefix == "DR" and (number in {3839, 3903, 3967} or number == 4167 or number == 8071):
            raise ValueError("Double-register status reference crosses a bank boundary")
        for high, kind in [(3839, 0x82), (3903, 0x83), (3967, 0x84), (4167, 0x85)]:
            if number <= high:
                return 0xC5 if prefix == "DR" else kind
        if 5000 <= number <= 8071:
            return 0xC5 if prefix == "DR" else 0x86
    elif prefix == "C" and number <= 255:
        return 0x81 if number < 200 else 0xC4
    elif prefix == "M" and number <= 2001:
        return 0x43 if number < 1912 else 0x44
    else:
        families = {
            "X": (255, 0x40, 1),
            "Y": (255, 0x41, 1),
            "S": (999, 0x45, 1),
            "T": (255, 0x80, 1),
            "D": (4095, 0x87, 1),
            "DD": (4094, 0xC6, 1),
            "WX": (240, 0x88, 8),
            "WY": (240, 0x89, 8),
            "WM": (1896, 0x8A, 8),
            "WS": (984, 0x8B, 8),
            "DWX": (224, 0xC0, 8),
            "DWY": (224, 0xC1, 8),
            "DWM": (1880, 0xC2, 8),
            "DWS": (968, 0xC3, 8),
        }
        if prefix in families:
            high, kind, alignment = families[prefix]
            if number <= high and number % alignment == 0:
                return kind
    raise ValueError("Status reference outside supported native GUI range")


def encode_status_pages(pages: list[PdwStatusPage]) -> list[Record]:
    if len({p.name for p in pages}) != len(pages):
        raise ValueError("Duplicate PDW status-page name")
    modern, legacy = [], []

    def string(value: bytes) -> bytes:
        return (len(value) + 1).to_bytes(2, "little") + value + b"\0"

    for page in pages:
        name = text_bytes(page.name)
        count = len(page.items).to_bytes(2, "little")
        current = string(name) + b"\0" * 4 + count
        header = len(name).to_bytes(2, "little") + name + b"\0\0"
        old = header + count
        for item in page.items:
            ref = item.ref.encode("ascii")
            display = ("decimal", "binary", "hex", "text", "unsigned", "float").index(
                item.display_format
            )
            current += struct.pack("<HHH", item.column_raw, item.row, display) + string(ref)
            kind = status_ref_kind(item.ref)
            current += string(b"OFF" if 0x40 <= kind < 0x80 else b"0")
            old += struct.pack("<HHBB", item.column_raw, item.row, display, kind) + ref.ljust(
                12, b"\0"
            )
        modern.append(Record(0x1014, current, b"\0\0"))
        legacy.append(
            Record(
                0x1004, old, ((sum(header[:2]) + signed_sum(name)) & 65535).to_bytes(2, "little")
            )
        )
    result = modern + legacy
    check_status_records(tuple(result))
    return result


def legacy_status_page(record: Record) -> dict[str, Any]:
    b = record.payload
    n = int.from_bytes(b[:2], "little")
    pos = 2 + n
    if pos + 4 > len(b):
        raise ValueError("Truncated legacy status-page header")
    name = b[2:pos].decode("cp950", errors="strict")
    checksum = (sum(b[:2]) + signed_sum(b[2:pos])) & 65535
    if record.checksum != checksum.to_bytes(2, "little"):
        raise ValueError("PDW status-page name checksum mismatch")
    view_flags = int.from_bytes(b[pos : pos + 2], "little")
    if view_flags > 255:
        raise ValueError("Unsupported legacy status-page view flags")
    count = int.from_bytes(b[pos + 2 : pos + 4], "little")
    pos += 4
    if len(b) != pos + count * 18:
        raise ValueError("PDW status-page item count mismatch")
    items = []
    for _ in range(count):
        col, row, display, kind = struct.unpack_from("<HHBB", b, pos)
        ref, separator, padding = b[pos + 6 : pos + 18].partition(b"\0")
        if not separator or any(padding):
            raise ValueError("Unsupported legacy status reference framing")
        items.append(
            {
                "column_raw": col,
                "row": row,
                "display_code": display,
                "kind_code": kind,
                "ref": ref.decode("ascii"),
                "cached_text": None,
            }
        )
        pos += 18
    return {"name": name, "view_flags_raw": view_flags, "items": items}


def check_status_records(records: tuple[Record, ...]) -> None:
    """Validate legacy-only or paired pages without inventing missing cached values."""
    modern = [status_page(r.payload) for r in records if r.tag == 0x1014]
    # Native writer leaves this trailer uninitialized; sampled zero/FFFF are not checksums.
    if any(r.checksum not in {b"\0\0", b"\xff\xff"} for r in records if r.tag == 0x1014) or any(
        not p["reserved_hex"].startswith("0000") or p["view_flags_raw"] > 255 for p in modern
    ):
        raise ValueError("Unsupported PDW status-page header or trailer")
    legacy = [legacy_status_page(r) for r in records if r.tag == 0x1004]
    if modern and len(modern) != len(legacy):
        raise ValueError("PDW status pages require paired records")
    if len({p["name"] for p in legacy}) != len(legacy):
        raise ValueError("Duplicate PDW status-page name")
    for index, page in enumerate(legacy):
        cells = set()
        for item in page["items"]:
            cell = (item["column_raw"], item["row"])
            if cell in cells:
                raise ValueError("Duplicate PDW status cell")
            if cell[0] not in {0, 3, 6, 9} or cell[1] == 0 or not 0 <= item["display_code"] <= 5:
                raise ValueError("Unsupported PDW status cell or format")
            if item["kind_code"] != status_ref_kind(item["ref"]):
                raise ValueError("PDW status reference kind mismatch")
            cells.add(cell)
        if modern:
            current = modern[index]
            if (
                current["name"] != page["name"]
                or current["view_flags_raw"] != page["view_flags_raw"]
                or len(current["items"]) != len(page["items"])
            ):
                raise ValueError("PDW status-page representations disagree")
            for new, old in zip(current["items"], page["items"], strict=True):
                if any(
                    new[key] != old[key] for key in ("column_raw", "row", "display_code", "ref")
                ):
                    raise ValueError("PDW status-page item representations disagree")


@dataclass(frozen=True)
class Project:
    raw: bytes
    plain: bytes
    secondary: bytes
    mask: bytes
    secondary_mask: bytes
    records: tuple[Record, ...]
    inspection_warnings: tuple[str, ...] = ()

    @property
    def memory_start(self) -> int:
        return project_identity(self.raw)[1]

    @property
    def tail_start(self) -> int:
        return self.memory_start + SIZE + 4 + SECOND_SIZE + 2

    @property
    def model(self) -> str:
        return self.raw[160:176].rstrip(b"\0").decode("ascii")

    @property
    def module_payload(self) -> bytes:
        entries = [r for r in self.records if r.tag == 0x1040]
        if len(entries) != 1:
            raise ValueError("PDW requires exactly one module-table record")
        if entries[0].checksum != b"\0\0":
            raise ValueError("Unsupported PDW module-table trailer; no checksum rule inferred")
        return entries[0].payload

    @property
    def program(self) -> bytes:
        count = int.from_bytes(self.plain[0x106:0x108], "little")
        main_end = int.from_bytes(self.plain[0x10C:0x10E], "little")
        full_end = int.from_bytes(self.plain[0x10E:0x110], "little")
        end = full_end if main_end < full_end else 0x200 + count * 2
        return self.plain[0x200:end]

    def describe(self) -> dict[str, Any]:
        units: list[dict[str, Any]] = []
        notes: list[dict[str, Any]] = []
        components = []
        status_pages = []
        tables = []
        records: list[dict[str, Any]] = []
        offset = self.tail_start
        for r in self.records:
            records.append(
                {
                    "index": len(records),
                    "tag": f"0x{r.tag:04X}",
                    "offset": offset,
                    "payload_bytes": len(r.payload),
                    "record_bytes": len(r.payload) + 6,
                    "checksum_hex": r.checksum.hex(),
                    "checksum_status": "verified"
                    if record_checksum(r.tag, r.payload) is not None
                    else "not_verified",
                    "payload_sha256": hashlib.sha256(r.payload).hexdigest(),
                }
            )
            offset += len(r.payload) + 6
            if r.tag in {0x1015, 0x1005}:
                try:
                    tables.append(
                        {
                            "record_index": len(records) - 1,
                            **read_table(r.tag, r.payload, r.checksum),
                        }
                    )
                except ValueError as error:
                    tables.append({"record_index": len(records) - 1, "unsupported": str(error)})
            if r.tag == 0x1014:
                try:
                    status_pages.append(
                        {"record_index": len(records) - 1, **status_page(r.payload)}
                    )
                except ValueError as error:
                    status_pages.append(
                        {"record_index": len(records) - 1, "unsupported": str(error)}
                    )
            if r.tag == 0x1001:
                n = int.from_bytes(r.payload[2:4], "little")
                units.append(
                    {
                        "address": int.from_bytes(r.payload[:2], "little"),
                        "name": r.payload[6 : 6 + n].decode("cp950"),
                        "comment": r.payload[6 + n :].decode("cp950"),
                    }
                )
            elif r.tag == 0x1002:
                notes.append(
                    {
                        "address": int.from_bytes(r.payload[:2], "little"),
                        "comment": r.payload[4:].decode("cp950"),
                    }
                )
            elif r.tag == 0x1003:
                a, b, c = fields(r.payload, 3)
                components.append(
                    {
                        "ref": a.decode("ascii"),
                        "comment": b.decode("cp950"),
                        "description": c.decode("cp950"),
                    }
                )
        reported_names = {page.get("name") for page in status_pages}
        for index, record in enumerate(self.records):
            if record.tag == 0x1004:
                try:
                    legacy = legacy_status_page(record)
                    if legacy["name"] not in reported_names:
                        status_pages.append(
                            {"record_index": index, "representation": "legacy_only", **legacy}
                        )
                except ValueError as error:
                    status_pages.append({"record_index": index, "unsupported": str(error)})
        main_end = int.from_bytes(self.plain[0x10C:0x10E], "little")
        full_end = int.from_bytes(self.plain[0x10E:0x110], "little")
        for index, entry in enumerate(units):
            stop = units[index + 1]["address"] if index + 1 < len(units) else full_end
            entry["end_address"] = stop
            entry["stored_bytes"] = stop - entry["address"]
            entry["region"] = "main" if entry["address"] < main_end else "subprogram"
            entry["empty"] = stop == entry["address"]
        addresses = [entry["address"] for entry in units]
        for note in notes:
            index = bisect_right(addresses, note["address"]) - 1
            note["unit_index"] = index
            note["unit_name"] = units[index]["name"]
            note["byte_offset_in_unit"] = note["address"] - addresses[index]
        try:
            check_status_records(self.records)
            status_integrity: dict[str, Any] = {
                "paired_coordinates": True,
                "name_checksums": True,
                "representation": "paired"
                if any(r.tag == 0x1014 for r in self.records)
                else "legacy_or_absent",
            }
        except ValueError as error:
            status_integrity = {
                "paired_coordinates": False,
                "name_checksums": False,
                "reason": str(error),
            }
        markers = []
        for i in range(0, len(self.program) - 3, 2):
            if (
                self.program[i] & 0xF0 == 0xF0
                and self.program[i + 1] == 0x7F
                and self.program[i + 3] == 0x2D
            ):
                markers.append(0x200 + i)
        return {
            "model": self.model,
            "project_name": project_identity(self.raw)[0],
            "modules": [
                {"index": i, "name": m.name}
                for i, m in enumerate(parse_modules(self.module_payload))
            ],
            "module_parameters": "opaque bytes retained; no I/O mapping or compatibility claim",
            "program_bytes": len(self.program),
            "program_regions": {
                "start": 0x200,
                "main_end": int.from_bytes(self.plain[0x10C:0x10E], "little"),
                "full_end": int.from_bytes(self.plain[0x10E:0x110], "little"),
                "counted_bytes": int.from_bytes(self.plain[0x106:0x108], "little") * 2,
                "instruction_boundaries": "not decoded",
            },
            "inspection_warnings": list(self.inspection_warnings),
            "secondary_memory": {
                "bytes": len(self.secondary),
                "sha256": hashlib.sha256(self.secondary).hexdigest(),
                "semantics": "not fully decoded",
            },
            "records": records,
            "status_pages": status_pages,
            "tables": tables,
            "status_page_integrity": status_integrity,
            "units": units,
            "network_comments": notes,
            "component_comments": components,
            "annotation_counts": {
                "units": len(units),
                "unit_comments": sum(bool(u["comment"]) for u in units),
                "network_comments": len(notes),
                "component_comments": len(components),
            },
            "func199_candidate_addresses": markers,
            "instruction_analysis": "not a complete instruction decoder; FUNC199 opaque",
            "integrity": {
                "program_checksum": True,
                "header_checksum": True,
                "text_record_checksums": True,
                "component_name_memory": not self.inspection_warnings,
                "all_opaque_fields": "not verified",
            },
        }


def parse(raw: bytes, *, inspection: bool = False) -> Project:
    start = project_identity(raw)[1]
    second_start = start + SIZE + 4
    tail_start = second_start + SECOND_SIZE + 2
    if len(raw) > MAX_SIZE or len(raw) < tail_start + 6 or not raw.startswith(MAGIC):
        raise ValueError("Unsupported or truncated PDW container")
    if raw[160:176].rstrip(b"\0").decode("ascii", errors="replace") not in INSPECTION_MODELS:
        raise ValueError("PDW model is outside the sampled layouts")
    if raw[start - 4 : start] != bytes.fromhex("0a1800a0") or raw[
        second_start - 4 : second_start
    ] != bytes.fromhex("0b180061"):
        raise ValueError("Unsupported PDW memory block framing")
    encoded = raw[start : start + SIZE]
    mask = bytes(x ^ 255 for x in encoded[4 * PERIOD : 5 * PERIOD])
    plain = xor(encoded, mask)
    other = raw[second_start : second_start + SECOND_SIZE]
    other_mask = bytes(x ^ 255 for x in other[4 * PERIOD : 5 * PERIOD])
    secondary = xor(other, other_mask)
    if plain[:8] != b"FBS40003":
        raise ValueError("PDW mask recovery failed")
    count = int.from_bytes(plain[0x106:0x108], "little")
    length = count * 2
    end = 0x200 + length
    main_end = int.from_bytes(plain[0x10C:0x10E], "little")
    full_end = int.from_bytes(plain[0x10E:0x110], "little")
    populated = inspection and 0x200 < main_end < full_end == end + 2
    if populated:
        end = full_end
    if length > MAX_PROGRAM or end > SIZE or plain[end:] != b"\xff" * (SIZE - end):
        raise ValueError("Unsupported PDW program length, padding or mask")
    if int.from_bytes(plain[0xC8:0xCA], "little") != (word_sum(plain[0x100:0x200]) - 24) & 65535:
        raise ValueError("PDW header checksum mismatch")
    expected_sum = word_sum(plain[0x200:end]) - (0 if populated else 1)
    if int.from_bytes(plain[0xCA:0xCC], "little") != expected_sum & 65535:
        raise ValueError("PDW program checksum mismatch")
    if (
        int.from_bytes(plain[0x108:0x10A], "little") != 0x4EFF - count
        or (populated and (main_end % 2 or full_end % 2))
        or (not populated and plain[0x10C:0x110] != (end + 2).to_bytes(2, "little") * 2)
    ):
        raise ValueError("PDW program length metadata mismatch")
    records = []
    pos = tail_start
    while raw[pos : pos + 6] != FOOTER:
        if pos + 6 > len(raw):
            raise ValueError("Missing PDW footer")
        tag = int.from_bytes(raw[pos : pos + 2], "little")
        size = int.from_bytes(raw[pos + 2 : pos + 4], "little")
        stop = pos + size + 6
        if stop > len(raw):
            raise ValueError("Truncated PDW record")
        payload = raw[pos + 4 : stop - 2]
        checksum = record_checksum(tag, payload)
        if checksum is not None and checksum != int.from_bytes(raw[stop - 2 : stop], "little"):
            raise ValueError("PDW text record checksum mismatch")
        records.append(Record(tag, payload, raw[stop - 2 : stop]))
        pos = stop
    if pos + 6 != len(raw):
        raise ValueError("Unexpected bytes after PDW footer")
    units = [int.from_bytes(r.payload[:2], "little") for r in records if r.tag == 0x1001]
    if (
        not units
        or units[0] != 0x200
        or (populated and main_end not in units)
        or (not populated and units[-1] != end + 2)
        or units != (sorted(units) if inspection else sorted(set(units)))
        or any(a % 2 or not 0x200 <= a <= (end if populated else end + 2) for a in units)
    ):
        raise ValueError("PDW unit addresses inconsistent with program extent")
    for r in records:
        if r.tag == 0x1002:
            address = int.from_bytes(r.payload[:2], "little")
            if address % 2 or not 0x200 <= address < end:
                raise ValueError("PDW network comment address outside program")
    refs = [fields(r.payload, 3)[0].decode("ascii") for r in records if r.tag == 0x1003]
    if len(refs) != len(set(refs)):
        raise ValueError("Duplicate PDW component REF")
    warnings: list[str] = []
    try:
        padded = check_component_memory(plain, secondary, tuple(records), allow_data=inspection)
        if padded:
            warnings.append("Component-name storage uses extended FF padding; inspection only")
    except ValueError as error:
        if not populated or str(error) != "PDW duplicate component-name representations disagree":
            raise
        warnings.append("Stored component-name copies disagree; inspection only")
    project = Project(raw, plain, secondary, mask, other_mask, tuple(records), tuple(warnings))
    parse_modules(project.module_payload)
    return project


def component_address(ref: str) -> int:
    """PDW annotation IDs are separate from instruction register encodings."""
    match = re.fullmatch(r"([RD])(0|[1-9][0-9]{0,3})", ref)
    if match:
        number = int(match[2])
        if number > (8071 if match[1] == "R" else 4095):
            raise ValueError("PDW annotation register outside supported range")
        return (0x4000 if match[1] == "R" else 0x3000) + number
    return bit_address(ref)


def check_component_memory(
    plain: bytes, secondary: bytes, records: tuple[Record, ...], *, allow_data: bool = False
) -> bool:
    # Duplicate component names in PLC memory must agree with the project table.
    pointer = int.from_bytes(plain[0x11E:0x120], "little") - 0xA000
    if not 0 <= pointer <= 0x5FFE or secondary[0x5FFE:0x6000] != b"\0\xff":
        raise ValueError("PDW component-name memory pointer invalid")
    if not allow_data and secondary[:pointer] != b"\xff" * pointer:
        raise ValueError("PDW secondary data outside supported component-name area")
    pos = pointer
    if allow_data:
        while pos < 0x5FFE and secondary[pos] == 255:
            pos += 1
    padded = pos - pointer > 2
    memory_names = {}
    while pos < 0x5FFE:
        if secondary[pos] != 0 or pos + 3 > 0x5FFE:
            raise ValueError("Malformed PDW component-name memory")
        address = int.from_bytes(secondary[pos + 1 : pos + 3], "little")
        stop = secondary.find(b"\0", pos + 3, 0x5FFF)
        if stop < 0 or address in memory_names:
            raise ValueError("Malformed or duplicate PDW component name")
        memory_names[address] = secondary[pos + 3 : stop]
        pos = stop
    table_names = {}
    table_refs = set()
    for r in records:
        if r.tag == 0x1003:
            ref, name, _ = fields(r.payload, 3)
            address = component_address(ref.decode("ascii"))
            if address in table_refs:
                raise ValueError("Duplicate PDW component REF")
            table_refs.add(address)
            if name:
                table_names[address] = name
    if table_names != memory_names:
        if not allow_data or {a: v.rstrip(b"\xff") for a, v in memory_names.items()} != table_names:
            raise ValueError("PDW duplicate component-name representations disagree")
        padded = True
    return padded


def repair_component_name_padding(raw: bytes) -> bytes:
    """Compact verified FF name padding without choosing between conflicting name texts."""
    original = parse(raw, inspection=True)
    if any("uses extended FF padding" not in warning for warning in original.inspection_warnings):
        raise ValueError("Cannot repair differing component-name texts automatically")
    pointer = int.from_bytes(original.plain[0x11E:0x120], "little") - 0xA000
    pos = pointer
    while pos < 0x5FFE and original.secondary[pos] == 255:
        pos += 1
    blob = b""
    while pos < 0x5FFE:
        stop = original.secondary.find(b"\0", pos + 3, 0x5FFF)
        if stop < 0:
            raise ValueError("Missing component-name terminator")
        blob += original.secondary[pos : pos + 3] + original.secondary[pos + 3 : stop].rstrip(
            b"\xff"
        )
        pos = stop
    new_pointer = 0x5FFE - len(blob)
    if new_pointer < pointer:
        raise ValueError("Name repair would overwrite unrelated secondary memory")
    secondary = bytearray(original.secondary)
    secondary[pointer:0x5FFE] = b"\xff" * (new_pointer - pointer) + blob
    plain = bytearray(original.plain)
    plain[0x11E:0x120] = (0xA000 + new_pointer).to_bytes(2, "little")
    plain[0xC8:0xCA] = ((word_sum(plain[0x100:0x200]) - 24) & 65535).to_bytes(2, "little")
    check_component_memory(bytes(plain), bytes(secondary), original.records, allow_data=True)
    result = bytearray(raw)
    start = original.memory_start
    result[start : start + SIZE] = xor(bytes(plain), original.mask)
    start += SIZE + 4
    result[start : start + SECOND_SIZE] = xor(bytes(secondary), original.secondary_mask)
    emitted = parse(bytes(result), inspection=True)
    if emitted.inspection_warnings or emitted.records != original.records:
        raise ValueError("Name repair failed metadata verification")
    before, after = bytearray(original.plain), bytearray(emitted.plain)
    for offset in (0xC8, 0x11E):
        before[offset : offset + 2] = after[offset : offset + 2]
    if before != after or (emitted.secondary[:pointer], emitted.secondary[0x5FFE:]) != (
        original.secondary[:pointer],
        original.secondary[0x5FFE:],
    ):
        raise ValueError("Name repair changed unrelated memory")
    return bytes(result)


def label_symbol(data: bytes) -> str:
    """Decode packed label names independently of relocation slots."""
    chars = []
    if len(data) == 8 and data[0] == 0xEF:
        chars.append(data[1])
        data = data[2:]
    if len(data) != 6:
        raise ValueError("Invalid label symbol framing")
    for i in (0, 2, 4):
        word = int.from_bytes(data[i : i + 2], "big")
        chars.extend([word >> 7, word & 127])
    name = bytes(chars).rstrip(b"\0").decode("ascii")
    if not re.fullmatch(r"[A-Za-z0-9]{1,6}", name):
        raise ValueError("Unsupported label symbol")
    return name


def known_label_directory(project: Project) -> bool:
    plain, secondary = project.plain, project.secondary
    if plain[0x110:0x114] != bytes.fromhex("00a0ffa7"):
        return False
    bottom = int.from_bytes(plain[0x114:0x116], "little") - 0xA000
    pointer = int.from_bytes(plain[0x11E:0x120], "little") - 0xA000
    if bottom % 2 or not 0 <= bottom <= 0x800 or pointer < 0x800:
        return False
    if secondary[:bottom] != b"\xff" * bottom or secondary[0x800:pointer] != b"\xff" * (
        pointer - 0x800
    ):
        return False
    labels = set()
    try:
        for record in project.records:
            if record.tag == 0x1001:
                address = int.from_bytes(record.payload[:2], "little")
                if plain[address : address + 1] == b"\xef":
                    label_symbol(plain[address : address + 8])
                    labels.add(address)
    except (ValueError, UnicodeError):
        return False
    return all(
        int.from_bytes(secondary[i : i + 2], "little") in {0, 65535, *labels}
        for i in range(bottom, 0x800, 2)
    )


def weekday_call_directory(project: Project) -> list[dict[str, Any]] | None:
    """Inspect native RTC calls, the sampled direct call, and typed table calls."""
    plain, secondary = project.plain, project.secondary
    if plain[0x110:0x114] != bytes.fromhex("00a0ffa7"):
        return None
    bottom = int.from_bytes(plain[0x114:0x116], "little") - 0xA000
    pointer = int.from_bytes(plain[0x11E:0x120], "little") - 0xA000
    if bottom % 2 or not 0 <= bottom < 0x800 <= pointer <= 0x5FFE:
        return None
    if secondary[:bottom] != b"\xff" * bottom or secondary[0x800:pointer] != b"\xff" * (
        pointer - 0x800
    ):
        return None
    main_end = int.from_bytes(plain[0x10C:0x10E], "little")
    full_end = 0x200 + len(project.program)
    targets = {
        0xA000 + pos: target
        for pos in range(bottom, 0x800, 2)
        if (target := int.from_bytes(secondary[pos : pos + 2], "little")) not in {0, 65535}
    }
    if not targets or any(
        target % 2 or not main_end <= target <= full_end - 8 or plain[target] != 0xEF
        for target in targets.values()
    ):
        return None

    matched: list[dict[str, Any]] = []
    seen_slots: dict[int, str] = {}
    for address in range(0x200, full_end - 11, 2):
        boundary = main_end if address < main_end else full_end
        call = plain[address : min(address + 20, boundary)]
        call_type = "unconditional"
        condition = {}
        if len(call) == 20 and call[:4] == b"\x4f\xe2\xf4\xce" and call[10:12] == b"\xf7\x8d":
            from .ir import TableCall, decode_network

            network = decode_network(call)
            if network is None or not isinstance(network.action, TableCall):
                return None
            day = None
            call_type = "table_call"
            slot = network.action.relocation
            packed = call[14:]
        elif call[:4] == bytes.fromhex("4fe8f78d"):
            day = None
            slot = int.from_bytes(call[4:6], "big")
            packed = call[6:12]
        elif (
            address < main_end
            and len(call) == 20
            and call[:6] == bytes.fromhex("4fe3f67f0021")
            and call[10:12] == b"\xf7\x8d"
        ):
            if call[6:8] == b"\x03\x4c":
                day = int.from_bytes(call[8:10], "big")
                if day > 6:
                    return None
            else:
                from .ir import SampleCall, decode_network

                network = decode_network(call)
                if (
                    network is None
                    or not isinstance(network.action, SampleCall)
                    or network.action.guard is None
                ):
                    return None
                day = None
                call_type = "equality"
                condition = {
                    "selector": network.action.guard.sa,
                    "equals": network.action.guard.sb,
                }
            slot = int.from_bytes(call[12:14], "big")
            packed = call[14:]
        else:
            continue
        if slot not in targets or (
            slot in seen_slots and (seen_slots[slot] != "table_call" or call_type != "table_call")
        ):
            return None
        target = targets[slot]
        try:
            symbol = label_symbol(packed)
            if symbol != label_symbol(plain[target : target + 8]):
                return None
        except ValueError:
            return None
        seen_slots[slot] = call_type if day is None else "weekday"
        matched.append(
            {
                "slot": slot,
                "address": target,
                "symbol": symbol,
                "call_address": address,
                **condition,
                **({"weekday_code": day} if day is not None else {"call_type": call_type}),
            }
        )
    return (
        sorted(matched, key=lambda row: row["slot"])
        if seen_slots.keys() == targets.keys()
        else None
    )


def build(
    template: bytes,
    payloads: list[bytes],
    sections: list[PdwSection],
    notes: list[str],
    comments: list[ComponentComment],
    module_payload: bytes | None = None,
    status_pages: list[PdwStatusPage] | None = None,
    tables: list[dict[str, Any]] | None = None,
) -> tuple[bytes, list[int]]:
    project = parse(template, inspection=True)
    if project.inspection_warnings:
        raise ValueError("Cannot generate from a template with inspection warnings")
    if not payloads or len(notes) != len(payloads):
        raise ValueError("PDW needs compiled networks and matching network comments")
    if not sections or sections[0].network_index != 0:
        raise ValueError("PDW sections must begin at network zero")
    indexes = [s.network_index for s in sections]
    if indexes != sorted(set(indexes)) or indexes[-1] >= len(payloads):
        raise ValueError("PDW section indexes must be distinct, ordered and inside program")
    names = [s.name for s in sections]
    if len(names) != len(set(names)):
        raise ValueError("PDW section names must be unique")
    sub_sections = [s for s in sections if s.subprogram]
    if any(s.embed_comment for s in sub_sections):
        raise ValueError("Subprogram entry labels cannot have embedded SECT prefixes")
    if sub_sections and (
        sub_sections[0].network_index == 0
        or any(not s.subprogram for s in sections[sections.index(sub_sections[0]) :])
    ):
        raise ValueError("Subprogram sections must follow all main sections")
    if not sub_sections and project.plain[0x10C:0x10E] != project.plain[0x10E:0x110]:
        raise ValueError("Cannot replace a template containing subprogram memory")
    check_status_records(project.records)
    saved_status = [r for r in project.records if r.tag in {0x1014, 0x1004}]
    statuses = saved_status if status_pages is None else encode_status_pages(status_pages)
    saved_tables = [r for r in project.records if r.tag in {0x1015, 0x1005}]
    check_table_records([(r.tag, r.payload, r.checksum) for r in saved_tables])
    table_records = (
        saved_tables
        if tables is None
        else [
            Record(*r)
            for r in encode_tables(tables, [(r.tag, r.payload, r.checksum) for r in saved_tables])
        ]
    )
    if any(
        r.tag
        not in {0x1001, 0x1002, 0x1003, 0x1050, 0x1040, 0x1042, 0x1014, 0x1004, 0x1015, 0x1005}
        for r in project.records
    ):
        raise ValueError("Cannot generate from a template with unknown record types")
    opaque = [
        r
        for r in project.records
        if r.tag not in {0x1001, 0x1002, 0x1003, 0x1014, 0x1004, 0x1015, 0x1005}
    ]
    if (
        len(opaque) != 3
        or opaque[0].tag != 0x1050
        or len(opaque[0].payload) != 32528
        or opaque[1].tag != 0x1040
        or opaque[2].tag != 0x1042
        or len(opaque[2].payload) != 188
    ):
        raise ValueError("Unsupported PDW settings records")
    if module_payload is not None:
        parse_modules(module_payload)
        opaque[1] = Record(0x1040, module_payload, opaque[1].checksum)
    section_map = {s.network_index: s for s in sections}
    program = b""
    units = []
    network_notes = []
    offsets = []
    for i, payload in enumerate(payloads):
        if i in section_map:
            s = section_map[i]
            units.append(unit(0x200 + len(program), s.name, s.comment))
            if s.embed_comment:
                text = text_bytes(f"SECT:{s.name}:{s.comment}")
                if not text or len(text) % 2 or len(text) > 510:
                    raise ValueError(
                        "Sampled SECT encoding requires even CP950 length, at most 510"
                    )
                program += b"\xf0\x7f" + bytes((len(text) // 2, 0x2D)) + text
        address = 0x200 + len(program)
        offsets.append(address)
        if notes[i]:
            text = text_bytes(notes[i])
            network_notes.append(
                record(
                    0x1002, address.to_bytes(2, "little") + len(text).to_bytes(2, "little") + text
                )
            )
        program += payload
    if len(program) > MAX_PROGRAM or len(program) % 2:
        raise ValueError("PDW compiled program exceeds supported mask-safe extent")
    end = 0x200 + len(program) + 2
    if sub_sections:
        main_index = sub_sections[0].network_index
        if payloads[main_index - 1] != b"\xff\xff" or payloads[-1] != b"\x5f\xeb":
            raise ValueError("Subprogram layout requires main END and final empty network")
        for index, section in enumerate(sub_sections):
            start = section.network_index
            stop = (
                sub_sections[index + 1].network_index
                if index + 1 < len(sub_sections)
                else len(payloads)
            )
            if (
                payloads[start][:1] != b"\xef"
                or len(payloads[start]) != 8
                or b"\xf4\x8e" not in payloads[start:stop]
            ):
                raise ValueError("Each subprogram needs an entry label and RETURN")
            nonempty = [p for p in payloads[start:stop] if p != b"\x5f\xeb"]
            if nonempty[-1] != b"\xf4\x8e" or b"\xff\xff" in nonempty:
                raise ValueError("Subprogram RETURN must close its section")
    old_units = [r for r in project.records if r.tag == 0x1001]
    last = old_units[-1].payload
    name_size = int.from_bytes(last[2:4], "little")
    sub_name = last[6 : 6 + name_size].decode("cp950")
    if not sub_sections and sub_name in names:
        raise ValueError("Main section name conflicts with preserved empty subprogram name")
    if not sub_sections:
        units.append(unit(end, sub_name))
    component_records = []
    blob = b""
    refs = set()
    for c in comments:
        address = component_address(c.ref)
        if address in refs:
            raise ValueError("Duplicate PDW component REF")
        refs.add(address)
        name, description = text_bytes(c.comment), text_bytes(c.description)
        if name:
            blob = b"\0" + address.to_bytes(2, "little") + name + blob
        chunks = [c.ref.encode("ascii"), name, description]
        component_records.append(
            record(0x1003, b"".join(len(x).to_bytes(2, "little") + x for x in chunks))
        )
    if len(blob) > 0x5FFE:
        raise ValueError("PDW component names exceed memory area")
    pointer = int.from_bytes(project.plain[0x11E:0x120], "little") - 0xA000
    directory_known = known_label_directory(project)
    preserve_memory = not directory_known and (
        project.secondary[:pointer] != b"\xff" * pointer
        or project.plain[0x112:0x116] != bytes.fromhex("ffa700a8")
    )
    if preserve_memory and (
        program != project.program
        or component_records != [r for r in project.records if r.tag == 0x1003]
    ):
        raise ValueError(
            "Opaque memory/configuration requires byte-identical compiled program "
            "and component records"
        )
    plain = bytearray(project.plain)
    plain[0x100:0x102] = b"\x40\0"
    count = len(program) // 2 - (1 if sub_sections else 0)
    plain[0x106:0x10A] = count.to_bytes(2, "little") + (0x4EFF - count).to_bytes(2, "little")
    plain[0x10C:0x110] = end.to_bytes(2, "little") * 2
    if sub_sections:
        plain[0x10C:0x110] = offsets[sub_sections[0].network_index].to_bytes(2, "little") + (
            0x200 + len(program)
        ).to_bytes(2, "little")
    plain[0x11E:0x120] = (0xFFFE - len(blob)).to_bytes(2, "little")
    plain[0x200:] = program + b"\xff" * (SIZE - 0x200 - len(program))
    plain[0xCA:0xCC] = ((word_sum(program) - (0 if sub_sections else 1)) & 65535).to_bytes(
        2, "little"
    )
    plain[0xC8:0xCA] = ((word_sum(plain[0x100:0x200]) - 24) & 65535).to_bytes(2, "little")
    secondary = bytearray(project.secondary)
    secondary[:0x6000] = b"\xff" * (0x5FFE - len(blob)) + blob + b"\0\xff"
    if directory_known:
        secondary[:0x800] = project.secondary[:0x800]
    if sub_sections:
        if preserve_memory:
            raise ValueError("Subprogram relocation cannot edit unknown initialization memory")
        plain[0x110:0x114] = bytes.fromhex("00a0ffa7")
        labels = {}
        for section in sub_sections:
            symbol = label_symbol(payloads[section.network_index])
            if symbol in labels:
                raise ValueError("Duplicate subprogram label")
            labels[symbol] = offsets[section.network_index]
        slots: dict[int, int] = {}
        for payload in payloads:
            if (
                len(payload) == 20
                and payload[:4] == b"\x4f\xe2\xf4\xce"
                and payload[10:12] == b"\xf7\x8d"
            ):
                slot = int.from_bytes(payload[12:14], "big") - 0xA000
                symbol = label_symbol(payload[14:])
                if (
                    slot % 2
                    or not 0 <= slot < 0x800
                    or symbol not in labels
                    or (slot in slots and slots[slot] != labels[symbol])
                ):
                    raise ValueError("Invalid/ambiguous subprogram target or label slot")
                slots[slot] = labels[symbol]
        for address in labels.values():
            if address not in slots.values():
                available = next((slot for slot in range(0x7FE, -1, -2) if slot not in slots), None)
                if available is None:
                    raise ValueError("Subprogram label directory exhausted")
                slots[available] = address
        bottom = min([int.from_bytes(project.plain[0x114:0x116], "little") - 0xA000, *slots])
        if bottom < 0 or bottom > 0x800:
            raise ValueError("Unsupported label allocation extent")
        secondary[bottom:0x800] = b"\0" * (0x800 - bottom)
        for slot, address in slots.items():
            secondary[slot : slot + 2] = address.to_bytes(2, "little")
        plain[0x114:0x116] = (0xA000 + bottom).to_bytes(2, "little")
        plain[0xC8:0xCA] = ((word_sum(plain[0x100:0x200]) - 24) & 65535).to_bytes(2, "little")
    if preserve_memory:
        # Unknown initialization bytes are valid only in their unchanged program context.
        plain = bytearray(project.plain)
        secondary = bytearray(project.secondary)
    records = (
        units
        + network_notes
        + [opaque[0]]
        + component_records
        + statuses
        + table_records
        + opaque[1:]
    )
    raw = bytearray(template[: project.tail_start])
    raw[project.memory_start : project.memory_start + SIZE] = xor(bytes(plain), project.mask)
    second_start = project.memory_start + SIZE + 4
    raw[second_start : second_start + SECOND_SIZE] = xor(bytes(secondary), project.secondary_mask)
    result = bytes(raw) + b"".join(r.encode() for r in records) + FOOTER
    emitted = parse(result, inspection=preserve_memory or bool(sub_sections) or directory_known)
    check_status_records(emitted.records)
    check_table_records(
        [(r.tag, r.payload, r.checksum) for r in emitted.records if r.tag in {0x1015, 0x1005}]
    )
    for offset, payload in zip(offsets, payloads, strict=True):
        if emitted.plain[offset : offset + len(payload)] != payload:
            raise ValueError("PDW emitted program differs from compiled networks")
    return result, offsets
