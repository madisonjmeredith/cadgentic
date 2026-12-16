# log-time

`log-time` posts Jira worklogs from one line of shorthand each. Put several lines after it to log a batch:

```text
/cadgentic:log-time
ABC-1 today 0.25 daily sync
ABC-123 today 1.5 fixed the cart bug
ABC-123 yesterday 3h from repo example-shop branch feature lookback 0 1
ABC-130 yesterday 2h from ticket
```

Claude never runs it on its own, only when you type it. It never asks before posting either, since you already wrote out exactly what to log. It shows each entry the way it read it, posts them all at once, and prints a summary with each worklog's ID. So read your lines before you send them. A post that times out isn't sent again because a second one could log the time twice.

If your team uses Tempo, its Jira sync picks the worklogs up and there's no Tempo token to set up.

## The shorthand

Each line is `<ticket> <date> <hours> [description] [lookback <back> [<ahead>]]`.

- A date is `YYYY-MM-DD`, `today`, `yesterday`, a weekday, or `last <weekday>` in your system's timezone.
- Hours are decimal or `Xh` and `Xm`. Each worklog starts at 9 am on its day.
- Lines starting with `#` are ignored. A line it can't parse is skipped and reported, and the rest of the batch still posts.

The description comes one of three ways:

1. Free text stays in your words. Only the tense, the capitalization, a first-person "I," and the closing period change.
2. `from ticket` is written from your own comments on the ticket that day. A line with no description gets this too.
3. `from repo <path>` is written from your commits that day on the repo's current branch, or on another with `branch <name>`. `branch feature` means `feature/<KEY>` with the line's ticket key. It keeps only the commits prefixed with that key (or the unprefixed ones when none are) and drops theme-sync commits. A repo is a path or a bare name it looks up in your project folders.

The two written from evidence describe the main work and leave out what came with it, like docs, tests, and cleanup. `lookback 1` adds the day before to what they read. `lookback 0 1` adds the day after, for work that ran past midnight.

## Settings

- Worklog voice skill (`worklog_voice_skill`), empty by default: a skill of your own that writes the descriptions in your voice. Without one, the house style keeps them short, past tense, and written for the client.
- Project folders (`project_folders`), empty by default: comma-separated folders, like `~/Projects`, to look up a repo given by name. Empty means `from repo` needs a path.
