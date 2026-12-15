#!/usr/bin/env python3
"""Stage UK crime and safety videos from public Reddit JSON.

No API key. Reads public .json listings with a descriptive User-Agent and a
pause between subreddits. Writes data/inbox/reddit-staging.json only.
Never opens incidents.json for writing and never calls dedupe on the archive.

    python3 reddit_collect.py
    python3 collect.py --reddit
"""
import json, re, time, datetime as dt
from datetime import timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
INBOX = DATA / 'inbox' / 'reddit-staging.json'
UA = 'safer-than-ever-uk:archive:1.0 (public static archive; +https://dm1888-prog.github.io/safer-than-ever-uk/)'
PAUSE_S = 2.0

SUBS = [
    ('london', 'London', 'London', 'England'),
    ('manchester', 'Manchester', 'North West', 'England'),
    ('glasgow', 'Glasgow', 'Scotland', 'Scotland'),
    ('Scotland', 'Scotland', 'Scotland', 'Scotland'),
    ('northernireland', 'Northern Ireland', 'Northern Ireland', 'Northern Ireland'),
    ('Birmingham', 'Birmingham', 'West Midlands', 'England'),
    ('Leeds', 'Leeds', 'Yorkshire and the Humber', 'England'),
    ('liverpool', 'Liverpool', 'North West', 'England'),
    ('bristol', 'Bristol', 'South West', 'England'),
    ('unitedkingdom', '', 'UK-wide / unspecified', 'United Kingdom'),
    ('CasualUK', '', 'UK-wide / unspecified', 'United Kingdom'),
    ('ukcrime', '', 'UK-wide / unspecified', 'United Kingdom'),
    ('PoliceUK', '', 'UK-wide / unspecified', 'United Kingdom'),
]

GORE = re.compile(r'\b(gore|nsfl|beheading|decapitat|mutilat|execution|corpse|dead body|graphic video)\b', re.I)
CRIME = re.compile(
    r'\b(stabb(?:ed|ing)|murder(?:ed)?|kill(?:ed|ing)|robbery|robbed|burgl|assault(?:ed)?|'
    r'riot|disorder|knife|shoot(?:ing|er)?|cctv|arrest(?:ed)?|police|stolen|theft|attack(?:ed)?|'
    r'arson|kidnap|rape|sexual assault|drug|explosion|bomb|terror|hit-and-run|gunman|'
    r'shoplift|abduct|firearm|wanted)\b', re.I)
CATS = [
    (re.compile(r'\b(murder|kill(?:ed|ing))\b', re.I), 'murder_homicide'),
    (re.compile(r'\b(stabb|knife)\b', re.I), 'knife_crime'),
    (re.compile(r'\b(shoot|gun|firearm)\b', re.I), 'firearms_drugs'),
    (re.compile(r'\b(rape|sexual)\b', re.I), 'sexual_offences'),
    (re.compile(r'\b(robbery|robbed|burgl|stolen|theft|shoplift)\b', re.I), 'robbery'),
    (re.compile(r'\b(riot|disorder)\b', re.I), 'public_disorder'),
    (re.compile(r'\b(assault|attack)\b', re.I), 'violent_assault'),
]


def _get(url, timeout=20):
    req = Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urlopen(req, timeout=timeout) as res:
        return json.loads(res.read().decode('utf-8', 'replace'))


def is_native_or_embeddable(post):
    if post.get('over_18') or post.get('spoiler'):
        return False
    if post.get('is_video') and ((post.get('media') or {}).get('reddit_video') or (post.get('secure_media') or {}).get('reddit_video')):
        return True
    domain = (post.get('domain') or '').lower()
    return domain in {
        'v.redd.it', 'youtu.be', 'youtube.com', 'www.youtube.com', 'm.youtube.com',
        'streamable.com', 'vimeo.com', 'www.vimeo.com',
    }


def category_of(title):
    for rx, cat in CATS:
        if rx.search(title or ''):
            return cat
    return 'other_serious'


def neutral_title(title):
    t = re.sub(r'\s+', ' ', title or '').strip()
    t = re.sub(r'\s*\[[^\]]+\]\s*', ' ', t).strip(' -|')
    t = re.sub(r'\s+', ' ', t)
    if t and t[0].islower():
        t = t[0].upper() + t[1:]
    return t[:180]


