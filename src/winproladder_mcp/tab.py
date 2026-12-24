"""FBs-20MC TAB resources containing ordered PDW table records."""

from dataclasses import dataclass
from typing import Any

from .ldr import FOOTER, MAX_SIZE
from .pdw_tables import read_table
from .profiles import default_header
from .register_tables import RegisterTableSpec, encode_register_table

_header = bytearray(default_header("FBs-20MC"))
_header[192:194] = b"J\x01"
HEADER = bytes(_header)
MAX_TABLES = 100


@dataclass(frozen=True)
class TableResource:
    raw: bytes
    tables: list[dict[str, Any]]

    @property
    def details(self) -> dict[str, Any]:
        """Retain the single-table API without silently dropping additional tables."""
        if len(self.tables) != 1:
            raise ValueError("Multiple TAB tables; use the tables collection")
        return self.tables[0]


def parse_tab(raw: bytes) -> TableResource:
    if not 262 <= len(raw) <= MAX_SIZE or raw[:256] != HEADER:
        raise ValueError("Unsupported or truncated TAB header; only FBs-20MC is supported")
    if raw[-6:] != FOOTER:
        raise ValueError("Invalid TAB footer")
    pos, end = 256, len(raw) - len(FOOTER)
    tables: list[dict[str, Any]] = []
    names: set[str] = set()
    while pos < end:
        if len(tables) >= MAX_TABLES:
            raise ValueError("TAB exceeds the 100-table implementation limit")
        if pos + 6 > end or raw[pos : pos + 2] != b"\x15\x10":
            raise ValueError("TAB requires bounded 0x1015 table records")
        length = int.from_bytes(raw[pos + 2 : pos + 4], "little")
        stop = pos + 6 + length
        if stop > end:
            raise ValueError("Truncated TAB table record")
        table = read_table(0x1015, raw[pos + 4 : stop - 2], raw[stop - 2 : stop])
        if table["name"] in names:
            raise ValueError("Duplicate TAB table name")
        names.add(table["name"])
        tables.append(
            table | {"record_offset": pos, "record_trailer_hex": raw[stop - 2 : stop].hex()}
        )
        pos = stop
    if not tables:
        raise ValueError("TAB requires at least one table")
    return TableResource(raw, tables)


def render_tab(table: RegisterTableSpec | list[RegisterTableSpec]) -> bytes:
    tables = table if isinstance(table, list) else [table]
    if not 1 <= len(tables) <= MAX_TABLES:
        raise ValueError("TAB requires 1..100 tables")
    models = [RegisterTableSpec.model_validate(item.model_dump()) for item in tables]
    raw = HEADER
    for model in models:
        tag, payload, trailer = encode_register_table(model)
        raw += tag.to_bytes(2, "little") + len(payload).to_bytes(2, "little") + payload + trailer
    raw += FOOTER
    emitted = parse_tab(raw).tables
    if len(emitted) != len(models):
        raise ValueError("TAB emitted table count mismatch")
    for model, decoded in zip(models, emitted, strict=True):
        for key in (
            "name",
            "comment",
            "start_ref",
            "allocation",
            "allocation_size",
            "signed",
            "items",
        ):
            if decoded[key] != model.model_dump()[key]:
                raise ValueError("TAB emitted-field verification failed")
    return raw
