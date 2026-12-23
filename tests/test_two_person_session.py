"""Two people, two separate servers, one session.

Each person gets their own server process, database and GitHub login, which is
what they would have on two computers. Only the GitHub stand-in is shared.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Awaitable, Callable

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from tests.fake_github import FakeGitHub

REPO_ROOT = Path(__file__).resolve().parents[1]
REPO = "ada/harbor"
Call = Callable[..., Awaitable[dict[str, Any]]]


class TwoPersonSessionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.github = FakeGitHub("ada", "ben", "cleo")
        self.github.__enter__()
        self.addCleanup(self.github.__exit__)
        self.github.add_repository(REPO, ada="admin", ben="write", cleo="write")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    @asynccontextmanager
    async def server_for(self, login: str) -> AsyncIterator[Call]:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
            env={
                "PATH": os.environ.get("PATH", ""),
                "PYTHONPATH": str(REPO_ROOT),
                "DATABASE_URL": f"sqlite:///{self.tmp.name}/{login}.db",
                "GITHUB_TOKEN": f"token-{login}",
                "GITHUB_API_URL": self.github.url,
            },
        )
        with open(os.devnull, "w") as quiet:
            async with Client(stdio_client(params, errlog=quiet)) as client:

                async def call(tool: str, **arguments: Any) -> dict[str, Any]:
                    result = await client.call_tool(tool, arguments)
                    text = "".join(getattr(part, "text", "") for part in result.content)
                    self.assertFalse(result.is_error, text)
                    return json.loads(text)

                yield call

    def drive(self, story: Callable[[], Awaitable[None]]) -> None:
        async def limited() -> None:
            async with asyncio.timeout(60):
                await story()

        asyncio.run(limited())

    def test_one_person_creates_and_the_other_joins(self) -> None:
        async def story() -> None:
            async with self.server_for("ada") as ada, self.server_for("ben") as ben, self.server_for("cleo") as cleo:
                created = await ada(
                    "session_create", repository=REPO, purpose="Ship the demo", participants=["ben"], confirmed=True
                )
                session = created["session"]
                self.assertEqual((await ben("session_join", session=session))["status"], "joined")

                seen = await ada("session_get", session=session)
                self.assertEqual(seen["purpose"], "Ship the demo")
                self.assertEqual(seen["participants"][0]["login"], "ben")
                self.assertIsNotNone(seen["participants"][0]["joined_at"])

                refused = await cleo("session_get", session=session)
                self.assertEqual(refused["reason"], "not_a_participant")

        self.drive(story)

    def test_an_update_waits_for_someone_who_was_offline(self) -> None:
        async def story() -> None:
            async with self.server_for("ada") as ada:
                created = await ada(
                    "session_create", repository=REPO, purpose="Ship the demo", participants=["ben"], confirmed=True
                )
                session = created["session"]
                async with self.server_for("ben") as ben:
                    await ben("session_join", session=session)
                    self.assertEqual((await ben("session_inbox", session=session))["items"], [])
                # Ben's server is off now.
                await ada("session_post_update", session=session, message="Stage is booked")

            # Ada's server is off now. A new server for Ben reads the same database.
            async with self.server_for("ben") as ben:
                waiting = await ben("session_inbox", session=session)
                self.assertEqual([item["text"] for item in waiting["items"]], ["Stage is booked"])
            async with self.server_for("ben") as ben:
                again = await ben("session_inbox", session=session)
                self.assertEqual(again["items"], waiting["items"])
                done = await ben("session_inbox", session=session, acknowledge=waiting["cursor"])
                self.assertEqual(done["items"], [])

        self.drive(story)


if __name__ == "__main__":
    unittest.main()
