import asyncio
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from winproladder_mcp.setup import (
    CLIENTS,
    check,
    client_config,
    client_path,
    prepare,
    register_client,
    render_config,
    select_client,
)


@pytest.mark.parametrize("folder", ["folder with spaces", "café Δ", "工作區 🪜"])
def test_portable_config_with_spaces(tmp_path: Path, folder: str) -> None:
    root = tmp_path / folder
    root.mkdir()
    for format_name in ["codex", "json"]:
        output = subprocess.check_output(
            [
                sys.executable,
                "-m",
                "winproladder_mcp.setup",
                "config",
                "--format",
                format_name,
                "--root",
                str(root),
            ],
            text=True,
        )
        if format_name == "codex":
            config = tomllib.loads(output)["mcp_servers"]["winproladder"]
        else:
            config = json.loads(output)["mcpServers"]["winproladder"]
        assert config["command"] == sys.executable
        assert config["args"][-1] == str(root.resolve())


def test_check_without_repository_assets(tmp_path: Path) -> None:
    asyncio.run(check(tmp_path))
    assert (tmp_path / "artifacts/self-check.ldr").stat().st_size == 281
    assert (
        (tmp_path / "artifacts/self-check-comments.txt")
        .read_bytes()
        .startswith(b"REF\tCOMMENT\tDESCRIPTION\r\n")
    )
    assert (tmp_path / "artifacts/requirement-check.ldr").is_file()


def test_config_custom_output_directory(tmp_path: Path) -> None:
    config = client_config(tmp_path, Path("VM exchange"))
    assert config["args"][-2:] == ["--output-dir", str(tmp_path / "VM exchange")]
    assert not (tmp_path / "VM exchange").exists()
    with pytest.raises(ValueError, match="subdirectory"):
        client_config(tmp_path, tmp_path.parent / "outside")


def test_prepare_creates_portable_configs_and_preserves_policy(tmp_path: Path) -> None:
    root = tmp_path / "梯形圖 work"
    configs = tmp_path / "client snippets"
    prepare(root, configs)
    policy = root / ".winproladder-policy.json"
    assert json.loads(policy.read_text()) == {"forbid_m_to_m": True, "allow_function_m_to_m": True}
    settings = json.loads((configs / "mcp-config.json").read_text(encoding="utf-8"))["mcpServers"][
        "winproladder"
    ]
    toml = tomllib.loads((configs / "mcp-config.toml").read_text(encoding="utf-8"))
    assert toml["mcp_servers"]["winproladder"]["args"] == settings["args"]
    assert settings["command"] == sys.executable
    assert settings["args"][-1] == str(root.resolve())
    original = '{"forbid_m_to_m": true, "allow_function_m_to_m": false}\n'
    policy.write_text(original)
    prepare(root, configs)
    assert policy.read_text() == original
    # The generated absolute executable works even from an unrelated current directory.
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def connect() -> None:
        params = StdioServerParameters(**settings, cwd=str(tmp_path))
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            assert "generate_ldr" in {tool.name for tool in (await session.list_tools()).tools}

    asyncio.run(connect())


def test_prepare_rejects_invalid_existing_policy(tmp_path: Path) -> None:
    policy = tmp_path / ".winproladder-policy.json"
    policy.write_text('{"forbid_m_to_m": "invalid"}')
    with pytest.raises(ValueError):
        prepare(tmp_path, tmp_path / "config")
    assert not (tmp_path / "config/mcp-config.json").exists()
    assert policy.read_text() == '{"forbid_m_to_m": "invalid"}'


