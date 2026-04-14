"""Download and validate images."""

import hashlib
import time
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

import requests
from PIL import Image
from io import BytesIO

from .config import MIN_IMAGE_WIDTH, MIN_IMAGE_HEIGHT, REQUEST_TIMEOUT, USER_AGENT


def _url_to_extension(url: str) -> str:
    """Extract file extension from URL, default to .jpg."""
    parsed = urlparse(url)
    path = parsed.path.lower()
    for ext in [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff"]:
        if path.endswith(ext):
            return ext
    return ".jpg"


def _url_hash(url: str) -> str:
    """Short hash of URL for unique filenames."""
    return hashlib.md5(url.encode()).hexdigest()[:10]


def download_image(
    url: str,
    dest_dir: Path,
    filename_prefix: str = "",
    min_width: int = MIN_IMAGE_WIDTH,
    min_height: int = MIN_IMAGE_HEIGHT,
) -> Optional[Tuple[Path, int, int]]:
    """Download an image, validate size, save to dest_dir.

    Returns (saved_path, width, height) or None if failed/too small.
    """
    try:
        headers = {"User-Agent": USER_AGENT}
        resp = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT, stream=True)
        resp.raise_for_status()

        content_type = resp.headers.get("content-type", "")
        if "image" not in content_type and "octet-stream" not in content_type:
            return None

        data = resp.content
        img = Image.open(BytesIO(data))
        w, h = img.size

        if w < min_width or h < min_height:
            return None

        ext = _url_to_extension(url)
        if img.format:
            fmt_ext = f".{img.format.lower()}"
            if fmt_ext in [".jpeg"]:
                fmt_ext = ".jpg"
            ext = fmt_ext

        slug = _url_hash(url)
        name = f"{filename_prefix}_{slug}{ext}" if filename_prefix else f"{slug}{ext}"
        dest_dir.mkdir(parents=True, exist_ok=True)
        save_path = dest_dir / name

        # Save original bytes to preserve quality
        save_path.write_bytes(data)
        return (save_path, w, h)

    except Exception:
        return None


def download_batch(
    results: list,
    dest_dir: Path,
    filename_prefix: str = "",
    max_count: int = 10,
    delay: float = 0.5,
) -> list:
    """Download a batch of search results. Returns list of (path, width, height, source_url, title)."""
    downloaded = []
    for r in results:
        if len(downloaded) >= max_count:
            break

        url = r.get("image", "")
        if not url:
            continue

        result = download_image(url, dest_dir, filename_prefix)
        if result:
            path, w, h = result
            downloaded.append({
                "path": path,
                "width": w,
                "height": h,
                "source_url": url,
                "title": r.get("title", ""),
                "source_page": r.get("source", ""),
            })
            time.sleep(delay)

    return downloaded
