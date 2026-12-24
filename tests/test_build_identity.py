"""Source identity remains accurate for regular checkouts, worktrees and installations."""

import pytest

import winproladder_mcp.capabilities as capability_module


@pytest.mark.parametrize(
    "style",
    ["loose", "packed", "detached", "worktree", "broken", "malformed", "invalid_head", "installed"],
)
def test_build_identity_handles_git_layouts_without_a_git_executable(tmp_path, monkeypatch, style):
    root = tmp_path / "checkout"
    root.mkdir()
    monkeypatch.setattr(capability_module, "__file__", str(root / "src/pkg/capabilities.py"))
    sha = "a1" * 20
    if style == "installed":
        assert capability_module.build_identity() == {
            "commit": None,
            "distribution_state": "packaged_release",
        }
        return
    if style in {"broken", "malformed"}:
        (root / ".git").write_text(
            "gitdir: missing" if style == "broken" else "invalid link", encoding="utf-8"
        )
    else:
        git = root / ".git"
        if style == "worktree":
            git = tmp_path / "common/worktrees/task"
            git.mkdir(parents=True)
            (root / ".git").write_text("gitdir: ../common/worktrees/task", encoding="utf-8")
            (git / "commondir").write_text("../..", encoding="utf-8")
            (tmp_path / "common/packed-refs").write_text(
                f"# pack-refs\n{sha} refs/heads/main\n", encoding="ascii"
            )
        else:
            git.mkdir()
        head = sha if style == "detached" else "ref: refs/heads/main"
        (git / "HEAD").write_text(
            "invalid commit" if style == "invalid_head" else head, encoding="ascii"
        )
        if style == "loose":
            (git / "refs/heads").mkdir(parents=True)
            (git / "refs/heads/main").write_text(sha, encoding="ascii")
        if style == "packed":
            (git / "packed-refs").write_text(
                f"# pack-refs\n{sha} refs/heads/main\n", encoding="ascii"
            )
    assert capability_module.build_identity() == {
        "commit": None if style in {"broken", "malformed", "invalid_head"} else sha,
        "distribution_state": "source_checkout_unreleased",
    }


def test_capabilities_distinguish_24ma_templates_from_direct_generation():
    project = capability_module.capabilities()["pdw_project"]
    assert "FBs-24MA" in project["models"]
    assert project["template_generation"]["template_required_profiles"] == ["FBs-24MA"]
    assert "FBs-24MA" not in project["direct_generation"]["profiles"]
