---
name: house-style
description: Write a commit message, pull request, PR comment, issue, Jira ticket, Jira handoff or reply, README, other repo doc, or Jira worklog description in Cadgentic's plain house style. Called by Cadgentic's commit, pull-request, issue, ticket, update-docs, and log-time skills when no voice skill is set, by qa for its pull request comment, and by handoff for its Jira comments. Returns the text; never commits, posts, or files anything itself.
user-invocable: false
---

# House style

Plain, specific, professional writing for the places a repo keeps text (commits, pull requests, issues, and docs) and for the descriptions on Jira worklogs. People read it in `git log`, `git blame`, PR lists, and READMEs long after the conversation that produced it is gone, so it has to stand on its own.

## Types

- **commit:** a git commit message. Read [references/commit.md](references/commit.md).
- **repo:** Markdown for a repository: a pull request or a comment on one, an issue, a Jira ticket for a work project, a Jira comment handing work back or answering a question, a README, or another doc people read (`CONTRIBUTING.md`, a `docs/` page). Read [references/commit.md](references/commit.md), then [references/repo.md](references/repo.md). Repo builds on the commit rules for subjects, bodies, and lists.
- **worklog:** the descriptions for a batch of Jira worklogs. Read [references/worklog.md](references/worklog.md).

A `CLAUDE.md`, `AGENTS.md`, skill file, or other file only an agent reads isn't any of these types. Write those plainly without this skill.

## Rules for every type

**Invent nothing.** Every claim traces to the diff, the commit messages, the code and config in the repo, comments the prune-comments pass removed, output that was actually seen, the ticket, or something the user said. That covers commands, paths, versions, and repro steps too. When the reason for a change can't be recovered from those, write less. A bare subject line is a fine commit. Mark a real guess as a guess ("probably," "I suspect the cache key never included the locale").

**Nothing personal.** No biography, no feelings the user didn't state, no narrative about the session ("after a long debugging session"). "I" or "we" is fine for decisions about the work.

**Professional register.** No emoji, slang, profanity, or interjections. Contractions are fine.

**Follow the user's language conventions.** If their `CLAUDE.md` sets spelling, date, or punctuation rules, they apply to everything written here.

**One paragraph, one line.** Don't hard-wrap prose or list items at 72 or 80 columns. Line breaks go between paragraphs, headings, lists, and code blocks. The 72-character limit binds only subjects and titles.

**Plain words.** These read as machine-written whatever surrounds them, so leave them out:

- Stock phrasing: delve, tapestry, testament to, underscores, showcase, seamless, robust, elevate, leverage (say "use"), crucial, pivotal, foster, "it's worth noting," "here's the thing," "it's not just X, it's Y."
- Pseudo-clefts: "What makes this hard is…," "The reason this works is that…," "Where it gets interesting is…" Start the sentence at the claim. A reverse cleft ("That's why the retry never fired.") is fine.
- Trailing -ing clauses that add a vague consequence: "…, ensuring consistency," "…, highlighting the need for." Cut them or state the actual consequence.
- Filler: "in order to," "due to the fact that," "it is important to note that."
- Fancy stand-ins for "is" and "has": "serves as," "boasts," "represents."
- Em dashes and en dashes. Use a period, a comma, a colon, or parentheses.
- Curly quotes and the single-character ellipsis. Use straight quotes and three periods.
- Bold for emphasis, and bold labels at the start of list items.

**One name per thing.** Once it's "the importer," it stays "the importer," not "the sync job" two sentences later.

**Short by default.** Assume the first draft is too long. Cut anything that says what the diff, the template, or the previous sentence already says.

## Handing the text back

Return the finished text to the skill that called this one. That skill adds any trailers and decides whether anything pauses for review. Show the draft to the user only when they asked to see it first.
