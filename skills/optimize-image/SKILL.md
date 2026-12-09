---
name: optimize-image
description: Optimize JPEG, PNG, WebP, and AVIF images with sharp. Applies EXIF rotation, strips metadata (camera GPS always), flags oversized images for scaling, and recompresses in the same format, more gently for CDNs that re-encode anyway. Use it without being asked whenever a raster image you're handling goes somewhere, whether it's added to or changed in a repo, uploaded to a CMS or other service, or handed to the user as a file. /optimize-image for the working tree, /optimize-image <base-ref> for a whole branch.
---

# Optimize image

## When to run it

Run it without asking whenever a JPEG, PNG, WebP, or AVIF you're handling is about to go somewhere:

- **Added to or changed in a repo:** optimize the file in place.
- **Uploaded** to a CMS or other service: optimize a scratchpad copy and upload that.
- **Handed to the user** as a file: give them the optimized copy.

Outside a git repo (`~/Downloads`, a design export, a photo from a phone), always work on a scratchpad copy. The script rewrites files in place, and nothing else holds the original.

Skip it when you only read an image without passing it on, for third-party files under `node_modules/`, `vendor/`, or `dist/`, and for a photographer's file whose credit lives in its metadata. SVGs go through the `cadgentic:optimize-svg` skill instead.

## 1. Pick the destination

- **`served`** (the default) is for files served exactly as stored: a theme's `assets/` folder, images under a repo's `public/` or `static/`, email images, and files handed over for a site. These get the full treatment: palette PNGs, JPEGs at about quality 80.
- **`cdn`** is for uploads to a service that resizes and re-encodes images on delivery: Shopify Files and product media, Prismic (imgix), Cloudinary, Contentful, Sanity. Lossy compression here stacks with the CDN's own, so this only scales down very large images and re-saves at high quality, with PNGs kept lossless.

When you can't tell, use `served`.

## 2. Run the script

```bash
node ${CLAUDE_SKILL_DIR}/optimize-image.mjs --deps ${CLAUDE_PLUGIN_DATA}                         # in a repo: working tree vs HEAD, plus untracked files
node ${CLAUDE_SKILL_DIR}/optimize-image.mjs --deps ${CLAUDE_PLUGIN_DATA} main                    # in a repo: everything since the branch left main
node ${CLAUDE_SKILL_DIR}/optimize-image.mjs --deps ${CLAUDE_PLUGIN_DATA} --dest cdn --files a.jpg  # specific files, in a repo or not
```

Pass a base ref only when the user gave one. Without `--files`, the script finds added and modified images and skips `node_modules/`, `vendor/`, `dist/`, Magento's `pub/static/`, and `generated/`. It rewrites each file in place and re-stages any that were already staged. The first run installs sharp, pinned in this folder's `package.json`, into the plugin's data folder. That needs Node 20.9 or later and npm.

For every file it rewrites, it applies the EXIF rotation to the pixels, converts to sRGB, and drops all metadata. A file with GPS coordinates is always rewritten, even when that saves nothing. It never changes an image's format or filename, and it scales one down only when you pass `--max`.

Two more options:

- **`--max <px>`** caps the long edge. It works only with `--files`, so a whole-change run never shrinks a sprite sheet.
- **`--lossless`** keeps PNG, WebP, and AVIF lossless. Use it when a palette PNG shows banding in a smooth gradient.

## 3. Read the output

There's one line per file:

- `optimized`: rewritten, with the before and after sizes, plus the dimensions if it was scaled down and "GPS removed" if it had coordinates.
- `unchanged`: the result wasn't any smaller.
- `kept`: a lossy pass would save less than 10%, which isn't worth another generation of compression artifacts. The original stays.
- `skipped`: a GIF, an animated image, a HEIC, TIFF, or BMP (not web formats, so offer to convert one only if the user wants that), or a file whose contents don't match its extension.
- `failed`: sharp couldn't read the file, so it's untouched. Mention it.

A line that ends "large at WxH (N MP), so consider --max" is over 5 megapixels (16 for `cdn`). Decide whether to scale it:

- **A photo or other picture shown on a page:** rerun on that file with `--files` and `--max` set to twice the largest width it's displayed at. When you can't find that, use 2560 for `served` and 4000 for `cdn`.
- **A sprite sheet, a texture, or anything positioned by pixel offsets:** leave it. Scaling breaks every offset that points into it.

## 4. Finish up

Tell the user in a line how many files were optimized and how many bytes that saved, and list any `kept`, `skipped`, or `failed` files. When the run was part of other work, put that line in your report on the work rather than a separate message.

If an optimized image looks wrong, restore the original (`git checkout -- <file>` in a repo) and rerun on it with `--lossless`, or with a larger `--max`.
