"""Batch fetch all reference categories for the vault."""

import sys
import time
sys.path.insert(0, ".")

from zettel_fetch.fetcher import fetch_layout, fetch_fonts

# -----------------------------------------------------------------------
# MANUSCRIPTS (under layouts/manuscripts/)
# -----------------------------------------------------------------------
MANUSCRIPTS = {
    "persian": [
        "Persian illuminated manuscript page high resolution",
        "Persian miniature painting manuscript calligraphy",
        "Shahnameh manuscript page illustration",
    ],
    "slavic": [
        "Slavic illuminated manuscript page medieval",
        "Old Church Slavonic manuscript calligraphy page",
        "Russian medieval manuscript illumination",
    ],
    "french": [
        "French illuminated manuscript Book of Hours page",
        "Tres Riches Heures manuscript page high resolution",
        "French Gothic manuscript illuminated page",
    ],
    "mozarabic": [
        "Mozarabic manuscript page Beatus illustration",
        "Mozarabic illuminated manuscript Spain medieval",
        "Beatus of Liebana manuscript page high resolution",
    ],
}

# -----------------------------------------------------------------------
# POSTER STYLES (under layouts/posters/)
# -----------------------------------------------------------------------
POSTERS = {
    "art-nouveau": [
        "Art Nouveau poster Alphonse Mucha high resolution",
        "Art Nouveau typography poster design vintage",
        "Jugendstil poster lettering ornamental",
    ],
    "constructivism": [
        "Russian Constructivism poster El Lissitzky Rodchenko",
        "Constructivist poster typography bold geometric",
        "Soviet avant-garde poster design high resolution",
    ],
    "republic-of-designers": [
        "Czech avant-garde poster Karel Teige typography",
        "Republic of Designers poster Devetsil Czech",
        "Czech Constructivist poster 1920s typography",
    ],
    "art-deco": [
        "Art Deco poster typography high resolution vintage",
        "Art Deco graphic design poster Cassandre",
        "Art Deco travel poster lettering geometric",
    ],
    "swiss-style": [
        "Swiss International Style poster Josef Muller-Brockmann",
        "Swiss typography poster grid design Helvetica",
        "International Typographic Style poster high resolution",
    ],
    "plakatstil": [
        "Plakatstil poster Lucian Bernhard Sachplakat",
        "Sachplakat German poster design flat color",
        "Plakatstil poster typography bold simple",
    ],
    "psychedelic": [
        "Psychedelic rock poster 1960s San Francisco high resolution",
        "Psychedelic poster Wes Wilson Victor Moscoso",
        "Psychedelic concert poster lettering art",
    ],
    "punk-rock": [
        "Punk rock poster design Jamie Reid ransom note",
        "Punk gig poster DIY typography collage",
        "Punk zine design cut paste typography",
    ],
    "xerox-art": [
        "Xerox art photocopy collage zine",
        "Copy art xerography experimental print",
        "Photocopy art punk zine high contrast",
    ],
    "new-wave": [
        "New Wave graphic design poster Wolfgang Weingart",
        "New Wave typography poster April Greiman",
        "Postmodern graphic design poster 1980s",
    ],
    "memphis-style": [
        "Memphis design group poster Ettore Sottsass",
        "Memphis style graphic design bold pattern geometric",
        "Memphis Milano design poster typography",
    ],
    "rave-posters": [
        "Rave flyer design 1990s acid house",
        "Rave poster flyer electronic music 90s",
        "Acid house rave flyer typography neon",
    ],
    "frutiger-aero": [
        "Frutiger Aero design aesthetic glossy gradient",
        "Skeuomorphism UI design poster glossy",
        "Y2K Frutiger Aero graphic design bubble",
    ],
}

# -----------------------------------------------------------------------
# ASSOCIATED FONTS (search queries for each poster style)
# -----------------------------------------------------------------------
FONT_QUERIES = {
    "art-nouveau": [
        "Art Nouveau font free download TTF OTF",
        "Arnold Bocklin font download",
    ],
    "constructivism": [
        "Constructivist font free download geometric bold",
        "Rodchenko font TTF free download",
    ],
    "art-deco": [
        "Art Deco font free download display TTF",
        "Broadway font art deco free download",
    ],
    "swiss-style": [
        "Helvetica Neue font free TTF download",
        "Akzidenz Grotesk font free download",
    ],
    "plakatstil": [
        "Block heavy font free download TTF",
        "Plakatstil display font bold free download",
    ],
    "psychedelic": [
        "Psychedelic font free download 60s groovy TTF",
        "Wes Wilson psychedelic lettering font free",
    ],
    "punk-rock": [
        "Punk font ransom note free download TTF",
        "Sex Pistols punk font free download",
    ],
    "new-wave": [
        "New Wave postmodern font free download TTF",
        "Emigre font free download deconstructed",
    ],
    "memphis-style": [
        "Memphis style font bold geometric free TTF",
        "Postmodern bold display font free download",
    ],
    "rave-posters": [
        "Rave flyer font free download acid house TTF",
        "90s techno font free download futuristic",
    ],
    "frutiger-aero": [
        "Frutiger font free download TTF",
        "Segoe UI clean font free download",
    ],
}


def main():
    total_images = 0
    total_fonts = 0

    # Fetch manuscripts
    print("=" * 60)
    print("MANUSCRIPTS")
    print("=" * 60)
    for style, queries in MANUSCRIPTS.items():
        print(f"\n--- {style} ---")
        result = fetch_layout(style, queries, parent="manuscripts", count=10)
        print(f"  Downloaded {result['downloaded']} images to {result['dest_dir']}")
        total_images += result["downloaded"]
        time.sleep(1)

    # Fetch poster styles
    print("\n" + "=" * 60)
    print("POSTER STYLES")
    print("=" * 60)
    for style, queries in POSTERS.items():
        print(f"\n--- {style} ---")
        result = fetch_layout(style, queries, parent="posters", count=10)
        print(f"  Downloaded {result['downloaded']} images to {result['dest_dir']}")
        total_images += result["downloaded"]
        time.sleep(1)

    # Fetch fonts
    print("\n" + "=" * 60)
    print("FONTS")
    print("=" * 60)
    for style, queries in FONT_QUERIES.items():
        print(f"\n--- {style} fonts ---")
        result = fetch_fonts(style, queries, count=3)
        print(f"  Downloaded {result['downloaded']} fonts to {result['dest_dir']}")
        total_fonts += result["downloaded"]
        time.sleep(0.5)

    print(f"\n{'=' * 60}")
    print(f"TOTAL: {total_images} images, {total_fonts} fonts")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
