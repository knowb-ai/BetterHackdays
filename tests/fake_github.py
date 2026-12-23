"""A small stand-in for the parts of GitHub's API that work sessions use.

It runs as a real local HTTP server so separate server processes can share it,
and it copies the access rules that matter: private repositories look missing to
people without access, and only people with write access can change labels.
"""

from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qsl, unquote, urlsplit

LEVELS = {"none": 0, "read": 1, "write": 2, "admin": 3}


class _Refuse(Exception):
    def __init__(self, status: int) -> None:
        self.status = status


class FakeGitHub:
    """Tokens are `token-<login>`, so a test can act as any known person."""

    def __init__(self, *logins: str) -> None:
        self.logins = list(logins)
        self.repositories: dict[str, dict[str, Any]] = {}
        self.issues: dict[str, dict[int, dict[str, Any]]] = {}
        self.comments: list[dict[str, Any]] = []
        self.requests: list[tuple[str, str, str]] = []
        self._clock = datetime(2027, 1, 15, 9, 0, tzinfo=timezone.utc)
        self._next_id = 1000
        self._lock = threading.Lock()
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self._server.daemon_threads = True
        self._thread = threading.Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
        )

    def __enter__(self) -> "FakeGitHub":
        self._thread.start()
        return self

    def __exit__(self, *_: Any) -> None:
        self._server.shutdown()
        self._server.server_close()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    def writes(self) -> list[tuple[str, str, str]]:
        return [request for request in self.requests if request[1] != "GET"]

    def add_repository(self, name: str, *, private: bool = True, **access: str) -> None:
        self.repositories[name] = {"private": private, "access": access, "has_issues": True}
        self.issues[name] = {}

    # --- Records ---

    def _tick(self) -> str:
        self._clock += timedelta(seconds=1)
        return self._clock.strftime("%Y-%m-%dT%H:%M:%SZ")

    def _id(self) -> int:
        self._next_id += 1
        return self._next_id

    def add_issue(self, repo: str, login: str, title: str, body: str = "", assignees: Any = ()) -> dict[str, Any]:
        number, now = len(self.issues[repo]) + 1, self._tick()
        issue = {
            "id": self._id(),
            "number": number,
            "title": title,
            "body": body,
            "state": "open",
            "user": {"login": login, "type": "User"},
            "labels": [],
            "assignees": [{"login": name} for name in assignees],
            "html_url": f"https://github.com/{repo}/issues/{number}",
            "repository_url": f"{self.url}/repos/{repo}",
            "created_at": now,
            "updated_at": now,
            "_children": [],
        }
        self.issues[repo][number] = issue
        return issue

    def add_comment(self, repo: str, number: int, login: str, body: str) -> dict[str, Any]:
        now, comment_id = self._tick(), self._id()
        comment = {
            "id": comment_id,
            "body": body,
            "user": {"login": login, "type": "User"},
            "issue_url": f"{self.url}/repos/{repo}/issues/{number}",
            "html_url": f"https://github.com/{repo}/issues/{number}#issuecomment-{comment_id}",
            "created_at": now,
            "updated_at": now,
            "_repo": repo,
            "_number": number,
        }
        self.comments.append(comment)
        return comment

    # --- Requests ---

    def _level(self, repo: str, login: str) -> int:
        found = self.repositories[repo]
        level = LEVELS[found["access"].get(login, "none")]
        return level if found["private"] else max(level, LEVELS["read"])

    def _answer(self, method: str, path: str, query: dict[str, str], login: str, sent: Any) -> Any:
        if path == "/user":
            return {"login": login, "type": "Bot" if login.endswith("[bot]") else "User"}
        match = re.match(r"^/repos/([^/]+/[^/]+)(/.*)?$", path)
        if match is None or match[1] not in self.repositories:
            raise _Refuse(404)
        repo, rest = match[1], match[2] or ""
        level = self._level(repo, login)
        if level < LEVELS["read"]:
            raise _Refuse(404)
        if rest == "":
            found = self.repositories[repo]
            return {
                "full_name": repo,
                "private": found["private"],
                "has_issues": found["has_issues"],
                "permissions": {"pull": True, "push": level >= LEVELS["write"], "admin": level >= LEVELS["admin"]},
            }
        if person := re.match(r"^/collaborators/([^/]+)/permission$", rest):
            if level < LEVELS["write"]:
                raise _Refuse(403)
            if person[1] not in self.logins:
                raise _Refuse(404)
            names = {number: name for name, number in LEVELS.items()}
            return {"permission": names[self._level(repo, person[1])]}
        if rest == "/issues" and method == "POST":
            assignees = sent.get("assignees", [])
            if any(self._level(repo, name) < LEVELS["write"] for name in assignees):
                raise _Refuse(422)
            return self.add_issue(repo, login, sent["title"], sent.get("body", ""), assignees)
        if rest == "/issues/comments":
            since = query.get("since", "")
            return self._page([c for c in self.comments if c["_repo"] == repo and c["updated_at"] >= since], query)
        found_issue = re.match(r"^/issues/(\d+)(/.*)?$", rest)
        if found_issue is None or int(found_issue[1]) not in self.issues[repo]:
            raise _Refuse(404)
        return self._issue(method, repo, self.issues[repo][int(found_issue[1])], found_issue[2] or "", query, login, sent, level)

    def _issue(
        self, method: str, repo: str, issue: dict[str, Any], rest: str, query: dict[str, str], login: str, sent: Any, level: int
    ) -> Any:
        if method != "GET" and rest != "/comments" and level < LEVELS["write"]:
            raise _Refuse(403)
        if rest == "" and method == "GET":
            return issue
        if rest == "/comments":
            if method == "POST":
                return self.add_comment(repo, issue["number"], login, sent["body"])
            return self._page(
                [c for c in self.comments if c["_repo"] == repo and c["_number"] == issue["number"]], query
            )
        if rest == "/sub_issues":
            if method == "POST":
                child = next((i for i in self.issues[repo].values() if i["id"] == sent["sub_issue_id"]), None)
                if child is None:
                    raise _Refuse(404)
                issue["_children"].append(child)
                return issue
            return self._page(issue["_children"], query)
        issue["updated_at"] = self._tick()
        if rest == "" and method == "PATCH":
            issue.update(sent)
            return issue
        if rest == "/labels" and method == "POST":
            issue["labels"] += [{"name": name} for name in sent["labels"]]
            return issue["labels"]
        if rest.startswith("/labels/") and method == "DELETE":
            name = rest.removeprefix("/labels/")
            if name not in [label["name"] for label in issue["labels"]]:
                raise _Refuse(404)
            issue["labels"] = [label for label in issue["labels"] if label["name"] != name]
            return issue["labels"]
        if rest == "/assignees":
            names = sent["assignees"]
            kept = [person for person in issue["assignees"] if person["login"] not in names]
            issue["assignees"] = kept + ([{"login": name} for name in names] if method == "POST" else [])
            return issue
        raise _Refuse(404)

    @staticmethod
    def _page(items: list[Any], query: dict[str, str]) -> list[Any]:
        size, page = int(query.get("per_page", 30)), int(query.get("page", 1))
        return items[(page - 1) * size : page * size]

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def _serve(self) -> None:
                parts = urlsplit(self.path)
                length = int(self.headers.get("Content-Length") or 0)
                sent = json.loads(self.rfile.read(length)) if length else {}
                login = self._login()
                status, answer = 200, None
                with fake._lock:
                    fake.requests.append((login or "", self.command, parts.path))
                    try:
                        if login is None:
                            raise _Refuse(401)
                        answer = fake._answer(
                            self.command, unquote(parts.path), dict(parse_qsl(parts.query)), login, sent
                        )
                    except _Refuse as refusal:
                        status, answer = refusal.status, {"message": "refused"}
                    data = json.dumps(answer).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = do_PATCH = do_DELETE = _serve

            def _login(self) -> Optional[str]:
                login = (self.headers.get("Authorization") or "").removeprefix("Bearer token-")
                return login if login in fake.logins else None

            def log_message(self, *_: Any) -> None:
                pass

        return Handler
