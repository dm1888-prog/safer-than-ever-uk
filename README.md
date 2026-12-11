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

Append new objects to `data/incidents.json` → `incidents` (unique `id`), then run `build.py`. The build validates ids/dates/sources, re-sorts newest first, regenerates `days/` and `weeks/`, and fails on duplicate ids. No dependencies beyond Python 3 standard library. All links are relative, so the folder works opened locally (`file://`), on GitHub Pages (root or project sub-path such as `/safer-than-ever-uk/`) or any static host.

## Publishing on GitHub Pages

Static files, including `.nojekyll`, live at the repository root, so either Pages source works:

- **GitHub Actions.** `.github/workflows/pages.yml` deploys the repository root on every push to `main` and on `workflow_dispatch`, using `actions/checkout@v4`, `actions/configure-pages@v5`, `actions/upload-pages-artifact@v3` and `actions/deploy-pages@v4`. In the repository settings, set Pages → Build and deployment → Source to **GitHub Actions**.
- **Branch root.** Set Source to **Deploy from a branch**, branch `main`, folder `/ (root)`. `.nojekyll` tells GitHub not to run Jekyll, so `days/`, `weeks/` and `data/` are served as-is.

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
