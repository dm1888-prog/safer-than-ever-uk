#!/usr/bin/env python3
"""Compact search rows. Every row is an existing incident. No extra facts."""
import re

TOKEN = re.compile(r"[a-z0-9']+")


def force_of(incident):
    sources = incident.get('sources') or []
    if sources and isinstance(sources[0], dict):
        return (sources[0].get('publisher') or '').strip()
    return ''


def build_rows(incidents):
    rows = []
    for inc in incidents:
        iid = inc.get('id')
        if not iid:
            continue
        rows.append({
            'i': iid,
            'd': inc.get('date') or '',
            't': inc.get('title') or '',
            'l': inc.get('location') or '',
            'r': inc.get('region') or '',
            'f': force_of(inc),
            'c': inc.get('category') or '',
            'n': inc.get('nation') or '',
            'u': (inc.get('country') or 'GB').strip().upper() or 'GB',
        })
    return rows


def _hay(row):
    return ' '.join((row.get(k) or '') for k in ('t', 'l', 'r', 'f', 'c', 'n', 'd', 'i')).lower()


def search(rows, query, limit=12):
    """Match every whitespace-separated term. Place, force and keywords share one haystack."""
    terms = [t for t in TOKEN.findall((query or '').lower()) if t]
    if not terms:
        return []
    hits = []
    for row in rows:
        hay = _hay(row)
        if all(term in hay for term in terms):
            hits.append(row)
            if len(hits) >= limit:
                break
    return hits
