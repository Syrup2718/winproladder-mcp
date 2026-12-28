"""Bounded typed instruction segmentation; unknown ranges remain explicit."""

import hashlib
import re
from functools import cache
from typing import Any

from .architecture import ArchitecturePolicy, architecture_report
from .ir import Ladder, Network, compile_network, decode_network
from .pdw_project import (
    MODEL_PROFILES,
    Project,
    known_label_directory,
    label_symbol,
    weekday_call_directory,
)


def inferred_networks(raw: bytes) -> list[tuple[int, int, Network | None]]:
    @cache
    def candidates(pos: int) -> tuple[tuple[int, Network], ...]:
        found = []
        for end in range(min(len(raw), pos + 512), pos, -2):
            data = raw[pos:end]
            n = decode_network(data)
            if n is not None and compile_network(n) == data:
                found.append((end, n))
        return tuple(found)

    @cache
    def solve(pos: int) -> tuple[tuple[int, int, Network], ...] | None:
        if pos == len(raw):
            return ()
        for end, n in candidates(pos):
            remainder = solve(end)
            if remainder is not None:
                return ((pos, end, n), *remainder)
        return None

    try:
        decoded = solve(0)
    except RecursionError:
        decoded = None
    if decoded is not None:
        return list(decoded)
    partial: list[tuple[int, int, Network | None]] = []
    pos = 0
    while candidates(pos):
        end, n = candidates(pos)[0]
        partial.append((pos, end, n))
        pos = end
    if pos < len(raw):
        partial.append((pos, len(raw), None))
    return partial


def exported_networks(
    raw: bytes, start: int, payloads: list[bytes], native_calls: set[int]
) -> list[tuple[int, int, Network | None]]:
    decoded: list[tuple[int, int, Network | None]] = []
    pos = 0
    for payload in payloads:
        if not payload or len(payload) % 2:
            raise ValueError("Exported network must contain complete instruction words")
        end = pos + len(payload)
        program = raw[pos:end]
        if program != payload and not (
            start + pos in native_calls
            and len(program) == len(payload) == 20
            and program[:12] == payload[:12]
            and program[14:] == payload[14:]
        ):
            raise ValueError(f"Section export differs from PDW at 0x{start + pos:04X}")
        network = decode_network(program)
        decoded.append(
            (pos, end, network if network and compile_network(network) == program else None)
        )
        pos = end
    if raw[pos:] in {b"\x5f\xeb", b"\xff\xff"} and payloads:
        decoded.extend((a + pos, b + pos, n) for a, b, n in inferred_networks(raw[pos:]))
    elif pos != len(raw):
        raise ValueError(f"Section export does not cover PDW bytes at 0x{start + pos:04X}")
    return decoded


def inspect_instructions(
    project: Project, policy: ArchitecturePolicy, exports: dict[str, list[bytes]] | None = None
) -> dict[str, Any]:
    metadata = project.describe()
    sections = []
    networks: list[Network] = []
    addresses = []
    unknown = []
    annotations = []
    native_calls = weekday_call_directory(project)
    call_addresses = {row["call_address"] for row in native_calls or []}
    exports = exports or {}
    unit_names = [unit["name"] for unit in metadata["units"]]
    if any(unit_names.count(name) != 1 for name in exports):
        raise ValueError("Section export must identify an existing, unique PDW unit")

    for unit in metadata["units"]:
        start = unit["address"]
        stop = min(unit["end_address"], 0x200 + len(project.program))
        raw = project.plain[start:stop]
        name = unit["name"]
        decoded = (
            exported_networks(raw, start, exports[name], call_addresses)
            if name in exports
            else inferred_networks(raw)
        )
        rows = []
        for a, b, n in decoded:
            if n is None:
                unknown.append(
                    {
                        "address": start + a,
                        "bytes": b - a,
                        "sha256": hashlib.sha256(raw[a:b]).hexdigest(),
                        "unit": name,
                    }
                )
                continue
            networks.append(n)
            addresses.append(start + a)
            rows.append(
                {
                    "address": start + a,
                    "bytes": b - a,
                    "kind": n.action.type
                    if n.action
                    else n.block.type
                    if n.block
                    else "empty"
                    if n.empty
                    else "relay",
                }
            )
            if n.action is not None and n.action.type == "modbus_master":
                note = " ".join(
                    note["comment"]
                    for note in metadata["network_comments"]
                    if start + a <= note["address"] < start + b
                )
                match = re.search(r"PORT\s*(\d+)", note, re.IGNORECASE)
                if match and int(match[1]) != n.action.port:
                    annotations.append(
                        {
                            "unit": unit["name"],
                            "issue": "port_comment_conflict",
                            "comment_port": int(match[1]),
                            "instruction_port": n.action.port,
                            "inference": "Preserve instruction port; comment may be stale",
                        }
                    )
        for note in metadata["network_comments"]:
            if note["address"] == start:
                for left, right in [("進水", "出水"), ("閥", "濕度"), ("溫度", "濕度")]:
                    if (
                        left in unit["name"]
                        and right in note["comment"]
                        and left not in note["comment"]
                    ) or (
                        right in unit["name"]
                        and left in note["comment"]
                        and right not in note["comment"]
                    ):
                        annotations.append(
                            {
                                "unit": unit["name"],
                                "issue": "annotation_conflict",
                                "network_comment": note["comment"],
                                "inference": "Prefer unit/component names provisionally; "
                                "physical wiring is unverified",
                            }
                        )
                        break
        sections.append(
            {
                "name": unit["name"],
                "region": unit["region"],
                "fully_decoded": all(n is not None for _, _, n in decoded),
                "networks": rows,
                **({"boundaries": "matched_section_export"} if name in exports else {}),
            }
        )
    report = (
        architecture_report(
            Ladder.model_validate({"profile": MODEL_PROFILES[project.model], "networks": networks}),
            policy,
        )
        if networks
        else None
    )
    if report is not None:
        for violation in report["m_to_m_networks"]:
            violation["address"] = addresses[violation["network"]]
    labels: list[dict[str, Any]] = []
    directory_known = known_label_directory(project)
    if directory_known:
        bottom = int.from_bytes(project.plain[0x114:0x116], "little") - 0xA000
        for slot in range(bottom, 0x800, 2):
            target = int.from_bytes(project.secondary[slot : slot + 2], "little")
            if target not in {0, 65535}:
                labels.append(
                    {
                        "slot": 0xA000 + slot,
                        "address": target,
                        "symbol": label_symbol(project.plain[target : target + 8]),
                    }
                )
    if native_calls is not None:
        labels = native_calls
    return {
        "fully_decoded": not unknown,
        "decoded_networks": len(networks),
        "decoded_bytes": sum(row["bytes"] for section in sections for row in section["networks"]),
        "scope": "Typed decode/re-encode segmentation; GUI network boundaries "
        "and hardware behavior are not verified",
        "sections": sections,
        "unknown_ranges": unknown,
        "label_directory": {
            "verified": directory_known or native_calls is not None,
            "entries": labels,
            "supported_for_generation": directory_known,
        },
        "architecture": report,
        "annotation_diagnostics": annotations,
    }
