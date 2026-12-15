# Teletext 2077 rulebook

Pass motto, in the owner's words: "Cracked alien ware agi level software that provides innovative gold madness fun informative convenient addicting mesmerising jaw dropping tell your friends new website everyone goes on is the pass motto."

That sentence is the pass bar. An iteration that is merely correct, tidy, or familiar has not passed. Taste rule: never conservative, never boring. The only hard limits are readability, the performance budget, reduced motion, and no fabrication.

The look is Teletext 2077 plus original alien tech, with a playful retro-futurist cartoon-sci-fi energy: neon tube outlines, chunky rounded chrome, a transport-tube whoosh between pages, holographic panels, and, on Madd only, small original saucers. Do not use Futurama characters, logos, names, fonts, or any other copyrighted asset. Cheeky lines belong on loaders, empty states, and other UI chrome. Never joke about a victim, a defendant, or a crime.

Every future iteration scores itself against this file before it opens.

## 1. Content

- Zero fabrication. A summary restates the publisher. If the source does not say it, the record does not say it.
- Three tiers only. Tier 1 is an official body. Tier 2 is an established newsroom. Tier 3 is primary video. A standalone social clip is `videos_only` and labelled Tier 3 social video. Do not relabel an official film as social.
- Embed only. Never re-host a video file. Posters may be stills saved on this site.
- Honest stats. No fake view counts, no "safer than ever" claim, no "everything is worse." Trending may use only proxies named in the UI: more sources, newer, and a real case thread.
- UK contempt caution. Charged people are presumed innocent unless a court has convicted them. Do not name a complainant the publisher left unnamed.
- Never alter or drop a stored record. New rows are appended by id. A rebuild must leave every pre-existing object byte-identical.
- Dedupe safety test. `tests/test_dedupe_safety.py` must pass, including a full reprocess that keeps every row. Distinct YouTube films are distinct documents: the `v=` id is part of the URL.
- Educational explainers, campaign spots, and generic patrol films are not incident records.
- Stage candidates, then append by id. Report counts by platform and by tier.
- Harvester candidates (`tools/harvester/`) are staged, judged one by one against `docs/HARVESTER_JUDGE.md`, and only approved ids are appended by `tools/harvester/promote.py`. Anything doubtful is dropped.

## 2. Design system

Tokens live in `styles.css`. Type: Silkscreen for headlines, page numbers, and the ticker; IBM Plex Sans for reading; IBM Plex Mono for figures. Colour: broadcast black and blue-black, teletext red, yellow, cyan, and green. Light theme is the same signals printed on paper, with darker inks so text stays AA. Both themes keep body text on a solid panel, not on the animated field.

Motion: a tube whoosh between pages, a short tuning line, ticker, and the field. Reduced motion kills animation and draws one still frame of the field. Spacing is an 8px rhythm. Components: mast, fast-text keys, holographic deck, story panel, shelf rail, tile, facade, LED map. Page numbers flicker once on entry and then hold.

Field levels, saved on the device: Calm (quiet), Standard (default, louder), Madd (dense rain, faster radar, glitch, saucers). A slow frame steps the level down for that visit only.

## 3. Performance

- Lighthouse mobile performance 95 or above on Index and Videos.
- LCP under 2.5s. CLS under 0.05.
- JavaScript: `app.js` under 45KB transferred, catalogue under 180KB, no third-party script before a tap.
- No embed bytes before intent. No provider connection until hover, in-view, or play. At most two live iframes.
- Posters are local, responsive, and cached by the service worker with the pages.
- The field starts after idle time, caps device pixels, and skips frames to stay near 30fps.

## 4. Information architecture

| Page | File | Role |
|---|---|---|
| P100 | `index.html` | Shelves, then the tape |
| P150 | `live.html` | Newest clips by `posted_at` |
| P200 | `videos.html` | Every embeddable clip |
| P300 | `map.html` | LED map, replay, postcode |
| P400 | `stats.html` | Official figures, labelled as such |
| P500 | `cases.html` | Threads of ids, not merged records |
| P600 | `methodology.html` | How a row gets in |
| P000 | `p000.html` | Test card, no incident |
| — | `stories/<id>.html` | Watch page |

## 5. Habit, without dark patterns

All of this stays in `localStorage`. No account. No tracker.

- Watched state and a progress dot: opened, or finished. Do not invent a percentage.
- Watch later. Continue watching.
- Follow an area, a force, a category, or a case.
- New since last visit: a count and a badge, from the previous visit's clock. First visit says so.
- Near you: a saved town or postcode. Street-crime counts from data.police.uk are labelled with their month and are not the archive count.
- Next-clip autoplay is muted, only where the provider allows it, and there is a switch to turn it off.
- No streaks, no guilt, no fake urgency, no notification spam.

## 6. Scored checklist

Score each line 0 to 5 at the end of the iteration. The motto lines are the pass bar. A 3 is solid. A 5 is the thing you would reopen the next morning.

Motto: innovative, fun, informative, convenient, habit-forming with no dark patterns, mesmerising, jaw-dropping, shareable, broad appeal.

Craft: zero fabrication, tiers honest, embed only, records byte-identical, dedupe tests, AA both themes, reduced motion, Lighthouse at the budget, shelves and watch page, local-only habits, no dark patterns, never conservative.

## 7. Iteration log

### 01 — YouTube-feel

Branch `iteration/01-youtube-feel`, on top of Teletext 2077. Eleven new Tier 1 YouTube rows, all official, none merged into an old record. Three candidates were refused because dedupe would have folded them into an existing row. Reddit, TikTok, and X added nothing this pass: Reddit and several force sites returned 403 from this environment, and no new social clip was verified by hand.

Motto, scored 0–5, honestly: innovative 4, fun 4, informative 5, convenient 4, habit-forming with no dark patterns 4, mesmerising 4, jaw-dropping 3, shareable 4, broad appeal 3. Jaw-dropping stays at 3 because the desk is still a static archive with a loud skin, not a new kind of product. Broad appeal stays at 3 because the subject is UK incidents, not a general entertainment tube. Never conservative, never boring: 4. The rails are a broadcast desk, not a spreadsheet, and they still have to stay readable.

Craft: fabrication 5, tiers 5, embed only 5, records byte-identical 5, dedupe tests 5, reduced motion 5, shelves and watch page 4, local-only habits 4, no dark patterns 4. Lighthouse for this pass is still the previous gzipped mobile run (Index 99, Videos 98) until a fresh run is recorded on this head. No embed is requested before intent.
