# The hook

The hook runs before every Bash command and every Bitbucket pull request tool. It keeps Claude from going around Cadgentic's skills and from putting work straight onto a protected branch. It blocks:

- a `git commit` that doesn't come through `/cadgentic:commit`, including a second commit on one run of it
- a `gh issue create` that doesn't come through `/cadgentic:issue`
- on work projects, a `gh pr create` that doesn't come through `/cadgentic:pull-request`
- on work projects, a commit, merge, pull from another branch, cherry-pick, revert, or `am` on a protected branch, and a push that puts another branch onto one, force pushes one, or deletes one
- a Bitbucket pull request created without `/cadgentic:pull-request` in the session
- a pull request merge or approval: any Bitbucket one, and on work projects a `gh pr merge` or `gh pr review --approve`
- on a Shopify theme repo, a `git merge` or `git pull` into a branch the deploy workflow deploys from, and any `gh pr merge`

Merging or pushing a protected branch's own local copy passes. So do the merges and pushes `/cadgentic:go-live`, `/cadgentic:preview`, and `/cadgentic:resolve` make on purpose, since those are deploys. `git commit --amend`, `--fixup`, and `--squash` pass too.

When it blocks something, Claude gets the reason and the skill to use instead. A commit skill of your own named `commit` counts as long as its `git commit` carries the `CLAUDE_SKILL=commit` prefix.

## Settings

- Work email domain (`work_email_domain`), `cadence-labs.com` by default: a repo is a work project when its git `user.email` is at this domain.
- Protected branches (`protected_branches`), `master,main,staging,dev` by default.
- Enforce the skills (`enforce_skills`), on by default: turns the hook off when you set it to off.
