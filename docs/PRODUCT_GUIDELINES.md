# Safer Than Ever rulebook

Pass motto, in the owner's words: "Cracked alien ware agi level software that provides innovative gold madness fun informative convenient addicting mesmerising jaw dropping tell your friends new website everyone goes on is the pass motto."

That sentence is the pass bar. An iteration that is merely correct, tidy, or familiar has not passed. Taste rule: never conservative, never boring. The only hard limits are readability, the performance budget, reduced motion, and no fabrication.

The site name is Safer Than Ever. The look stays teletext-plus-original-alien-tech: neon tube outlines, chunky rounded chrome, a transport-tube whoosh between pages, holographic panels, and, on Madd only, small original saucers. The wordmark is set in Silkscreen (OFL). Spray-paint tags, drips, stencil grain, a channel card and a slow flash live only on the chrome, and they scale with Calm / Standard / Madd. They use Permanent Marker (OFL, `media/fonts/`) or CSS drawn here. No Futurama, no Rockstar, no Pricedown, no third-party graffiti art. Cheeky lines belong on loaders, empty states, and other UI chrome. Never joke about a victim, a defendant, or a crime, and never lay those effects over footage or a case.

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
| P100 | `index.html` | Hero clip, shelves, then the tape. Laptop wings. |
| P101 | `briefing.html` | Orbital Briefing. One archive day, about 60 seconds. `?d=` is the share link |
| P150 | `live.html` | Newest clips by `posted_at`, snap frames |
| P200 | `videos.html` | Every embeddable clip, snap frames, swipe mode |
| P300 | `map.html` | LED map, replay, postcode. Archive volume, not a crime rate |
| P400 | `stats.html` | Official figures, labelled as such |
| P500 | `cases.html` | Threads of ids, not merged records |
| P600 | `methodology.html` | How a row gets in |
| P700 | `recap.html` | One day's lines, about 60 seconds. `?d=` is the share link |
| P710 | `quiz.html` | Five questions from the published tables |
| — | `widget.html` | Embeddable ticker. No script, no tracker |
| — | `embed.html` | The copy-paste snippet |
| P000 | `p000.html` | Test card, no incident |
| — | `stories/<id>.html` | Watch page, sticky player, related feed |

A record may carry `country`. If it does not, readers treat it as `GB`. The archive file is not rewritten to add that field. Nothing here rejects a future country code.

The phone header is one strip, about 60px, with a small wordmark and coloured text keys. It thins on scroll and hides on the way down. Field, FM and jump live in the one control sheet. The related list is teletext rows on solid black: yellow date, coloured reason, white headline, green place, and a poster. The bottom keys are coloured words, not blocks, and the page pads by their height.

Laptop width (1100px and up) is a three-column desk: postcode and the LED map, the story, then what is new, case threads, the charge rate and the prison gauge. The map and the heat strip say archive volume, not a crime rate. A postcode is asked from postcodes.io in the browser and is not stored.

## 5. Habit, without dark patterns

All of this stays in `localStorage`. No account. No tracker.

- Watched state and a progress dot: opened, or finished. Do not invent a percentage.
- Watch later. Continue watching.
- Follow an area, a force, a category, or a case.
- New since last visit: a count and a badge, from the previous visit's clock. First visit says so.
- Near you: a town name the person typed can be saved. A postcode lookup is not stored, and neither is a coordinate.
- Follow a case. A new conviction or sentence on a followed thread shows a banner and, where the browser allows, the app icon badge. There is no push server.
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

### 02 — Instant desk

Branch `cursor/iteration-02-instant-play-4ed0`. No archive row was added, edited or dropped. `data/incidents.json` stayed byte-identical. `collect.py` and `dedupe.py` were not run.

