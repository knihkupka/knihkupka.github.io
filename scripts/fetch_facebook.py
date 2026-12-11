#!/usr/bin/env python3
"""Fetch the latest posts of the Knihkupka Facebook Page for the website.

Writes `_data/facebook.json` (rendered by Jekyll in index.html) and downloads
every image it references to `assets/fb/`, resized to WebP, because Facebook's
CDN links expire after a few days. It also picks older posts that fit the gift
tips on /vanocni-darky/ (see scripts/gift_tips.py) and stores them under "tips".

Token: env FB_PAGE_TOKEN, or the file written by scripts/facebook_token.py
(~/.config/knihkupka/fb-page-token). Needs Pillow (pip install Pillow).

Exit codes: 0 ok, 2 Facebook/API error (the previous snapshot is left untouched).
"""
from __future__ import annotations

import html
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageOps

import gift_tips

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "_data" / "facebook.json"
IMG_DIR = ROOT / "assets" / "fb"
IMG_URL = "/assets/fb/"

GRAPH = "https://graph.facebook.com/" + os.environ.get("FB_GRAPH_VERSION", "v27.0")
PAGE_ID = os.environ.get("FB_PAGE_ID", "114349938298748")
TOKEN_FILE = Path(os.environ.get("FB_PAGE_TOKEN_FILE", "~/.config/knihkupka/fb-page-token")).expanduser()

POSTS_SHOWN = 12        # 4 x 3 on a laptop, 3 x 4 at 720px, 2 x 6 on a phone
TIP_POOL = 100          # recent posts searched for gift tips
PAGE_SIZE = 25
PHOTOS_PER_POST = 12    # album photos kept for the in-page viewer
CARD_WIDTH = 640        # grid card image (shown at ~300 css px)
LARGE_EDGE = 1400       # viewer image, longest edge
TZ = ZoneInfo("Europe/Prague")

MONTHS = ["ledna", "února", "března", "dubna", "května", "června", "července",
          "srpna", "září", "října", "listopadu", "prosince"]
DEAD_LINK_TITLES = {"Obsah teď není dostupný", "This content isn't available right now",
                    "This content isn't available at the moment"}

SUB_LIMIT = 40          # Facebook caps subattachments; an album at the cap shows "40+"
FIELDS = ("id,created_time,message,permalink_url,status_type,"
          "attachments{media_type,type,title,description,unshimmed_url,url,"
          "media{image{src,width,height}},"
          "subattachments.limit(%d){type,media{image{src,width,height}}}}" % SUB_LIMIT)


class FacebookError(Exception):
    pass


def read_token() -> str:
    token = os.environ.get("FB_PAGE_TOKEN", "").strip()
    if not token and TOKEN_FILE.exists():
        token = TOKEN_FILE.read_text().strip()
    if not token:
        raise FacebookError("No Page token: set FB_PAGE_TOKEN or run scripts/facebook_token.py")
    return token


def graph(path: str, token: str, **params) -> dict:
    """GET a Graph API path. The token travels in a header, never in the URL or logs."""
    url = f"{GRAPH}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e).get("error", {})
        except Exception:
            err = {}
        hint = ""
        if err.get("code") == 190:
            hint = " -> the Page token is no longer valid; refresh it with scripts/facebook_token.py"
        raise FacebookError(f"Graph API {path}: HTTP {e.code} {err.get('message', '')}{hint}") from None
    except urllib.error.URLError as e:
        raise FacebookError(f"Graph API {path}: {e.reason}") from None


def download(src: str) -> Image.Image:
    req = urllib.request.Request(src, headers={"User-Agent": "knihkupka-site-build"})
    with urllib.request.urlopen(req, timeout=60) as r:
        img = Image.open(io.BytesIO(r.read()))
        img = ImageOps.exif_transpose(img)
        return img.convert("RGB")


def save_variant(img: Image.Image, name: str, *, width: int | None = None, edge: int | None = None) -> dict:
    path = IMG_DIR / name
    w, h = img.size
    scale = 1.0
    if width and w > width:
        scale = width / w
    if edge and max(w, h) > edge:
        scale = edge / max(w, h)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    if not path.exists():
        out = img.resize(size, Image.LANCZOS) if scale != 1.0 else img
        out.save(path, "WEBP", quality=80, method=6)
    return {"src": IMG_URL + name, "w": size[0], "h": size[1]}


def image_of(node: dict | None) -> dict | None:
    img = ((node or {}).get("media") or {}).get("image")
    return img if img and img.get("src") else None


def linkify(text: str) -> str:
    """Escape post text and turn bare URLs into links; newlines become <br>."""
    out, pos = [], 0
    for m in re.finditer(r"https?://[^\s<>\"']+[^\s<>\"'.,;:!?)]", text):
        out.append(html.escape(text[pos:m.start()]))
        url = m.group(0)
        shown = re.sub(r"^https?://(www\.)?", "", url)
        if len(shown) > 40:
            shown = shown[:38] + "…"
        out.append(f'<a href="{html.escape(url)}" rel="noopener" target="_blank">{html.escape(shown)}</a>')
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "<br>".join("".join(out).strip().split("\n"))


def czech_date(dt: datetime) -> str:
    return f"{dt.day}. {MONTHS[dt.month - 1]} {dt.year}"


