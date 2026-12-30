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

## Adding an Instruction

See the [development guide](../development.md#新增指令) for manual evidence, codecs, I/O checks,
and tests. When support or limits change, update the MCP capability reports and
[native instruction table](../supported-functions.md).

## Commit Guidelines

For SPF reports, provide public page JSON, CPU model and tool responses, distinguishing references
from stored display values. Retain native `.spf` exports privately, outside public issues and fixtures.

- Preserve original samples and save generated files separately.
- Use repository-relative links in documentation. Do not commit local artifacts or vendor PDFs.
- Keep manual titles and page numbers in citations.
- Bump the version or build packages only when explicitly requested by the user.
