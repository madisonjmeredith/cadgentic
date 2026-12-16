# Repo

Markdown written for a repository: pull requests and comments on them, issues, READMEs, and other docs. It all renders, and it's all read by someone trying to get something done. The subject, body, and list rules in [commit.md](commit.md) apply here too, without its plain-text limits.

## Markdown

Use structure where it helps a reader find their place or copy something exactly:

- Headings in sentence case, with no emoji, and only as many as the document has real sections. A short issue needs none, and a pull request needs none beyond its template's.
- Fenced code blocks with a language tag for commands, config, and error output. Leave the `$` prompt off so the block pastes cleanly.
- Numbered lists for sequences someone follows in order, like setup steps or steps to reproduce. Nested lists are fine.
- Tables only for genuinely tabular reference, like settings and their defaults.
- No bold for emphasis, no bold-label bullets ("**Fast:** built on…"), no decorative emoji.

State steps, commands, and usage plainly, without hedging. Keep hedges for real uncertainty ("This probably breaks on Windows paths, but it hasn't been tried.").

## Pull requests

This drafts the text only. The `cadgentic:pull-request` skill owns the template, the title prefix, the base branch, the reviewer, the trailer, and creating the PR, so leave the trailer out.

- **Title:** the commit subject rules, describing the branch as a whole. On a squash-merge workflow the title becomes the commit on the base branch.
- **Keep the template's headings exactly:** `## Summary`, `## Test plan`, and `## Screenshots` for UI changes.
- **Summary:** why the branch exists, drawn from every commit on it, not just the last. Don't paste the commit messages back in. One to three bullets, or a short paragraph when the reasons are one connected story.
- **Test plan:** imperative checkboxes. List only checks that were actually run or that a reviewer should run, and never describe a check as done unless it was.

## Pull request comments

The skill that asks for one posts it and owns its frame (the opening heading, section headings, and trailer).

- It's a record, so lead with the verdict or decision, then the details. Sections go under headings, never bold labels.
- State checklist items and options plainly. Sentences are for what was seen, why something couldn't be checked, and what a decision turned on.
- Record what was asked and what was decided. Don't attribute a choice to the user unless they made it.

## Issues

This drafts the text only. The `cadgentic:issue` skill owns the target repo, the duplicate check, the template, labels, the trailer, and filing it.

- **Title:** a subject's limits (one line, 72 characters or fewer, no trailing period), naming the problem, since nothing has changed yet. A bug states the symptom ("Cart total ignores a removed coupon"). A feature request can be imperative ("Add a CSV export to the orders grid").
- **Use the repo's issue template** when `.github/ISSUE_TEMPLATE/` has one, keeping its headings and fields exactly.
- **A bug report without a template:** what happened, what was expected, and numbered steps to reproduce, with the error in a fenced block, verbatim. When neither the user nor the evidence says what should happen instead, leave the expectation out rather than picking one. Add the environment (browser, version, OS) only where it plausibly matters. A small bug is a sentence or two and the steps, with no headings.
- **Label a suspected cause as one** ("I suspect the cache key doesn't include the locale."). State a cause flatly only once it's confirmed.
- **A feature request leads with the problem, then the proposal.** On someone else's project, offer it ("Would you be open to a PR that adds…?") and concede an obvious objection first.
- **Repro steps are where invention does the most damage.** List only steps that were actually run or that the user described, and versions only from a lockfile, real output, or the user.

## Jira tickets

This drafts the text only. The `cadgentic:ticket` skill owns the project, the duplicate check, the estimate, the screenshot, the tag, the trailer, and filing it, and it sets the shape the text comes back in.

The readers are a project manager and a client, not developers. The manager reads the ticket first and sends the client the part above the rule, so the client can approve the hours. A ticket that only affects developers goes to the developer first, but it's written the same way, ready to pass on.

