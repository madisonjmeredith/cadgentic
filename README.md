# Cadgentic

Cadgentic is a Claude Code plugin of workflow skills for a team that works out of GitHub, Bitbucket, and Jira. It writes commits, pull requests, issues, and Jira tickets in one house style and takes an issue or ticket from a plan to an open pull request. Once a Jira ticket is approved, it can take the work on to production. It also deploys work for review and checks it there the way a reviewer would, pulls a Shopify theme's editor changes into git before a merge, posts Jira worklogs from shorthand, and optimizes SVGs and images before they go anywhere. A hook keeps Claude from going around the skills.

## Setup

### 1. Install the tools it needs

Every machine needs:

- Claude Code 2.1.334 or later
- git
- Python 3, for the hook
- Perl, for the comment and docs scripts
- Node 20.9 or later with npm, for the SVG and image skills (Claude runs those on its own whenever it handles an SVG or image)

Add whichever of these your work calls for:

- The GitHub CLI (`gh`) signed in, for pull requests and issues on GitHub, deploys for review, and go-live
- The Atlassian MCP server from step 2, for Jira tickets, Jira worklogs, and Bitbucket pull requests
- The Chrome DevTools MCP server from step 2, for the qa skill. Claude in Chrome is its fallback but can't check mobile widths.
- The Shopify CLI and jq, for the theme-sync skill, which also reads Deploy runs with `gh`

### 2. Add the MCP servers

```sh
claude mcp add --scope user --transport http atlassian 'https://mcp.atlassian.com/v2/mcp?tools=all'
claude mcp add --scope user chrome-devtools -- npx -y chrome-devtools-mcp@latest
```

Then run `/mcp` in a Claude Code session and sign in to Atlassian. One Atlassian server covers both Jira and Bitbucket. Step 5 points Cadgentic at it.

### 3. Install the plugin

In a Claude Code session:

```
/plugin marketplace add madisonjmeredith/cadgentic
/plugin install cadgentic@cadgentic
```

The install opens the plugin's details in `/plugin` so you can pick a scope first. User scope turns it on in every repo you open. Then it asks for the settings in step 5. From a shell, `claude plugin install cadgentic@cadgentic` installs without asking.

### 4. Turn on auto-update

Claude Code auto-updates plugins from Anthropic's own marketplaces and leaves the rest alone until you say otherwise. In `/plugin`, open the Marketplaces tab, select `cadgentic`, and turn auto-update on. Claude Code then checks for a new version in the background after each session starts.

Without auto-update, update by hand and restart Claude Code:

```sh
claude plugin marketplace update cadgentic
claude plugin update cadgentic@cadgentic
```

An admin can turn auto-update on for everyone instead, with this entry in managed settings:

```json
{
  "extraKnownMarketplaces": {
    "cadgentic": {
      "source": { "source": "github", "repo": "madisonjmeredith/cadgentic" },
      "autoUpdate": true
    }
  }
}
```

### 5. Fill in the settings

