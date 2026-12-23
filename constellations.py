#!/usr/bin/env python3
"""Case Constellations from real threads. Does not rewrite incidents.json.

Each star is an existing record. Star count, dates, places and stages are real.
Star positions are a decorative layout seeded from the case id.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
STAGES = ['Reported', 'Arrested', 'Charged', 'Convicted', 'Sentenced']
STAGE_RANK = {name: i for i, name in enumerate(STAGES)}
NOTE = (
    'The sky is sparse because only linked case threads become constellations. '
    'More appear as follow-ups are verified. Star count, dates, places and stages '
    'are real records. Star positions are a decorative layout seeded from the case id. '
    'A sentence is a court outcome, not a trophy. Archive stages are skewed toward '
    'sentencing because many rows come from the Judiciary of Scotland feed.'
)


def e(value):
    return html.escape(str(value if value is not None else ''), quote=True)


def _seed(text):
    h = 2166136261
    for ch in text:
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def _rng(state):
    state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
    return state, state / 4294967296


def latest_stage(stars):
    best = 'Reported'
    for star in stars:
        stage = star.get('stage') or 'Reported'
        if STAGE_RANK.get(stage, 0) >= STAGE_RANK.get(best, 0):
            best = stage
    return best


def layout_for(case_id, n, slot=0, width=1000, height=520):
    """Decorative star positions. Count n is the real record count."""
    state = _seed(case_id)
    cols = 4
    idx = slot
    col, row = idx % cols, idx // cols
    state, jx = _rng(state)
    state, jy = _rng(state)
    cx = 90 + col * 230 + jx * 70
    cy = 70 + row * 120 + jy * 36
    stars = []
    for i in range(n):
        state, a = _rng(state)
        state, r = _rng(state)
        ang = (i / max(1, n)) * 6.28318 + a * 0.7
        rad = 18 + r * 28 + i * 7
        x = max(24, min(width - 24, cx + rad * __import__('math').cos(ang)))
        y = max(24, min(height - 24, cy + rad * __import__('math').sin(ang) * 0.72))
        stars.append((round(x, 1), round(y, 1)))
    return stars


def build_constellations(incidents, threads):
    by = {i['id']: i for i in incidents if i.get('id')}
    out = []
    for slot, thread in enumerate(threads):
        stars = []
        for sid in thread.get('story_ids') or []:
            rec = by.get(sid)
            if not rec:
                continue
            stars.append({
                'id': sid,
                'date': rec.get('date') or '',
                'stage': rec.get('stage') or 'Reported',
                'place': rec.get('location') or rec.get('region') or '',
                'region': rec.get('region') or '',
                'title': rec.get('title') or sid,
                'href': 'stories/' + sid + '.html',
            })
        if len(stars) < 2:
            continue
        pts = layout_for(thread['id'], len(stars), slot)
        for star, (x, y) in zip(stars, pts):
            star['x'] = x
            star['y'] = y
            # 3D sky: decorative dome above the voxel UK
            star['sx'] = round((x / 1000) * 70 - 35, 2)
            star['sy'] = round(16 + (1 - y / 520) * 18, 2)
            star['sz'] = round((y / 520) * 40 - 28, 2)
        stage = latest_stage(stars)
        out.append({
            'id': thread['id'],
            'title': thread.get('title') or thread['id'],
            'stage': stage,
            'n': len(stars),
            'stars': stars,
            'share': f"{len(stars)} RECORDS · {stage.upper()} · {stars[0]['date']}–{stars[-1]['date']}",
        })
    return {
        'note': NOTE,
        'stages': STAGES,
        'threads': len(out),
        'stars': sum(c['n'] for c in out),
        'constellations': out,
    }


def write_constellations(incidents, threads):
    payload = build_constellations(incidents, threads)
    (DATA / 'constellations.json').write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (DATA / 'constellations.js').write_text(
        'window.STEUK_CONST=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';',
        encoding='utf-8',
    )
    return payload


def svg_chart(payload):
    """Inline 2D star chart. First frame and reduced-motion / no-WebGL fallback."""
    parts = [
        '<svg class="sky-chart" id="sky-chart" viewBox="0 0 1000 520" role="img" '
        'aria-labelledby="sky-chart-title sky-chart-desc">',
        '<title id="sky-chart-title">Case constellations</title>',
        '<desc id="sky-chart-desc">Each star is a real record. Positions are decorative.</desc>',
        '<rect class="sky-void" x="0" y="0" width="1000" height="520"></rect>',
    ]
    for i in range(40):
        state = _seed('dust-%d' % i)
        state, x = _rng(state)
        state, y = _rng(state)
        parts.append(f'<circle class="sky-dust" cx="{20 + x * 960:.1f}" cy="{16 + y * 488:.1f}" r="1.1"></circle>')
    for cons in payload.get('constellations') or []:
        stars = cons['stars']
        pts = ' '.join(f"{s['x']},{s['y']}" for s in stars)
        parts.append(
            f'<g class="sky-case" data-case="{e(cons["id"])}" data-stage="{e(cons["stage"])}">'
            f'<polyline class="sky-line" points="{pts}" fill="none"></polyline>'
        )
        for star in stars:
            parts.append(
                f'<a href="{e(star["href"])}" class="sky-star" data-stage="{e(star["stage"])}" '
                f'data-id="{e(star["id"])}">'
                f'<circle cx="{star["x"]}" cy="{star["y"]}" r="7"></circle>'
                f'<title>{e(star["date"])} · {e(star["stage"])} · {e(star["place"])}</title>'
                f'</a>'
            )
        label = stars[0]
        parts.append(
            f'<text class="sky-label" x="{label["x"]}" y="{max(16, label["y"] - 14)}">{e(cons["n"])}★</text>'
        )
        parts.append('</g>')
    parts.append('</svg>')
    return ''.join(parts)


def legend_html():
    keys = ''.join(
        f'<li><i class="st-{e(stage.lower())}" aria-hidden="true"></i> {e(stage)}</li>'
        for stage in STAGES
    )
    return (
        '<ul class="sky-legend" aria-label="Stage legend">' + keys + '</ul>'
        '<p class="fine">Reported, Arrested, Charged, Convicted, Sentenced. '
        'Colour marks the recorded stage. It is not a danger score and not a trophy.</p>'
    )