def video_for(post, sub):
    permalink = 'https://www.reddit.com' + (post.get('permalink') or '')
    domain = (post.get('domain') or '').lower()
    url = post.get('url') or permalink
    title = neutral_title(post.get('title') or 'Reddit video')
    if post.get('is_video') or domain == 'v.redd.it' or 'reddit.com' in domain:
        return {
            'platform': 'reddit', 'provider': 'reddit', 'url': permalink,
            'embed_url': None, 'embeddable': True, 'embed_type': 'iframe',
            'title': title, 'embed_check': 'reddit native video; official embed',
        }
    provider = 'link'
    if 'youtu' in domain:
        provider = 'youtube'
    elif 'streamable' in domain:
        provider = 'streamable'
    elif 'vimeo' in domain:
        provider = 'vimeo'
    if provider == 'link':
        return None
    return {
        'platform': provider, 'provider': provider, 'url': url if url.startswith('https://') else permalink,
        'embed_url': None, 'embeddable': True, 'embed_type': provider if provider != 'youtube' else 'youtube',
        'title': title, 'embed_check': f'reddit link to official {provider} player',
    }


def consider(post, sub, place, region, nation, known_urls):
    """Return an incident dict, or None when the post is out of scope."""
    if not isinstance(post, dict) or not is_native_or_embeddable(post):
        return None
    title_raw = post.get('title') or ''
    if GORE.search(title_raw) or GORE.search(post.get('link_flair_text') or ''):
        return None
    if not CRIME.search(title_raw):
        return None
    permalink = 'https://www.reddit.com' + (post.get('permalink') or '')
    if not post.get('permalink') or permalink in known_urls:
        return None
    video = video_for(post, sub)
    if not video:
        return None
    created = dt.datetime.fromtimestamp(int(post.get('created_utc') or 0), timezone.utc)
    day = created.date().isoformat()
    title = neutral_title(title_raw)
    pid = post.get('id') or ''
    iid = f"{day}-reddit-{sub.lower()}-{pid}"
    summary = f"Video posted in r/{sub}. Unverified social video. Source: the Reddit permalink."
    return {
        'id': iid,
        'date': day,
        'posted_at': created.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'title': title,
        'summary': summary,
        'stage': 'Reported',
        'stage_tag': 'Fresh',
        'category': category_of(title_raw),
        'tags': [category_of(title_raw)],
        'location': place or region,
        'region': region,
        'nation': nation,
        'verification_tier': 'tier3_video_evidence',
        'videos_only': True,
        'reddit_id': pid,
        'subreddit': sub,
        'collected_by': 'reddit-json',
        'sources': [{
            'title': title,
            'publisher': f'r/{sub} on Reddit',
            'url': permalink,
            'published_date': day,
        }],
        'videos': [video],
    }


def known_source_urls(incidents):
    urls = set()
    for i in incidents or []:
        for s in (i.get('sources') or []) + (i.get('videos') or []):
            u = s.get('url') or ''
            if u:
                urls.add(u.split('?')[0].rstrip('/'))
    return urls


def stage(posts_by_sub, incidents, now=None):
    """Build the inbox document from already-fetched listings. No network."""
    known = known_source_urls(incidents)
    found, skipped = [], []
    for sub, place, region, nation, posts in posts_by_sub:
        for post in posts:
            row = consider(post, sub, place, region, nation, known)
            if not row:
                continue
            url = row['sources'][0]['url'].rstrip('/')
            if url in known or any(f['id'] == row['id'] for f in found):
                skipped.append(row['id'])
                continue
            known.add(url)
            found.append(row)
    return {
        'status': 'staged-not-published',
        'note': 'Candidates only. Not part of the archive until a person checks each one and adds it.',
        'generated': (now or dt.datetime.now(timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'count': len(found),
        'incidents': found,
    }


def fetch_sub(sub):
    url = f'https://www.reddit.com/r/{sub}/new.json?limit=25&raw_json=1'
    try:
        doc = _get(url)
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        return [], str(exc)[:160]
    posts = [c.get('data') or {} for c in (doc.get('data') or {}).get('children') or []]
    return posts, ''


def main():
    existing = []
    path = DATA / 'incidents.json'
    if path.exists():
        existing = json.loads(path.read_text()).get('incidents') or []
    before = path.read_bytes() if path.exists() else b''
    batches = []
    errors = []
    for n, (sub, place, region, nation) in enumerate(SUBS):
        if n:
            time.sleep(PAUSE_S)
        posts, err = fetch_sub(sub)
        if err:
            errors.append(f'r/{sub}: {err}')
            print(f'r/{sub}: {err}')
            continue
        print(f'r/{sub}: {len(posts)} posts')
        batches.append((sub, place, region, nation, posts))
    doc = stage(batches, existing)
    doc['errors'] = errors
    INBOX.parent.mkdir(parents=True, exist_ok=True)
    INBOX.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    after = path.read_bytes() if path.exists() else b''
    if after != before:
        raise SystemExit('refusing to continue: incidents.json changed during a staging run')
    print(f'staged {doc["count"]} candidate(s) -> {INBOX}')
    print('archive was not modified')


if __name__ == '__main__':
    main()
