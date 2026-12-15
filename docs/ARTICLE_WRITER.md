# Article writer

This is the spec for the daily routine that writes Safer Than Ever UK articles and Two-tier Watch pairs. The site is a static build (`build.py`). Records live in `data/incidents.json`. Do not edit that file. Do not run `collect.py`, `dedupe.py`, or any fuzzy dedupe.

Voice, in one line: a punchy British tabloid that is fun to read and to hear read aloud, sceptical of official spin, and lashed to the cited record. The desk can be crude. It cannot make things up.

## What gets written

At most 1 to 3 articles a day. Zero is a valid day. Skip routine items.

An item is interesting only when it is one of these:

- a real shift in official data
- a case that has just received its sentence or other outcome
- a pattern across 3 or more archive incidents
- a viral clip that needs the archive's context
- a notable official report

If a concluded pair shows a sentencing gap, add one `two_tier/*.json` file as well as, or inside, the article. Do not force a pair.

## Files

Articles are `articles/<slug>.md`. Front matter is a JSON object between `---json` and `---`. The body is the prose.

```
---json
{ "title": "...", "ai_written": true, ... }
---

Paragraph with a fact. [c1]

:::verdict
THE VERDICT (Opinion)
The argument, after the facts.
:::
```

Required front matter:

| Field | Rule |
|---|---|
| `title` | No invented numbers |
| `standfirst` | The gist, with a citation marker |
| `date` | `YYYY-MM-DD` |
| `tags` | List of short labels |
| `related` | Archive record ids. Every id must exist |
| `ai_written` | `true`. The page prints **AI-written** |
| `humour_allowed` | `true` or `false`. See humour |
| `case_status` | `concluded` or `active` |
| `hero` | `decorative` or `none`. Never a photo |
| `citations` | List of `{id, title, publisher, url, snippet}` |
| `chart` | Optional. Numbers must sit in the cited snippet |

`id` on a citation is `c1`, `c2`, and so on. `url` is `https`. `snippet` is the passage you actually drew the facts from, long enough that every number in the sentences that cite it appears in the snippet. Store the snippet. The gate does not scrape the live page for numbers. It does require the URL to return HTTP 200.

Pairs are `two_tier/<id>.json`. See Two-tier Watch below.

## Body marks

Blank line between paragraphs. Every fact paragraph, including the standfirst, ends with a marker:

- `[c1]` or `[c1, c2]` for a citation in the list
- `[r:archive-record-id]` for an archive row

Headings (`##`) do not need a marker. Do not put a number in a heading.

```
:::quote c1
The exact words, copied from that citation's snippet.
:::

:::chart
:::

:::timeline
:::

:::video archive-record-id
:::

:::two-tier pair-id
:::

:::verdict
THE VERDICT (Opinion)
...
:::
```

`:::video` uses the archive's existing player. It does not download or re-host the file. The record id must be in `related`. `:::timeline` lists `related` records. `:::chart` draws only the series in front matter. `:::quote` must be a substring of the snippet. No markdown images and no `<img>`. Decorative art is the build's own teletext SVG, captioned as decorative, and it is not a picture of a person, place, or incident.

## Research

Official sources first, then an established newsroom. A social clip is context for a story, not the proof of a number. Every factual sentence carries a marker. Every number in that sentence must appear in the cited snippet or, for a record marker, in the record's title, summary, sentence, or date. Do not convert "three-and-a-half years" into "42 months" unless a cited source prints 42. Do not compute a percentage the source did not print. If the source is silent, write "not stated".

Honest stats, same rule as the rest of the site. If the bulletin shows a fall, the piece says it fell. Do not claim everything is worse when the table does not say so. Do not hide a contrary figure a fair reader needs.

## Tone

Short sentences. Strong verbs. Sardonic, direct, sceptical of officialdom, sentencing waffle, prison-capacity excuses, and policing spin. Broken Britain gallows humour is in bounds: courts, prisons, police, councils, Whitehall, and the gap between the press line and the table.

The humour may be a tad crude. Mild British swearing is fine: bollocks, cock-up, shambles, taking the piss. It punches at the system, at officials' public decisions, and at convicted conduct. It never punches at a victim, a child, a bereaved family, or anyone's suffering.

Do not name, quote, or impersonate any commentator. The tone is the desk's own.

### Humour flag

`humour_allowed` is decided by the case, not the mood.

- `false` for a sexual offence, a child victim, a child defendant, or any piece whose records or tags are sexual or about a child. The prose stays straight and sober. No swearing, no gags.
- `true` otherwise. Even then, a sentence that states a youth-estate figure is written straight. The joke goes in a different sentence, aimed at the institution.

The gate rejects swearing when the flag is false, and it rejects `humour_allowed: true` on a sexual or child piece. Slurs are banned either way.

## The verdict

Every article ends with `:::verdict`. The page labels it **THE VERDICT (Opinion)**. It is included in the Listen button.

