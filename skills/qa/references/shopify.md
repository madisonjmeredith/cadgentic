# Shopify themes

Where a Shopify theme's work is reviewed, how to tell it landed, and what to compare it with. The project's notes and a calling skill win wherever they say otherwise.

## Where it's reviewed

- **A preview theme for the pull request.** Some setups push each pull request to an unpublished theme of its own, with a check on the pull request whose name says preview. The theme is named after the branch, and the project's notes or that check's log say exactly how. Look up its ID from the repo root:

  ```bash
  shopify theme list --json 2>/dev/null | sed '/^[]}]/q' | jq -r '(.themes? // .)[] | select(.name == "<theme name>") | .id'
  ```

  Newer CLIs put the list under a `themes` key and older ones print a bare array, and the command reads either one. The `sed` drops anything the CLI prints after the JSON. Add `--store <store>`, or `-e <environment>` for one in `shopify.theme.toml`, when the CLI doesn't know which store. The URL is the storefront's public domain with `?preview_theme_id=<id>`.
- **An unpublished theme the branch gets merged into**, such as a redesign: the project's notes name the theme. The URL takes the same form, with that theme's ID.
- **The published theme**, when the work deploys to it (a store that hasn't launched yet, or the live store after a release): the public domain with no theme ID.

The public domain comes from the project's notes. Without one, use `<store>.myshopify.com` from `shopify.theme.toml`, and say so in the report.

## Whether it landed

- A preview theme: the pull request's preview check passed on the branch's newest commit (`gh pr checks <n> --json name,workflow,bucket`).
- A theme a workflow deploys from a branch (an unpublished theme the branch is merged into, or the published one): the newest run of that workflow on that branch succeeded, on a commit that contains the work's newest commit, as step 3 of the skill shows.

## The storefront password

A final URL ending in `/password` means the storefront is locked.

## The build marker

- A preview or other unpublished theme: `Shopify.theme.id` equal to its ID.
- The published theme: `Shopify.theme.role` equal to `main`.

## Without the change

- A preview theme: the same URLs without `preview_theme_id`, which serve the published theme.
- The published theme after a deploy: a backup of it, when the deploy made one before it pushed. The project's notes or the run's log name it. Use its `preview_theme_id`.
- An unpublished theme with nothing published to compare against: there's none.

## Which pages render a change

- A section: the templates and section groups that use it, `grep -l '"type": "<section>"' templates/*.json sections/*.json`. A section in a group like `sections/header-group.json` renders on every page.
- A snippet: the sections, snippets, and layouts that render it (`grep -rlE "(render|include) '<snippet>'" sections snippets layout`), then the templates that use those.
- A product, collection, or article page needs a real handle. Follow a link from a collection or blog page instead of guessing one.

## Admin screens

For a screenshot of something the change added in the admin. `<handle>` is the `store` value in `shopify.theme.toml` without `.myshopify.com`.

- **A section's or block's settings:** the theme editor for the theme under review, on a page that renders the section: `https://admin.shopify.com/store/<handle>/themes/<theme id>/editor?previewPath=<path>`. Click the section in the sidebar to open its settings.
- **A theme setting** from `config/settings_schema.json`: the same editor, then Theme settings in the sidebar and the setting's group.
- **A metafield definition:** `https://admin.shopify.com/store/<handle>/settings/custom_data/<owner>/metafields`, with `product`, `collection`, or whichever resource owns it.
