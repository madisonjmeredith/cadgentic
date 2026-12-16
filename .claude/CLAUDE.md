# Cadgentic

A Claude Code plugin. This repo is both the marketplace (`.claude-plugin/marketplace.json`, source `./`) and the plugin.

## Commands

```sh
claude plugin validate --strict .
claude --plugin-dir .    # a session with this working copy loaded, no install needed
node --test tests/    # installs sharp into a temp folder; CADGENTIC_DEPS points it at another
node --test --test-name-pattern='cdn' tests/    # one image test
python3 -m unittest discover -s tests -p 'test_*.py'    # the hook and the comment finder
python3 -m unittest tests.test_git_guard.GitGuardTest.test_off_switch    # one hook test
```

## How the pieces connect

- The hook (`scripts/git-guard.py`) lets `git commit`, `gh issue create`, and, on work projects, `gh pr create` through only when the command carries the `CLAUDE_SKILL=<skill>` prefix its skill writes. For a commit it also reads the session transcript for a run of the commit skill newer than HEAD. Renaming a skill or changing the command it runs means updating the hook and `tests/test_git_guard.py` with it.
- commit, pull-request, issue, and update-docs hand their prose to the skill named in `voice_skill`, or to `cadgentic:house-style` when it's empty. Writing rules go in house-style's references; the calling skills keep only the workflow. ticket does the same with `jira_voice_skill`. Its prose rules are in house-style's repo reference; ticket keeps only the shape it parses back (the `Title:` line, `[screenshot]`, the `Estimate:` line, and the `---` rule). log-time does the same with `worklog_voice_skill`, in one call for the whole batch. Its prose rules are in house-style's worklog reference. log-time keeps the sorting of evidence into main and incidental work, and the `<number>: <description>` lines it parses back. qa's pull request comment always goes to house-style, never `voice_skill`, because it reports a check an agent ran, not the user's writing. handoff's Jira comments always go to house-style too, because a `handoff_skill` the user sets replaces the whole skill, voice included. Its prose rules are in house-style's repo reference; handoff keeps the shape it checks and the HTML it posts.
- resolve hands the deploy to `cadgentic:deploy-for-review`, which steps aside for a project's own "Deploying for review" section, and the handoff to the skill named in `handoff_skill`, or to `cadgentic:handoff` on a Jira ticket when that's empty, the way the writing skills hand prose to `voice_skill`. What it passes them and expects back is in step 6 of its SKILL.md, and step 1 of handoff's `references/handoff.md` lists what it takes from resolve. It and go-live pass qa what qa's "From a calling skill" paragraph lists, so a change to either side of those contracts means updating the other.
- go-live carries out the steps the handoff skill writes under a bold `Deployment notes:` label in the user's own ticket comments. That label is a contract with the handoff skill, stated in resolve's step 6, handoff's `references/handoff.md`, and the README's Going live section. Change it in all three and in go-live together.
- go-live merges into `main` and pushes it on purpose, since that push is the production deploy. deploy-for-review's staging and Cloud flows do the same with `staging`, since that push is the deploy for review. The hook's protected-branch rules let them through two ways. Pushing a branch's own local copy always passes. A merge, or a push from another ref, passes when it carries the prefix of a skill in the hook's `DEPLOYERS` and the transcript shows that skill ran. That covers go-live, deploy-for-review, and resolve's project deploy steps. A new merge or push onto a protected branch in one of those skills needs its prefix, and another skill that makes one needs adding to `DEPLOYERS`.
- prune-comments, update-docs, side-issue, and qa each launch a fresh subagent that never sees the conversation, because the session that wrote a comment, found a bug, or built a change is the worst judge of it. Keep their briefs self-contained, and never switch them to a fork. The estimator, which ticket launches for a finding and handoff for a reply's hours, each with its own brief, is the same kind of agent; launched from side-issue's subagent it runs two levels below the main session, inside the three Claude Code allows.
- The hook runs `skills/theme-sync/theme-sync is-deploy-branch` by a path relative to itself to decide whether a merge lands on a deploy branch. Moving or renaming the script, or changing that subcommand, means updating the hook and its tests.
- qa-checker is the one agent whose rules live in its definition, not the brief. qa falls back to reading `agents/qa-checker.md` by a path relative to its skill folder, so moving either file means updating that path.
- ticket and qa each save screenshots in a self-ignoring folder they make in the working directory, the only place the chrome-devtools server will write. ticket and handoff each upload an image to Jira and place it inline. A fix to one of a pair goes to the other.
- commit runs prune-comments' `added-comments.pl` by a path relative to its own skill folder, and loads prune-comments only when the script prints something. Moving or renaming the script means updating that path.
- On a work project, commit pushes a docs-only change straight to an open pull request because update-docs would stop on it. Its docs-only test is update-docs' step 1 stop, so a change to one means changing the other.
- ticket, qa, resolve, go-live, and handoff call Atlassian's v2 MCP tools by name (`createJiraIssue`, `getJiraIssue`, `listJiraIssueComments`, `downloadJiraIssueAttachment`). The v1 endpoint used other names, so a server still on v1 fails to load them. The v2 server sometimes sends a short list instead, where most tools run through `discover` and the execute tools, so a skill that loads a tool missing from that list needs a fallback like resolve's Jira reference.

## Constraints

- The repo is public. Keep names, emails, home-folder paths, employers, clients and ticket keys out of every file and commit, apart from the author and repository links in the manifests and the README's install command; examples use `example.test`, `ABC-123` and `owner/repo`.
- Settings live in `userConfig` in `plugin.json`. Skills read them as `${user_config.<key>}`, which Claude Code substitutes with the saved value or the default, so an empty default reaches the skill as an empty string. The hook can't use that syntax: it reads `CLAUDE_PLUGIN_OPTION_<KEY>`, which exists only once the user saves the option, and falls back to the default in `plugin.json`.
- Skill text finds its own files with `${CLAUDE_SKILL_DIR}` and persistent installs with `${CLAUDE_PLUGIN_DATA}`. Neither is set in the Bash tool's environment, so they only work written into a skill's Markdown.
- Skills and agents are namespaced when one calls another: `cadgentic:commit`, `cadgentic:comment-pruner`. Grep for that name to find a skill's callers before changing what it takes or returns.
- Bump `version` in `plugin.json` for any change users should get. Installed copies stay on the old version until it changes.
