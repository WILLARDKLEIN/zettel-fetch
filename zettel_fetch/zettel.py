"""Zettelkasten card generator — creates markdown index cards for downloaded images."""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .config import ZETTEL_INDEX


def _slugify(text: str) -> str:
    """Convert text to filename-safe slug."""
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in text.lower()).strip("_")


def _make_zettel_id() -> str:
    """Timestamp-based zettel ID matching existing convention."""
    return datetime.now().strftime("%Y%m%d%H%M%S")


def create_card(
    image_path: Path,
    category: str,
    subcategory: str = "",
    artist: str = "",
    source_url: str = "",
    source_page: str = "",
    title: str = "",
    width: int = 0,
    height: int = 0,
    tags: Optional[List[str]] = None,
) -> Path:
    """Create a zettel markdown card for a downloaded image.

    Returns path to the created .md file.
    """
    zettel_id = _make_zettel_id()
    tags = tags or []

    # Add automatic tags
    if category and category not in tags:
        tags.append(category)
    if subcategory and subcategory not in tags:
        tags.append(subcategory)
    if artist:
        artist_tag = _slugify(artist)
        if artist_tag not in tags:
            tags.append(artist_tag)

    # Determine line_quality and contrast heuristics based on category
    line_quality = "unknown"
    contrast = "medium"
    ipadapter_weight = 0.5

    if category == "artist":
        line_quality = "varied"
        ipadapter_weight = 0.6
    elif category == "layout":
        line_quality = "structured"
        contrast = "high"
        ipadapter_weight = 0.4
        # Manuscripts get higher weight
        if "manuscripts" in subcategory:
            line_quality = "precise"
            ipadapter_weight = 0.5
        # Poster styles
        elif "posters" in subcategory:
            line_quality = "bold"
            ipadapter_weight = 0.45

    tags_yaml = ", ".join(f'"{t}"' for t in tags)
    source_path_str = str(image_path).replace("\\", "/")

    # Build description from title
    desc = title if title else f"{category} reference"
    if artist:
        desc = f"{artist} - {desc}"

    card_content = f"""---
zettel_id: "{zettel_id}"
created: "{datetime.now().isoformat()}"
type: "image"
source_path: "{source_path_str}"
category: "{category}"
subcategory: "{subcategory}"
artist: "{artist}"
line_quality: "{line_quality}"
contrast: "{contrast}"
ipadapter_weight: {ipadapter_weight}
width: {width}
height: {height}
source_url: "{source_url}"
source_page: "{source_page}"
status: "pending_review"
tags: [{tags_yaml}]
---

# {desc}

![{desc}](file:///{source_path_str.replace(' ', '%20')})

{' '.join('#' + t for t in tags)}

[Open File](file:///{source_path_str.replace(' ', '%20')}) | {category}/{subcategory}

## Source
- URL: {source_url}
- Page: {source_page}
- Resolution: {width}x{height}
"""

    # Save card. Append the image's unique stem (carries a per-image hash) so cards
    # created within the same second don't collide on zettel_id + slug and overwrite.
    ZETTEL_INDEX.mkdir(parents=True, exist_ok=True)
    slug = _slugify(desc)[:50]
    uniq = _slugify(Path(image_path).stem)[-12:]
    card_path = ZETTEL_INDEX / f"{zettel_id}_{slug}_{uniq}.md"
    card_path.write_text(card_content, encoding="utf-8")
    return card_path


def create_cards_for_batch(
    downloaded: List[Dict],
    category: str,
    subcategory: str = "",
    artist: str = "",
    extra_tags: Optional[List[str]] = None,
) -> List[Path]:
    """Create zettel cards for a batch of downloaded images."""
    cards = []
    for item in downloaded:
        tags = list(extra_tags) if extra_tags else []
        card = create_card(
            image_path=item["path"],
            category=category,
            subcategory=subcategory,
            artist=artist,
            source_url=item.get("source_url", ""),
            source_page=item.get("source_page", ""),
            title=item.get("title", ""),
            width=item.get("width", 0),
            height=item.get("height", 0),
            tags=tags,
        )
        cards.append(card)
    return cards
