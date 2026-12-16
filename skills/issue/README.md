# issue

`issue` files a GitHub issue, a bug report or a feature request, with `gh`. It confirms the target repo, checks for duplicates, and follows the repo's issue template and labels. It files without stopping for review.

```text
/cadgentic:issue the cart drawer doesn't close on mobile
/cadgentic:issue add a CSV export to the orders grid owner/repo
```

The [hook](../../hooks/README.md) blocks a `gh issue create` that didn't come through this skill. On a work project, a finding Claude makes outside the current work becomes a Jira ticket through [ticket](../ticket/README.md) instead.

## Settings

- Voice skill (`voice_skill`), empty by default: a skill of your own that writes the issue in your voice instead of the house style.
- Voice label (`voice_label`), empty by default: ends the Claude Code line on an issue your voice skill wrote.
