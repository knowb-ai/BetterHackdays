"""MCP server entry point for BetterHackdays Hack Day tools."""

from __future__ import annotations

from typing import Any, Callable, Optional

from . import mcp_tools
from .db import init_db


SERVER_NAME = "betterhackdays-hack-day"


WORKSPACE_REPO_CONNECTOR_MODEL = {
    "owner": "GitHub owner or organization for the connected workspace repo.",
    "repo": "GitHub repository name used as durable team project state.",
    "default_branch": "Default branch for reviewable workspace writes.",
    "permission_status": "Current permission state for the team room.",
    "allowed_write_targets": [
        "README.md",
        "AGENTS.md",
        "docs/event-context.md",
        "docs/team-profile.md",
        "docs/idea.md",
        "docs/process-plan.md",
        "docs/checklist.md",
        "docs/submission.md",
        ".betterhackdays/session.json",
        ".betterhackdays/tooling.md",
        ".betterhackdays/skills/",
    ],
    "last_synced_planning_snapshot": (
        "Timestamp or identifier for the latest team-room planning state synced "
        "to the workspace repo."
    ),
}


TOOL_DESCRIPTIONS: dict[str, str] = {
    "connect_harness": "Connect a coding harness and create an active participant profile.",
    "update_profile": "Update profile fields used by matchmaking and planning.",
    "get_match_cards": "Return anonymized, scored candidate match cards.",
    "like_profile": "Like a candidate and create a match when the like is mutual.",
    "pass_profile": "Pass on a candidate without creating a match.",
    "get_matches": "Return open matches for a harness.",
    "start_survey": "Start or restart the Socratic onboarding survey.",
    "answer_survey": "Record one onboarding survey answer.",
    "get_survey_state": "Read survey progress without advancing it.",
    "ingest_event_text": "Normalize pasted hackathon text into event context.",
    "rank_idea_suggestions": "Rank concise idea suggestions from event and team signals.",
    "generate_process_timeline": "Generate a deadline-aware Hack Day execution timeline.",
    "generate_prep_checklist": "Generate immediate prep tasks and first-hour focus.",
    "resolve_slug": "Resolve Hack Day codes, standalone slugs, and room keywords.",
    "list_project_rfps": "List approved KnowB project RFPs and public resources separately from idea suggestions.",
    "read_project_rfp": "Read a single approved KnowB project RFP brief by ID or title.",
    "search_project_rfps": "Search approved KnowB project RFPs and optionally allowlisted public design resources.",
    "compare_project_rfps": "Compare two or more approved KnowB project RFPs side-by-side.",
    "list_design_resources": "List explicitly allowlisted public design philosophy documents and assets from knowb-ai.github.io.",
    "read_design_resource": "Read an allowlisted public design philosophy document or asset from knowb-ai.github.io.",
    "search_design_resources": "Search allowlisted public design philosophy documents and assets.",
    "fetch_idea_catalogue": "Fetch the canonical Cloud Builder Stack idea catalogue live and return ideation-only suggestions.",
    "qualify_idea": "Deterministically qualify a candidate idea against the canonical catalogue, open public projects, and showcase.",
    "propose_idea_catalogue_addition": "Preview and optionally submit a qualified, human-reviewed idea as a PR to Cloud Builder Stack.",
    "preview_contributor_request": "Preview a refinement draft, expression of interest, contribution-access request, or work-elevation request.",
    "submit_contributor_request": "Submit a contributor request after verifying caller identity and write permission on BetterHackdays.",
    "list_contributor_requests": "List private contributor requests for the verified requester or a verified BetterHackdays maintainer/admin.",
    "authorize_github_mutation": "Verify authenticated human identity, exact repository permission, and Kenobi scope before any GitHub write.",
    "grant_repository_access": "Separate owner-only, explicitly confirmed repository access grant scoped to an allowlisted repository.",
    "session_create": "Create a work session in an existing GitHub repository. Shows a preview first and writes only when confirmed is true.",
    "session_get": "Read a work session: its purpose, state, people and who has joined.",
    "session_join": "Join a work session you are named in, using your own GitHub account.",
    "session_close": "Close a work session you own. Its history stays readable and open tasks stay open.",
    "session_post_update": "Post an update to a work session, or to one of its tasks.",
    "session_inbox": "Read what others in a work session wrote. Items repeat until you pass the returned cursor as acknowledge.",
    "task_create": "Add a task to a work session as a GitHub issue, optionally assigned to someone in it.",
    "task_list": "List a work session's tasks with their status and who has them.",
    "task_update": "Set a task to todo, in_progress, blocked or done. Starting a task assigns it to you, unless someone else has it.",
    "task_complete": "Mark a task done and close its GitHub issue.",
}


def _load_mcp_server_class() -> type[Any]:
    try:
        from mcp.server.mcpserver import MCPServer
    except ImportError as exc:
        raise RuntimeError(
            "The BetterHackdays MCP server requires version 2 of the `mcp` package. "
            "Install or update dependencies with "
            "`.venv/bin/pip install -r requirements.txt`."
        ) from exc
    return MCPServer


def _register_tool(server: Any, name: str, func: Callable[..., Any]) -> None:
    description = TOOL_DESCRIPTIONS.get(name, name.replace("_", " "))
    tool_decorator = server.tool(name=name, description=description)
    tool_decorator(func)


def create_server(server_cls: Optional[type[Any]] = None) -> Any:
    """Create and populate the MCP server without starting transport."""
    init_db()
    cls = server_cls or _load_mcp_server_class()
    server = cls(SERVER_NAME)
    for name, func in mcp_tools.MCP_TOOLS.items():
        _register_tool(server, name, func)
    return server


def main() -> None:
    server = create_server()
    server.run()


if __name__ == "__main__":
    main()
