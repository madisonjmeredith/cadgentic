# Handoff

The comment that hands a ticket's work back once it's on a review environment and QA has passed: where to check it, what changed, and any step going live still needs.

## 1. Gather what was done

**From `cadgentic:resolve`,** which passes:

- qa's report: the verdict, the environment and the URL it checked, what it couldn't check, and its screenshots, saved or not
- the branch, the base branch, and the pull request's URL
- the deployment notes: steps going live needs that the deploy couldn't do

**By hand,** find the same things:

- **The QA result** from a `cadgentic:qa` run earlier in this session. Without one, use the newest comment on the branch's pull request that starts `## QA on <environment>`, followed by the verdict and the URL:
  - **GitHub:** `gh pr view <branch> --json number,url,baseRefName,comments`.
  - **Bitbucket:** load `listBitbucketRepoPullRequests` and `listBitbucketRepoPullRequestComments` from the Bitbucket MCP server in `SKILL.md`'s settings. Then call `listBitbucketRepoPullRequests` with `state: "OPEN"` and `q: source.branch.name = "<branch>"`, and `listBitbucketRepoPullRequestComments` on what it finds. `workspaceId` and `repoId` come from the origin URL: `git@bitbucket.org:acme/storefront.git` gives `acme` and `storefront`.
- **The screenshots** from that qa run's report, when it ran in this session.
- **The deployment notes** from the user's input, or from a `cadgentic:deploy-for-review` report earlier in this session. Otherwise there are none.
- **The base branch** from the pull request, or the default branch when there isn't one.

**The commits.** Run `git fetch origin`, then read this round's commits, subjects and bodies:

```bash
git log --no-merges --date=iso-strict --format='%h %ad%n%s%n%b' origin/<base>..origin/<branch>
```

When the user has handed this ticket off before, add `--since="<created time of their last handoff>"` so the comment covers only this round. Git reads Jira's timestamp format as is. The subjects say what changed. The bodies say why, and little of that belongs in the comment.

**The ticket.** The description says what was asked and what the reporter calls things. On a later round, the comments since the user's last handoff are the feedback to answer.

**This session,** when the work happened here: which pages were checked, and what a reviewer has to set up to see the change.

Keep only the screenshots whose files are still there (`ls <path>`), and number them in the order qa listed them.

## 2. Stop when there's nothing to hand off

There's no handoff when any of these is true. Say which one, and change nothing on the ticket:

- There's no QA result, or its verdict is Not ready. Name what failed.
- The branch has commits newer than the QA result, so QA didn't see them. Say to run `cadgentic:qa` again.
- There's no URL to check.
- There's nothing to report: no commits this round, nothing in the session, and nothing in the user's input. Don't turn the ticket's request into a list of things that were done.

## 3. Write it

Invoke the `cadgentic:house-style` skill's **repo** type for a Jira handoff comment. Pass it these as its only sources:

- the ticket's summary and description, and the feedback since the last handoff
- this round's commit subjects and bodies
- qa's verdict, environment, URL, and what it couldn't check
- the screenshots, numbered, with what each shows
- the deployment notes, as reported
- what the session showed, and the user's input
- whether this is the first handoff or a later round

The writer owns the words. This skill owns the shape, so ask for it and check what comes back:

- No tag line and no trailer. This skill adds both.
- Another ticket named by its bare key (`ABC-123`), not as a link or in backticks. Posting links it.
- A first line saying where the work is ready for review, naming the environment as qa did.
- What changed: a list with one line per change, or a single sentence when it's one change.
- `[screenshot N]` on a line of its own for each screenshot, each one once.
- The URL qa checked, written out in full with its query string kept, since a theme ID rides in it. Several pages go one per line, each with a short label.
- When there are deployment notes, a line reading exactly `Deployment notes:` and then a list with every step the deploy reported, each saying what to do and where. Keep that label word for word. `cadgentic:go-live` looks for it in the user's own comments on the ticket and carries out the steps under it before or after it deploys. Add no step that wasn't reported, and drop none that was.

## 4. Present the draft

Show the comment as it will read, then the notes that aren't part of it:

```
Handoff for <KEY>, tagging <name>:

<the comment>

Based on: <N commits on <branch>> / this session / the ticket
QA: <verdict> on <environment>, <URL>
Screenshot <N>: <path>, <what it shows>
Check: <what qa couldn't check, and anything else unverified>
On your go-ahead: post the comment, assign to <name> (now <current assignee>), move <current status> → <testing status>
```

Each note is one line, with a `Screenshot` line for each one in the comment, so the user can open it. A screenshot qa couldn't save goes on `Check:` as one to add by hand once the comment is posted, with what it would show and where. Leave out `Check:` when there's nothing on it. When no one is tagged, the first line is `Handoff for <KEY>, no tag (you're the reporter):` and the last line drops the assignment. When the ticket is already in the testing status, or the setting is empty, the last line drops the move. That's the usual case after `cadgentic:resolve`, which moves it before QA.

Then wait. Don't post the comment or change the ticket without the user's go-ahead. When they ask for changes, make them and show the draft again.

## 5. On the go-ahead

1. **Post the comment** the way `SKILL.md` says. If it fails, stop there and leave the ticket alone.
2. **Assign it to the person tagged** with `editJiraIssue` and `assignee: {"id": "<account ID>"}`. Skip it when they're already the assignee, or when no one is tagged.
3. **Move it to the testing status** with `transitionJiraIssue` and `targetStatus: {"name": "<testing status>"}`, which takes the transition that lands on exactly that status and never one with a similar name. Skip it when the ticket is already there or the setting is empty. If no transition leads there, leave the status alone and say so.

If step 2 or 3 fails, still do the other, and say which one failed.

Finish with the comment's link, the ticket's assignee, and its status, and any screenshot that didn't make it into the comment, for the user to add by hand.