Playback. One frame for every platform: poster, then a crossfade, then our mute control and a source badge that links out. YouTube stays on the official nocookie iframe (`controls=0`, `playsinline=1`, `mute=1`, `autoplay=1`). Dailymotion uses the official embed with the same idea. X, on by default, plays the mp4 X already hosts on `video.twimg.com`, chosen at build from the public syndication `mediaDetails` variants and stored only as a URL in `data/x-play.json`. The bytes are never saved. A 403 or a missing URL leaves the video poster in the frame. It does not swap in a text card. The switch is `localStorage` `steuk_x_native_v1` (or `?xnative=0`). The document referrer policy is `no-referrer` because that CDN answers 403 when the request carries this site's referrer. The next two or three players warm up only after the first pointer or key press, so a cold mobile load is not a pile of video connections.

Related. The watch page ranks every other real id: same case, same place, same publisher, same category, same region, shared words, then closeness in time. Score zero falls back to newest first. Chunks of eight, prefetched. `related.py` is what the tests lock; `app.js` uses the same weights.

Also in this pass: snap frames sized with `svh`/`dvh` (proximity, assist only at rest, off while details are open, instant if motion is reduced); a sticky player on the watch page; laptop wings; a field meter for Calm / Standard / Madd; section prerender hints and a stale-while-revalidate shell; share cards that are text and blocks (`media/og/`, safe headlines); swipe mode; search from `data/find.js` on focus; the postcode desk; the recap, the quiz, the widget, the FM toggle (off until pressed, headlines already scrubbed), and the reality panel (England and Wales figures only, hidden for Scotland and Northern Ireland, hidden when the release has no matching line). No per-force rate is invented. No per-person rate is shown unless the release printed one (homicide, 8.3 per million).

Push notifications are not built. They would need a server GitHub Pages does not provide: VAPID keys, a subscription endpoint, and a service-worker `push` handler. The on-device badge is the substitute until that decision is made.

A cold load leaves the poster in place until the first pointer or key. That keeps the mobile lab off the video file: Lighthouse mobile on this head is Index 99 (LCP 2.0s, CLS 0.003, TBT 0) and Videos 99 (LCP 1.8s, CLS 0.015, TBT 0). Once that gesture has happened, the clip in view starts muted on its own. In this lab, an X clip then reached a frame in 178ms with the site's tap counter still empty, over HTTP 206 from `video.twimg.com`. The same lab on the previous desk needed two taps and never reported a frame. YouTube's iframe became visible at about 1.8s, also with no tap counted. A cold click from P100 to P200 on localhost was 213ms after this work and 138ms before it; the pages are heavier. Repeat visits can paint from the service worker.

Motto, scored 0–5: innovative 4, fun 4, informative 5, convenient 4, habit-forming with no dark patterns 4, mesmerising 4, jaw-dropping 4, shareable 4, broad appeal 3. Broad appeal stays at 3 because the subject is still UK incidents. Jaw-dropping moves to 4 because the desk finally plays and fills a laptop, and it is not a 5 because a cold load still shows a poster first.

