"""File-scoped application service shared by MCP and tests."""

import hashlib
import json
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, cast

from .acceptance import AcceptanceCase, check_acceptance
from .analysis import describe, device_references, timer_settings
from .architecture import architecture_report, enforce_architecture, load_policy
from .capabilities import capabilities as capabilities
from .component_comments import ComponentComment, render_component_comments
from .generation_diagnostics import generation_stage, recovery_report
from .generation_quality import behavior_verification, writer_report
from .io_contract import IOContract, check_io
from .ir import (
    Ladder,
    Network,
    compile_network,
    decode_network,
    validation,
)
from .layout import expressions, lower_ladder, memory_used, needs_lowering
from .ldr import FOOTER, MAX_SIZE, Document, LdrError, Record, parse
from .pdw import PdwRung, as_ladder, replace_rungs
from .pdw import parse as parse_pdw
from .pdw_analysis import inspect_instructions
from .pdw_edit import edit_main_section
from .pdw_modules import select_modules
from .pdw_project import (
    MODEL_PROFILES,
    PdwSection,
    PdwStatusPage,
    new_project,
    rename_project,
    repair_component_name_padding,
    rewrite_metadata,
)
from .pdw_project import build as build_pdw_project
from .pdw_project import parse as parse_pdw_project
from .profiles import default_header as default_header
from .profiles import header_profile as header_profile
from .profiles import inspection_header_profile
from .register_tables import RegisterTableSpec
from .runtime import execution_order
from .spf import parse_spf, render_spf
from .tab import parse_tab, render_tab


