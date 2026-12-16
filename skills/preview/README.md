# preview

`preview` deploys a branch where a reviewer can see it and reports where to check it. [resolve](../resolve/README.md) runs it after the pull request and after each QA fix round. It never deploys to production.

```text
/cadgentic:preview ABC-123
```

It reports back the URL to check, how it knows the deploy landed (like the run it watched), any build marker on the page (like a theme ID), and where the same pages are without the change. It finishes on the work's branch so a fix round commits there.

## What it covers

It works out the flow from the repo:

- A Shopify theme repo, read off theme-sync's `target <base>`. When pull requests get a preview theme, it waits for the pull request's preview theme and merges nothing. When the base branch deploys a redesign theme, it merges the branch with theme-sync, pushes the base branch, and watches the Deploy run.
- A Shopify store that hasn't launched, where the client reviews work on the live theme behind the storefront password. It takes the redesign steps against `main` and the live theme, but only when you say so in chat and the storefront is still locked.
- A Magento Cloud repo, which has `.magento.app.yaml`. It merges in a temporary worktree so the repo stays on the work's branch, pushes `staging` to `origin` and then to the Cloud remote, and confirms the new build's version on the site.
- Any other repo with a GitHub workflow that deploys on a push to `staging`. It merges the branch into `staging`, pushes, and watches that workflow's run.

Anything else gets "no deploy for this repo," and so does a project with its own "Deploying for review" section in its CLAUDE.md. `resolve` follows that section instead.

It never merges `staging` into the work's branch. `staging` holds work that hasn't gone live, and the pull request would carry all of it. A merge into `staging` that conflicts stops the deploy and leaves the conflict to you.

## Steps a branch can't carry

Some work can't ride in a branch, like a change in a CMS, a reindex, or a setting in an admin. `preview` does none of it. If the change can't be seen without one of those steps, it stops before QA and lists them. Otherwise it hands them back, and `resolve` passes them to the handoff as deployment notes.
