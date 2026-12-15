# Update docs: audit mode

Checks every claim in the docs against the code as it is now, cuts existing text that breaks the documentation rules, fixes code comments that the code below them has moved past, and proposes splitting a CLAUDE.md that has grown past 200 lines. It rewrites docs the user has tuned by hand, so it only runs when they ask, and nothing is committed until they've reviewed it.

## 1. Get the latest code

Check that the branch is current with its remote (`git fetch`, then `git status`), so the docs are checked against the latest code.

## 2. List the docs

From anywhere inside the repo, run `WORK_EMAIL_DOMAIN="${user_config.work_email_domain}" ${CLAUDE_SKILL_DIR}/list-docs.sh` with no base. It prints every tracked CLAUDE.md and AGENTS.md, the root README and CONTRIBUTING, `docs/`, and the project's own skills, agents, commands, and rules under `.claude/` (minus what Laravel Boost generates and anything under `vendor/` or `node_modules/`), plus an untracked `CLAUDE.local.md` and, for a project's `src/` repo, the CLAUDE.md in the project folder above it, marked as outside the repo. On a work project that isn't a Shopify theme, it ends with the `Local setup notes:` line SKILL.md's step 2 describes.

If it prints nothing, skip the docs and go on with the comments. Starting a CLAUDE.md is `/init`'s job.

## 3. Find comments that may be stale

From anywhere inside the repo, run the finder with a new directory in the session's scratchpad:

```bash
${CLAUDE_SKILL_DIR}/stale-comments.pl <dir> [path...]
```

It finds comments whose code below was changed after the comment, by the repo's own people (anyone with its email domain, or just its own email when that's a webmail address), in a commit that touched 50 files or fewer, so upgrades, imports, and mass reformats don't count. It skips `vendor/`, `node_modules/`, `dist/`, and minified files. It writes each one as an excerpt with the commit that changed the code, under a `File:` line giving the nearest package manifest's name and the file's copyright or author line where it finds them, so the agents can tell third-party code apart. The excerpts go in batch files of about 100, and prints the total, each batch file, and the directories most of them are in. Don't read the batches yourself.

If it finds none, skip the comments. If it writes more than three batches, ask the user before going on. Give them the total and where most of them are, and offer to rerun it on the paths they pick, check them all, or skip comments this time.

## 4. Write the session notes

List what this session knows about the project that the code doesn't show: a constraint from outside the code (an API quirk, a platform limit, a client's rule), or the reason something looks wrong but isn't. Include only what the session confirmed, and end each note with how, as SKILL.md's step 3 says. Usually the notes are "none."

## 5. Hand it to fresh subagents

In one message, so they run in parallel, launch one `general-purpose` agent for the docs and one for each batch of comments, each with the Agent tool and `model: "sonnet"`. Never a fork: each should meet the repo the way a later session will. Fill in each prompt below and wait for every result.

### Docs

Fill in the repo root, the list from step 2 verbatim, and the notes.

