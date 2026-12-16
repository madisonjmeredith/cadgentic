# theme-sync

A push to a Shopify theme repo's deploy branch writes the repo over the theme. Anything changed in the theme editor since the last deploy is lost unless it was pulled into git first. `theme-sync` does the pulling.

```text
/cadgentic:theme-sync main
/cadgentic:theme-sync main --merge feature/ABC-123
/cadgentic:theme-sync main --dry-run
```

It checks out the branch, brings it up to date with origin, runs `shopify theme pull` against the theme that branch deploys to, and commits what came down as `Add latest changes from the <label> theme`. With `--merge <branch>` it then merges that branch on top as a merge commit. `--dry-run` runs the checks and changes nothing.

It never pushes. A sync-only run marks its commit `[skip ci]` unless unpushed commits under it are unmarked, so pushing it starts no Deploy run. A `--merge` run marks nothing, so pushing it deploys.

It's the only way to merge into a deploy branch on a theme repo, since the [hook](../../hooks/README.md) blocks `git merge`, `git pull`, and `gh pr merge` there. [resolve](../resolve/README.md), [preview](../preview/README.md), and [go-live](../go-live/README.md) all run it.

## When it refuses

- The working tree has uncommitted changes.
- A Deploy run on the branch hasn't finished.
- A Deploy run failed after the last successful one, and the branch has theme commits that haven't deployed.
- The pull changes files outside the theme folders.
- The pull brings down a theme file that `.gitignore` matches, since the next deploy would delete it from the theme.

Undeployed commits that skipped their Deploy run keep the branch's version of their files through the pull. If the theme changed one of those files too, it refuses instead of dropping either change.

## Read-only forms

- `target [<branch>]` prints what a push to the branch deploys to as JSON: live or a redesign environment, the store, the theme ID, whether it's published, and whether pull requests get a preview theme.
- `branches` lists the branches the deploy workflow deploys from.
- `is-deploy-branch <branch>` exits 0 when the branch is one of them.

## What it expects of a repo

It works out where a push deploys from files in the repo, mirroring the team's deploy workflow:

- `shopify.theme.toml` and `.github/workflows/deploy.yml` sit at the root. A repo without both isn't a theme repo to the skill or to the hook.
- The deploy branches are the `branches` under `on: push:` in `deploy.yml`.
- `[environments.redesign]` and `[environments.redesign-<name>]` blocks in `shopify.theme.toml` win over `[environments.default]`. Each needs a `store` and a `theme`, and `allow-live = true` marks its theme as published. With no redesign block, a push deploys to the live theme on the default environment's store.
- An `environments:` input on the deploy job narrows which redesign blocks apply. It can be a comma-separated list of names or a branch map like `${{ fromJSON('{"main":"redesign"}')[github.ref_name] }}`, and any other expression makes it refuse. If more than one block is left, it refuses and leaves the sync to you.
- Pull request previews come from the `branches` under `on: pull_request:` in `.github/workflows/preview-theme.yml`.
- Theme files live in `assets`, `blocks`, `config`, `layout`, `locales`, `sections`, `snippets`, and `templates`, and a sync commits only those folders.
