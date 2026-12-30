# Quick Start

[繁體中文](quickstart.md) | **English**

[Home](project/README.en.md) · [Installation](installation.en.md) · [Features](project/FEATURES.en.md)

## 1. Install

Run the script for your platform from the project directory:

```powershell
# Windows
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

```sh
# macOS / Linux
sh install.sh
```

After the self-check reports `PASS`, choose your MCP client from the menu; setup backs up
and merges its configuration. After `Configured` or `Already configured`, restart or reconnect
the client. If you choose `0`, manually add the `winproladder` entry from
`.install/mcp-config.json` or `.install/mcp-config.toml` instead.

## 2. Describe the Requirement

State the I/O, active polarity, priority, and timing explicitly:

> X0 starts and latches Y0. X1=1 stops it, with stop taking priority. Validate the design and generate motor.ldr.

The MCP checks the X/Y addresses allowed by the request. It does not invent inputs, outputs, or external clocks.

## 3. Download the Files

The result includes a download link for the `.ldr` file and normally saves it under `artifacts/`. High-level recipes also produce a `.ldr.design.json` sidecar containing design assumptions and device allocation. Existing files are not overwritten.

To request component comments, say so explicitly:

> Add component comments: X0 is the start button and Y0 is the motor output.

You will receive a separate CP950/Big5 `.txt` file. It does not modify the `.ldr` file.

## 4. User-Side Acceptance

Import the `.ldr` file into WinProLadder, confirm the PLC model, I/O, and timing settings, then download it to a PLC if physical testing is required. The user performs these steps; offline acceptance is not the same as GUI import or physical PLC verification.

## 5. Generate a PDW Project Directly

Ask the agent to use `generate_project_pdw` with the agreed Ladder IR, I/O contract and matching
profile, omitting `template_path`. For example, FBs-40MC uses `FBs-40MC-test27`; see the
[eight CPU/profile pairs](pdw-format.md#direct-generation-v131).
No empty template or installed WinProLadder is required. New projects have no expansion modules
or communication tables. An optional compatible local template retains existing configuration.
Apply the user-side acceptance checks above to the generated project.

## 6. Generate a standalone SPF monitor page

> Create an FBs-20MC watch.spf monitoring R300–R308 in three columns, displayed as decimal.

The agent uses `generate_status_page` and returns a separate `.spf` download. This creates a
monitor page, requires no Ladder `io_contract`, and does not read or write a PLC. Generated
`0`/`OFF` text is a display placeholder. Use `inspect_status_page` for an existing compatible page.
Support is limited to the observed FBs-20MC header and one page per file;
see [SPF support](spf-format.en.md) for parameters and verification limits.

## 7. Generate single/multi-table TAB files

> Put two register tables at R100 and R200 into one values.tab, with 32-bit values and CP950 comments.

The agent uses `generate_register_table`; `table` accepts one object or a list, with up to 100
uniquely named tables. `inspect_register_table` reads them all. Dynamic allocation omits a fixed
size; fixed allocation requires an explicit `allocation_size` equal to word count. Each 32-bit
cell occupies two words. Files do not initialize, read or write a PLC. See [TAB support](tab-format.md).

## FAQ

| Problem | Suggestion |
| --- | --- |
| The client cannot see the tools | Rerun the installer, update the client configuration, and reconnect. |
| I/O validation fails | Check the addresses, polarity, and `io_contract`. |
| An instruction cannot be generated or simulated | Check its family's encoding and simulation coverage with `get_instruction_capabilities`. |
| The output name already exists | Choose a new output filename. |

See the [usage reference](reference.en.md) for recipes, parameters, and individual schema lookups.
