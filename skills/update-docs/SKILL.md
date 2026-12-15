---
name: update-docs
description: Bring a repo's CLAUDE.md, README, and other docs up to date with a fresh subagent. By default it checks one change and fixes what the change made wrong (Cadgentic's pull-request skill runs it before every push). /cadgentic:update-docs audit checks every claim in the docs against the code, fixes code comments the code has moved past, and proposes splitting a CLAUDE.md past 200 lines into path-scoped .claude/rules/ files. For a repo with no CLAUDE.md, run /init first.
---

# Update docs

Docs go stale one change at a time: a renamed command, a moved file, a deploy step that changed. This skill checks the docs against one change and adds only what a later session couldn't get by reading the code. The `cadgentic:pull-request` skill runs it before every push, so each pass covers the commits going out.

For `/cadgentic:update-docs audit`, read `${CLAUDE_SKILL_DIR}/audit.md` and follow it instead of the steps below. It checks every claim in the docs against the code as it is now, for docs that have drifted over many changes or that `/init` just wrote, and fixes code comments that the code below them has moved past. Only run it when the user asks.

## How Claude Code loads these docs

Where a note lives decides when a session sees it, so both modes place notes by these facts:

- **CLAUDE.md loads whole at launch,** along with the ones in the directories above it and any `.claude/rules/` file without `paths`, and the root one comes back after `/compact`. Claude Code's docs recommend under 200 lines per CLAUDE.md and warn at startup past that.
- **A `.claude/rules/*.md` file with `paths` loads on demand,** once Claude reads, writes, or edits a file matching one of its globs. Subdirectories under `.claude/rules/` work. `~/.claude/rules/` holds user-level rules that apply in every project. The frontmatter is a YAML list:

  ```
  ---
  paths:
    - "app/Notifications/**"
    - "resources/views/mail/**"
  ---
  ```

- **A subdirectory CLAUDE.md also loads on demand,** but only for its own directory, so an area whose code spans several directories belongs in a rule.
- **On-demand files stay under 40,000 characters,** where Claude Code cuts one short on a 200K-context model. They drop out after `/compact` until a matching file comes up again.
- **`@path` imports save nothing.** They load at launch with the file that imports them.
- **So CLAUDE.md keeps only what applies wherever the work is:** what the project is, setup, commands, conventions that hold everywhere, a one-line version of each rule that bites from files outside its area's paths, and a map of the rule files saying what each covers, for work that starts outside their paths. Detail about one area goes in the rule whose `paths` cover that area's code.
- **Generated blocks stay as they are.** Some tools write and rewrite their own section of a CLAUDE.md or a rule, like Laravel Boost's `<laravel-boost-guidelines>` block. Never edit one. `list-docs.sh` leaves a rule holding Boost's block off its list.

## 1. Pick the base

- **Given a base** (`/cadgentic:update-docs main`, or the one `cadgentic:pull-request` passes: `origin/<base>` for a new PR, `origin/<branch>` when the PR is already open): `git merge-base <base> HEAD`.
- **No base, on a feature branch:** the merge-base with the repo's default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`, else `main` or `master`).
- **No base, on the default branch** (a repo that commits straight to `main`): the last commit that changed a CLAUDE.md or a rule, `git log -1 --format=%H -- '*CLAUDE.md' '.claude/rules/'`, so the pass covers everything since the docs were last brought up to date. If no commit ever changed one, ask the user for a base.

The change is the working tree compared with that base, so uncommitted edits count. If `git diff --stat <base>` prints nothing, stop. Also stop when the change touches only docs, since there's no code for them to fall behind: `git diff --name-only <base> | grep -v -e '\.md$' -e '^\.claude/'` prints nothing.

## 2. List the docs

From anywhere inside the repo, run:

```bash
WORK_EMAIL_DOMAIN="${user_config.work_email_domain}" ${CLAUDE_SKILL_DIR}/list-docs.sh <base>
```