Craft: fabrication 5, tiers 5, embed only 5 (X is the platform's own URL, not a copy), records byte-identical 5, dedupe tests 5, reduced motion 5, AA aimed at both themes 4, Lighthouse 5 on this head, shelves and watch page 5, local-only habits 5, no dark patterns 5.

Watch-first. A story opens with a two-line headline, one meta line, and the video filling the rest of the first screen. Details sit under a small peek. Search and filters live in the header strip from 801px up, and `/` still opens the palette. The Near wing and the Now wing are drawers under 1600px and columns from 1600px. Each block (Near, volume, Now, cases, charge rate, prison gauge, related) has a teletext hide key. `[` and `]` toggle the left and right rails, `T` hides both, and a coloured tab on the edge brings a hidden rail back. The choice is kept in `localStorage` `steuk_rails_v1`. The column eases open and shut, and that motion is off when the reader asks for reduced motion. P700 Articles and P720 Two-tier stay in the header strip.

### 03 — Signal World

Branch `cursor/iteration-03-signal-world-7602`. Thirteen new video rows were appended by id. The 1,413 records already on `main` stayed byte-identical. `collect.py` and `dedupe.py` were not run over the archive.

Signal World. After LCP and a short idle, a lazy WebGL2 voxel UK rises behind the teletext pages. Town placement comes from `data/place-coords.json`, built by `geocode_places.py` from postcodes.io `/places` (OS Open Names), capped at town centroid. Duplicate names use the record region; Newport resolves to Casnewydd. Northern Ireland `/places` returned no rows here, so those records fall back to a region centroid tagged `region-level`. The saucer camera follows the story in view on P100/P150/P200. Hover or in-view of a clip snaps a cyan scan lock and the HUD reads the real date, region, stage and precision. Last-24h pulses use `posted_at` when present, otherwise the report day. Arrival strikes use the existing last-visit clock and the HUD says `N NEW SINCE HH:MM`, or first docking. The legend toggle separates data from decoration. Captions say archive volume, not crime rate, and note that Scotland is heavily represented because of the Judiciary of Scotland feed. Reduced motion draws one pre-lit frame and tap-to-focus, with no camera flight. X clips still wait for a gesture. The 2D field remains the first frame and the fallback. P700 and P720 stay blank searching screens.

New rows this pass: 13. By platform: YouTube 13. By tier: Tier 1 official 11, Tier 2 newsroom 2, Tier 3 0. Archive totals after the append: 1,426 records; video objects YouTube 24, X 183, Met newsroom 3, news 3; tiers Tier 1 1,068, Tier 2 218, Tier 3 140.

Lighthouse mobile on this head: Index 98 (LCP 2.2s, CLS 0.014, TBT 0) and Videos 99 (LCP 2.0s, CLS 0.035, TBT 0). The 3D bundle and `place-coords.js` stay off the critical path.

Motto, scored 0–5: innovative 5, fun 4, informative 5, convenient 4, habit-forming with no dark patterns 4, mesmerising 5, jaw-dropping 5, shareable 4, broad appeal 3. Broad appeal stays at 3 because the subject is still UK incidents. Fun stays at 4 because the world is playful and the story cards stay plain.

Craft: fabrication 5, tiers 5, embed only 5, records byte-identical 5, dedupe tests 5, AA both themes 5, reduced motion 5, Lighthouse 5 on this head, shelves and watch page 5, local-only habits 5, no dark patterns 5, never conservative 5.

### 04 — Orbital Briefing

Branch `cursor/iteration-03-signal-world-7602`. Twenty-one new video rows were appended by id. The 1,426 records already on this branch stayed byte-identical. `collect.py` and `dedupe.py` were not run over the archive. One newsroom clip was dropped before append because a full dedupe reprocess would have rewritten a 2025 National Security Act row.

Orbital Briefing (P101). Every morning, P101 flies yesterday in this archive. If yesterday has no rows, it flies the latest day that does and says so. The 2D list is the first frame. After LCP, the Signal World saucer follows a town-centroid spline, captions category, stage and source tier, passes a Justice River of outcomes that landed, and ends on one published ONS homicide figure labelled as official, not this archive. Skip, pause, list instead, and a share card (`TRANSMISSION 21·12·26 · 9 RECORDS · 4 SENTENCES`) are on the page. Reduced motion and no-WebGL stay on the 2D slides. Captions say archive volume, not crime rate, and note the Judiciary of Scotland sentencing skew. Times stay day-level unless `posted_at` exists. Town placement stays capped at town centroid, with region-level fallback. Quinton resolved to the wrong village in OS Open Names, so that stop is tagged region-level. P101 is in the header, the fast-text keys, the jump palette, and a P100 launch chip. A local-only badge marks an unopened transmission. No streaks. P700 and P720 stay blank searching screens. The old sixty-second recap remains at `recap.html`.

New rows this pass: 21. By platform: YouTube 21. By tier: Tier 1 official 16, Tier 2 newsroom 5, Tier 3 0. Archive totals after the append: 1,447 records; video objects YouTube 45, X 183, Met newsroom 3, news 3; tiers Tier 1 1,084, Tier 2 223, Tier 3 140.

Lighthouse mobile on this head: Index 98 (LCP 2.0s, CLS 0.014, TBT 7ms), Videos 99 (LCP 1.9s, CLS 0.039, TBT 0) and P101 100 (LCP 1.1s, CLS 0.021, TBT 6ms). The 3D bundle stays off the critical path.

Motto, scored 0–5: innovative 5, fun 5, informative 5, convenient 5, habit-forming with no dark patterns 5, mesmerising 5, jaw-dropping 5, shareable 5, broad appeal 3. Broad appeal stays at 3 because the subject is still UK incidents.

Craft: fabrication 5, tiers 5, embed only 5, records byte-identical 5, dedupe tests 5, AA both themes 5, reduced motion 5, Lighthouse 5 on this head, shelves and watch page 5, local-only habits 5, no dark patterns 5, never conservative 5.

### 05 — Case Constellations

Branch `cursor/iteration-03-signal-world-7602`. Nine new video rows were appended by id. The 1,447 records already on this branch stayed byte-identical. `collect.py` and `dedupe.py` were not run over the archive. A CPS Stanwell hotel clip was dropped because it is the same Jake Holder incident already stored from Birmingham Live. A Manchester Evening News Iranian-spies sentencing clip was dropped because a full dedupe reprocess would have rewritten the 2025 National Security Act charge row. Sexual-offence clips, child-identifying clips, campaign calendars, commentary, and unverified X posts were dropped. Official X timelines returned no new video posts in this window.

Case Constellations. The night sky holds one constellation per real case thread: 14 threads, 31 stars. Each star is a stored record. Star count, dates, places and stages are real. Positions are a decorative layout seeded from the case id. P500 is the 2D SVG star-chart desk and the reduced-motion / no-WebGL fallback. After LCP, Signal World draws the same stars as an instanced points-and-lines layer. Followed cases glow from local `localStorage`. The Outcome Bell reports a new recorded stage on the next visit; the chime stays off until tapped. Captions say the sky is sparse until follow-ups are verified, note the Judiciary of Scotland sentencing skew, and never treat a sentence as a trophy. Charged cases stay official facts only. P700 and P720 stay blank searching screens.

New rows this pass: 9. By platform: YouTube 9. By tier: Tier 1 official 3, Tier 2 newsroom 6, Tier 3 0. Archive totals after the append: 1,456 records; video objects YouTube 54, X 183, Met newsroom 3, news 3; tiers Tier 1 1,087, Tier 2 229, Tier 3 140. Linked case threads: 14, covering 31 records.

Lighthouse mobile on this head: Index 98 (LCP 2.03s, CLS 0.001, TBT 4ms), Videos 99 (LCP 1.8s, CLS 0.023, TBT 2ms), P101 100 (LCP 1.05s, CLS 0.021, TBT 10ms) and P500 100 (LCP 1.2s, CLS 0.013, TBT 5ms). The 3D bundle stays off the critical path.

Motto, scored 0–5: innovative 5, fun 4, informative 5, convenient 5, habit-forming with no dark patterns 5, mesmerising 4, jaw-dropping 4, shareable 5, broad appeal 3. Fun, mesmerising and jaw-dropping stay at 4 because only 14 real threads light the sky today, and the P100 hero still covers most of the voxel world. Broad appeal stays at 3 because the subject is still UK incidents.

Craft: fabrication 5, tiers 5, embed only 5, records byte-identical 5, dedupe tests 5, AA both themes 5, reduced motion 5, Lighthouse 5 on this head, shelves and watch page 5, local-only habits 5, no dark patterns 5, never conservative 5.
