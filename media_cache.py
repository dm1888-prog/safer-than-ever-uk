#!/usr/bin/env python3
"""Posters, embed health, and official-video discovery. Stdlib plus ffmpeg.

X clips are not downloaded. A poster is a still image from the public
syndication or thumbnail endpoint. Direct mp4 URLs are only recorded when a
police/Mynewsdesk page already linked from that story publishes one.
"""
import hashlib, json, re, subprocess, time
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

import providers

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / 'media'
POSTERS = MEDIA / 'posters'
HEALTH = ROOT / 'data' / 'video-health.json'
UA = 'safer-than-ever-uk/1.0 (poster and embed check; +https://dm1888-prog.github.io/safer-than-ever-uk/)'
YT = providers.YT
MP4 = re.compile(r'https://[^\s"\'<>]+\.mp4')
PLAYER = re.compile(r'https://mnd-assets\.mynewsdesk[^"\'<>\s]+')
OG = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', re.I)
OG2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I)

OFFICIAL_HOST_BITS = ('news.met.police.uk', 'mynewsdesk.com', 'police.uk')


def _fetch(url, timeout=18):
    req = Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
    with urlopen(req, timeout=timeout) as res:
        return res.status, res.read(), dict(res.headers)


def poster_name(key):
    return hashlib.sha1(key.encode('utf-8')).hexdigest()[:16] + '.webp'


def _dims(path):
    try:
        out = subprocess.check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', str(path),
        ], text=True, timeout=20).strip()
        w, h = out.split('x')
        return int(w), int(h)
    except Exception:
        return None


