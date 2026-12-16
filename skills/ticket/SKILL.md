---
name: ticket
description: File a Jira ticket for a bug or enhancement found outside the current work on a work project, written for a project manager and client to sign off on. Sizes it in Claude hours with a Sonnet estimator, adds a screenshot when the problem shows at a public URL, then assigns it, tags the assignee, and links it to the branch's ticket when there is one. A finding that only affects developers is assigned to the developer instead. The side-issue skill calls it on work projects. Run it directly to file a finding yourself.
argument-hint: [the finding] [ABC-123 | ABC]
---

# Ticket

On a work project, a finding outside the current work becomes a Jira ticket for the project manager, not a GitHub issue. They read it first, then send the client the part above the rule so the client can approve the hours. So the top half is written for people who aren't developers and makes the case for the work. The technical detail goes below a horizontal rule for whoever builds it.

This skill files without a review pause. The assignee reviews the ticket in Jira before anyone else sees it.

A finding that only affects developers is the exception. It's assigned to the developer running this skill, with no tag, and they decide whether it goes to the project manager.

## Settings

- Jira MCP server: "${user_config.jira_mcp_server}" (empty means the Bitbucket MCP server setting, "${user_config.bitbucket_mcp_server}")
- Jira site: "${user_config.jira_site}"
- Assignee: "${user_config.jira_assignee}" (an account ID or email)
- Writer: "${user_config.jira_voice_skill}"

If the assignee setting is empty, say Jira filing isn't set up and stop.

## 1. Gather what's needed

- **The finding:** bug or enhancement, each location as `path:line`, what was run and seen, what was only read in the code, and anything the user said. Take it from the request. A `cadgentic:side-issue` brief carries all of it.
- **The related ticket, or the project when none relates:** the key passed in, or else the first match of `[A-Z][A-Z0-9]+-[0-9]+` in the current branch name (`git branch --show-current`). The new ticket goes in that ticket's project and links back to it. A project key passed in on its own (`ABC`) means no ticket relates: the new ticket goes in that project, with no link. With neither:
  1. Take the project keys from the `[ABC-123]` prefixes on recent commit subjects (`git log -50 --format=%s`).
  2. Ask the user which ticket the work relates to, and say that none is an answer too: the ticket then goes in the one project those prefixes name, or one the user names, without a link. No related ticket is not a no to filing.
  3. When the answer is none and the prefixes name no project or more than one, ask which project.

  A caller running in the background can't ask, so it has to pass a ticket key or a project key.
- **Who it's for:** the developer when the cost of leaving it falls only on developers: build tooling, local setup, scripts, tests, code structure, logging only developers read. Nothing a customer, the client's staff, search engines, or assistive tech would ever notice, and no change to how the site behaves or performs. Anything else is for the assignee, and so is anything in between.
- **A security vulnerability** never goes in a ticket. Tell the user and stop.

## 2. Load the tools and look things up

The tools are named `mcp__<server>__<tool>`, with the Jira MCP server setting (or the Bitbucket one) as `<server>`. They're usually deferred, so load them in one `ToolSearch` call:

```
select:mcp__<server>__getAccessibleAtlassianResources,mcp__<server>__atlassianUserInfo,mcp__<server>__lookupJiraAccountId,mcp__<server>__getJiraUser,mcp__<server>__searchJiraIssuesUsingJql,mcp__<server>__getJiraIssue,mcp__<server>__addOrEditJiraIssueComment,mcp__<server>__listJiraProjectIssueTypesMetadata,mcp__<server>__createJiraIssue,mcp__<server>__editJiraIssue,mcp__<server>__createJiraIssueLink,mcp__<server>__uploadAttachmentToJiraIssue,mcp__<server>__getContentFormatGuide,mcp__<server>__discover,mcp__<server>__executeRead,mcp__<server>__executeWrite
```

These are the names on Atlassian's v2 server (`https://mcp.atlassian.com/v2/mcp`). If `searchJiraIssuesUsingJql` and `createJiraIssue` don't load, say the Jira server isn't connected, the setting names the wrong one, or it's still on the retired v1 endpoint, and stop.

Some sessions get a shorter list from the same server, where `lookupJiraAccountId`, `getJiraUser`, `listJiraProjectIssueTypesMetadata`, `createJiraIssueLink`, `uploadAttachmentToJiraIssue`, and `getContentFormatGuide` aren't tools of their own. For each one that's missing, call `discover` with a query that says what it does, in parallel. Its result gives the tool's `inputs` and the `executeTool` that runs it. Call that execute tool with the missing tool's `name`, the `cloudId`, and its usual arguments as `inputs`: `executeRead` with `name: "getJiraUser"`, `cloudId`, and `inputs: { accountId }`. Every call below to a missing tool goes that way, both phases of the upload included. If `discover` or the execute tool it names didn't load, stop before filing when this step needs a tool that's missing, and say which. A step 7 tool that's missing counts as a failed link or screenshot.

