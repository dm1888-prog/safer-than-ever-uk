"""X adapter.

X reads go through Grok Bot's X connector (search_posts_all), which only a TS cell
or a scheduled routine can call. The planner (queries.py) writes a plan; the
bridge executes it and drops raw X API v2 responses into inbox_x/<run>/<qid>.json.
This module parses those responses. Pure functions, no network.
"""
import json
from pathlib import Path

from ..ids import x_time, iso
from ..model import Candidate
from ..sources import OFFICIAL_X


def parse_response(doc, query_id='', adapter='x-search'):
    resp = doc.get('response', doc)
    inc = resp.get('includes') or {}
    users = {u['id']: u for u in inc.get('users') or []}
    media = {m['media_key']: m for m in inc.get('media') or []}
    places = {p['id']: p for p in inc.get('places') or []}
    out = []
    for p in resp.get('data') or []:
        u = users.get(p.get('author_id'), {})
        handle = u.get('username') or ''
        mks = (p.get('attachments') or {}).get('media_keys') or []
        vids = [media[k] for k in mks if k in media and media[k].get('type') in ('video', 'animated_gif')]
        real_vids = [m for m in vids if m.get('type') == 'video']
        links = []
        for e in ((p.get('entities') or {}).get('urls') or []):
            x = e.get('unwound_url') or e.get('expanded_url') or e.get('url')
            if x:
                links.append(x)
        geo = (p.get('geo') or {}).get('place_id')
        text = (p.get('note_tweet') or p.get('note_post') or {}).get('text') or p.get('text') or ''
        created = p.get('created_at') or iso(x_time(p['id']))
        out.append(Candidate(
            platform='x', native_id=p['id'],
            url=p.get('url') or f'https://x.com/{handle or "i"}/status/{p["id"]}',
            text=text, created_at=created, adapter=adapter, query_id=query_id,
            author_handle=handle, author_name=u.get('name') or '',
            author_followers=(u.get('public_metrics') or {}).get('followers_count'),
            author_location=u.get('location') or '', author_description=u.get('description') or '',
            has_video=bool(real_vids) if mks else False,
            media_keys=[m['media_key'] for m in real_vids],
            duration_s=(int(real_vids[0]['duration_ms'] / 1000) if real_vids and real_vids[0].get('duration_ms') else None),
            poster=(real_vids[0].get('preview_image_url') or '') if real_vids else '',
            links=links, lang=p.get('lang') or '', sensitive=p.get('possibly_sensitive'),
            geo_country=(places.get(geo) or {}).get('country_code') or '',
            official=handle.lower() in OFFICIAL_X,
            extra={'metrics': p.get('public_metrics') or {}, 'referenced': p.get('referenced_tweets') or p.get('referenced_posts') or []},
        ))
    return out


def load_inbox(folder):
    out = []
    for f in sorted(Path(folder).glob('*.json')):
        doc = json.loads(f.read_text())
        out += parse_response(doc, query_id=doc.get('query_id', f.stem), adapter=doc.get('adapter', 'x-search'))
    return out
