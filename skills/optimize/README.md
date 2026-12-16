# optimize

`optimize` shrinks SVGs with SVGO 4 and JPEG, PNG, WebP, and AVIF images with sharp. Claude runs it on its own whenever an SVG or image it's handling goes into a repo, a template, a CMS, or your hands. Run it yourself for a whole change:

```text
/cadgentic:optimize
/cadgentic:optimize main
```

With no base it covers the working tree. A base ref covers everything since the branch left it. It skips `node_modules/`, `vendor/`, `dist/`, Magento's `pub/static/`, and `generated/`.

SVGs keep their sprites, IDs, `viewBox`, `<title>`, `role`, and `aria-*` attributes, since sprites, CSS, JavaScript, and screen readers depend on them. If SVGO's output would lose one, the original stays. A repo's own SVGO config wins over Cadgentic's.

Images keep their format and filename. Each one gets its EXIF rotation applied and its metadata stripped, and camera GPS always goes. Uploads to a CDN that re-encodes images (Shopify Files, Prismic, Cloudinary) get gentler compression. An image over 5 megapixels gets flagged for scaling, which Claude decides on by where it's shown.

The first image run installs sharp into the plugin's data folder, which needs Node 20.9 or later and npm.