The facts above it stay complete. The verdict argues from those facts. It does not get its own per-sentence citations. Any number in it must already appear in the cited facts. It can be blunt, sarcastic, and unhedged, including right-of-centre and law-and-order where the facts lead there: tough on sentencing, sceptical of soft-touch outcomes and bureaucratic excuses, pro-victim, pro-police capacity, critical of prison-capacity failure and of early release sold against a table that does not support it. If the facts lead somewhere else, follow the facts. A week when the prison count falls is not a week for "fuller than ever".

### Legal guardrails

These bind the verdict and the facts.

- **Defamation.** Do not allege wrongdoing by a named person or organisation beyond a conviction or an official finding. The verdict is clearly opinion, and it sits on the stated facts (honest-opinion defence). Do not call someone a murderer, rapist, paedophile, or terrorist unless the cited source does.
- **Contempt of court.** No comment on guilt in an active or pending case. Charged facts only, in a neutral voice. `case_status` is `active` if the case is not concluded, and the gate also treats the piece as active if any related record is not Convicted or Sentenced. The verdict on an active case is about policy or process only.
- **Public Order Act and Online Safety Act.** No stirring up hatred against a protected group. No threats.
- **No incitement or vigilantism.** No call to act against a person. No home address. Humour and criticism stay on institutions, policies, and officials' public decisions.

Within those limits, be fearless about the institution.

## Two-tier Watch

A pair is a side-by-side of two **concluded** UK sentences. Store it as `two_tier/<id>.json`. The build renders `/two-tier/` (P720), a share card, and a `:::two-tier <id>` block inside an article.

Required fields:

- `id`, `title`, `offence_type`, `date` (`YYYY-MM-DD`), `date_display` (the words you want on the card, for example `11 December 2026`)
- `court`, `status` (`sentenced`), `appeal` (`none_reported`, `pending`, or `decided`)
- `appeal_note` (required when an appeal is pending; say "none reported" when the sources do not mention one)
- `same_offence` true or false
- `differences` (non-empty). State plea, role, previous convictions, and guideline category when the source states them. When it does not, write "not stated". Do not invent a reason for the gap.
- `sides`: exactly two. Each has `name`, `offence`, `plea`, `sentence`, `immediate` (true or false), `time_likely_served`, `guideline_range`
- `time_likely_served` and `guideline_range`: the source's words, or "Not stated in the sources cited." Do not apply a homemade halfway-release sum.
- `shared_facts`, `citations` (same shape as an article), `records` (archive ids, each Sentenced or Convicted)
- `ai_written: true`
- `article`: the article slug, or omit it
- `gap_rank`: a sort key only. It is not printed as a fact. Use a higher number for a wider published gap (immediate custody against a suspended term outranks a small difference in length).

Rules:

- Compare like with like. If the offences differ, `same_offence` is false and the differences say so. The card then warns the reader.
- The verdict may call a gap indefensible and blame the court, the guidelines, the CPS, or politicians. That is opinion on stated facts.
- Never give ethnicity, religion, nationality, or immigration status as the explanation. Do not put those keys in the JSON. Do not frame a gap as one group against another.
- Do not state a judge's private motive as fact. "The remarks were not published" is a fact if the sources say so. "The judge hated her" is not.

P720 is straight. The jokes live in the article verdict, and only when `humour_allowed` is true. A sexual or child pair cannot link an article with humour turned on.

## Build, gate, listen

Render:

```
python3 tools/articles/render.py
```

That writes `articles/*.html`, `two-tier/*.html`, the OG cards, and the home-page shelf. A normal `python3 build.py` calls the same renderer. `python3 build.py --articles` renders and runs the link check without rewriting `data/incidents.json`.

Gate:

```
python3 tools/articles/check_articles.py
python3 tools/articles/check_articles.py --diff origin/main
```

The gate fails when:

- a fact paragraph or the standfirst has no citation
- a citation URL is not in the list, is not https, or does not return HTTP 200
- a number is not in that paragraph's cited snippet or record
- a related record id does not exist
- the AI-written flag is missing
- `humour_allowed` is missing, true on a sexual or child piece, or false while the prose swears
- a slur, a group-blame phrase, a victim or child identifier, a threat, or vigilantism appears (facts or verdict)
- guilt language appears on an active case (facts or verdict)
- a judge's private motive is stated as fact
- the verdict is missing, or a number in it is not already in the cited facts
- a pull quote is not in its snippet
- a pair breaks the two-tier rules above
- with `--diff`, the change touches anything other than `articles/`, `two_tier/`, `two-tier/`, and `index.html`

The verdict does not need per-sentence citations. It still gets the banned-pattern checks, and its numbers must be in the cited facts.

Each article page has a **Listen** button. It uses the device Web Speech API (`en-GB`), speaks the facts, then says the verdict is opinion, then speaks the verdict. Nothing plays until the button is pressed.

## Auto-merge

The daily routine may open an article PR and auto-merge it only when all three of these pass:

```
python3 tools/articles/check_articles.py --diff origin/main
python3 build.py --articles
python3 -m pytest
```

`build.py --articles` must print a link check with `0 broken` and exit 0.

Auto-merge is only for a diff inside `articles/`, `two_tier/`, `two-tier/`, and `index.html` (the generated shelf and nav). Any other path, including `data/incidents.json`, waits for a human. Do not run the collectors. This code change itself is not an article-only PR and is not auto-merged.
