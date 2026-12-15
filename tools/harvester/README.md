# Safer Than Ever UK: video harvester

Finds fresh, authentic UK crime / safety / disorder / road-safety / police-incident **videos** across public platforms and **stages**
them, in the archive's own record schema, for a judge to approve. It is embed-only: it stores metadata plus the platform's own
embed URL and never downloads or re-hosts a video. Every text field comes from the source post (headlines are the post's own words,
trimmed). Standalone social clips are `videos_only: true` and are shown by the site as **Tier 3 social video**.

**It never writes to `data/incidents.json`.** It reads the archive for dedupe, checks it is byte-identical before and after each run,
and refuses to write any output under `data/`. Records enter the archive only through `promote.py`, for ids a judge approved
(`docs/HARVESTER_JUDGE.md`).

## Layout
| Path | What |
|---|---|
| `harvest.py` | CLI entry point (`plan`, `run`) |
| `promote.py` | `sheet` (read-only judge worksheet) and `promote` (append approved ids; dry run by default) |
| `harvester/` | the package: `net` (polite client, honest User-Agent, per-host pacing, record/replay), `ids`, `adapters/` (X bridge, YouTube RSS, Bluesky, Dailymotion, Reddit via Arctic Shift, Met newsroom), `linkmine`, `enrich`, `signals`/`score` (rules), `judge` (optional model second opinion), `events` (same-incident clustering), `dedupe`, `embedcheck`, `schema`, `queries`, `pipeline`, `paths`, `cli` |
| `eval/` | regression gate: `gold.jsonl` (a public-safe subset of the labelled set: sexual-offence, child and explicit items removed), `evaluate.py`, and a frozen archive snapshot so the gate does not drift as the archive grows |
| `EXPERIMENTS.md` | every round, metric, failure and the "impossible → workaround" log (written before the port; paths in it are from the original workspace) |
| `runs/`, `staging/`, `state/` | working data, git-ignored |

Tests are in `tests/harvester_tests/`.

## Run it
```bash
pip install -r tools/harvester/requirements.txt          # requests (+ pytest for the tests)
# 1) plan the X calls (a Thompson-sampling bandit over query arms; budget = number of X calls)
python3 tools/harvester/harvest.py plan --run runs/R --hours 6 --budget 10
# 2) X bridge (below): execute tools/harvester/runs/R/x_plan.json with the X connector, write tools/harvester/runs/R/x/<arm>_p<page>.json
# 3) gather every other source, score, embed-check, dedupe, cluster, stage
python3 tools/harvester/harvest.py run --run runs/R --hours 6 --known tools/harvester/staging/previous.json
#    -> tools/harvester/staging/candidates.json
# 4) judge (docs/HARVESTER_JUDGE.md), then promote only approved ids
python3 tools/harvester/promote.py sheet   tools/harvester/staging/candidates.json
python3 tools/harvester/promote.py promote tools/harvester/staging/candidates.json --allow-file tools/harvester/staging/approved.txt          # dry run
python3 tools/harvester/promote.py promote tools/harvester/staging/candidates.json --allow-file tools/harvester/staging/approved.txt --apply
```
Relative `--run`/`--out` paths resolve against `tools/harvester/`. `--no-x` runs every source except X. `--sources a,b` limits sources.
`--until ISO` runs a time-shifted historical window (for tests). `--known a.json b.json` treats earlier staged outputs as already harvested.
A 6-hour window costs about 10 X calls (25 posts each); the owner's X limit is 1,000 calls/day and 30/minute, shared with other routines.

### X bridge
X search needs the X connector, so the plan is executed by whoever holds it (the routine agent). For each entry in
`x_plan.json → calls` (`arm`, `query`, `page`; the query already contains `has:videos -is:retweet`): call `searchPostsAll` with
`max_results: 25`, `start_time` = the plan's `start_time`, `sort_order: "recency"`, `expansions: ["attachments.media_keys","author_id"]`,
`media.fields: ["duration_ms","media_key","preview_image_url","type"]`, `post.fields: ["attachments","created_at","public_metrics","text","entities","lang","possibly_sensitive"]` and
`user.fields: ["description","id","location","name","public_metrics","username"]` (use `next_token` for page 2), pause about 2.6 s between calls, and save
`{"query_id": arm, "query": query, "fetched_at": <iso>, "adapter": "x-search", "response": <the raw result>}` as `runs/R/x/<arm>_p<page>.json`.
Stop at a 429; a partial run is fine.

## Rules it follows
Public endpoints only; one honest User-Agent; per-host gaps; no login, no proxies, no block evasion (blocks are logged in `report.json → http`
and worked around only through sanctioned public alternatives; see EXPERIMENTS.md). It skips gore/NSFW, sexual-offence social clips,
clips where a child is involved (sent to review), vigilantism, recycled clips (markers, dated events, 72 h freshness from platform timestamps),
campaign/advice content and foreign incidents. These rules are a pre-filter: **the judge step decides**.

## Honest numbers
On untouched windows the rules alone reached about 82-83% live precision, so a judge is mandatory (see `EXPERIMENTS.md`, round 2).
`python3 -m pytest tests/harvester_tests` runs the harvester suite and the promote/guard tests; from `tools/harvester/`,
`python3 -m eval.evaluate --split test --no-embed` is the gold gate.
