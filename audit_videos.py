#!/usr/bin/env python3
"""Safer Than Ever UK - video embeddability audit.

Marks every video object with  embeddable: true|false  and  embed_type:
  x        X/Twitter status whose post really carries a video (checked via X's public syndication endpoint)
  youtube  YouTube watch/shorts/youtu.be (rendered with youtube-nocookie iframe)
  iframe   official player that allows framing (e.g. Met Police / Mynewsdesk player; checked for X-Frame-Options / CSP frame-ancestors)
  file     direct .mp4 / .webm media
  link     newsroom article pages that cannot be played inline -> embeddable: false (stays on the main feed as a link-out)
  python3 audit_videos.py [--refresh]
"""
import json, re, sys, time, argparse
from pathlib import Path
import requests
ROOT = Path(__file__).resolve().parent; DATA = ROOT / 'data'
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; SaferThanEverUK-archive/1.0)'
YT = re.compile(r'(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})')

def x_has_video(url):
    m = re.search(r'status/(\d+)', url)
    if not m: return False, 'no status id'
    try:
        r = S.get('https://cdn.syndication.twimg.com/tweet-result', params={'id': m.group(1), 'token': 'a', 'lang': 'en'}, timeout=15)
        if r.status_code != 200: return False, f'syndication HTTP {r.status_code}'
        j = r.json(); types = [x.get('type') for x in j.get('mediaDetails', [])]
        return ('video' in types or 'animated_gif' in types or bool(j.get('video'))), 'media: ' + (','.join(t for t in types if t) or 'none')
    except Exception as e:
        return False, 'error ' + str(e)[:60]

def frameable(url):
    try:
        r = S.get(url, timeout=15)
        xfo = (r.headers.get('x-frame-options') or '').lower(); csp = (r.headers.get('content-security-policy') or '').lower()
        if r.status_code != 200: return False, f'HTTP {r.status_code}'
        if xfo in ('deny', 'sameorigin'): return False, 'X-Frame-Options ' + xfo
        if 'frame-ancestors' in csp and not re.search(r"frame-ancestors[^;]*(\*|https:)", csp): return False, 'CSP frame-ancestors'
        return True, 'frameable HTTP 200'
    except Exception as e:
        return False, 'error ' + str(e)[:60]

def audit(incidents, refresh=False, log=print):
    n = {'true': 0, 'false': 0}
    for i in incidents:
        for v in i.get('videos', []):
            if 'embeddable' in v and not refresh:
                n[str(v['embeddable']).lower()] += 1; continue
            u, em = v.get('url', ''), v.get('embed_url') or ''
            if YT.search(em or u): ok, t, why = True, 'youtube', 'YouTube id'
            elif re.search(r'\.(mp4|webm)(\?|$)', em or u, re.I) and (em or u).startswith('https://'): ok, t, why = True, 'file', 'direct media file'
            elif re.search(r'(x|twitter)\.com/[^/]+/status/\d+', u): ok, why = x_has_video(u); t = 'x' if ok else 'link'
            elif em.startswith('https://'): ok, why = frameable(em); t = 'iframe' if ok else 'link'
            else: ok, t, why = False, 'link', 'article page (not playable inline)'
            v['embeddable'], v['embed_type'], v['embed_check'] = ok, t, why
            n[str(ok).lower()] += 1
            time.sleep(0.15)
        i['has_embed'] = any(v.get('embeddable') for v in i.get('videos', []))
        if not i['has_embed']: i.pop('has_embed')
    log(f"videos: {n['true']} embeddable, {n['false']} link-only; stories with an embeddable video: {sum(1 for i in incidents if i.get('has_embed'))}")
    return n

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--refresh', action='store_true'); a = ap.parse_args()
    sys.path.insert(0, str(ROOT)); from collect import save_incidents
    doc = json.loads((DATA / 'incidents.json').read_text())
    audit(doc['incidents'], refresh=a.refresh)
    for i in doc['incidents']:
        for v in i.get('videos', []):
            if not v['embeddable']: print('  link-only:', i['date'], v.get('url', '')[:80], '|', v['embed_check'])
    save_incidents(doc)
