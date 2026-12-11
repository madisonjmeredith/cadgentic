---
name: theme-sync
description: Merge a branch into a Shopify theme's deploy branch, sync a deploy branch with the theme it deploys to, or read what a push to a branch deploys to. Pulls the theme, commits what came down, and optionally merges a branch on top. Never pushes. It's the only way to merge into a deploy branch on a Shopify theme repo, where the hook blocks git merge, git pull, and gh pr merge. Takes <deploy-branch> [--merge <branch>] [--dry-run], target [<branch>], branches, or is-deploy-branch <branch>.
argument-hint: <deploy-branch> [--merge <branch>] [--dry-run] | target [<branch>] | branches | is-deploy-branch <branch>
---

# Sync a Shopify theme

From inside the theme repo, run:

```bash
${CLAUDE_SKILL_DIR}/theme-sync $ARGUMENTS
```

With no arguments it only prints its usage, so ask which deploy branch rather than guessing one. A theme repo has `shopify.theme.toml` and `.github/workflows/deploy.yml`, and its deploy branches are the `on.push.branches` in `deploy.yml`.

## What each form does

- `<deploy-branch>` checks out the branch, brings it up to date with origin, pulls the theme it deploys to, and commits what came down as `Add latest changes from the <label> theme`. When nothing unpushed under that commit is unmarked, it's marked `[skip ci]`, so pushing it starts no Deploy run.
- `<deploy-branch> --merge <branch>` runs the same sync without the mark, then merges `<branch>` on top as a merge commit. Pushing it deploys.
- `--dry-run`, with either form above, runs the checks and prints what it would do without changing anything.
- `target [<branch>]` prints, as JSON, what a push to the branch (the current one by default) deploys to: `deploys`, `mode` (`live` or `redesign`), `environment`, `store`, `theme`, `published`, `preview_on_pr`, and the sync commit's `subject`. For a branch that doesn't deploy, it prints only `branch`, `deploys: false`, and `preview_on_pr`.
- `branches` prints the deploy branches, one per line.
- `is-deploy-branch <branch>` exits 0 when the branch is one of them.

## When it refuses

A calling skill's own rules for a refusal come first. Otherwise, its message says why and what to do:

- A Deploy run hasn't finished: wait for it with the `gh run watch` command in the message, then run this again.
- The merge conflicts: it aborts the merge. Merge the deploy branch into the feature branch, resolve the conflict there, then run this again.
- Anything else: stop and report the message.

Never bring a branch into a deploy branch any other way, whether by `git merge`, `git pull`, cherry-pick, rebase, reset, force push, or a merge on GitHub. Any of those can overwrite changes made in the theme editor that aren't in git.

## Its commits

Leave the sync commit exactly as the script wrote it: its subject, its body, and any `[skip ci]` mark. Don't amend, reword, squash, or add trailers to it. Don't run the commit skill or a simplify or comment pass over the pulled theme code. Before pushing, read the commit with the `git show` command the script prints.

## Pushing

It never pushes. Its last lines say whether the branch is ahead of origin and what a push would do:

- If the head is marked `[skip ci]`, the push carries only what the theme already has and starts no Deploy run.
- After `--merge`, the push deploys to the theme it names. Push only when the task calls for a deploy.

## Requirements

It needs git, gh signed in, jq, and the Shopify CLI. The pull can't take input, so if the Shopify CLI needs a login, the pull fails. Ask the user to log in to the Shopify CLI, then run this again.
