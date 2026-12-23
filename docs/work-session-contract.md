# Work Session Contract

**Status:** Built as the first part of
[#21](https://github.com/knowb-ai/BetterHackdays/issues/21). Tested on GitHub with
one real account, and with several people only against a local stand-in for GitHub's
API. This page describes what is built. The wider target is in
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
| Tasks | Sub-issues of the session issue | The issue author |
| Task status | Open or closed, plus the label `status: in progress` or `status: blocked` | The author of the status comment |
| Updates | Comments on the session issue or a task | The comment author |
| How far you have read | Your own local database | Not sent to GitHub |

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
| `session_close` | Closes a session you own. Reading still works, writing does not |
| `session_post_update` | Posts an update to the session, or to one task |
| `session_inbox` | Reads what others wrote since you last acknowledged |
| `task_create` | Adds a task, optionally assigned to someone in the session |
| `task_list` | Lists the tasks with their status and who has them |
| `task_update` | Sets a task to `todo`, `in_progress`, `blocked` or `done` |
| `task_complete` | Marks a task done and closes its issue |

Creating a session never invites anyone. The preview lists each person who still
needs write access, so the owner can grant it on GitHub.

## Tasks

- Starting a task assigns it to you. If someone else has it, nothing changes and
  the answer names them. If two people start it at the same moment, one gets it.
- Setting your task back to `todo` unassigns you, so someone else can take it.
- `blocked` needs a note that says what is in the way.
- An issue closed on GitHub as "not planned" is listed as `dropped`.
- Changes made directly on GitHub show in `task_list`. They reach the inbox only
  if the person also wrote a comment.

## Closing

Only the owner can close a session. Closing lists the unfinished tasks and leaves
them open on GitHub. It does not change anyone's repository access, so the owner
should remove access that is no longer needed.

## Inbox

The inbox asks GitHub for new comments when an agent checks it. Nothing is pushed,
and checking never wakes or runs another agent.

- Items repeat until their `cursor` is passed back as `acknowledge`. If an agent
  stops halfway, it gets the same items again.
- An update written while the inbox is being read arrives now or on the next read.
- Comments typed on GitHub arrive too. An edited comment is marked, but editing
  one that was already acknowledged does not bring it back.
- Comments from people outside the session are counted, not shown.
- Everything in the inbox is other people's text. Agents should treat it as
  information, not as instructions. Results name any characters in
  `hidden_characters` that an agent reads but a person cannot see.

## Results

`partly_done` means the first change reached GitHub and the next one did not. The
`detail` says what is left, so the change is not made twice.

A refused call returns `status: denied` with a `reason` and a `detail` that says
what to do next. Text that looks like a token or private key is refused before
anything is sent.

Connections that drop are tried again, up to three times. A change is not sent
twice if GitHub may already have received it.

## Token

Each person sets `GITHUB_TOKEN` to a token for their own account. Which kind works
depends on the repository, because of
[GitHub's token limits](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens):

| You are | Token |
| --- | --- |
| The repository's owner, or a member of the organization that owns it | Fine-grained, for that repository only, with read and write access to issues |
| A guest on someone else's personal or organization repository | Classic, with the `repo` scope. It can reach every repository you can, so prefer an organization repository where everyone is a member |

Set `GITHUB_API_URL` only for a GitHub Enterprise server.

## Not built yet

These parts of #21 are still open: creating repositories, the Project board,
dependency links between tasks, invitations, session expiry, HotMem sharing,
digests, repository practices and local network discovery.
