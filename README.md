# Cadgentic

Cadgentic is a Claude Code plugin of git workflow skills. It writes commits, pull requests, and issues to one house style, keeps a repo's docs in step with each change, and optimizes SVGs and images before they go anywhere. A hook keeps Claude from going around the skills.

## Requirements

- Claude Code
- git, and the GitHub CLI (`gh`) signed in, for pull requests and issues on GitHub
- Python 3, for the hook
- Perl, for the comment and docs scripts
- Node 20.9 or later with npm, for the SVG and image skills
- An Atlassian MCP server with the Bitbucket tools, only for pull requests on Bitbucket
- An Atlassian MCP server connected to `https://mcp.atlassian.com/v2/mcp`, only for Jira tickets on work projects

## Install

In a Claude Code session:

```
/plugin marketplace add madisonjmeredith/cadgentic
/plugin install cadgentic@cadgentic
```

The install command opens the plugin's details in `/plugin` so you can pick a scope first, then asks for the settings under [Configuration](#configuration). From a shell, `claude plugin install cadgentic@cadgentic` installs without asking.

## Usage

Every skill is namespaced, so `/cadgentic:commit` sits beside any `/commit` you already have instead of replacing it.

These you run, or ask Claude for:

- `/cadgentic:commit` makes one commit. It runs a simplify pass when the diff warrants one and a comment-pruning pass every time, then writes the message. Add `mine` for work that's yours alone, which leaves off the co-author trailer.
- `/cadgentic:pull-request` opens a pull request on GitHub or Bitbucket after a docs pass over the commits going out. It never merges.
- `/cadgentic:issue` files a GitHub issue after checking for duplicates, following the repo's template.
- `/cadgentic:ticket` files a Jira ticket for a bug or enhancement found outside the current work on a work project. It's written for a project manager and a client to sign off on, with plain language above a horizontal rule and developer notes below it. A Sonnet agent sizes it in Claude hours (the time you'd log with Claude Code doing the build) and errs low. A screenshot goes in when the problem shows on a public page. The ticket is assigned to the Jira assignee and tags them, unless only developers would ever notice the problem. Then it's assigned to you, untagged. It carries the Jira label and links back to the ticket in the branch name. If an open ticket already covers the finding, it comments there instead, and it doesn't refile a finding that was declined.
- `/cadgentic:resolve 123` plans a fix for a GitHub issue in plan mode. Once you approve the plan, it builds the fix and opens a pull request that closes the issue.
- `/cadgentic:update-docs` checks a repo's CLAUDE.md, README, and other docs against the current change. `/cadgentic:update-docs audit` checks every claim in them against the code instead.
- `/cadgentic:prune-comments` runs the comment pass on its own, for work that won't go through the commit skill.
- `/cadgentic:optimize-svg` and `/cadgentic:optimize-image` optimize the SVGs or images in the working tree. Pass a base ref to cover a whole branch.

These Claude reaches for on its own:

- `side-issue` hands a bug or enhancement found mid-task to a background agent that decides whether it deserves an issue and files it if so. On a work project with a Jira assignee set, that's a Jira ticket through `/cadgentic:ticket` instead of a GitHub issue. Whatever it files gets a comment on the branch's pull request, posted once the pull request is open.
- `optimize-svg` and `optimize-image` run whenever an SVG or image Claude is handling goes into a repo, a CMS, or your hands.
- `house-style` writes the words for the commit, pull request, issue, and docs skills.

## Configuration

Change these with `/plugin configure cadgentic@cadgentic`, or with Configure options on the plugin in the Installed tab of `/plugin`.

| Setting | Default | What it does |
|---|---|---|
| Voice skill (`voice_skill`) | empty | A skill that writes commit messages, pull requests, and issues in your own voice. Empty uses Cadgentic's house style. |
| Voice label (`voice_label`) | empty | Ends the Claude Code line on pull requests, issues, and Jira tickets your voice skills wrote, as in "in Sam's voice." |
| Work email domain (`work_email_domain`) | empty | Makes a repo a work project when its git `user.email` is at this domain. Empty treats every repo as personal. |
| Ticket pattern (`ticket_pattern`) | empty | A regular expression for ticket keys in work branch names, such as `[A-Z][A-Z0-9]+-[0-9]+`. A match prefixes commit subjects and pull request titles as `[KEY]`. |
| Pull request reviewer (`pr_reviewer`) | empty | The GitHub user or team to request on a work pull request into a protected branch. |
| Protected branches (`protected_branches`) | `main,master` | Branches work projects never commit to directly. |
| Bitbucket MCP server (`bitbucket_mcp_server`) | `bitbucket` | The MCP server that has the Bitbucket tools. |
| Jira MCP server (`jira_mcp_server`) | empty | The MCP server for Jira, connected to Atlassian's v2 endpoint. Empty uses the Bitbucket MCP server. |
| Jira site (`jira_site`) | empty | Your Jira site, such as `example.atlassian.net`. Empty uses the only site your account can reach. |
| Jira assignee (`jira_assignee`) | empty | The account ID or email of whoever reviews tickets for findings on work projects, such as a project manager. Each ticket is assigned to them and tags them, apart from findings that only affect developers, which go to you. Empty sends work-project findings to GitHub like any other. |
| Jira label (`jira_label`) | `found-by-claude` | The label on every ticket filed for a finding. |
| Jira voice skill (`jira_voice_skill`) | empty | A skill that writes a Jira ticket's title and description in your own voice. Empty uses Cadgentic's house style. |
| Enforce the skills (`enforce_skills`) | on | Turns the hook on or off. |

A work project also pushes and opens a pull request once a commit's work is validated, without stopping to ask.

## Getting an email for each ticket

Cadgentic creates Jira tickets as your own Atlassian account. Jira doesn't email you about your own actions, including a ticket that mentions you. A Jira automation rule can send the email instead because automation does the sending and not your account:

1. Use the "Work item created" trigger.
2. Add a JQL condition: `labels = found-by-claude`, with your own label if you changed it.
3. Add a "Send email" action to the reporter, with `{{issue.key}} {{issue.summary}}` as the subject and `{{issue.url}}` in the body.

A rule that covers every project needs a Jira admin. A project admin can add one to a single project.

## The hook

The hook runs before every Bash command and every Bitbucket pull request tool. It blocks:

- a `git commit` that doesn't come through `/cadgentic:commit`, including a second commit on one run of it
- a `gh issue create` that doesn't come through `/cadgentic:issue`
- on work projects, a `gh pr create` that doesn't come through `/cadgentic:pull-request`, and any commit to a protected branch
- a Bitbucket pull request created without `/cadgentic:pull-request` in the session, and any Bitbucket merge or approval

Claude gets the reason and the skill to use instead. `git commit --amend`, `--fixup`, and `--squash` pass. A commit skill of your own named `commit` counts too, as long as its `git commit` carries the `CLAUDE_SKILL=commit` prefix. To turn the hook off, set Enforce the skills to off.

## How it works

Two decisions shape most of it:

1. Three passes run in a fresh agent that sees the code and a short brief but never the conversation: pruning comments, checking docs against a change, and deciding whether a side issue is worth filing. The session that wrote a comment or noticed a bug is the worst judge of it, since every reason it found still feels essential.
2. Each commit needs its own run of the commit skill. The hook checks that `/cadgentic:commit` ran after HEAD was made, so a second commit needs a second run. The simplify pass is a judgment about one diff, and reusing an earlier run would carry over an earlier diff's verdict.
