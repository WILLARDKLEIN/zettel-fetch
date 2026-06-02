"""Fetch high-resolution, public-domain artist references from Wikimedia Commons.

Why this exists: the DuckDuckGo path (search.py) is dead (API blocked) and gave
mediocre results for canonical paintings. Commons is curated, public-domain, and
high-res -- the right source for Old Master IPAdapter style references.

Reuses the existing card + config machinery (zettel.create_cards_for_batch,
config dirs). Downloads the 2048px-wide thumbnail (ample for IPAdapter, which
downscales to ~512-1024 anyway) instead of multi-MB originals.

Network note: this machine sits behind a TLS-intercepting proxy whose root CA is
in the Windows store but NOT in certifi. We build a CA bundle from the Windows
ROOT/CA stores at runtime so requests can verify. Also Commons returns 403 for the
default python-requests User-Agent -- a descriptive UA is mandatory.

Usage:
    python fetch_commons_artists.py                 # full roster, 12 each
    python fetch_commons_artists.py --count 8
    python fetch_commons_artists.py --only "Sassetta" "Cimabue"
    python fetch_commons_artists.py --list
"""

import argparse
import ssl
import sys
import tempfile
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
# zettel_fetch/__init__ pulls in the dead duckduckgo_search dependency via search.py,
# which this script does not use. Shim it so the package imports.
import types
if "duckduckgo_search" not in sys.modules:
    _ddg = types.ModuleType("duckduckgo_search")
    _ddg.DDGS = object
    sys.modules["duckduckgo_search"] = _ddg
from zettel_fetch.config import ARTISTS_DIR
from zettel_fetch.zettel import create_cards_for_batch

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "reference-vault/0.1 (https://github.com/WILLARDKLEIN/reference-vault; willardkstudio@gmail.com)"

MIN_SIDE = 700          # paintings are large; drop thumbnails/icons/signatures
THUMB_WIDTH = 2048      # download size -- plenty for IPAdapter style transfer

# (display_name, commons_search, extra_tags). Search tuned where the short name
# collides with non-art subjects (e.g. "Giotto" = ESA probe).
ROSTER = [
    # --- user-named ---
    ("Piero della Francesca", "Piero della Francesca", ["sienese", "early-renaissance", "fresco"]),
    ("Masaccio",              "Masaccio",              ["florentine", "early-renaissance", "fresco"]),
    ("Giotto",                "Giotto di Bondone",     ["proto-renaissance", "fresco", "trecento"]),
    ("Ambrogio Lorenzetti",   "Ambrogio Lorenzetti",   ["sienese", "trecento", "fresco"]),
    ("Pietro Lorenzetti",     "Pietro Lorenzetti",     ["sienese", "trecento", "fresco"]),
    ("Giovanni di Paolo",     "Giovanni di Paolo",     ["sienese", "gothic", "tempera"]),
    ("Paolo Uccello",         "Paolo Uccello",         ["florentine", "early-renaissance", "perspective"]),
    # --- core Sienese school ---
    ("Duccio di Buoninsegna", "Duccio di Buoninsegna", ["sienese", "trecento", "gold-ground"]),
    ("Simone Martini",        "Simone Martini",        ["sienese", "international-gothic", "gold-ground"]),
    ("Sassetta",              "Sassetta painter",      ["sienese", "gothic", "tempera"]),
    ("Sano di Pietro",        "Sano di Pietro",        ["sienese", "gothic", "tempera"]),
    ("Bartolo di Fredi",      "Bartolo di Fredi",      ["sienese", "trecento", "fresco"]),
    ("Taddeo di Bartolo",     "Taddeo di Bartolo",     ["sienese", "gothic", "fresco"]),
    # --- extended Sienese + trecento ---
    ("Matteo di Giovanni",    "Matteo di Giovanni",    ["sienese", "quattrocento", "tempera"]),
    ("Lippo Memmi",           "Lippo Memmi",           ["sienese", "gothic", "gold-ground"]),
    ("Domenico di Bartolo",   "Domenico di Bartolo",   ["sienese", "quattrocento", "fresco"]),
    ("Vecchietta",            "Vecchietta painter",    ["sienese", "quattrocento"]),
    ("Cimabue",               "Cimabue",               ["proto-renaissance", "byzantine", "gold-ground"]),
    ("Gentile da Fabriano",   "Gentile da Fabriano",   ["international-gothic", "gold-ground"]),
    ("Pisanello",             "Pisanello",             ["international-gothic", "fresco", "medals"]),
    ("Lorenzo Monaco",        "Lorenzo Monaco",        ["florentine", "international-gothic", "gold-ground"]),
    # --- Florentine / Umbrian early Renaissance ---
    ("Fra Angelico",          "Fra Angelico",          ["florentine", "early-renaissance", "fresco"]),
    ("Benozzo Gozzoli",       "Benozzo Gozzoli",       ["florentine", "early-renaissance", "fresco"]),
    ("Andrea Mantegna",       "Andrea Mantegna",       ["paduan", "early-renaissance", "engraving"]),
    ("Sandro Botticelli",     "Sandro Botticelli",     ["florentine", "early-renaissance", "tempera"]),
    ("Domenico Ghirlandaio",  "Domenico Ghirlandaio",  ["florentine", "early-renaissance", "fresco"]),
    ("Filippo Lippi",         "Filippo Lippi",         ["florentine", "early-renaissance", "tempera"]),
]

