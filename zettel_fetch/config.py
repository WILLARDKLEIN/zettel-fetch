"""Configuration for zettel-fetch."""

from pathlib import Path

VAULT_ROOT = Path("F:/dump/Pictures/vault")
ARTISTS_DIR = VAULT_ROOT / "artists"
LAYOUTS_DIR = VAULT_ROOT / "layouts"
FONTS_DIR = VAULT_ROOT / "fonts"

# Zettel index directory (markdown cards live here)
ZETTEL_INDEX = VAULT_ROOT / "index"

MIN_IMAGE_WIDTH = 400
MIN_IMAGE_HEIGHT = 400
DEFAULT_COUNT = 10
REQUEST_TIMEOUT = 30
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
