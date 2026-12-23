"""Start the real MCP server the way the quickstart does and use it.

The other MCP tests register tools on a stand-in class, so they keep passing
when the installed `mcp` package can no longer start the server.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from app import mcp_tools

REPO_ROOT = Path(__file__).resolve().parents[1]


def _payload(result: Any) -> Any:
    return json.loads("".join(getattr(part, "text", "") for part in result.content))


class McpServerStartTest(unittest.TestCase):
    def test_server_starts_and_answers_over_stdio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            params = StdioServerParameters(
                command=sys.executable,
                args=["-m", "app.mcp_server"],
                env={
                    "PATH": os.environ.get("PATH", ""),
                    "PYTHONPATH": str(REPO_ROOT),
                    "DATABASE_URL": f"sqlite:///{tmp}/start.db",
                },
            )
            names, connected, missing = asyncio.run(self._drive(params))

        self.assertEqual(names, set(mcp_tools.MCP_TOOLS))
        self.assertEqual(connected["status"], "connected")
        self.assertEqual(connected["profile"]["harness_id"], "harness_alice")
        self.assertTrue(missing.is_error)

    async def _drive(self, params: StdioServerParameters) -> tuple[set[str], Any, Any]:
        async with asyncio.timeout(30):
            async with Client(stdio_client(params)) as client:
                listed = await client.list_tools()
                connected = await client.call_tool(
                    "connect_harness", {"harness_id": "harness_alice"}
                )
                missing = await client.call_tool("connect_harness", {})
        return {tool.name for tool in listed.tools}, _payload(connected), missing


if __name__ == "__main__":
    unittest.main()
