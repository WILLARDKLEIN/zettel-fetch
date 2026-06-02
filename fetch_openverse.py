"""Fetch CC-licensed references from the Openverse API (api.openverse.org).

Why: the DuckDuckGo path (search.py) is dead, and Wikimedia Commons is public-domain
only -- useless for 20th-century / contemporary artists whose work is still in
copyright. Openverse aggregates CC-licensed images (Flickr, museums, etc.) with a
free no-key API, so it covers modern art (process / post-minimalism installations,
neon, fiber, steel) where Commons is empty.

Reuses the Commons tool's helpers (Windows CA bundle, rate-limit backoff, download,
zettel cards). Targets either the artists/ shelf (IPAdapter) or a layouts/ subcategory.

Note: Openverse results carry mixed licenses (cc0/by/by-sa AND non-commercial
by-nc*). License is recorded in each card's tags. These are private style references,
not redistributed -- but the vault is a git repo, so use --permissive to keep only
cc0/by/by-sa if you intend to push.

Usage:
    python fetch_openverse.py --roster postmin_artists --count 12
    python fetch_openverse.py --roster postmin_artists --only "Eva Hesse" --count 8
    python fetch_openverse.py --list
"""

import argparse
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
import types
if "duckduckgo_search" not in sys.modules:
    _ddg = types.ModuleType("duckduckgo_search"); _ddg.DDGS = object
    sys.modules["duckduckgo_search"] = _ddg
from zettel_fetch.config import ARTISTS_DIR, LAYOUTS_DIR
from zettel_fetch.zettel import create_cards_for_batch
from fetch_commons_artists import (
    build_windows_ca_bundle, slugify_dir, NONART_TOKENS,
)


def _get_with_backoff(session, url, max_tries=6):
    """GET that also treats Openverse's anonymous 401 burst-gate as retryable."""
    delay = 4.0
    for _ in range(max_tries):
        resp = session.get(url, timeout=60)
        if resp.status_code in (401, 429, 503):
            wait = float(resp.headers.get("Retry-After", 0)) or delay
            time.sleep(min(wait, 30))
            delay *= 1.7
            continue
        resp.raise_for_status()
        return resp
    resp.raise_for_status()
    return resp

OPENVERSE_API = "https://api.openverse.org/v1/images/"
USER_AGENT = "reference-vault/0.1 (https://github.com/WILLARDKLEIN/reference-vault; willardkstudio@gmail.com)"
MIN_SIDE = 500
PERMISSIVE = {"cc0", "pdm", "by", "by-sa"}

# Process / anti-form / post-minimalist artists. (name, openverse_query, tags).
# Sol LeWitt wall drawings are line-instruction art -- directly plotter-relevant.
POSTMIN_ARTISTS = [
    ("Eva Hesse",          "Eva Hesse sculpture",      ["fiber", "latex", "anti-form"]),
    ("Richard Serra",      "Richard Serra sculpture",  ["steel", "process", "monumental"]),
    ("Robert Morris",      "Robert Morris artist felt","felt", ),
    ("Bruce Nauman",       "Bruce Nauman neon",        ["neon", "body", "text"]),
    ("Lynda Benglis",      "Lynda Benglis sculpture",  ["pour", "process", "metallic"]),
    ("Barry Le Va",        "Barry Le Va installation", ["scatter", "anti-form"]),
    ("Richard Tuttle",     "Richard Tuttle art",       ["minimal", "wire", "cloth"]),
    ("Lee Bontecou",       "Lee Bontecou sculpture",   ["relief", "canvas", "void"]),
    ("Keith Sonnier",      "Keith Sonnier neon",       ["neon", "light"]),
    ("Jackie Winsor",      "Jackie Winsor sculpture",  ["bound", "cube", "process"]),
    ("Sol LeWitt",         "Sol LeWitt wall drawing",  ["line", "wall-drawing", "instruction"]),
    ("Dorothea Rockburne", "Dorothea Rockburne art",   ["fold", "paper", "geometry"]),
    ("Lygia Clark",        "Lygia Clark neo-concrete", ["neo-concrete", "hinge", "metal"]),
    ("Helio Oiticica",     "Helio Oiticica art",       ["neo-concrete", "color", "spatial"]),
]

ROSTERS = {
    "postmin_artists": ("artist", "", POSTMIN_ARTISTS),
}


def safe(s):
    return str(s).encode("ascii", "replace").decode("ascii")


def make_session():
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT})
    s.verify = build_windows_ca_bundle()
    return s


