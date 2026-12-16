# ticket

`ticket` files a Jira ticket for a bug or enhancement found outside the current work on a work project. [side-issue](../side-issue/README.md) runs it when Claude finds one, and you can run it yourself:

```text
/cadgentic:ticket the cart drawer doesn't close on mobile
/cadgentic:ticket the cart drawer doesn't close on mobile ABC-123
```

The ticket is written for a project manager and a client to sign off on, with plain language above a horizontal rule and developer notes below it. A Sonnet agent sizes it in Claude hours (the time you'd log with Claude Code doing the build) and errs low. A screenshot goes in when the problem shows on a public page.

## Where it goes

The ticket is assigned to the Jira assignee and tags them, unless only developers would ever notice the problem. Then it's assigned to you, untagged. It carries the `found-by-claude` label and links back to the ticket in the branch name.

With no ticket in the branch name, it asks which ticket the work relates to. A finding no ticket relates to goes in the project your recent commit prefixes name, without a link. If an open ticket already covers the finding, it comments there instead, and it doesn't refile a finding that was declined.

Jira doesn't email you about tickets your own account creates. A Jira admin can add an automation rule that emails the reporter when a ticket labeled `found-by-claude` is created.

## Settings

- Jira assignee (`jira_assignee`): who reviews findings. The team's is built in. Empty sends findings to GitHub as issues instead.
- Jira voice skill (`jira_voice_skill`), empty by default: a skill of your own that writes the title and description in your voice.
- Voice label (`voice_label`), empty by default: ends the Claude Code line on a ticket your voice skill wrote.
