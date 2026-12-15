---
name: prune-comments
description: Have a fresh-eyes subagent cut the code comments a change adds down to the ones that earn their place, one line each, and hand the removed reasoning back for the commit message. The commit skill runs it on every commit that adds comments. Run it by hand (/cadgentic:prune-comments [base-ref]) on work that won't go through /cadgentic:commit.
---

# Prune comments

The author of a comment is the worst judge of it. Having just done the investigation, every reason feels essential. This pass gives the judgment to a subagent that sees only the code, the way a future maintainer will.

## 1. Find the added comments

From anywhere inside the repo, run:

```bash
${CLAUDE_SKILL_DIR}/added-comments.pl          # working tree vs HEAD, plus untracked files
${CLAUDE_SKILL_DIR}/added-comments.pl main     # everything since the branch left main
```

Pass a base ref only when the user gave one. The script prints `path:line: text` for each added line that is or holds a comment, with paths relative to the repo root. It already skips tool directives (lint and type-checker pragmas, `theme-check-disable`, license headers) and non-code files.

If it prints nothing, stop. There's nothing to prune.

## 2. Hand them to a fresh subagent

Launch one `cadgentic:comment-pruner` agent with the Agent tool (`general-purpose` if that type isn't available). Never a fork: it must not inherit this conversation, because the point is to judge each comment without the context that produced it. Fill in the prompt below with the repo root, the base (`HEAD`, or the merge-base for a branch), and the script's output verbatim. Add nothing about why the comments were written or what the change is for. Wait for its result before staging or doing anything else with these files.

```
You are reviewing code comments in the git repo at <repo root>. The change under review is the working tree compared with <base>: run `git diff <base>` there to see it, and treat untracked files as wholly added. These lines of the change add comments:

<script output>

Read each comment in its file, with enough surrounding code to understand it. Judge it as a competent developer meeting this code for the first time, with no access to the conversation, ticket, or design that produced it.

Keep a comment only if you can name the specific mistake someone would make without it: breaking a workaround for a third-party bug, violating a constraint from outside the code (an API quirk, a business rule), or "fixing" deliberate behavior that looks wrong. "It explains the reasoning" is not enough, because nearly all code has reasoning. When unsure, delete.

- Delete comments that narrate what the code does, describe the change or its history, or restate what names already say.
- Always delete these; their substance belongs in the commit message: design and comp details (coordinates, pixel measurements, what the design intends), ticket numbers, review history, alternatives considered, how a bug was found.
- A kept comment is one line of at most about 100 characters that states the constraint, not the backstory. Rewrite longer ones to fit.
- Docblocks: keep one only where the project's convention or tooling expects it (check sibling files), trimmed to its tags plus at most a one-line summary.
- Commented-out code the change adds: delete it.
- Preexisting comments inside the changed hunks: if this change made one wrong or stale, fix or delete it. Leave every other preexisting comment alone.
- If a listed line isn't really a comment, skip it.

Edit the files yourself with the Edit tool. Change only comments: no code, no formatting, nothing outside the change. If deleting a comment leaves a stray blank line, remove it.

Then reply in exactly this format and nothing else:

REMOVED path:line "comment excerpt"
SHORTENED path:line "old excerpt" -> "new text"
KEPT path:line "comment" (prevents: <the specific mistake>)

FOR THE COMMIT MESSAGE:
<reasoning from removed or shortened comments that someone reviewing this commit would want, as plain sentences, or "nothing">
```

## 3. Take the result as final

The subagent's edits stand. Don't re-add or lengthen anything it removed or shortened; overriding it with the context it was deliberately denied defeats the pass. The one exception is a real break (for example, it deleted something the code parses at runtime): restore that line and say so.

- **Called from the `cadgentic:commit` skill:** keep the `FOR THE COMMIT MESSAGE` notes and return to the commit flow, which passes them to whatever writes the message.
- **Run on its own:** tell the user in a line or two how many comments were removed, shortened, and kept, and show the `FOR THE COMMIT MESSAGE` notes so they have them for their commit.