def search_openverse(session, query, want, permissive=False, surname=""):
    """Return up to `want` result dicts in download_results() format.

    Openverse matches loosely (co-tagged works by other artists leak in). Rank
    results whose title contains the artist surname first, then backfill.
    """
    params = {"q": query, "page_size": min(want * 6, 120), "mature": "false"}
    if permissive:
        params["license"] = "cc0,pdm,by,by-sa"
    r = _get_with_backoff(session, OPENVERSE_API + "?" + requests.compat.urlencode(params))
    data = r.json()
    results = data.get("results", [])
    if surname:
        sn = surname.lower()
        results = sorted(results, key=lambda it: sn not in (it.get("title") or "").lower())
    out, seen = [], set()
    for it in results:
        w, h = it.get("width") or 0, it.get("height") or 0
        if w < MIN_SIDE or h < MIN_SIDE:
            continue
        title = (it.get("title") or "").strip()
        tl = title.lower()
        if any(tok in tl for tok in NONART_TOKENS):
            continue
        url = it.get("url")
        if not url or url in seen:
            continue
        seen.add(url)
        out.append({
            "image": url,
            "full_url": it.get("foreign_landing_url") or url,
            "title": title or query,
            "source": it.get("source", "openverse"),
            "width": w, "height": h,
            "license": (it.get("license") or "").lower(),
        })
        if len(out) >= want:
            break
    return out


def download_ov(session, results, dest_dir, prefix):
    import hashlib
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for r in results:
        try:
            resp = _get_with_backoff(session, r["image"])
            ct = resp.headers.get("content-type", "")
            if "image" not in ct:
                continue
            ext = ".png" if "png" in ct else (".tif" if "tiff" in ct else ".jpg")
            slug = hashlib.md5(r["image"].encode()).hexdigest()[:10]
            path = dest_dir / f"{prefix}_{slug}{ext}"
            path.write_bytes(resp.content)
            out.append({
                "path": path, "width": r["width"], "height": r["height"],
                "source_url": r["full_url"], "title": r["title"],
                "source_page": f"Openverse/{r['source']} ({r['license']})",
                "license": r["license"],
            })
            time.sleep(1.0)
        except Exception as e:
            print(f"    ! download failed: {safe(str(e))[:80]}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--roster", default="postmin_artists", choices=list(ROSTERS))
    ap.add_argument("--count", type=int, default=12)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--permissive", action="store_true", help="cc0/by/by-sa only (safe to commit)")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    category, subcategory, roster = ROSTERS[args.roster]

    if args.list:
        for name, q, tags in roster:
            print(f"  {name:22} <- {q!r}")
        print(f"\n{len(roster)} entries in roster '{args.roster}'")
        return

    if args.only:
        needles = [n.lower() for n in args.only]
        roster = [r for r in roster if any(n in r[0].lower() for n in needles)]

    base_dir = ARTISTS_DIR if category == "artist" else (LAYOUTS_DIR / subcategory)
    session = make_session()
    totals = {"items": 0, "images": 0}
    print(f"Openverse fetch: roster={args.roster} ({len(roster)}) x{args.count} "
          f"-> {base_dir}  permissive={args.permissive}\n")

    for name, query, tags in roster:
        if isinstance(tags, str):
            tags = [tags]
        slug = slugify_dir(name)
        dest = base_dir / slug
        existing = (len(list(dest.glob("*.jpg"))) + len(list(dest.glob("*.png")))
                    + len(list(dest.glob("*.tif")))) if dest.is_dir() else 0
        if existing >= args.count:
            print(f"== {name}  (have {existing}, skip)")
            continue
        print(f"== {name}  (q={query!r})")
        surname = name.split()[-1]
        try:
            results = search_openverse(session, query, args.count, args.permissive, surname=surname)
        except Exception as e:
            print(f"   search failed: {safe(str(e))[:100]}")
            continue
        if not results:
            print("   no usable results")
            continue
        downloaded = download_ov(session, results, dest, slug)
        # one tag per distinct license present, for later filtering
        lic_tags = sorted({d["license"] for d in downloaded if d.get("license")})
        kwargs = dict(category=category, extra_tags=["post-minimalism", "process-art"] + tags + lic_tags)
        if category == "artist":
            kwargs["artist"] = name
        else:
            kwargs["subcategory"] = subcategory
        cards = create_cards_for_batch(downloaded, **kwargs)
        print(f"   -> {len(downloaded)} images, {len(cards)} cards")
        totals["items"] += 1
        totals["images"] += len(downloaded)
        time.sleep(3.0)  # space out searches; anon Openverse trips a burst gate

    print(f"\nDONE: {totals['images']} images across {totals['items']} entries -> {base_dir}")


if __name__ == "__main__":
    main()