```
You are auditing the docs in the git repo at <repo root> against the code as it is now, and against the documentation rules below. There's no change to compare with: check what the docs say against what's in the repo.

These are the docs to check:

<script output>

What this session knows about the project that the code doesn't show:

<notes>

Read every CLAUDE.md, AGENTS.md, and `.claude/rules/` file on the list in full, and the README at the repo root. Of the rest, read in full the ones that describe how to work in the repo now (setup, commands, deploys, conventions), and skip the ones that record a moment.

Check each concrete claim in what you read (a command, script, path, file, branch, setting, environment variable, route, workflow, or function) against the repo: `ls`, `git ls-files`, `git branch -a`, the package and dependency manifests, the CI workflows, the config files. A rule's `paths` frontmatter is a claim too: each glob should still match a tracked file (`git ls-files ':(glob)<glob>'`). A path the repo doesn't have may belong to another repo or service the sentence names, like that service's own README, so look there before calling it gone. Read the recent commit messages too (`git log --no-merges -50`), since they say why things changed.

Then:

1. Fix what's wrong, and delete what describes something that's gone.
2. Keep what the code can't confirm or rule out: a constraint from outside the code (an API quirk, a platform limit, a client's rule), a store or admin setting, a theme or account ID, the reason behind something that looks like a mistake. Never delete it for being unverifiable. If something in it looks doubtful, report it as UNVERIFIED and leave it as is.
3. Bring the existing text in line with these rules. Cut counts (files, templates, tests), line numbers, versions, file-by-file maps and directory tours, summaries of past changes, and anything that restates what reading the code would show. Keep a ticket, issue, or PR number (Jira or GitHub) that points to a record a later session would go to, like the ticket a client's decision or a design file lives on (`attached to DR-5`) or the issue where something was measured (`measured in #7`). Cut one that only says where a change came from. Rewrite history into the present: "CI deploys only `main`," not "no longer deploys the trunk branches." Where a list goes stale as the code grows, replace it with the pattern and where to look.
4. Keep what a later session would get wrong without: commands, constraints, gotchas, and the reasons behind odd choices. Cut what's stale, restated, or against these rules, not what's merely long.
5. If the list ends with a `Local setup notes:` line, teammates run this project on setups of their own, so move how one machine runs it out of the tracked docs and into the file that line names, word for word, creating the file if the line says it doesn't exist yet. That's the local stack (Docker, a native install, a local server app), commands that only work through that stack's wrappers (a Docker setup's `bin/` scripts, `docker exec`), container names, local hostnames, URLs, and ports, database names and dumps, and paths on a machine. Commands that work the same on any setup stay, and so do deploy steps (staging, production). Move only what this repo's `git config user.email` wrote (`git blame -L <start>,<end> <file>`). A teammate's notes on their own setup are theirs: leave them and report them as KEPT.
6. Keep the headings other tools or skills look for by name. Where a whole section is wrong, rewrite it, or delete it if what it describes is gone. Don't reorganize anything else.
7. In a README or any other doc written for people (everything but CLAUDE.md, AGENTS.md, and files under .claude/), fix facts and cut text against these rules yourself. Where it needs new or reworded prose, don't write it: report it as FLAGGED.
8. Leave alone what records a moment rather than the current state (a plan, roadmap, audit, changelog, or decision record) and what a tool generates (the <laravel-boost-guidelines> block, whether it sits in a CLAUDE.md or in a `.claude/rules/` file, for example).
9. Leave alone docs that came with third-party code: a README, CLAUDE.md, or AGENTS.md that belongs to a module, plugin, library, or theme someone else publishes, or a stock README from a platform's project template. The team keeps those as copies to compare with the vendor's, and an edit there is noise in that comparison. Signs: a `composer.json` or `package.json` in its directory naming another vendor's package, a vendor's namespace in the path (`app/code/<Vendor>/`, `wp-content/plugins/<plugin>/`), a copyright or author naming someone else, or a project doc saying so. When you can't tell, leave it.
10. Don't add anything the repo or the commit messages don't establish, apart from a session note that holds up. Each note ends with how the session confirmed it. Check what it claims that the repo can show (a command or script exists and takes the arguments the note gives, a path exists, a setting has that name) by reading the repo, not by running anything. Leave a note out when a check fails, when it doesn't say how it was confirmed, or when the repo or the commit messages contradict it.

Edit the docs yourself with the Edit tool. Change only files on the list (the local setup notes file counts, even before it exists), and nothing but docs. Use American English.

Then reply in exactly this format and nothing else:

