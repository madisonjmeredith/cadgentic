# Cadgentic

Cadgentic is the Cadence Labs team's Claude Code plugin. It takes a Jira ticket from a plan to a pull request, deploys the work for review, checks it there, and hands it back to the reporter. It also writes commits, pull requests, and tickets in one house style, and a hook keeps Claude from going around it.

## Install

You need Claude Code 2.1.334 or later, the GitHub CLI (`gh`) signed in, and Node 20.9 or later. Shopify work also needs the Shopify CLI and `jq`. Git, Python 3, and Perl come with the Xcode command line tools.

Run these in a terminal:

```sh
claude mcp add --scope user --transport http atlassian 'https://mcp.atlassian.com/v2/mcp?tools=all'
claude mcp add --scope user chrome-devtools -- npx -y chrome-devtools-mcp@latest
claude plugin install cadgentic --marketplace madisonjmeredith/cadgentic
```

Then, in Claude Code:

1. Run `/mcp`, pick `atlassian`, and sign in. That one sign-in covers Jira and Bitbucket.
2. Run `/plugin`, open the Marketplaces tab, pick `cadgentic`, and turn on auto-update. Claude Code doesn't update plugins from outside Anthropic until you do.

The team's settings are built in, so there's nothing to fill out. To change one for yourself, run `/plugin configure cadgentic@cadgentic`. It shows every setting with a description.

## Using it

Run a skill by name or ask Claude for what it does ("commit this," "open a PR"). Most work starts with a ticket:

```text
/cadgentic:resolve ABC-123
```

`resolve` reads the ticket and its comments and plans the work in plan mode. Nothing changes until you approve the plan. Then it builds the work, commits it, and opens a pull request. On a project it knows how to deploy, it keeps going: it deploys the work for review, checks it there, and drafts the handoff to the reporter. Once the ticket is approved, `/cadgentic:go-live ABC-123` deploys it to production.

A repo is a work project when its git `user.email` is your cadence-labs.com address. Work projects get a few extra rules:

- Commit subjects and pull request titles start with the ticket key from the branch name, like `[ABC-123]`.
- After each commit, Claude pushes and opens the pull request without asking.
- `master`, `main`, `staging`, and `dev` take work only through a pull request.

## Skills

Each skill has its own page with the details. You run these, or ask Claude for them:

- [`/cadgentic:resolve`](skills/resolve/README.md) works a Jira ticket or GitHub issue from a plan to a pull request, then on to review.
- [`/cadgentic:go-live`](skills/go-live/README.md) deploys an approved Jira ticket to production. It runs only when you type it.
- [`/cadgentic:commit`](skills/commit/README.md) makes a commit, with a cleanup pass first and the message in the house style.
- [`/cadgentic:pull-request`](skills/pull-request/README.md) opens a pull request on GitHub or Bitbucket. It never merges.
- [`/cadgentic:preview`](skills/preview/README.md) deploys a branch where a reviewer can see it.
- [`/cadgentic:qa`](skills/qa/README.md) checks deployed work in a browser the way a reviewer would.
- [`/cadgentic:handoff`](skills/handoff/README.md) drafts the Jira comment that hands finished work back to the reporter, or that answers a ticket's question.
- [`/cadgentic:ticket`](skills/ticket/README.md) files a Jira ticket for a problem found outside the current work.
- [`/cadgentic:issue`](skills/issue/README.md) files a GitHub issue.
- [`/cadgentic:log-time`](skills/log-time/README.md) posts Jira worklogs from a line of shorthand each.
- [`/cadgentic:theme-sync`](skills/theme-sync/README.md) pulls a Shopify theme's editor changes into git before a merge.
- [`/cadgentic:update-docs`](skills/update-docs/README.md) checks a repo's docs against a change.
- [`/cadgentic:prune-comments`](skills/prune-comments/README.md) cuts the code comments a change adds down to the ones worth keeping.
- [`/cadgentic:optimize`](skills/optimize/README.md) optimizes SVGs and images. Claude also runs it on its own whenever it hands one off.

Claude reaches for these on its own:

- [`side-issue`](skills/side-issue/README.md) files a bug Claude notices outside the current work, if it's worth filing.
- [`house-style`](skills/house-style/README.md) writes the words for commits, pull requests, issues, tickets, and handoffs.

## The hook

A hook sends `git commit`, `gh issue create`, and `gh pr create` through their skills and keeps work off protected branches. When it blocks something, Claude gets the reason and the skill to use instead. [The hook's page](hooks/README.md) lists everything it blocks.

## Reporting a problem

If a skill does the wrong thing, or the hook blocks something it shouldn't, file an issue on this repo.
