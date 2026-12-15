#!/usr/bin/env python3
"""Embed provider registry. Official players only; nothing is re-hosted.

autoplay:
  muted   desktop hover and in-view playback can start muted
  gesture the platform blocks reliable muted autoplay; show a poster until tap
"""
import re
from urllib.parse import quote, urlparse

YT = re.compile(r'(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})')
X_STATUS = re.compile(r'(?:x|twitter)\.com/([^/]+)/status/(\d+)', re.I)
VIMEO = re.compile(r'vimeo\.com/(?:video/)?(\d+)')
DM = re.compile(r'dailymotion\.com/(?:video|embed/video)/([a-z0-9]+)', re.I)
STREAMABLE = re.compile(r'streamable\.com/(?:e/)?([a-z0-9]+)', re.I)
TIKTOK = re.compile(r'tiktok\.com/(?:@[^/]+/video|embed/v2)/(\d+)')
REDDIT = re.compile(r'reddit\.com(/r/[^/]+/comments/[a-z0-9]+/)', re.I)
IG = re.compile(r'instagram\.com/(?:p|reel|tv)/([A-Za-z0-9_-]+)')
FB = re.compile(r'(?:facebook\.com|fb\.watch)/', re.I)

# Order is the public report order.
PROVIDERS = {
    'youtube': {
        'label': 'YouTube',
        'autoplay': 'muted',
        'desktop_hover': True,
        'ios_inview': True,
        'notes': 'youtube-nocookie embed, autoplay=1&mute=1. iOS usually allows muted inline playback; tap sends unMute.',
    },
    'vimeo': {
        'label': 'Vimeo',
        'autoplay': 'muted',
        'desktop_hover': True,
        'ios_inview': True,
        'notes': 'Official player with autoplay=1&muted=1. Tap asks the player to setVolume 1. iOS may still want a gesture.',
    },
    'dailymotion': {
        'label': 'Dailymotion',
        'autoplay': 'muted',
        'desktop_hover': True,
        'ios_inview': False,
        'notes': 'Official embed autoplay=1&mute=1 works on desktop hover. iOS often blocks it, so phones get the poster until tap.',
    },
    'streamable': {
        'label': 'Streamable',
        'autoplay': 'muted',
        'desktop_hover': True,
        'ios_inview': True,
        'notes': 'Official /e/ embed with autoplay=1&muted=1.',
    },
    'file': {
        'label': 'File',
        'autoplay': 'muted',
        'desktop_hover': True,
        'ios_inview': True,
        'notes': 'Native video with the browser controls, playsinline, preload=none and a poster. Used for police mp4s that are published for embedding. The file stays on the owner host.',
    },
    'mynewsdesk': {
        'label': 'Mynewsdesk',
        'autoplay': 'gesture',
        'desktop_hover': False,
        'ios_inview': False,
        'notes': 'Official Mynewsdesk player iframe. No mute API, so the poster stays until tap.',
    },
    'x': {
        'label': 'X',
        'autoplay': 'gesture',
        'desktop_hover': False,
        'ios_inview': False,
        'notes': 'Default is a native video of the mp4 X already publishes on video.twimg.com (syndication mediaDetails), with a source link. A flag switches that off. Fallback is the official Tweet embed, one tap on X\'s play control. The file is never copied onto this site.',
    },
    'reddit': {
        'label': 'Reddit',
        'autoplay': 'gesture',
        'desktop_hover': False,
        'ios_inview': False,
        'notes': 'Official redditmedia embed. Poster until tap.',
    },
    'tiktok': {
        'label': 'TikTok',
        'autoplay': 'gesture',
        'desktop_hover': False,
        'ios_inview': False,
        'notes': 'Official /embed/v2 player. Autoplay is inconsistent and not safely muteable, so poster until tap.',
    },
    'instagram': {
        'label': 'Instagram',
        'autoplay': 'gesture',
        'desktop_hover': False,
        'ios_inview': False,
        'notes': 'Official /embed iframe. Poster until tap.',
    },
    'facebook': {
        'label': 'Facebook',
        'autoplay': 'gesture',
        'desktop_hover': False,
        'ios_inview': False,
        'notes': 'Official video plugin. No app key. Poster until tap.',
    },
    'iframe': {
        'label': 'Player',
        'autoplay': 'gesture',
        'desktop_hover': False,
        'ios_inview': False,
        'notes': 'An official third-party player page that allows framing. Poster until tap.',
    },
}


