---
name: issue
description: File a GitHub issue (a bug report or feature request) with gh, in Cadgentic's house style or the user's voice skill. Confirms the target repo, checks for duplicates, follows the repo's template and labels, and files without a review pause.
argument-hint: [what's broken or what to request] [owner/repo]
---

# Issue

File a GitHub issue with `gh`. Like the `cadgentic:pull-request` skill, this one files without stopping for review, and the user reviews the issue on GitHub. An issue often lands on someone else's project and is public the moment it's created, so the target repo and the duplicate check come first.

This skill files GitHub issues only. A Jira ticket for a work project goes through the `cadgentic:ticket` skill. For any other tracker, say so and stop.

## Pick the target repo

The bug isn't always in the repo you're standing in, so decide where the issue goes before anything else:

```bash
gh repo view --json nameWithOwner,hasIssuesEnabled
```

- Default to the current repo. If the evidence points upstream (the stack trace ends in `vendor/` or `node_modules/`, or the behavior reproduces without this project's code), name the upstream repo to the user and confirm before drafting. Skip the question when the request says the target is already confirmed, as a `cadgentic:side-issue` brief does.
- If the target has issues disabled, say so and stop.

Pass `--repo <owner>/<name>` to every `gh` command below whenever the target isn't the current repo.

## Gather context

1. **Look for a duplicate** before writing anything:

   ```bash
   gh issue list --repo <owner>/<name> --state all --search "<key terms>" --limit 20
   ```

   If an open issue already covers it, don't open a duplicate. Comment there with the new detail instead (`gh issue comment <number> --repo <owner>/<name> --body ...`), written the same way as an issue body, and post it without a pause.

2. **Read the issue templates** in `.github/ISSUE_TEMPLATE/`, locally for the current repo or with `gh api repos/<owner>/<name>/contents/.github/ISSUE_TEMPLATE` for another one. A Markdown template (`.md`) gives headings to keep. An issue form (`.yml`) gives fields: write each field's `label` as a `### Label` heading followed by its answer, which is how GitHub renders a submitted form. Either kind can set default `labels:`, and those carry over.

3. **Check `SECURITY.md`** if the issue is a vulnerability. It never goes in a public issue. Point the user at the project's private reporting channel instead.

4. **Collect the evidence** the body will draw on: the exact error output, the steps that reproduce it, versions from the lockfile or `--version` output, and anything the user said. If reproducing it is cheap and safe, do it, and keep track of which steps were actually run.

5. **Check labels** before adding any: `gh label list --repo <owner>/<name>`. Use only labels that already exist, and never create one. On someone else's project, leave labels to the maintainers unless the template sets them.

## Write it

Voice skill setting: "${user_config.voice_skill}" (empty means none).

- **Empty:** invoke the `cadgentic:house-style` skill's **repo** type, for an issue.
- **Set:** invoke the skill it names, asking for an issue title and body.

Pass the writer the template, the evidence, and anything the user said. Those are the only sources it may draw on, so it invents nothing, repro steps and versions especially.

The writer owns the words, and the shape when there's no template. This skill owns the parts around them:

- **The template's headings and fields**, kept exactly.
- **The user's language conventions** from their `CLAUDE.md`, in the title and the whole body.
- **References instead of copies.** Link a related issue or PR as `#123` (or `owner/repo#123` across repos), and a commit by its SHA.
- **The trailer.** End the body with a blank line and then the attribution line Claude Code's instructions give for pull requests in this session, or `🤖 Generated with [Claude Code](https://claude.com/claude-code)` if there isn't one. When the voice skill setting isn't empty and the voice label setting ("${user_config.voice_label}") isn't either, add a space and the label after the link.

`gh` can't attach images. If a screenshot would help, file without it and tell the user to drag it into the issue on GitHub.

## File it

**File as soon as the draft is written; don't pause for review.** Show the draft first only if the user asked to see it when they requested the issue.

Pass the body through a heredoc so Markdown and newlines survive:

```bash
CLAUDE_SKILL=issue gh issue create \
  --repo <owner>/<name> \
  --title "Cart total ignores a removed coupon" \
  --label bug \
  --body "$(cat <<'EOF'
Removing a coupon leaves its discount in the cart total until the page is reloaded.

1. Add any product to the cart.
2. Apply the coupon `SAVE10`.
3. Remove the coupon.

The total still shows $10 off. Reloading the page corrects it.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
EOF
)"
```

**Keep the `CLAUDE_SKILL=issue` prefix on `gh issue create`.** Cadgentic's hook blocks a `gh issue create` without it and sends Claude here instead. The prefix only sets an environment variable for `gh`; it never enters the issue.

- **Don't assign anyone** unless the user asks. On their own repo they may want `--assignee @me`.
- **Don't add it to a project or milestone** unless they ask.

Return the issue URL (or the comment URL) and the target repo, so the user can review it on GitHub.
