#!/usr/bin/env python3
"""Pick Facebook posts that fit each gift-tip category on /vanocni-darky/.

Categories and their keywords live in `_data/gift_categories.json` (the page
reads the same file for headings and text). A keyword matches at the start of a
word, without diacritics and case ("detektivk" matches "Detektivky"); a keyword
ending with a space must be a whole word ("hry "). Each post goes to the
category with the most matching keywords, ties to the one listed first, and each
category keeps its newest posts.

Used by scripts/fetch_facebook.py. To review the picks by hand:

    python3 scripts/gift_tips.py                  # posts in _data/facebook.json
    python3 scripts/gift_tips.py "Text příspěvku" # how one text is scored
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES_FILE = ROOT / "_data" / "gift_categories.json"

PER_CATEGORY = 3          # posts shown under each tip
MAX_AGE_DAYS = 365        # older posts are not suggested


def normalize(text: str) -> str:
    """Lower case, no diacritics, words separated by single spaces, padded."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " " + " ".join(re.sub(r"[^0-9a-z]+", " ", text).split()) + " "


def load_categories(path: Path = CATEGORIES_FILE) -> list[dict]:
    cats = json.loads(path.read_text(encoding="utf-8"))
    for c in cats:
        c["_patterns"] = []
        for kw in c["keywords"]:
            whole = kw.endswith(" ")
            c["_patterns"].append(normalize(kw).rstrip() + (" " if whole else ""))
    return cats


def score(text: str, cats: list[dict]) -> dict[str, list[str]]:
    """Keywords of each category found in the text."""
    norm = normalize(text)
    hits = {}
    for c in cats:
        found = [p.strip() for p in c["_patterns"] if p in norm]
        if found:
            hits[c["id"]] = found
    return hits


def classify(text: str, cats: list[dict]) -> str | None:
    hits = score(text, cats)
    if not hits:
        return None
    order = [c["id"] for c in cats]
    return max(hits, key=lambda cid: (len(hits[cid]), -order.index(cid)))


def pick(posts: list[dict], cats: list[dict], now: datetime | None = None) -> dict[str, list[str]]:
    """posts: dicts with id, text, iso (ISO 8601) and has_image.
    Returns {category id: [post ids, newest first]}; every post is used at most once."""
    now = now or datetime.now(timezone.utc)
    oldest = now - timedelta(days=MAX_AGE_DAYS)
    picks: dict[str, list[str]] = {c["id"]: [] for c in cats}
    for p in sorted(posts, key=lambda p: p["iso"], reverse=True):
        if not p.get("has_image") or datetime.fromisoformat(p["iso"]) < oldest:
            continue
        cid = classify(p.get("text", ""), cats)
        if cid and len(picks[cid]) < PER_CATEGORY:
            picks[cid].append(p["id"])
    return picks


def main(argv: list[str]) -> int:
    cats = load_categories()
    if argv and not argv[0].endswith(".json"):
        text = " ".join(argv)
        print(json.dumps(score(text, cats), ensure_ascii=False), "->", classify(text, cats))
        return 0
    data = json.loads(Path(argv[0] if argv else ROOT / "_data" / "facebook.json").read_text(encoding="utf-8"))
    pool = data.get("posts", []) + [p for ps in (data.get("tips") or {}).values() for p in ps]
    seen, posts = set(), []
    for p in pool:
        if p["id"] not in seen:
            seen.add(p["id"])
            posts.append({"id": p["id"], "iso": p["iso"], "has_image": bool(p.get("cover")),
                          "text": " ".join(filter(None, [p.get("text"), (p.get("link") or {}).get("title")]))})
    by_id = {p["id"]: p for p in posts}
    for cid, ids in pick(posts, cats).items():
        print(f"{cid}:")
        for i in ids:
            print(f"   {by_id[i]['iso'][:10]}  {by_id[i]['text'][:70]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
