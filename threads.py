#!/usr/bin/env python3
"""Conservative case threads. Records stay separate; this only groups ids.

A thread is a list of existing story ids. Nothing is merged, rewritten or invented.
Edges come from links already stored on the records, a shared police reference,
or the same person's name in both headlines when the offence, place and any
counted quantity also agree.
"""
import dedupe

MAX_NAME_GROUP = 4
MAX_GAP_DAYS = 900


def _find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def _union(parent, a, b):
    if a not in parent or b not in parent or a == b:
        return
    ra, rb = _find(parent, a), _find(parent, b)
    if ra != rb:
        parent[rb] = ra


def build_threads(incidents):
    by = {i['id']: i for i in incidents if i.get('id')}
    parent = {i: i for i in by}
    for i in by.values():
        for key in ('linked_story_ids', 'later_update_ids'):
            for other in i.get(key) or []:
                _union(parent, i['id'], other)
        if i.get('original_fresh_id'):
            _union(parent, i['id'], i['original_fresh_id'])
    ref_owner = {}
    for i in by.values():
        blob = f"{i.get('title') or ''} {i.get('summary') or ''}"
        for ref in dedupe.REF_RX.findall(blob):
            ref = ref.upper()
            if ref in ref_owner:
                _union(parent, i['id'], ref_owner[ref])
            else:
                ref_owner[ref] = i['id']
    corpus = dedupe.Corpus(list(by.values()))
    buckets = {}
    titled = {}
    for i in by.values():
        if i.get('videos_only'):
            titled[i['id']] = set()
            continue
        fake = {'title': i.get('title') or '', 'summary': '', 'sources': []}
        strong, weak, _ = corpus.names(fake)
        names = strong | weak
        titled[i['id']] = names
        for name in names:
            buckets.setdefault(name, []).append(i['id'])
    for name, ids in buckets.items():
        if not (2 <= len(ids) <= MAX_NAME_GROUP):
            continue
        for n, a in enumerate(ids):
            for b in ids[n + 1:]:
                ia, ib = by[a], by[b]
                if ia.get('category') != ib.get('category'):
                    continue
                if dedupe.days(ia['date'], ib['date']) > MAX_GAP_DAYS:
                    continue
                if name not in titled.get(a, ()) or name not in titled.get(b, ()):
                    continue
                pa, pb = dedupe.place_key(ia), dedupe.place_key(ib)
                if pa and pb and pa != pb and pa not in dedupe.GENERIC_PLACES and pb not in dedupe.GENERIC_PLACES:
                    continue
                if dedupe.qty_conflict(ia, ib):
                    continue
                _union(parent, a, b)
    groups = {}
    for iid in by:
        groups.setdefault(_find(parent, iid), []).append(iid)
    threads = []
    for ids in groups.values():
        if len(ids) < 2:
            continue
        ids = sorted(ids, key=lambda i: (by[i]['date'], i))
        threads.append({
            'id': 'case-' + ids[0],
            'title': by[ids[0]].get('title') or ids[0],
            'story_ids': ids,
        })
    threads.sort(key=lambda t: by[t['story_ids'][-1]]['date'], reverse=True)
    return threads


def thread_index(threads):
    """story id -> thread id."""
    out = {}
    for t in threads:
        for iid in t['story_ids']:
            out[iid] = t['id']
    return out
