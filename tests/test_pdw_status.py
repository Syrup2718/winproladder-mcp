"""Synthetic status pages; no private exports or application screenshots."""

import struct

import pytest
from test_pdw import synthetic_template

from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw_project import TAIL_START, PdwSection, Record, build, parse, status_page


def text(value):
    data = value.encode("cp950") + b"\0"
    return len(data).to_bytes(2, "little") + data


def page(name, entries):
    return (
        text(name)
        + b"\0" * 4
        + len(entries).to_bytes(2, "little")
        + b"".join(
            struct.pack("<HI", col, row) + text(ref) + text(value)
            for col, row, ref, value in entries
        )
    )


def test_multiple_pages_and_unknown_layout_preserved():
    original = parse(synthetic_template())
    payload = page("WATCH", [(3, 4, "D17", "123"), (0, 2, "M99", "OFF")])
    extra = [
        Record(0x1014, payload, b"\0\0"),
        Record(0x1014, page("EMPTY", []), b"\0\0"),
        Record(0x1014, b"unknown", b"\0\0"),
    ]
    raw = (
        original.raw[:TAIL_START]
        + b"".join(r.encode() for r in (*original.records, *extra))
        + FOOTER
    )
    parsed = parse(raw)
    pages = parsed.describe()["status_pages"]
    assert pages[0]["name"] == "WATCH"
    assert pages[0]["items"][0] == {
        "column_raw": 3,
        "row": 4,
        "display_code": 0,
        "ref": "D17",
        "cached_text": "123",
    }
    assert pages[1]["items"] == []
    assert "unsupported" in pages[2]
    assert parsed.records[-3:] == tuple(extra)
    with pytest.raises(ValueError, match="status"):
        build(raw, [b""], [PdwSection(network_index=0, name="TEST")], [""], [])


def test_truncated_and_trailing_status_fields():
    payload = page("WATCH", [(9, 7, "R17", "0")])
    for end in range(len(payload)):
        with pytest.raises(ValueError):
            status_page(payload[:end])
    with pytest.raises(ValueError, match="Unexpected"):
        status_page(payload + b"x")
    assert status_page(page("EMPTY", []))["items"] == []
