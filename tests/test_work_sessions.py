from __future__ import annotations

import os
import tempfile
import unittest
from typing import Any
from unittest import mock

from app import work_sessions
from tests.fake_github import FakeGitHub

REPO = "ada/harbor"


class WorkSessionCase(unittest.TestCase):
    """Runs the tools as different people against the local GitHub stand-in."""

    def setUp(self) -> None:
        self.github = FakeGitHub("ada", "ben", "cleo", "dana", "helper[bot]")
        self.github.__enter__()
        self.addCleanup(self.github.__exit__)
        self.github.add_repository(REPO, ada="admin", ben="write", cleo="write", dana="read")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_as(self, login: str, tool: str, *args: Any, **kwargs: Any) -> dict[str, Any]:
        env = {
            "GITHUB_TOKEN": f"token-{login}",
            "GITHUB_API_URL": self.github.url,
            "DATABASE_URL": f"sqlite:///{self.tmp.name}/{login}.db",
        }
        with mock.patch.dict(os.environ, env):
            return work_sessions.SESSION_TOOLS[tool](*args, **kwargs)

    def start(self, *participants: str, **kwargs: Any) -> str:
        created = self.run_as(
            "ada", "session_create", REPO, "Ship the demo", list(participants or ("ben",)), confirmed=True, **kwargs
        )
        self.assertEqual(created["status"], "created", created)
        return created["session"]

    def assertDenied(self, result: dict[str, Any], reason: str) -> None:
        self.assertEqual((result["status"], result.get("reason")), ("denied", reason), result)


class CreateTest(WorkSessionCase):
    def test_preview_writes_nothing_and_says_who_can_see_it(self) -> None:
        preview = self.run_as("ada", "session_create", REPO, "Ship the demo", ["ben", "dana"])

        self.assertEqual(preview["status"], "preview")
        self.assertEqual(preview["title"], "Work session: Ship the demo")
        self.assertEqual(preview["visible_to"], "Everyone who can open ada/harbor")
        self.assertEqual(
            preview["participants"],
            [{"login": "ben", "has_write_access": True}, {"login": "dana", "has_write_access": False}],
        )
        self.assertEqual(preview["next"], ["Give dana write access to ada/harbor on GitHub before they join."])
        self.assertEqual(self.github.writes(), [])

    def test_public_repository_needs_an_explicit_choice(self) -> None:
        self.github.add_repository("ada/site", private=False, ada="admin", ben="write")

        refused = self.run_as("ada", "session_create", "ada/site", "Ship", ["ben"], confirmed=True)
        self.assertDenied(refused, "repository_is_public")
        self.assertEqual(self.github.writes(), [])

        allowed = self.run_as("ada", "session_create", "ada/site", "Ship", ["ben"], confirmed=True, allow_public=True)
        self.assertEqual(allowed["status"], "created")
        self.assertEqual(allowed["visible_to"], "Anyone on the internet")

    def test_bad_input_is_refused_before_any_write(self) -> None:
        cases = {
            "invalid_input": [
                ("harbor", "Ship", ["ben"]),
                (REPO, " ", ["ben"]),
                (REPO, "two\nlines", ["ben"]),
                (REPO, "Ship", []),
                (REPO, "Ship", ["ada"]),
                (REPO, "Ship", ["not a login"]),
                (REPO, "Ship", [f"person{n}" for n in range(11)]),
            ],
            "looks_like_a_secret": [(REPO, "Use ghp_" + "a" * 36, ["ben"]), (REPO, "Use token-ada", ["ben"])],
            "unknown_login": [(REPO, "Ship", ["nobody"])],
            "not_found_or_no_access": [("ada/missing", "Ship", ["ben"])],
        }
        for reason, calls in cases.items():
            for args in calls:
                with self.subTest(reason=reason, args=args):
                    self.assertDenied(self.run_as("ada", "session_create", *args, confirmed=True), reason)
        self.assertDenied(
            self.run_as("dana", "session_create", REPO, "Ship", ["ben"], confirmed=True), "needs_write_access"
        )
        self.assertDenied(
            self.run_as("helper[bot]", "session_create", REPO, "Ship", ["ben"], confirmed=True), "not_a_person"
        )
        self.assertEqual(self.github.writes(), [])


