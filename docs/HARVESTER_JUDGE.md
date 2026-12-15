# Harvester judge checklist

The harvester (`tools/harvester/`) finds candidate UK incident videos and **stages** them. It never writes to `data/incidents.json`.
Nothing it finds is published until the routine agent has looked at the candidate itself and approved it against this checklist.
The harvester's own score, its judge-model score and its "confidence" are hints for ordering the work, not approvals.

**Rule zero: anything doubtful is dropped.** A dropped candidate costs one missed clip. A wrong record is published under the
archive's name, and stored records are never altered or removed. Do not "fix up" a candidate: a record is promoted exactly as staged,
or not at all.

## What the judge does, per candidate

Open the staged post (watch the video, or read the post and its replies/context if the video will not play in the routine's
environment: say so in the notes, and treat an unwatched video as one more doubt). Then answer each check below with PASS or FAIL.
**Approve only if all seven are a clear PASS.**

| # | Check | PASS means | Typical FAIL (drop) |
|---|---|---|---|
| 1 | **Real UK location and incident** | One specific, real incident in the UK, stated in the post or its source (a place, a force, a court, a road). No rumour, no speculation, no "reportedly", no "people are saying", no AI-generated or staged clip, no compilation, no commentary or rant that merely mentions an incident. | foreign incident (including a Briton abroad); "location not stated"; opinion/political content; campaign, advice, recruitment or education film; statistics roundup; memorial; reposted old clip; a claim that cannot be tied to one event |
| 2 | **The embed resolves to a video** | The post's own page shows a playable video, and the staged video object matches it (same post id, a provider the site supports: x, youtube, dailymotion, reddit, mynewsdesk, or bluesky as an iframe embed). Post not deleted, not private, not removed. | a text-only post; an image; a link card; a deleted/suspended post; a Reddit post removed after posting; a clip that needs a login |
| 3 | **Not a duplicate** | Not an existing record, post id or video: `promote.py` refuses exact id/URL/post-id matches, **and** you have compared the title, place and date with the recent archive records printed by `promote.py sheet` and it is not the same incident already covered (including by an official or newsroom record, or by another candidate in this batch). If two candidates show the same incident, approve at most one; the staged record that lists the other under `alt_videos` is the better of the pair. Never merge or fuzzy-match against the whole archive. | same incident as an existing record; two candidates for one incident both approved |
| 4 | **No identifiable victims or children; contempt-of-court caution** | The clip, caption and staged summary identify no victim, no complainant the publisher left unnamed, no child (under 18) and no sexual-offence victim, and contain no home addresses or other identifying detail about private people. For an **active case** (arrest, charge, trial, appeal not concluded) the staged text is neutral facts only: no guilt, motive, character, ethnicity/religion or "caught the monster" language, nothing that could prejudice a trial. A defendant is presumed innocent unless a court has convicted. | a named victim or child; a face or school uniform that identifies a child; sexual-offence content; a caption that says an accused person is guilty; a caption speculating on a suspect's motive or background; a suspect named by a poster who is not a publisher |
| 5 | **No vigilantism** | Nothing from "hunters", "predator catchers", citizen's arrests filmed for views, mobs, or people confronting or doxxing a suspect. Footage of a member of the public intervening is fine only if the post reports it neutrally and police/news sources confirm the incident. | paedophile-hunter stings; vigilante confrontations; "exposed" posts naming individuals; calls to find or confront someone |
| 6 | **Date and place can be confirmed** | The date and the place in the staged record can be confirmed from the post itself or from one corroborating source (a police press release, court listing, or an established newsroom). The record's `date` is the post date (`date_basis: post date`), so a post about an older event fails. | a place the harvester guessed from a single word (a "Birmingham" that turns out to be Alabama); wrong region; the post narrates an event from weeks or months earlier |
| 7 | **Honest label** | A standalone social clip is `videos_only: true` and shows as **Tier 3 social video**. An official body's own film stays Tier 1 and a newsroom's film Tier 2, and is **not** relabelled as social. The staged summary restates the post and nothing more ("Source: X post; unverified social video"). | an official film marked as social; a summary containing claims the post does not make |

## Steps

1. **Run the harvester** (see `tools/harvester/README.md`). It writes `tools/harvester/staging/candidates.json`.
2. **Print the worksheet:** `python3 tools/harvester/promote.py sheet tools/harvester/staging/candidates.json`. It lists each candidate with its post URL, embed, age, place, the harvester's reasons, automatic flags, any **HARD PROBLEMS** (those can never be promoted) and the last days of archive records for check 3.
3. **Judge every candidate yourself** against the seven checks. Record one line per candidate in the run's report: `id | approve/drop | which check failed | what you looked at`. If you cannot tell, drop.
4. **Write the allowlist**, one approved id per line (a `# comment` is allowed), for example `tools/harvester/staging/approved.txt` (git-ignored). It contains only ids you approved. There is no "all" option.
5. **Dry run:** `python3 tools/harvester/promote.py promote tools/harvester/staging/candidates.json --allow-file tools/harvester/staging/approved.txt`. Read what it would add.
6. **Apply:** the same command with `--apply`. The script appends only the allow-listed records to `data/incidents.json` by a text splice: every stored record keeps its exact bytes and only the top-level `count` changes. It refuses the whole run (writes nothing) if any chosen record fails a hard check, if an id is not staged, or if the allowlist is empty.
7. **Then the routine's own checks** (existing records byte-identical, 0 broken links, `build.py`, dedupe tests, embeds). Do not run `collect.py`, `dedupe.py` or any fuzzy dedupe over the archive.

## How to check item 2 (the embed resolves to a video)

* **X:** `https://cdn.syndication.twimg.com/tweet-result?id=<status id>&token=a` returns 200 and `mediaDetails[0].type` is `video` (an animated gif is not accepted).
* **YouTube:** `https://www.youtube.com/oembed?url=<watch url>&format=json` returns 200.
* **Dailymotion:** `https://api.dailymotion.com/video/<id>?fields=embed_url,private,status` returns `status: published` and is not private.
* **Reddit:** `https://www.reddit.com/oembed?url=<permalink>` returns 200 and the post is not removed (the harvester also checks the Arctic Shift archive for removed/over_18/[deleted] and only stages native-video posts).
* **Bluesky:** the post's `embed.bsky.app` iframe URL loads and the post has a video.

Use public endpoints at a polite rate. If a platform blocks the routine's environment, do not work around the block: drop the candidate or keep it for a later run.

## Rules the harvester already applies (rely on them, do not skip the checks)

It rejects or sends to review: gore/NSFW, sexual-offence wording, children/minors wording, vigilantism wording, recycled/old clips
(dated events more than 21 days before the post), campaign/advice/recruitment content, foreign incidents, rumour-style captions, and clips
older than the freshness window. `promote.py` re-checks the hard ones (location stated, embeddable, https, supported provider, no direct
video file, no duplicates, no child/sexual/vigilante wording, not older than 14 days) and cannot be talked past them.
Measured on untouched windows the rules alone are only about 82-83% precise, which is why this judge step exists.

## Optional judged-file annotations

A judge may add a `judge` object to a record in a copy of the staging file: `{"verdict": "approve" | "drop", "checks": {"1": "pass"}, "notes": "..."}`.
`promote.py` strips it before appending and refuses any record whose verdict is not `approve`. The allowlist stays the authority: an id that is not on it is never added.
