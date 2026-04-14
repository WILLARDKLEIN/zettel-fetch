# zettel-fetch

> Reference image harvester with Zettelkasten indexing.
> Built to feed the [`composer`](https://github.com/WILLARDKLEIN/composer) pipeline — IPAdapter style banks, typography references, font catalogs.

---

## What it does

Given an artist name, a layout style, or a font query, `zettel-fetch` searches the web, downloads a curated batch, and writes a Zettelkasten-style index card for every image — provenance, query, tags, dimensions — so the vault stays browseable and the composer's IPAdapter / typography agents can find what they need.

```
vault/
├── artists/
│   └── alphonse-mucha/
│       ├── 001.jpg
│       ├── 001.md          ← Zettel card
│       └── …
├── layouts/
│   └── art-nouveau/
└── fonts/
```

## Three harvesters

| Tool | What it pulls | Used by |
|---|---|---|
| `fetch_artist` | Reference works for IPAdapter style transfer | composer SDXL Pass 2 |
| `fetch_layout` | Posters / manuscripts in a named style (Art Deco, Constructivism, Mozarabic, …) | composer typography agent |
| `fetch_fonts` | Font specimens & display lettering | typography vault, font catalog |

## Quick use

```python
from zettel_fetch.fetcher import fetch_artist, fetch_layout

fetch_artist("Alphonse Mucha", count=20)
fetch_layout("art-nouveau", queries=[
    "Art Nouveau poster with text lettering Alphonse Mucha typography",
    "Jugendstil poster design with headline text decorative",
])
```

Or run a curated batch:

```
python fetch_posters_v2.py     # 5 styles × ~3 queries — text-heavy poster layouts
python fetch_all.py            # everything in the canonical artist + layout list
python build_gallery.py        # rebuild HTML gallery index over the vault
```

## Companion repos

- [`reference-vault`](https://github.com/WILLARDKLEIN/reference-vault) — the vault this fills
- [`composer`](https://github.com/WILLARDKLEIN/composer) — the consumer