def autoplay_matrix():
    rows = []
    for key, meta in PROVIDERS.items():
        rows.append({
            'provider': key,
            'desktop_hover_muted': bool(meta['desktop_hover']),
            'ios_inview_muted': bool(meta['ios_inview']),
            'notes': meta['notes'],
        })
    return rows


def _host(url):
    try:
        return urlparse(url or '').netloc.lower()
    except Exception:
        return ''


def detect(video):
    """Return a provider id for a video object. Empty string when it is only a link."""
    if not isinstance(video, dict):
        return ''
    hinted = (video.get('provider') or '').strip().lower()
    if hinted in PROVIDERS:
        return hinted
    url = video.get('url') or ''
    embed = video.get('embed_url') or ''
    blob = embed or url
    kind = video.get('embed_type') or ''
    if kind == 'youtube' or YT.search(blob) or YT.search(url):
        return 'youtube'
    if kind == 'file' or re.search(r'\.(mp4|webm)(\?|$)', blob, re.I):
        return 'file'
    host = _host(embed) + ' ' + _host(url)
    if 'mynewsdesk' in host:
        return 'mynewsdesk'
    if kind == 'x' or X_STATUS.search(url) or X_STATUS.search(embed):
        return 'x'
    if VIMEO.search(blob):
        return 'vimeo'
    if DM.search(blob):
        return 'dailymotion'
    if STREAMABLE.search(blob):
        return 'streamable'
    if TIKTOK.search(blob):
        return 'tiktok'
    if REDDIT.search(blob) or 'v.redd.it' in host:
        return 'reddit'
    if IG.search(blob):
        return 'instagram'
    if FB.search(blob) and ('video' in blob or 'watch' in blob or 'fb.watch' in blob):
        return 'facebook'
    if kind == 'iframe' and embed.startswith('https://'):
        return 'iframe'
    return ''


def yt_id(video):
    m = YT.search(video.get('embed_url') or '') or YT.search(video.get('url') or '')
    return m.group(1) if m else ''


def x_handle(video):
    m = X_STATUS.search(video.get('url') or '') or X_STATUS.search(video.get('embed_url') or '')
    return m.group(1) if m else ''


def x_status_id(video):
    m = X_STATUS.search(video.get('url') or '') or X_STATUS.search(video.get('embed_url') or '')
    return m.group(2) if m else ''


def x_iframe_src(video, theme='dark'):
    """Official embed. One tap on X's own play control. Used when native playback is off or fails."""
    sid = x_status_id(video)
    if not sid:
        return ''
    theme = 'dark' if theme != 'light' else 'light'
    return f'https://platform.twitter.com/embed/Tweet.html?id={sid}&dnt=true&theme={theme}'


