# knihkupka.cz

One-page website of Knihkupka, knihkupectví v Novém Strašecí, following the brandbook
(Kateřina Hulmanová, 2025): Literata + Barlow Light, Lékořicová `#240F0A`, Teplá žlutá
`#E3A856`, Smetanová `#f7f1eb`, Béžová `#E6CCAF`, and the book-stack motif.

## How it works

- `index.html` – the page: cover, Facebook posts, about, opening hours and map.
- `_data/shop.yml` – address, phone, opening hours, operator details. Edit facts here;
  the table, the "open now" line and the search-engine data all read from it.
- `_includes/cover.svg`, `_includes/sprite.svg` – the brandbook cover, book stacks and
  icons, extracted from `brandbook.pdf` as vectors.
- `assets/css/site.css`, `assets/js/site.js` – styles; the open-now line (Prague time,
  Czech public holidays) and the in-page photo viewer.

### Facebook posts

Posts are rendered into the page itself, not through Facebook's iframe.
`scripts/fetch_facebook.py` reads up to the latest 100 posts of the Page through the Graph API,
shows the newest 12, downloads referenced photos to `assets/fb/` (Facebook's image links expire)
and writes `_data/facebook.json`. Neither is committed; they are created at build time.

The same run looks through the last 100 posts for gift tips on `/vanocni-darky/`:
`scripts/gift_tips.py` matches post texts against the keywords of each category in
`_data/gift_categories.json` (which also holds the headings and text shown on the page) and
keeps the three newest posts per category, under `"tips"` in `_data/facebook.json`.
Check what it would pick with `python3 scripts/gift_tips.py`, or how a single text scores
with `python3 scripts/gift_tips.py "Nová leporela pro nejmenší"`. To steer the picks, edit
the keywords.

`.github/workflows/pages.yml` runs that script, builds with Jekyll and deploys to GitHub
Pages on every push to `master`, every two hours during the day, and on demand
(Actions > Build and deploy knihkupka.cz > Run workflow). If Facebook cannot be reached,
the site is still published with the last saved posts and the run is marked failed, so
GitHub e-mails a warning.

### Search engines (SEO)

- Landing pages in `_pages/`: `vanocni-darky.md` (gift tips), `jak-k-nam-dojet.md` (region and
  D6, distance table), `en.md` (English). Questions in their `faq` front matter are shown on the
  page and sent as FAQPage data; `heading` sets an H1 different from the `<title>`.
- `_data/shop.yml`: `listed_name` must match Firmy.cz and Google Maps; `profiles` (sameAs),
  `area_served` and `assortment` feed the BookStore data; `google` is the Business Profile
  link shown next to the directions.
- `season`: the strip under the hero linking to a landing page; it hides itself after `until`.
- `special_hours`: holiday hours (single dates or ranges, optionally per weekday), shown on the
  page under `special_hours_title`, used by the "open now" line and sent to Google and Seznam.
  Each entry hides itself after its last day; see the comment in `_data/shop.yml`.
- `_config.yml`: paste the Google Search Console and Seznam Webmaster verification codes.
- IndexNow: after each push the workflow sends the sitemap URLs to Bing and Seznam.cz.
  The key is the `*.txt` file in the root; it is public by design.

## Facebook token

The build uses a **Page access token** for the Page "Knihkupectví v Novém Strašecí",
obtained through the Meta app "Knihkupectví Knihkupka" (ID 1405122130650481) with the
permissions `pages_show_list` and `pages_read_engagement`. It is stored as the
repository secret `FB_PAGE_TOKEN`, and locally in `~/.config/knihkupka/fb-page-token`.

A Page token made from a long-lived user token does not expire. It stops working if the
Page admin changes their Facebook password, loses admin rights, or removes the app. To
set or refresh it:

1. Logged in to Facebook, open <https://developers.facebook.com/tools/accesstoken/> and
   copy the **User Token** under "Knihkupectví Knihkupka".
2. Run `python3 scripts/facebook_token.py --from-clipboard --github`

The script exchanges the user token for the Page token, shows its expiry, and stores it
locally and as the GitHub secret. It never prints the token.
`python3 scripts/facebook_token.py --check` tests the saved token.

## Local preview

```sh
pip install Pillow
python3 scripts/fetch_facebook.py          # uses the locally saved token
podman run --rm -v "$PWD":/srv/site:Z -e GITHUB_WORKSPACE=/srv -e INPUT_SOURCE=site \
  -e INPUT_DESTINATION=site/_site ghcr.io/actions/jekyll-build-pages:v1.0.13
python3 -m http.server 4000 -d _site       # http://localhost:4000
```

The container is the same Jekyll build GitHub Pages uses.