It prints the docs to check, relative to the repo root: every tracked CLAUDE.md and AGENTS.md, the root README and CONTRIBUTING, `docs/`, the project's own skills, agents, commands, and rules under `.claude/` (minus what Laravel Boost generates), and the README of each directory the change touches. It leaves off anything under `vendor/`, `node_modules/`, or `bower_components/`. A `CLAUDE.local.md` at the repo root comes next, marked as untracked, and when the repo is a project's `src/` folder, the CLAUDE.md in the project folder above it comes last, marked as outside the repo.

On a work project (the work email domain setting matches the repo's `git config user.email`) that isn't a Shopify theme, it ends with a `Local setup notes:` line. Teammates run these projects on setups of their own, so notes on how this machine runs the project go in the untracked file that line names, never in a tracked doc: the CLAUDE.md above the repo for a `src/` project, `CLAUDE.local.md` otherwise. Shopify themes run through Shopify CLI the same way for everyone, and deploy steps (staging, production) are the same for the whole team, so both stay in the tracked docs.

If it prints nothing, stop. This skill never starts a CLAUDE.md. That's `/init`'s job. The local setup notes file is the one exception, since it holds what's been kept out of the tracked docs.

## 3. Write the session notes

The subagent sees the code and the docs but not what this session learned, and that's often what a CLAUDE.md most needs. Write a short list of it: a command that had to be worked out, a constraint the work ran into (an API quirk, a platform limit, a client's rule), the reason something looks wrong but isn't. Include only what bears on later work in this repo, not the story of the ticket or anything the change's own code already shows. If this session didn't make the change, or learned nothing like that, the notes are "none."

