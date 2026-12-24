# Contributing Guide

[繁體中文](CONTRIBUTING.md) | **English**

[Home](README.en.md) · [Development guide](../development.md) (Traditional Chinese)

## Reporting a Problem

Include the version, environment, minimal reproduction, expected result, and actual error.
For `.ldr`/`.pdw`, prefer public minimal Ladder IR/requirement JSON, CPU model, WinProLadder
version and tool responses; identify direct or template mode for PDW. Keep original projects,
restricted exports and private screenshots in private evidence storage, outside public issues
and the repository.

## Changes and Checks

Follow [AGENTS.md](../../AGENTS.md), then run:

```powershell
uv sync --locked
uv run python scripts/validate.py --quick
```

Before merging, run `uv run python scripts/validate.py --full` to add coverage, the MCP
self-check, and the workspace audit. A pull request should explain what changed, how it was
verified, and any remaining limitations.

Follow the [Git workflow in AGENTS.md](../../AGENTS.md#git-workflow) for branch and PR decisions.
Small changes do not require a PR; when a PR is used, keep one temporary branch per task.

## Adding an Instruction

1. Confirm the documented semantics, operand ranges, and time units.
2. Preserve original exports and screenshots, and verify each encoded field.
3. Implement the model, codecs, resource checks, and I/O checks.
4. Test raw bytes, boundaries, and invalid forms.
5. Update the feature table, capability reports, and examples.

Do not infer an opcode from a FUNC number. Do not claim support for an unverified form. Track encoding, simulation, GUI import, and physical PLC verification separately.

## Commit Guidelines

For SPF reports, provide public page JSON, CPU model and tool responses, distinguishing references
from stored display values. Retain native `.spf` exports privately, outside public issues and fixtures.

- Preserve original samples and save generated files separately.
- Use repository-relative links in documentation. Do not commit local artifacts or vendor PDFs.
- Keep manual titles and page numbers in citations.
- Bump the version or build packages only when explicitly requested by the user.
