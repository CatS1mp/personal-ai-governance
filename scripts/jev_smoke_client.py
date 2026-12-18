"""Spawn Gateway --provider jev and call review_demo once. Does not print secrets."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"


async def main(state: Path) -> int:
    params = StdioServerParameters(
        command=str(PYTHON),
        args=[
            "-m", "data_governance.gateway",
            "--provider", "jev",
            "--state-dir", str(state),
            "serve",
        ],
        cwd=str(ROOT),
    )
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(
            reader, writer, read_timeout_seconds=timedelta(seconds=130),
        ) as session:
            await session.initialize()
            result = await session.call_tool(
                "review_demo", {"scenario": "synthetic_baseline"},
            )
            body = json.loads(result.content[0].text)
            print("isError", result.isError)
            print("status", body.get("status"))
            if "decision" in body:
                print("decision", body["decision"])
            return 0 if not result.isError else 1


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        Path(os.environ.get("LOCALAPPDATA", Path.home()))
        / "PersonalAIGovernance"
        / "gateway"
    )
    raise SystemExit(asyncio.run(main(folder)))
