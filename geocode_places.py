#!/usr/bin/env python3
"""Build-time town-centre lookup for SIGNAL WORLD.

Reads locations from data/incidents.json and writes data/place-coords.json.
Does not alter any incident record. Precision is capped at town centroid
from postcodes.io /places (OS Open Names). Duplicate names are split with
the gazetteer region; if that is not enough, the row falls back to a
region centroid tagged region-level.
"""
from __future__ import annotations

import json
import math
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
ARCHIVE = DATA / 'incidents.json'
GAZ = DATA / 'gazetteer.json'
GRID = DATA / 'uk-grid.json'
OUT = DATA / 'place-coords.json'
CACHE = DATA / 'place-lookup-cache.json'
UA = 'safer-than-ever-uk/1.0 (town centroid lookup; +https://dm1888-prog.github.io/safer-than-ever-uk/)'

REGION_FROM_PC = {
    'london': 'London',
    'south east': 'South East',
    'south west': 'South West',
    'eastern': 'East of England',
    'east of england': 'East of England',
    'east midlands': 'East Midlands',
    'west midlands': 'West Midlands',
    'yorkshire and the humber': 'Yorkshire and the Humber',
    'north west': 'North West',
    'north east': 'North East',
    'wales': 'Wales',
    'scotland': 'Scotland',
    'northern ireland': 'Northern Ireland',
}
NATION_FROM_COUNTRY = {
    'england': 'England',
    'wales': 'Wales',
    'scotland': 'Scotland',
    'northern ireland': 'Northern Ireland',
}
TYPE_RANK = {
    'City': 0,
    'Town': 1,
    'Suburban Area': 2,
    'Other Settlement': 3,
    'Village': 4,
    'Hamlet': 5,
}
# Geographic window that matches the stylised 62x84 LED grid closely enough
# to snap a town centroid onto a land cell. Not a survey coordinate.
LON0, LON1 = -8.65, 1.77
LAT0, LAT1 = 49.86, 60.86
COURT = re.compile(r'\([^)]*\)')
SPLIT = re.compile(r'[,/;]| \(| to | near ', re.I)


def load_json(path, default):
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    return default


def fetch_places(query, cache):
    key = query.strip().lower()
    if key in cache and cache[key].get('v') == 2:
        return cache[key]
    url = 'https://api.postcodes.io/places?limit=20&q=' + urllib.parse.quote(query)
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            payload = json.loads(res.read().decode('utf-8'))
        rows = payload.get('result') or []
    except Exception as exc:
        cache[key] = {'error': str(exc), 'result': []}
        time.sleep(0.2)
        return cache[key]
    slim = []
    for row in rows:
        slim.append({
            'name': row.get('name_1'),
            'name_2': row.get('name_2'),
            'local_type': row.get('local_type'),
            'county': row.get('county_unitary') or row.get('district_borough'),
            'region_raw': row.get('region'),
            'country': row.get('country'),
            'lat': row.get('latitude'),
            'lon': row.get('longitude'),
        })
    cache[key] = {'v': 2, 'result': slim}
    time.sleep(0.12)
    return cache[key]


def map_region(raw, country):
    if raw:
        hit = REGION_FROM_PC.get(str(raw).strip().lower())
        if hit:
            return hit
    nation = NATION_FROM_COUNTRY.get(str(country or '').strip().lower())
    if nation in ('Wales', 'Scotland', 'Northern Ireland'):
        return nation
    return None


def tokens_for(location, gazetteer):
    text = COURT.sub(' ', location or '')
    found = []
    low = text.lower()
    for name in sorted(gazetteer, key=len, reverse=True):
        if re.search(r'\b' + re.escape(name.lower()) + r'\b', low):
            found.append(name)
    parts = [p.strip(' -') for p in SPLIT.split(text) if p and p.strip(' -')]
    ordered = []
    for item in found + parts + [text.strip()]:
        if item and item not in ordered:
            ordered.append(item)
    return ordered


