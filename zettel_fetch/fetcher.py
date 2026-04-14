"""High-level fetch operations — the main API for harvesting references."""

from pathlib import Path
from typing import List, Dict, Optional

from .config import VAULT_ROOT, ARTISTS_DIR, DEFAULT_COUNT
from .search import search_images, search_artist_works
from .download import download_batch
from .zettel import create_cards_for_batch

LAYOUTS_DIR = VAULT_ROOT / "layouts"
FONTS_DIR = VAULT_ROOT / "fonts"


def _slugify_dir(name: str) -> str:
    """Convert name to directory-safe slug."""
    return "".join(c if c.isalnum() or c in "-_ " else "" for c in name).strip().replace(" ", "-").lower()


def fetch_artist(
    artist_name: str,
    count: int = DEFAULT_COUNT,
    extra_tags: Optional[List[str]] = None,
) -> Dict:
    """Fetch reference images for an artist (IPAdapter use).

    Returns dict with keys: artist, dest_dir, downloaded (count), cards, images.
    """
    slug = _slugify_dir(artist_name)
    dest_dir = ARTISTS_DIR / slug

    results = search_artist_works(artist_name, max_results=count * 3)
    downloaded = download_batch(results, dest_dir, filename_prefix=slug, max_count=count)
    cards = create_cards_for_batch(
        downloaded,
        category="artist",
        artist=artist_name,
        extra_tags=extra_tags or [],
    )

    return {
        "artist": artist_name,
        "dest_dir": str(dest_dir),
        "downloaded": len(downloaded),
        "cards": [str(c) for c in cards],
        "images": [str(d["path"]) for d in downloaded],
    }


def fetch_layout(
    style: str,
    queries: List[str],
    parent: str = "",
    count: int = DEFAULT_COUNT,
    extra_tags: Optional[List[str]] = None,
) -> Dict:
    """Fetch layout reference images for the typography agent.

    Args:
        style: Style name (e.g. "art-nouveau", "persian")
        queries: List of search queries to try
        parent: Parent folder under layouts/ (e.g. "manuscripts", "posters")
        count: Number of images to fetch
        extra_tags: Additional tags for zettel cards

    Returns dict with keys: style, dest_dir, downloaded, cards, images.
    """
    slug = _slugify_dir(style)
    if parent:
        dest_dir = LAYOUTS_DIR / parent / slug
    else:
        dest_dir = LAYOUTS_DIR / slug

    all_results = []
    seen_urls = set()
    for q in queries:
        for r in search_images(q, max_results=count * 2):
            url = r.get("image", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_results.append(r)

    prefix = slug[:20]
    downloaded = download_batch(all_results, dest_dir, filename_prefix=prefix, max_count=count)

    tags = [slug, parent] if parent else [slug]
    if extra_tags:
        tags.extend(extra_tags)

    cards = create_cards_for_batch(
        downloaded,
        category="layout",
        subcategory=f"{parent}/{slug}" if parent else slug,
        extra_tags=tags,
    )

    return {
        "style": style,
        "dest_dir": str(dest_dir),
        "downloaded": len(downloaded),
        "cards": [str(c) for c in cards],
        "images": [str(d["path"]) for d in downloaded],
    }


def fetch_fonts(
    style: str,
    queries: List[str],
    count: int = 5,
) -> Dict:
    """Search for and download font files associated with a style.

    Downloads .ttf, .otf, .woff files found via web search.

    Returns dict with style, dest_dir, downloaded count.
    """
    import requests
    import time
    from .config import USER_AGENT, REQUEST_TIMEOUT

    slug = _slugify_dir(style)
    dest_dir = FONTS_DIR / slug
    dest_dir.mkdir(parents=True, exist_ok=True)

    downloaded = []
    seen_urls = set()

    for q in queries:
        results = search_images(q, max_results=count * 3)
        # Also do a regular web search for font download links
        try:
            from duckduckgo_search import DDGS
            from itertools import islice
            with DDGS() as ddgs:
                text_results = list(islice(ddgs.text(keywords=q), count * 2))
            for r in text_results:
                href = r.get("href", "")
                if href and href not in seen_urls:
                    # Check if it's a direct font file link
                    lower = href.lower()
                    if any(lower.endswith(ext) for ext in [".ttf", ".otf", ".woff", ".woff2", ".zip"]):
                        seen_urls.add(href)
                        try:
                            resp = requests.get(href, headers={"User-Agent": USER_AGENT},
                                              timeout=REQUEST_TIMEOUT)
                            resp.raise_for_status()
                            fname = href.split("/")[-1].split("?")[0]
                            save_path = dest_dir / fname
                            save_path.write_bytes(resp.content)
                            downloaded.append(str(save_path))
                            if len(downloaded) >= count:
                                break
                        except Exception:
                            pass
        except Exception:
            pass

        if len(downloaded) >= count:
            break
        time.sleep(0.5)

    return {
        "style": style,
        "dest_dir": str(dest_dir),
        "downloaded": len(downloaded),
        "fonts": downloaded,
    }