@pytest.mark.parametrize("client", list(CLIENTS))
def test_register_client_preserves_other_settings_and_backup(tmp_path: Path, client: str) -> None:
    destination = tmp_path / "client config"
    original = (
        '# keep this comment\nmodel = "example"\n[mcp_servers.other]\ncommand = "keep"\n'
        '[mcp_servers."winproladder"]\ncommand = "old"\n'
        '[mcp_servers.winproladder.env]\nOLD = "value"\n'
        '[profiles.work]\nmodel = "work-model"\n'
        if client == "codex"
        else '{"theme":"dark","mcpServers":{"other":{"command":"keep"},'
        '"winproladder":{"command":"old"}}}\n'
    ).encode()
    destination.write_bytes(original)
    settings = client_config(tmp_path)
    register_client(client, settings, destination)
    text = destination.read_text(encoding="utf-8")
    if client == "codex":
        config = tomllib.loads(text)
        assert text.startswith('# keep this comment\nmodel = "example"')
        assert config["profiles"]["work"]["model"] == "work-model"
        assert config["mcp_servers"]["other"] == {"command": "keep"}
        assert config["mcp_servers"]["winproladder"] == {
            **settings,
            "startup_timeout_sec": 30,
            "tool_timeout_sec": 60,
        }
    else:
        config = json.loads(text)
        assert config["theme"] == "dark"
        entry = dict(settings)
        if client in {"claude-code", "vscode"}:
            entry["type"] = "stdio"
        if client == "vscode":
            entry["tools"] = ["*"]
        assert config["mcpServers"] == {"other": {"command": "keep"}, "winproladder": entry}
    backups = list(tmp_path.glob("*.bak"))
    assert len(backups) == 1
    assert backups[0].read_bytes() == original
    # Reinstalling identical settings neither rewrites nor creates another backup.
    modified = destination.stat().st_mtime_ns
    register_client(client, settings, destination)
    assert destination.stat().st_mtime_ns == modified
    assert list(tmp_path.glob("*.bak")) == backups


@pytest.mark.parametrize(
    ("client", "original"),
    [
        ("cursor", '{"broken":'),
        ("claude", "[]"),
        ("claude", '{"mcpServers":[]}'),
        ("cursor", '{"mcpServers":{},"mcpServers":{}}'),
        ("codex", "[bad"),
        ("codex", 'mcp_servers = "invalid"'),
        ("codex", 'mcp_servers = {winproladder = {command = "old"}}'),
        ("codex", 'note = """\n[mcp_servers.winproladder]\nkeep me\n"""\n'),
    ],
)
def test_invalid_config_is_never_modified(tmp_path: Path, client: str, original: str) -> None:
    destination = tmp_path / "client"
    destination.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError):
        register_client(client, client_config(tmp_path), destination)
    assert destination.read_text(encoding="utf-8") == original
    assert not list(tmp_path.glob("*.bak"))
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("client", list(CLIENTS))
def test_prepare_registers_new_config_via_cli(tmp_path: Path, client: str) -> None:
    destination = tmp_path / "client settings/config"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "winproladder_mcp.setup",
            "prepare",
            "--root",
            str(tmp_path / "workspace"),
            "--config-dir",
            str(tmp_path / "snippets"),
            "--client",
            client,
            "--client-config",
            str(destination),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    config = destination.read_text(encoding="utf-8")
    data = tomllib.loads(config) if client == "codex" else json.loads(config)
    key = "mcp_servers" if client == "codex" else "mcpServers"
    assert data[key]["winproladder"]["args"][-1] == str((tmp_path / "workspace").resolve())
    assert not list(destination.parent.glob("*.bak"))