def pick_place(results, want_region, want_nation, query):
    scored = []
    q = query.strip().lower()
    for row in results:
        if row.get('lat') is None or row.get('lon') is None:
            continue
        name = (row.get('name') or '').strip()
        alt = (row.get('name_2') or '').strip()
        region = map_region(row.get('region_raw'), row.get('country'))
        nation = NATION_FROM_COUNTRY.get(str(row.get('country') or '').strip().lower())
        exact = name.lower() == q or alt.lower() == q
        name_hit = exact or q in name.lower() or name.lower() in q or (alt and (q in alt.lower() or alt.lower() in q))
        region_ok = (not want_region) or (region == want_region)
        nation_ok = (not want_nation) or (nation == want_nation)
        if want_region and region and region != want_region:
            continue
        if want_nation and nation and nation != want_nation:
            continue
        rank = TYPE_RANK.get(row.get('local_type') or '', 9)
        scored.append((0 if exact else 1, 0 if name_hit else 1, 0 if region_ok and nation_ok else 1, rank, row, region, nation))
    if not scored:
        return None
    scored.sort(key=lambda x: (x[0], x[1], x[2], x[3], x[4].get('name') or ''))
    best = scored[0]
    # Two exact-name towns of the same rank in the wanted region stay ambiguous.
    rivals = [s for s in scored if s[0] == best[0] and s[1] == best[1] and s[2] == best[2] and s[3] == best[3]]
    names = {(s[4].get('name'), round(s[4]['lat'], 3), round(s[4]['lon'], 3)) for s in rivals}
    if len(names) > 1 and best[0] == 0:
        coords = {(round(s[4]['lat'], 2), round(s[4]['lon'], 2)) for s in rivals}
        if len(coords) > 1:
            cities = [s for s in rivals if (s[4].get('local_type') or '') == 'City']
            city_coords = {(round(s[4]['lat'], 2), round(s[4]['lon'], 2)) for s in cities}
            if len(city_coords) == 1:
                best = cities[0]
            else:
                return None
    if best[0] != 0:
        # OS Open Names stores Newport as Casnewydd. Accept one City/Town in-region.
        towns = [s for s in scored if (s[4].get('local_type') or '') in ('City', 'Town')]
        coords = {(round(s[4]['lat'], 2), round(s[4]['lon'], 2)) for s in (towns or scored)}
        if len(coords) != 1:
            return None
        best = (towns or scored)[0]
    row, region, nation = best[4], best[5], best[6]
    return {
        'name': row.get('name'),
        'local_type': row.get('local_type'),
        'lat': round(float(row['lat']), 5),
        'lon': round(float(row['lon']), 5),
        'region': region or want_region,
        'nation': nation or want_nation,
        'precision': 'town',
        'query': query,
    }


def grid_index(grid):
    cols, rows, blob = grid['cols'], grid['rows'], grid['cells']
    codes = {v: k for k, v in grid['codes'].items()}
    land = []
    for r in range(rows):
        for c in range(cols):
            ch = blob[r * cols + c]
            if ch != '.' and ch in codes:
                land.append((c, r, codes[ch]))
    return cols, rows, land


def snap(lat, lon, land, region=None):
    x = (lon - LON0) / (LON1 - LON0)
    y = (LAT1 - lat) / (LAT1 - LAT0)
    cols, rows = 62, 84
    tc, tr = x * (cols - 1), y * (rows - 1)
    pool = [cell for cell in land if region and cell[2] == region] or land
    best = min(pool, key=lambda cell: (cell[0] - tc) ** 2 + (cell[1] - tr) ** 2)
    return [best[0], best[1]]


