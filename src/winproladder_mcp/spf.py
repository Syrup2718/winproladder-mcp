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


@dataclass(frozen=True)
class StatusResource:
    """Decoded content with the exact input bytes retained, including the opaque trailer."""

    raw: bytes
    page: PdwStatusPage
    details: dict[str, Any]


def parse_spf(data: bytes) -> StatusResource:
    """Validate bounded, single-page framing and known status-page fields."""
    if not 262 <= len(data) <= MAX_SIZE or data[:256] != HEADER:
        raise ValueError("Unsupported or truncated SPF header; only FBs-20MC is supported")
    length = int.from_bytes(data[258:260], "little")
    if data[256:258] != b"\x14\x10" or len(data) != 260 + length + 2 + len(FOOTER):
        raise ValueError("SPF requires exactly one bounded 0x1014 status-page record")
    if data[-6:] != FOOTER:
        raise ValueError("Invalid SPF footer")
    details = status_page(data[260 : 260 + length])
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
    page = PdwStatusPage(name=details["name"], items=items)
    return StatusResource(data, page, details)


def render_spf(page: PdwStatusPage) -> bytes:
    """Serialize one page with neutral cached values; no PLC values are acquired."""
    page = PdwStatusPage.model_validate(page.model_dump())
    current = encode_status_pages([page])[0]
    if len(current.payload) > 65535:
        raise ValueError("SPF status-page record exceeds 65535 bytes")
    # Native SPF export writes an uninitialized two-byte trailer. Use deterministic zeros;
    # it is not a content checksum. Parsing retains the input trailer verbatim.
    data = HEADER + current.encode() + FOOTER
    if parse_spf(data).page != page:
        raise ValueError("SPF emitted-byte validation failed")
    return data