def test_client_locations_respect_platform_and_overrides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.delenv("CODEX_HOME", raising=False)
    assert client_path("codex") == tmp_path / ".codex/config.toml"
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "custom codex"))
    assert client_path("codex") == tmp_path / "custom codex/config.toml"
    assert client_path("cursor") == tmp_path / ".cursor/mcp.json"
    assert client_path("claude-code") == tmp_path / ".claude.json"
    assert client_path("gemini") == tmp_path / ".gemini/settings.json"
    assert client_path("windsurf") == tmp_path / ".codeium/windsurf/mcp_config.json"
    monkeypatch.delenv("COPILOT_HOME", raising=False)
    assert client_path("vscode") == tmp_path / ".copilot/mcp-config.json"
    monkeypatch.setenv("COPILOT_HOME", str(tmp_path / "custom copilot"))
    assert client_path("vscode") == tmp_path / "custom copilot/mcp-config.json"
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    assert client_path("claude") == tmp_path / "roaming/Claude/claude_desktop_config.json"
    assert client_path("devin") == tmp_path / "roaming/devin/mcp_config.json"
    monkeypatch.setattr(sys, "platform", "darwin")
    assert client_path("claude") == (
        tmp_path / "Library/Application Support/Claude/claude_desktop_config.json"
    )
    monkeypatch.setattr(sys, "platform", "linux")
    assert client_path("devin") == tmp_path / ".config/devin/mcp_config.json"
    with pytest.raises(ValueError, match="client-config"):
        client_path("claude")


def test_interactive_selection_and_noninteractive_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    assert select_client() == "manual"
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    answers = iter(["invalid", "2"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert select_client() == "claude"
    monkeypatch.setattr("builtins.input", lambda _: "")
    assert select_client() == "manual"


@pytest.mark.parametrize(("number", "client"), list(enumerate(CLIENTS, start=1)))
def test_menu_selects_each_client(
    number: int, client: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _: str(number))
    assert select_client() == client
    output = capsys.readouterr().out
    assert all(label in output for label in CLIENTS.values())


def test_failed_replace_preserves_original_config_and_removes_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / "client.json"
    original = b'{"mcpServers":{"other":{"command":"keep"}}}'
    destination.write_bytes(original)

    def fail_replace(source: object, target: object) -> None:
        raise PermissionError("client locked")

    monkeypatch.setattr("winproladder_mcp.setup.os.replace", fail_replace)
    with pytest.raises(PermissionError):
        register_client("cursor", client_config(tmp_path), destination)
    assert destination.read_bytes() == original
    assert not list(tmp_path.glob("*.tmp"))
    assert next(tmp_path.glob("*.bak")).read_bytes() == original


@pytest.mark.parametrize("format_name", ["json", "codex"])
def test_config_preserves_non_bmp_unicode_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, format_name: str
) -> None:
    root = tmp_path / "工作區 🪜"
    root.mkdir()
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Python 🐍/python.exe"))
    settings = client_config(root)
    text = render_config(settings, format_name)
    assert text.isascii()
    parsed = (
        tomllib.loads(text)["mcp_servers"]["winproladder"]
        if format_name == "codex"
        else json.loads(text)["mcpServers"]["winproladder"]
    )
    assert parsed["command"] == settings["command"]
    assert parsed["args"] == settings["args"]
    destination = tmp_path / "client config"
    client = "codex" if format_name == "codex" else "cursor"
    register_client(client, settings, destination)
    registered = destination.read_text(encoding="utf-8")
    data = tomllib.loads(registered) if client == "codex" else json.loads(registered)
    key = "mcp_servers" if client == "codex" else "mcpServers"
    assert data[key]["winproladder"] == parsed


@pytest.mark.parametrize("existing", [False, True])
def test_concurrent_client_edit_is_preserved_without_backup_or_temp_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, existing: bool
) -> None:
    destination = tmp_path / "client.json"
    if existing:
        destination.write_bytes(b'{"mcpServers":{}}')
    concurrent = b'{"mcpServers":{"other":{"command":"concurrent-edit"}}}'
    original_fsync = os.fsync

    def edit_during_flush(fd: int) -> None:
        original_fsync(fd)
        destination.write_bytes(concurrent)

    monkeypatch.setattr("winproladder_mcp.setup.os.fsync", edit_during_flush)
    with pytest.raises(ValueError, match="changed during setup"):
        register_client("cursor", client_config(tmp_path), destination)
    assert destination.read_bytes() == concurrent
    assert not list(tmp_path.glob("*.tmp"))
    assert not list(tmp_path.glob("*.bak"))
