# First-Time Organization Setup

**Status:** Design spike for [#27](https://github.com/knowb-ai/BetterHackdays/issues/27).
Nothing here is implemented, and no tool is connected.

First-time setup should let an owner choose which tool holds the main copy of
each kind of record, see whether access works, and see what is public, before
anything is connected or published.

## Answers in short

1. **Tool choice.** Every kind of record starts on GitHub. The owner may move
   operations work or technical tasks to Linear, and pages to Notion. Code always
   stays in its GitHub repository. Each kind of record has exactly one main tool.
2. **Links between tools.** A Linear task holds a plain link to its GitHub issue,
   and the issue links back. Status lives only in the main tool and is not copied.
   Linear's GitHub Issues Sync copies titles, status and comments, so setup must
   not turn it on [11]. Linear attachments can carry the link [12].
3. **Access checks.** Setup reads each chosen place once, with read-only access,
   and shows one of four results: works, partly works, not found or not shared,
   or could not check.
4. **Ownership preview.** The owner sees every record type, its main tool, the
   access result and who can see it, then confirms or goes back.
5. **Page publishing.** The preview lists pages one at a time. Publishing is done
   by the owner in Notion, never by setup.

## Walkthrough

Lantern Works is a fictional organization with one owner, Ada, and two coworkers.

### Path A: GitHub only

1. Ada names the organization and one product, Harbor.
2. Setup offers GitHub for all four kinds of record. Ada accepts.
3. Ada picks the repository `lantern-works/harbor`. Setup reads it once.
4. Setup shows the preview. Every line works, so Ada confirms.

Setup is complete. Linear and Notion are never mentioned as missing.

### Path B: adding Linear and Notion

1. Ada chooses Linear for technical tasks and Notion for product and design pages.
2. Ada gives read-only access to one Linear team, and shares one Notion page.
3. Ada also lists a second Notion page but forgets to share it.
4. The preview shows the problem page and one page whose visibility is unknown.
5. Ada shares the missing page and checks again, or confirms without it. A page
   left out is recorded as "not set up", not as private.

## Records, tools and checks

| Record | Default | Can move to | Access check | Visibility shown |
| --- | --- | --- | --- | --- |
| Operations work | GitHub Issues | Linear | Read the repository or team | Repository visibility, or team access |
| Technical tasks | GitHub Issues | Linear | Read the repository or team | Repository visibility, or team access |
| Product and design pages | Markdown in GitHub | Notion | Read each chosen page | Repository visibility, or `public_url` |
| Code | GitHub | Nothing else | Read the repository | Repository visibility |

## Preview

```text
Lantern Works / Harbor                              nothing is connected yet

RECORD                MAIN TOOL                     ACCESS                   WHO CAN SEE IT
Operations work       GitHub  lantern-works/harbor  Works                    Private repository
Technical tasks       Linear  Harbor team           Works                    Everyone in the workspace
Code                  GitHub  lantern-works/harbor  Works                    Private repository
Pages                 Notion
  Harbor overview                                   Works                    PUBLIC on the web
    Pricing notes     (subpage)                     Works                    UNKNOWN - parent is public
  Launch plan                                       Not found or not shared  UNKNOWN

2 things need your attention
  ! Pricing notes sits under a public page. Check it in Notion.
  ! Launch plan could not be read. Share it, or leave it out.

[ Check again ]   [ Leave out Launch plan ]   [ Confirm this map ]
```

Preview rules:

- Show "unknown" whenever a tool does not report visibility. Never show "private"
  as a default.
- A subpage of a public page is "unknown" until its own state is read.
- Public pages come first and are marked in words, not only by color.
- Confirming saves the map. It does not connect, publish, move or copy anything.

## How this relates to work sessions

[#21](https://github.com/knowb-ai/BetterHackdays/issues/21) sets up one work
session: its people, repository, Project and sharing rules. This setup happens
once per organization, before any session, and only records where things live.

- A session may use the confirmed map as its default repository and Project.
- A session must also work with no organization setup at all.
- Inviting people, granting access and sharing memory stay in #21.

## Open decisions

| Decision | Owner | Suggested answer |
| --- | --- | --- |
| Where is the confirmed map saved? | Repository owner | A small file in the organization's own private repository |
| Does Linear hold operations work, or only technical tasks? | Repository owner | Let each organization choose, one main tool per record |
| Who checks subpages that show "unknown"? | Repository owner | The person confirming the map |
| Does an inherited public subpage report its own `public_url`? | First build issue | Test with one disposable page tree |

## Recommendation

**Change the approach: start with GitHub only, and add other tools one at a time.**

1. The smallest useful slice is Path A: read one repository and show the preview.
   It needs no new service and fits the current [MVP scope](./mvp-scope.md).
2. Add Notion next, read-only, because page visibility is the clearest risk this
   preview can catch. Start with the subpage test above.
3. Add Linear last. Everything it would hold already has a home on GitHub.

Do not build any of this before the session contracts in #21 are defined, because
both need the same description of a repository and its access. Each step needs its
own issue and the owner's approval.

## What the tools can report

Checked on 2026-12-22 against official documentation. No live workspace was
tested.

| Question | GitHub (required) | Linear (optional) | Notion (optional) |
| --- | --- | --- | --- |
| Can setup use read-only access? | Yes, with a token limited to reading [1] | Yes, with the `read` scope [3] | Yes, with only the read content capability [6] |
| Can access be limited to chosen places? | Yes, to selected repositories [1] | Personal API keys can be limited to teams [4]. The OAuth page does not describe a team limit for user tokens [3] | Yes. Someone must share each page, and its child pages follow [7] |
| What does no access look like? | `404`, the same as a repository that does not exist [1] | Not stated in the pages checked | `404 object_not_found`, the same as a page that does not exist [8] |
| Does it report who can see a record? | Yes, repository `visibility` [2] | A team is public to the workspace or private to its members [5] | It reports `public_url`, which is `null` when the page is not published [9]. No list of people or groups it is shared with was found |
| Can a record be public on the web? | Yes, a public repository | Not stated in the pages checked | Yes. Publishing a page also publishes its subpages by default [10] |
| Can setup publish through the API? | Not needed | Not needed | No publishing endpoint was found in the pages checked. The documented route is the Share menu [10] |

### What this means for setup

- **"Not found" has two causes.** GitHub and Notion both hide the difference
  between a missing record and one that was not shared. Setup must say "not found
  or not shared" and never guess which.
- **Notion can report publishing.** `public_url` answers whether a page has been
  published, if the client passes that field on. A client that drops the field
  must show "unknown".
- **Subpages are the risk.** Publishing one page can expose the pages under it.
  The documentation checked does not say whether an inherited subpage has its own
  `public_url`, so that needs a test before any build relies on it.
- **Publishing stays manual.** Setup can show a page's state and link to it. The
  owner publishes in Notion.

### Sources

1. [GitHub REST API troubleshooting](https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api) and [personal access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
2. [GitHub repositories API](https://docs.github.com/en/rest/repos/repos)
3. [Linear OAuth scopes](https://linear.app/developers/oauth-2-0-authentication)
4. [Linear API keys](https://linear.app/docs/api-and-webhooks)
5. [Linear members and roles](https://linear.app/docs/members-roles) and [private teams](https://linear.app/docs/private-teams)
6. [Notion capabilities](https://developers.notion.com/reference/capabilities)
7. [Notion authorization](https://developers.notion.com/guides/get-started/authorization)
8. [Notion status codes](https://developers.notion.com/reference/status-codes)
9. [Notion page object](https://developers.notion.com/reference/page)
10. [Notion public pages](https://www.notion.com/help/public-pages-and-web-publishing)
11. [Linear GitHub integration](https://linear.app/docs/github)
12. [Linear attachments](https://linear.app/developers/attachments)