def build_post(p: dict, max_photos: int = PHOTOS_PER_POST) -> dict | None:
    text = (p.get("message") or "").strip()
    atts = (p.get("attachments") or {}).get("data") or []
    att = atts[0] if atts else {}
    mtype = att.get("media_type") or ""
    kind = "status"
    sources: list[dict] = []          # original Facebook images, in order
    total = 0
    link = None

    if mtype == "album":
        kind = "album"
        subs = (att.get("subattachments") or {}).get("data") or []
        sources = [image_of(s) for s in subs if s.get("type") == "photo"]
        sources = [s for s in sources if s]
        total = len(subs)
    elif mtype == "photo":
        kind = "photo"
        sources = [image_of(att)] if image_of(att) else []
        total = len(sources)
    elif mtype == "video":
        kind = "video"
        sources = [image_of(att)] if image_of(att) else []
    elif mtype == "link":
        title = (att.get("title") or "").strip()
        url = att.get("unshimmed_url") or att.get("url") or ""
        if url and title not in DEAD_LINK_TITLES:
            kind = "link"
            host = urllib.parse.urlparse(url).hostname or ""
            link = {"url": url, "title": title, "host": re.sub(r"^www\.", "", host)}
            sources = [image_of(att)] if image_of(att) else []

    if not text and not sources and not link:
        return None

    created = datetime.strptime(p["created_time"], "%Y-%m-%dT%H:%M:%S%z").astimezone(TZ)
    pid = p["id"].split("_")[-1]
    photos, cover = [], None
    for i, src in enumerate(sources[:max_photos]):
        try:
            img = download(src["src"])
        except Exception as e:  # one broken image must not sink the build
            print(f"  ! image {pid}-{i}: {e}", file=sys.stderr)
            continue
        if cover is None:
            cover = save_variant(img, f"{pid}-{i}-card.webp", width=CARD_WIDTH)
        photos.append(save_variant(img, f"{pid}-{i}.webp", edge=LARGE_EDGE))

    return {
        "id": pid,
        "url": p.get("permalink_url") or f"https://www.facebook.com/{p['id']}",
        "kind": kind,
        "iso": created.isoformat(),
        "date": czech_date(created),
        "text": text,
        "html": linkify(text),
        "cover": cover,
        "photos": photos,
        "total": max(total, len(photos)),
        "more": total >= SUB_LIMIT,
        "link": link,
    }


def fetch_posts(token: str, count: int) -> list[dict]:
    """The newest `count` posts, page by page."""
    posts, after = [], None
    while len(posts) < count:
        params = {"fields": FIELDS, "limit": PAGE_SIZE}
        if after:
            params["after"] = after
        res = graph(f"{PAGE_ID}/posts", token, **params)
        posts += res.get("data", [])
        after = ((res.get("paging") or {}).get("cursors") or {}).get("after")
        if not res.get("data") or not after or "next" not in (res.get("paging") or {}):
            break
    return posts[:count]


def tip_view(p: dict) -> dict:
    """What gift_tips needs from a raw Graph post: its words and whether it has a picture."""
    att = (((p.get("attachments") or {}).get("data")) or [{}])[0]
    subs = (att.get("subattachments") or {}).get("data") or []
    created = datetime.strptime(p["created_time"], "%Y-%m-%dT%H:%M:%S%z")
    return {
        "id": p["id"].split("_")[-1],
        "iso": created.isoformat(),
        "text": " ".join(filter(None, [p.get("message"), att.get("title"), att.get("description")])),
        "has_image": bool(image_of(att) or any(image_of(s) for s in subs)),
    }


def main() -> int:
    try:
        token = read_token()
        page = graph(PAGE_ID, token, fields="name,username,link,followers_count")
        posts = fetch_posts(token, TIP_POOL)
    except FacebookError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for p in posts:
        if len(items) == POSTS_SHOWN:
            break
        item = build_post(p)
        if item:
            items.append(item)
            print(f"  {item['date']:>20}  {item['kind']:<6} {len(item['photos']):>2} img  {item['text'][:50]!r}")

    if not items:
        print("error: Facebook returned no usable posts; keeping the previous snapshot", file=sys.stderr)
        return 2

    # Gift tips: posts matching each category, with one picture each.
    cats = gift_tips.load_categories()
    picks = gift_tips.pick([tip_view(p) for p in posts], cats)
    built = {it["id"]: it for it in items}
    raw = {p["id"].split("_")[-1]: p for p in posts}
    tips = {}
    for cid, ids in picks.items():
        tips[cid] = []
        for pid in ids:
            item = built.get(pid) or build_post(raw[pid], max_photos=1)
            if item and item["cover"]:
                built[pid] = item
                tips[cid].append(item)
        print(f"  tips {cid:<12} {len(tips[cid])}")

    shown = items + [it for its in tips.values() for it in its]
    keep = {Path(ph["src"]).name for it in shown for ph in it["photos"]}
    keep |= {Path(it["cover"]["src"]).name for it in shown if it["cover"]}
    for f in IMG_DIR.glob("*.webp"):
        if f.name not in keep:
            f.unlink()

    username = page.get("username") or "knihkupka"
    data = {
        "fetched": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "page": {
            "name": page.get("name"),
            "url": f"https://www.facebook.com/{username}",
            "followers": page.get("followers_count"),
        },
        "posts": items,
        "tips": tips,
    }
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {len(items)} posts, {len(keep)} images -> {DATA_FILE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