- **Title:** a subject's limits, naming what's wrong or what would improve the way a customer or the client would see it.
- **Above the rule:** what happens now, from the side of whoever it affects, then why it's worth fixing (who it affects, what it costs them, what happens if it's left), then the fix in plain terms. No file paths, code, or jargon. A list helps when there are several reasons.
- **Make the case with specifics from the evidence, not adjectives.** Invent nothing holds in full: no traffic, revenue, conversion, or counts of people affected unless they were measured. A general fact is fine framed as general, never as a measurement of this site.
- **Below the rule:** the developer notes, held to the issue rules above: the locations, only steps that were actually run, what was only read in the code, a suspected cause labeled as one, and the fix after a `To fix it:` line.
- **No headings, greeting, or sign-off,** and no line saying who found it or which ticket it came from. The tag and the link already say so.
- **A comment on a ticket that already covers the finding** says it turned up again, naming the ticket whose work it turned up in by key when there is one, then adds only what the ticket doesn't already say: plain language first, then any new locations or steps, held to the issue rules. No title, estimate, or rule, and don't restate the ticket.

## Jira handoffs and replies

This drafts the text only. The `cadgentic:handoff` skill owns the tag, the trailer, the hours, and posting, and it sets the shape the text comes back in.

The reader is the ticket's reporter, often a project manager, who checks the work or passes the answer on to the client. They're short notes: say the thing, then stop. No headings, greeting, sign-off, or summary at the end.

**A handoff** says the work is ready to review:

- **The first line** says where it's ready, naming the environment: "This is ready for review on staging:" A later round says what happened instead, like "This has been updated on staging:" or "This has been fixed on staging:"
- **One line per change** the reviewer can check, in the ticket's own terms and written for the person checking the page. No file names, branches, functions, or commit hashes. Merge commits that add up to one change, and leave out refactors, fixups, and docs. When it's one change, make it the sentence and skip the list. When the ticket is a list of feedback, answer it in the reporter's order.
- **The page to check** as a full URL, so a theme ID or other query string stays visible.
- **A screenshot** goes under the change or the link it shows. When there are several, or one needs explaining, each gets a one-line lead-in ending in a colon on the line above it (`Theme settings:`).
- **A note only when the reviewer would do something different for reading it:** what it takes to see the change (a customer tag, an item in the cart, a signed-in account), behavior they'd otherwise take for a bug, a change that reaches further or less far than the ticket asked, or where the client can now edit something themselves. An answer to a question in the feedback goes in a sentence or two after the link.
- **Steps going live needs** go after everything else, under the `Deployment notes:` line, as a list.

Leave out how it was built, what was tried, what was tested, and what turned up along the way. Those are in the commits and the pull request.

**A reply** answers what was asked:

- **Start at the answer.** Don't restate the question.
- **Several questions** are answered in the order asked, each as its own paragraph starting with a short label and a colon ("Regular audits: Yes, ...").
- **Hours** are a range in plain hours that says what it covers ("I'd estimate 2-3 hours, including QA and deployment."). Split it only by the parts the client can choose between, never by task. With several parts, give each its range and then the total.
- **Questions for the client** only when the answer changes the work or the hours and there's no sensible default. Otherwise state the default as an assumption.
- **The client** is "the client," in the third person, since the reporter passes the reply on.
- **Figures** come from the checks, exactly as measured.
- **Something noticed beyond the ask** goes in only when the client would act on it. Mention it, and don't ask them to decide on it.
- **Hedge what isn't certain** and nothing else.

## READMEs and other docs

The reader is trying to get the project running or use it.

- **Open by saying what it is:** one or two plain sentences on what the project does and who it's for. No "Welcome to…" and no feature pitch.
- **The usual order**, keeping only the parts with something real to say: what it is, requirements, setup, usage, configuration, how it works, known issues.
- **"How it works"** explains the one or two non-obvious design decisions and why they went that way.
- **Present tense, current state.** History belongs in commits, so no "now supports," "recently added," or "updated to use."
- **Address the reader as "you."**
- **Verify before documenting.** Every command, script name, flag, environment variable, path, and version comes from the repo itself (a manifest, a Makefile, `.env.example`, the config) or from running it. If a step can't be confirmed, leave it out and tell the user what's missing.
- **Editing an existing doc:** change what the task needs, match the file's structure and heading style, and fix anything stale in the section you're touching. Don't rewrite the rest.
