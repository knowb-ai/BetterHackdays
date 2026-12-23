# Plan: first shared session (#21)

Temporary plan for the GitHub-only start of
[#21](https://github.com/knowb-ai/BetterHackdays/issues/21). The last work package
removes this file. One commit per work package, made after its minimum viable test
(MVT) passes.

**Outcome:** two people on different computers work in one session. Each uses their
own agent and GitHub login. They see the same tasks and receive each other's updates,
even if one of them was offline.

| WP | Outcome | MVT |
| --- | --- | --- |
| 0 | This plan | Every included item below maps to a package |
| 1 | Create, read and join a session | Two separate servers with separate databases and logins: one creates, the other joins, and the first sees it. A third login is refused |
| 2 | Updates and inbox | An update posted while the other server is off arrives when it starts again, and stays until it is acknowledged |
| 3 | Shared tasks | One person adds a task, the other starts and completes it, and both lists agree. A task someone else has started cannot be taken |
| 4 | Closing a session | Only the owner can close it. After that, reading works and writing is refused |
| 5 | Docs and public manual, plan removed | The generated reference is current, the site builds, and the full two-person walkthrough passes |

**How it is tested:** a small local stand-in for GitHub's API, so the tests need no
account or network. It copies GitHub's access rules, such as hiding private
repositories. A run against real GitHub needs a private test repository and a second
account, and is reported separately.

**Limits of this slice:** it uses an existing repository and sends no invitations.
Not included: creating repositories, the Project board, dependency links, HotMem
sharing, repository practices, session expiry and local network discovery. They stay
open in #21.
