# A GitHub issue

## Find it

- `123` or `#123`: an issue in the current repo.
- `owner/repo#123`, or a URL like `https://github.com/owner/repo/issues/123`: an issue in that repo.

The current repo is `gh repo view --json nameWithOwner -q .nameWithOwner`. If `origin` isn't on GitHub, say so and stop.

If the issue is in another repo, ask the user where their clone of it is, and run everything from that clone so `gh` and git see the right repo and account.

## Fetch it

```bash
gh issue view <number> --json number,title,body,state,stateReason,labels,author,assignees,comments,url,closedByPullRequestsReferences
```

Before planning, check three things:

- **It's closed.** Say so, with its `stateReason`, and ask whether to go ahead anyway (a bug that came back, say).
- **It's assigned to someone other than the user.** Say who. It may be theirs to fix.
- **A pull request is linked to it** (`closedByPullRequestsReferences`). The list carries no state, so check each one with `gh pr view <number> --json state`. An open one means the work has started: it's a follow-up run. One that was closed without merging is an earlier attempt, so read it for what didn't work.

If the issue embeds screenshots, download them to the session's scratchpad (or a new folder under `$TMPDIR` when it has none) and read them.

## How it ships

Going by the project:

- **Work project** (the work email domain setting is set and `git config user.email` ends with `@` and that domain): a branch off the base branch, named `feature/<short-description>`. The `cadgentic:commit` skill pushes it and opens the pull request.
- **Personal project whose pull requests get merged** (`gh pr list --state merged --limit 1` returns one): a branch off the base branch, named like the repo's recent branches (`git branch -r`), and a pull request.
- **Personal project with no merged pull requests:** commits on the default branch, not pushed.

## Commits and the pull request

Tell `cadgentic:commit` the work resolves GitHub issue #<number>. On a work project, the issue takes a ticket's place: the commits and the pull request get no ticket prefix, and neither `cadgentic:commit` nor `cadgentic:pull-request` stops to ask whether a ticket should exist.

Pass `cadgentic:pull-request` `Closes #<number>`, which goes on its own line at the end of the Summary so merging the pull request closes the issue. When the work is commits on the default branch, `Closes #<number>` goes on its own line at the end of the last commit's body instead.

## Follow-up reading

Get both branch names from `gh pr view <number> --json baseRefName,headRefName`, then read:

- The branch's commits since it split from its base: `git fetch origin`, then `git log origin/<base>..origin/<branch>`.
- The pull request and its comments: `gh pr view <number> --comments`.
- Its review comments: `gh api repos/<owner>/<repo>/pulls/<number>/comments`.
- Any issue comments newer than the pull request.
