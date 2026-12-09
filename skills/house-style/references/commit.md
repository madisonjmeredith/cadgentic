# Commit

A git commit message: a subject and an optional body, with no trailers. The `cadgentic:commit` skill adds the co-author trailer and any ticket prefix.

## Subject

- Imperative mood: "Add," "Fix," "Stop," "Rename," never "Added" or "Fixes."
- One line, 72 characters or fewer, no trailing period.
- Clarity first. Someone skimming `git log --oneline` should be able to tell what the commit did. A vague subject ("Update error handling in payment processor") gets sharper and more direct ("Stop swallowing payment errors"). A clear one stays as it is.

## Body

Skip the body when the change is trivial (a typo, a version bump, a one-liner). Otherwise:

- **Why, not what.** The diff shows what changed. The body says what went wrong, what the change does about it, and why this approach.
- **Cause and effect, mechanism first.** "The subtotal double-counted the discount when a coupon was removed. Recompute from the line items instead."
- **Include** the reason for the change, constraints from outside the code (a client decision, a ticket, a browser bug, an API quirk), an approach that was tried and dropped, and any known gap left behind.
- **Leave out** anything the diff or its code comments already show. Don't walk through the change file by file.
- **Short by default.** One or two sentences is common. A longer body is fine when the outside context is long, like reasoning that would otherwise have been a paragraph-long code comment, as long as each sentence says something the diff can't.

## Lists and other structure

A commit message is plain text: `git log` prints it as written, and GitHub shows it preformatted. Use only structure that reads correctly as literal characters.

**Use a real list when the message covers several parallel things:** two causes that together produced a bug, the parts a change touches, steps that have to happen in order. A sentence that announces a count ("Two things caused this.") ends on a colon and enumerates.

- Two or three short items go inline: "The old price survived the import for two reasons: (1) the cache key never included the store, and (2) the purge only ran on product saves."
- Longer items go in a list after a lead-in line that ends with a colon. Use `1. ` when the order matters, the lead-in names a count, or the items are reasons or causes, and `- ` otherwise.
- Four or more items in a sentence, or items with their own commas, become a list.
- One level deep, one item per line, with a blank line before and after the list.
- Never a list that walks through the diff. If a list runs past five or six items, the commit is probably too big.

Besides lists, use only these:

- Blank lines between paragraphs.
- An exact error string or command on its own line, indented four spaces.
- Backticks around an identifier where a bare name would be ambiguous.
- Bare URLs and `#123` references. Use a closing keyword (`Fixes #123`) only when the user or the ticket asked for one, since it closes the issue when the commit lands.

No Markdown headings, bold, italics, links, tables, or fenced code blocks: they show up as literal punctuation.

## Examples

```
Fix cart total when a coupon is removed

The subtotal kept the discount after the coupon came off. Recompute it from the line items instead of adjusting the stored total.
```

```
Stop the importer from retrying unrecoverable rows

A row that failed validation failed the same way on every retry, so the queue spent most of its budget re-running the same rows:

- Validation failures now go straight to the dead-letter table instead of back on the queue.
- Retries are capped at three for failures worth retrying (timeouts, 502s from the pricing API).
- The backoff starts at 5 seconds rather than 500ms, which is what the API's rate limit wants.
```
