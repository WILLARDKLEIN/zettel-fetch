"""Fetch artist references from the open web via DuckDuckGo (ddgs) image search.

This is the right source for CONTEMPORARY / copyrighted illustrators (Amano,
Moebius, Hewlett, game concept artists, manga-ka) whose actual artwork is NOT on
Wikimedia Commons (public-domain only) and barely on Openverse (CC only). The
original zettel-fetch used DuckDuckGo for exactly this; the old `duckduckgo_search`
package is dead, so this uses its maintained successor `ddgs`.

Reuses the Commons tool's helpers: Windows MITM-proxy CA bundle (so https image
hosts verify) + rate-limit backoff + zettel-card creation. category="artist", so
these land in the IPAdapter pool alongside the painting shelves.

Scraped images are copyrighted; this is a private style-reference corpus (same as
the pre-existing artists/ entries), not redistribution.

Usage:
    python fetch_web_artists.py --roster contemp --count 12
    python fetch_web_artists.py "Yoshitaka Amano" "Moebius" --count 12   # ad-hoc names
    python fetch_web_artists.py "Kentaro Miura" --count 10 --tags manga ink
    python fetch_web_artists.py --list
"""

import argparse
import hashlib
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
import types
if "duckduckgo_search" not in sys.modules:
    _ddg = types.ModuleType("duckduckgo_search"); _ddg.DDGS = object
    sys.modules["duckduckgo_search"] = _ddg
from zettel_fetch.config import ARTISTS_DIR
from zettel_fetch.zettel import create_cards_for_batch
from fetch_commons_artists import (
    build_windows_ca_bundle, _get_with_backoff, slugify_dir, NONART_TOKENS,
)

from ddgs import DDGS

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
MIN_SIDE = 500

# (display_name, search_query, tags). Tuned queries for the named artists.
CONTEMP_ROSTER = [
    ("Yoshitaka Amano",   "Yoshitaka Amano illustration",        ["anime", "ornate", "ink", "watercolor", "fantasy"]),
    ("Moebius",           "Moebius Jean Giraud comic art",        ["bande-dessinee", "linework", "scifi", "surreal"]),
    ("Michael Kirkbride", "Morrowind concept art Michael Kirkbride", ["concept-art", "game", "alien", "morrowind"]),
    ("Jamie Hewlett",     "Jamie Hewlett Tank Girl art",          ["punk", "comic", "ink", "gorillaz"]),
    ("Seiichi Hayashi",   "Seiichi Hayashi illustration manga",   ["manga", "japanese", "pop", "minimal"]),
]

ROSTERS = {"contemp": CONTEMP_ROSTER}

# Extra web-noise tokens beyond NONART_TOKENS (merch/listings/cosplay).
WEB_NOISE = ("cosplay", "funko", "tattoo", "for sale", "ebay", "amazon",
             "t-shirt", "tshirt", "mug", "sticker", "action figure")


def search_web(query, want, limit_mult=6):
    """ddgs image search -> download_results-style dicts."""
    out, seen = [], set()
    with DDGS() as d:
        results = d.images(query, safesearch="off", size="Large",
                           max_results=want * limit_mult)
        for it in results:
            try:
                w, h = int(it.get("width") or 0), int(it.get("height") or 0)
            except (TypeError, ValueError):
                w = h = 0
            if w < MIN_SIDE or h < MIN_SIDE:
                continue
            title = (it.get("title") or "").strip()
            tl = title.lower()
            if any(t in tl for t in NONART_TOKENS) or any(t in tl for t in WEB_NOISE):
                continue
            url = it.get("image")
            if not url or url in seen:
                continue
            seen.add(url)
            out.append({
                "image": url,
                "full_url": it.get("url") or url,
                "title": title or query,
                "source": (urlparse(url).netloc or "web"),
                "width": w, "height": h,
            })
            if len(out) >= want * 3:   # over-collect; many web hosts fail download
                break
    return out


def download_web(session, results, dest_dir, prefix, want):
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for r in results:
        if len(out) >= want:
            break
        url = r["image"]
        try:
            # same-origin Referer defeats most hotlink protection (403s)
            pu = urlparse(url)
            session.headers["Referer"] = f"{pu.scheme}://{pu.netloc}/"
            resp = _get_with_backoff(session, url)
            ct = resp.headers.get("content-type", "")
            if "image" not in ct:
                continue
            ext = ".png" if "png" in ct else (".webp" if "webp" in ct else ".jpg")
            slug = hashlib.md5(url.encode()).hexdigest()[:10]
            path = dest_dir / f"{prefix}_{slug}{ext}"
            path.write_bytes(resp.content)
            out.append({
                "path": path, "width": r["width"], "height": r["height"],
                "source_url": r["full_url"], "title": r["title"],
                "source_page": f"web/{r['source']}",
            })
            time.sleep(0.5)
        except Exception as e:
            print(f"    ! download failed ({r['source']}): {str(e)[:60]}")
    return out


def make_session():
    import requests
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Referer": "https://duckduckgo.com/"})
    s.verify = build_windows_ca_bundle()
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*", help="ad-hoc artist names (overrides --roster)")
    ap.add_argument("--roster", default="contemp", choices=list(ROSTERS))
    ap.add_argument("--count", type=int, default=12)
    ap.add_argument("--only", nargs="*", help="subset roster by name substring")
    ap.add_argument("--tags", nargs="*", default=[], help="extra tags for ad-hoc names")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list:
        for n, q, t in ROSTERS[args.roster]:
            print(f"  {n:20} <- {q!r}  {t}")
        print(f"\n{len(ROSTERS[args.roster])} in roster '{args.roster}'")
        return

    if args.names:
        roster = [(n, f"{n} artwork illustration", ["web-ref"] + args.tags) for n in args.names]
    else:
        roster = ROSTERS[args.roster]
        if args.only:
            needles = [n.lower() for n in args.only]
            roster = [r for r in roster if any(n in r[0].lower() for n in needles)]

    session = make_session()
    tot = {"artists": 0, "images": 0}
    print(f"Web fetch (ddgs): {len(roster)} artists x{args.count} -> {ARTISTS_DIR}\n")

    for name, query, tags in roster:
        slug = slugify_dir(name)
        dest = ARTISTS_DIR / slug
        existing = sum(len(list(dest.glob(f"*{e}"))) for e in (".jpg", ".png", ".webp")) if dest.is_dir() else 0
        if existing >= args.count:
            print(f"== {name}  (have {existing}, skip)")
            continue
        print(f"== {name}  (q={query!r})")
        try:
            results = search_web(query, args.count)
        except Exception as e:
            print(f"   search failed: {str(e)[:100]}")
            continue
        if not results:
            print("   no usable results")
            continue
        downloaded = download_web(session, results, dest, slug, args.count)
        cards = create_cards_for_batch(
            downloaded, category="artist", artist=name,
            extra_tags=["web-ref"] + tags,
        )
        print(f"   -> {len(downloaded)} images, {len(cards)} cards")
        tot["artists"] += 1
        tot["images"] += len(downloaded)
        time.sleep(2.5)  # space searches; DDG throttles rapid queries

    print(f"\nDONE: {tot['images']} images across {tot['artists']} artists -> {ARTISTS_DIR}")


if __name__ == "__main__":
    main()
