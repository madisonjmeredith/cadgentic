# pull-request

`pull-request` opens a pull request on GitHub or Bitbucket, with an imperative title, a summary of why the change exists, and a test plan. On any other host it stops without pushing. It never merges.

```text
/cadgentic:pull-request
```

Before every push it runs [update-docs](../update-docs/README.md) over the commits going out. When the branch already has an open pull request, it pushes the new commits to that one instead of opening a second.

On a work project, the title starts with the ticket key from the branch name, like `[ABC-123]`. [commit](../commit/README.md) runs this skill on its own after each commit there.

## Settings

- Voice skill (`voice_skill`), empty by default: a skill of your own that writes the title and body in your voice instead of the house style.
- Voice label (`voice_label`), empty by default: ends the Claude Code line on a pull request your voice skill wrote, as in "in Sam's voice."
- Pull request reviewer (`pr_reviewer`), empty by default: the GitHub user or team to request on a work pull request into a protected branch. Bitbucket pull requests never get a reviewer.
