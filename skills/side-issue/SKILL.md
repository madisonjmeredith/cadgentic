---
name: side-issue
description: Hand a bug or enhancement found mid-task, outside the current work, to a fresh background subagent that decides whether it deserves a GitHub issue (or, on a work project set up for Jira, a Jira ticket) and files it with Cadgentic's issue or ticket skill if so. Use it without being asked as soon as you find one. A fix close enough to share the branch gets its own commit there instead.
user-invocable: false
---

# Side issue

Mid-task, every "this could be better" feels worth tracking, and the session that noticed it is the worst judge of that. This skill gives the finding to a subagent that sees only the evidence and the code, the way the repo's maintainer would, and files it only if it clears the bar: with the `cadgentic:ticket` skill on a work project set up for Jira, and with the `cadgentic:issue` skill everywhere else. It runs in the background, so the current work doesn't stop.

## 1. Decide whether it goes here

- **Close enough to share the branch** (same files or feature, a small fix): fix it there in its own commit. Don't use this skill.
- **A security vulnerability:** tell the user directly. Never hand it off or file it.
- **Belongs in someone else's repo** (an upstream library, a vendor package): name the repo to the user and ask before handing it off. Their yes makes it the confirmed target, and it goes to GitHub like any other.
- **A work project set up for Jira:** the work email domain setting ("${user_config.work_email_domain}") is set, `git config user.email` ends with `@` and that domain, and the Jira assignee setting ("${user_config.jira_assignee}") is set. The target is a Jira ticket, wherever `origin` is hosted. The agent runs in the background and can't ask, so find the related ticket's key now, the way step 1 of the `cadgentic:ticket` skill does, asking the user if it says to. When no ticket relates, the target is the project that step settles on, and the finding still goes to the agent.
- **Origin isn't on GitHub** (`git remote get-url origin` doesn't contain `github.com`) and it isn't a Jira ticket: tell the user about it in a line or two now, rather than saving it for the end of the session, and stop.
- **Plainly fails the bar in step 3** (style, naming, formatting): drop it rather than spend an agent on it.

Otherwise the target is the GitHub repo the code lives in.

Get the git facts these need in one Bash call: `git config user.email`, `git remote get-url origin`, `git branch --show-current`, and `git rev-parse --show-toplevel`.

## 2. Write down the evidence

The brief carries facts, not a case for filing. Collect:

- The repo root as an absolute path, and the target: `owner/name` for GitHub, or for Jira the related ticket's key, or the project key when no ticket relates. The agent runs every command from that root, so the right account and repo are picked up.
- Bug or enhancement.
- Each location involved, as `path:line`.
- What you saw: commands run and their output, steps actually taken, and expected versus actual for a bug. Say which parts you ran and which you only read in the code.
- Anything the user said about it, in their words.

Leave out why it matters, how bad it is, and why it should be filed. Mention the current task only where reproducing the finding needs it.

## 3. Launch the subagent

Launch one `general-purpose` agent with the Agent tool and `run_in_background: true`. Never a fork: it must not inherit this conversation. Fill in the prompt below and add nothing else. Tell the user in one line what you handed off, then go back to the current work.

