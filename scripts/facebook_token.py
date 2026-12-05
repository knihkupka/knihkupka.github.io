#!/usr/bin/env python3
"""Set up or check the Facebook Page token the website build uses.

The website reads posts with a *Page* access token for the Knihkupka Page.
A Page token derived from a long-lived *user* token does not expire; it only
stops working if the user changes their Facebook password, loses their role on
the Page, or removes the app "Knihkupectví Knihkupka".

Refresh (takes a minute):
 1. Open https://developers.facebook.com/tools/accesstoken/ while logged in to
    Facebook, and copy the "User Token" under "Knihkupectví Knihkupka".
 2. Run:  python3 scripts/facebook_token.py --from-clipboard --github
    (or paste the token when asked, without --from-clipboard).

The script turns the user token into a Page token, shows its type and expiry,
saves it to ~/.config/knihkupka/fb-page-token (only you can read it) and with
--github stores it as the FB_PAGE_TOKEN secret of the GitHub repository, where
the scheduled build picks it up. Tokens are never printed.

  --check   only test the saved token (or FB_PAGE_TOKEN) and show its status
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

GRAPH = "https://graph.facebook.com/" + os.environ.get("FB_GRAPH_VERSION", "v27.0")
PAGE_ID = os.environ.get("FB_PAGE_ID", "114349938298748")
REPO = os.environ.get("GITHUB_REPO", "knihkupka/knihkupka.github.io")
TOKEN_FILE = Path(os.environ.get("FB_PAGE_TOKEN_FILE", "~/.config/knihkupka/fb-page-token")).expanduser()


def graph(path: str, token: str, **params) -> dict:
    url = f"{GRAPH}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        raise SystemExit(f"Facebook refused the token ({path}): HTTP {e.code} {msg}") from None


def from_clipboard() -> str:
    for cmd in (["wl-paste", "--no-newline"], ["xclip", "-o", "-selection", "clipboard"],
                ["xsel", "--clipboard", "--output"], ["pbpaste"]):
        if shutil.which(cmd[0]):
            out = subprocess.run(cmd, capture_output=True, text=True)
            if out.returncode == 0 and out.stdout.strip():
                return out.stdout.strip()
    raise SystemExit("Clipboard is empty or no clipboard tool (wl-paste, xclip, xsel) was found.")


def describe(page_token: str, inspector: str) -> None:
    info = graph("debug_token", inspector, input_token=page_token).get("data", {})
    exp = info.get("expires_at", None)
    expiry = "never" if exp == 0 else (datetime.fromtimestamp(exp).strftime("%Y-%m-%d %H:%M") if exp else "unknown")
    print(f"  type:    {info.get('type', '?')}")
    print(f"  valid:   {info.get('is_valid')}")
    print(f"  expires: {expiry}")
    print(f"  scopes:  {', '.join(info.get('scopes', []))}")
    if exp and exp != 0:
        print("  note: this token expires; paste a long-lived user token to get one that does not.")


def check(token: str, inspect: bool = True) -> None:
    me = graph("me", token, fields="id,name")
    if me.get("id") != PAGE_ID:
        raise SystemExit(f"This token belongs to {me.get('name')!r}, not to the Knihkupka Page.")
    posts = graph(f"{PAGE_ID}/posts", token, fields="id", limit=1).get("data", [])
    print(f"OK: token works for the Page {me.get('name')!r} ({len(posts)} post readable).")
    if not inspect:
        return
    try:
        describe(token, token)
    except SystemExit:
        pass  # debug_token may refuse a Page token as inspector; the check above is what matters


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-clipboard", action="store_true", help="read the token from the clipboard")
    ap.add_argument("--github", action="store_true", help=f"also store it as secret FB_PAGE_TOKEN in {REPO}")
    ap.add_argument("--check", action="store_true", help="only test the saved token")
    a = ap.parse_args()

    if a.check:
        token = os.environ.get("FB_PAGE_TOKEN") or (TOKEN_FILE.read_text().strip() if TOKEN_FILE.exists() else "")
        if not token:
            raise SystemExit(f"No token saved at {TOKEN_FILE}.")
        check(token)
        return

    if a.from_clipboard:
        given = from_clipboard()
    elif not sys.stdin.isatty():
        given = sys.stdin.read().strip()
    else:
        given = getpass.getpass("Paste the user token (input hidden): ").strip()
    if not given.startswith("EAA"):
        raise SystemExit("That does not look like a Facebook access token (they start with EAA).")

    me = graph("me", given, fields="id,name")
    if me.get("id") == PAGE_ID:
        page_token, inspector = given, given
        print("A Page token was given; using it as is.")
    else:
        print(f"User token of {me.get('name')!r}; asking Facebook for the Page token...")
        page = graph(PAGE_ID, given, fields="name,access_token")
        page_token, inspector = page.get("access_token"), given
        if not page_token:
            raise SystemExit("Facebook gave no Page token: is this user an admin of the Page?")

    check(page_token, inspect=False)
    try:
        describe(page_token, inspector)
    except SystemExit as e:
        print(f"  (could not inspect expiry: {e})")

    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(TOKEN_FILE.parent, 0o700)
    fd = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(page_token + "\n")
    print(f"Saved for local builds: {TOKEN_FILE}")

    if a.github:
        if not shutil.which("gh"):
            raise SystemExit("GitHub CLI (gh) not found; set the secret FB_PAGE_TOKEN by hand.")
        r = subprocess.run(["gh", "secret", "set", "FB_PAGE_TOKEN", "--repo", REPO],
                           input=page_token, text=True, capture_output=True)
        if r.returncode:
            raise SystemExit(f"gh secret set failed: {r.stderr.strip()}")
        print(f"Stored as GitHub secret FB_PAGE_TOKEN in {REPO}.")


if __name__ == "__main__":
    main()
