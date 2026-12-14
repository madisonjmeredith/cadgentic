# A Jira ticket

The ticket's repo is the current directory, wherever its `origin` is hosted. If that isn't a git repo, ask which project the ticket belongs to.

## Load the tools

The tools are named `mcp__<server>__<tool>`, with the Jira MCP server setting (or the Bitbucket one) as `<server>`. They're usually deferred, so load them in one `ToolSearch` call:

```
select:mcp__<server>__getAccessibleAtlassianResources,mcp__<server>__atlassianUserInfo,mcp__<server>__getJiraIssue,mcp__<server>__listJiraIssueComments,mcp__<server>__listJiraIssueRemoteIssueLinks,mcp__<server>__downloadJiraIssueAttachment,mcp__<server>__executeRead
```

Add `mcp__<server>__transitionJiraIssue` to the same call when the in-progress or testing status setting is set.

These are the names on Atlassian's v2 server (`https://mcp.atlassian.com/v2/mcp`). If `getJiraIssue` and `listJiraIssueComments` don't load, say the Jira server isn't connected, the setting names the wrong one, or it's still on the retired v1 endpoint, and stop.

Some sessions get a shorter list from the same server, where `listJiraIssueRemoteIssueLinks` and `downloadJiraIssueAttachment` aren't tools of their own. Run each one that's missing through `executeRead`, with its name, the `cloudId`, and its usual arguments as `inputs`: `executeRead` with `name: "downloadJiraIssueAttachment"`, `cloudId`, and `inputs: { attachmentId, outputPath }`. If `executeRead` didn't load either, skip the remote links, and list the attachments under open questions as unread.

Pass the Jira site setting as `cloudId` on every call. When it's empty, call `getAccessibleAtlassianResources` first and use the site if there's only one. With several, stop and say to set the Jira site setting.

## Fetch it

Make these calls in parallel:

- `getJiraIssue` with `issueIdOrKey`, `fields: ["summary", "description", "status", "issuetype", "assignee", "reporter", "parent", "issuelinks", "attachment"]`, `view: "full"`, and `responseContentFormat: "markdown"`.
- `listJiraIssueComments` with `orderBy: "created"`, `view: "evidence"`, and `responseContentFormat: "markdown"`. Page with `startAt` until `isLast` is true, so the latest comment is never missed.
- `listJiraIssueRemoteIssueLinks`, for linked pull requests, pages, and designs.
- `atlassianUserInfo`, for the user's own account ID, which tells their comments from everyone else's.

Before planning, check three things:

- **It's done** (its status category is Done). Say so, with its status, and ask whether to go ahead anyway.
- **It's assigned to someone other than the user.** Say who. It may be theirs to fix.
- **It defers to another ticket:** a parent, or a "blocks" or "is blocked by" link that carries the real requirements. Fetch that one too, with `getJiraIssue`.

## Attachments

Make a folder named for the key in the session's scratchpad, or under `$TMPDIR` when the session has none, since names like `image.png` repeat across tickets, and `curl` won't create it. For each entry in the ticket's `attachment` field, call `downloadJiraIssueAttachment` with its numeric `id` as `attachmentId` and an absolute `outputPath` in that folder. Make the calls in parallel. Each returns a `downloadCommand` whose URL expires within minutes, so run it right away. Images in the description and comments are attachments too.

## Has work started

Run `git fetch origin` first. Work has started, and this is a follow-up run, when the repo has either of these:

- A branch with the key in its name, local or on `origin`: the current branch, `feature/<KEY>`, or any match in `git branch -a | grep -i '<KEY>'`.
- A commit on any branch whose message carries `[<KEY>]`: `git log --all -F --grep='[<KEY>]' --oneline`.

## Moving its status

For each status move `SKILL.md` asks for:

- Skip it when the ticket is already in that status.
- Call `transitionJiraIssue` with `issueIdOrKey` and `targetStatus: { name: "<the setting>" }`, which takes the transition that lands on exactly that status, never one named for it. It returns the status the ticket landed in.
- When the tool didn't load or the call fails, as it does when no transition leads there, say so and carry on.

## How it ships

A branch off the base branch named `feature/<KEY>`, and a pull request, whether or not it's a work project. On a work project, the ticket pattern setting finds the key in the branch name, and the commit and pull-request skills prefix their subjects and titles with `[<KEY>]`.

## Commits and the pull request

Tell `cadgentic:commit` and `cadgentic:pull-request` the ticket's key and title. Nothing in the pull request closes the ticket.

## Follow-up reading

- The branch's commits since it split from its base: `git log origin/<base>..origin/<branch>`, or the local branch when it hasn't been pushed. Add any uncommitted changes when it's the current branch.
- The branch's open pull request, if it has one, and its comments:
  - **GitHub:** `gh pr view <branch> --comments`, and the review comments with `gh api repos/<owner>/<repo>/pulls/<number>/comments`.
  - **Bitbucket:** with the Bitbucket MCP server setting's tools, `listBitbucketRepoPullRequests` with `state: "OPEN"` and `q: source.branch.name = "<branch>"`, then `listBitbucketRepoPullRequestComments`. `workspaceId` and `repoId` come from the origin URL: `git@bitbucket.org:acme/storefront.git` gives `acme` and `storefront`.
- The ticket's comments by anyone other than the user that are newer than the branch's last commit. Those, with the pull request's comments, are the feedback. If the comment that came before the feedback answers or asks something it refers to, read that one too.
