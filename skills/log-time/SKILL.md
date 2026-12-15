---
name: log-time
description: Log Jira worklogs from shorthand, one entry per line with a ticket, a date, hours, and a description in your words, "from ticket" (your comments on it), or "from repo <path>" (your commits). Posts without asking for approval. Runs only when typed.
argument-hint: <ticket> <date> <hours> [description | from ticket | from repo <path> [branch <name>]] [lookback <back> [<ahead>]]  (one entry per line)
disable-model-invocation: true
---

# Log time

Post Jira worklogs for the user from one line of shorthand each. Tempo, where a team uses it, picks Jira worklogs up through its own sync, so no Tempo token is needed.

This skill doesn't ask before posting. It shows the resolved entries, posts them, and reports what it posted. The user typed the batch, and that's the review. The only thing that holds an entry back is a field that won't parse, and that skips the one entry, not the batch.

## Settings

- Jira MCP server: "${user_config.jira_mcp_server}" (empty means the Bitbucket MCP server setting, "${user_config.bitbucket_mcp_server}")
- Jira site: "${user_config.jira_site}"
- Project folders: "${user_config.project_folders}" (comma-separated, where bare repo names are looked up)
- Writer: "${user_config.worklog_voice_skill}"

## Entries

`$ARGUMENTS` holds one entry per line:

```text
<ticket> <date> <hours> [<description> | from ticket | from repo <path> [branch <name>]] [lookback <back> [<ahead>]]
```

Trim each line, and skip blank lines and lines starting with `#`. A line missing a required field, or with one that won't parse, is reported as `SKIPPED: <line> (<reason>)`, and the rest of the batch goes ahead.

- **Ticket:** a Jira key like `ABC-123`. Uppercase it.
- **Date:** `YYYY-MM-DD`, `today`, `yesterday`, a weekday name (`monday`), or `last <weekday>`. Resolve it to `YYYY-MM-DD` against today's date in the system timezone (`date +%F`).
- **Hours:** decimal (`0.25`, `1.5`, `4`) or `Xh`, `Xm`, `Xh Ym`. The total is `round(hours × 60)` minutes, and Jira's `timeSpent` is `Xh Ym` with zero parts left out: `15m`, `1h`, `1h 30m`, `3h 15m`.
- **Description:** one of these.
  - Free text: anything that doesn't start with `from `.
  - `from ticket` (or `from jira`, `auto`, `derive`): written from the ticket and the user's own comments on it in the window. A line with no description gets this too.
  - `from repo <path>`: written from the user's commits on the repo's current branch in the window.
  - `from repo <path> branch <name>`: the same, on that branch. `branch feature` means `feature/<KEY>`, with the entry's ticket key.

  A path starting with `/` or `~` is used as it is, with `~` expanded. A bare name is the first `<folder>/<name>` that's a git repo, trying each project folder in order. Paths and branch names can't contain spaces.
- **Lookback:** `lookback <back> [<ahead>]` at the end of the line widens the window that `from ticket` and `from repo` read, to `<date − back>` through `<date + ahead>`. Both default to 0, so the window is the entry's own day. `lookback 1` adds the day before, and `lookback 0 1` adds the day after, for work that ran past midnight. Free text ignores it.

For example:

```text
ABC-1 today 0.25 daily sync
ABC-123 today 1.5 fixed the cart bug
ABC-123 today 3h from repo example-shop branch feature
# ignored
ABC-130 yesterday 2h from ticket lookback 1
```

## 1. Parse the batch

Parse every line, resolve its date, convert its hours, and work out its window. Skipped lines go in the summary at the end.

## 2. Load the tools and fetch the tickets

The tools are named `mcp__<server>__<tool>`, with the Jira MCP server setting (or the Bitbucket one) as `<server>`. They're usually deferred, so load them in one `ToolSearch` call:

```
select:mcp__<server>__getAccessibleAtlassianResources,mcp__<server>__atlassianUserInfo,mcp__<server>__getJiraIssue,mcp__<server>__listJiraIssueComments,mcp__<server>__addOrEditJiraIssueWorklog,mcp__<server>__discover,mcp__<server>__executeRead,mcp__<server>__executeWrite
```

These are the names on Atlassian's v2 server (`https://mcp.atlassian.com/v2/mcp`). If `getJiraIssue` doesn't load, say the Jira server isn't connected, the setting names the wrong one, or it's still on the retired v1 endpoint, and stop.

Some sessions get a shorter list from the same server, where `addOrEditJiraIssueWorklog` may not be a tool of its own. If it's missing, call `discover` with a query that says what it does. Its result gives the tool's `inputs` and the `executeTool` that runs it. Every post in step 5 then goes through that execute tool, with `name: "addOrEditJiraIssueWorklog"`, the `cloudId`, and step 5's arguments as `inputs`. If `discover` or the execute tool it names didn't load, say so and stop before posting anything.

Pass the site setting as `cloudId` on every call. When it's empty, call `getAccessibleAtlassianResources` first and use the site if there's only one. With several, stop and say to set the Jira site setting.

Then send these together:

