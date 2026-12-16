# side-issue

Claude uses `side-issue` on its own when it notices a bug or enhancement outside the current work. You don't run it.

Mid-task, every "this could be better" feels worth tracking, and the session that noticed it is the worst judge of that. So `side-issue` hands the finding to a background agent that sees only the evidence and the code, the way the repo's maintainer would. The current work doesn't stop. The agent files the finding only if it clears the bar:

- On a work project, it becomes a Jira ticket through [ticket](../ticket/README.md).
- Everywhere else, it becomes a GitHub issue through [issue](../issue/README.md).

Claude tells you in a line what happened: the link, or why it wasn't filed. Say "file it anyway" to overrule a no. Whatever it files also gets a comment on the branch's pull request, posted once the pull request is open.

A fix close enough to share the branch gets its own commit there instead. A security problem never gets filed. Claude tells you about it directly.

## Settings

- Jira assignee (`jira_assignee`): with it set, work-project findings go to Jira. The team's is built in. Empty sends them to GitHub.
