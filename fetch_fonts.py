"""Download free fonts associated with each poster style from Google Fonts and other sources."""

import os
import time
import requests
from pathlib import Path

VAULT_ROOT = Path("F:/dump/Pictures/vault")
FONTS_DIR = VAULT_ROOT / "fonts"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
TIMEOUT = 30

# Map poster styles to specific free fonts available from Google Fonts or direct URLs
# Format: {style: [(font_name, google_fonts_family_or_url), ...]}
STYLE_FONTS = {
    "art-nouveau": [
        ("Cormorant Garamond", "Cormorant+Garamond"),
        ("Cinzel Decorative", "Cinzel+Decorative"),
        ("Playfair Display", "Playfair+Display"),
        ("Metamorphous", "Metamorphous"),
    ],
    "constructivism": [
        ("Oswald", "Oswald"),
        ("Russo One", "Russo+One"),
        ("Stalinist One", "Stalinist+One"),
        ("Rubik Mono One", "Rubik+Mono+One"),
    ],
    "republic-of-designers": [
        ("Archivo Black", "Archivo+Black"),
        ("Bungee", "Bungee"),
        ("Jost", "Jost"),
    ],
    "art-deco": [
        ("Poiret One", "Poiret+One"),
        ("Oleo Script", "Oleo+Script"),
        ("Megrim", "Megrim"),
        ("Josefin Sans", "Josefin+Sans"),
    ],
    "swiss-style": [
        ("Inter", "Inter"),
        ("Work Sans", "Work+Sans"),
        ("Space Grotesk", "Space+Grotesk"),
        ("DM Sans", "DM+Sans"),
    ],
    "plakatstil": [
        ("Anton", "Anton"),
        ("Bebas Neue", "Bebas+Neue"),
        ("Black Ops One", "Black+Ops+One"),
    ],
    "psychedelic": [
        ("Bungee Shade", "Bungee+Shade"),
        ("Monoton", "Monoton"),
        ("Nabla", "Nabla"),
        ("Rubik Glitch", "Rubik+Glitch"),
    ],
    "punk-rock": [
        ("Special Elite", "Special+Elite"),
        ("Creepster", "Creepster"),
        ("Rubik Distressed", "Rubik+Distressed"),
        ("Permanent Marker", "Permanent+Marker"),
    ],
    "xerox-art": [
        ("Share Tech Mono", "Share+Tech+Mono"),
        ("VT323", "VT323"),
        ("Cutive Mono", "Cutive+Mono"),
    ],
    "new-wave": [
        ("Space Mono", "Space+Mono"),
        ("Syne", "Syne"),
        ("Darker Grotesque", "Darker+Grotesque"),
        ("Libre Barcode 39", "Libre+Barcode+39"),
    ],
    "memphis-style": [
        ("Bungee Inline", "Bungee+Inline"),
        ("Righteous", "Righteous"),
        ("Fredoka One", "Fredoka+One"),
        ("Modak", "Modak"),
    ],
    "rave-posters": [
        ("Orbitron", "Orbitron"),
        ("Audiowide", "Audiowide"),
        ("Press Start 2P", "Press+Start+2P"),
        ("Major Mono Display", "Major+Mono+Display"),
    ],
    "frutiger-aero": [
        ("Nunito", "Nunito"),
        ("Poppins", "Poppins"),
        ("Quicksand", "Quicksand"),
        ("Comfortaa", "Comfortaa"),
    ],
}


def download_google_font(family_param: str, dest_dir: Path) -> list:
    """Download a font family from Google Fonts API.

    Returns list of saved file paths.
    """
    # Google Fonts CSS API returns @font-face with TTF URLs
    css_url = f"https://fonts.googleapis.com/css2?family={family_param}:wght@400;700&display=swap"
    headers = {
        # Request TTF format by using an older user agent
        "User-Agent": "Mozilla/4.0 (compatible; MSIE 8.0; Windows NT 6.1; Trident/4.0)"
    }

    try:
        resp = requests.get(css_url, headers=headers, timeout=TIMEOUT)
        resp.raise_for_status()
        css = resp.text
    except Exception as e:
        print(f"    CSS fetch failed for {family_param}: {e}")
        return []

    # Parse TTF URLs from CSS
    import re
    urls = re.findall(r'url\((https://fonts\.gstatic\.com/[^)]+\.ttf)\)', css)
    if not urls:
        # Try woff2 as fallback
        urls = re.findall(r'url\((https://fonts\.gstatic\.com/[^)]+)\)', css)

    saved = []
    for url in urls[:2]:  # Max 2 weights per font (regular + bold)
        try:
            font_resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
            font_resp.raise_for_status()

            # Extract filename from URL
            fname = url.split("/")[-1]
            if not fname.endswith((".ttf", ".woff2", ".otf")):
                # Build a reasonable name
                weight = "regular"
                if "700" in url or "Bold" in url:
                    weight = "bold"
                ext = ".ttf" if ".ttf" in url else ".woff2"
                fname = f"{family_param.replace('+', '_')}_{weight}{ext}"

            save_path = dest_dir / fname
            save_path.write_bytes(font_resp.content)
            saved.append(str(save_path))
        except Exception:
            continue

    return saved


def main():
    total = 0

    for style, fonts in STYLE_FONTS.items():
        style_dir = FONTS_DIR / style
        style_dir.mkdir(parents=True, exist_ok=True)

        print(f"\n--- {style} ---")
        for font_name, family_param in fonts:
            saved = download_google_font(family_param, style_dir)
            if saved:
                print(f"  {font_name}: {len(saved)} files")
                total += len(saved)
            else:
                print(f"  {font_name}: failed")
            time.sleep(0.3)

    print(f"\nTotal fonts downloaded: {total}")


if __name__ == "__main__":
    main()
