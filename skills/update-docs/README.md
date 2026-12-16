# update-docs

`update-docs` brings a repo's CLAUDE.md, README, and other docs up to date with a change. [pull-request](../pull-request/README.md) runs it before every push, so each pass covers the commits going out.

```text
/cadgentic:update-docs
/cadgentic:update-docs main
/cadgentic:update-docs audit
```

With no base on a feature branch, it checks the change since the branch left the default branch. It stops early when the change touches only docs, or when nothing in it could have made a doc wrong. Otherwise a fresh agent checks the docs against the change and fixes what it made wrong. That agent never sees the conversation, so the session passes it short notes on anything it confirmed that a later session would need, like a command that had to be worked out.

Edits to a README or another doc written for people are kept to small factual fixes. Where one needs new prose, the agent reports it instead of writing it. Each edit is folded into the commit it belongs to.

On a work project that isn't a Shopify theme, notes on how your own machine runs the project go in an untracked file (`CLAUDE.local.md`, or the CLAUDE.md above the repo for a `src/` project), never in a tracked doc.

`audit` checks every claim in the docs against the code instead of one change. It also fixes code comments the code has moved past and proposes splitting a CLAUDE.md past 200 lines into `.claude/rules/` files. It never starts a CLAUDE.md, so run `/init` first in a repo without one.

## Settings

- Voice skill (`voice_skill`), empty by default: a skill of your own that writes doc prose in your voice instead of the house style.
