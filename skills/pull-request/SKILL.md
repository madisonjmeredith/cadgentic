---
name: pull-request
description: Open a pull request on GitHub or Bitbucket (any other host stops), with an imperative title, a why-not-what Summary, and a Test plan in cadgentic's house style or the user's voice skill. Runs a docs pass before every push. On work projects it adds the ticket prefix and the reviewer. Never merges.
---

# Pull request

Open a PR for the current branch: with `gh` on GitHub, and with the Bitbucket MCP server's tools on Bitbucket. This assumes the branch exists and its work is committed. If there are uncommitted changes worth including, use the `cadgentic:commit` skill first.

## Check the host first

The host decides how the PR is opened. Before anything else, check the remote:

```bash
git remote get-url origin
```

- **Contains `github.com`:** GitHub. Use the `gh` commands below.
- **Contains `bitbucket.org`:** Bitbucket. Everything below applies except the `gh` commands and the reviewer. Create the PR as [Creating the PR on Bitbucket](#creating-the-pr-on-bitbucket) says.
- **Anything else:** stop. Don't push, don't draft a title or body, and tell the user the repo is hosted elsewhere. A PR may not be part of that project's workflow at all.

## Check for an open PR

If the branch already has an open PR, don't open a second. Run the [docs pass](#docs-pass) with `origin/<branch-name>` as the base, push the commits the PR doesn't have yet (`git push`), post any [side issues](#side-issues) waiting for it, and return that PR's URL. Nothing else in this skill applies.

- **GitHub:** `gh pr list --head <branch-name> --state open --json url -q '.[0].url'` prints the URL, or nothing when there isn't one.
- **Bitbucket:** load the tools as [Creating the PR on Bitbucket](#creating-the-pr-on-bitbucket) says, then call `listBitbucketRepoPullRequests` with `state: "OPEN"` and `q: source.branch.name = "<branch-name>"`. A PR's URL is `https://bitbucket.org/<workspace>/<repo>/pull-requests/<id>`.

## Gather context

Before writing the PR, understand the whole change, not just the last commit:

```bash
git log --oneline <base>..HEAD
git diff <base>...HEAD --stat
```

`<base>` is the base branch:

- **GitHub:** the repo's default branch, from `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`.
- **Bitbucket:** the repo's main branch, the `mainbranch.name` that `getBitbucketRepository` returns. Look it up rather than assuming `master` or `main`.

On either host, a branch the project's `CLAUDE.md` names for this kind of work wins over that default.

Read enough of the diff to say why the change exists and how to verify it. The PR describes the branch as a whole, so one commit's message is rarely the full story.

## Docs pass

Invoke the `cadgentic:update-docs` skill before every push this skill makes: with `origin/<base>` as the base on a new PR, and `origin/<branch-name>` on an open one, so each pass covers only the commits going out. It decides on its own whether the change needs doc edits, and stops when it doesn't.

It folds each edit it makes into the commit on the branch that the edit belongs to when it can, and into the last commit when it can't. If it hands files back instead, commit them with the `cadgentic:commit` skill (an invocation of their own). A `CLAUDE.md` it changed outside the repo, or an untracked `CLAUDE.local.md`, doesn't get committed.

Then push, so the PR has every commit:

```bash
git push -u origin <branch-name>
```

## Title and body

### Template

```markdown
## Summary
- One to three bullets (or a short paragraph) on why this change exists: the incident, constraint, or motivation the diff doesn't show.

## Test plan
- [ ] How to verify it works
- [ ] Edge cases or regressions checked
```

Add `## Screenshots` (before and after) for any user-facing UI change.

### Who writes it

Voice skill setting: "${user_config.voice_skill}" (empty means none).

- **Empty:** invoke the `cadgentic:house-style` skill's **repo** type, for a pull request.
- **Set:** invoke the skill it names, asking for a pull request title and body.

Pass the writer the branch's commits, the diff, the ticket (on work projects), and anything the user said about the change. Those are the only sources it may draw on, so it invents nothing, including test steps nobody ran. Use the text it returns without stopping for review, unless the user asked to see it first.

This skill owns the parts around the wording:

- **The template headings:** `## Summary`, `## Test plan`, and `## Screenshots` for UI changes.
- **The title:** imperative mood, 72 characters or fewer, no trailing period, describing the branch as a whole. Add the ticket prefix on work projects if the draft doesn't have it.
- **The user's language conventions** from their `CLAUDE.md`, in the title and the whole body.
- **The trailer.** End the body with a blank line and then the attribution line Claude Code's instructions give for pull requests in this session, or `🤖 Generated with [Claude Code](https://claude.com/claude-code)` if there isn't one. When the voice skill setting isn't empty and the voice label setting ("${user_config.voice_label}") isn't either, add a space and the label after the link.

## Creating the PR on GitHub

Pass the body through a heredoc so Markdown and newlines survive:

```bash
CLAUDE_SKILL=pull-request gh pr create \
  --base <base> \
  --title "Short imperative description" \
  --body "$(cat <<'EOF'
## Summary
- Why this change exists

## Test plan
- [ ] How to verify

🤖 Generated with [Claude Code](https://claude.com/claude-code)
EOF
)"
```

**Keep the `CLAUDE_SKILL=pull-request` prefix.** On work projects cadgentic's hook blocks a raw `gh pr create` without it and sends Claude here instead. The prefix only sets an environment variable for `gh`; it never enters the PR.

Add `--reviewer` on work projects as [Reviewer](#reviewer) says. Return the PR URL when done.

## Creating the PR on Bitbucket

`gh` can't reach Bitbucket, so the PR is created with the tools of the MCP server named in the Bitbucket server setting ("${user_config.bitbucket_mcp_server}"). Its tools are named `mcp__${user_config.bitbucket_mcp_server}__<tool>`. They're usually deferred, so load all three in one `ToolSearch` call first:

```
select:mcp__${user_config.bitbucket_mcp_server}__getBitbucketRepository,mcp__${user_config.bitbucket_mcp_server}__listBitbucketRepoPullRequests,mcp__${user_config.bitbucket_mcp_server}__createBitbucketRepoPullRequest
```

If none of them load, stop and tell the user the Bitbucket server isn't connected or the setting names the wrong server.

`workspaceId` and `repoId` come from the origin URL: `git@bitbucket.org:acme/storefront.git` gives `acme` and `storefront`.

1. Push the branch if it isn't pushed (`git push -u origin <branch-name>`).
2. Create it with `createBitbucketRepoPullRequest`:
   - `title` and `description`: the same title and body as on GitHub, trailer included.
   - `sourceBranch`: the current branch.
   - `targetBranch`: the base branch from [Gather context](#gather-context). Always pass it.
   - No `reviewers`, not even the repo's default reviewers.
   - Leave `closeSourceBranch` and `draft` at their defaults.
3. Return the PR's URL: `links.html.href` in the response, or the URL form in [Check for an open PR](#check-for-an-open-pr) built from the `id`.

cadgentic's hook blocks `createBitbucketRepoPullRequest` in a session that hasn't invoked this skill, and blocks the merge and approve tools in every session. Nothing needs adding to the call.

## Side issues

When the `cadgentic:side-issue` skill is holding findings it filed from this branch because the branch had no PR yet, post them on the PR now, in one comment, as that skill's "Note it on the pull request" step says.

## Never merge

Leave every PR open for review. Don't run `gh pr merge` or call a Bitbucket merge or approve tool, and don't look for another way to do either.

---

## Work projects

Work email domain setting: "${user_config.work_email_domain}" (empty means every repo is personal).

When it's set, a repo is a work project if `git config user.email` ends with `@` and that domain. Work projects get these rules on top of the ones above.

### Ticket prefix

Ticket pattern setting: "${user_config.ticket_pattern}" (empty means no prefix).

When it's set, look for the first match in the branch name. With a match, the title becomes `[KEY] Short description`, on GitHub and Bitbucket alike, the same as the commit subjects. A squash merge uses the PR title as the commit message, so this keeps the ticket on the base branch. Without a match, the title has no prefix. If the branch has no ticket and you're unsure whether it should, ask before guessing.

### Reviewer

Reviewer setting: "${user_config.pr_reviewer}" (empty means none). Protected branches setting: "${user_config.protected_branches}".

On GitHub, when the reviewer is set and the base is one of the protected branches, add `--reviewer <reviewer>` to `gh pr create`. On Bitbucket, never add a reviewer.
