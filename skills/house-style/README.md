# house-style

`house-style` writes the words for Cadgentic's other skills: commit messages, pull requests and their comments, issues, Jira tickets, handoffs and replies, docs, and worklog descriptions. You don't run it. The skills that write something hand the prose to it unless you've set a skill of your own.

The style is plain, specific, and professional, since people read it in `git log`, pull request lists, and Jira long after the conversation that produced it is gone. It invents nothing. Every claim traces back to the diff, the code, the ticket, output that was actually seen, or something you said.

## Writing in your own voice

A skill of your own can take over the writing. Set any of these to the skill's name with `/plugin configure cadgentic@cadgentic`:

- Voice skill (`voice_skill`) for commits, pull requests, issues, and docs.
- Jira voice skill (`jira_voice_skill`) for Jira tickets.
- Worklog voice skill (`worklog_voice_skill`) for worklog descriptions.
- Handoff skill (`handoff_skill`) for the handoff and the answers [resolve](../resolve/README.md) drafts. This one replaces [handoff](../handoff/README.md) whole, not just its words.

Voice label (`voice_label`) ends the Claude Code line on what your voice skills wrote, as in "in Sam's voice." The [qa](../qa/README.md) comment always uses the house style, since it reports a check an agent ran.
