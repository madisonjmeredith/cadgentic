# commit

`commit` makes one commit. Ask Claude to commit, or run it yourself:

```text
/cadgentic:commit
/cadgentic:commit mine
```

Every commit gets its own run of the skill. It runs a simplify pass when the diff warrants one and a comment pass with [prune-comments](../prune-comments/README.md) when the diff adds comments. Then it writes the message in the house style and adds the Claude co-author trailer. Add `mine` for work that's yours alone, which leaves the trailer off.

The [hook](../../hooks/README.md) blocks a `git commit` that didn't come through this skill, including a second commit on one run of it. Each commit needs its own run because the simplify pass is a judgment about one diff.

## On work projects

- The subject starts with the ticket key from the branch name, like `[ABC-123]`.
- On a protected branch, Claude makes a branch first.
- Once the work passes its checks (tests, linting, and type checks), Claude pushes and opens the pull request with [pull-request](../pull-request/README.md) without stopping to ask. If `origin` isn't on GitHub or Bitbucket, it pushes and stops there.
- When the branch's pull request is already open, a change to nothing but Markdown and `.claude/` files goes straight to it without a docs pass.

## Settings

- Voice skill (`voice_skill`), empty by default: a skill of your own that writes the message in your voice instead of the house style.
