# Adobe Commerce on cloud infrastructure

How to tell work landed on a Magento Cloud environment, and which pages render a change. The project's notes and a calling skill win wherever they say otherwise, and the notes give the environment's URL.

The work is usually reviewed on the `staging` environment. Its git remote is the one whose URL is on `magento.cloud` (`git remote -v`).

## Whether it landed

Two things have to hold: the environment's branch contains the work's newest commit, and the build that's live is newer than the commit that branch is at.

```bash
git fetch <cloud remote> staging
git merge-base --is-ancestor <the work's newest commit> <cloud remote>/staging
git show -s --format=%ct <cloud remote>/staging
curl -s '<URL>' | grep -o 'static/version[0-9]*' | head -1
```

The number after `version` is when the live build deployed its static files, in Unix time, and it has to be the later of the two. Give that `curl` the browser user agent from the skill's probe for whether the environment is locked, and add `-u '<user>:<password>'` when the notes list Basic Auth credentials for the host.

A 503, or an older build, means a deploy is still going. Look again every few minutes, and say so and stop if it hasn't landed after 30.

The `static/version` part of asset URLs comes from static content signing, which is on by default. If the page has none, ask whether the deploy landed.

## Which pages render a change

- A template, block, or layout file: the pages whose layout handle uses it. `catalog_product_view` is product pages, `catalog_category_view` category pages, `cms_index_index` the home page, and `checkout_cart_index` the cart.
- A product or category page needs a real URL. Follow a link from the home page or a category page instead of guessing one.

## Admin screens

For a screenshot of something the change added in the admin, like a config field from `etc/adminhtml/system.xml`. The admin's URL comes from the project's notes. Admin URLs carry a secret key by default, so a deep link may land on the dashboard. Give the checker the admin's URL and the click path, like `Stores › Configuration › Catalog › Catalog › Storefront`.
