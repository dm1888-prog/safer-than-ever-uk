"""Canonical ids, URL normalisation and id-embedded timestamps."""
import datetime as dt
import re
from urllib.parse import urlparse, parse_qs, unquote

X_STATUS = re.compile(r'(?:https?://)?(?:www\.|mobile\.|m\.)?(?:x|twitter|fxtwitter|vxtwitter|fixupx)\.com/(?:([A-Za-z0-9_]{1,20})|i(?:/web)?)/status(?:es)?/(\d{6,25})', re.I)
YT = re.compile(r'(?:youtube(?:-nocookie)?\.com/(?:watch\?(?:.*&)?v=|embed/|shorts/|live/|v/)|youtu\.be/)([\w-]{11})')
TIKTOK = re.compile(r'tiktok\.com/(?:@[\w.-]+/video|embed(?:/v2)?|player/v1|v)/(\d{15,22})')
TIKTOK_SHORT = re.compile(r'https?://(?:vm|vt)\.tiktok\.com/[\w]+/?')
REDDIT = re.compile(r'reddit\.com/r/(\w+)/comments/([a-z0-9]{4,10})', re.I)
REDDIT_SHORT = re.compile(r'redd\.it/([a-z0-9]{4,10})', re.I)
BSKY = re.compile(r'bsky\.app/profile/([^/]+)/post/([a-z0-9]{8,20})', re.I)
DM = re.compile(r'(?:dailymotion\.com/(?:video|embed/video)/|dai\.ly/)([a-z0-9]{5,10})', re.I)
STREAMABLE = re.compile(r'streamable\.com/(?:e/|o/)?([a-z0-9]{4,10})\b', re.I)
MND = re.compile(r'news\.met\.police\.uk/videos/([\w.-]+)', re.I)

TWITTER_EPOCH_MS = 1288834974657


def x_time(status_id):
    """Creation time encoded in an X snowflake id (UTC)."""
    try:
        ms = (int(status_id) >> 22) + TWITTER_EPOCH_MS
        return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc)
    except Exception:
        return None


def tiktok_time(video_id):
    """TikTok video ids carry the upload second in their top 32 bits."""
    try:
        sec = int(video_id) >> 32
        if 1.4e9 < sec < 2.2e9:
            return dt.datetime.fromtimestamp(sec, dt.timezone.utc)
    except Exception:
        pass
    return None


def canonical(url):
    """Return (platform, native_id) for any URL form we understand, else ('', '')."""
    u = unquote(url or '')
    for rx, plat in ((X_STATUS, 'x'),):
        m = rx.search(u)
        if m:
            return plat, m.group(2)
    m = YT.search(u)
    if m:
        return 'youtube', m.group(1)
    m = TIKTOK.search(u)
    if m:
        return 'tiktok', m.group(1)
    m = REDDIT.search(u)
    if m:
        return 'reddit', m.group(2).lower()
    m = REDDIT_SHORT.search(u)
    if m:
        return 'reddit', m.group(1).lower()
    m = BSKY.search(u)
    if m:
        return 'bluesky', m.group(2)
    m = DM.search(u)
    if m:
        return 'dailymotion', m.group(1).lower()
    m = STREAMABLE.search(u)
    if m:
        return 'streamable', m.group(1).lower()
    m = MND.search(u)
    if m:
        return 'mynewsdesk', m.group(1).lower()
    return '', ''


def norm_url(url):
    u = (url or '').strip()
    if not u:
        return ''
    p = urlparse(u if '://' in u else 'https://' + u)
    host = p.netloc.lower().replace('www.', '').replace('mobile.', '').replace('m.', '', 1 if p.netloc.lower().startswith('m.') else 0)
    if host in ('twitter.com', 'x.com'):
        host = 'x.com'
    path = p.path.rstrip('/')
    keep = ''
    if 'youtube.com' in host and p.path == '/watch':
        v = parse_qs(p.query).get('v', [''])[0]
        keep = '?v=' + v
    return f'{host}{path}{keep}'.lower()


def parse_iso(s):
    if not s:
        return None
    try:
        s = s.strip().replace('Z', '+00:00')
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(dt.timezone.utc)
    except Exception:
        return None


def iso(d):
    return d.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if d else ''
