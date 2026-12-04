"""Synthetic status/annotation generation, no private project data."""

import pytest
from test_pdw import synthetic_template

from winproladder_mcp.component_comments import ComponentComment
from winproladder_mcp.ldr import FOOTER
from winproladder_mcp.pdw_project import (
    PdwSection,
    PdwStatusItem,
    PdwStatusPage,
    Record,
    build,
    check_status_records,
    encode_status_pages,
    parse,
    status_ref_kind,
)


def pages():
    return [
        PdwStatusPage(
            name="WATCH_A",
            items=[
                PdwStatusItem(ref="M23", column_raw=0, row=1),
                PdwStatusItem(ref="R17", column_raw=3, row=4),
                PdwStatusItem(ref="D19", column_raw=9, row=2),
            ],
        ),
        PdwStatusPage(name="WATCH_B"),
    ]


def test_create_preserve_remove_and_register_comments():
    comments = [
        ComponentComment(ref="R17", comment="REGISTER"),
        ComponentComment(ref="D19", comment="DATA"),
    ]
    raw, _ = build(
        synthetic_template(),
        [b""],
        [PdwSection(network_index=0, name="MAIN")],
        [""],
        comments,
        status_pages=pages(),
    )
    project = parse(raw)
    assert project.describe()["integrity"]["component_name_memory"]
    assert project.describe()["status_page_integrity"]["paired_coordinates"]
    assert [p["name"] for p in project.describe()["status_pages"]] == ["WATCH_A", "WATCH_B"]
    assert project.describe()["status_pages"][0]["items"][0]["cached_text"] == "OFF"
    modified = list(project.records)
    index = next(i for i, r in enumerate(modified) if r.tag == 0x1004)
    r = modified[index]
    payload = bytearray(r.payload)
    payload[2 + len("WATCH_A") + 4 + 4] = 3
    modified[index] = Record(r.tag, bytes(payload), r.checksum)
    current_index = next(i for i, r in enumerate(modified) if r.tag == 0x1014)
    r = modified[current_index]
    payload = bytearray(r.payload)
    payload[len("WATCH_A") + 13] = 3
    modified[current_index] = Record(r.tag, bytes(payload), r.checksum)
    template = raw[: project.tail_start] + b"".join(r.encode() for r in modified) + FOOTER
    saved = tuple(r for r in modified if r.tag in {0x1014, 0x1004})
    output, _ = build(template, [b""], [PdwSection(network_index=0, name="OTHER")], [""], [])
    assert tuple(r for r in parse(output).records if r.tag in {0x1014, 0x1004}) == saved
    removed, _ = build(
        raw, [b""], [PdwSection(network_index=0, name="OTHER")], [""], [], status_pages=[]
    )
    assert parse(removed).describe()["status_pages"] == []
    changed = bytearray(raw)
    changed[project.memory_start + 0xA000 + 4 + 0x5FFB] ^= 1
    with pytest.raises(ValueError, match="disagree"):
        parse(bytes(changed), inspection=True)


def test_bad_status_coordinates_checksums_and_names():
    with pytest.raises(ValueError):
        PdwStatusItem(ref="R17", column_raw=1, row=1)
    with pytest.raises(ValueError):
        PdwStatusPage(name="BAD", items=[PdwStatusItem(ref="M23", column_raw=0, row=1)] * 2)
    with pytest.raises(ValueError):
        encode_status_pages([PdwStatusPage(name="SAME")] * 2)
    records = encode_status_pages(pages())
    bad = list(records)
    r = bad[-2]
    bad[-2] = Record(r.tag, r.payload, b"\xff\xff")
    with pytest.raises(ValueError, match="checksum"):
        check_status_records(tuple(bad))
    bad = list(records)
    r = bad[-2]
    payload = bytearray(r.payload)
    payload[-18] ^= 15
    bad[-2] = Record(r.tag, bytes(payload), r.checksum)
    with pytest.raises(ValueError, match="disagree"):
        check_status_records(tuple(bad))


def test_chinese_status_formats_and_legacy_only_pages():
    formats = ["decimal", "binary", "hex", "text", "unsigned", "float"]
    page = PdwStatusPage(
        name="中文監看",
        items=[
            PdwStatusItem(ref=f"R{100 + i}", column_raw=0, row=i + 1, display_format=fmt)
            for i, fmt in enumerate(formats)
        ],
    )
    records = encode_status_pages([page])
    records[0] = Record(records[0].tag, records[0].payload, b"\xff\xff")
    check_status_records(tuple(records))
    raw, _ = build(
        synthetic_template(),
        [b""],
        [PdwSection(network_index=0, name="MAIN")],
        [""],
        [],
        status_pages=[page],
    )
    project = parse(raw)
    assert [i["display_code"] for i in project.describe()["status_pages"][0]["items"]] == list(
        range(6)
    )
    legacy = tuple(r for r in project.records if r.tag != 0x1014)
    old = raw[: project.tail_start] + b"".join(r.encode() for r in legacy) + FOOTER
    check_status_records(legacy)
    description = parse(old).describe()["status_pages"][0]
    assert description["representation"] == "legacy_only"
    assert description["items"][0]["cached_text"] is None


@pytest.mark.parametrize(
    "ref,kind",
    [
        ("M1911", 0x43),
        ("M1912", 0x44),
        ("C199", 0x81),
        ("C200", 0xC4),
        ("R3839", 0x82),
        ("R3840", 0x83),
        ("R3904", 0x84),
        ("R3968", 0x85),
        ("R5000", 0x86),
        ("DD4094", 0xC6),
        ("WX240", 0x88),
        ("DWM1880", 0xC2),
        ("DR8070", 0xC5),
    ],
)
def test_status_native_reference_kinds(ref, kind):
    assert status_ref_kind(ref) == kind


@pytest.mark.parametrize(
    "ref",
    ["R4168", "R4999", "DD4095", "DR3839", "DR8071", "WX241", "WX7", "M2002", "DWM1888", "R01"],
)
def test_status_reference_boundaries(ref):
    with pytest.raises(ValueError):
        PdwStatusItem(ref=ref, column_raw=0, row=1)


def test_view_flags_preserved_and_compared_between_representations():
    records = encode_status_pages([PdwStatusPage(name="VIEW")])
    current = bytearray(records[0].payload)
    current[9] = 7  # Null-terminated name followed by reserved word and byte-sized view flags.
    old = bytearray(records[1].payload)
    old[6] = 7
    changed = [
        Record(0x1014, bytes(current), b"\xff\xff"),
        Record(0x1004, bytes(old), records[1].checksum),
    ]
    check_status_records(tuple(changed))
    template = parse(synthetic_template())
    raw = (
        template.raw[: template.tail_start]
        + b"".join(r.encode() for r in (*template.records, *changed))
        + FOOTER
    )
    rebuilt, _ = build(raw, [b""], [PdwSection(network_index=0, name="MAIN")], [""], [])
    assert [r for r in parse(rebuilt).records if r.tag in {0x1014, 0x1004}] == changed
    current[9] = 6
    changed[0] = Record(0x1014, bytes(current), b"\xff\xff")
    with pytest.raises(ValueError, match="disagree"):
        check_status_records(tuple(changed))
