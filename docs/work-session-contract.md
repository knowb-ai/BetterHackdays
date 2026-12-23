# Work Session Contract

**Status:** In progress for [#21](https://github.com/knowb-ai/BetterHackdays/issues/21).
This page describes what is built. The wider target is in
[Work Session and Hack Day Architecture](./hack-day-session-architecture.md).

A work session lets people on different computers share work through a GitHub
repository they can all open. Each person runs their own BetterHackdays server
with their own GitHub token. There is no other service to run.

## What is stored where

| Item | Stored as | Who GitHub says did it |
| --- | --- | --- |
| Session | An issue titled `Work session: <purpose>` | The issue author is the session owner |
| People | A list of logins in the session record | Set by the owner when creating the session |
| Joining | A comment on the session issue | The comment author |

The session record is one hidden line at the end of the issue text:

```text
<!-- betterhackdays {"kind":"session","version":1,"participants":["ben"]} -->
```

A session is referred to as `owner/repository#12`, or by its issue link. Knowing
the reference does not give access.

## Who can do what

Every call checks these again with GitHub:

1. `GITHUB_TOKEN` belongs to a person. Tools never accept a login, role or
   permission from the caller.
2. That person can write to the repository.
3. That person is the session owner, or is named in the session.

Writing also needs an open session, and a repository that is private or was
knowingly chosen as public when the session was created.

**The repository is the real boundary.** Anyone who can write to it can read and
edit its issues on GitHub, including the session record. Being named in a session
controls what the BetterHackdays tools will do, not what GitHub allows. Nothing
from HotMem is shared through a session yet, and it should not be until the list
of people is protected from such edits.

## Tools

| Tool | What it does |
| --- | --- |
| `session_create` | Shows a preview, then creates the session when `confirmed` is true |
| `session_get` | Reads the purpose, state, people and who has joined |
| `session_join` | Records that you joined. Joining twice changes nothing |

Creating a session never invites anyone. The preview lists each person who still
needs write access, so the owner can grant it on GitHub.

## Results

A refused call returns `status: denied` with a `reason` and a `detail` that says
what to do next. Text that looks like a token or private key is refused before
anything is sent.

## Token

`GITHUB_TOKEN` needs read access to repository metadata, and read and write access
to issues, for the chosen repository only. Set `GITHUB_API_URL` only for a GitHub
Enterprise server.
