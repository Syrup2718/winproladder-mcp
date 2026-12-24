<p align="center">
  <img src="../../assets/banner.png" alt="WinProLadder MCP" width="100%">
</p>

<div align="center">
  <h1>WinProLadder MCP</h1>
  <p>Turn control requirements into WinProLadder diagrams and projects with an AI agent</p>
  <p>
    <a href="https://github.com/Syrup2718/winproladder-mcp/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=356f9e"></a>
    <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat&amp;labelColor=555&amp;color=526d82&amp;logo=python&amp;logoColor=white"></a>
    <a href="../../LICENSE"><img alt="License" src="https://img.shields.io/github/license/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=c4a7ff"></a>
    <a href="https://tdqs.dev/reports/qxbass5qty"><img alt="TDQS" src="https://tdqs.dev/reports/qxbass5qty/badge.svg"></a>
    <a href="https://github.com/Syrup2718/winproladder-mcp"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=f2cc60"></a>
  </p>
  <p><a href="../../README.md">繁體中文</a> · <a href="README.zh-CN.md">简体中文</a> · <strong>English</strong></p>
</div>

Connect an AI agent through MCP, describe your requirements, and generate `.ldr` ladder diagrams,
`.pdw` projects, standalone `.spf` monitor pages and `.tab` register tables.

> [!IMPORTANT]
> This is an unofficial offline tool. It does not connect to or download programs to a PLC.

Current source additionally includes unreleased 24MA template recompilation and signed mixed tables.
See the [6NTC guide](../6ntc.md) and [Unreleased changes](CHANGELOG.en.md#unreleased).

## Demo video

<p align="center">
  <a href="https://youtu.be/Ca4wp7I-jjk">
    <img src="https://i.ytimg.com/vi/Ca4wp7I-jjk/maxresdefault.jpg" alt="Watch the 3-minute demo" width="800">
    <br>
    <strong>▶ Watch the 3-minute demo</strong>
  </a>
</p>

## Features

- Generate start/stop, seal-in, timer, counter and sequence controls, with supported native FUNC instructions.
- Create `.pdw` projects directly for supported FBs CPUs, without a template.
- Read, analyze, compare and modify `.ldr` files; generate component comments on request.
- Generate standalone `.spf` monitor pages with names, references, coordinates and display formats.
- Generate single/multi-table `.tab` files with dynamic/fixed allocation, 16/32-bit values and CP950 comments.
- Check I/O, workspace policy and emitted data before writing, with optional offline acceptance cases.

See [Features](FEATURES.en.md), [PDW support](../pdw-format.md) and
[SPF monitor pages](../spf-format.en.md) / [TAB tables](../tab-format.md) for the exact scope.

## Install

Download the source and run from the project directory:

**Windows PowerShell**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

**macOS / Linux**

```sh
sh install.sh
```

Choose a client (Codex, Claude, Cursor, Gemini CLI, VS Code and more) during installation; setup backs up and merges the
configuration. Reconnect afterward, or choose manual snippets for another MCP client.
See the [installation guide](../installation.en.md).

For Git installations, stop the MCP server and run `powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1`
(macOS / Linux: `sh update.sh`) to update while preserving settings.
See [update instructions](../installation.en.md#updating-and-removing) for older versions and ZIP installations.

## Use

Tell the agent the control conditions and physical I/O, for example:

> X0 starts and latches Y0. X1=1 stops it, with stop taking priority. Validate and generate motor.ldr.

For a complete project, specify the CPU and request `.pdw` instead. Ask explicitly for component
comments when needed. For a standalone monitor page, ask for an FBs-20MC `watch.spf` monitoring
R300–R308 in three columns. Outputs default to `artifacts/`; existing files are never overwritten.
For register tables, ask to put two tables at R100 and R200 into one `values.tab`, with 32-bit
values and CP950 comments. Specify the word count explicitly for fixed allocation.

Check the generated file in WinProLadder before hardware testing. Passing offline acceptance
does not establish physical-machine behavior.

## Documentation

[Quick start](../quickstart.en.md) · [FUNC support](../supported-functions.md) ·
[Verification](../verification.en.md) · [All documentation](../README.md)

See the [changelog](CHANGELOG.en.md) for version history and [Contributing](CONTRIBUTING.en.md) for development.

## License

Original source code and documentation: [MIT License](../../LICENSE), Copyright © 2026 syrup2718.
