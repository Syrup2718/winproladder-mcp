"""Filesystem and edit failures must preserve user input and never produce partial artifacts."""

import sys
from pathlib import Path

import pytest

from winproladder_mcp import service as service_module
from winproladder_mcp.io_contract import IOContract
from winproladder_mcp.ir import Network, compile_network, start_stop
from winproladder_mcp.ldr import FOOTER, Document, Record
from winproladder_mcp.profiles import default_header
from winproladder_mcp.service import Service

READERS = [
    ("source", ".ldr"),
    ("load_pdw", ".pdw"),
    ("inspect_status_page", ".spf"),
    ("inspect_register_table", ".tab"),
]


@pytest.mark.parametrize(("reader", "suffix"), READERS)
@pytest.mark.parametrize("absolute", [False, True])
def test_readers_reject_existing_files_outside_workspace(tmp_path, reader, suffix, absolute):
    root = tmp_path / "workspace"
    root.mkdir()
    outside = tmp_path / f"private{suffix}"
    original = b"private content must not be read as an artifact"
    outside.write_bytes(original)
    service = Service(root)
    path = str(outside) if absolute else "../" + outside.name
    with pytest.raises(ValueError, match="inside workspace"):
        getattr(service, reader)(path)
    assert outside.read_bytes() == original
    assert not service.output.exists()


@pytest.mark.parametrize(("reader", "suffix"), READERS)
@pytest.mark.parametrize("directory", [False, True])
def test_readers_reject_directories_and_oversized_files(
    tmp_path, monkeypatch, reader, suffix, directory
):
    source = tmp_path / f"input{suffix}"
    if directory:
        source.mkdir()
    else:
        source.write_bytes(b"123456789")
    monkeypatch.setattr(service_module, "MAX_SIZE", 8)
    service = Service(tmp_path)
    with pytest.raises(ValueError, match="16 MiB"):
        getattr(service, reader)(source.name)
    assert not service.output.exists()


@pytest.mark.parametrize(("reader", "suffix"), READERS[:2])
def test_raw_readers_accept_exact_size_limit(tmp_path, monkeypatch, reader, suffix):
    source = tmp_path / f"input{suffix}"
    source.write_bytes(b"12345678")
    monkeypatch.setattr(service_module, "MAX_SIZE", 8)
    value = getattr(Service(tmp_path), reader)(source.name)
    assert value == (source if reader == "source" else b"12345678")


def link_to(link: Path, target: Path, *, directory: bool = False) -> None:
    try:
        if sys.platform == "win32" and directory:
            import _winapi

            _winapi.CreateJunction(str(target), str(link))
        else:
            link.symlink_to(target, target_is_directory=directory)
    except OSError as error:
        if error.errno in {1, 13, 38, 95} or getattr(error, "winerror", None) == 1314:
            pytest.skip("Creating symlinks requires filesystem support or OS permission")
        raise


@pytest.mark.parametrize(("reader", "suffix"), READERS)
def test_readers_reject_symlinks_outside_workspace(tmp_path, reader, suffix):
    root = tmp_path / "workspace"
    root.mkdir()
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    outside = outside_dir / f"private{suffix}"
    outside.write_bytes(b"private")
    link = root / "linked"
    link_to(link, outside_dir, directory=True)
    with pytest.raises(ValueError, match="inside workspace"):
        getattr(Service(root), reader)(str(Path(link.name) / outside.name))
    assert outside.read_bytes() == b"private"


def test_output_directory_replaced_by_symlink_never_writes_outside_workspace(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    service = Service(root)
    link_to(service.output, outside, directory=True)
    document = Document(
        default_header(), (Record.create(compile_network(Network(empty=True))),), FOOTER
    )
    with pytest.raises(ValueError, match="changed through a symlink"):
        service.write("blocked.ldr", document)
    assert list(outside.iterdir()) == []


@pytest.mark.parametrize(
    ("operation", "index", "network", "allow"),
    [
        ("unknown", 0, None, True),
        ("replace", 0, None, True),
        ("insert", 0, None, True),
        ("delete", 0, Network(empty=True), True),
        ("delete", 0, None, True),
        ("replace", -1, Network(empty=True), True),
        ("insert", True, Network(empty=True), True),
        ("replace", 1, Network(empty=True), True),
        ("replace", 0, Network(empty=True), False),
    ],
)
def test_invalid_edit_preserves_source_and_does_not_write(
    tmp_path, operation, index, network, allow
):
    service = Service(tmp_path)
    service.create("source.ldr", start_stop())
    source = service.output / "source.ldr"
    original = source.read_bytes()
    with pytest.raises(ValueError):
        service.edit(
            "artifacts/source.ldr",
            "blocked.ldr",
            operation,
            index,
            network,
            allow,
            io_contract=IOContract(inputs=["X0", "X1"], outputs=["Y0"]),
        )
    assert source.read_bytes() == original
    assert list(service.output.iterdir()) == [source]


def test_comparison_limits_network_count_without_changing_input(tmp_path):
    record = Record.create(compile_network(Network(empty=True)))
    data = Document(default_header(), (record,) * 2001, FOOTER).encode()
    source = tmp_path / "many.ldr"
    source.write_bytes(data)
    with pytest.raises(ValueError, match="2000 networks"):
        Service(tmp_path).compare(source.name, source.name)
    assert source.read_bytes() == data
    assert not (tmp_path / "artifacts").exists()