# Post-minimalist / process / anti-form artists. Their public installations are
# CC-photographed and well-covered on Commons (Serra, LeWitt, Nauman, Hesse, etc.).
# Sol LeWitt wall drawings are line-instruction art -- directly plotter-relevant.
POSTMIN_ROSTER = [
    ("Eva Hesse",          "Eva Hesse",          ["fiber", "latex", "anti-form"]),
    ("Richard Serra",      "Richard Serra",      ["steel", "process", "monumental"]),
    ("Robert Morris",      "Robert Morris artist", ["felt", "anti-form", "process"]),
    ("Bruce Nauman",       "Bruce Nauman",       ["neon", "body", "text"]),
    ("Lynda Benglis",      "Lynda Benglis",      ["pour", "process", "metallic"]),
    ("Barry Le Va",        "Barry Le Va",        ["scatter", "anti-form"]),
    ("Richard Tuttle",     "Richard Tuttle",     ["minimal", "wire", "cloth"]),
    ("Lee Bontecou",       "Lee Bontecou",       ["relief", "void"]),
    ("Keith Sonnier",      "Keith Sonnier",      ["neon", "light"]),
    ("Jackie Winsor",      "Jackie Winsor",      ["bound", "cube", "process"]),
    ("Sol LeWitt",         "Sol LeWitt",         ["line", "wall-drawing", "instruction"]),
    ("Dorothea Rockburne", "Dorothea Rockburne", ["fold", "paper", "geometry"]),
    ("Lygia Clark",        "Lygia Clark",        ["neo-concrete", "hinge", "metal"]),
    ("Helio Oiticica",     "Helio Oiticica",     ["neo-concrete", "color", "spatial"]),
]

# roster name -> (list, tag-prefix added to every card)
ROSTERS = {
    "renaissance": (ROSTER, "italian-renaissance"),
    "postmin": (POSTMIN_ROSTER, "post-minimalism"),
}

IMAGE_MIMES = {"image/jpeg", "image/png", "image/tiff"}

# Famous painters' names also attach to buildings, statues, tombs, stamps etc.
# Reject obvious non-artwork files by filename token.
NONART_TOKENS = (
    "campanile", "statue", "monument", "tomb", "grave", "bust", "plaque",
    "signature", "postage", "stamp", " map ", "facade", "exterior", "photograph",
    "memorial", "cenotaph", "street", "piazza", "bell tower", "belltower",
)


def build_windows_ca_bundle() -> str:
    """Dump Windows ROOT + CA stores to a temp PEM (covers the proxy root cert)."""
    parts = []
    for store in ("ROOT", "CA"):
        try:
            for cert_bytes, enc, _trust in ssl.enum_certificates(store):
                if enc == "x509_asn":
                    parts.append(ssl.DER_cert_to_PEM_cert(cert_bytes))
        except Exception:
            pass
    tf = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
    tf.write("".join(parts))
    tf.close()
    return tf.name


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT})
    s.verify = build_windows_ca_bundle()
    return s


