---
name: commit
description: Make every git commit through this skill. Runs a simplify pass when the diff warrants one and a comment-pruning pass when it adds comments, writes the message in Cadgentic's house style (or the user's own voice skill), and adds the co-author trailer. On work projects it adds the ticket prefix and hands off to pull-request. /cadgentic:commit mine for the user's own solo work.
---

# Commit

## Before you commit: simplify pass

Before staging or writing the message, judge whether the working-tree changes are substantial enough to warrant a cleanup pass. If they are, invoke the `simplify` skill first. It reviews the changed code for reuse, simplification, efficiency, and altitude, and applies the fixes, so its edits land in this same commit.

This is a gate, not a reflex:

- **Run simplify** when the diff adds or reworks real logic: new functions or classes, non-trivial branching, a multi-file change, a meaningful refactor, or more than a couple dozen substantive lines.
- **Skip it** for trivial or mechanical changes: typo and comment fixes, config or version bumps, lockfiles, pure renames, formatting, generated files, or one-liners with no logic.
- When it's borderline, run it.

Run it only on the working-tree changes, never the whole repo. Afterward, re-scan what it changed and stage those edits too.

## Before you commit: comment pass

After the simplify pass (or the decision to skip it), check whether the working-tree changes add any comments. From inside the repo, run prune-comments' finder, which compares the working tree with HEAD, plus untracked files:

```bash
${CLAUDE_SKILL_DIR}/../prune-comments/added-comments.pl
```

This isn't a judgment call: run it on every commit. If it prints nothing, there's nothing to prune, so go on to the message. Otherwise invoke the `cadgentic:prune-comments` skill on the working-tree changes. Its subagent edits the files directly, so whatever it removes or shortens lands in this commit. Don't re-add anything it cut.

Keep the `FOR THE COMMIT MESSAGE` notes it returns and pass them to the message writer. That's how reasoning that doesn't belong in the code still gets recorded.

