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
`scripts/fetch_facebook.py` reads the latest 12 posts of the Page through the Graph API,
downloads their photos to `assets/fb/` (Facebook's image links expire) and writes
`_data/facebook.json`. Neither is committed; they are created at build time.

`.github/workflows/pages.yml` runs that script, builds with Jekyll and deploys to GitHub
Pages on every push to `master`, every two hours during the day, and on demand
(Actions > Build and deploy knihkupka.cz > Run workflow). If Facebook cannot be reached,
the site is still published with the last saved posts and the run is marked failed, so
GitHub e-mails a warning.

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
