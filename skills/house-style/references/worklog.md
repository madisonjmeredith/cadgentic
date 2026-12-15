# Worklog

The description on a Jira worklog: a line or two saying what the time went to. The `cadgentic:log-time` skill asks for a batch of them at once and posts them. Whoever reviews the time reads them, often the client, so each one names the work in plain terms, not the mechanics.

## What comes in

Each entry has a number, its ticket key and summary, and one of:

- **The user's own text.** Keep their words. Fix only the capitalization, the tense, a first-person subject, and the closing period. "i fixed the cart bug" becomes `Fixed the cart bug.` Don't reword, expand, or tidy it otherwise.
- **Evidence:** commit subjects or the user's ticket comments from the time logged, already narrowed to the main work. Summarize it, don't transcribe it. One commit or comment becomes one sentence about its intent. Several become one sentence about the work they add up to, not a sentence each. Churn (work in progress, fixups, review changes) folds into the work it was part of.
- **Only the ticket summary,** when there was no evidence. Describe the work the summary names, without claiming it's finished.

## What a description is

- Plain text on one line. No markdown, bullets, emoji, or line breaks.
- Past tense, starting with the verb, with no subject: `Fixed the cart bug.`, `Added the store locator page.`, `Looked into the slow product page.`
- Short. One sentence of a handful of words is the norm. Add a second short sentence only for a second piece of work, and never use a list.
- Ends with a period.
- Written for the client. Name the outcome: what was built, fixed, investigated, or deployed. Leave out file paths, function names, commit hashes, branch names, and ticket keys. Keep proper nouns and the technical terms a client would recognize, like a product, an app, or a page type.
- Nothing past the evidence. Don't claim more of the ticket than the evidence shows.

## Handing it back

Return one line per entry, in the order received, as `<number>: <description>`, and nothing else.