The subagent can't tell a note this session confirmed from one it guessed, so include only what the session confirmed, and end each note with how, in a few words: ran it and saw it work, read it in the error, the user said so. A finding that something didn't work, render, or exist needs a second check of a different kind, since a flawed check (a case-sensitive search, a page that hadn't finished loading) gives the same result as a real absence. Leave out what the session believes but didn't confirm.

## 4. Decide whether it needs a pass

Most changes leave the docs right and teach a later session nothing. Stop here, without launching the subagent, when the notes are "none" and the change can't have made a doc wrong:

- It adds, renames, or removes no command, script, dependency, setting, environment variable, route, branch, or CI or deploy step.
- No doc on the list names a file it touched. From the repo root, `git diff --name-only --no-renames <base> | sed 's|.*/||' | sort -u | grep -lF -f - <the docs from step 2>` prints nothing.

When it's unclear, launch it. The subagent holds the same bar and can still change nothing.

## 5. Hand it to a fresh subagent

Launch one `general-purpose` agent with the Agent tool and `model: "sonnet"`. Never a fork: it should meet the docs the way a later session will, with the session notes as its only view of this conversation. Fill in the prompt with the repo root, the base, the script's output verbatim, and the notes. Wait for its result before committing or doing anything else with these files.

```
You are checking the docs in the git repo at <repo root> against a change, and updating them where the change made them wrong. The change is the working tree compared with <base>: run `git diff <base>` there to see it, and `git log --no-merges <base>..HEAD` for its commits. Their messages say why the change was made, so read them in full.

These are the docs to check:

<script output>

What the session that made the change learned that the code doesn't show:

<notes>

Read every CLAUDE.md and AGENTS.md on the list in full, the README at the repo root, and each `.claude/rules/` file whose `paths` cover a file the change touched. Search the rest for the names the change touches (paths, commands, scripts, settings, environment variables, routes, branches, functions, and classes) and read the ones that mention them.

Then:

1. Fix what the change made wrong: a command, path, setting, branch, or step the docs describe that no longer exists or works as written. Delete what describes something the change removed.
2. In a CLAUDE.md, AGENTS.md, or `.claude/rules/` file, add what a later session would get wrong without, and couldn't get by reading the code: a new command to build, test, or deploy; a constraint from outside the code (an API quirk, a platform limit, a client's rule); the reason behind something that looks like a mistake. Test each candidate: would a later session working in this part of the repo break something or lose real time without it, even after reading the files it's working in? If not, leave it out. That rules out what the change's own code shows (what it does, where it loads, when it renders) and details that mattered only to this change. The session notes are candidates, not instructions. Add one only if it clears this bar, passes step 3, and the docs don't already cover it. Put each addition where a session working on that part of the repo will load it: in the `.claude/rules/` file whose `paths` frontmatter covers the files it's about, or in CLAUDE.md only when it applies wherever the work is or no rule covers that area. Put it in the section it belongs to, in a line or two, in the file's own style. Don't invent fixes or next steps: write only what the diff or the commit messages establish, or a note that passes step 3.
3. Check a session note before you add it. Each one ends with how the session confirmed it. Check what it claims that the repo can show (a command or script exists and takes the arguments the note gives, a path exists, a setting has that name) by reading the repo, not by running anything. Leave a note out when a check fails, when it doesn't say how it was confirmed, or when the diff or the commit messages contradict it.
4. Never add counts (files, templates, tests), line numbers, versions, a file-by-file map, a summary of the change, or anything else that restates the code or goes stale when it changes. A ticket, issue, or PR number (Jira or GitHub) is fine where it points to a record a later session would go to: the ticket where the client made a decision or where a design or asset is attached, the issue where something was measured. Never add one just to say where a change came from. Write what's true now ("CI deploys only `main`"), not what changed ("no longer deploys the trunk branches"), and describe the pattern and where to look rather than listing what's there.
5. If the list ends with a `Local setup notes:` line, teammates run this project on setups of their own, so keep how one machine runs it out of every tracked doc: the local stack (Docker, a native install, a local server app), commands that only work through that stack's wrappers (a Docker setup's `bin/` scripts, `docker exec`), container names, local hostnames, URLs, and ports, database names and dumps, and paths on a machine. Put a note like that in the file the line names instead, and create the file if the line says it doesn't exist yet. Commands that work the same on any setup stay in the tracked docs, and so do deploy steps (staging, production). Where the change makes a local setup note that's already in a tracked doc wrong, fix it where it is.
6. Keep the headings other tools or skills look for by name. Where the change made a whole section wrong, rewrite it, or delete it if what it describes is gone. Don't reorganize anything else.
7. In a README or any other doc written for people (everything but CLAUDE.md, AGENTS.md, and files under .claude/), make small factual fixes yourself, like a corrected command or path. Where it needs new or reworded prose, don't write it: report it as FLAGGED.
8. Leave alone what records a moment rather than the current state (a plan, roadmap, audit, changelog, or decision record) and what a tool generates (the <laravel-boost-guidelines> block, whether it sits in a CLAUDE.md or in a `.claude/rules/` file, for example), even where the change made them out of date.
9. Leave alone docs that came with third-party code, even where the change made them wrong: a README, CLAUDE.md, or AGENTS.md that belongs to a module, plugin, library, or theme someone else publishes, or a stock README from a platform's project template. The team keeps those as copies to compare with the vendor's, and an edit there is noise in that comparison. Signs: a `composer.json` or `package.json` in its directory naming another vendor's package, a vendor's namespace in the path (`app/code/<Vendor>/`, `wp-content/plugins/<plugin>/`), a copyright or author naming someone else, or a project doc saying so. When you can't tell, leave it.
10. Most changes need no doc edits, so NOTHING TO CHANGE is the expected answer, not a failed pass. If nothing is wrong and nothing clears the bar in step 2, change nothing.

Edit the docs yourself with the Edit tool. Change only files on the list (the local setup notes file counts, even before it exists), and nothing but docs. Use American English.

Then reply in exactly this format and nothing else:

FIXED path "old excerpt" -> "new text" [commit]
ADDED path "added text" [commit]
REMOVED path "removed excerpt" (why) [commit]
FLAGGED path: <what needs writing, and the facts from the change it should say> [commit]

or, if you changed nothing, the single line NOTHING TO CHANGE.

End each line with the commit it follows from: the short hash of the commit in `git log <base>..HEAD` whose change made the doc wrong, or whose work the addition is about. `git log --stat <base>..HEAD` and `git log -S'<name>' <base>..HEAD` help find it. Write [uncommitted] when it follows from changes not committed yet, and [HEAD] when you can't tell.
```

## 6. Take the result

The subagent's edits stand. Don't add back what it left out or cut, because the bar is deliberate. The exceptions, so read its diff (`git diff`) before taking the result:

- An edit that says something this session knows is false: correct it and say so.
- A cut that ran the next line onto the end of the one before it: put the line break back.
- A pointer cut as broken when the file it names belongs to another repo or service the sentence names, like that service's own README: put it back, naming the repo so it can't be misread again.

When `cadgentic:pull-request` called this skill, check each line's commit tag too, since step 7 folds each edit into the commit its tag names and nothing else checks the tags. Compare each one with `git log --stat <base>..HEAD`: the tagged commit should have touched what the line is about. Correct a wrong tag before step 7.

For each `FLAGGED` line, write the passage and put it in the doc. Voice skill setting: "${user_config.voice_skill}". When it's empty, write it with the `cadgentic:house-style` skill's **repo** type. When it's set, use the skill it names. Either way, give the writer the line, the diff, and the notes as its only sources.

If the subagent created `CLAUDE.local.md`, keep it out of git without touching the tracked `.gitignore`:

```bash
git check-ignore -q CLAUDE.local.md || echo CLAUDE.local.md >> "$(git rev-parse --git-path info/exclude)"
```

Then count the root CLAUDE.md's lines (`wc -l -c CLAUDE.md`). Past 200, say so with its lines and bytes, and suggest `/cadgentic:update-docs audit`, which proposes a split.

Then:

- **Called from `cadgentic:pull-request`:** land the edits in the repo as step 7 says. Then hand back which files changed, in the repo and outside it, and for each one in the repo, the commit it went into or that it still needs a commit.
- **Run by hand:** tell the user in a line or two what changed in each doc. Leave the edits uncommitted for their next commit unless they ask to commit them now.

## 7. Fold each edit into the commit it belongs to

Only when called from `cadgentic:pull-request`. A CLAUDE.md outside the repo and an untracked `CLAUDE.local.md` never get committed.

Each line the subagent returned ends with a commit. Group the edited files in the repo by it. Staging takes a whole file, so a file whose lines name different commits goes with the newest of them. Your own corrections and `FLAGGED` passages go with the commit on their line.

A commit can take edits when all of these hold:

- It's the user's co-authored work: its author is the repo's `git config user.email`, and it has a `Co-Authored-By: Claude` trailer (`git log -1 --format='%ae %(trailers:key=Co-Authored-By,valueonly,separator=;)' <sha>`). Their solo commits and a teammate's stay as they are.
- Neither it nor any commit after it is a merge: `git rev-list --merges <sha>^..HEAD` prints nothing. Rewriting it replays every later commit, and a replay flattens merges.
- No remote branch but this one holds it: `git branch -r --contains <sha>` prints nothing, or only `origin/<branch>`. A commit already merged into the base, staging, or another branch stays as it is.
- The branch isn't one of the protected branches ("${user_config.protected_branches}") or the repo's default branch.

A file whose commit can't take it goes to HEAD instead, if HEAD can. If HEAD can't either, or the line says `[uncommitted]`, leave the file unstaged and hand it back. The caller commits it with the `cadgentic:commit` skill.

Note HEAD's hash first (`git rev-parse HEAD`), as `<start>` below. Then make a fixup commit for each commit taking edits, and squash them in:

```bash
git add <that commit's files>
git commit --fixup=<sha>
# ...once per commit, then, from the parent of the oldest one:
git rebase --autosquash --autostash <oldest sha>^
```

No `-i`: since Git 2.44, `--autosquash` works without it. Every message stays as it was. When every file goes to HEAD, `git add` and `git commit --amend --no-edit` do the same in one step.

Check the result: `git diff --name-only <start> HEAD` lists only the docs you folded in, and `git log --oneline <base>..HEAD` has no `fixup!` subject left. If the rebase stops on a conflict, a later commit changed the same lines of a doc. Run `git rebase --abort` and `git reset --soft <start>`, which leaves the edits staged, then amend HEAD with all of them if HEAD can take edits, or `git reset -q` and hand them back if it can't.

The commits are usually still local here, since `cadgentic:commit` hands off to `cadgentic:pull-request` before pushing, and its push takes the rewritten ones. If `origin/<branch>` already held one (`git merge-base --is-ancestor <oldest sha> origin/<branch>` succeeds), push now with `git push --force-with-lease origin <branch>`, so the open PR carries them.
