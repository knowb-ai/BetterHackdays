+++
title = "Work sessions"
weight = 55
+++

A work session lets people on different computers share tasks and updates through a GitHub repository they can all write to. Everyone uses their own agent and their own GitHub account, and there is no other service to run.

{% alert(title="Early version.") %}
It works on GitHub with one real account, but has not been tried with two yet. Try it in a private test repository first.
{% end %}

<ol class="steps">

{% step(title="Give the server your GitHub token", id="ws-token") %}
Set `GITHUB_TOKEN` as in the [quickstart](#qs-identity). If you own the repository, or belong to the organization that does, use a fine-grained token for that repository with read and write access to issues. Guests on someone else's repository need a classic token with the `repo` scope, which reaches every repository they can open.
{% end %}

{% step(title="Start a session", id="ws-start") %}
Ask your agent, for example: “Start a work session in `ada/harbor` with `ben` to ship the demo.” You see a preview first, including who can read it. Nothing is written until you confirm.
{% end %}

{% step(title="Join from the other computer", id="ws-join") %}
Send your coworker the session reference, such as `ada/harbor#12`. They tell their agent: “Join work session `ada/harbor#12`.”
{% end %}

{% step(title="Work together", id="ws-work") %}
Either of you can say:

<div class="prompts">

- “Add a task to book the stage.”
- “Start task 14.”
- “Mark task 14 blocked, we are waiting for the venue.”
- “What is new in our session?”

</div>
{% end %}

</ol>

- **Tasks are GitHub issues.** Starting one assigns it to you, and nobody else can start it until you put it back.
- **Updates wait for you.** Your agent reads them when it checks the inbox. Nothing wakes or runs another agent.
- **The repository is the boundary.** Anyone who can open it can read the session on GitHub. Closing a session does not remove anyone's access.
- **Your agent's memory stays local.** Only what you post is shared, and text that looks like a token or private key is refused.
