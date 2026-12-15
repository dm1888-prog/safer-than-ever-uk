"""Public embed endpoints used both to hydrate mined links and to prove embeddability.

All are the platforms' own embed/oEmbed endpoints (what their players use):
  X        cdn.syndication.twimg.com/tweet-result  (widgets.js data source) + publish.twitter.com/oembed
  YouTube  youtube.com/oembed  (401/403 = embedding disabled by owner, 404 = gone)
  TikTok   tiktok.com/oembed
  Bluesky  embed.bsky.app/oembed
  Dailymotion api.dailymotion.com/video/<id>?fields=allow_embed,private,...
  Mynewsdesk  the og:video player URL must answer 200
"""
import math, re
from urllib.parse import quote

from . import net
from .ids import x_time, tiktok_time, iso

MEDIA_ID = re.compile(r'(?:amplify_video_thumb|ext_tw_video_thumb|tweet_video_thumb)/(\d+)/')


def _js_base36(x):
    """Number.prototype.toString(36) for the widget token (integer part + 8 fractional digits)."""
    digits = '0123456789abcdefghijklmnopqrstuvwxyz'
    ip, fp = int(x), x - int(x)
    s = ''
    while True:
        s = digits[ip % 36] + s; ip //= 36
        if not ip:
            break
    if fp:
        s += '.'
        for _ in range(10):
            fp *= 36; d = int(fp); s += digits[d]; fp -= d
    return s


def x_token(status_id):
    return re.sub(r'(0+|\.)', '', _js_base36((int(status_id) / 1e15) * math.pi))


def x_syndication(status_id):
    r = net.get(f'https://cdn.syndication.twimg.com/tweet-result?id={status_id}&token={x_token(status_id)}&lang=en')
    if r.status != 200:
        return {'ok': False, 'status': r.status, 'reason': 'not public / deleted' if r.status == 404 else f'http {r.status}'}
    try:
        d = r.json()
    except ValueError:
        return {'ok': False, 'status': r.status, 'reason': 'bad json'}
    if d.get('__typename') == 'TweetTombstone' or not d.get('id_str'):
        return {'ok': False, 'status': 200, 'reason': 'tombstone'}
    md = d.get('mediaDetails') or []
    vids = [m for m in md if m.get('type') == 'video']
    gifs = [m for m in md if m.get('type') == 'animated_gif']
    media_ids = [m.get('id_str') for m in vids if m.get('id_str')]
    for m in vids:
        mm = MEDIA_ID.search(m.get('media_url_https') or '')
        if mm:
            media_ids.append(mm.group(1))
    text = ((d.get('note_tweet') or {}).get('note_tweet_results', {}).get('result', {}).get('text')) or d.get('text') or ''
    return {'ok': True, 'status': 200, 'id': d['id_str'], 'text': text, 'created_at': d.get('created_at'),
            'handle': (d.get('user') or {}).get('screen_name', ''), 'name': (d.get('user') or {}).get('name', ''),
            'has_video': bool(vids), 'gif_only': bool(gifs) and not vids, 'sensitive': d.get('possibly_sensitive'),
            'duration_s': int((vids[0].get('video_info') or {}).get('duration_millis', 0) / 1000) if vids else None,
            'poster': vids[0].get('media_url_https') if vids else '', 'media_ids': sorted(set(media_ids)),
            'quoted': (d.get('quoted_tweet') or {}).get('id_str'), 'lang': d.get('lang'),
            'availability': ((d.get('video') or {}).get('mediaAvailability') or {}).get('status')}


def youtube_oembed(video_id):
    r = net.get(f'https://www.youtube.com/oembed?url={quote("https://www.youtube.com/watch?v=" + video_id)}&format=json')
    if r.status == 200:
        d = r.json()
        return {'ok': True, 'status': 200, 'title': d.get('title', ''), 'author': d.get('author_name', ''), 'author_url': d.get('author_url', '')}
    return {'ok': False, 'status': r.status, 'reason': {401: 'embedding disabled', 403: 'embedding disabled', 404: 'removed/private', 400: 'bad id'}.get(r.status, f'http {r.status}')}


def tiktok_oembed(url):
    r = net.get(f'https://www.tiktok.com/oembed?url={quote(url, safe="")}')
    if r.status == 200:
        try:
            d = r.json()
        except ValueError:
            return {'ok': False, 'status': 200, 'reason': 'bad json'}
        if d.get('html'):
            m = re.search(r'data-video-id="(\d+)"', d['html']) or re.search(r'/video/(\d+)', d.get('html', ''))
            return {'ok': True, 'status': 200, 'title': d.get('title', ''), 'author': d.get('author_unique_id') or d.get('author_name', ''),
                    'author_name': d.get('author_name', ''), 'video_id': m.group(1) if m else '', 'poster': d.get('thumbnail_url', '')}
    return {'ok': False, 'status': r.status, 'reason': f'http {r.status}'}


def reddit_oembed(permalink):
    """Reddit's official oEmbed endpoint (www.reddit.com/oembed). 200 + reddit-embed-bq blockquote = the post exists and can be
    embedded; 404 = no such post. (reddit.com JSON/RSS are blocked from this box; oEmbed is the sanctioned embed API and answers.)"""
    r = net.get(f'https://www.reddit.com/oembed?url={quote(permalink, safe="")}', tries=1)
    if r.status != 200:
        return {'ok': False, 'status': r.status}
    try:
        d = r.json()
    except ValueError:
        return {'ok': False, 'status': 200, 'reason': 'bad json'}
    pid = re.search(r'/comments/(\w+)', permalink)
    ok = 'reddit-embed-bq' in (d.get('html') or '') and bool(pid) and pid.group(1) in d.get('html', '')
    return {'ok': ok, 'status': 200, 'author': d.get('author_name', ''), 'title': d.get('title', '')}


def arctic_post(pid):
    r = net.get(f'https://arctic-shift.photon-reddit.com/api/posts/ids?ids={pid}', timeout=40, tries=1)
    if r.status != 200:
        return None
    try:
        data = r.json().get('data') or []
    except ValueError:
        return None
    return data[0] if data else None


def bsky_oembed(post_url):
    r = net.get(f'https://embed.bsky.app/oembed?url={quote(post_url, safe="")}')
    return {'ok': r.status == 200, 'status': r.status}


def dailymotion_check(video_id):
    r = net.get(f'https://api.dailymotion.com/video/{video_id}?fields=allow_embed,private,status,explicit')
    if r.status != 200:
        return {'ok': False, 'status': r.status, 'reason': f'http {r.status}'}
    d = r.json()
    ok = bool(d.get('allow_embed')) and not d.get('private') and d.get('status') in (None, 'published') and not d.get('explicit')
    return {'ok': ok, 'status': 200, 'reason': '' if ok else f"allow_embed={d.get('allow_embed')} private={d.get('private')} status={d.get('status')}"}


def resolve_redirect(url):
    """Follow a short link (t.co, vm.tiktok.com, buff.ly ...) to its target with one GET."""
    r = net.get(url, tries=1)
    return r.url if r.status < 400 else ''


def time_from_id(platform, native_id):
    if platform == 'x':
        return iso(x_time(native_id))
    if platform == 'tiktok':
        return iso(tiktok_time(native_id))
    return ''
