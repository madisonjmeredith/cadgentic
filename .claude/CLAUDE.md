# cadgentic

A Claude Code plugin. This repo is both the marketplace (`.claude-plugin/marketplace.json`, source `./`) and the plugin.

## Commands

```sh
claude plugin validate --strict .
node --test tests/    # installs sharp into a temp folder; CADGENTIC_DEPS points it at another
python3 -m unittest discover -s tests -p 'test_*.py'    # the hook
```

## Constraints

- The repo is public. Keep names, emails, home-folder paths, employers, clients and ticket keys out of every file and commit; examples use `example.test`, `ABC-123` and `owner/repo`.
- Settings live in `userConfig` in `plugin.json`. Skills read them as `${user_config.<key>}`, which Claude Code substitutes with the saved value or the default, so an empty default reaches the skill as an empty string.
- Skill text finds its own files with `${CLAUDE_SKILL_DIR}` and persistent installs with `${CLAUDE_PLUGIN_DATA}`. Neither is set in the Bash tool's environment, so they only work written into a skill's Markdown.
- Skills and agents are namespaced when one calls another: `cadgentic:commit`, `cadgentic:comment-pruner`.
- Bump `version` in `plugin.json` for any change users should get. Installed copies stay on the old version until it changes.