FIXED path "old excerpt" -> "new text"
CUT path "removed excerpt" (the rule it broke, or why it's stale)
REWROTE path "section heading" (why)
MOVED path "moved excerpt" -> <local setup notes file>
KEPT path "excerpt" (local setup a teammate wrote: <their email>)
UNVERIFIED path "excerpt" (what would confirm it)
FLAGGED path: <what needs writing, and the facts it should say>

or, if you changed nothing, the single line NOTHING TO CHANGE.
```

### Comments

Fill in the repo root, the batch file's path, and the notes.

```
You are checking code comments in the git repo at <repo root> for ones that have gone out of date. Each excerpt in <batch file> is a comment whose code below was changed after the comment was written, headed by its path and line, a `File:` line when the file sits under a package manifest or has a copyright or author line, and the commit that changed the code. Read the batch file in full.

What this session knows about the project that the code doesn't show:

<notes>

First, sort out the vendor files. A vendor file is third-party code the team keeps a copy of: a module, plugin, library, or theme someone else publishes, or a template copied from one to override it. The team compares those copies with the vendor's, so any comment edit there is noise in that comparison. Leave every comment in a vendor file as it is, even a wrong one. Signs: a `File:` line naming another vendor's package or a copyright or author outside this team and the client (a client theme's file with Magento's copyright is a core template copied in to override it), a vendor's namespace in the path (`app/code/<Vendor>/`, `wp-content/plugins/<plugin>/`, `lib/`), or a project doc saying so. The repo's own code under the client's or this team's package name is not vendor code, even where it carries an author line. When you can't tell, treat it as vendor code.

For each excerpt in the other files, judge whether the comment still matches the code. Open the file when the excerpt isn't enough, and always when the comment names a count, a value, a function, or a file, since those go stale where the excerpt can't show it. Run `git show <commit>` when you need to see what the change did.

1. A comment the code no longer bears out (it describes behavior the code no longer has, or names a function, parameter, file, setting, or value that's gone or renamed): fix it to match the code, in one line of at most about 100 characters that states the constraint rather than the backstory. If nothing worth saying is left, delete it.
2. Leave every comment that's still accurate as it is, even if it's long or narrates. This pass is about accuracy, not style. Most of these comments are still accurate, so leaving them is the expected answer.
3. If whether a comment is true depends on something outside the code (an API, a client's rule, a store setting), leave it, and report it as UNVERIFIED if it looks doubtful.

Edit the files yourself with the Edit tool. Change only comments: no code, no formatting, and only files in this batch. If deleting a comment leaves a stray blank line, remove it. Use American English.

Then reply in exactly this format and nothing else:

FIXED path:line "old excerpt" -> "new text"
REMOVED path:line "removed excerpt" (why it's wrong)
UNVERIFIED path:line "excerpt" (what would confirm it)
VENDOR path (the sign that it's vendor code)

with one VENDOR line per vendor file you left, or, if you changed nothing and left no vendor file, the single line NOTHING TO CHANGE.
```

## 6. Take the result

The subagents' edits stand. Don't add back what they cut, because the bar is deliberate. Read their diff (`git diff`) for the exceptions in SKILL.md's step 6: an edit this session knows is false, a cut that ran two lines together, and a pointer cut as broken that names another repo's file. Also check that no comment agent edited a file it reported as `VENDOR`, and undo any edit it made in one.

If the docs agent created `CLAUDE.local.md`, keep it out of git as SKILL.md's step 6 says.

For each `FLAGGED` line, write the passage the way SKILL.md's step 6 says (house-style or the voice skill), giving the writer the line and the notes as its only sources, and put it in the doc.

A comment agent that made a handful of tool calls for a batch of about 100 judged nearly all of them from the excerpts alone. Say so in the report and offer to rerun that batch.

Then show the user what changed: the docs grouped by kind (fixed, cut, rewritten, moved to the local setup notes), then the comments (fixed, removed), with the `UNVERIFIED` and `KEPT` items under them and the `VENDOR` files left as a list of paths, so they can catch a file judged the wrong way, and say where to see the full diff (`git diff`). Commit nothing until they approve. Then commit the docs and the comments separately with the `cadgentic:commit` skill, on a feature branch on a work project, since the base branch is protected.

## 7. Check the size

Measure the root CLAUDE.md (`wc -l -c CLAUDE.md`), since both matter. A generated block of short lines can be most of the line count while paragraph-long lines are most of the bytes. Past 200 lines, tell the user its lines and bytes with the biggest sections, and propose a split as a plan. It's a restructure, so wait for their go-ahead and commit it apart from the audit's fixes. The split that worked, placing notes by the loading facts in SKILL.md:

1. **Move a Laravel Boost block to its own rule.** Publish Boost's config (`php artisan vendor:publish --tag=boost-config`) and set `code_environments.claude_code.guidelines_path` to `.claude/rules/laravel-boost.md`. Move the tagged block there under a `paths:` header over the code directories. Run `php artisan boost:update` and check that it left the rule's header in place and CLAUDE.md untouched.
2. **Sort the rest into what applies everywhere and what belongs to one area.** CLAUDE.md keeps what applies wherever the work is (see SKILL.md). A rule that bites from files outside its area's paths, like a payment every write path has to go through, gets a one-line version in CLAUDE.md and keeps its full text in its area's rule.
3. **Move area detail word for word into `.claude/rules/<area>.md`,** with `paths` globs over the files where that area's code lives. A note about one model goes with the rule whose paths include that model's file. Move with a script rather than by hand, then check that every non-blank line of the old files appears in the new ones, apart from the headings and references you meant to change.
4. **Fix what the move broke.** Rewrite cross-references ("see below," "see Deploy") to name the rule file, and update any plan or roadmap step that names a moved section, since it points at a place that's gone. Check that each glob matches a tracked file.
5. **Expect the size to come from the moves, not from cuts.** In one 139 KB CLAUDE.md, cutting what restated the code saved about 7 KB, and moving area detail into rules took out over 120 KB. Cut what breaks the rules in step 5's prompt, but don't promise a size from cuts.

A fresh session's `/context` shows what loads at launch, which is the real check.