**Skip it on solo commits** (see [Authorship](#authorship)). Comments in the user's own work are theirs to keep.

## The message

### Who writes it

Voice skill setting: "${user_config.voice_skill}" (empty means none).

- **Empty:** invoke the `cadgentic:house-style` skill's **commit** type.
- **Set:** invoke the skill it names, asking for a commit message. It writes the subject and body in the user's own voice.

Pass the writer the diff, the ticket (on work projects), anything the user said about the change, and the prune-comments notes. Those are the only sources the message may draw on. Use the text it returns as the message without stopping for review, unless the user asked to see it first.

Load the writer once per session. When it already wrote a commit message earlier in this session, and its instructions and the references it read are still in the conversation, write this message from them yourself instead of invoking it again. Every rule it gave still applies, including any check it runs over a draft, and so does the list of sources above. After a compaction (`/compact` or an automatic one), its instructions are no longer in the conversation, so invoke it again. Loading it for a pull request or an issue doesn't count.

### Format

```
Short description in imperative mood

Optional body explaining why, not what, one paragraph per line.

Co-Authored-By: Claude <model> <noreply@anthropic.com>
```

- The subject is 72 characters or fewer, in the imperative mood ("Add," "Fix," never "Added"). A trivial commit (a typo, a version bump, a one-liner) needs no body.
- Follow any language conventions in the user's `CLAUDE.md` (spelling, dates, punctuation) in the whole message.
- **Co-author trailer, on co-authored commits only.** Use the attribution line Claude Code's instructions give for git commits in this session. If there isn't one, write `Co-Authored-By: Claude <model> <noreply@anthropic.com>` with the model you're running as. Never copy a model name from an example or an older commit.
- **`Message-Voice: personal`** goes on the line under the co-author trailer when the voice skill setting isn't empty, so commits written in the user's voice can be found later with `git log --format='%h %(trailers:key=Message-Voice,valueonly) %s'`.
- **Rewording an existing commit** changes neither the diff nor its authorship. Keep its existing co-author trailer as it is, even if a different model made it, and set `Message-Voice:` to match whoever wrote the new message.

Pass the message through a heredoc, with the `CLAUDE_SKILL=commit` prefix:

```bash
CLAUDE_SKILL=commit git commit -m "$(cat <<'EOF'
Short description

Why-not-what body.

Co-Authored-By: Claude <model> <noreply@anthropic.com>
EOF
)"
```

**Keep the `CLAUDE_SKILL=commit` prefix on every commit this skill makes.** Cadgentic's hook blocks any raw `git commit` without it and sends Claude here instead. The prefix only sets an environment variable for git; it never enters the commit.

**One invocation of this skill authorizes exactly one commit.** The hook also requires that this skill was invoked more recently than the repo's current HEAD, so the prefix alone won't carry a second commit. That's deliberate: the simplify gate is a judgment about this diff, and reusing an earlier invocation would silently apply an earlier diff's verdict. When the user asks for several commits, invoke this skill once per commit. If a commit is denied as stale, invoke the skill again rather than working around it.

## Authorship

Who authored the change decides only whether the co-author trailer (and `Message-Voice:`) is present.

**Default to co-authored.** Switch to solo only on an explicit signal:

- **The skill argument** `mine` (or `solo`, `--mine`, `--solo`), or
- **The user saying so:** "this is mine," "I wrote this, just commit it," "commit as me."

Take the flag at face value. On a solo commit, leave both trailers off and skip the comment pass.

## Staging

Stage explicit filenames (`git add path/to/file.ts`), never `-A` or `.`, so secrets, build output, and unrelated edits stay out. Before committing, scan what's staged for:

- `.env` and other secret files
- `node_modules/`, `vendor/`
- build output (`dist/`, `build/`, `generated/`)
- IDE settings (`.idea/`, `.vscode/` unless the project shares them)
- OS files (`.DS_Store`, `Thumbs.db`)

---

## Work projects

Work email domain setting: "${user_config.work_email_domain}" (empty means every repo is personal).

When it's set, a repo is a work project if `git config user.email` ends with `@` and that domain. Decide by the email, not the folder. Work projects get these rules on top of the ones above.

### Ticket prefix

Ticket pattern setting: "${user_config.ticket_pattern}" (empty means no prefix).

When it's set, look for the first match of that regular expression in the branch name. With a match, the subject becomes `[KEY] Short description`. Without one, the subject has no prefix. If the branch has no ticket and you're unsure whether it should, ask before guessing.

### Protected branches

Protected branches setting: "${user_config.protected_branches}".

Never commit directly to one of these on a work project. Create a branch first. The hook enforces this when it's on.

### Push and pull request

Once the work is validated (tests, linting, type checks), continue through the push and the pull request without waiting for permission.

- **`origin` on GitHub or Bitbucket** (`git remote get-url origin` contains `github.com` or `bitbucket.org`): invoke the `cadgentic:pull-request` skill and return the URL it hands back, unless this is [a docs-only change to an open pull request](#a-docs-only-change-to-an-open-pull-request). Don't push first: pull-request pushes after its docs pass, so doc fixes can fold into this commit before it leaves the machine.
- **Any other host:** push the branch, report it, and stop.

Never hand-write `gh pr create` or create a pull request with a Bitbucket tool here. pull-request owns every PR convention.

When the `cadgentic:pull-request` skill invoked this commit for its docs pass, push and return to it instead of invoking it again.

#### A docs-only change to an open pull request

When the branch already has an open pull request and nothing going out touches code, push it with `git push` and return that pull request's URL, without invoking pull-request. Its docs pass would stop on a docs-only change, and side-issue posts straight to an open pull request, so nothing is waiting to go on it. The push is all pull-request would do.

Nothing going out touches code when this prints nothing:

```bash
git diff --name-only origin/<branch> HEAD | grep -v -e '\.md$' -e '^\.claude/'
```

Find the open pull request the way pull-request does:

- **GitHub:** `gh pr list --head <branch> --state open --json url -q '.[0].url'` prints its URL, or nothing when there isn't one.
- **Bitbucket:** load `mcp__${user_config.bitbucket_mcp_server}__listBitbucketRepoPullRequests` with `ToolSearch`, then call it with `state: "OPEN"` and `q: source.branch.name = "<branch>"`. Its URL is `https://bitbucket.org/<workspace>/<repo>/pull-requests/<id>`.

With no open pull request, or with code going out, invoke pull-request as above.
