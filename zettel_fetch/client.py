"""Vault client — agent-facing API for querying the reference vault."""

import random
import yaml
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field

from .config import VAULT_ROOT, ZETTEL_INDEX


@dataclass
class RefEntry:
    """A reference image entry from the vault."""
    zettel_id: str
    source_path: Path
    category: str = ""
    subcategory: str = ""
    artist: str = ""
    line_quality: str = ""
    tags: List[str] = field(default_factory=list)
    width: int = 0
    height: int = 0
    source_url: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def exists(self) -> bool:
        return self.source_path.exists()


class VaultClient:
    """Query the reference vault for images. Designed for agent use.

    Usage:
        from zettel_fetch import VaultClient
        vault = VaultClient()
        refs = vault.query(category="typography", subcategory="manuscripts")
        ref = vault.random(category="artist", artist="Makoto Kobayashi")
    """

    def __init__(self, index_path: Optional[Path] = None):
        self.index_path = Path(index_path) if index_path else ZETTEL_INDEX
        self._entries: List[RefEntry] = []
        self._loaded = False

    def _load(self) -> None:
        if self._loaded:
            return
        self._entries = []
        if not self.index_path.exists():
            self._loaded = True
            return

        for md_file in self.index_path.glob("*.md"):
            entry = self._parse(md_file)
            if entry:
                self._entries.append(entry)
        self._loaded = True

    def _parse(self, md_path: Path) -> Optional[RefEntry]:
        try:
            content = md_path.read_text(encoding="utf-8")
        except Exception:
            return None

        if not content.startswith("---"):
            return None

        parts = content.split("---", 2)
        if len(parts) < 3:
            return None

        try:
            fm = yaml.safe_load(parts[1])
        except yaml.YAMLError:
            return None

        if not fm or not fm.get("source_path"):
            return None

        tags = fm.get("tags", [])
        if isinstance(tags, str):
            tags = [tags]

        return RefEntry(
            zettel_id=fm.get("zettel_id", md_path.stem),
            source_path=Path(fm["source_path"]),
            category=fm.get("category", ""),
            subcategory=fm.get("subcategory", ""),
            artist=fm.get("artist", ""),
            line_quality=fm.get("line_quality", ""),
            tags=tags,
            width=fm.get("width", 0),
            height=fm.get("height", 0),
            source_url=fm.get("source_url", ""),
            metadata=fm,
        )

    def reload(self) -> None:
        """Force reload the index."""
        self._loaded = False
        self._load()

    def query(
        self,
        category: Optional[str] = None,
        subcategory: Optional[str] = None,
        artist: Optional[str] = None,
        tags: Optional[List[str]] = None,
        existing_only: bool = True,
    ) -> List[RefEntry]:
        """Query vault entries by criteria."""
        self._load()
        results = self._entries

        if category:
            results = [e for e in results if e.category.lower() == category.lower()]
        if subcategory:
            results = [e for e in results if e.subcategory.lower() == subcategory.lower()]
        if artist:
            results = [e for e in results if artist.lower() in e.artist.lower()]
        if tags:
            tags_lower = [t.lower() for t in tags]
            results = [e for e in results if any(t.lower() in tags_lower for t in e.tags)]
        if existing_only:
            results = [e for e in results if e.exists]

        return results

    def random(self, **kwargs) -> Optional[RefEntry]:
        """Get a random entry matching the query criteria."""
        matches = self.query(**kwargs)
        return random.choice(matches) if matches else None

    def sample(self, count: int = 3, **kwargs) -> List[RefEntry]:
        """Get N random entries matching the query criteria."""
        matches = self.query(**kwargs)
        if not matches:
            return []
        return random.sample(matches, min(count, len(matches)))

    def list_artists(self) -> List[str]:
        """List all artists in the vault."""
        self._load()
        return sorted(set(e.artist for e in self._entries if e.artist))

    def list_subcategories(self) -> List[str]:
        """List all typography subcategories."""
        self._load()
        return sorted(set(e.subcategory for e in self._entries if e.subcategory))

    def stats(self) -> Dict[str, int]:
        """Get vault statistics."""
        self._load()
        existing = [e for e in self._entries if e.exists]
        by_cat = {}
        for e in existing:
            key = f"{e.category}/{e.subcategory}" if e.subcategory else e.category
            by_cat[key] = by_cat.get(key, 0) + 1
        return {"total": len(existing), "by_category": by_cat}