The install asks for these. To change them later, run `/plugin configure cadgentic@cadgentic` or choose Configure options on the plugin in the Installed tab of `/plugin`. [Settings](#settings) describes each one.

Most of them describe the team and not you, so everyone on a team enters the same values. Whoever sets Cadgentic up for the team can put those in a JSON file that everyone saves in one go:

```sh
claude plugin configure cadgentic@cadgentic --values-stdin < cadgentic-settings.json
```

```json
{
  "work_email_domain": "example.test",
  "protected_branches": "main,master,staging",
  "jira_site": "example.atlassian.net",
  "jira_assignee": "pm@example.test",
  "jira_approvers": "pm@example.test"
}
```

Settings the file leaves out keep their values. The MCP server settings already point at the `atlassian` server from step 2. Keep the file with your team's internal notes and out of this repo, which is public.

The voice skill, Jira voice skill, worklog voice skill, and handoff skill settings each name a skill you've installed yourself. Leave them empty unless you have one. Cadgentic then writes in its own house style and hands Jira tickets off with its own handoff skill.

## Using it

Every skill is namespaced, so `/cadgentic:commit` sits beside any `/commit` you already have instead of replacing it. Run a skill by name or ask Claude for what it does ("commit this," "open a PR").

### Work projects

Cadgentic treats a repo as a work project when its git `user.email` is at the work email domain. It goes by the email and not the folder, so a work repo needs your work email set in it. Work projects get these on top of everything else:

- Commit subjects and pull request titles start with `[ABC-123]` when the branch name has a ticket key in it.
- Work reaches a protected branch through a pull request. Claude makes a branch first, and the hook blocks a commit, merge, pull, cherry-pick, revert, or `am` on a protected branch. It also blocks a push that puts another branch onto one, force pushes one, or deletes one. Going live and deploying for review still merge and push the way they're meant to.
- Once a commit's work passes its checks (tests, linting, and type checks), Claude pushes and opens the pull request without stopping to ask. If `origin` isn't on GitHub or Bitbucket, it pushes and stops there.
- A GitHub pull request into a protected branch requests the reviewer from your settings. Bitbucket pull requests never get one.
- With the Jira assignee set, a bug or enhancement Claude finds outside the current work becomes a Jira ticket instead of a GitHub issue.

### Working an issue or ticket

`/cadgentic:resolve ABC-123` reads a Jira ticket with its comments and attachments. `/cadgentic:resolve 123` does the same for a GitHub issue. It sums the issue up (the goal, the acceptance criteria, and anything still open) and plans the work in plan mode. Nothing in the repo changes until you approve the plan. Then it builds the work, commits it, and opens a pull request. Merging the pull request closes a GitHub issue. A Jira ticket moves to the in-progress status when planning starts.

Where the project is set up for it, `resolve` keeps going: it deploys the work for review, checks it there with the qa skill, and drafts the handoff. See [Deploying for review](#deploying-for-review).

Once a reviewer approves a Jira ticket, `/cadgentic:go-live ABC-123` deploys it to production. See [Going live](#going-live).

When a Jira ticket asks a question instead of for a change, `resolve` researches it and drafts an answer. So does a GitHub issue when a handoff skill is set. The draft waits for you to read it before anything is posted. On a GitHub issue without a handoff skill, `resolve` asks how you want to proceed instead.

### Committing and opening pull requests

Ask Claude to commit, or run `/cadgentic:commit`. Every commit gets its own run of the skill: a simplify pass when the diff warrants one, a comment-pruning pass when the diff adds comments, and then the message. The skill that writes the message loads once per session. Later commits reuse it until a compaction clears it out. Add `mine` for work that's yours alone, which leaves off the co-author trailer.

`/cadgentic:pull-request` opens the pull request after a docs pass over the commits going out. It never merges. On a work project, when the branch's pull request is already open, the commit skill pushes a change to nothing but Markdown and `.claude/` files straight to it. The docs pass would stop on that change anyway.

### When the hook blocks something

The hook sends `git commit`, `gh issue create`, and (on work projects) `gh pr create` through their skills. When Claude runs one directly, the hook stops it and tells Claude which skill to use instead. [The hook](#the-hook) lists everything it blocks.

## Skills

These you run, or ask Claude for:

- `/cadgentic:commit` makes one commit. See [Committing and opening pull requests](#committing-and-opening-pull-requests).
- `/cadgentic:pull-request` opens a pull request on GitHub or Bitbucket and stops on any other host. It never merges.
- `/cadgentic:resolve` takes a GitHub issue or a Jira ticket from a plan to a pull request. See [Working an issue or ticket](#working-an-issue-or-ticket).
- `/cadgentic:deploy-for-review` deploys a branch where a reviewer can see it and reports where to check it. `resolve` runs it after the pull request and after each QA fix round. It never deploys to production. See [Deploying for review](#deploying-for-review).
- `/cadgentic:handoff ABC-123` drafts the Jira comment that hands a ticket's work back for review, or that answers a ticket asking a question. `resolve` runs it when the handoff skill setting is empty. A handoff waits for your go-ahead, then posts, assigns the ticket to the reporter, and moves it to the testing status. A reply posts only when you say so. See [Deploying for review](#deploying-for-review).
- `/cadgentic:go-live` deploys a Jira ticket's branch to production once a reviewer approves it. It runs only when you type it. See [Going live](#going-live).
- `/cadgentic:log-time` posts Jira worklogs from a line of shorthand each, with the descriptions in your words or written from your ticket comments or commits. It posts without asking and runs only when you type it. See [Logging time](#logging-time).
- `/cadgentic:issue` files a GitHub issue after checking for duplicates, following the repo's template.
- `/cadgentic:ticket` files a Jira ticket for a bug or enhancement found outside the current work on a work project. It's written for a project manager and a client to sign off on, with plain language above a horizontal rule and developer notes below it. A Sonnet agent sizes it in Claude hours (the time you'd log with Claude Code doing the build) and errs low. A screenshot goes in when the problem shows on a public page. The ticket is assigned to the Jira assignee and tags them, unless only developers would ever notice the problem. Then it's assigned to you, untagged. It carries the `found-by-claude` label and links back to the ticket in the branch name. With no ticket there, it asks which ticket the work relates to, and a finding no ticket relates to goes in the project your recent commit prefixes name, without a link. If an open ticket already covers the finding, it comments there instead, and it doesn't refile a finding that was declined.
- `/cadgentic:qa` checks a change on the site it was deployed to for review. It takes a Jira key, a GitHub issue, or a pull request. With nothing, it uses the current branch. The URL to check comes from the arguments or the project's notes. Without either, it looks in the repo: a Shopify pull request's preview theme, a deploy workflow, or a GitHub deployment on the pull request's newest commit. If none of those has one, it asks. Nothing gets checked until the deploy has landed. A fresh Sonnet agent then checks each acceptance criterion and each changed page at desktop and mobile widths without seeing the code. Its verdict (Ready, Ready with gaps, or Not ready) goes on the pull request as a comment unless you add `no comment`. A problem that's also there without the change goes to `side-issue` instead of failing the check. With `screenshots`, or when `resolve` says a handoff follows, the agent also saves up to three screenshots for the handoff.
- `/cadgentic:theme-sync main` pulls the theme a Shopify deploy branch deploys to and commits what came down. Add `--merge <branch>` to merge a branch on top. It never pushes. See [Syncing a Shopify theme](#syncing-a-shopify-theme).
- `/cadgentic:update-docs` checks a repo's CLAUDE.md, README, and other docs against the current change. `/cadgentic:update-docs audit` checks every claim in them against the code instead.
- `/cadgentic:prune-comments` runs the comment pass on its own, for work that won't go through the commit skill.
- `/cadgentic:optimize-svg` and `/cadgentic:optimize-image` optimize the SVGs or images in the working tree. Pass a base ref to cover a whole branch.

These Claude reaches for on its own:

- `side-issue` hands a bug or enhancement found mid-task to a background agent that decides whether it deserves an issue and files it if so. On a work project with a Jira assignee set, that's a Jira ticket through `/cadgentic:ticket` instead of a GitHub issue. Whatever it files gets a comment on the branch's pull request, posted once the pull request is open.
- `optimize-svg` and `optimize-image` run whenever an SVG or image Claude is handling goes into a repo, a CMS, or your hands.
- `house-style` writes the words for the commit, pull request, issue, ticket, docs, handoff, and qa skills.

## Settings

| Setting | Default | What it does |
|---|---|---|
| Voice skill (`voice_skill`) | empty | A skill that writes commit messages, pull requests, and issues in your own voice. Empty uses Cadgentic's house style. |
| Voice label (`voice_label`) | empty | Ends the Claude Code line on pull requests, issues, and Jira tickets your voice skills wrote, as in "in Sam's voice." |
| Work email domain (`work_email_domain`) | empty | Makes a repo a work project when its git `user.email` is at this domain. Empty treats every repo as personal. |
| Pull request reviewer (`pr_reviewer`) | empty | The GitHub user or team to request on a work pull request into a protected branch. |
| Protected branches (`protected_branches`) | `main,master` | Branches work projects never commit, merge, or push other branches to directly. |
| Bitbucket MCP server (`bitbucket_mcp_server`) | `atlassian` | The MCP server that has the Bitbucket tools, which step 2 of [Setup](#setup) names `atlassian`. |
| Jira MCP server (`jira_mcp_server`) | empty | The MCP server for Jira, connected to Atlassian's v2 endpoint. Empty uses the Bitbucket MCP server. |
| Jira site (`jira_site`) | empty | Your Jira site, such as `example.atlassian.net`. Empty uses the only site your account can reach. |
| Jira assignee (`jira_assignee`) | empty | The account ID or email of whoever reviews tickets for findings on work projects, such as a project manager. Each ticket is assigned to them and tags them, apart from findings that only affect developers, which go to you. Empty sends work-project findings to GitHub like any other. |
| Jira voice skill (`jira_voice_skill`) | empty | A skill that writes a Jira ticket's title and description in your own voice. Empty uses Cadgentic's house style. |
| Worklog voice skill (`worklog_voice_skill`) | empty | A skill that writes the descriptions on the worklogs `log-time` posts, in your own voice. Empty uses Cadgentic's house style. |
| Handoff skill (`handoff_skill`) | empty | A skill that drafts `resolve`'s reply on the issue or ticket once QA passes, or its answer to one that asks a question. Empty uses Cadgentic's own `handoff` on a Jira ticket and gives a GitHub issue no handoff. |
| Jira approvers (`jira_approvers`) | empty | Comma-separated account IDs or emails of the people whose approval sends a ticket live. go-live won't run while it's empty. |
| In-progress status (`jira_in_progress_status`) | `In Progress` | The status `resolve` moves a Jira ticket to when it starts planning. Empty leaves the status alone. |
| Testing status (`jira_testing_status`) | `Testing` | The status `resolve` moves a Jira ticket to just before QA. Empty leaves the status alone. |
| Approved status (`jira_approved_status`) | `Approved` | The status a ticket moves to once its work is approved to go live. |
| Deployed status (`jira_deployed_status`) | `Deployed` | The status go-live moves a ticket to once its work is live. |
| Confirm go-live (`go_live_confirm`) | off | Makes go-live wait for your go-ahead even when the approval and its checks are clean. |
| Go-live lines (`go_live_lines`) | empty | A file of one-line comments, one per line, that go-live picks from at random to tell the approver the work is live. Empty uses Cadgentic's own. |
| Project folders (`project_folders`) | empty | Comma-separated folders, such as `~/Projects`, where go-live looks for a ticket's branch when it isn't in the current repo and where `log-time` looks up a repo given by name. Empty means go-live looks only in the current repo and `log-time` needs a path. |
| Enforce the skills (`enforce_skills`) | on | Turns the hook on or off. |

## Deploying for review

After the pull request, `resolve` can deploy the work where a reviewer can see it, check it there with the qa skill, and hand it off. Every project deploys for review its own way. Cadgentic's own deploy covers the projects in [What Cadgentic's deploy covers](#what-cadgentics-deploy-covers), a project can bring its own steps, and the handoff is Cadgentic's own on a Jira ticket unless the settings name a skill of yours. Cadgentic keeps the order they run in.

The deploy comes from the first of these the project has:

1. Cadgentic's own `deploy-for-review` skill. `resolve` gives it the issue or ticket, the branch, the base branch, and the pull request's URL. The skill deploys the work and reports back:
   - the URL to check and the environment's name
   - how it knows the deploy landed, like the run it watched
   - a build marker on the page, like a theme ID, if there is one
   - where the same pages are without the change
   - anything going live still needs that the deploy couldn't do

   When it has no deploy for the repo it says so, and `resolve` moves on to the next option. It says so whenever the project has a "Deploying for review" section, so those steps win over it.
2. A "Deploying for review" section in the project's CLAUDE.md, in the repo or the folder above it. `resolve` runs its steps in order. When a step deploys over SSH, it runs that command and nothing else on the server.
3. Neither. `resolve` stops at the pull request.

Once the deploy lands, a Jira ticket moves to the testing status and the qa skill checks the work. A failure gets fixed, deployed again, and checked again, up to two rounds. Work that still fails stops there.

On a Jira ticket, qa also saves up to three screenshots for the handoff. They cover a change a reviewer could miss at the link and anything the change added in the admin, like a theme setting or a metafield. Admin screenshots are taken in your own Chrome through Claude in Chrome, which only looks and never saves a change.

When it passes, `resolve` calls the handoff skill with the issue or ticket and `handoff`, along with qa's report, its screenshots, and anything going live still needs. When an issue asks a question instead of for a change, `resolve` does the research and calls the same skill with `reply`. That draft waits for you to read it before anything is posted.

With the handoff skill setting empty, a Jira ticket gets Cadgentic's own `handoff`, written in the house style:

- A handoff tags the reporter, says where the work is ready for review and what changed, and links the page qa checked. Steps going live still needs go under a `Deployment notes:` line. Screenshots qa saved go in the comment as images. It waits for your go-ahead, then posts the comment, assigns the ticket to the reporter, and moves it to the testing status if it isn't there yet.
- A reply answers the ticket's question. When the ticket asks for hours, a Sonnet agent reads the code and sizes each part the client can choose between in Claude hours. It doesn't err low the way a finding's estimate does, since the client asked, but a Shopify part over 4 hours says what takes the time. The reply posts only once you say so.

A GitHub issue gets no handoff unless you set one. Merging the pull request closes it, and qa's result is already on the pull request.

### What Cadgentic's deploy covers

`/cadgentic:deploy-for-review` works out the flow from the repo. It never deploys to production, and it finishes on the work's branch so a fix round commits there.

- A Shopify theme repo, read off theme-sync's `target <base>`. When pull requests get a preview theme, it waits for the pull request's preview theme and merges nothing. When the base branch deploys a redesign theme, it merges the branch with theme-sync, pushes the base branch, and watches the Deploy run.
- A Shopify store that hasn't launched, where the client reviews work on the live theme behind the storefront password. It takes the redesign steps against `main` and the live theme, but only when you say so in chat and the storefront is still locked.
- A Magento Cloud repo, which has `.magento.app.yaml`. It merges in a temporary worktree so the repo stays on the work's branch, pushes `staging` to `origin` and then to the Cloud remote, and confirms the new build's version on the site.
- Any other repo with a GitHub workflow that deploys on a push to `staging`. It merges the branch into `staging`, pushes, and watches that workflow's run.

Anything else gets "no deploy for this repo," and so does a project with its own "Deploying for review" section.

It never merges `staging` into the work's branch. `staging` holds work that hasn't gone live, and the pull request would carry all of it. A merge into `staging` that conflicts stops the deploy and leaves the conflict to you.

Some work can't ride in a branch, like a change in a CMS, a reindex, or a setting in an admin. The skill does none of it. If the change can't be seen without one of those steps, it stops before QA and lists them. Otherwise it hands them back, and `resolve` passes them to the handoff skill as deployment notes.

## Going live

`/cadgentic:go-live ABC-123` deploys a Jira ticket's branch to production once a reviewer approves it. It merges the branch into `main` and pushes, which is the deploy, then checks the live site with the qa skill. Once that passes, it tags the approver in a one-line comment that the work is live, assigns the ticket back to them, and moves it to the deployed status. The line comes from Cadgentic's own short list, or from a file of your own wordings when you set Go-live lines.

Claude never runs it on its own, only when you type it. Add `dry run` to read everything and change nothing. With no key it works through the approved tickets that are or were assigned to you, oldest first.

### When it holds

A ticket is approved when it's in the approved status or when the latest comment from someone else approves the deploy. go-live holds instead of deploying unless all of these are true:

- The approval came from one of the Jira approvers.
- The ticket is assigned to you, or the approving comment tags you.
- It approves deploying this ticket's work, not starting it or something else.
- No comment since your last handoff names a time, adds a step, asks a question or for a change, points somewhere other than production, or takes the approval back.
- The status and the comments agree.
- Nothing was pushed to the branch after the approval.

A comment can approve the deploy, but it never changes what gets deployed, where it goes, or which checks run. A hold quotes the approval and says what would clear it. Your go-ahead clears the hold but not the checks on the repo.

A clean read deploys on its own. Turn on Confirm go-live to have it wait for your go-ahead too.

### What it deploys

It covers two kinds of project and stops on anything else:

- A Shopify theme repo whose `main` deploys the live theme, as theme-sync's `target main` reports it. The merge goes through theme-sync, so changes made in the live theme's editor come into `main` before the branch does.
- Any other repo whose `.github/workflows/deploy.yml` deploys on a push to `main`. go-live checks the live site at the production URL in the project's notes. Name it in a "Going live" section of the project's CLAUDE.md, in the repo or the folder above it:

  ```markdown
  ## Going live

  A push to `main` deploys production at https://example.test.
  ```

Before it touches anything, the pull request has to be open into `main` with no conflicts and no failing checks. On a Shopify repo, theme-sync's dry run of the merge has to pass. On the other kind, the last Deploy run on `main` has to have succeeded at `origin/main` with nothing local left unpushed.

If the Deploy run after the push fails, go-live stops with its log. It doesn't push a fix or a revert. The rollback is yours to call.

### Deployment notes

Some work needs a step the branch can't carry before it's live, like a setting in an admin or a reindex. go-live looks for those under a bold `Deployment notes:` label in your own comments on the ticket. Cadgentic's handoff writes them there, and a handoff skill of your own should too, since `resolve` hands it whatever the deploy said going live still needs. Only your comments count, and a step anyone else adds is a hold.

A ticket with deployment notes never deploys on a clean read alone. go-live lists each step with whether it runs before or after the push and who does it, then waits for your go-ahead. Claude takes a step only when the note says exactly what to do and it already has the access. Everything else is yours.

## Logging time

`/cadgentic:log-time` posts Jira worklogs from one line of shorthand each. Put several lines after it to log a batch:

```text
ABC-1 today 0.25 daily sync
ABC-123 today 1.5 fixed the cart bug
ABC-123 yesterday 3h from repo example-shop branch feature lookback 0 1
ABC-130 yesterday 2h from ticket
```

Each line is `<ticket> <date> <hours> [description] [lookback <back> [<ahead>]]`. A date is `YYYY-MM-DD`, `today`, `yesterday`, a weekday, or `last <weekday>` in your system's timezone. Hours are decimal or `Xh` and `Xm`. Each worklog starts at 9 am on its day. Lines starting with `#` are ignored. A line it can't parse is skipped and reported. The rest of the batch still posts.

The description comes one of three ways:

1. Free text stays in your words. Only the tense, the capitalization, a first-person "I," and the closing period change.
2. `from ticket` is written from your own comments on the ticket that day. A line with no description gets this too.
3. `from repo <path>` is written from your commits that day on the repo's current branch, or on another with `branch <name>`. `branch feature` means `feature/<KEY>` with the line's ticket key. It keeps only the commits prefixed with that key (or the unprefixed ones when none are) and drops theme-sync commits. A repo is a path or a bare name it looks up in your [project folders](#settings).

The two written from evidence describe the main work and leave out what came with it, like docs, tests, and cleanup. `lookback 1` adds the day before to what they read. `lookback 0 1` adds the day after, for work that ran past midnight.

Set the worklog voice skill to have a skill of your own write the descriptions in your voice. Without one, Cadgentic's house style keeps them short, past tense, and written for the client.

It never asks before posting. That's on purpose, since you already wrote out exactly what to log. It shows each entry the way it read it, posts them all at once, and prints a summary with each worklog's ID. So read your lines before you send them. A post that times out isn't sent again because a second one could log the time twice.

Claude never runs it on its own, only when you type it. If your team uses Tempo, its Jira sync picks the worklogs up and there's no Tempo token to set up.

## Checking a site behind a login

The qa skill can sign in to a review site behind HTTP Basic Auth or a login of its own. It reads the credentials from the project's own notes, so put them in a file that isn't committed, like `CLAUDE.local.md`. They go in the checking agent's brief and nowhere else. The report and the pull request comment never include them.

List Basic Auth credentials under the host they're for. qa passes them along even when a proxy like Cloudflare hides whether the site asks for them. When the check has to run in your own Chrome, the agent can't sign in there, so it asks you to load the page and sign in to the prompt. Chrome keeps that sign-in until it quits.

## Getting an email for each ticket

Cadgentic creates Jira tickets as your own Atlassian account. Jira doesn't email you about your own actions, including a ticket that mentions you. A Jira automation rule can send the email instead because automation does the sending and not your account:

1. Use the "Work item created" trigger.
2. Add a JQL condition: `labels = found-by-claude`.
3. Add a "Send email" action to the reporter, with `{{issue.key}} {{issue.summary}}` as the subject and `{{issue.url}}` in the body.

A rule that covers every project needs a Jira admin. A project admin can add one to a single project.

## Syncing a Shopify theme

A push to a Shopify theme repo's deploy branch writes the repo over the theme. Anything changed in the theme editor since the last deploy is lost unless it was pulled into git first.

`/cadgentic:theme-sync <deploy-branch>` does the pulling. It checks out the branch, brings it up to date with origin, runs `shopify theme pull` against the theme that branch deploys to, and commits what came down as `Add latest changes from the <label> theme`. With `--merge <branch>` it then merges that branch on top as a merge commit. `--dry-run` runs the checks and changes nothing.

It never pushes. A sync-only run marks its commit `[skip ci]` unless unpushed commits under it are unmarked, so pushing it starts no Deploy run. A `--merge` run marks nothing, so pushing it deploys.

`/cadgentic:resolve` runs it on the base branch before cutting a branch on a theme repo and pushes the sync when the push starts no Deploy run.

It refuses when:

- the working tree has uncommitted changes
- a Deploy run on the branch hasn't finished
- a Deploy run failed after the last successful one, and the branch has theme commits that haven't deployed
- the pull changes files outside the theme folders
- the pull brings down a theme file that `.gitignore` matches, since the next deploy would delete it from the theme

Undeployed commits that skipped their Deploy run keep the branch's version of their files through the pull. If the theme changed one of those files too, it refuses instead of dropping either change.

It also has three read-only forms:

- `target [<branch>]` prints what a push to the branch deploys to as JSON: live or a redesign environment, the store, the theme ID, whether it's published, and whether pull requests get a preview theme.
- `branches` lists the branches the deploy workflow deploys from.
- `is-deploy-branch <branch>` exits 0 when the branch is one of them.

### What it expects of a repo

It works out where a push deploys from files in the repo, mirroring the deploy workflow it was written for. A repo has to be shaped like this:

- `shopify.theme.toml` and `.github/workflows/deploy.yml` sit at the root. A repo without both isn't a theme repo to the skill or to the hook.
- The deploy branches are the `branches` under `on: push:` in `deploy.yml`.
- `[environments.redesign]` and `[environments.redesign-<name>]` blocks in `shopify.theme.toml` win over `[environments.default]`. Each needs a `store` and a `theme`, and `allow-live = true` marks its theme as published. With no redesign block, a push deploys to the live theme on the default environment's store.
- An `environments:` input on the deploy job narrows which redesign blocks apply. It can be a comma-separated list of names or a branch map like `${{ fromJSON('{"main":"redesign"}')[github.ref_name] }}`, and any other expression makes it refuse. If more than one block is left, it refuses and leaves the sync to you.
- Pull request previews come from the `branches` under `on: pull_request:` in `.github/workflows/preview-theme.yml`.
- Theme files live in `assets`, `blocks`, `config`, `layout`, `locales`, `sections`, `snippets`, and `templates`, and a sync commits only those folders.

## The hook

The hook runs before every Bash command and every Bitbucket pull request tool. It blocks:

- a `git commit` that doesn't come through `/cadgentic:commit`, including a second commit on one run of it
- a `gh issue create` that doesn't come through `/cadgentic:issue`
- on work projects, a `gh pr create` that doesn't come through `/cadgentic:pull-request`
- on work projects, a commit, merge, pull from another branch, cherry-pick, revert, or `am` on a protected branch, and a push that puts another branch onto one, force pushes one, or deletes one. Merging or pushing the branch's own copy passes, and so do the merges and pushes `/cadgentic:go-live`, `/cadgentic:deploy-for-review`, and `/cadgentic:resolve` make on purpose.
- a Bitbucket pull request created without `/cadgentic:pull-request` in the session
- a pull request merge or approval: any Bitbucket one, and on work projects a `gh pr merge` or `gh pr review --approve`
- on a Shopify theme repo, a `git merge` or `git pull` into a branch the deploy workflow deploys from, and any `gh pr merge`

Claude gets the reason and the skill to use instead. `git commit --amend`, `--fixup`, and `--squash` pass. A commit skill of your own named `commit` counts too, as long as its `git commit` carries the `CLAUDE_SKILL=commit` prefix. To turn the hook off, set Enforce the skills to off.

## How it works

Two decisions shape most of it:

1. Four passes run in a fresh agent that never sees the conversation. Three of them read the code: pruning comments, checking docs against a change, and deciding whether a side issue is worth filing. The fourth checks deployed work from the pages alone and never sees the code. The session that wrote a comment, noticed a bug, or built a change is the worst judge of it. Every reason it found still feels essential. It also sees what it meant to build instead of what's on the page.
2. Each commit needs its own run of the commit skill. The hook checks that `/cadgentic:commit` ran after HEAD was made, so a second commit needs a second run. The simplify pass is a judgment about one diff, and reusing an earlier run would carry over an earlier diff's verdict.

## Reporting a problem

If a skill does the wrong thing, or the hook blocks something it shouldn't, file an issue on this repo.
