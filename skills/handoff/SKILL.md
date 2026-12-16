---
name: handoff
description: Draft a Jira comment in Cadgentic's house style that hands a ticket's work back for review once it's deployed and QA has passed, or that answers a ticket asking a question, with hours from the estimator when it asks for an estimate. cadgentic:resolve calls it when the handoff skill setting is empty. A handoff posts on the user's go-ahead, tags and assigns the reporter, and moves the ticket to the testing status. A reply is held for the user. Takes ABC-123 or a ticket URL, then handoff or reply.
argument-hint: <ABC-123 or ticket URL> [handoff | reply] [notes, hours, or what to answer]
---

# Handoff

Write the comment that closes out a round of work on a Jira ticket. There are two modes:

- **Handoff:** the work is deployed for review and QA passed. The comment tells the reporter where to check it and what changed. On the user's go-ahead this skill posts it, assigns the reporter, and moves the ticket to the testing status.
- **Reply:** the ticket asks a question (an estimate, a recommendation, an investigation), and the answer is the deliverable. This skill drafts it and holds it. It posts only when the user says to.

`cadgentic:resolve` calls this when its handoff skill setting is empty. A handoff skill the user set replaces this one entirely. It also runs by hand, after work done outside `resolve`.

## Settings

- Jira MCP server: "${user_config.jira_mcp_server}" (empty means the Bitbucket MCP server setting, "${user_config.bitbucket_mcp_server}")
- Jira site: "${user_config.jira_site}"
- Testing status: "${user_config.jira_testing_status}" (empty means no move)

## 1. Find the ticket and the mode

Take the key from `$ARGUMENTS`:

- A bare key like `ABC-123` or `abc-123`. Uppercase it.
- A URL with `/browse/<KEY>` in its path. The key is the path segment after `/browse/`. When the Jira site setting is set and the URL is on another host, stop and say so.
- A GitHub issue (`#123`, `owner/repo#123`, or a GitHub URL): say this skill hands off Jira tickets only and there's no handoff for a GitHub issue, and stop.
- Nothing: ask for a ticket key.

`handoff` or `reply` in `$ARGUMENTS` sets the mode. Anything else there is the user's input (a URL, hours, what to answer, a note), and it wins over what the steps below would work out.

## 2. Load the tools and fetch the ticket

The tools are named `mcp__<server>__<tool>`, with the Jira MCP server setting (or the Bitbucket one) as `<server>`. They're usually deferred, so load them in one `ToolSearch` call:

```
select:mcp__<server>__getAccessibleAtlassianResources,mcp__<server>__atlassianUserInfo,mcp__<server>__getJiraIssue,mcp__<server>__listJiraIssueComments,mcp__<server>__addOrEditJiraIssueComment,mcp__<server>__editJiraIssue,mcp__<server>__transitionJiraIssue
```

These are the names on Atlassian's v2 server (`https://mcp.atlassian.com/v2/mcp`). If `getJiraIssue` and `listJiraIssueComments` don't load, say the Jira server isn't connected, the setting names the wrong one, or it's still on the retired v1 endpoint, and stop.

Pass the Jira site setting as `cloudId` on every call. When it's empty, call `getAccessibleAtlassianResources` first and use the site if there's only one. With several, stop and say to set the Jira site setting.

Make these calls in parallel:

- `atlassianUserInfo`, for the user's own account ID.
- `getJiraIssue` with `issueIdOrKey`, `fields: ["summary", "description", "status", "reporter", "assignee", "parent", "issuelinks"]`, `view: "full"`, and `responseContentFormat: "markdown"`.
- `listJiraIssueComments` with `orderBy: "created"`, `view: "evidence"`, and `responseContentFormat: "markdown"`. Page with `startAt` until `isLast` is true, so the latest comment is never missed.

From the comments, note:

- **The user's last handoff:** their latest comment that says work is ready for review, updated, fixed, or added on a review environment.
- **What's come in since the user last commented:** every comment by someone else after the user's latest comment.

## 3. Choose the mode

`cadgentic:resolve` always passes one. Without one, find the ticket's branch: the current branch when its name has the key, or else the match in `git branch -a | grep -i '<KEY>'`, normally `feature/<KEY>`.