class Service:
    def __init__(self, root: Path, output_dir: Path | None = None):
        self.root = root.resolve(strict=True)
        self.output = (output_dir or self.root / "artifacts").resolve()
        if not self.output.is_relative_to(self.root) or self.output == self.root:
            raise ValueError("Output directory must be a subdirectory of workspace")
        if self.output.relative_to(self.root).parts[0].lower() in {
            "samples",
            "src",
            "tests",
            "docs",
        } or any(p.startswith(".") for p in self.output.relative_to(self.root).parts):
            raise ValueError("Output directory must not be a source, sample, or hidden directory")

    def source(self, path: str) -> Path:
        target = (self.root / path).resolve(strict=True)
        if not target.is_relative_to(self.root) or target.suffix.lower() != ".ldr":
            raise ValueError("Read path must be an .ldr file inside workspace")
        if not target.is_file() or target.stat().st_size > MAX_SIZE:
            raise ValueError("Not a file or exceeds 16 MiB limit")
        return target

    def load(self, path: str, *, strict_crc: bool = True) -> Document:
        with self.source(path).open("rb") as stream:
            return parse(stream.read(MAX_SIZE + 1), strict_crc=strict_crc)

    def architecture_policy(self) -> dict[str, Any]:
        return load_policy(self.root).model_dump()

    def load_pdw(self, path: str) -> bytes:
        target = (self.root / path).resolve(strict=True)
        if not target.is_relative_to(self.root) or target.suffix.lower() != ".pdw":
            raise ValueError("PDW template must be an .pdw file inside workspace")
        if not target.is_file() or target.stat().st_size > MAX_SIZE:
            raise ValueError("PDW template is not a file or exceeds 16 MiB")
        with target.open("rb") as stream:
            return stream.read(MAX_SIZE + 1)

    def inspect_pdw(
        self, path: str, section_exports: dict[str, str] | None = None
    ) -> dict[str, Any]:
        project = parse_pdw_project(self.load_pdw(path), inspection=True)
        exports: dict[str, list[bytes]] = {}
        for unit, export_path in (section_exports or {}).items():
            exports[unit] = self._section_payloads(
                export_path, unit, project.model, len(project.program)
            )
        try:
            rungs = [
                r.model_dump() for r in parse_pdw(rename_project(project.raw, "Project0")).rungs
            ]
        except ValueError:
            rungs = None
        return {
            **project.describe(),
            "instruction_report": inspect_instructions(project, load_policy(self.root), exports),
            "rungs": rungs,
            "size": len(project.raw),
            "sha256": hashlib.sha256(project.raw).hexdigest(),
            "scope": "Known container checks and metadata; instructions and opaque memory "
            "are not fully validated",
        }

    def _section_payloads(self, path: str, unit: str, model: str, program_size: int) -> list[bytes]:
        document = self.load(path)
        if (
            document.tail != FOOTER
            or inspection_header_profile(document.header) != MODEL_PROFILES[model]
            or any(r.trailer != b"\x01\x00\x00" and r.comment is None for r in document.records)
        ):
            raise ValueError(f"Unsupported section export for {unit}")
        payloads = [record.payload for record in reversed(document.records)]
        if sum(map(len, payloads)) > program_size:
            raise ValueError(f"Section export exceeds PDW program size for {unit}")
        return payloads

    def patch_pdw_section(
        self,
        name: str,
        source_path: str,
        section: str,
        section_export: str,
        first: int,
        count: int,
        replacement: list[Network],
        routines: list[list[Network]],
        io_contract: IOContract,
    ) -> dict[str, Any]:
        target = self._new_output_path(name, ".pdw")
        project = parse_pdw_project(self.load_pdw(source_path), inspection=True)
        profile = MODEL_PROFILES[project.model]
        profile_ladder = Ladder.model_validate({"profile": profile, "networks": replacement})
        parts = [
            profile_ladder,
            *[
                Ladder.model_validate({"profile": profile, "networks": routine})
                for routine in routines
            ],
        ]
        source = Ladder(
            profile=profile_ladder.profile,
            networks=[network for part in parts for network in part.networks],
        )
        self.architecture(source)
        writer_report(source, strict=True)
        check_io(set(device_references(list(enumerate(source.networks)))["devices"]), io_contract)
        lowered_parts = []
        for part in parts:
            lowered, layout = lower_ladder(part)
            self.architecture(lowered)
            self.check_layout(layout)
            report = validation(lowered, link_pdw_calls=True)
            if not report["valid"]:
                raise ValueError(str(report["errors"]))
            lowered_parts.append(lowered.networks)
        payloads = self._section_payloads(
            section_export, section, project.model, len(project.program)
        )
        data, offsets = edit_main_section(
            project, section, payloads, first, count, lowered_parts[0], lowered_parts[1:]
        )
        parsed = parse_pdw_project(data, inspection=True)
        emitted = []
        for address, network in offsets:
            size = len(compile_network(network))
            actual = decode_network(parsed.plain[address : address + size])
            if actual is None:
                raise ValueError("Edited PDW failed emitted network decode")
            emitted.append(actual)
        ladder = Ladder(profile=profile_ladder.profile, networks=emitted)
        architecture = self.architecture(ladder)
        writers = writer_report(ladder, strict=True)
        io_report = check_io(
            set(device_references(list(enumerate(emitted)))["devices"]), io_contract
        )
        with target.open("xb") as stream:
            stream.write(data)
        return {
            "path": str(target),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": "pdw",
            "project": parsed.describe(),
            "architecture": architecture,
            "writers": writers,
            "io_contract": io_report,
            "verification": {
                "offline": "Verified section boundaries, preserved memory and emitted CALL targets",
                "mcp_simulation": "not run",
                "gui": "not verified",
                "real_plc": "not verified",
            },
        }

    def rewrite_pdw_metadata(
        self,
        name: str,
        source_path: str,
        *,
        project_name: str | None = None,
        status_pages: list[PdwStatusPage] | None = None,
        tables: list[dict[str, Any]] | None = None,
        normalize_component_names: bool = False,
    ) -> dict[str, Any]:
        original = self.load_pdw(source_path)
        data = rewrite_metadata(
            repair_component_name_padding(original) if normalize_component_names else original,
            Path(name).stem if project_name is None else project_name,
            status_pages=status_pages,
            tables=tables,
        )
        project = parse_pdw_project(data, inspection=True)
        target = self._new_output_path(name, ".pdw")
        with target.open("xb") as stream:
            stream.write(data)
        return {
            "path": str(target),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "source_sha256": hashlib.sha256(original).hexdigest(),
            "format": "pdw",
            "experimental": False,
            "project": project.describe(),
            "verification": {
                "offline": "Program/other records unchanged; verified name padding normalized"
                if normalize_component_names
                else "Stored main and secondary memories and unrelated records unchanged",
                "program_sha256": hashlib.sha256(project.program).hexdigest(),
                "mcp_simulation": "not run; original instructions retained without recompilation",
                "gui": "not verified for this artifact",
                "real_plc": "not verified",
            },
        }

    def generate_project_pdw(
        self,
        name: str,
        template_path: str | None,
        ladder: Ladder,
        io_contract: IOContract,
        acceptance: list[AcceptanceCase] | None = None,
        *,
        sections: list[PdwSection] | None = None,
        comments: list[ComponentComment] | None = None,
        require_acceptance: bool = False,
        module_order: list[str] | None = None,
        module_template_paths: list[str] | None = None,
        project_name: str | None = None,
        status_pages: list[PdwStatusPage] | None = None,
        tables: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        template = (
            new_project(ladder.profile) if template_path is None else self.load_pdw(template_path)
        )
        project = parse_pdw_project(template, inspection=True)
        expected_profile = MODEL_PROFILES.get(project.model)
        if expected_profile is None:
            raise ValueError(
                f"PDW model {project.model} is inspection-only; no matching Ladder profile"
            )
        if ladder.profile != expected_profile:
            raise ValueError(f"PDW template requires ladder.profile={expected_profile}")
        if module_template_paths and module_order is None:
            raise ValueError("Module catalogs require an explicit module_order")
        module_payload = None
        if module_order is not None:
            catalogs = [project.module_payload]
            for path in module_template_paths or []:
                catalogs.append(parse_pdw_project(self.load_pdw(path)).module_payload)
            module_payload = select_modules(catalogs, module_order)
        if require_acceptance and not acceptance:
            raise ValueError("PDW executable acceptance cases required; no file written")
        self.architecture(ladder)
        writer_report(ladder, strict=True)
        check_io(set(device_references(list(enumerate(ladder.networks)))["devices"]), io_contract)
        source_report = check_acceptance(ladder, acceptance) if acceptance is not None else None
        if source_report is not None and not source_report["passed"]:
            raise ValueError("PDW source acceptance failed; no file written")
        lowered, layout = lower_ladder(ladder)
        self.architecture(lowered)
        self.check_layout(layout)
        writer_report(lowered, strict=True)
        if sections and len(lowered.networks) != len(ladder.networks):
            raise ValueError("PDW section indexes require unchanged network count after lowering")
        report = validation(lowered)
        if not report["valid"]:
            raise ValueError(str(report["errors"]))
        payloads = [compile_network(n) for n in lowered.networks]
        # Full-program relocation for control flow has not been verified in PDW.
        forbidden = {"jmp", "call", "for", "next", "break", "lbl", "mc", "mce"}
        has_subprograms = bool(sections and any(section.subprogram for section in sections))
        if has_subprograms:
            forbidden.remove("lbl")
            execution_order(lowered)
        if not has_subprograms and any(
            n.action is not None and n.action.type in {"table_call", "return", "program_end"}
            for n in lowered.networks
        ):
            raise ValueError("Subroutine calls/RETURN/END require explicit subprogram sections")
        if any(n.action is not None and n.action.type in forbidden for n in lowered.networks):
            raise ValueError("PDW control-flow serialization is not verified; no file written")
        metadata = sections or [PdwSection(network_index=0, name="MAIN")]
        data, offsets = build_pdw_project(
            template,
            payloads,
            metadata,
            [n.comment for n in lowered.networks],
            comments or [],
            module_payload,
            status_pages,
            tables,
        )
        data = rename_project(
            data, Path(name).stem if project_name is None else project_name, inspection=True
        )
        parsed = parse_pdw_project(data, inspection=True)
        networks = []
        for offset, payload in zip(offsets, payloads, strict=True):
            raw = parsed.plain[offset : offset + len(payload)]
            n = decode_network(raw)
            if n is None or compile_network(n) != raw:
                raise ValueError("PDW emitted instruction decode failed; no file written")
            networks.append(n)
        emitted = Ladder(profile=ladder.profile, networks=networks)
        architecture = self.architecture(emitted)
        writers = writer_report(emitted, strict=True)
        io_report = check_io(
            set(device_references(list(enumerate(emitted.networks)))["devices"]), io_contract
        )
        emitted_report = check_acceptance(emitted, acceptance) if acceptance is not None else None
        if emitted_report is not None and not emitted_report["passed"]:
            raise ValueError("PDW emitted acceptance failed; no file written")
        target = self._new_output_path(name, ".pdw")
        with target.open("xb") as stream:
            stream.write(data)
        return {
            "path": str(target),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": "pdw",
            "experimental": False,
            "project": parsed.describe(),
            "architecture": architecture,
            "io_contract": io_report,
            "writers": writers,
            "layout": layout,
            "acceptance": source_report,
            "compiled_acceptance": emitted_report,
            "network_offsets": offsets,
            "project_source": "direct" if template_path is None else "template",
            "timer_settings": timer_settings(list(enumerate(networks))),
            "verification": {
                "offline": "Decoded emitted PDW network bytes and known checksums",
                "mcp_simulation": "passed" if acceptance else "not run",
                "gui": "not verified for this artifact",
                "real_plc": "not verified",
            },
            "warnings": [
                f"Direct {parsed.model} generation uses WinProLadder v3.32 empty-project defaults"
                if template_path is None
                else "Sample-bound CPU layout; opaque settings and module parameters retained",
                "Module order is serialized only; hardware compatibility and capacity not verified",
                "Timer timing depends on project configuration; direct mode uses v3.32 defaults",
                "FUNC199 and control-flow generation are not implemented",
                "Embedded SECT length extrapolation requires GUI verification for new text sizes",
            ],
        }

    def generate_pdw(
        self,
        name: str,
        template_path: str,
        rungs: list[PdwRung],
        io_contract: IOContract,
        acceptance: list[AcceptanceCase] | None = None,
        *,
        project_name: str | None = None,
    ) -> dict[str, Any]:
        if not 1 <= len(rungs) <= 2:
            raise ValueError("PDW supports one or two rungs only; no file written")
        source = as_ladder(rungs)
        self.architecture(source)
        writers = writer_report(source, strict=True)
        used: set[str] = {name for r in rungs for name in (r.input, r.output)}
        io_report = check_io(used, io_contract)
        source_acceptance = check_acceptance(source, acceptance) if acceptance is not None else None
        if source_acceptance is not None and not source_acceptance["passed"]:
            raise ValueError("PDW source acceptance failed; no file written")
        template = self.load_pdw(template_path)
        parse_pdw_project(template)
        data = replace_rungs(rename_project(template, "Project0"), rungs)
        parse_pdw_project(data)
        emitted = as_ladder(list(parse_pdw(data).rungs))
        architecture = self.architecture(emitted)
        writer_report(emitted, strict=True)
        emitted_acceptance = (
            check_acceptance(emitted, acceptance) if acceptance is not None else None
        )
        if emitted_acceptance is not None and not emitted_acceptance["passed"]:
            raise ValueError("PDW emitted acceptance failed; no file written")
        data = rename_project(data, Path(name).stem if project_name is None else project_name)
        target = self._new_output_path(name, ".pdw")
        with target.open("xb") as stream:
            stream.write(data)
        return {
            "path": str(target),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": "pdw",
            "model": "FBs-60MC",
            "project_name": parse_pdw_project(data).describe()["project_name"],
            "experimental": False,
            "rungs": [r.model_dump() for r in rungs],
            "io_contract": io_report,
            "architecture": architecture,
            "writers": writers,
            "acceptance": source_acceptance,
            "compiled_acceptance": emitted_acceptance,
            "artifact_validation": {"emitted_bytes_decoded": True, "lowering": "not required"},
            "verification": {
                "offline": "Structure and emitted instructions checked",
                "mcp_simulation": "acceptance cases passed" if acceptance else "not run",
                "gui": "not verified for this artifact",
                "real_plc": "not verified",
            },
            "warnings": [
                "Sample-bound template replacement, not general PDW generation",
                "Other project settings are retained from the local template",
            ],
        }

    def architecture(self, ladder: Ladder, *, enforce: bool = True) -> dict[str, Any]:
        policy = load_policy(self.root)
        return (
            enforce_architecture(ladder, policy) if enforce else architecture_report(ladder, policy)
        )

    def check_layout(self, layout: dict[str, Any]) -> None:
        if load_policy(self.root).forbid_m_to_m and layout["helper_devices"]:
            raise ValueError(
                "Workspace architecture forbids automatically lowered relay helpers; no "
                "file written. "
                "This condition requires an unsampled connected branch encoding; simplify the "
                "condition or use supported native instructions, never disguised relay chains."
            )

    def _new_output_path(self, name: str, suffix: str) -> Path:
        if (
            not name
            or Path(name).name != name
            or any(c in name for c in "/\\:")
            or any(c in name for c in '<>"|?*')
            or Path(name).is_reserved()
            or Path(name).suffix.lower() != suffix
            or name.startswith(".")
        ):
            raise ValueError(f"Output must be a plain {suffix} filename")
        self.output.mkdir(parents=True, exist_ok=True)
        if self.output.resolve() != self.output:
            raise ValueError("Output directory changed through a symlink")
        return self.output / name

    def write(self, name: str, document: Document) -> dict[str, Any]:
        # Basename only: no caller-controlled directory traversal or overwrites.
        # Final gate covers create/generate/edit/export and direct service writes.
        # Read/inspect remain available for old or opaque files.
        policy = load_policy(self.root)
        if policy.forbid_m_to_m:
            if document.tail != FOOTER or header_profile(document.header) is None:
                raise ValueError("Cannot enforce architecture on unknown framing; no file written")
            decoded = [
                decode_network(r.payload) if r.trailer == b"\x01\x00\x00" else None
                for r in reversed(document.records)
            ]
            if not decoded or any(n is None for n in decoded):
                raise ValueError("Cannot enforce architecture on opaque networks; no file written")
            enforce_architecture(Ladder(networks=[n for n in decoded if n is not None]), policy)
        target = self._new_output_path(name, ".ldr")
        data = document.encode()
        # Re-parse before touching the output; opaque data is preserved.
        parse(data, strict_crc=False)
        with target.open("xb") as stream:
            stream.write(data)
        return {"path": str(target), "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    def write_status_page(
        self, name: str, page: PdwStatusPage | list[PdwStatusPage]
    ) -> dict[str, Any]:
        """Create and decode standalone monitor pages before exclusive artifact writing."""
        data = render_spf(page)
        decoded = parse_spf(data)
        target = self._new_output_path(name, ".spf")
        with target.open("xb") as stream:
            stream.write(data)
        return {
            "path": str(target),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": "spf",
            "model": "FBs-20MC",
            "page": decoded.page.model_dump() if len(decoded.pages) == 1 else None,
            "pages": [page.model_dump() for page in decoded.pages],
            "page_count": len(decoded.pages),
            "verification": {
                "offline": "Framing and emitted status-page fields decoded and compared",
                "mcp_simulation": "not applicable to monitor-page files",
                "gui": "not verified for this artifact",
                "real_plc": "not verified",
            },
            "warnings": [
                "Standalone SPF framing is limited to the observed FBs-20MC resource header",
                "Cached display values are placeholders, not live PLC readings",
                "The status-record trailer is opaque, not a verified checksum",
            ],
        }

    def inspect_status_page(self, path: str) -> dict[str, Any]:
        """Inspect a workspace-local SPF, including each opaque trailer."""
        source = (self.root / path).resolve(strict=True)
        if not source.is_relative_to(self.root) or source.suffix.lower() != ".spf":
            raise ValueError("Read path must be an .spf file inside workspace")
        if not source.is_file() or source.stat().st_size > MAX_SIZE:
            raise ValueError("Not a file or exceeds 16 MiB limit")
        with source.open("rb") as stream:
            data = stream.read(MAX_SIZE + 1)
        decoded = parse_spf(data)
        return {
            "path": str(source),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": "spf",
            "model": "FBs-20MC",
            "page": decoded.page.model_dump() if len(decoded.pages) == 1 else None,
            "pages": [page.model_dump() for page in decoded.pages],
            "page_count": len(decoded.pages),
            "display": decoded.details if len(decoded.pages) == 1 else None,
            "displays": decoded.displays,
            "record_trailer_hex": decoded.details["record_trailer_hex"]
            if len(decoded.pages) == 1
            else None,
            "record_trailer_status": "opaque; not a verified checksum",
        }

    def write_register_table(
        self, name: str, table: RegisterTableSpec | list[RegisterTableSpec]
    ) -> dict[str, Any]:
        """Decode emitted TAB fields before exclusive output writing."""
        data = render_tab(table)
        decoded = parse_tab(data)
        target = self._new_output_path(name, ".tab")
        with target.open("xb") as stream:
            stream.write(data)
        return {
            "path": str(target),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": "tab",
            "model": "FBs-20MC",
            "table": decoded.tables[0] if len(decoded.tables) == 1 else None,
            "tables": decoded.tables,
            "table_count": len(decoded.tables),
            "verification": {
                "offline": "Table fields and duplicate value buffers decoded and compared",
                "mcp_simulation": "not applicable to table files",
                "gui": "not verified for this artifact",
                "real_plc": "not verified",
            },
            "warnings": [
                "TAB framing is limited to observed FBs-20MC table resources",
                "Project table values do not write or initialize a PLC",
                "The record trailer is not a verified checksum",
                *(
                    ["Fixed 32-bit negative cells combine observed formats; GUI import unverified"]
                    if any(
                        t["allocation"] == "fixed"
                        and not t["signed"]
                        and any(item["value"] < 0 for item in t["items"])
                        for t in decoded.tables
                    )
                    else []
                ),
            ],
        }

    def inspect_register_table(self, path: str) -> dict[str, Any]:
        source = (self.root / path).resolve(strict=True)
        if not source.is_relative_to(self.root) or source.suffix.lower() != ".tab":
            raise ValueError("Read path must be a .tab file inside workspace")
        if not source.is_file() or source.stat().st_size > MAX_SIZE:
            raise ValueError("Not a file or exceeds 16 MiB limit")
        with source.open("rb") as stream:
            data = stream.read(MAX_SIZE + 1)
        decoded = parse_tab(data)
        return {
            "path": str(source),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": "tab",
            "model": "FBs-20MC",
            "table": decoded.tables[0] if len(decoded.tables) == 1 else None,
            "tables": decoded.tables,
            "table_count": len(decoded.tables),
            "record_trailer_hex": data[-8:-6].hex() if len(decoded.tables) == 1 else None,
        }

    def write_component_comments(
        self, name: str, entries: list[ComponentComment]
    ) -> dict[str, Any]:
        """Create a sampled WinProLadder component-comment import file without overwriting."""
        data = render_component_comments(entries)
        target = self._new_output_path(name, ".txt")
        with target.open("xb") as stream:
            stream.write(data)
        return {
            "path": str(target),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "entry_count": len(entries),
            "format": {
                "columns": ["REF", "COMMENT", "DESCRIPTION"],
                "delimiter": "tab",
                "newline": "CRLF",
                "encoding": "CP950/Big5",
                "comment_max_bytes": 16,
            },
        }

    def inspect(self, path: str) -> dict[str, Any]:
        document = self.load(path, strict_crc=False)
        known_order = document.tail == FOOTER
        return {
            "path": str(self.source(path)),
            "size": len(document.encode()),
            "sha256": hashlib.sha256(document.encode()).hexdigest(),
            "header_hex": document.header.hex(" "),
            "record_count": len(document.records),
            "editable": document.editable and header_profile(document.header) is not None,
            "network_order": "reverse" if known_order else "unknown",
            "tail_hex": document.tail.hex(" "),
            "opaque_tail": not known_order,
            "records": [
                {
                    "file_index": i,
                    "network_index": len(document.records) - 1 - i if known_order else None,
                    "offset": r.offset,
                    "payload_length": len(r.payload),
                    "record_length": len(r.body) + 2,
                    "payload_hex": r.payload.hex(" "),
                    "trailer_hex": r.trailer.hex(" "),
                    "crc": r.crc,
                    "crc_valid": r.crc_valid,
                    **({"comment": r.comment} if r.comment is not None else {}),
                }
                for i, r in enumerate(document.records)
            ],
        }

    def read(self, path: str) -> dict[str, Any]:
        document = self.load(path)
        if document.tail != FOOTER:
            raise LdrError(
                "Unknown framing: use inspect_ldr/export_ldr; network order cannot be assigned"
            )
        networks = []
        profile = inspection_header_profile(document.header)
        for index, record in enumerate(reversed(document.records)):
            comment = record.comment
            decoded = (
                decode_network(record.payload)
                if profile is not None
                and (record.trailer == b"\x01\x00\x00" or comment is not None)
                else None
            )
            networks.append(
                {
                    "index": index,
                    "offset": record.offset + 6,
                    "status": "decoded_supported" if decoded else "opaque",
                    "logic": decoded.model_dump() if decoded else None,
                    "description": describe(decoded)
                    if decoded
                    else "Opaque: unsupported instruction or framing",
                    "raw_payload_hex": record.payload.hex(" "),
                    **({"comment": comment} if comment is not None else {}),
                }
            )
        return {
            "networks": networks,
            "timer_settings": timer_settings(
                [
                    (
                        index,
                        Network.model_validate(item["logic"]) if item["logic"] else None,
                    )
                    for index, item in enumerate(networks)
                ]
            ),
            "ladder": {
                "profile": profile,
                "networks": [item["logic"] for item in networks],
            }
            if networks and all(item["logic"] is not None for item in networks)
            else None,
            "sha256": hashlib.sha256(document.encode()).hexdigest(),
            "editable": document.editable and header_profile(document.header) is not None,
            "note": "Decoded semantics use the documented subset; opaque networks are preserved.",
        }

    def analyze(self, path: str) -> dict[str, Any]:
        result = self.read(path)
        references = device_references(
            [
                (item["index"], Network.model_validate(item["logic"]) if item["logic"] else None)
                for item in result["networks"]
            ]
        )
        return {
            "sha256": result["sha256"],
            "network_count": len(result["networks"]),
            "decoded_count": sum(item["logic"] is not None for item in result["networks"]),
            "networks": [
                {
                    "index": item["index"],
                    "status": item["status"],
                    "description": item["description"],
                }
                for item in result["networks"]
            ],
            "references": references,
            "timer_settings": result["timer_settings"],
            "warnings": [
                "Analysis is incomplete: opaque networks or unresolved runtime references "
                "may contain additional devices; see reference_uncertainties."
            ]
            if not references["complete"]
            else [],
        }

    def compare(self, left_path: str, right_path: str) -> dict[str, Any]:
        left = self.load(left_path, strict_crc=False)
        right = self.load(right_path, strict_crc=False)
        for doc in (left, right):
            if doc.tail != FOOTER or header_profile(doc.header) is None:
                raise LdrError("Network comparison requires sampled header and known footer")
            if len(doc.records) > 2000:
                raise LdrError("Comparison is limited to 2000 networks per file")
        lrecords, rrecords = list(reversed(left.records)), list(reversed(right.records))
        matcher = SequenceMatcher(
            a=[r.encode() for r in lrecords], b=[r.encode() for r in rrecords], autojunk=False
        )
        changes = []
        for tag, i, j, k, end in matcher.get_opcodes():
            if tag != "equal":
                changes.append(
                    {
                        "operation": tag,
                        "left_range": [i, j],
                        "right_range": [k, end],
                        "left": [
                            {
                                "index": n,
                                "payload_hex": lrecords[n].payload.hex(" "),
                                "trailer_hex": lrecords[n].trailer.hex(" "),
                                "crc": lrecords[n].crc,
                                "crc_valid": lrecords[n].crc_valid,
                            }
                            for n in range(i, j)
                        ],
                        "right": [
                            {
                                "index": n,
                                "payload_hex": rrecords[n].payload.hex(" "),
                                "trailer_hex": rrecords[n].trailer.hex(" "),
                                "crc": rrecords[n].crc,
                                "crc_valid": rrecords[n].crc_valid,
                            }
                            for n in range(k, end)
                        ],
                    }
                )
        return {
            "byte_identical": left.encode() == right.encode(),
            "left_sha256": hashlib.sha256(left.encode()).hexdigest(),
            "right_sha256": hashlib.sha256(right.encode()).hexdigest(),
            "left_count": len(lrecords),
            "right_count": len(rrecords),
            "changes": changes,
            "note": (
                "Display-order ranges are [start, end). Exact-record alignment; "
                "duplicate networks may align ambiguously. No semantic equivalence claim."
            ),
        }

    def create(
        self,
        name: str,
        ladder: Ladder,
        allow_unverified: bool = False,
        *,
        acceptance: list[AcceptanceCase] | None = None,
        io_contract: IOContract | None = None,
        require_acceptance: bool = False,
        strict_writers: bool = False,
    ) -> dict[str, Any]:
        profile_explicit = "profile" in ladder.model_fields_set
        with generation_stage("source_validation", ladder):
            if any(
                n.action is not None and n.action.type in {"table_call", "program_end", "return"}
                for n in ladder.networks
            ):
                execution_order(ladder)
            if require_acceptance and acceptance is None:
                raise ValueError("Executable acceptance cases are required; no file written")
            source_acceptance = (
                check_acceptance(ladder, acceptance) if acceptance is not None else None
            )
            if source_acceptance is not None and not source_acceptance["passed"]:
                raise ValueError(f"Acceptance failed; no file written: {source_acceptance}")
            self.architecture(ladder)
            source_writers = writer_report(ladder, strict=strict_writers)
            source_devices = set(device_references(list(enumerate(ladder.networks)))["devices"])
            # Lowering must preserve physical I/O even without an explicit contract.
            contract = io_contract or IOContract(
                inputs=sorted(d for d in source_devices if d.startswith("X")),
                outputs=sorted(d for d in source_devices if d.startswith("Y")),
            )
            check_io(source_devices, contract)
        with generation_stage("lowering", ladder):
            lowered, layout = lower_ladder(ladder)
            self.architecture(lowered)
            self.check_layout(layout)
            lowered_writers = writer_report(lowered, strict=strict_writers)
        ladder = lowered
        with generation_stage("encoding", ladder):
            result = validation(ladder)
            if not result["valid"]:
                raise ValueError(str(result["errors"]))
            evidence = cast(dict[str, Any], result["evidence"])
        with generation_stage("import_verification", ladder):
            if not evidence["gui"]["exact_payload_anchor"] and not allow_unverified:
                raise ValueError(
                    "Composition not import-verified; validate_ladder first "
                    "and explicitly set allow_unverified=true for a candidate"
                )
        with generation_stage("encoding", ladder):
            records = tuple(Record.create(compile_network(n)) for n in reversed(ladder.networks))
            document = Document(default_header(ladder.profile), records, FOOTER)
        with generation_stage("artifact_validation", ladder):
            # Replay emitted bytes before writing; source-only checks miss compiler errors.
            parsed = parse(document.encode())
            decoded = [decode_network(r.payload) for r in reversed(parsed.records)]
            if any(n is None for n in decoded):
                raise ValueError("Generated network failed semantic decode; no file written")
            emitted = Ladder(profile=ladder.profile, networks=[n for n in decoded if n is not None])
            architecture = self.architecture(emitted)
            emitted_writers = writer_report(emitted, strict=strict_writers)
            io_report = check_io(
                set(device_references(list(enumerate(emitted.networks)))["devices"]), contract
            )
            emitted_report = (
                check_acceptance(emitted, acceptance) if acceptance is not None else None
            )
            if emitted_report is not None and not emitted_report["passed"]:
                raise ValueError(f"Compiled acceptance failed; no file written: {emitted_report}")
            emitted_timer_settings = timer_settings(list(enumerate(emitted.networks)))
        profile_selection = (
            {"target_profile": ladder.profile}
            if profile_explicit
            else {
                "assumed_profile": ladder.profile,
                "profile_warning": (
                    "No target profile was supplied; generated with the default sampled profile."
                    + (
                        " Timer time-base configuration is not verified."
                        if emitted_timer_settings is not None
                        else ""
                    )
                ),
            }
        )
        return {
            **self.write(name, document),
            "validation": result,
            "architecture": architecture,
            "profile": ladder.profile,
            **profile_selection,
            "layout_normalized_networks": layout["normalized_networks"],
            "layout": layout,
            "generation_recovery": recovery_report(layout),
            "io_contract": io_report,
            "timer_settings": emitted_timer_settings,
            "symbols": ladder.symbols,
            "network_notes": [
                {"index": i, "comment": n.comment, "logic": describe(n)}
                for i, n in enumerate(ladder.networks)
            ],
            "annotation_scope": "Symbols/comments are metadata, not embedded LDR comments",
            "compiled_acceptance": emitted_report,
            "acceptance": source_acceptance,
            "behavior_verification": behavior_verification(
                acceptance,
                source_acceptance,
                emitted_report,
                required=require_acceptance,
            ),
            "writer_policy": {
                "source": source_writers,
                "lowered": lowered_writers,
                "emitted": emitted_writers,
            },
            "artifact_validation": {
                "crc_valid": True,
                "decoded_networks": len(emitted.networks),
                "scope": "Exact emitted LDR bytes; offline model, not GUI or PLC validation",
            },
        }

    def generate(
        self,
        name: str,
        ladder: Ladder,
        acceptance: list[AcceptanceCase] | None = None,
        *,
        io_contract: IOContract | None = None,
        require_acceptance: bool = False,
        strict_writers: bool = False,
    ) -> dict[str, Any]:
        result = self.create(
            name,
            ladder,
            allow_unverified=True,
            acceptance=acceptance,
            io_contract=io_contract,
            require_acceptance=require_acceptance,
            strict_writers=strict_writers,
        )
        return {
            **result,
            "design_summary": [describe(n) for n in ladder.networks],
            "encoding_policy": "Inferred compiler enabled; see validation warnings.",
            "next_step": "Import the file into WinProLadder; no physical PLC operation performed.",
        }

    def export(self, path: str, name: str) -> dict[str, Any]:
        document = self.load(path, strict_crc=False)
        return {
            **self.write(name, document),
            "byte_identical": True,
            "warnings": []
            if document.editable
            else ["Unknown framing/trailer or invalid CRC; preserved exactly, not repaired."],
        }

    def generate_design(
        self,
        name: str,
        ladder: Ladder,
        design: dict[str, Any],
        acceptance: list[AcceptanceCase] | None = None,
        *,
        io_contract: IOContract | None = None,
        require_acceptance: bool = False,
        strict_writers: bool = True,
    ) -> dict[str, Any]:
        result = {
            **self.generate(
                name,
                ladder,
                acceptance,
                io_contract=io_contract,
                require_acceptance=require_acceptance,
                strict_writers=strict_writers,
            ),
            "design": design,
        }
        report = Path(result["path"] + ".design.json")
        try:
            with report.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, ensure_ascii=False, indent=2)
        except OSError as error:
            # The LDR already exists and must remain accessible even if report writing fails.
            result["design_report_warning"] = f"LDR created; companion report not saved: {error}"
        else:
            result["design_report"] = str(report)
        return result

    def edit(
        self,
        path: str,
        name: str,
        operation: str,
        index: int,
        network: Network | None,
        allow_unverified: bool,
        *,
        io_contract: IOContract,
        strict_writers: bool = True,
    ) -> dict[str, Any]:
        document = self.load(path)
        if not document.editable:
            raise LdrError("Cannot edit unknown framing/trailers or invalid CRC")
        if header_profile(document.header) is None:
            raise LdrError(
                "Editing requires an exact sampled FBs-20MC, FBs-24MA or FBs-32MA header"
            )
        if not allow_unverified:
            raise ValueError(
                "Edited program requires import verification; explicitly set allow_unverified=true"
            )
        records = list(reversed(document.records))
        if operation not in {"replace", "insert", "delete"}:
            raise ValueError("Unknown edit operation")
        limit = len(records) + (operation == "insert")
        if isinstance(index, bool) or not 0 <= index < limit:
            raise ValueError("Network index out of range")
        context = [decode_network(r.payload) for r in records]
        source_networks = list(context)
        if operation == "delete":
            if network is not None or len(records) == 1:
                raise ValueError("Delete requires no network and must leave at least one network")
            source_networks.pop(index)
        else:
            if network is None:
                raise ValueError("Replacement/insertion requires a network")
            source_networks[index : index + (operation == "replace")] = [network]
        if any(n is None for n in source_networks):
            raise ValueError("Cannot validate edit I/O and writers with opaque networks")
        profile = header_profile(document.header)
        assert profile is not None
        source = Ladder(profile=profile, networks=[n for n in source_networks if n is not None])
        self.architecture(source)
        source_writers = writer_report(source, strict=strict_writers)
        check_io(set(device_references(list(enumerate(source.networks)))["devices"]), io_contract)
        if operation == "delete":
            records.pop(index)
        else:
            assert network is not None
            if any(n is None for n in context) and any(
                needs_lowering(network, i, e) for i, e in enumerate(expressions(network))
            ):
                raise ValueError("Cannot allocate helpers safely with opaque networks")
            known = [n for n in context if n is not None]
            reserved = memory_used(Ladder(networks=known)) if known else set()
            self.architecture(Ladder(networks=[network]))
            lowered, edit_layout = lower_ladder(Ladder(networks=[network]), reserved)
            self.architecture(lowered)
            self.check_layout(edit_layout)
            lowered_program = Ladder(
                profile=profile,
                networks=source.networks[:index] + lowered.networks + source.networks[index + 1 :],
            )
            self.architecture(lowered_program)
            writer_report(lowered_program, strict=strict_writers)
            check_io(
                set(device_references(list(enumerate(lowered_program.networks)))["devices"]),
                io_contract,
            )
            replacement = [Record.create(compile_network(n)) for n in lowered.networks]
            records[index : index + (operation == "replace")] = replacement
        if len(records) > 1000:
            raise ValueError("Network limit is 1000")
        edited = Document(document.header, tuple(reversed(records)), document.tail)
        parsed = parse(edited.encode())
        decoded = [decode_network(r.payload) for r in reversed(parsed.records)]
        if any(n is None for n in decoded):
            raise ValueError("Edited network failed semantic decode; no file written")
        emitted = Ladder(profile=profile, networks=[n for n in decoded if n is not None])
        check = validation(emitted)
        if not check["valid"]:
            raise ValueError(str(check["errors"]))
        emitted_writers = writer_report(emitted, strict=strict_writers)
        io_report = check_io(
            set(device_references(list(enumerate(emitted.networks)))["devices"]), io_contract
        )
        return {
            **self.write(name, edited),
            "io_contract": io_report,
            "writer_policy": {"source": source_writers, "emitted": emitted_writers},
            "warnings": check["warnings"],
            "evidence": {
                "gui": {"exact_artifact": False, "exact_payload_anchor": False},
                "plc": {"exact_artifact": False},
            },
            "unchanged_networks_preserved": True,
        }
