---
name: optimize-svg
description: Optimize SVGs with SVGO 4, keeping sprites, IDs, viewBox, <title>, role, and aria attributes. Use it without being asked whenever an SVG you're handling goes somewhere, whether it's added to or changed in a repo, pasted inline into a template, uploaded to a CMS or other service, or handed to the user as a file. /optimize-svg for the working tree, /optimize-svg <base-ref> for a whole branch.
---

# Optimize SVG

## When to run it

Run it without asking whenever an SVG you're handling is about to go somewhere:

- **Added to or changed in a repo:** optimize the file in place.
- **Pasted inline** into a template (a Shopify `snippets/icon-*.liquid`, a `.phtml` or Blade template, JSX): copy the source to the scratchpad, optimize the copy, and paste the result.
- **Uploaded** to a CMS or other service (Prismic, Shopify Files, WordPress media): optimize a scratchpad copy and upload that.
- **Handed to the user** as a file: give them the optimized copy.

Outside a git repo (`~/Downloads`, a design export), always work on a scratchpad copy. The script rewrites files in place, and nothing else holds the original.

Skip it when you only read an SVG without passing it on, and for third-party files under `node_modules/`, `vendor/`, or `dist/`.

## 1. Run the script

```bash
${CLAUDE_SKILL_DIR}/optimize-svg.sh                  # in a repo: working tree vs HEAD, plus untracked files
${CLAUDE_SKILL_DIR}/optimize-svg.sh main             # in a repo: everything since the branch left main
${CLAUDE_SKILL_DIR}/optimize-svg.sh --files a.svg    # specific files, in a repo or not
```

Pass a base ref only when the user gave one. Without `--files`, the script finds added and modified `.svg` files and skips `node_modules/`, `vendor/`, `dist/`, Magento's `pub/static/` and `generated/`, and `.min.svg` files. It rewrites each file in place and re-stages any that were already staged.

If the repo has an `svgo.config.mjs`, `.js`, or `.cjs` at its root, the script uses that config, and the repo's own SVGO if it's installed. Otherwise it uses the `svgo` on your PATH with `svgo.config.mjs` from this folder, and falls back to SVGO 4 through npx if there isn't one.

## 2. Read the output

There's one line per file:

- `optimized`: rewritten, with the before and after sizes.
- `unchanged`: SVGO couldn't make it any smaller.
- `kept`: SVGO's output lost a `viewBox`, `<title>`, `<symbol>`, `id`, `role`, or `aria-*` attribute, so the original stays. Sprites, CSS, JavaScript, and screen readers depend on those. Tell the user which file it was and what got dropped, and don't hand-edit around it.
- `skipped`: the file holds Liquid, Blade, or PHP tags, which SVGO can't parse.
- `failed`: SVGO couldn't parse the file, so it's untouched. Mention it.

## 3. Finish up

Tell the user in a line how many files were optimized and how many bytes that saved, and list any `kept`, `skipped`, or `failed` files. When the run was part of other work, put that line in your report on the work rather than a separate message.

## Why the config overrides SVGO's defaults

These were found by testing SVGO 4.1's defaults on real-world exports:

- **`cleanupIds` off:** it renames and drops IDs that something outside the file references: sprite symbols, CSS and JavaScript hooks, and an `aria-labelledby` that points at a `<title>`. Its minified IDs (`a`, `b`) also collide when two inline SVGs share a page.
- **`removeHiddenElems` off:** it deletes every `<symbol>` the file doesn't use itself, which empties an icon sprite completely. It also removes `opacity="0"` elements that an animation fades in.
- **`keepRoleAttr` on:** SVGO strips `role="img"` by default.

If an SVG still comes out broken, fix the config here rather than leaving the file unoptimized.
