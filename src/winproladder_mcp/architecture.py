"""Workspace architecture rules, enforced on source and exact emitted networks."""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, StrictBool

from .ir import Ladder, MasterControl, MasterEnd, Network, comparison_reads, network_coils
from .layout import expressions
from .logic import contacts

POLICY_FILE = ".winproladder-policy.json"
SYSTEM_M_OUTPUTS = {"M1952": "RTC write/read mode", "M1957": "timer current-value mode"}


class ArchitecturePolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    forbid_m_to_m: StrictBool = False
    # Native function results require an explicit policy opt-in.
    allow_function_m_to_m: StrictBool = False


def function_m_outputs(network: Network) -> set[str]:
    """Only actual function pins qualify, never unrelated ordinary coils/helpers."""
    if network.block is not None or network.comparison_chain:
        coils = network_coils(network)
    elif network.action is not None:
        # network_coils always prefixes ordinary coils, then appends function pins.
        coils = network_coils(network)[len(network.coils) :]
    else:
        coils = []
    return {f"M{c.address}" for c in coils if c.device == "M"}


def load_policy(root: Path) -> ArchitecturePolicy:
    """Reload each operation; invalid policy must never silently disable the guard."""
    path = root / POLICY_FILE
    if not path.exists():
        return ArchitecturePolicy()
    if path.stat().st_size > 65536:
        raise ValueError("Architecture policy exceeds 64 KiB")
    return ArchitecturePolicy.model_validate(json.loads(path.read_text(encoding="utf-8")))


def architecture_report(ladder: Ladder, policy: ArchitecturePolicy) -> dict[str, Any]:
    violations = []
    allowed_functions = []
    allowed_system_flags = []
    master_reads: dict[int, set[str]] = {}
    for index, network in enumerate(ladder.networks):
        if isinstance(network.action, MasterEnd):
            master_reads.pop(network.action.number, None)
        reads = {
            name for expr in expressions(network) for name in contacts(expr) if name.startswith("M")
        }
        reads |= {name for name in comparison_reads(network) if name.startswith("M")}
        writes = {f"M{c.address}" for c in network_coils(network) if c.device == "M"}
        if isinstance(network.action, MasterControl):
            master_reads[network.action.number] = reads.copy()
        reads |= set().union(*master_reads.values()) if master_reads else set()
        if reads and writes:
            function_outputs = (
                function_m_outputs(network) if policy.allow_function_m_to_m else set()
            )
            # A duplicate plain coil must not be hidden by a function pin of the same name.
            if network.action is not None:
                function_outputs -= {f"M{c.address}" for c in network.coils if c.device == "M"}
            system_outputs = writes & SYSTEM_M_OUTPUTS.keys()
            allowed = function_outputs | system_outputs
            if function_outputs:
                allowed_functions.append(
                    {
                        "network": index,
                        "reads": sorted(reads),
                        "writes": sorted(writes & function_outputs),
                    }
                )
            if system_outputs:
                allowed_system_flags.append(
                    {
                        "network": index,
                        "reads": sorted(reads),
                        "writes": sorted(system_outputs),
                        "functions": {ref: SYSTEM_M_OUTPUTS[ref] for ref in sorted(system_outputs)},
                    }
                )
            if writes - allowed:
                violations.append(
                    {"network": index, "reads": sorted(reads), "writes": sorted(writes - allowed)}
                )
    return {
        "policy": policy.model_dump(),
        "valid": not policy.forbid_m_to_m or not violations,
        "m_to_m_networks": violations,
        "allowed_function_m_to_m": allowed_functions,
        "allowed_system_flag_controls": allowed_system_flags,
        "scope": "M relay copies/chains, implicit MC dependencies and compiler helpers. "
        "Native function results/status pins are allowed when allow_function_m_to_m=true; "
        "documented M1952/M1957 hardware-mode writes are distinguished from relay copies; "
        "ordinary relay coils remain checked",
    }


def enforce_architecture(ladder: Ladder, policy: ArchitecturePolicy) -> dict[str, Any]:
    report = architecture_report(ladder, policy)
    if not report["valid"]:
        details = "; ".join(
            f"N{v['network']:03d}: {','.join(v['reads'])} -> {','.join(v['writes'])}"
            for v in report["m_to_m_networks"][:12]
        )
        raise ValueError(
            "Workspace architecture forbids these M-to-M relay networks; no file written. "
            + details
            + ". Redesign state with native registers/timers/counters; "
            "do not rename relays or introduce helper chains."
        )
    return report
