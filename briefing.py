#!/usr/bin/env python3
"""Build-time Orbital Briefing (P101) days. Does not rewrite incidents.json."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import copytext

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
CAT = {
    'attempted_abduction': 'Attempted abduction', 'murder_homicide': 'Murder / homicide',
    'knife_crime': 'Knife crime', 'firearms_drugs': 'Firearms & drugs', 'sexual_offences': 'Sexual offences',
    'domestic_abuse': 'Domestic abuse', 'robbery': 'Robbery', 'public_disorder': 'Public disorder',
    'violent_assault': 'Violent assault', 'theft': 'Theft', 'road_safety': 'Road safety', 'other_serious': 'Other serious',
}
TIER = {'tier1_official': 'Tier 1 Official', 'tier2_newsroom': 'Tier 2 Press', 'tier3_video_evidence': 'Tier 3 Video'}
OUTCOME = {'Convicted', 'Sentenced'}


def _tier_label(inc):
    if inc.get('videos_only'):
        return 'Tier 3 social video'
    return TIER.get(inc.get('verification_tier'), '')


def _place(inc, coords):
    loc = inc.get('location') or ''
    hit = (coords.get('places') or {}).get(loc) if loc else None
    if hit and hit.get('grid'):
        return hit
    return (coords.get('regions') or {}).get(inc.get('region') or '') or {}


def _stop(inc, coords):
    hit = _place(inc, coords)
    src = (inc.get('sources') or [{}])[0]
    when = inc.get('posted_at') or inc.get('date') or ''
    precision = 'town centre' if hit.get('precision') == 'town' else 'region-level'
    return {
        'id': inc['id'],
        'town': hit.get('name') or inc.get('location') or inc.get('region') or 'UK',
        'place': inc.get('location') or inc.get('region') or 'UK',
        'region': inc.get('region') or '',
        'cat': CAT.get(inc.get('category'), inc.get('category') or ''),
        'stage': inc.get('stage') or '',
        'tag': inc.get('stage_tag') or '',
        'tier': _tier_label(inc),
        'precision': precision,
        'grid': hit.get('grid') or [31, 42],
        'when': when,
        'day': inc.get('date') or '',
        'line': copytext.safe_headline(inc),
        'href': 'stories/' + inc['id'] + '.html',
        'source': src.get('publisher') or 'source',
        'url': src.get('url') or '',
        'outcome': (inc.get('stage') in OUTCOME) or (inc.get('stage_tag') == 'Convicted'),
    }


def _order(stops):
    if len(stops) < 2:
        return stops
    left = stops[:]
    left.sort(key=lambda s: (s['grid'][1], s['grid'][0]))
    route = [left.pop(0)]
    while left:
        cx, cy = route[-1]['grid']
        left.sort(key=lambda s: (s['grid'][0] - cx) ** 2 + (s['grid'][1] - cy) ** 2)
        route.append(left.pop(0))
    return route


def _stat(stats):
    pr = ((stats.get('ons_crime') or {}).get('police_recorded_crime') or {})
    homicide = pr.get('homicide')
    period = (stats.get('ons_crime') or {}).get('period') or 'year ending June 2026'
    url = (stats.get('ons_crime') or {}).get('source_url') or 'stats.html'
    if homicide is None:
        return {
            'line': 'This flight counts archive rows for one day. Archive volume, not crime rate.',
            'source': 'Safer Than Ever archive',
            'url': 'methodology.html',
        }
    return {
        'line': f'ONS police-recorded homicide, England and Wales, {period}: {homicide:,}. Official figure, not this archive.',
        'source': 'Office for National Statistics',
        'url': url,
    }


def pick_default_day(incidents, today=None):
    today = today or date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    days = {}
    for inc in incidents:
        days.setdefault(inc.get('date') or '', []).append(inc)
    if yesterday in days:
        return yesterday, False
    latest = incidents[0]['date'] if incidents else yesterday
    return latest, True


def build_day(day, incidents, coords, stats):
    rows = [i for i in incidents if i.get('date') == day]
    stops = _order([_stop(i, coords) for i in rows])
    outcomes = [s for s in stops if s['outcome']]
    sentences = sum(1 for i in rows if i.get('stage') == 'Sentenced')
    scotland = sum(1 for i in rows if i.get('region') == 'Scotland')
    towns = []
    seen = set()
    for stop in stops:
        key = (stop['town'], tuple(stop['grid']))
        if key in seen:
            continue
        seen.add(key)
        towns.append(stop)
    flight = towns[:12]
    quiet = len(rows) <= 2
    return {
        'day': day,
        'records': len(rows),
        'sentences': sentences,
        'outcomes': len(outcomes),
        'scotland': scotland,
        'quiet': quiet,
        'stops': stops,
        'flight': [{'town': s['town'], 'grid': s['grid'], 'precision': s['precision'], 'region': s['region']} for s in flight],
        'river': [{'id': s['id'], 'line': s['line'], 'town': s['town'], 'stage': s['stage'], 'href': s['href'], 'url': s['url'], 'source': s['source']} for s in outcomes[:8]],
        'stat': _stat(stats),
        'share': f"TRANSMISSION {day[8:10]}·{day[5:7]}·{day[2:4]} · {len(rows)} RECORDS · {sentences} SENTENCES",
    }


def write_briefing(incidents, stats, log=print, today=None):
    coords = json.loads((DATA / 'place-coords.json').read_text(encoding='utf-8')) if (DATA / 'place-coords.json').exists() else {}
    default_day, fallback = pick_default_day(incidents, today=today)
    wanted = []
    if incidents:
        latest = date.fromisoformat(incidents[0]['date'])
        for n in range(0, 120):
            wanted.append((latest - timedelta(days=n)).isoformat())
    days = {}
    by_day = {}
    for inc in incidents:
        by_day.setdefault(inc.get('date') or '', []).append(inc)
    for day in wanted:
        if day in by_day or day == default_day:
            days[day] = build_day(day, incidents, coords, stats)
    payload = {
        'default_day': default_day,
        'fallback': fallback,
        'note': 'Archive volume, not crime rate. Times are day-level unless posted_at exists. Town placement is capped at town centroid; otherwise region-level.',
        'days': days,
    }
    (DATA / 'briefing.json').write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (DATA / 'briefing.js').write_text('window.STEUK_BRIEF=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';', encoding='utf-8')
    log(f'briefing: default {default_day} fallback {fallback} days {len(days)}')
    return payload