def to_webp(blob, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix('.src')
    tmp.write_bytes(blob)
    try:
        subprocess.check_call([
            'ffmpeg', '-y', '-loglevel', 'error', '-i', str(tmp),
            '-vf', 'scale=640:360:force_original_aspect_ratio=increase,crop=640:360',
            '-c:v', 'libwebp', '-quality', '58', str(dest),
        ], timeout=30)
    except Exception:
        return None
    finally:
        tmp.unlink(missing_ok=True)
    dims = _dims(dest)
    if not dims or not dest.exists() or dest.stat().st_size < 400:
        dest.unlink(missing_ok=True)
        return None
    return dims


def videos_from_html(html, page_url):
    """Official players found inside a page this story already cites."""
    found, seen = [], set()
    def add(video):
        key = (video.get('embed_url') or video.get('url') or '').split('?')[0]
        if not key or key in seen:
            return
        seen.add(key)
        found.append(video)
    for m in YT.finditer(html or ''):
        vid = m.group(1)
        add({
            'platform': 'youtube', 'provider': 'youtube',
            'url': f'https://www.youtube.com/watch?v={vid}',
            'embed_url': f'https://www.youtube-nocookie.com/embed/{vid}',
            'embeddable': True, 'embed_type': 'youtube',
            'title': 'Official video on the source page',
            'embed_check': f'youtube id on {page_url}',
        })
    for m in MP4.finditer(html or ''):
        u = m.group(0).rstrip(').,;')
        if not u.startswith('https://'):
            continue
        add({
            'platform': 'file', 'provider': 'file', 'url': u, 'embed_url': u,
            'embeddable': True, 'embed_type': 'file',
            'title': 'Official video file on the source page',
            'embed_check': f'mp4 on {page_url}',
        })
    for m in PLAYER.finditer(html or ''):
        u = m.group(0)
        if '/player' not in u and 'videos' not in u:
            continue
        add({
            'platform': 'mynewsdesk', 'provider': 'mynewsdesk', 'url': page_url, 'embed_url': u,
            'embeddable': True, 'embed_type': 'iframe',
            'title': 'Mynewsdesk player on the source page',
            'embed_check': f'player on {page_url}',
        })
    return found


def _already(incident, video):
    keys = set()
    for v in incident.get('videos') or []:
        for k in ('url', 'embed_url'):
            if v.get(k):
                keys.add(v[k].split('?')[0])
    for k in ('url', 'embed_url'):
        if video.get(k) and video[k].split('?')[0] in keys:
            return True
    yid = providers.yt_id(video)
    if yid and any(providers.yt_id(v) == yid for v in incident.get('videos') or []):
        return True
    return False


def _x_status(url):
    m = re.search(r'/status/(\d+)', url or '')
    return m.group(1) if m else ''


def _syndication(status_id):
    url = f'https://cdn.syndication.twimg.com/tweet-result?id={status_id}&token=a&lang=en'
    status, body, _ = _fetch(url)
    if status != 200:
        return {'ok': False, 'reason': f'HTTP {status}'}
    try:
        doc = json.loads(body.decode('utf-8', 'replace'))
    except json.JSONDecodeError:
        return {'ok': False, 'reason': 'not json'}
    media = doc.get('mediaDetails') or []
    video = next((m for m in media if m.get('type') in ('video', 'animated_gif')), None)
    if not video:
        return {'ok': False, 'reason': 'no video'}
    dur = ((video.get('video_info') or {}).get('duration_millis') or 0) / 1000
    return {
        'ok': True,
        'reason': 'video',
        'poster': video.get('media_url_https') or '',
        'duration_s': int(dur) if dur else None,
    }


def _apply_poster(video, blob, key):
    name = poster_name(key)
    dest = POSTERS / name
    if not dest.exists():
        dims = to_webp(blob, dest)
        if not dims:
            return
    else:
        dims = _dims(dest)
        if not dims:
            return
    video['poster'] = f'media/posters/{name}'
    video['poster_w'], video['poster_h'] = dims


def load_health():
    if not HEALTH.exists():
        return {}
    try:
        raw = json.loads(HEALTH.read_text())
    except json.JSONDecodeError:
        return {}
    blob = raw.get('videos') if isinstance(raw, dict) else {}
    while isinstance(blob, dict) and isinstance(blob.get('videos'), dict) and not any(str(k).startswith('http') for k in blob):
        blob = blob['videos']
    if not isinstance(blob, dict):
        return {}
    return {k: v for k, v in blob.items() if isinstance(v, dict) and str(k).startswith('http')}


def prepare(incidents, log=print, pause=0.12, freeze_ids=None):
    """Mutates incidents: posters, health, provider, and verified official videos.

    freeze_ids are records already in the archive. A build must not attach a
    newly discovered video onto them or rewrite their stored fields.
    """
    health = load_health()
    added = []
    freeze_ids = set(freeze_ids or ())
    seen_pages, page_budget = set(), 24
    # Official pages already cited by a story. Capped so a build cannot wander the web.
    for inc in incidents:
        if inc.get('id') in freeze_ids:
            continue
        for src in inc.get('sources') or []:
            if page_budget <= 0:
                break
            url = src.get('url') or ''
            host = urlparse(url).netloc.lower()
            if not url.startswith('https://') or url in seen_pages or not any(bit in host for bit in OFFICIAL_HOST_BITS):
                continue
            if 'cps.gov.uk' in host or 'judiciary' in host:
                continue
            seen_pages.add(url)
            page_budget -= 1
            try:
                status, body, _ = _fetch(url, timeout=16)
                time.sleep(pause)
            except (URLError, HTTPError, TimeoutError) as exc:
                log(f'official page skipped {url[:80]} ({exc.__class__.__name__})')
                continue
            if status != 200:
                continue
            html = body.decode('utf-8', 'replace')
            for video in videos_from_html(html, url):
                if _already(inc, video):
                    continue
                inc.setdefault('videos', []).append(video)
                added.append((inc['id'], video.get('provider'), video.get('url', '')[:90]))
                log(f'attached {video.get("provider")} to {inc["id"]}')
    checked = 0
    for inc in incidents:
        for video in inc.get('videos') or []:
            provider = providers.detect(video)
            if provider:
                video['provider'] = provider
            url = video.get('url') or ''
            if provider == 'x' or providers.X_STATUS.search(url):
                sid = _x_status(url)
                if not sid:
                    continue
                cached = health.get(url) or {}
                info = None
                poster_ready = video.get('poster') and (ROOT / video['poster']).exists()
                if cached.get('ok') is True and poster_ready:
                    info = cached
                elif cached.get('ok') is False:
                    info = cached
                else:
                    try:
                        info = _syndication(sid)
                        time.sleep(pause)
                        checked += 1
                    except (URLError, HTTPError, TimeoutError) as exc:
                        info = cached or {'ok': True, 'reason': f'unchecked {exc.__class__.__name__}'}
                info = dict(info or {})
                health[url] = {k: info.get(k) for k in ('ok', 'reason', 'duration_s', 'poster') if info.get(k) is not None or k in ('ok', 'reason')}
                if info.get('ok') is False:
                    video['unavailable'] = True
                    video['embeddable'] = False
                    video['embed_type'] = 'link'
                    continue
                video.pop('unavailable', None)
                if info.get('duration_s') and not video.get('duration_s'):
                    video['duration_s'] = info['duration_s']
                poster_url = info.get('poster') or ''
                if poster_url.startswith('https://') and not video.get('poster'):
                    try:
                        st, blob, _ = _fetch(poster_url, timeout=18)
                        if st == 200:
                            _apply_poster(video, blob, poster_url)
                    except (URLError, HTTPError, TimeoutError):
                        pass
            elif provider == 'youtube':
                vid = providers.yt_id(video)
                if not vid:
                    continue
                if inc.get('id') in freeze_ids and video.get('poster'):
                    continue
                thumb = f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg'
                try:
                    st, blob, _ = _fetch(thumb, timeout=18)
                    time.sleep(pause)
                    if st == 200 and len(blob) > 800:
                        health[url or thumb] = {'ok': True, 'reason': 'thumbnail'}
                        video.pop('unavailable', None)
                        if not video.get('poster'):
                            _apply_poster(video, blob, thumb)
                    else:
                        health[url or thumb] = {'ok': False, 'reason': f'thumbnail HTTP {st}'}
                        video['unavailable'] = True
                        video['embeddable'] = False
                except (URLError, HTTPError, TimeoutError) as exc:
                    health[url or thumb] = {'ok': True, 'reason': f'unchecked {exc.__class__.__name__}'}
            elif provider in ('file', 'mynewsdesk', 'iframe') and not video.get('poster'):
                page = video.get('url') or ''
                if page.startswith('https://'):
                    try:
                        st, body, _ = _fetch(page, timeout=16)
                        if st == 200:
                            html = body.decode('utf-8', 'replace')
                            m = OG.search(html) or OG2.search(html)
                            if m and m.group(1).startswith('https://'):
                                st2, blob, _ = _fetch(m.group(1), timeout=16)
                                if st2 == 200:
                                    _apply_poster(video, blob, m.group(1))
                    except (URLError, HTTPError, TimeoutError):
                        pass
    HEALTH.parent.mkdir(parents=True, exist_ok=True)
    HEALTH.write_text(json.dumps({'checked_x': checked, 'count': len(health), 'videos': health}, ensure_ascii=False, indent=1) + '\n')
    ok = sum(1 for v in health.values() if v.get('ok'))
    bad = sum(1 for v in health.values() if v.get('ok') is False)
    log(f'posters/health: {ok} available, {bad} unavailable, {len(added)} official video(s) attached')
    return {'added': added, 'ok': ok, 'bad': bad}
