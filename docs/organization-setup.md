# First-Time Organization Setup

**Status:** Design spike for [#27](https://github.com/knowb-ai/BetterHackdays/issues/27).
Nothing here is implemented, and no tool is connected.

First-time setup should let an owner choose which tool holds the main copy of
each kind of record, see whether access works, and see what is public, before
anything is connected or published.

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
