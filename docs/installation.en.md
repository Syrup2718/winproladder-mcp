# Installation Guide

[繁體中文](installation.md) | **English**

[Home](project/README.en.md) · [Quick start](quickstart.en.md)

## Requirements

- Windows, macOS, or Linux
- A writable project directory
- Network access for installation and updates; the MCP runs offline afterward

The installer prepares uv, Python 3.12, an isolated environment, and locked dependencies. It does not require administrator privileges or modify the system PATH.

## Get the Project

Use Git if you want one-command updates afterward:

```sh
git clone https://github.com/Syrup2718/winproladder-mcp.git
cd winproladder-mcp
```

Alternatively, download a source ZIP from
[GitHub Releases](https://github.com/Syrup2718/winproladder-mcp/releases), extract it and enter
the project directory. See [Updating and Removing](#updating-and-removing) for ZIP updates.

## Automatic Installation

Windows PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

macOS / Linux:

```sh
sh install.sh
```

Before completing, the installer performs a real stdio MCP self-check covering the tool list, `.ldr` generation, acceptance, SHA-256, file download, and component-comment output.

## Connect an MCP Client

Setup displays a numbered client menu:

```text
1) Codex
2) Claude Desktop
3) Cursor
4) Claude Code
5) Gemini CLI
6) VS Code / Insiders (Copilot)
7) Windsurf (legacy)
8) Devin Local
0) Manual snippets only (default)
```

Choosing a client adds or updates its user-level `winproladder` entry while preserving other
servers and application settings. Before changing an existing file, setup creates a unique
`.bak` backup alongside it. Invalid or unsupported configurations are left untouched.
Reinstalling identical settings does not create another backup.

| Client | Default configuration location |
| --- | --- |
| [Codex](https://developers.openai.com/codex/mcp/) | `~/.codex/config.toml`, or `config.toml` inside `CODEX_HOME` when set |
| [Claude Desktop](https://modelcontextprotocol.io/docs/develop/connect-local-servers) | Windows: `%APPDATA%/Claude/claude_desktop_config.json`; macOS: `~/Library/Application Support/Claude/claude_desktop_config.json` |
| [Cursor](https://cursor.com/docs/context/mcp) | `~/.cursor/mcp.json` |
| [Claude Code](https://code.claude.com/docs/en/mcp) | User-level `mcpServers` in `~/.claude.json` |
| [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/) | `~/.gemini/settings.json` |
| [VS Code / Insiders (Copilot)](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) | `~/.copilot/mcp-config.json`, or inside `COPILOT_HOME` when set |
| Windsurf (legacy) | `~/.codeium/windsurf/mcp_config.json` |
| [Devin Local](https://docs.devin.ai/cli/extensibility/mcp/configuration) | Windows: `%APPDATA%/devin/mcp_config.json`; macOS / Linux: `~/.config/devin/mcp_config.json` |

`vscode` uses the current native Copilot configuration, not the legacy Local harness's
`servers` format. For older VS Code versions, portable installations or other profiles,
configure manually using that version's documentation. Legacy Windsurf and Devin Local
use different paths; choose the application you actually use.

Setup prints the configuration and backup paths. Restart or reconnect your client and
enable/approve `winproladder` if prompted. Passing the server self-check does not establish
that the client has loaded the configuration.

To select a client without the menu:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Client codex
```

```sh
sh install.sh "." codex
```

Values are `codex`, `claude`, `cursor`, `claude-code`, `gemini`, `vscode`, `windsurf`, `devin`, `manual` and `ask`. Without an interactive terminal,
`ask` produces snippets only. For nonstandard client locations, pass PowerShell's
`-ClientConfig "config-path"` or the shell script's third argument. Claude Desktop on Linux
requires an explicit configuration path.

The installer always creates two configuration fragments:

- `.install/mcp-config.json`: `mcpServers` format
- `.install/mcp-config.toml`: `mcp_servers` format

With `manual`, choose the format supported by your client and merge only the `winproladder`
entry. Do not replace the rest of your existing configuration. Entries contain absolute local
paths, so rerun setup after moving the project or changing computers.

## Custom Workspace

Outputs go to the project's `artifacts/` directory by default. You may use a separate workspace:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Workspace "C:\Ladder Work"
```

```sh
sh install.sh "$HOME/Ladder Work"
```

A new workspace receives a strict `.winproladder-policy.json`. An existing policy is never overwritten or weakened.

## Manual Installation

Developers with uv already installed can run:

```sh
uv sync --locked --python 3.12
uv run python -m winproladder_mcp.setup check
uv run python -m winproladder_mcp.setup config --format json
```

## Updating and Removing

### Git Installations

Stop the MCP server for this installation, then run one command in the original **Git clone**:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1
```

```sh
sh update.sh
```

The updater fetches the latest development revision from the configured `origin/main`, fast-forwards
the source, runs `uv sync --locked --no-dev`, and performs the MCP self-check. Reconnect the client
after success. Existing client settings, workspace, policy, and artifacts are preserved, without
another client selection menu.
Tracked changes, extra local commits, other branches, and detached tags stop the update;
the updater never resets, stashes, or switches branches. Network, dependency, and self-check errors
report failure. If the source has already advanced, it is not rolled back; fix the cause and retry.

### First Update from an Older Version

For Git installations without an updater, bootstrap once with:

```powershell
git pull --ff-only origin main; if ($LASTEXITCODE -eq 0) { powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1 }
```

```sh
git pull --ff-only origin main && sh update.sh
```

Before this first bootstrap, confirm you are on `main` with no local commits or tracked changes.

### ZIP and Manual Installations

ZIP downloads have no Git history and cannot use the updater. Download the new source into a new
folder and reinstall with the original workspace, then reconnect with the updated client paths.
Manual uv installations should use the manual procedure above.

### Moving and Removing

- Do not copy an old `.install/venv` after moving the project; reinstall in the new location.
- To remove the MCP, first delete the `winproladder` client entry, then remove `.install`. Preserve user-generated files separately.

## Troubleshooting

| Problem | Resolution |
| --- | --- |
| Network, proxy, or certificate error | Configure an organization-approved proxy and certificates, then retry. Do not disable TLS verification. |
| PowerShell blocks the script | Follow your organization's policy or use the manual uv procedure above. |
| `--locked` fails | Confirm that `pyproject.toml` and `uv.lock` come from the same revision. |
| The client cannot start the server | Confirm the configured absolute paths still exist, reinstall, and reconnect. |
| Chinese text displays incorrectly | Configuration files use UTF-8; open them with a UTF-8-capable editor. |

The server defaults to compact responses, and installation still passes `--compact-responses`
explicitly. This shortens response content without reducing schemas or validation. Use
`--full-responses` when complete diagnostic metadata is needed.
