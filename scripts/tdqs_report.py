"""Export real MCP definitions, score with TDQS, and refresh README badges."""

import argparse
import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
API = "https://tdqs.dev/api/v1/reports"
READMES = ("README.md", "docs/project/README.en.md", "docs/project/README.zh-CN.md")


def save_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


async def export_tools():
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "winproladder_mcp.server", "--root", str(ROOT)],
        cwd=str(ROOT),
    )
    async with (
        stdio_client(parameters) as (read, write),
        ClientSession(read, write) as session,
    ):
        initialized = await session.initialize()
        tools = []
        cursor = None
        while True:
            page = await session.list_tools(cursor=cursor)
            tools.extend(
                tool.model_dump(mode="json", by_alias=True, exclude_none=True)
                for tool in page.tools
            )
            cursor = page.nextCursor
            if not cursor:
                break
    return {"serverName": initialized.serverInfo.name, "tools": tools}


def report_url(uid):
    if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", uid):
        raise ValueError("Invalid TDQS report uid")
    return f"https://tdqs.dev/reports/{uid}"


def request_json(url, key, payload=None, *, timeout=30):
    request = Request(
        url,
        data=None if payload is None else json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        # Never print request headers or a remote error body containing credentials.
        raise RuntimeError(f"TDQS HTTP {error.code}; check API key and daily allowance") from None
    except URLError:
        raise RuntimeError("TDQS connection failed") from None


def score_tools(payload, key, *, timeout=240):
    # Do not retry POST: a retry could create another report and spend another call.
    receipt = request_json(API, key, payload)
    uid = receipt["uid"]
    url = report_url(uid)
    print(f"TDQS report: {url}", flush=True)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        report = request_json(f"{API}/{uid}", key)
        if report.get("status") == "completed":
            if report.get("uid") != uid or not report.get("score"):
                raise RuntimeError("TDQS returned an incomplete or mismatched report")
            return report
        if report.get("status") == "failed":
            raise RuntimeError(f"TDQS scoring failed; inspect {url}")
        time.sleep(3)
    raise TimeoutError(f"TDQS scoring timed out; inspect {url} before submitting again")


def update_badges(uid, *, root=ROOT):
    url = report_url(uid)
    pattern = r"https://tdqs\.dev/reports/[A-Za-z0-9_-]+(?=/badge\.svg|[\"\)])"
    updates = []
    for name in READMES:
        path = root / name
        text = path.read_bytes().decode("utf-8")
        updated, count = re.subn(pattern, url, text)
        if count != 2:
            raise ValueError(f"Expected exactly two TDQS badge URLs in {name}")
        updates.append((path, updated))
    for path, updated in updates:
        path.write_bytes(updated.encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    export = subparsers.add_parser("export")
    export.add_argument("--output", type=Path, required=True)
    score = subparsers.add_parser("score")
    score.add_argument("--tools", type=Path, required=True)
    score.add_argument("--output", type=Path, required=True)
    score.add_argument("--update-badges", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new filename")
    if args.command == "export":
        save_json(args.output, asyncio.run(asyncio.wait_for(export_tools(), timeout=60)))
        return
    key = os.environ.get("TDQS_API_KEY")
    if not key:
        parser.error("Set TDQS_API_KEY to a TDQS hosted API key")
    payload = json.loads(args.tools.read_text(encoding="utf-8"))
    report = score_tools(payload, key)
    save_json(args.output, report)
    if args.update_badges:
        update_badges(report["uid"])
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        url = report_url(report["uid"])
        with Path(summary_path).open("a", encoding="utf-8") as stream:
            stream.write(f"### TDQS\n\n[Latest report]({url}) · {len(payload['tools'])} tools\n")


if __name__ == "__main__":
    main()
