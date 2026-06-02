# Session Log — 2026-06-02 — Italian Renaissance vault expansion

## Goal
Beef up the vault's **general-image / IPAdapter artist references** (the `artists/`
category). It was shallow — only 2 modern artists (kazuma-kaneko, makoto-kobayashi)
— while the textographer side (`layouts/posters`, `manuscripts`) was already deep.
User wanted Italian Renaissance painters, **especially Sienese**, filled out thoroughly.

## What shipped
- **27 Italian Renaissance painters × 12 images = 324 references**, all with zettel
  cards, all verified visible to `style_pool` (artist-category entries 13 → 337).
- New tool `fetch_commons_artists.py` (Wikimedia Commons source).
- Bug fix in `zettel_fetch/zettel.py` (card filename collision).

## Why Wikimedia Commons, not the existing DuckDuckGo path
`zettel_fetch/search.py` depends on `duckduckgo_search`, which is uninstalled AND
deprecated (DDG blocked the API). For canonical Old Master paintings DDG image
scraping would also be low quality. Commons is public-domain, curated, high-res
(many 3000–5000px), and has a clean no-key API. The existing `download` + `zettel`
machinery is source-agnostic (takes `{image,title,source}` dicts), so the new
fetcher reuses it and only swaps the search source.

## Roster (option chosen: broad ~27, 12 imgs each)
User-named: Piero della Francesca, Masaccio, Giotto, Ambrogio + Pietro Lorenzetti,
Giovanni di Paolo, Paolo Uccello. Core Sienese: Duccio, Simone Martini, Sassetta,
Sano di Pietro, Bartolo di Fredi, Taddeo di Bartolo. Extended: Matteo di Giovanni,
Lippo Memmi, Domenico di Bartolo, Vecchietta, Cimabue, Gentile da Fabriano,
Pisanello, Lorenzo Monaco. Florentine/Umbrian: Fra Angelico, Benozzo Gozzoli,
Mantegna, Botticelli, Ghirlandaio, Filippo Lippi.

## Problems hit + fixes (in order)
1. **SSL CERTIFICATE_VERIFY_FAILED** on every https call. Machine is behind a
   TLS-intercepting proxy whose root CA is in the Windows store but not in certifi.
   Fix: build a CA bundle at runtime from Windows ROOT/CA stores via
   `ssl.enum_certificates`, set `session.verify` to it. (truststore/pip_system_certs
   not installed; no install needed.)
2. **403** from Commons for default python-requests UA → send descriptive User-Agent.
3. **429 storm** — `upload.wikimedia.org` rate-limits bots; first run died after 24
   images. Fix: ~1.2s spacing + exponential backoff honoring `Retry-After`. Zero 429s after.
4. **Dedup bug** — initial `title[:24]` key collapsed every "<Full Name> - ..."
   filename into one key, gutting long-named artists (Duccio 2, Ghirlandaio 2).
   Fix: dedup on full title.
5. **Card collision (zettel.py)** — cards named `{timestamp_sec}_{slug[:60]}`; 12
   cards/artist written in the same second overwrote each other for long-named
   artists (silent loss; 324 imgs but only 305 cards). Fix: append the image's
   unique stem hash to the card filename. Surgical, benefits all fetch paths.

## Result
27 × 12 = 324 images, full image↔card parity, all indexed by style_pool with
mood=ornate, ipadapter_weight=0.6, tags `italian-renaissance` + per-artist style tags.

## Minor noise accepted (not curated out)
A handful of topical near-misses (e.g. a 19thC "Cimabue meeting Giotto" painting,
an Avignon cathedral-porch photo). Harmless for IPAdapter refs that downscale to
~512px and still carry the Renaissance-fresco aesthetic. NONART_TOKENS reject list
already drops the clear non-art (statues, campanile, monuments, stamps, medals-photos).

---

# Post-minimalist aesthetic (same day, follow-on)

