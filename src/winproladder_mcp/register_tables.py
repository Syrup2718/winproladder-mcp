"""Observed nonnegative 16/32-bit register-table cells and allocation settings."""

import struct
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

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
    value: Annotated[StrictInt, Field(ge=0, le=2147483647)]
    bits: Literal[16, 32] = 16
    comment: str = Field(default="", description="CP950 cell comment; CR/LF allowed.")

    @model_validator(mode="after")
    def check(self) -> "RegisterTableItem":
        if self.bits == 16 and self.value > 32767:
            raise ValueError("16-bit table values must be in 0..32767")
        table_text(self.comment)
        return self


class RegisterTableSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(description="Table name; 1..100 CP950 bytes.")
    start_ref: str = Field(description="First R address in R0..3839; 32-bit cells use two words.")
    items: list[RegisterTableItem] = Field(min_length=1, max_length=1000)
    allocation: Literal["dynamic", "fixed"] = "dynamic"
    allocation_size: Annotated[StrictInt, Field(ge=1, le=3840)] | None = Field(
        default=None, description="Fixed size in words; must equal total serialized word count."
    )
    comment: str = ""

    @model_validator(mode="after")
    def check(self) -> "RegisterTableSpec":
        table_text(self.name, name=True)
        table_text(self.comment)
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


def register_buffers(items: list[RegisterTableItem]) -> tuple[bytes, bytes]:
    words = b"".join(item.value.to_bytes(item.bits // 8, "little") for item in items)
    cells = len(items).to_bytes(2, "little")
    for item in items:
        comment = table_text(item.comment) + b"\0"
        cells += len(comment).to_bytes(2, "little") + comment
        cells += struct.pack("<HI", 0x40 if item.bits == 16 else 0x60, item.value)
    return len(words).to_bytes(4, "little") + words, len(cells).to_bytes(4, "little") + cells


def decode_register_buffers(buffers: list[bytes]) -> list[RegisterTableItem]:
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
    items = []
    for _ in range(count):
        if pos + 2 > len(cells):
            raise ValueError("Truncated register comment length")
        length = int.from_bytes(cells[pos : pos + 2], "little")
        pos += 2
        end = pos + length
        if not length or end + 6 > len(cells) or cells[end - 1] != 0:
            raise ValueError("Invalid register comment framing")
        comment = cells[pos : end - 1].decode("cp950", errors="strict")
        kind, value = struct.unpack_from("<HI", cells, end)
        if kind not in {0x40, 0x60}:
            raise ValueError("Unsupported register value representation")
        items.append(
            RegisterTableItem(value=value, bits=16 if kind == 0x40 else 32, comment=comment)
        )
        pos = end + 6
    if pos != len(cells) or register_buffers(items) != (words, cells):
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
    payload += struct.pack("<IHHH", 0x40, 0x1001 if fixed else 0x1000, size, capacity)
    for buffer in register_buffers(table.items):
        payload += len(buffer).to_bytes(4, "little") + buffer
    if len(payload) > 65535:
        raise ValueError("Register table record exceeds 65535 bytes")
    return 0x1015, payload, b"\0\0"