```
You are deciding whether a finding in the git repo at <repo root> deserves <the target: a GitHub issue on owner/name, a Jira ticket related to the ticket key, or a Jira ticket in the project key with no related ticket>, and filing it if it does. A session working on something else noticed it. You have no context beyond this brief, and that's deliberate: judge the finding the way the repo's maintainer would, from the code.

Kind: <bug | enhancement>
Where:
<path:line, one per line>
Evidence:
<what was run and seen, steps taken, expected vs. actual, and what was only read in the code>
The user said: <their words, or "nothing">

Check the finding yourself first. Read the code at each location, with enough around it to understand it, and the repo's README and any CLAUDE.md for what the project is for. Reproduce it if that's cheap and safe, but never run anything that writes to a remote, a database, or a deployed site.

Then apply the bar. File only if it holds:

- Bug: the wrong behavior is confirmed, by reproducing it or by following the code path end to end, and a user or developer could actually hit it. A theoretical edge case the code can't reach doesn't count, and neither does a bug in code nothing calls.
- Enhancement: you can name the concrete cost of leaving it as is: something users see, time a developer will keep losing, or a break waiting to happen (a hardcoded value that goes wrong when something it depends on changes). "Cleaner," a nicer API, refactoring for its own sake, style, naming, and speculative features don't count.

When unsure, don't file. Most findings, and nearly all enhancements, shouldn't become issues, so NOT FILED is the expected answer, not a failed pass. If the finding turns out to be a security vulnerability, don't file it.

If it clears the bar, invoke the <`cadgentic:issue` | `cadgentic:ticket`> skill with the Skill tool and follow it, running every command from <repo root>. The target <owner/name | related ticket key | project key> is confirmed, so don't stop to ask about it. Its only sources are this brief and what you verified yourself: include only steps that were actually run, and say which parts come from reading the code.

Then reply with exactly one line:

FILED <issue or ticket url> <its title>
COMMENTED <comment url> <the title of the issue or ticket the comment is on>
DUPLICATE <declined ticket url>
NOT FILED: <the reason, in one sentence>
SECURITY: <what it is, in one sentence>
```

## 4. Pass on the result

When it reports back, tell the user in one line:

- **FILED or COMMENTED:** the URL, and the pull request it went on in step 5, or that it's waiting for one.
- **DUPLICATE:** the URL, and that the same finding was declined before.
- **NOT FILED:** the reason, so they can say "file it anyway." Don't refile it or argue with the call yourself. If they say to file it, run the `cadgentic:issue` skill, or `cadgentic:ticket` for a Jira target, directly with the same evidence, then go on to step 5 with what it files.
- **SECURITY:** what it is, and that it belongs in the project's private reporting channel (see its `SECURITY.md`), not a public issue.

## 5. Note it on the pull request

A finding that was filed or commented also goes on the pull request for the branch it was found on (the branch from step 1), so the reviewer knows it was split off and where it went. Nothing else does: not a declined duplicate, a finding that wasn't filed, or a security issue.

Find that branch's open pull request from the repo root:

- **GitHub** (`origin` contains `github.com`): `gh pr list --head <branch> --state open --json number -q '.[0].number'`, which prints nothing when there isn't one.
- **Bitbucket** (`origin` contains `bitbucket.org`): load the Bitbucket MCP server's tools in one `ToolSearch` call, `select:mcp__${user_config.bitbucket_mcp_server}__listBitbucketRepoPullRequests,mcp__${user_config.bitbucket_mcp_server}__addBitbucketRepoPullRequestComment`. Call `listBitbucketRepoPullRequests` with `state: "OPEN"` and `q: source.branch.name = "<branch>"`, taking `workspaceId` and `repoId` from the origin URL (`git@bitbucket.org:acme/storefront.git` gives `acme` and `storefront`).
- **Any other host:** skip this step.

Post the comment with `gh pr comment <number> --body` through a heredoc, or with `addBitbucketRepoPullRequestComment` (`prId` and `content`):

```
Found while working on this branch and filed separately: [<title>](<url>)

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

For a COMMENTED result, the first line is `Found while working on this branch and added to [<title>](<url>), which already covered it.` Use the attribution line Claude Code's instructions give for pull requests in this session in place of the one shown, when there is one. If posting fails, the issue or ticket stands: tell the user what failed.

When several are posted at once, they go in one comment:

```
Found while working on this branch:

- Filed separately: [<title>](<url>)
- Added to [<title>](<url>), which already covered it

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

**No open pull request yet:** hold on to it. The `cadgentic:pull-request` skill posts what's waiting once the branch has one. If the branch never gets a pull request in this session, as when the work is committed straight to the default branch, there's nothing to post.
