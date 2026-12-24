"""Observed fixed signed-word and dynamic signed-cell register tables."""

import struct
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, model_validator

from .registers import register_span


def table_text(text: str, *, name: bool = False) -> bytes:
    data = text.encode("cp950", errors="strict")
    if (
        len(data) > (100 if name else 1000)
        or (name and not data)
        or any(ord(c) < 32 and (name or c not in "\r\n\t") for c in text)
    ):
        raise ValueError("Table names/comments require bounded CP950 text without invalid controls")
    return data


class RegisterTableItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: Annotated[StrictInt, Field(ge=-2147483648, le=2147483647)]
    bits: Literal[16, 32] = 16
    comment: str = Field(default="", description="CP950 comment; CR/LF allowed.")

    @model_validator(mode="after")
    def check(self) -> "RegisterTableItem":
        if self.bits == 16 and not -32768 <= self.value <= 32767:
            raise ValueError("16-bit table values must be in -32768..32767")
        table_text(self.comment)
        return self


class RegisterTableSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(description="Table name; 1..100 CP950 bytes.")
    start_ref: str = Field(description="Start R0..3839; 32-bit=2 words.")
    items: list[RegisterTableItem] = Field(min_length=1, max_length=1000)
    allocation: Literal["dynamic", "fixed"] = "dynamic"
    allocation_size: Annotated[StrictInt, Field(ge=1, le=3840)] | None = Field(
        default=None, description="Fixed word count; must match all cells (32-bit=2)."
    )
    comment: str = ""
    signed: StrictBool = Field(
        default=False,
        description="Fixed 16-bit signed display; auto for negatives.",
    )

    @model_validator(mode="after")
    def check(self) -> "RegisterTableSpec":
        table_text(self.name, name=True)
        table_text(self.comment)
        self.signed = self.signed or (
            self.allocation == "fixed"
            and all(item.bits == 16 for item in self.items)
            and any(item.value < 0 for item in self.items)
        )
        if self.signed and (
            self.allocation != "fixed" or any(item.bits != 16 for item in self.items)
        ):
            raise ValueError("Signed register tables currently require fixed 16-bit allocation")
        if not self.start_ref.startswith("R"):
            raise ValueError("Register tables support the observed R0..3839 bank only")
        word_count = sum(item.bits // 16 for item in self.items)
        register_span(self.start_ref, word_count, writable=True)
        address = int(self.start_ref[1:])
        if address >= 3840:
            raise ValueError("Register tables support the observed R0..3839 bank only")
        if self.allocation == "dynamic":
            if self.allocation_size is not None:
                raise ValueError("Dynamic allocation must omit allocation_size")
        elif (
            self.allocation_size is None
            or self.allocation_size > 3840 - address
            or word_count != self.allocation_size
        ):
            raise ValueError("Fixed allocation_size must equal the serialized word count")
        return self


def register_buffers(
    items: list[RegisterTableItem], *, signed: bool = False
) -> tuple[bytes, bytes]:
    values = [item.value & ((1 << item.bits) - 1) for item in items]
    words = b"".join(
        value.to_bytes(item.bits // 8, "little") for item, value in zip(items, values, strict=True)
    )
    cells = len(items).to_bytes(2, "little")
    for item in items:
        comment = table_text(item.comment) + b"\0"
        cells += len(comment).to_bytes(2, "little") + comment
        # Fixed signed display zero-extends words; dynamic cells store signed 32-bit values.
        value = item.value & (0xFFFF if signed else 0xFFFFFFFF)
        cells += struct.pack("<HI", 0x40 if item.bits == 16 else 0x60, value)
    return len(words).to_bytes(4, "little") + words, len(cells).to_bytes(4, "little") + cells


class RegisterValueRangeError(ValueError):
    """Structurally consistent source cells with out-of-range typed values; never normalize."""

    def __init__(self, items: list[dict[str, int | str]]):
        super().__init__(
            "Register cell value exceeds its declared bit width; explicit items required"
        )
        self.items = items


def decode_register_buffers(
    buffers: list[bytes], *, signed: bool = False
) -> list[RegisterTableItem]:
    words, cells = buffers
    if any(
        len(data) < 4 or int.from_bytes(data[:4], "little") != len(data) - 4 for data in buffers
    ):
        raise ValueError("Register buffer length mismatch")
    if len(cells) < 6:
        raise ValueError("Truncated register cell count")
    count = int.from_bytes(cells[4:6], "little")
    if not 1 <= count <= 1000:
        raise ValueError("Unsupported register cell count")
    pos = 6
    raw_items: list[dict[str, int | str]] = []
    expected_words = b""
    for _ in range(count):
        if pos + 2 > len(cells):
            raise ValueError("Truncated register comment length")
        length = int.from_bytes(cells[pos : pos + 2], "little")
        pos += 2
        end = pos + length
        if not length or end + 6 > len(cells) or cells[end - 1] != 0:
            raise ValueError("Invalid register comment framing")
        comment = cells[pos : end - 1].decode("cp950", errors="strict")
        table_text(comment)
        kind, value = struct.unpack_from("<HI", cells, end)
        if kind not in {0x40, 0x60}:
            raise ValueError("Unsupported register value representation")
        if signed:
            if kind != 0x40 or value > 65535:
                raise ValueError("Unsupported signed register value representation")
            if value >= 32768:
                value -= 65536
        elif value >= 2147483648:
            value -= 4294967296
        bits = 16 if kind == 0x40 else 32
        raw_items.append({"value": value, "bits": bits, "comment": comment})
        expected_words += (value & ((1 << bits) - 1)).to_bytes(bits // 8, "little")
        pos = end + 6
    if pos != len(cells) or words[4:] != expected_words:
        raise ValueError("Register value representations disagree")
    if any(item["bits"] == 16 and not -32768 <= int(item["value"]) <= 32767 for item in raw_items):
        raise RegisterValueRangeError(raw_items)
    items = [RegisterTableItem.model_validate(item) for item in raw_items]
    if register_buffers(items, signed=signed) != (words, cells):
        raise ValueError("Register value representations disagree")
    return items


def encode_register_table(table: RegisterTableSpec) -> tuple[int, bytes, bytes]:
    table = RegisterTableSpec.model_validate(table.model_dump())
    payload = b""
    for text in (table.name, table.comment, table.start_ref):
        data = text.encode("cp950") + b"\0"
        payload += len(data).to_bytes(2, "little") + data
    fixed = table.allocation == "fixed"
    size = (table.allocation_size or 0) if fixed else 0
    capacity = size if fixed else 3840 - int(table.start_ref[1:])
    flags = (0x1001 if fixed else 0x1000) | (0x8000 if table.signed else 0)
    payload += struct.pack("<IHHH", 0x40, flags, size, capacity)
    for buffer in register_buffers(table.items, signed=table.signed):
        payload += len(buffer).to_bytes(4, "little") + buffer
    if len(payload) > 65535:
        raise ValueError("Register table record exceeds 65535 bytes")
    return 0x1015, payload, b"\0\0"
