# prune-comments

`prune-comments` has a fresh agent judge the code comments a change adds. It deletes the ones that don't earn their place, cuts the rest to one line, and hands the removed reasoning back for the commit message. The agent never sees the conversation, because the session that wrote a comment is the worst judge of it: every reason it found still feels essential.

[commit](../commit/README.md) runs it on every commit that adds comments. Run it yourself on work that won't go through the commit skill:

```text
/cadgentic:prune-comments
/cadgentic:prune-comments main
```

With no base it checks the working tree. A base ref covers everything since the branch left it.
