"""Map an accepted Candidate to the archive's incident record schema (schema_version of
data/incidents.json). Every text field is copied or trimmed from the source; nothing is invented."""
import datetime as dt
import hashlib, json, re
from zoneinfo import ZoneInfo

from . import signals
from .ids import parse_iso, iso

LONDON = ZoneInfo('Europe/London')
PLATFORM_LABEL = {'x': 'X', 'youtube': 'YouTube', 'tiktok': 'TikTok', 'bluesky': 'Bluesky', 'reddit': 'Reddit',
                  'dailymotion': 'Dailymotion', 'mynewsdesk': 'Metropolitan Police newsroom'}
try:
    GAZ = json.loads(signals.REPO_GAZ.read_text())
except Exception:
    GAZ = {}
STAGES = [
    ('Sentenced', r'\b(jailed|sentenced|imprisoned|locked up|behind bars)\b'),
    ('Convicted', r'\b(convicted|found guilty|guilty of|pleaded guilty|pleads guilty|admitted)\b'),
    ('Charged', r'\b(charged|appeared in court|remanded)\b'),
    ('Arrested', r'\b(arrest\w*|detained|handcuffed|apprehended)\b'),
]


def slugify(s, n=50):
    return re.sub(r'[^a-z0-9]+', '-', (s or '').lower()).strip('-')[:n].strip('-')


def neutral_headline(text, fallback=''):
    """First sentence of the post with links, @handles, hashtags-as-noise and emoji removed."""
    t = re.sub(r'https?://\S+', ' ', text or '')
    t = re.sub(r'(^|\s)[@#](\w+)', lambda m: m.group(1) + (m.group(2) if m.group(0).strip().startswith('#') else ''), t)
    t = re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]+', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip(' -|:•')
    first = re.split(r'(?<=[.!?])\s+|\n', t)[0].strip()
    if len(first) < 25 and len(t) > len(first):
        first = t[:160]
    words = first.split()
    if len(words) < 4 and fallback:
        return neutral_headline(fallback)
    first = re.sub(r'\b(BREAKING|JUST IN|WATCH|SHOCKING|NEW)\b[:!]*\s*', '', first, flags=re.I).strip(' :-')
    if len(first) > 150:
        first = first[:147].rsplit(' ', 1)[0] + '…'
    return first[:1].upper() + first[1:] if first else ''


def geo(text):
    best = None
    for place, (region, nation) in GAZ.items():
        m = re.search(r'\b' + re.escape(place) + r'\b', text)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), place, region, nation)
    if best:
        return best[1], best[2], best[3]
    strong, _ = signals.place_hits(text)
    if strong:
        return strong[0], 'UK-wide / unspecified', 'United Kingdom'
    return 'UK (location not stated)', 'UK-wide / unspecified', 'United Kingdom'


def stage(text):
    for s, rx in STAGES:
        if re.search(rx, text, re.I):
            return s
    return 'Reported'


def to_record(c, decision, embed, now=None):
    ok, embed_url, embed_type, provider, note = embed
    created = parse_iso(c.created_at) or now
    local_day = created.astimezone(LONDON).date().isoformat()
    ex = c.extra or {}
    ctx = ex.get('context', '')
    title = neutral_headline(c.text, fallback=ctx.split('. ')[0] if ctx else '')
    text_all = c.text + ' ' + ctx
    place, region, nation = geo(text_all)
    label = PLATFORM_LABEL.get(c.platform, c.platform)
    who = (f'{c.author_name} (@{c.author_handle})' if c.author_handle and c.author_name and c.author_name != c.author_handle
           else (c.author_name or c.author_handle or label))
    kind = ex.get('kind')
    if c.official:
        tier = 'tier1_official'
    elif kind == 'news':
        tier = 'tier2_newsroom'
    else:
        tier = 'tier3_video_evidence'
    excerpt = re.sub(r'https?://\S+', '', c.text or '').strip()
    excerpt = re.sub(r'\s+', ' ', excerpt)
    if len(excerpt) > 280:
        excerpt = excerpt[:277].rsplit(' ', 1)[0] + '…'
    summary = f'{who} on {label}, captioned: "{excerpt}". Source: {label} post; ' + \
              ('official video.' if tier == 'tier1_official' else 'newsroom video.' if tier == 'tier2_newsroom' else 'unverified social video.')
    sources = [{'title': title, 'publisher': f'{who} on {label}', 'url': c.url, 'published_date': local_day}]
    if c.via and c.via != c.url:
        sources.append({'title': ctx.split('. ')[0][:160] or 'Linking page', 'publisher': ex.get('via_publisher') or 'Linking page',
                        'url': c.via, 'published_date': local_day, 'role': 'discovered via'})
    cat = decision.category or signals.category(text_all)
    st = stage(text_all)
    video = {'platform': c.platform, 'url': c.url, 'embed_url': embed_url,
             'title': f'Video posted by {who} on {label}, {local_day}', 'embeddable': bool(ok), 'embed_type': embed_type,
             'embed_check': note, 'provider': provider}
    if c.duration_s:
        video['duration_s'] = int(c.duration_s)
    rec = {
        'id': f"{local_day}-{slugify(title)}-{hashlib.sha1(c.url.encode()).hexdigest()[:6]}",
        'date': local_day, 'date_basis': 'post date', 'reported_date': local_day,
        'location': place, 'region': region, 'nation': nation, 'category': cat, 'tags': [cat],
        'title': title, 'summary': summary, 'stage': st, 'sentence': None, 'verification_tier': tier,
        'collected_by': f'harvester:{c.adapter}', 'sources': sources, 'videos': [video], 'stage_tag': 'Fresh',
        'has_embed': bool(ok), 'posted_at': iso(created),
    }
    if tier == 'tier3_video_evidence':
        rec['prosecution_status'] = 'no_prosecution_known_at_post_date'
        rec['videos_only'] = True
    if c.poster:
        rec.update({'image_url': c.poster, 'image_source': c.url, 'image_alt': title, 'image_publisher': f'{who} on {label}'})
    if c.platform == 'x':
        rec['x_post_id'] = c.native_id
        if c.author_followers is not None:
            rec['x_author_followers'] = c.author_followers
    rec['harvest'] = {'confidence': decision.confidence, 'uk_score': round(decision.uk, 2), 'incident_score': round(decision.inc, 2),
                      'age_at_discovery_h': round(decision.age_h, 1) if decision.age_h is not None else None,
                      'reasons': decision.reasons[:12], 'adapter': c.adapter, 'query': c.query_id,
                      'media_ids': c.media_keys, 'also_seen_at': ex.get('also_seen_at', [])}
    return rec


REQUIRED = ['id', 'date', 'date_basis', 'reported_date', 'location', 'region', 'nation', 'category', 'title', 'summary', 'stage',
            'sentence', 'verification_tier', 'sources', 'videos', 'stage_tag']


def validate(rec):
    errs = [k for k in REQUIRED if k not in rec]
    if not rec.get('title'):
        errs.append('empty title')
    for v in rec.get('videos', []):
        if not v.get('embeddable'):
            errs.append('non-embeddable video')
        if v.get('url', '').endswith(('.mp4', '.m3u8')) and v.get('provider') != 'mynewsdesk':
            errs.append('direct media url')
    if rec.get('verification_tier') == 'tier3_video_evidence' and rec.get('videos_only') is not True:
        errs.append('tier3 social clip must be videos_only')
    return errs
