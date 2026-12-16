# resolve

`resolve` takes a Jira ticket or a GitHub issue from a plan to an open pull request, and on projects set up for it, through review to a handoff.

```text
/resolve ABC-123
/resolve 123
```

A Jira key reads the ticket with its comments and attachments. A number, `#123`, `owner/repo#123`, or a URL reads a GitHub issue. A [hook](../../hooks/README.md#the-session-title) names the session after it: `ABC-123` or `#123`.

## Planning and building

It sums the issue up (the goal, the acceptance criteria, and anything still open) and plans the work in plan mode. A Jira ticket moves to the in-progress status when planning starts. Nothing in the repo changes until you approve the plan.

Then it builds the work, commits it with [commit](../commit/README.md), and opens a pull request with [pull-request](../pull-request/README.md). Merging the pull request closes a GitHub issue. On a Shopify theme repo, it runs [theme-sync](../theme-sync/README.md) on the base branch before it cuts the work's branch.

## Deploying for review

After the pull request, `resolve` deploys the work where a reviewer can see it. The deploy comes from the first of these the project has:

1. A "Deploying for review" section in the project's CLAUDE.md, in the repo or the folder above it. `resolve` runs its steps in order. When a step deploys over SSH, it runs that command and nothing else on the server.
2. Cadgentic's own [preview](../preview/README.md), which covers Shopify themes, Magento Cloud, and repos with a staging deploy workflow.
3. Neither. `resolve` stops at the pull request.

Once the deploy lands, a Jira ticket moves to the testing status and [qa](../qa/README.md) checks the work. A failure gets fixed, deployed again, and checked again, up to two rounds. Work that still fails stops there.

When it passes, `resolve` hands off. A Jira ticket gets [handoff](../handoff/README.md), which drafts the comment for the reporter and waits for your go-ahead. A GitHub issue gets no handoff unless you set a handoff skill, since qa's result is already on the pull request.

## Questions instead of changes

When a Jira ticket asks a question instead of asking for a change, `resolve` researches it and drafts an answer with [handoff](../handoff/README.md). The draft waits for you to read it before anything is posted. A GitHub issue gets the same with a handoff skill set. Without one, `resolve` asks how you want to proceed.

## Settings

- Handoff skill (`handoff_skill`), empty by default: a skill of your own to draft the handoff or answer in place of Cadgentic's.
- In-progress status (`jira_in_progress_status`), `In Progress` by default: where a ticket moves when planning starts. Empty leaves the status alone.
- Testing status (`jira_testing_status`), `Testing` by default: where a ticket moves just before QA. Empty leaves the status alone.