- For each ticket in the batch, once: `getJiraIssue` with `fields: ["summary"]` and `responseContentFormat: "markdown"`.
- For each ticket with a `from ticket` entry: `listJiraIssueComments` with `orderBy: "created"`, `view: "evidence"`, and `responseContentFormat: "markdown"`, paging with `startAt` until `isLast` is true.
- When the batch has a `from ticket` entry: `atlassianUserInfo`, for the user's account ID.

A ticket that can't be fetched skips its entries, with the error as the reason.

## 3. Gather the evidence

Free-text entries skip this step.

### From the ticket

Keep the comments whose author is the user's account ID and that were posted inside the entry's window, judged by the date in the system timezone. When there are none, the ticket summary is all there is. Mark the entry `(no comments in window, from the summary)` in step 5's block.

### From the repo

1. Resolve the path. If it isn't a git repo, skip the entry: `not a git repo: <path>`.
2. The author is `git -C <path> config user.email`. If that's empty, skip the entry: `no user.email in <path>`.
3. The branch is the one the line names, with `feature` expanded, or else `git -C <path> rev-parse --abbrev-ref HEAD`.
4. List the author's commits in the window, where `<start>` is the date minus `back` and `<end>` is the date plus `ahead`. Git reads these times in the system timezone.

   ```bash
   git -C <path> log <branch> --author=<email> --since="<start> 00:00" --until="<end> 23:59" --no-merges --pretty=format:"%h%x09%s"
   ```

5. Narrow them to the entry's ticket. A branch's log for a day often carries other tickets' commits, since branches are cut from a shared trunk.
   - Drop theme-sync commits, whose subject reads `Add latest changes from the <name> theme`.
   - A commit's ticket key is a `[ABC-123] ` or `ABC-123: ` prefix at the start of its subject.
   - If any commit carries the entry's key, keep only those.
   - Otherwise keep only the commits with no key. That covers a holder ticket for standing work and repos that don't prefix their commits.
   - Never describe an entry from another ticket's commits.
6. Strip the prefixes from what's left.
7. If nothing's left, skip the entry: `no commits for <KEY> by <email> on <branch> in <start>..<end>`. Never make a description up.
8. Note the source for step 5's block: `Source:      repo <path> @ <branch> (<N> commits)`, counting the commits kept.

### Keep the main work

A description is about the entry as a whole, not an inventory of the evidence. So sort the evidence before it goes to the writer.

- **Main work** is what the client would recognize as the job: the feature built, the bug fixed, an investigation and what it found, a deploy, a round of testing. Substantial work the ticket summary doesn't mention still counts, like a second bug found and fixed along the way.
- **Incidental work** came along with doing it: docs and README updates, code comments, tests for the same change, linting and formatting, renames and cleanup, config and tooling changes, dependency bumps, review fixups.

Pass the writer only the main work. Incidental work goes only when it's what the ticket asks for, like a documentation ticket, or when it's all the window holds. Stay within the evidence. The summary says what the ticket asks for, and the evidence says which part of it got done in the window.

## 4. Write the descriptions

- **Writer setting set:** invoke the skill it names, asking for the descriptions of a batch of Jira worklogs.
- **Empty:** invoke the `cadgentic:house-style` skill's **worklog** type.

Ask once for the whole batch. For each entry, pass its number, its ticket key and summary, and one of these: the user's own text, to keep in their words; the main-work evidence (commit subjects or comment text); or that the summary is all there is. Those are the writer's only sources. Tell it the reader is the client, not an engineer.

The writer owns the words, and this skill owns the shape. What comes back is one line per entry, `<number>: <description>`, a single line of plain text. An entry whose line is missing or isn't in that shape is skipped: `no description came back`.

## 5. Show the entries, then post

Show each resolved entry, with a blank line between blocks:

```
Ticket:      ABC-123 — <summary>
Date:        2026-04-23
Hours:       1.5h (1h 30m)
Description: Fixed the cart bug.
```

Add the `Source:` line under a `from repo` entry, and the no-comments note on a `from ticket` entry that has one.

Then post every entry at once with `addOrEditJiraIssueWorklog`, without waiting for approval:

- `cloudId`: the site
- `issueIdOrKey`: the ticket
- `timeSpent`: the converted hours
- `comment`: the description
- `started`: 9 am on the entry's date in the system timezone, from this (once per date):

  ```bash
  python3 -c 'import datetime as d, sys; print(d.datetime.combine(d.date.fromisoformat(sys.argv[1]), d.time(9)).astimezone().strftime("%Y-%m-%dT%H:%M:%S.000%z"))' 2026-04-23
  ```

- `contentFormat`: `"markdown"`

If a post's outcome is unknown, like a timeout, don't post it again: a second post would log the time twice. Report it as unknown.

## 6. Summary

Once every post is back, print:

```
Logged 3 entries:
  ✓ ABC-1   2026-04-23  15m      Daily sync.                    (#62710)
  ✓ ABC-123 2026-04-23  1h 30m   Fixed the cart bug.            (#62711)
  ✓ ABC-130 2026-04-22  2h       Added the store locator page.  (#62712)
```

The number in parentheses is the worklog's ID. List any entry that failed, was skipped, or has an unknown outcome after the ones that posted, each with a one-line reason. A single entry gets the same format.