def search_commons(session, query, want, limit_mult=6):
    """Return up to `want` image result dicts (download_batch format) for a query."""
    params = {
        "action": "query", "format": "json",
        "generator": "search", "gsrnamespace": "6",
        "gsrsearch": query, "gsrlimit": str(want * limit_mult),
        "prop": "imageinfo",
        "iiprop": "url|size|mime",
        "iiurlwidth": str(THUMB_WIDTH),
    }
    r = session.get(COMMONS_API, params=params, timeout=40)
    r.raise_for_status()
    pages = r.json().get("query", {}).get("pages", {})
    # search results carry an "index" for relevance ordering
    ordered = sorted(pages.values(), key=lambda p: p.get("index", 9999))
    results = []
    seen_titles = set()
    for p in ordered:
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") not in IMAGE_MIMES:
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if w < MIN_SIDE or h < MIN_SIDE:
            continue
        title = p.get("title", "")
        tl = title.lower()
        if any(tok in tl for tok in NONART_TOKENS):
            continue
        # de-dup on exact title only (Commons filenames are unique; a short prefix
        # key wrongly collapses every "<Artist Name> - ..." file into one).
        key = tl
        if key in seen_titles:
            continue
        seen_titles.add(key)
        dl_url = ii.get("thumburl") or ii.get("url")
        results.append({
            "image": dl_url,
            "full_url": ii.get("url"),
            "title": title.replace("File:", "").rsplit(".", 1)[0],
            "source": "Wikimedia Commons",
            "width": ii.get("thumbwidth", w),
            "height": ii.get("thumbheight", h),
        })
        if len(results) >= want:
            break
    return results


def _get_with_backoff(session, url, max_tries=5):
    """GET respecting Wikimedia rate limits. Backs off on 429/503."""
    delay = 2.0
    for attempt in range(max_tries):
        resp = session.get(url, timeout=60)
        if resp.status_code in (429, 503):
            wait = float(resp.headers.get("Retry-After", 0)) or delay
            time.sleep(min(wait, 60))
            delay *= 2
            continue
        resp.raise_for_status()
        return resp
    resp.raise_for_status()
    return resp


def download_results(session, results, dest_dir, prefix):
    """Download thumbnails to dest_dir. Returns create_cards_for_batch input dicts."""
    import hashlib
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for r in results:
        url = r["image"]
        try:
            resp = _get_with_backoff(session, url)
            ext = ".jpg"
            ct = resp.headers.get("content-type", "")
            if "png" in ct:
                ext = ".png"
            elif "tiff" in ct:
                ext = ".tif"
            slug = hashlib.md5(url.encode()).hexdigest()[:10]
            path = dest_dir / f"{prefix}_{slug}{ext}"
            path.write_bytes(resp.content)
            out.append({
                "path": path,
                "width": r["width"], "height": r["height"],
                "source_url": r.get("full_url") or url,
                "title": r["title"],
                "source_page": "Wikimedia Commons",
            })
            time.sleep(1.2)
        except Exception as e:
            print(f"    ! download failed: {str(e)[:80]}")
    return out


def slugify_dir(name):
    return "".join(c if c.isalnum() or c in "-_ " else "" for c in name).strip().replace(" ", "-").lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--roster", default="renaissance", choices=list(ROSTERS),
                    help="which artist roster to fetch")
    ap.add_argument("--count", type=int, default=12, help="images per artist")
    ap.add_argument("--only", nargs="*", help="only these display names (substring match)")
    ap.add_argument("--list", action="store_true", help="print roster and exit")
    args = ap.parse_args()

    roster, tag_prefix = ROSTERS[args.roster]

    if args.list:
        for name, q, tags in roster:
            print(f"  {name:24} <- '{q}'  {tags}")
        print(f"\n{len(roster)} artists in roster '{args.roster}'")
        return

    if args.only:
        needles = [n.lower() for n in args.only]
        roster = [r for r in roster if any(n in r[0].lower() for n in needles)]

    session = make_session()
    totals = {"artists": 0, "images": 0}
    print(f"Fetching {len(roster)} artists x {args.count} from Wikimedia Commons -> {ARTISTS_DIR}\n")

    for name, query, tags in roster:
        slug = slugify_dir(name)
        dest = ARTISTS_DIR / slug
        existing = len(list(dest.glob("*.jpg"))) + len(list(dest.glob("*.png"))) + len(list(dest.glob("*.tif"))) if dest.is_dir() else 0
        if existing >= args.count:
            print(f"== {name}  (have {existing}, skip)")
            continue
        print(f"== {name}  (query='{query}')")
        try:
            results = search_commons(session, query, args.count)
        except Exception as e:
            print(f"   search failed: {str(e)[:100]}")
            continue
        if not results:
            print("   no usable results")
            continue
        downloaded = download_results(session, results, dest, slug)
        cards = create_cards_for_batch(
            downloaded,
            category="artist",
            artist=name,
            extra_tags=[tag_prefix] + tags,
        )
        print(f"   -> {len(downloaded)} images, {len(cards)} cards")
        totals["artists"] += 1
        totals["images"] += len(downloaded)

    print(f"\nDONE: {totals['images']} images across {totals['artists']} artists")
    print(f"Cards in {ARTISTS_DIR.parent / 'index'}")


if __name__ == "__main__":
    main()
