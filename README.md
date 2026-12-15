# Safer Than Ever UK — archive and static site

A chronological, public-record archive of reported UK safety incidents, court outcomes and official statistics. Neutral summaries; every entry links to its sources.

## Layout

```
safer-than-ever-uk/
├── data/
│   ├── incidents.json        # source of truth for entries (newest first)
│   └── official-stats.json   # ONS, Home Office outcomes, MoJ prison & sentencing figures
├── build.py                  # generates the static site from data/*.json
├── index.html                # archive front page: stats strip, filters, weeks → days → entries
├── stats.html                # official statistics page
├── days/YYYY-MM-DD.html      # one "daily edition" page per date, with newer/older navigation
├── weeks/YYYY-Www.html       # one weekly edition page per ISO week
├── styles.css, app.js        # styling; client-side search/filter; lazy X embeds
├── .nojekyll                 # GitHub Pages: serve files as-is
└── _sources/                 # downloaded official spreadsheets used to verify figures (not part of the site)
```

## Rebuilding

```bash
python3 build.py
```

Append new objects to `data/incidents.json` → `incidents` (unique `id`), then run `build.py`. The build validates ids/dates/sources, re-sorts newest first, regenerates `days/` and `weeks/`, and fails on duplicate ids. No dependencies beyond Python 3 standard library. All links are relative, so the folder works opened locally (`file://`), on GitHub Pages (root or project sub-path) or any static host.

## `data/incidents.json` schema

Top level: `schema_version`, `generated`, `sort`, `incidents[]`.

| field | meaning |
|---|---|
| `id` | unique slug, `YYYY-MM-DD-place-topic` |
| `date` | ISO date used for chronological placement (incident date for open cases; court/sentencing date for outcomes) |
| `date_basis` | what `date` refers to (e.g. `incident`, `sentencing`, `report date`) |
| `reported_date` | date of first/main report used |
| `location`, `region`, `nation` | place; UK region (London, South East, Scotland, Wales, Northern Ireland …); nation |
| `category` | e.g. Attempted abduction, Knife crime, Sexual offences, Robbery, Murder / homicide, Public disorder |
| `title`, `summary` | neutral headline and factual summary |
| `stage` | reported / charged / convicted / sentenced … |
| `sentence` | exact sentence as reported, or `null` |
| `priority` | optional `true` for flagged cases |
| `sources[]` | `{ title, publisher, url, published_date }` — at least one verified URL |
| `videos[]` | `{ platform: "youtube"\|"x"\|"news", url, embed_url, title }`. YouTube URLs render as responsive iframes (youtube-nocookie); X status URLs render as X blockquote embeds (link fallback when offline or opened via file://); otherwise a video link card to the source page. No video files are stored locally. |

## `data/official-stats.json` schema

Top level sections: `ons_crime` (with `csew` and `police_recorded_crime` side by side, plus `recording_practice_context`), `home_office_crime_outcomes`, `moj_prison_population`, `moj_sentencing`. Each section has `release_title`, `publisher`, `release_date`, `source_url` and verified key metrics.

## v2 (11 Dec 2026): collector, backfill, tiers, trends

- `collect.py` polls every enabled source in `data/feeds.json` (RSS/Atom + the Met newsroom HTML), classifies, geotags (`data/gazetteer.json`), tiers and de-duplicates.
  - `python3 collect.py [--days 14] [--dry-run] [--rebuild]`
  - `python3 collect.py --backfill cps --since 2024-01-01` (CPS news archive, crime-type filtered)
  - `python3 collect.py --backfill judiciary-scot --since 2024-01-01` (Judiciary of Scotland sentencing statements)
- Storage: `data/incidents.json` (combined, newest first) + monthly shards `data/incidents/YYYY-MM.json`; `data/search-index.js` is generated for instant search.
- Verification tiers: `tier1_official` (police/CPS/judiciary/NCA), `tier2_newsroom` (BBC, Sky, Standard, Reach, Newsquest), `tier3_video_evidence` (police/newsroom-published footage with no charge known at publication; see `prosecution_status`).
- `data/official-stats.json`: `series` (multi-year ONS/Home Office/MoJ series read from `_sources/`), `milestones`, `outcomes_gap` (charge vs no-suspect rates by offence group), `prison_trend`.
- Pages: `index.html`, `days/`, `weeks/`, `months/` (+ `months/index.html`), `stats.html` (inline SVG charts, solved-vs-unsolved table), `methodology.html`.
- `feeds.json` -> `skipped_feeds` lists sources that returned 403/404 (BTP, Met/most single-force police.uk sites, GB News, Police Scotland, LBC).
- X / Tier 3 ingest: see `tools/x_video_ingest.md`.

## v3 (11 Dec 2026): deduplicated stories, photos, stage tags, social feed

- `dedupe.py` clusters articles about the same incident/case (same URL, police ref, shared person/case name within 30 days, or high TF-IDF similarity within 14 days with place/offence guards; official desks and different named people never merge on text alone; a later conviction is never merged into an earlier fresh report). Each story keeps the best clean headline, every source (deduped by URL, with tier), highest tier, all videos/tags and the most informative neutral standfirst. It also sets `stage_tag` (Breaking / Fresh / Charged / Convicted / Appeal) and cross-links Convicted stories to earlier reports (`original_fresh_id`, `linked_story_ids`, `later_update_ids`). `python3 dedupe.py [--dry-run] [--since YYYY-MM-DD]` prints an audit log (`dedupe_audit.log`).
- `enrich_photos.py` reads og:image / twitter:image / JSON-LD images from each story's own source pages (https only), filters logos/crests/stock/default cards and strips any image repeated across more than 2 stories. Fields: `image_url`, `image_source`, `image_alt`, `image_publisher`.
- `collect.py` runs dedupe + stage tags + cross-links + photo enrichment on every run (`--no-photos` to skip).
- `index.html` is an endless reverse-chronological feed streaming `data/incidents/YYYY-MM.json`; `videos.html` is the same feed limited to stories with video. Each story has a permalink at `stories/<id>.html`. Filters (category, region, tier, date range, has-video) live in the URL. Needs http(s).

## Safer Than Ever

`python3 build.py` is still the only build. It writes the feed, story pages, the LED map, case threads, posters, feeds (`feed.xml`, `feed.atom`, `feed.json`, and the `videos.*` set), the manifest and `sw.js`.

`python3 collect.py --reddit` (or `python3 reddit_collect.py`) stages UK crime and safety videos from public Reddit JSON into `data/inbox/reddit-staging.json`. It does not modify `data/incidents.json`. Check each candidate before adding it to the archive.
