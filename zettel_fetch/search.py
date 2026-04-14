"""Image search via DuckDuckGo."""

from itertools import islice
from typing import List, Dict
from duckduckgo_search import DDGS


def search_images(query: str, max_results: int = 20) -> List[Dict[str, str]]:
    """Search DuckDuckGo for images.

    Returns list of dicts with keys: title, image (url), thumbnail, source.
    Requests more than needed so we can filter for quality.
    """
    with DDGS() as ddgs:
        results = list(islice(ddgs.images(
            keywords=query,
            region="wt-wt",
            safesearch="off",
            size="Large",
        ), max_results))
    return results


def search_artist_works(artist_name: str, max_results: int = 20) -> List[Dict[str, str]]:
    """Search for an artist's illustration/artwork."""
    queries = [
        f"{artist_name} illustration artwork",
        f"{artist_name} art portfolio",
    ]
    all_results = []
    seen_urls = set()
    for q in queries:
        for r in search_images(q, max_results=max_results):
            url = r.get("image", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_results.append(r)
    return all_results


def search_typography(subcategory: str, query: str = "", max_results: int = 20) -> List[Dict[str, str]]:
    """Search for typography reference images by subcategory."""
    base_queries = {
        "manuscripts": [
            "illuminated manuscript page high resolution",
            "medieval manuscript calligraphy page",
            "historical manuscript typography detail",
        ],
        "lettering": [
            "hand lettering design high quality",
            "creative lettering typography examples",
            "decorative lettering styles illustration",
        ],
        "layouts": [
            "editorial typography layout design",
            "book page typography layout",
            "typographic composition design",
        ],
        "calligraphy": [
            "calligraphy art high resolution",
            "expressive calligraphy lettering",
            "brush calligraphy artwork",
        ],
        "display": [
            "display typography poster design",
            "experimental typography art",
            "creative type design specimen",
        ],
    }

    queries = base_queries.get(subcategory, [f"{subcategory} typography reference"])
    if query:
        queries = [f"{query} {q}" for q in queries]

    all_results = []
    seen_urls = set()
    for q in queries:
        for r in search_images(q, max_results=max_results):
            url = r.get("image", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_results.append(r)
    return all_results
