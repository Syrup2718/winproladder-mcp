"""MCP downloads must fail without returning binary data when boundary checks fail."""

import asyncio
import base64
import io
from pathlib import Path

import pytest
from mcp.types import EmbeddedResource, ResourceLink

from winproladder_mcp import server as server_module
from winproladder_mcp.ir import start_stop
from winproladder_mcp.server import build_server
from winproladder_mcp.service import Service


@pytest.mark.parametrize(
    "name",
    ["../outside.ldr", "folder/file.ldr", "..\\outside.ldr", "x:y.ldr", ".hidden.ldr", "x.txt"],
)
def test_download_rejects_invalid_names_without_returning_data(tmp_path, name):
    async def run():
        result = await build_server(tmp_path).call_tool("get_ldr_artifact", {"output_name": name})
        assert result.isError
        assert not any(
            isinstance(item, (EmbeddedResource, ResourceLink)) for item in result.content
        )

    asyncio.run(run())
    assert not (tmp_path / "artifacts").exists()


@pytest.mark.parametrize("case", ["exact_limit", "directory", "oversize", "growth_during_read"])
def test_artifact_size_checks_include_bytes_read_not_only_stat(tmp_path, monkeypatch, case):
    service = Service(tmp_path)
    service.create("test.ldr", start_stop())
    target = service.output / "test.ldr"
    original = target.read_bytes()
    monkeypatch.setattr(server_module, "MAX_SIZE", len(original))
    if case == "directory":
        target.unlink()
        target.mkdir()
    elif case == "oversize":
        target.write_bytes(original + b"x")
    elif case == "growth_during_read":
        original_open = Path.open

        def open_growing_file(path, mode="r", *args, **kwargs):
            if path == target and mode == "rb":
                return io.BytesIO(original + b"x")
            return original_open(path, mode, *args, **kwargs)

        monkeypatch.setattr(Path, "open", open_growing_file)

    async def run():
        result = await build_server(tmp_path).call_tool(
            "get_ldr_artifact", {"output_name": target.name}
        )
        embedded = [item for item in result.content if isinstance(item, EmbeddedResource)]
        if case == "exact_limit":
            assert not result.isError
            assert len(embedded) == 1
            assert base64.b64decode(embedded[0].resource.blob) == original
        else:
            assert result.isError
            assert not embedded
            assert not any(isinstance(item, ResourceLink) for item in result.content)

    asyncio.run(run())
