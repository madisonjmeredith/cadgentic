# qa

`qa` checks a change on the site it was deployed to for review, the way a reviewer would. [resolve](../resolve/README.md) runs it after each deploy for review, and [go-live](../go-live/README.md) runs it on the live site.

```text
/cadgentic:qa ABC-123
/cadgentic:qa #123
/cadgentic:qa
```

It takes a Jira key, a GitHub issue, or a pull request. With nothing, it uses the current branch. Add `no comment` to keep the verdict off the pull request, or `screenshots` to save some for a handoff.

## How it checks

The URL to check comes from the arguments or the project's notes. Without either, it looks in the repo: a Shopify pull request's preview theme, a deploy workflow, or a GitHub deployment on the pull request's newest commit. If none of those has one, it asks. Nothing gets checked until the deploy has landed.

A fresh Sonnet agent then checks each acceptance criterion and each changed page at desktop and mobile widths. It never sees the code or the conversation, because the session that built a change sees what it meant to build instead of what's on the page. Its verdict (Ready, Ready with gaps, or Not ready) goes on the pull request as a comment. A problem that's also there without the change goes to [side-issue](../side-issue/README.md) instead of failing the check.

It runs in Chrome through the Chrome DevTools MCP server. Claude in Chrome is its fallback, but that can't check mobile widths.

## Screenshots

With `screenshots`, or when `resolve` says a handoff follows, the agent saves up to three screenshots for the handoff. They cover a change a reviewer could miss at the link and anything the change added in the admin, like a theme setting or a metafield. Admin screenshots are taken in your own Chrome through Claude in Chrome, which only looks and never saves a change.

## Sites behind a login

`qa` can sign in to a review site behind HTTP Basic Auth or a login of its own. It reads the credentials from the project's own notes, so put them in a file that isn't committed, like `CLAUDE.local.md`. They go in the checking agent's brief and nowhere else, and the report and the pull request comment never include them.

List Basic Auth credentials under the host they're for. `qa` passes them along even when a proxy like Cloudflare hides whether the site asks for them. When the check has to run in your own Chrome, the agent can't sign in there, so it asks you to load the page and sign in to the prompt. Chrome keeps that sign-in until it quits.
