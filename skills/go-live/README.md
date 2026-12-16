# go-live

`go-live` deploys an approved Jira ticket's branch to production. It merges the branch into `main` and pushes, which is the deploy, then checks the live site with [qa](../qa/README.md). Once that passes, it tags the approver in a one-line comment that the work is live, assigns the ticket back to them, and moves it to the deployed status.

```text
/cadgentic:go-live ABC-123
/cadgentic:go-live ABC-123 dry run
/cadgentic:go-live
```

Claude never runs it on its own, only when you type it. `dry run` reads everything and changes nothing. With no key it works through the approved tickets that are or were assigned to you, oldest first.

## When it holds

A ticket is approved when it's in the approved status or when the latest comment from someone else approves the deploy. `go-live` holds instead of deploying unless all of these are true:

- The approval came from one of the Jira approvers.
- The ticket is assigned to you, or the approving comment tags you.
- It approves deploying this ticket's work, not starting it or something else.
- No comment since your last handoff names a time, adds a step, asks a question or for a change, points somewhere other than production, or takes the approval back.
- The status and the comments agree.
- Nothing was pushed to the branch after the approval.

A comment can approve the deploy, but it never changes what gets deployed, where it goes, or which checks run. A hold quotes the approval and says what would clear it. Your go-ahead clears the hold but not the checks on the repo. A clean read deploys on its own unless you turn on Confirm go-live.

## What it deploys

It covers two kinds of project and stops on anything else:

- A Shopify theme repo whose `main` deploys the live theme, as theme-sync's `target main` reports it. The merge goes through [theme-sync](../theme-sync/README.md), so changes made in the live theme's editor come into `main` before the branch does.
- Any other repo whose `.github/workflows/deploy.yml` deploys on a push to `main`. `go-live` checks the live site at the production URL in a "Going live" section of the project's CLAUDE.md, in the repo or the folder above it:

  ```markdown
  ## Going live

  A push to `main` deploys production at https://example.test.
  ```

Before it touches anything, the pull request has to be open into `main` with no conflicts and no failing checks. On a Shopify repo, theme-sync's dry run of the merge has to pass. On the other kind, the last Deploy run on `main` has to have succeeded at `origin/main` with nothing local left unpushed.

If the Deploy run after the push fails, `go-live` stops with its log. It doesn't push a fix or a revert. The rollback is yours to call.

## Deployment notes

Some work needs a step the branch can't carry before it's live, like a setting in an admin or a reindex. `go-live` looks for those under a bold `Deployment notes:` label in your own comments on the ticket. [handoff](../handoff/README.md) writes them there, and a handoff skill of your own should too, since `resolve` hands it whatever the deploy said going live still needs. Only your comments count, and a step anyone else adds is a hold.

A ticket with deployment notes never deploys on a clean read alone. `go-live` lists each step with whether it runs before or after the push and who does it, then waits for your go-ahead. Claude takes a step only when the note says exactly what to do and it already has the access. Everything else is yours.

## Settings

- Jira approvers (`jira_approvers`): the people whose approval sends a ticket live. The team's are built in. `go-live` won't run while it's empty.
- Approved status (`jira_approved_status`), `Approved` by default, and Deployed status (`jira_deployed_status`), `Deployed` by default.
- Confirm go-live (`go_live_confirm`), off by default: waits for your go-ahead even when the approval and its checks are clean.
- Go-live lines (`go_live_lines`), empty by default: a file of one-line comments, one per line, to pick the "it's live" comment from instead of Cadgentic's own.
- Project folders (`project_folders`), empty by default: comma-separated folders, like `~/Projects`, to look in for a ticket's branch when it isn't in the current repo.
