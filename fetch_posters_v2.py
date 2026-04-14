"""Re-fetch poster styles with text-heavy/typography-focused queries."""

import sys
import time
sys.path.insert(0, ".")

from zettel_fetch.fetcher import fetch_layout

# Every query emphasizes visible text, lettering, typography layout
POSTERS = {
    "art-nouveau": [
        "Art Nouveau poster with text lettering Alphonse Mucha typography",
        "Art Nouveau typographic poster ornamental lettering vintage",
        "Jugendstil poster design with headline text decorative",
    ],
    "constructivism": [
        "Russian Constructivist poster bold typography text layout",
        "Constructivism poster with Cyrillic text graphic design",
        "Soviet propaganda poster text heavy typographic composition",
    ],
    "republic-of-designers": [
        "Czech avant-garde poster typography Karel Teige text layout",
        "Devetsil typographic poster design Czech text composition",
        "Czech Constructivist poster with text layout 1920s",
    ],
    "art-deco": [
        "Art Deco poster with text typography headline vintage lettering",
        "Art Deco typographic poster design Cassandre text layout",
        "Art Deco travel poster bold lettering text composition",
    ],
    "swiss-style": [
        "Swiss International Typographic Style poster text grid layout",
        "Josef Muller-Brockmann poster typography Helvetica text",
        "Swiss Style poster design text heavy grid composition",
    ],
    "plakatstil": [
        "Plakatstil poster with bold text Lucian Bernhard lettering",
        "Sachplakat poster design typography headline text",
        "German poster bold text flat color Plakatstil lettering",
    ],
    "psychedelic": [
        "Psychedelic rock poster with text lettering Wes Wilson",
        "Psychedelic concert poster hand lettering text heavy",
        "1960s psychedelic poster typographic design with text",
    ],
    "punk-rock": [
        "Punk rock flyer ransom note text cut paste typography",
        "Punk gig poster text heavy DIY typographic layout",
        "Punk zine page text collage typography layout",
    ],
    "xerox-art": [
        "Xerox art zine page text heavy photocopy typography",
        "Copy art text layout zine punk typography page",
        "Photocopy art with text experimental typography layout",
    ],
    "new-wave": [
        "New Wave graphic design poster text typography Wolfgang Weingart",
        "Postmodern typographic poster text heavy deconstructed layout",
        "New Wave poster design overlapping text experimental typography",
    ],
    "memphis-style": [
        "Memphis design poster with bold text typography colorful",
        "Memphis style typographic poster layout text geometric",
        "Memphis Milano graphic design poster text heavy",
    ],
    "rave-posters": [
        "Rave flyer text heavy 1990s acid house typography lineup",
        "Rave event flyer with text DJ lineup typographic layout",
        "90s rave poster flyer bold text neon typography",
    ],
    "frutiger-aero": [
        "Frutiger Aero web design text layout glossy typography",
        "Skeuomorphic UI design with text labels typography",
        "Y2K web design poster text heavy clean typography layout",
    ],
}


def main():
    total = 0
    for style, queries in POSTERS.items():
        print(f"\n--- {style} ---")
        result = fetch_layout(style, queries, parent="posters", count=10,
                             extra_tags=["text-heavy", "typographic-layout"])
        print(f"  Downloaded {result['downloaded']} images to {result['dest_dir']}")
        total += result["downloaded"]
        time.sleep(1)

    print(f"\nTOTAL: {total} text-heavy poster images")


if __name__ == "__main__":
    main()