User: "let's go down a post minimalist aesthetic." Chose **both registers** (fine-art
process + design/editorial) and **both targets** (artists/ IPAdapter shelf + layouts/
typographer shelf).

## Artist shelf (process / anti-form post-minimalism) — DONE
**126 images across 14 artists**, full image↔card parity, in `artists/` tagged
`post-minimalism` + `process-art` + per-artist tags. style_pool artist entries now 463
(324 renaissance + 126 post-min + 13 prior). Roster: Eva Hesse, Richard Serra, Robert
Morris, Bruce Nauman, Lynda Benglis, Barry Le Va, Richard Tuttle, Lee Bontecou, Keith
Sonnier, Jackie Winsor, Sol LeWitt, Dorothea Rockburne, Lygia Clark, Helio Oiticica.
(Sol LeWitt wall drawings = line-instruction art, directly plotter-relevant.)

Source decision: these are 20th-C / copyrighted, so Commons is public-domain-thin for
studio works — BUT their public installations are heavily CC-photographed and DO live on
Commons (Serra 29, LeWitt 26, Hesse 28, Nauman 19, Benglis 23, Oiticica 25, Morris 21
candidates ≥700px). So used the proven Commons fetcher (`--roster postmin`). 9 artists hit
12; 5 are CC-scarce: Barry Le Va 3, Lee Bontecou 3, Jackie Winsor 1, Dorothea Rockburne 4,
Lygia Clark 7.

New tool `fetch_openverse.py` (Openverse API, for CC content Commons lacks) was built to
top up the thin 5, but **anonymous Openverse is unusable for batch**: it returns 200 for a
single request then sticky-blocks the IP with 401/429 once a burst is detected — does not
reset across minutes of backoff. Single smoke-test requests worked; the 14-artist and even
5-artist runs all failed. To use Openverse for real, register an OAuth app token
(client_credentials) — left as a future option. The thin 5 are also genuinely scarce in the
CC pool (rarely photographed), so a token would only marginally help.

## Design / editorial register — DONE as a typographer style preset
No CC source exists for design portfolios (Openverse ~1-2 hits; Behance/Dribbble/blogs not
CC/indexed; DDG dead), so encoded post-minimalism as a typographer STYLE rather than an
image shelf — the right fit for how the creative-typography agent consumes direction.
Added `posters/post-minimalist` (Swiss pushed to extreme void) across 4 wiring points in
the composer repo (C:/Users/Willard/ComfyUI/claude_interface/lite2/):
- typography/vault_fonts.py: STYLE_FONT_MAP (Inter/Archivo/Manrope/Space Grotesk Light +
  IBM Plex Mono/Space Mono), STYLE_HERSHEY_MAP, STYLE_ILLUMINATED_MAP
- typography/deformations.py: expand_tracking factor 1.7
- typography/style_layout_presets.json: 2 variants, 70-85% negative space, single off-center
  light headline, one narrow body column, tiny caption
- motifs/style_motif_recipes.json: hairline single_rule only, no corners/edges
Select via job_config `vault_subcat: "posters/post-minimalist"` or a director's-brief style.
No vault images required (typographer falls back to depth-based placement). Not yet
render-tested visually.
NOTE: style_motif_recipes.json showed a huge git diff vs HEAD — that is a PRE-EXISTING
uncommitted reformat (indent 2->1 + added manuscript recipes), not from this work; my
addition is just the one post-minimalist key (ascii-escaping preserved).

## Not done (left for user)
- No git commits. `zettel-fetch` and the `reference-vault` (F:/dump/Pictures/vault,
  github.com/WILLARDKLEIN/reference-vault) repos have uncommitted changes:
  new script, zettel.py fix, 324 new images + 324 cards.
- To extend the roster: add tuples to `ROSTER` in `fetch_commons_artists.py`, rerun.
  `--only "Name"` and `--count N` supported; resumable (skips artists already at count).
