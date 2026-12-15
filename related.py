#!/usr/bin/env python3
"""Rank other archive records against one record. Nothing is invented.

Order: real signals first (case thread, place, force, region, category,
shared keywords, closeness in time). Records with no signal fall back to
recency, after every scored record. Every id in the result is an input id.
"""
import datetime as dt
import re

# Keep these numbers in step with the ranker in app.js.
W_CASE = 100
W_PLACE = 48
W_FORCE = 28
W_REGION = 18
W_CATEGORY = 16
W_KEYWORD = 7
W_KEYWORD_CAP = 28
W_TIME = ((2, 24), (14, 14), (45, 6))

STOP = set('the a an of in and for to on at after with from by into over under is was were be been being this that those these their his her its as or if not no nor but than then so such only own same other about across have has had who whom whose which what when where while your you our out off are'.split())
TOKEN = re.compile(r"[a-z0-9']+")
GENERIC_PLACE = {'', 'uk-wide / unspecified', 'uk', 'united kingdom', 'england', 'uk-wide'}


def _date(value):
    text = str(value or '')[:10]
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def tokens(text):
    words = TOKEN.findall((text or '').lower())
    return {w for w in words if len(w) > 3 and w not in STOP}


def _summary(row):
    return (row.get('summary') or row.get('k') or '')[:90]


def _title(row):
    return row.get('title') or row.get('t') or ''


def _location(row):
    return (row.get('location') or row.get('l') or '').strip()


def _region(row):
    return (row.get('region') or row.get('r') or '').strip()


def _category(row):
    return row.get('category') or row.get('c') or ''


def _publisher(row):
    if row.get('publisher') or row.get('f'):
        return (row.get('publisher') or row.get('f') or '').strip().lower()
    sources = row.get('sources') or []
    if sources and isinstance(sources[0], dict):
        return (sources[0].get('publisher') or '').strip().lower()
    return ''


def _id(row):
    return row.get('id') or row.get('i') or ''


def _day(row):
    return str(row.get('date') or row.get('d') or '')[:10]


def explain(target, other, thread_of):
    """Return (score, reason). Reason names the strongest real signal."""
    tid, oid = _id(target), _id(other)
    if not oid or oid == tid:
        return 0, ''
    score = 0
    reason = ''

    def add(points, label):
        nonlocal score, reason
        if points <= 0:
            return
        score += points
        if not reason:
            reason = label

    same_thread = thread_of.get(tid) and thread_of.get(tid) == thread_of.get(oid)
    if same_thread:
        add(W_CASE, 'Same case')
    loc_a, loc_b = _location(target).lower(), _location(other).lower()
    if loc_a and loc_a == loc_b and loc_a not in GENERIC_PLACE:
        add(W_PLACE, 'Same place')
    pub_a, pub_b = _publisher(target), _publisher(other)
    if pub_a and pub_a == pub_b:
        add(W_FORCE, 'Same force')
    if _category(target) and _category(target) == _category(other):
        add(W_CATEGORY, 'Same category')
    reg_a, reg_b = _region(target).lower(), _region(other).lower()
    if reg_a and reg_a == reg_b and reg_a not in GENERIC_PLACE:
        add(W_REGION, 'Same region')
    shared = tokens(_title(target) + ' ' + _summary(target)) & tokens(_title(other) + ' ' + _summary(other))
    if shared:
        add(min(W_KEYWORD_CAP, W_KEYWORD * len(shared)), 'Similar words')
    da, db = _date(_day(target)), _date(_day(other))
    if da and db:
        gap = abs((da - db).days)
        for limit, points in W_TIME:
            if gap <= limit:
                add(points, 'Close in time')
                break
    if score and not reason:
        reason = 'Related'
    return score, reason


def rank(target, rows, thread_of=None):
    """Every other input row, scored rows first, then newest first."""
    thread_of = thread_of or {}
    tid = _id(target)
    scored, plain = [], []
    for row in rows:
        if _id(row) == tid:
            continue
        score, reason = explain(target, row, thread_of)
        day, iid = _day(row), _id(row)
        if not iid:
            continue
        if score > 0:
            scored.append((score, day, iid, reason, row))
        else:
            plain.append((day, iid, row))
    scored.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    plain.sort(key=lambda item: (item[0], item[1]), reverse=True)
    out = [{'id': iid, 'score': score, 'reason': reason} for score, _, iid, reason, _ in scored]
    out.extend({'id': iid, 'score': 0, 'reason': 'Recent'} for _, iid, _ in plain)
    return out