def embed_src(video, autoplay=False):
    """Official embed URL, or '' when the native file element should be used."""
    provider = detect(video)
    url = video.get('url') or ''
    embed = video.get('embed_url') or ''
    if provider == 'youtube':
        vid = yt_id(video)
        if not vid:
            return ''
        q = 'rel=0&modestbranding=1&playsinline=1&controls=0&enablejsapi=1&iv_load_policy=3'
        if autoplay:
            q += '&autoplay=1&mute=1'
        return f'https://www.youtube-nocookie.com/embed/{vid}?{q}'
    if provider == 'vimeo':
        m = VIMEO.search(embed or url)
        if not m:
            return ''
        q = 'playsinline=1'
        if autoplay:
            q += '&autoplay=1&muted=1'
        return f'https://player.vimeo.com/video/{m.group(1)}?{q}'
    if provider == 'dailymotion':
        m = DM.search(embed or url)
        if not m:
            return ''
        q = 'queue-enable=false&ui-start-screen-info=0&controls=0'
        if autoplay:
            q += '&autoplay=1&mute=1'
        return f'https://www.dailymotion.com/embed/video/{m.group(1)}?{q}'
    if provider == 'streamable':
        m = STREAMABLE.search(embed or url)
        if not m:
            return ''
        q = 'autoplay=1&muted=1' if autoplay else ''
        base = f'https://streamable.com/e/{m.group(1)}'
        return base + (('?' + q) if q else '')
    if provider == 'file':
        return ''
    if provider == 'mynewsdesk':
        return embed if embed.startswith('https://') else ''
    if provider == 'x':
        return url if X_STATUS.search(url) else ''
    if provider == 'reddit':
        m = REDDIT.search(url) or REDDIT.search(embed)
        if not m:
            return ''
        return 'https://www.redditmedia.com' + m.group(1).rstrip('/') + '?ref_source=embed&embed=true&theme=dark'
    if provider == 'tiktok':
        m = TIKTOK.search(url) or TIKTOK.search(embed)
        if not m:
            return ''
        return f'https://www.tiktok.com/embed/v2/{m.group(1)}'
    if provider == 'instagram':
        m = IG.search(url) or IG.search(embed)
        if not m:
            return ''
        return f'https://www.instagram.com/p/{m.group(1)}/embed'
    if provider == 'facebook':
        href = quote(url or embed, safe='')
        return f'https://www.facebook.com/plugins/video.php?href={href}&show_text=false&width=560'
    if provider == 'iframe':
        return embed if embed.startswith('https://') else ''
    return ''


def file_src(video):
    blob = video.get('embed_url') or video.get('url') or ''
    if blob.startswith('https://') and re.search(r'\.(mp4|webm)(\?|$)', blob, re.I):
        return blob
    return ''


def validate_video(video, poster_exists):
    """Return a list of problems. poster_exists(path) -> bool."""
    problems = []
    if not isinstance(video, dict):
        return ['video is not an object']
    provider = (video.get('provider') or '').strip().lower()
    if provider and provider not in PROVIDERS:
        problems.append(f'unknown provider {provider}')
    elif provider:
        inferred = detect(dict(video, provider=''))
        if inferred and inferred != provider and not (provider == 'iframe' and inferred):
            # A stored provider may be more specific than inference. Only flag contradictions.
            if inferred != provider and provider != 'file':
                pass
    for key in ('embed_url', 'url'):
        val = video.get(key) or ''
        if val and not str(val).startswith('https://'):
            problems.append(f'{key} is not https')
    poster = video.get('poster') or ''
    if poster:
        if poster.startswith('http') or poster.startswith('/') or '..' in poster:
            problems.append('poster must be a site-relative path')
        elif not poster_exists(poster):
            problems.append(f'missing poster {poster}')
    for dim in ('poster_w', 'poster_h'):
        if video.get(dim) is not None and not isinstance(video.get(dim), int):
            problems.append(f'{dim} must be an integer')
    return problems


def preconnect_hosts(providers_present):
    """Hosts to warm on the videos page. Preconnect only what this edition uses."""
    table = {
        'youtube': 'https://www.youtube-nocookie.com',
        'vimeo': 'https://player.vimeo.com',
        'dailymotion': 'https://www.dailymotion.com',
        'streamable': 'https://streamable.com',
        'x': 'https://platform.x.com',
        'reddit': 'https://www.redditmedia.com',
        'tiktok': 'https://www.tiktok.com',
        'instagram': 'https://www.instagram.com',
        'facebook': 'https://www.facebook.com',
        'mynewsdesk': 'https://mnd-assets.mynewsdesk.com',
    }
    dns = {
        'youtube': 'https://i.ytimg.com',
        'x': 'https://syndication.twitter.com',
        'mynewsdesk': 'https://mnd-assets.mynewsdesk.dev',
    }
    pre, extra = [], []
    for key in providers_present:
        if key in table and table[key] not in pre:
            pre.append(table[key])
        if key in dns and dns[key] not in extra:
            extra.append(dns[key])
    # Always advertise the rest as dns-prefetch so the first tap is warmer,
    # without opening a connection for a provider this edition does not use.
    prefetch = [h for h in table.values() if h not in pre]
    return pre, extra, prefetch
