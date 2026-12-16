---
name: optimize
description: Optimize SVGs with SVGO 4, and JPEG, PNG, WebP, and AVIF images with sharp. SVGs keep their sprites, IDs, viewBox, <title>, role, and aria attributes. Images get their EXIF rotation applied and their metadata stripped (camera GPS always), oversized ones get flagged for scaling, and each is recompressed in the same format, more gently for CDNs that re-encode anyway. Use it without being asked whenever an SVG or image you're handling goes somewhere, whether it's added to or changed in a repo, pasted inline into a template, uploaded to a CMS or other service, or handed to the user as a file. /optimize for the working tree, /optimize <base-ref> for a whole branch.
---

# Optimize SVGs and images

## When to run it

Run it without asking whenever an SVG, JPEG, PNG, WebP, or AVIF you're handling is about to go somewhere:

- **Added to or changed in a repo:** optimize the file in place.
- **Pasted inline** into a template, which only an SVG is (a Shopify `snippets/icon-*.liquid`, a `.phtml` or Blade template, JSX): copy the source to the scratchpad, optimize the copy, and paste the result.
- **Uploaded** to a CMS or other service (Prismic, Shopify Files, WordPress media): optimize a scratchpad copy and upload that.
- **Handed to the user** as a file: give them the optimized copy.

Outside a git repo (`~/Downloads`, a design export, a photo from a phone), always work on a scratchpad copy. The scripts rewrite files in place, and nothing else holds the original.

Skip it when you only read a file without passing it on, for third-party files under `node_modules/`, `vendor/`, or `dist/`, and for a photographer's file whose credit lives in its metadata.

## 1. Pick the image destination

SVGs have no destination to pick. For images:

- **`served`** (the default) is for files served exactly as stored: a theme's `assets/` folder, images under a repo's `public/` or `static/`, email images, and files handed over for a site. These get the full treatment: palette PNGs, JPEGs at about quality 80.
- **`cdn`** is for uploads to a service that resizes and re-encodes images on delivery: Shopify Files and product media, Prismic (imgix), Cloudinary, Contentful, Sanity. Lossy compression here stacks with the CDN's own, so this only scales down very large images and re-saves at high quality, with PNGs kept lossless.

When you can't tell, use `served`.

## 2. Run the scripts

There's one script for SVGs and one for images. In a repo, run both. Each finds only its own file types, so they never touch the same file:

```bash
${CLAUDE_SKILL_DIR}/optimize-svg.sh                                          # SVGs: working tree vs HEAD, plus untracked files
node ${CLAUDE_SKILL_DIR}/optimize-image.mjs --deps ${CLAUDE_PLUGIN_DATA}     # images: the same
${CLAUDE_SKILL_DIR}/optimize-svg.sh main                                     # SVGs: everything since the branch left main
node ${CLAUDE_SKILL_DIR}/optimize-image.mjs --deps ${CLAUDE_PLUGIN_DATA} main
```

Pass a base ref only when the user gave one. For specific files, in a repo or not, send each to the script for its type with `--files`:

```bash
${CLAUDE_SKILL_DIR}/optimize-svg.sh --files a.svg
node ${CLAUDE_SKILL_DIR}/optimize-image.mjs --deps ${CLAUDE_PLUGIN_DATA} --dest cdn --files a.jpg
```

Without `--files`, both skip `node_modules/`, `vendor/`, `dist/`, Magento's `pub/static/`, and `generated/`, and the SVG script skips `.min.svg` files too. Both rewrite each file in place and re-stage any that were already staged.

**SVGs:** if the repo has an `svgo.config.mjs`, `.js`, or `.cjs` at its root, the script uses that config, and the repo's own SVGO if it's installed. Otherwise it uses the `svgo` on your PATH with `svgo.config.mjs` from this folder, and falls back to SVGO 4 through npx if there isn't one.

**Images:** the first run installs sharp, pinned in this folder's `package.json`, into the plugin's data folder. That needs Node 20.9 or later and npm. For every file it rewrites, it applies the EXIF rotation to the pixels, converts to sRGB, and drops all metadata. A file with GPS coordinates is always rewritten, even when that saves nothing. It never changes an image's format or filename, and it scales one down only when you pass `--max`. Two more options:

- **`--max <px>`** caps the long edge. It works only with `--files`, so a whole-change run never shrinks a sprite sheet.
- **`--lossless`** keeps PNG, WebP, and AVIF lossless. Use it when a palette PNG shows banding in a smooth gradient.

## 3. Read the output

There's one line per file. Both scripts print `optimized` for a rewritten file, with the before and after sizes, and `failed` for a file they couldn't parse or read, which stays untouched. Mention a failure. The other lines mean different things for each type.

For an SVG:

- `unchanged`: SVGO couldn't make it any smaller.
- `kept`: SVGO's output lost a `viewBox`, `<title>`, `<symbol>`, `id`, `role`, or `aria-*` attribute, so the original stays. Sprites, CSS, JavaScript, and screen readers depend on those. Tell the user which file it was and what got dropped, and don't hand-edit around it.
- `skipped`: the file holds Liquid, Blade, or PHP tags, which SVGO can't parse.

For an image:

- `optimized` also gives the dimensions if it was scaled down, and "GPS removed" if it had coordinates.
- `unchanged`: the result wasn't any smaller.
- `kept`: a lossy pass would save less than 10%, which isn't worth another generation of compression artifacts. The original stays.
- `skipped`: a GIF, an animated image, a HEIC, TIFF, or BMP (not web formats, so offer to convert one only if the user wants that), or a file whose contents don't match its extension.

An image line that ends "large at WxH (N MP), so consider --max" is over 5 megapixels (16 for `cdn`). Decide whether to scale it:

- **A photo or other picture shown on a page:** rerun on that file with `--files` and `--max` set to twice the largest width it's displayed at. When you can't find that, use 2560 for `served` and 4000 for `cdn`.
- **A sprite sheet, a texture, or anything positioned by pixel offsets:** leave it. Scaling breaks every offset that points into it.

## 4. Finish up

Tell the user in a line how many files were optimized and how many bytes that saved, and list any `kept`, `skipped`, or `failed` files. When the run was part of other work, put that line in your report on the work rather than a separate message.

If an optimized image looks wrong, restore the original (`git checkout -- <file>` in a repo) and rerun on it with `--lossless`, or with a larger `--max`. If an SVG comes out broken, fix the config here rather than leaving the file unoptimized.

## Why the SVGO config overrides SVGO's defaults

These were found by testing SVGO 4.1's defaults on real-world exports:

- **`cleanupIds` off:** it renames and drops IDs that something outside the file references: sprite symbols, CSS and JavaScript hooks, and an `aria-labelledby` that points at a `<title>`. Its minified IDs (`a`, `b`) also collide when two inline SVGs share a page.
- **`removeHiddenElems` off:** it deletes every `<symbol>` the file doesn't use itself, which empties an icon sprite completely. It also removes `opacity="0"` elements that an animation fades in.
- **`keepRoleAttr` on:** SVGO strips `role="img"` by default.
