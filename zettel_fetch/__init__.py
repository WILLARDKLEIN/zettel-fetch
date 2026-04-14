"""zettel-fetch: Web reference image harvester with Zettelkasten indexing."""

from .fetcher import fetch_artist, fetch_layout, fetch_fonts
from .client import VaultClient

__all__ = ["fetch_artist", "fetch_layout", "fetch_fonts", "VaultClient"]
