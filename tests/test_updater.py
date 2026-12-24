"""Exercise update scripts against disposable local Git remotes, without network or client edits."""

import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


@pytest.fixture(params=["pwsh", "powershell", "sh"])
def shell(request: pytest.FixtureRequest) -> str:
    name = str(request.param)
    if not shutil.which(name):
        pytest.skip(f"{name} unavailable")
    return name


def run_update(root: Path, shell: str) -> subprocess.CompletedProcess[str]:
    command = (
        [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(root / "update.ps1")]
        if shell in {"pwsh", "powershell"}
        else [shell, str(root / "update.sh")]
    )
    return subprocess.run(
        command,
        cwd=root.parent,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )


def prepare_clone(tmp_path: Path) -> tuple[Path, Path]:
    remote = tmp_path / "upstream"
    remote.mkdir()
    git(remote, "init", "-b", "main")
    git(remote, "config", "user.email", "test@example.invalid")
    git(remote, "config", "user.name", "Updater Test")
    for name in ("update.ps1", "update.sh"):
        shutil.copyfile(REPOSITORY / name, remote / name)
    (remote / ".gitattributes").write_text("*.sh text eol=lf\n", encoding="utf-8", newline="\n")
    (remote / "install.ps1").write_text(
        "param([switch]$KeepConfig)\n"
        "if (!$KeepConfig) { throw 'Configuration would change' }\n"
        "Set-Content -LiteralPath (Join-Path $PSScriptRoot '.install/called') -Value ok\n",
        encoding="utf-8",
    )
    (remote / "install.sh").write_text(
        '#!/bin/sh\nset -eu\n[ "$1" = --keep-config ]\n'
        'printf ok > "$(dirname -- "$0")/.install/called"\n',
        encoding="utf-8",
        newline="\n",
    )
    (remote / ".gitignore").write_text(".install/\nartifacts/\n", encoding="utf-8")
    git(remote, "add", ".")
    git(remote, "commit", "-m", "initial")
    clone = tmp_path / "installation with spaces"
    subprocess.run(["git", "clone", str(remote), str(clone)], check=True, capture_output=True)
    git(clone, "config", "user.email", "test@example.invalid")
    git(clone, "config", "user.name", "Updater Test")
    (clone / ".install").mkdir()
    (clone / ".install/mcp-config.json").write_text('{"keep":"workspace"}', encoding="utf-8")
    (clone / "artifacts").mkdir()
    (clone / "artifacts/keep.txt").write_text("user artifact", encoding="utf-8")
    return remote, clone


def test_update_fast_forwards_and_preserves_configuration(tmp_path: Path, shell: str) -> None:
    remote, clone = prepare_clone(tmp_path)
    (remote / "new-source.txt").write_text("new revision", encoding="utf-8")
    git(remote, "add", ".")
    git(remote, "commit", "-m", "update")
    result = run_update(clone, shell)
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(clone, "rev-parse", "HEAD") == git(remote, "rev-parse", "HEAD")
    assert (clone / ".install/called").is_file()
    assert (clone / ".install/mcp-config.json").read_text() == '{"keep":"workspace"}'
    assert (clone / "artifacts/keep.txt").read_text() == "user artifact"
    assert run_update(clone, shell).returncode == 0


@pytest.mark.parametrize(
    "case", ["dirty", "staged", "branch", "tag", "ahead", "diverged", "uninstalled"]
)
def test_update_refuses_unsafe_state(tmp_path: Path, shell: str, case: str) -> None:
    remote, clone = prepare_clone(tmp_path)
    if case in {"dirty", "staged", "ahead", "diverged"}:
        (clone / ".gitignore").write_text(".install/\nartifacts/\n# local edit\n", encoding="utf-8")
        if case in {"staged", "ahead", "diverged"}:
            git(clone, "add", ".gitignore")
        if case in {"ahead", "diverged"}:
            git(clone, "commit", "-m", "local")
        if case == "diverged":
            (remote / "upstream.txt").write_text("upstream", encoding="utf-8")
            git(remote, "add", ".")
            git(remote, "commit", "-m", "upstream")
    elif case == "branch":
        git(clone, "checkout", "-b", "other")
    elif case == "tag":
        git(clone, "checkout", "--detach")
    else:
        (clone / ".install/mcp-config.json").unlink()
    before = git(clone, "rev-parse", "HEAD")
    status = git(clone, "status", "--porcelain")
    result = run_update(clone, shell)
    assert result.returncode != 0
    assert git(clone, "rev-parse", "HEAD") == before
    assert git(clone, "status", "--porcelain") == status
    assert not (clone / ".install/called").exists()


@pytest.mark.parametrize("ignored", [False, True])
def test_update_preserves_untracked_collision(tmp_path: Path, shell: str, ignored: bool) -> None:
    remote, clone = prepare_clone(tmp_path)
    collision = Path("artifacts/collision.txt" if ignored else "collision.txt")
    (remote / collision).parent.mkdir(exist_ok=True)
    (remote / collision).write_text("upstream", encoding="utf-8")
    git(remote, "add", "-f", str(collision))
    git(remote, "commit", "-m", "upstream")
    (clone / collision).write_text("private user content", encoding="utf-8")
    before = git(clone, "rev-parse", "HEAD")
    result = run_update(clone, shell)
    assert result.returncode != 0
    assert git(clone, "rev-parse", "HEAD") == before
    assert (clone / collision).read_text() == "private user content"
    assert not (clone / ".install/called").exists()


def test_update_rejects_archive_inside_another_repository(tmp_path: Path, shell: str) -> None:
    _, clone = prepare_clone(tmp_path)
    archive = clone / "archive"
    archive.mkdir()
    for name in ("update.ps1", "update.sh"):
        shutil.copyfile(REPOSITORY / name, archive / name)
    result = run_update(archive, shell)
    assert result.returncode != 0
    assert not (clone / ".install/called").exists()


def test_fetch_failure_does_not_run_installer(tmp_path: Path, shell: str) -> None:
    _, clone = prepare_clone(tmp_path)
    git(clone, "remote", "set-url", "origin", str(tmp_path / "missing remote"))
    before = git(clone, "rev-parse", "HEAD")
    result = run_update(clone, shell)
    assert result.returncode != 0
    assert git(clone, "rev-parse", "HEAD") == before
    assert not (clone / ".install/called").exists()


def test_failed_install_reports_failure_after_source_update(tmp_path: Path, shell: str) -> None:
    remote, clone = prepare_clone(tmp_path)
    (remote / "install.ps1").write_text("throw 'Self-check failed'\n", encoding="utf-8")
    (remote / "install.sh").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    git(remote, "add", ".")
    git(remote, "commit", "-m", "failing install")
    result = run_update(clone, shell)
    assert result.returncode != 0
    assert git(clone, "rev-parse", "HEAD") == git(remote, "rev-parse", "HEAD")
    assert not (clone / ".install/called").exists()
