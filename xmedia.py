#!/usr/bin/env python3
"""Pick an X video URL from a public syndication document.

The file stays on video.twimg.com. This module never downloads the bytes
and never writes them. A 403 or a bad host means there is no URL, and the
player falls back to the official embed.
"""
import json
from urllib.parse import urlparse

HOST = 'video.twimg.com'
CAP = 950000


def pick_mp4(doc):
    """Highest MP4 at or under CAP bitrate, else the lowest MP4, else ''."""
    if not isinstance(doc, dict):
        return ''
    variants = []
    media = list(doc.get('mediaDetails') or [])
    video = doc.get('video')
    if isinstance(video, dict):
        media.append(video)
    for item in media:
        if not isinstance(item, dict):
            continue
        if item.get('type') not in (None, 'video', 'animated_gif'):
            continue
        info = item.get('video_info') or {}
        for variant in info.get('variants') or []:
            if not isinstance(variant, dict):
                continue
            if variant.get('content_type') != 'video/mp4':
                continue
            url = variant.get('url') or ''
            host = urlparse(url).netloc.lower()
            if host != HOST or not url.startswith('https://'):
                continue
            variants.append((variant.get('bitrate') or 0, url))
    if not variants:
        return ''
    under = [pair for pair in variants if pair[0] and pair[0] <= CAP]
    pool = under or variants
    pool.sort(key=lambda pair: pair[0])
    return pool[-1][1] if under else pool[0][1]


def status_id(url):
    import re
    match = re.search(r'/status/(\d+)', url or '')
    return match.group(1) if match else ''


def load_cache(path):
    try:
        doc = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    items = doc.get('items') if isinstance(doc, dict) else {}
    if not isinstance(items, dict):
        return {}
    return {k: v for k, v in items.items() if isinstance(v, str) and v.startswith('https://' + HOST + '/')}


def resolve(incidents, cache_path, log=print):
    """Fill cache with playback URLs. Network failures leave the old cache."""
    import urllib.request
    items = load_cache(cache_path)
    need = []
    seen = set(items)
    for inc in incidents:
        for video in inc.get('videos') or []:
            url = video.get('url') or ''
            if not video.get('embeddable'):
                continue
            if video.get('provider') not in ('x', '', None) and 'x.com' not in url and 'twitter.com' not in url:
                continue
            sid = status_id(url)
            if sid and sid not in seen:
                seen.add(sid)
                need.append(sid)
    if not need:
        log(f'x play urls: {len(items)} cached, nothing to fetch')
        return items
    log(f'x play urls: fetching {len(need)}')

    def one(sid):
        req = urllib.request.Request(
            f'https://cdn.syndication.twimg.com/tweet-result?id={sid}&token=a&lang=en',
            headers={'User-Agent': 'SaferThanEverUK/1.0'},
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as res:
                if res.status != 200:
                    return sid, ''
                doc = json.loads(res.read().decode('utf-8', 'replace'))
        except Exception:
            return sid, ''
        return sid, pick_mp4(doc)

    from concurrent.futures import ThreadPoolExecutor
    found = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        for sid, url in pool.map(one, need):
            if url:
                items[sid] = url
                found += 1
    save_cache(cache_path, items)
    log(f'x play urls: {found} new, {len(items)} total')
    return items


def save_cache(path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = {k: v for k, v in items.items() if isinstance(v, str) and v.startswith('https://' + HOST + '/')}
    path.write_text(json.dumps({
        'note': 'Playback URLs on video.twimg.com. The media file is not stored here.',
        'items': clean,
    }, indent=1, sort_keys=True))
