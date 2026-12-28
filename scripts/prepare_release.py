"""Synchronize the package version and prepare local release documents."""

import argparse
import json
import re
import subprocess
import tomllib
from datetime import UTC, date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "project"
PROJECT = ROOT / "pyproject.toml"
CHANGELOGS = ("CHANGELOG.md", "CHANGELOG.en.md")
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"


def current_version() -> str:
    return tomllib.loads(PROJECT.read_text(encoding="utf-8"))["project"]["version"]


def set_version(version: str) -> None:
    if not re.fullmatch(VERSION, version):
        raise ValueError("Use a stable version in X.Y.Z form.")
    original = PROJECT.read_bytes()
    old = current_version()
    if old != version:
        pattern = rb'(?m)^(version = ")' + re.escape(old.encode()) + rb'("\r?)$'
        updated, count = re.subn(
            pattern, lambda match: match[1] + version.encode() + match[2], original
        )
        if count != 1:
            raise ValueError("Expected one static project version in pyproject.toml.")
        PROJECT.write_bytes(updated)
    try:
        subprocess.run(["uv", "lock"], cwd=ROOT, check=True)
    except (OSError, subprocess.CalledProcessError):
        if old != version:
            PROJECT.write_bytes(original)
        raise
    print(f"Version {version} synchronized in pyproject.toml and uv.lock.")


def changelog_sections() -> tuple[str, list[str]]:
    previous_versions = []
    changes = []
    for name in CHANGELOGS:
        text = (DOCS / name).read_text(encoding="utf-8")
        match = re.search(rf"^## Unreleased\n(.*?)^## ({VERSION}) — ", text, re.M | re.S)
        if match is None or not match[1].strip().startswith("### "):
            raise ValueError(f"Add categorized changes under Unreleased in {name}.")
        previous_versions.append(match[2])
        changes.append(re.sub(r"^### ", "#### ", match[1].strip(), flags=re.M))
    if previous_versions[0] != previous_versions[1]:
        raise ValueError("The changelogs disagree on the last released version.")
    return previous_versions[0], changes


def draft_notes(code_ref: str, report: Path | None) -> Path:
    version = current_version()
    previous, changes = changelog_sections()
    sha = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{code_ref}^{{commit}}"],
        cwd=ROOT,
        text=True,
    ).strip()
    text = (DOCS / "RELEASE_TEMPLATE.md").read_text(encoding="utf-8")
    for field, value in {
        "VERSION": version,
        "PREVIOUS_VERSION": previous,
        "SHORT_SHA": sha[:7],
        "FULL_SHA": sha,
    }.items():
        text = text.replace("{{" + field + "}}", value)
    for title, content in zip(("變更內容", "Changes"), changes, strict=True):
        pattern = rf"(^### {title}\n\n).*?(?=^### )"
        text = re.sub(
            pattern,
            lambda match, content=content: match[1] + content + "\n\n",
            text,
            flags=re.M | re.S,
        )
    if report is not None:
        evidence = json.loads(report.read_text(encoding="utf-8"))
        if (evidence["version"], evidence["commit"]) != (version, sha):
            raise ValueError("Evidence must match the draft version and code commit.")
        gate_zh = (
            f"{evidence['platform']} 離線驗證通過。"
            f"{evidence['tests_passed']:,} 項通過、{evidence['tests_skipped']} 項跳過。"
            f"覆蓋率 {evidence['coverage']:.2f}%。共 {evidence['tools']} 個 MCP 工具。"
        )
        gate_en = (
            f"Offline validation passed ({evidence['platform']}) with "
            f"{evidence['tests_passed']:,} passed, {evidence['tests_skipped']} skipped, "
            f"{evidence['coverage']:.2f}% coverage and {evidence['tools']} MCP tools."
        )
        acceptance_zh = (
            f"{evidence['acceptance_cases']} 個案例通過。"
            f"{evidence['rejection_checks']} 項拒絕檢查通過。"
        )
        acceptance_en = (
            f"{evidence['acceptance_cases']} cases and {evidence['rejection_checks']} "
            "rejection checks passed."
        )
        for label, value in (
            ("公開發布閘門", gate_zh),
            ("發布驗收", acceptance_zh),
            ("Public release gate", gate_en),
            ("Release acceptance", acceptance_en),
        ):
            text = re.sub(
                rf"(^- \*\*{label}\*\*[\uFF1A:] ?)\{{\{{[^\n]+\}}\}}$",
                lambda match, value=value: match[1] + value,
                text,
                flags=re.M,
            )
    path = DOCS / f"RELEASE_NOTES_{version}.md"
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
    return path


def finalize(release_date: date) -> None:
    if release_date != datetime.now(UTC).date():
        raise ValueError("Use the actual publication date in UTC.")
    version = current_version()
    previous, _ = changelog_sections()
    if tuple(map(int, version.split("."))) <= tuple(map(int, previous.split("."))):
        raise ValueError(f"The release version must be newer than {previous}.")
    notes = DOCS / f"RELEASE_NOTES_{version}.md"
    text = re.sub(
        r"(?m)^- Release date: (?:\{\{YYYY-MM-DD\}\}|待正式發布 / Pending) \(UTC\)$",
        f"- Release date: {release_date} (UTC)",
        notes.read_text(encoding="utf-8"),
        count=1,
    )
    if f"- Release date: {release_date} (UTC)" not in text or "{{" in text:
        raise ValueError(
            "Complete the release notes and keep their date placeholder until finalizing."
        )
    for name in CHANGELOGS:
        path = DOCS / name
        text_before = path.read_text(encoding="utf-8")
        path.write_text(
            text_before.replace(
                "## Unreleased\n", f"## Unreleased\n\n## {version} — {release_date}\n", 1
            ),
            encoding="utf-8",
        )
    notes.write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    version = commands.add_parser("version", help="Update pyproject.toml and regenerate uv.lock")
    version.add_argument("value")
    notes = commands.add_parser("notes", help="Create a draft without overwriting existing notes")
    notes.add_argument("--code-ref", default="HEAD", help="Commit containing the release code")
    notes.add_argument("--evidence", type=Path, help="release-evidence.json for the same commit")
    final = commands.add_parser("finalize", help="Date the reviewed notes and both changelogs")
    final.add_argument(
        "--date", required=True, type=date.fromisoformat, help="Publication date (UTC)"
    )
    args = parser.parse_args()
    try:
        if args.command == "version":
            set_version(args.value)
        elif args.command == "notes":
            print(draft_notes(args.code_ref, args.evidence))
        else:
            finalize(args.date)
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