Pass the site setting as `cloudId` on every call. When it's empty, call `getAccessibleAtlassianResources` first and use the site if there's only one. With several, stop and say to set the Jira site setting.

Then make these three calls in parallel:

- Who gets it: for the assignee, their account ID and display name from `lookupJiraAccountId` for an email or `getJiraUser` for an account ID. For the developer, their account ID from `atlassianUserInfo`.
- A duplicate search with `searchJiraIssuesUsingJql`: `project = <PROJECT> AND text ~ "<key terms>" ORDER BY created DESC`, with `fields: ["summary", "status", "resolution"]`, `view: "full"`, and `maxResults: 20`. The other views drop the resolution. Keep status and resolution names out of the JQL: they differ by site, and a name the site doesn't have fails the whole query.
- The project's issue types, with `listJiraProjectIssueTypesMetadata`.

When a result looks like it covers the finding, read its description with `getJiraIssue` to be sure. Then:

- **An open ticket covers it** (its status category isn't Done): don't file another. Go to step 9.
- **A declined ticket covers it:** closed with a resolution or status that says the work won't happen, such as Won't Do, Won't Fix, Declined, Rejected, or Canceled. Don't file it again. Go to step 10.

A ticket closed because the work was done doesn't count.

## 3. Size it, and take a screenshot when one fits

These two don't depend on each other, so send the estimator's Agent call in the same message as the screenshot's first call, and have both before step 4.

**The estimate.** Launch the `cadgentic:estimator` agent with the Agent tool. Fill in this brief and add nothing else:

```
Size the work this finding calls for, in the git repo at <repo root>.

Kind: <bug | enhancement>
Where:
<path:line, one per line>
What's wrong and what the fix would do:
<from the finding, in a few lines>

Read the code at each location, and enough around it to see what a fix touches.

Size it in Claude hours: the time the developer will log for the whole job with Claude Code doing the build. That covers planning, building, local checks, the pull request, deploying for review, QA, the developer's own review, deploying live, and the handoff. It is not how long writing the code by hand would take.

Err low. The client weighs every hour, and plenty will balk at 2 for a small fix. Start at 0.5 hours, the smallest figure, and add time only for work you can name: each template, page type, or component the fix has to change, a third-party module or app to work around, content or settings to change in an admin, several flows to test. Most small fixes are 0.5-1 hour. 2 hours or more is a long session.

Give a range in half-hour steps, low to high: 0.5-1, 1-1.5, 1-2, 2-3.

Reply with exactly these four lines:

READ: <each file you opened, comma-separated, or "none">
ESTIMATE: <low>-<high>
TAKES THE TIME: <one plain sentence for a client naming the parts that take the time, only when the high end is 2 or more; otherwise "none">
BASIS: <one line: what the fix touches>
```

When `READ` is `none` or empty, the range came from the finding alone. Launch the estimator once more with the same brief and this line at the end: `Your last reply read no files. Open the code at each location before you size it.`

If a reply isn't in that form, or the second one still read no files, file the ticket without an estimate and say so.

**The screenshot.** Take one only when the problem shows on a page anyone can open at a URL, without signing in, typing anything, or changing anything: a storefront page or a preview link. Skip it for an admin, a signed-in page, a state that takes setup (a cart with items in it), and anything that isn't visible on a page.

- Use a browser tool the session has, in a new page or tab. Capture the part that shows the problem, at a mobile width when that's where it shows.
- Save it where the browser tool can write and git won't list it. The chrome-devtools server writes only inside the session's working directory (the folder the session started in), so make a folder there that ignores itself:

  ```bash
  dir=$(mktemp -d "<the session's working directory>/.ticket-screenshot.XXXXXX") && printf '*\n' > "$dir/.gitignore" && echo "$dir"
  ```

  Pass a file in the folder it prints as the screenshot's `filePath`. Without one, the server saves nothing. Move the file to a new folder in the session's scratchpad (or under `$TMPDIR` when the session has none). Then remove the printed folder with `rm <folder>/.gitignore` and `rmdir <folder>`, whether the screenshot worked or not.
- Run the `cadgentic:optimize-image` skill on the moved file before it goes anywhere.
- If any of this fails, file without a screenshot and say so.

## 4. Write it

- **Writer setting set:** invoke the skill it names, asking for the title and description of a new Jira ticket for a project manager and a client.
- **Empty:** invoke the `cadgentic:house-style` skill's **repo** type, for a Jira ticket.

Pass the writer the finding, the related ticket's key or that no ticket relates, the estimate range with its `TAKES THE TIME` sentence, and whether a screenshot is attached and what it shows. Those are its only sources.

The writer owns the words. This skill owns the shape, so ask for it and check what comes back:

- `Title: <title>`, a blank line, then the description.
- Another ticket named by its bare key (`ABC-123`), not as a link or in backticks. Step 5 links it.
- `[screenshot]` on a line of its own where the image belongs, when one is attached.
- `Estimate: <range> hours` as the last line above the rule (`hour` when the high end is 1), followed by the `TAKES THE TIME` sentence when there is one.
- A `---` line, then `Developer notes:` and the technical detail, with the fix after a `To fix it:` line.

## 5. Build the body

The assignee is tagged at the top, and a mention needs HTML, so the description goes to Jira as HTML (`contentFormat: "html"`):

1. `<p><span data-type="mention" data-user-id="<account ID>">@<Display Name></span></p>`, left out when the ticket is for the developer
2. The writer's description: each paragraph a `<p>`, lists as `<ul>` or `<ol>`, links as `<a href="...">`, backticks as `<code>`, and the `---` line as `<hr>`. Escape `&`, `<`, and `>` in the text. A link holds the URL alone: punctuation that follows a URL in the text, like a sentence's period or a parenthesis opened before the URL, goes after `</a>`, never in the `href` or the link text. Before the body goes to Jira, check every `href`: one that ends in `.`, `,`, `:`, `;`, `!`, or `?` took that punctuation from the sentence, so move it after `</a>`.
3. Each ticket key the description names, written `<a href="https://<site>/browse/<KEY>" data-card-appearance="inline"></a>`. Jira shows it as a smart link with the key and the ticket's title, so the anchor stays empty and the key isn't repeated beside it. A match of `[A-Z][A-Z0-9]+-[0-9]+` outside `<code>` and outside a link is a key when it's the related ticket, a ticket step 2's search returned, or one `getJiraIssue` finds with `fields: ["summary"]`, with one call per other match, in parallel. Any other match, like UTF-8 or SHA-256, stays as text.
4. `Estimate: <range> hours` (without the sentence after it), `Developer notes:`, and `To fix it:` in `<strong>`.
5. Leave out the `[screenshot]` line for now, and note where it was.
6. The trailer, last: the attribution line Claude Code's instructions give for pull requests in this session, or `🤖 Generated with <a href="https://claude.com/claude-code">Claude Code</a>` if there isn't one. When the writer setting isn't empty and the voice label setting ("${user_config.voice_label}") isn't either, add a space and the label.

## 6. File it

**Create the ticket** with `createJiraIssue`:

- `projectKey`: the related ticket's project, or the project from step 1 when none relates
- `issueType`: `Bug` for a bug, `Improvement` for an enhancement, and `Task` when the project doesn't have that type
- `summary`: the title
- `description`: the body from step 5, with `contentFormat: "html"`
- `assignee`: the account ID of whoever gets it
- `labels`: `["found-by-claude"]`

If it's rejected with a `repairHint`, nothing was created: fix what it names and try again. If the outcome is unknown, like a timeout, search for the ticket before trying again, and never create a second copy. If it still fails, stop and report the error.

## 7. Link it and add the screenshot

Send these together: when there's a related ticket, `createJiraIssueLink` to it with link type `Relates`, and when there's a screenshot, the first phase of `uploadAttachmentToJiraIssue` and `getContentFormatGuide` for `editJiraIssue`. With neither, skip this step.

Then run the command the upload returns, which gives a file ID and its collection. Rewrite the description with `editJiraIssue` and `contentFormat: "html"`, with the image where `[screenshot]` was, written the way the guide shows inline media. If that edit fails, attach the file with the upload's second phase instead.

If the link or the screenshot fails, the ticket stands. Say what failed.

## 8. Report

Return the ticket's link (`https://<site>/browse/<KEY>`), who it went to, the estimate, and anything that failed or was skipped.

## 9. An open duplicate

Add the finding to that ticket as a comment, without a review pause:

1. Ask the writer the way step 4 does, but for a comment adding the finding to a Jira ticket that already covers it. Its sources are the finding, the related ticket's key or that no ticket relates, and the existing ticket's summary and description. Skip the estimate and the screenshot. What comes back is the comment alone, with no title, estimate line, or `[screenshot]`.
2. Build the body the way step 5 does, without the mention.
3. Post it with `addOrEditJiraIssueComment` and `contentFormat: "html"`. If the outcome is unknown, like a timeout, don't post it again. Say so.
4. Return the comment's link (`https://<site>/browse/<KEY>?focusedCommentId=<commentId>`).

## 10. A declined duplicate

Return the existing ticket's link and say it was declined before. Don't comment on it or reopen it.
