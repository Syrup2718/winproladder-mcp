"""Standalone status-page resources, restricted to the observed FBs-20MC framing."""

from dataclasses import dataclass
from typing import Any

from .ldr import FOOTER, MAX_SIZE
from .pdw_project import PdwStatusItem, PdwStatusPage, encode_status_pages, status_page
from .profiles import default_header

DISPLAY_FORMATS = ("decimal", "binary", "hex", "text", "unsigned", "float")
_header = bytearray(default_header("FBs-20MC"))
_header[192:194] = b"J\x01"
HEADER = bytes(_header)
MAX_PAGES = 100


@dataclass(frozen=True)
class StatusResource:
    """Ordered pages with the exact input bytes and each record's display metadata."""

    raw: bytes
    pages: list[PdwStatusPage]
    displays: list[dict[str, Any]]

    @property
    def page(self) -> PdwStatusPage:
        if len(self.pages) != 1:
            raise ValueError("Multiple SPF pages; use the pages collection")
        return self.pages[0]

    @property
    def details(self) -> dict[str, Any]:
        if len(self.displays) != 1:
            raise ValueError("Multiple SPF pages; use the displays collection")
        return self.displays[0]


def _typed_page(details: dict[str, Any]) -> PdwStatusPage:
    if details["reserved_hex"] != "00000000":
        raise ValueError("Unsupported SPF status-page flags")
    items = []
    for item in details["items"]:
        code = item["display_code"]
        if code >= len(DISPLAY_FORMATS):
            raise ValueError("Unsupported SPF display code")
        items.append(
            PdwStatusItem.model_validate(
                {
                    "ref": item["ref"],
                    "column_raw": item["column_raw"],
                    "row": item["row"],
                    "display_format": DISPLAY_FORMATS[code],
                }
            )
        )
    return PdwStatusPage(name=details["name"], items=items)


def parse_spf(data: bytes) -> StatusResource:
    """Validate ordered, bounded 0x1014 records and known status-page fields."""
    if not 262 <= len(data) <= MAX_SIZE or data[:256] != HEADER:
        raise ValueError("Unsupported or truncated SPF header; only FBs-20MC is supported")
    if data[-len(FOOTER) :] != FOOTER:
        raise ValueError("Invalid SPF footer")
    pos, end = len(HEADER), len(data) - len(FOOTER)
    pages: list[PdwStatusPage] = []
    displays: list[dict[str, Any]] = []
    names: set[str] = set()
    while pos < end:
        if len(pages) >= MAX_PAGES:
            raise ValueError("SPF exceeds the 100-page implementation limit")
        if pos + 6 > end or data[pos : pos + 2] != b"\x14\x10":
            raise ValueError("SPF requires bounded 0x1014 status-page records")
        length = int.from_bytes(data[pos + 2 : pos + 4], "little")
        stop = pos + 6 + length
        if stop > end:
            raise ValueError("Truncated SPF status-page record")
        details = status_page(data[pos + 4 : stop - 2])
        page = _typed_page(details)
        if page.name in names:
            raise ValueError("Duplicate SPF status-page name")
        names.add(page.name)
        pages.append(page)
        displays.append(
            details | {"record_offset": pos, "record_trailer_hex": data[stop - 2 : stop].hex()}
        )
        pos = stop
    if not pages:
        raise ValueError("SPF requires at least one page")
    return StatusResource(data, pages, displays)


def render_spf(page: PdwStatusPage | list[PdwStatusPage]) -> bytes:
    """Serialize pages with neutral cached values in the requested order."""
    pages = page if isinstance(page, list) else [page]
    if not 1 <= len(pages) <= MAX_PAGES:
        raise ValueError("SPF requires 1..100 pages")
    pages = [PdwStatusPage.model_validate(item.model_dump()) for item in pages]
    records = [record for record in encode_status_pages(pages) if record.tag == 0x1014]
    if any(len(record.payload) > 65535 for record in records):
        raise ValueError("SPF status-page record exceeds 65535 bytes")
    # Native SPF export writes an uninitialized two-byte trailer. Use deterministic zeros;
    # it is not a content checksum. Parsing retains the input trailer verbatim.
    data = HEADER + b"".join(record.encode() for record in records) + FOOTER
    if parse_spf(data).pages != pages:
        raise ValueError("SPF emitted-byte validation failed")
    return data