def region_centroids(places, land):
    buckets = {}
    for rec in places.values():
        if rec.get('precision') != 'town':
            continue
        buckets.setdefault(rec['region'], []).append(rec)
    out = {}
    for region, rows in buckets.items():
        lat = sum(r['lat'] for r in rows) / len(rows)
        lon = sum(r['lon'] for r in rows) / len(rows)
        out[region] = {
            'lat': round(lat, 5),
            'lon': round(lon, 5),
            'precision': 'region-level',
            'grid': snap(lat, lon, land, region),
            'from_towns': len(rows),
        }
    # postcodes.io /places returned no Northern Ireland rows from this environment.
    # Fall back to the mean of NI land cells on the existing uk-grid, tagged region-level.
    if 'Northern Ireland' not in out:
        ni = [cell for cell in land if cell[2] == 'Northern Ireland']
        if ni:
            c = sum(cell[0] for cell in ni) / len(ni)
            r = sum(cell[1] for cell in ni) / len(ni)
            lon = LON0 + (c / 61.0) * (LON1 - LON0)
            lat = LAT1 - (r / 83.0) * (LAT1 - LAT0)
            out['Northern Ireland'] = {
                'lat': round(lat, 5),
                'lon': round(lon, 5),
                'precision': 'region-level',
                'grid': snap(lat, lon, land, 'Northern Ireland'),
                'from_towns': 0,
                'note': 'uk-grid NI land-cell mean; postcodes.io /places returned no NI rows',
            }
    # UK-wide: mean of region centroids that exist.
    if out:
        lat = sum(v['lat'] for v in out.values()) / len(out)
        lon = sum(v['lon'] for v in out.values()) / len(out)
        out['UK-wide / unspecified'] = {
            'lat': round(lat, 5),
            'lon': round(lon, 5),
            'precision': 'region-level',
            'grid': snap(lat, lon, land, None),
            'from_towns': sum(v['from_towns'] for v in out.values()),
        }
    return out


def main():
    archive_bytes = ARCHIVE.read_bytes()
    doc = json.loads(archive_bytes)
    gazetteer = load_json(GAZ, {})
    grid = load_json(GRID, {})
    cache = load_json(CACHE, {})
    _, _, land = grid_index(grid)

    locations = {}
    for rec in doc['incidents']:
        loc = rec.get('location') or ''
        locations.setdefault(loc, {'region': rec.get('region'), 'nation': rec.get('nation'), 'n': 0})
        locations[loc]['n'] += 1

    places = {}
    lookups = 0
    for loc, meta in sorted(locations.items()):
        want_region = meta['region']
        want_nation = meta['nation']
        chosen = None
        if loc:
            for query in tokens_for(loc, gazetteer):
                gaz = gazetteer.get(query)
                region = (gaz[0] if gaz else want_region)
                nation = (gaz[1] if gaz else want_nation)
                # Prefer the record's own region when the gazetteer name is a duplicate-prone token.
                if want_region:
                    region = want_region
                if want_nation:
                    nation = want_nation
                payload = fetch_places(query, cache)
                lookups += 1
                chosen = pick_place(payload.get('result') or [], region, nation, query)
                if chosen:
                    break
        if chosen:
            chosen['grid'] = snap(chosen['lat'], chosen['lon'], land, chosen.get('region') or want_region)
            chosen['location'] = loc
            places[loc] = chosen
        else:
            places[loc] = {
                'location': loc,
                'name': loc or (want_region or 'UK'),
                'region': want_region,
                'nation': want_nation,
                'precision': 'region-level',
                'query': None,
            }

    regions = region_centroids({k: v for k, v in places.items() if v.get('precision') == 'town'}, land)
    for loc, rec in places.items():
        if rec.get('precision') == 'town':
            continue
        fallback = regions.get(rec.get('region') or '') or regions.get('UK-wide / unspecified')
        if fallback:
            rec['lat'] = fallback['lat']
            rec['lon'] = fallback['lon']
            rec['grid'] = fallback['grid']
        rec['precision'] = 'region-level'

    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    out = {
        'generated_from': 'data/incidents.json locations',
        'source': 'postcodes.io /places (OS Open Names)',
        'precision_cap': 'town centroid',
        'note': 'Town centres only. No street or incident pin. Duplicate names use the record region; unresolved names use a region centroid tagged region-level.',
        'records_unchanged': True,
        'place_count': len(places),
        'town_count': sum(1 for v in places.values() if v.get('precision') == 'town'),
        'region_level_count': sum(1 for v in places.values() if v.get('precision') == 'region-level'),
        'places': places,
        'regions': regions,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    if ARCHIVE.read_bytes() != archive_bytes:
        raise SystemExit('refusing: incidents.json changed during geocode')
    print(f"places {out['place_count']} town {out['town_count']} region-level {out['region_level_count']} lookups {lookups}")


if __name__ == '__main__':
    main()