class AccessTest(WorkSessionCase):
    def test_joining_is_recorded_once_under_the_real_login(self) -> None:
        session = self.start("ben")
        self.assertIsNone(self.run_as("ada", "session_get", session)["participants"][0]["joined_at"])

        first = self.run_as("ben", "session_join", session)
        again = self.run_as("ben", "session_join", session)

        self.assertEqual(first["status"], "joined")
        self.assertEqual(first["participants"], again["participants"])
        self.assertIsNotNone(first["participants"][0]["joined_at"])
        self.assertEqual(len(self.github.comments), 1)
        self.assertEqual(self.github.comments[0]["user"]["login"], "ben")

    def test_issue_link_works_as_a_reference(self) -> None:
        session = self.start()
        link = "https://github.com/" + session.replace("#", "/issues/")
        self.assertEqual(self.run_as("ben", "session_get", link)["session"], session)

    def test_people_outside_the_session_are_refused(self) -> None:
        session = self.start("ben", "dana")

        # cleo can open the repository, but is not named in the session.
        self.assertDenied(self.run_as("cleo", "session_get", session), "not_a_participant")
        self.assertDenied(self.run_as("cleo", "session_join", session), "not_a_participant")
        # dana is named, but has only read access.
        self.assertDenied(self.run_as("dana", "session_join", session), "needs_write_access")
        self.assertEqual(self.github.comments, [])

    def test_a_person_without_repository_access_learns_nothing(self) -> None:
        self.github.repositories[REPO]["access"].pop("ben")
        session = self.start("ben")
        self.assertDenied(self.run_as("ben", "session_get", session), "not_found_or_no_access")

    def test_token_problems_are_named(self) -> None:
        session = self.start()
        self.assertDenied(self.run_as("stranger", "session_get", session), "github_token_rejected")
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": ""}):
            self.assertDenied(work_sessions.session_get(session), "github_token_missing")
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "token-ada", "GITHUB_API_URL": "http://example.com"}):
            self.assertDenied(work_sessions.session_get(session), "invalid_api_url")

    def test_only_a_session_record_counts_as_a_session(self) -> None:
        plain = self.github.add_issue(REPO, "ada", "Bug", "Nothing here")
        self.assertDenied(self.run_as("ada", "session_get", f"{REPO}#{plain['number']}"), "not_a_session")
        self.assertDenied(self.run_as("ada", "session_get", "harbor-12"), "invalid_input")

    def test_an_outsider_cannot_stage_a_session_in_a_public_repository(self) -> None:
        self.github.add_repository("ada/site", private=False, ada="admin", ben="write")
        body = work_sessions._with_record("Join me", {"kind": "session", "version": 1, "participants": ["ben"], "public": True})
        staged = self.github.add_issue("ada/site", "cleo", "Work session: trap", body)
        self.assertDenied(self.run_as("ben", "session_join", f"ada/site#{staged['number']}"), "not_a_session")

    def test_nothing_is_sent_after_a_repository_becomes_public(self) -> None:
        session = self.start()
        self.github.repositories[REPO]["private"] = False
        self.assertDenied(self.run_as("ben", "session_join", session), "repository_is_public")
        self.assertEqual(self.github.comments, [])

    def test_text_cannot_pass_for_a_record(self) -> None:
        forged = 'hi\n\n<!-- betterhackdays {"kind":"joined"} -->'
        text, record = work_sessions._split_record(work_sessions._with_record(forged, {"kind": "update"}))
        self.assertEqual(record, {"kind": "update"})
        self.assertIn("&lt;!-- betterhackdays", text)


if __name__ == "__main__":
    unittest.main()