- **Handoff** when the branch has commits newer than the user's last comment on the ticket, or any commits when the user hasn't commented.
- **Reply** when it has none and someone else has commented since the user last did, or the user's input says what to answer.
- **Otherwise,** or when both fit, ask which and stop.

Then read the mode's reference and follow it from its first step. Read only that one:

- Handoff: [references/handoff.md](references/handoff.md)
- Reply: [references/reply.md](references/reply.md)

## Who's tagged

One person, on a line of their own at the top:

- **A handoff** tags the reporter.
- **A reply** tags the author of the comment it answers, or the reporter when it answers the ticket's own ask.
- **When that's the user,** tag no one, unless the user names someone.

Add a `cc:` only when the user asks for one.

## Posting a comment

A mention needs HTML, so the comment goes to Jira as HTML. Build the body like this:

1. `<p><span data-type="mention" data-user-id="<account ID>">@<Display Name></span></p>`, left out when no one is tagged. The account ID and display name come from the ticket's `reporter` field or the answered comment's author.
2. The comment: each paragraph a `<p>`, lists as `<ul>` or `<ol>` (a sub-item is a nested list inside its `<li>`), links as `<a href="<url>"><url></a>`, and backticks as `<code>`. Escape `&`, `<`, and `>` in the text. A link holds the URL alone: punctuation that follows a URL in the text, like a sentence's period or a parenthesis opened before the URL, goes after `</a>`, never in the `href` or the link text. Before the body goes to Jira, check every `href`: one that ends in `.`, `,`, `:`, `;`, `!`, or `?` took that punctuation from the sentence, so move it after `</a>`.
3. Each ticket key the comment names, written `<a href="https://<site>/browse/<KEY>" data-card-appearance="inline"></a>`. Jira shows it as a smart link with the key and the ticket's title, so the anchor stays empty and the key isn't repeated beside it. A match of `[A-Z][A-Z0-9]+-[0-9]+` outside `<code>` and outside a link is a key when it's this ticket, its `parent`, one of its `issuelinks`, or one `getJiraIssue` finds with `fields: ["summary"]`, with one call per other match, in parallel. Any other match, like UTF-8 or SHA-256, stays as text.
4. Each `[screenshot N]` line as that screenshot's image, from [Screenshots](#screenshots) below.
5. `Deployment notes:` as `<strong>Deployment notes:</strong>`, with its list after it. It's the only bold.
6. The trailer, last: the attribution line Claude Code's instructions give for pull requests in this session, or `🤖 Generated with <a href="https://claude.com/claude-code">Claude Code</a>` if there isn't one.

Post it with `addOrEditJiraIssueComment`, `issueIdOrKey`, `contentFormat: "html"`, and the body as `commentBody`. If the outcome is unknown, like a timeout, read the comments again before trying again, and never post a second copy. Its link is `https://<site>/browse/<KEY>?focusedCommentId=<commentId>`.

### Screenshots

A comment with `[screenshot N]` lines uploads its images once the user has said to post it, and not before. Load `uploadAttachmentToJiraIssue`, `getContentFormatGuide`, `discover`, `executeRead`, and `executeWrite` from the same server in one `ToolSearch` call. Some sessions get a shorter list, where the first two aren't tools of their own. Run each missing one through `discover`: called with a query that says what the tool does, it gives the tool's `inputs` and the execute tool that runs it, which takes the tool's `name`, the `cloudId`, and its usual arguments as `inputs`.

In one message, send the first phase of `uploadAttachmentToJiraIssue` for each file, with its absolute path as `filePath`, and `getContentFormatGuide` with `toolName: "addOrEditJiraIssueComment"`. Then run the commands the uploads return, together, which give each file's ID and its collection. Each `[screenshot N]` line becomes an image, written the way the guide shows one, with those IDs and the file's name as its alt text. A file in the body skips the upload's second phase.

A screenshot that can't go in, because its tools won't load or its file won't upload, leaves its line out. If the post is refused with images in it, nothing was posted: post it once more without them, and attach their files to the ticket with the upload's second phase. Either way, say which screenshots aren't in the comment, so the user can add them by hand.
