"""CLI for zettel-fetch."""

import argparse
import json
import sys

from .fetcher import fetch_artist, fetch_typography
from .client import VaultClient


def main():
    parser = argparse.ArgumentParser(
        description="zettel-fetch: Web reference image harvester with Zettelkasten indexing"
    )
    sub = parser.add_subparsers(dest="command")

    # Artist fetch
    p_artist = sub.add_parser("artist", help="Fetch artist reference images")
    p_artist.add_argument("name", help="Artist name (e.g. 'Makoto Kobayashi')")
    p_artist.add_argument("-n", "--count", type=int, default=10, help="Number of images")
    p_artist.add_argument("-t", "--tags", nargs="*", default=[], help="Extra tags")

    # Typography fetch
    p_typo = sub.add_parser("typography", help="Fetch typography reference images")
    p_typo.add_argument(
        "subcategory",
        choices=["manuscripts", "lettering", "layouts", "calligraphy", "display"],
        help="Typography subcategory",
    )
    p_typo.add_argument("-q", "--query", default="", help="Refinement query")
    p_typo.add_argument("-n", "--count", type=int, default=10, help="Number of images")
    p_typo.add_argument("-t", "--tags", nargs="*", default=[], help="Extra tags")

    # Query vault
    p_query = sub.add_parser("query", help="Query the vault for references")
    p_query.add_argument("-c", "--category", help="Filter by category")
    p_query.add_argument("-s", "--subcategory", help="Filter by subcategory")
    p_query.add_argument("-a", "--artist", help="Filter by artist")
    p_query.add_argument("--tags", nargs="*", help="Filter by tags")

    # Stats
    sub.add_parser("stats", help="Show vault statistics")

    args = parser.parse_args()

    if args.command == "artist":
        print(f"Fetching {args.count} images for {args.name}...")
        result = fetch_artist(args.name, count=args.count, extra_tags=args.tags)
        print(f"Downloaded {result['downloaded']} images to {result['dest_dir']}")
        print(f"Created {len(result['cards'])} zettel cards")
        for img in result["images"]:
            print(f"  {img}")

    elif args.command == "typography":
        print(f"Fetching {args.count} {args.subcategory} images...")
        result = fetch_typography(
            subcategory=args.subcategory,
            query=args.query,
            count=args.count,
            extra_tags=args.tags,
        )
        print(f"Downloaded {result['downloaded']} images to {result['dest_dir']}")
        print(f"Created {len(result['cards'])} zettel cards")
        for img in result["images"]:
            print(f"  {img}")

    elif args.command == "query":
        vault = VaultClient()
        entries = vault.query(
            category=args.category,
            subcategory=args.subcategory,
            artist=args.artist,
            tags=args.tags,
        )
        if not entries:
            print("No matching entries found.")
        else:
            print(f"Found {len(entries)} entries:")
            for e in entries:
                print(f"  [{e.zettel_id}] {e.category}/{e.subcategory} - {e.artist or 'n/a'} - {e.source_path}")

    elif args.command == "stats":
        vault = VaultClient()
        s = vault.stats()
        print(f"Total references: {s['total']}")
        for cat, count in sorted(s.get("by_category", {}).items()):
            print(f"  {cat}: {count}")

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
