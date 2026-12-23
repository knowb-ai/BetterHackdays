from __future__ import annotations

import http.client
import io
import unittest
import urllib.error
import urllib.request
from typing import Any
from unittest import mock

from app import rfp_connector
from app.http_reads import open_read

URL = "https://api.github.com/orgs/knowb-ai/repos"


class OpenReadTest(unittest.TestCase):
    def read(self, *answers: Any, method: str = "GET") -> tuple[Any, mock.Mock]:
        with mock.patch.object(urllib.request, "urlopen", side_effect=answers) as urlopen:
            try:
                return open_read(urllib.request.Request(URL, method=method), timeout=10).read(), urlopen
            except (ValueError, OSError) as exc:
                return exc, urlopen

    def http_error(self, code: int) -> urllib.error.HTTPError:
        return urllib.error.HTTPError(URL, code, "", {}, io.BytesIO())  # type: ignore[arg-type]

    def test_a_lost_connection_is_tried_once_more_in_the_same_time(self) -> None:
        for lost in (urllib.error.URLError("handshake timed out"), TimeoutError(), ConnectionResetError()):
            with self.subTest(lost=lost):
                answer, urlopen = self.read(lost, io.BytesIO(b"ok"))
                self.assertEqual(answer, b"ok")
                self.assertEqual([call.kwargs["timeout"] for call in urlopen.call_args_list], [5, 5])
        self.assertEqual(self.read(self.http_error(502), io.BytesIO(b"ok"))[0], b"ok")

    def test_a_second_loss_is_an_error_every_caller_handles(self) -> None:
        for lost in (TimeoutError(), ConnectionResetError(), http.client.IncompleteRead(b"")):
            with self.subTest(lost=lost):
                answer, urlopen = self.read(lost, lost)
                self.assertIsInstance(answer, urllib.error.URLError)
                self.assertEqual(urlopen.call_count, 2)

    def test_a_clear_refusal_is_not_repeated(self) -> None:
        answer, urlopen = self.read(self.http_error(404))
        self.assertEqual((answer.code, urlopen.call_count), (404, 1))
        answer.close()

    def test_changes_are_never_repeated(self) -> None:
        answer, urlopen = self.read(io.BytesIO(), method="POST")
        self.assertIsInstance(answer, ValueError)
        urlopen.assert_not_called()

        with mock.patch.object(urllib.request, "urlopen", side_effect=urllib.error.URLError("lost")) as urlopen:
            with self.assertRaises(urllib.error.URLError):
                rfp_connector._github_api_request("POST", URL, payload={}, token="test")
        self.assertEqual(urlopen.call_count, 1)

    def test_a_reset_during_an_identity_check_is_a_refusal_not_a_crash(self) -> None:
        with mock.patch.object(urllib.request, "urlopen", side_effect=ConnectionResetError()):
            context = rfp_connector.resolve_live_github_auth_context("knowb-ai/BetterHackdays", token="test")
        self.assertEqual(context, {"identity_lookup_failed": True})


if __name__ == "__main__":
    unittest.main()
