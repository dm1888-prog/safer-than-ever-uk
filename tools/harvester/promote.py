#!/usr/bin/env python3
"""Promote judge-approved harvester candidates into data/incidents.json.

  python3 tools/harvester/promote.py sheet   tools/harvester/staging/candidates.json [--json]      # read-only worksheet for the judge
  python3 tools/harvester/promote.py promote tools/harvester/staging/candidates.json --ids ID1,ID2   # DRY RUN (default)
  python3 tools/harvester/promote.py promote tools/harvester/staging/candidates.json --allow-file approved.txt --apply

Guarantees (each one is tested in tests/harvester_tests/test_promote.py):
  * only ids on the explicit allowlist are added; there is no "all" option and an unknown id aborts the run;
  * the archive is edited by a text splice: every existing record keeps its exact bytes (only the top-level "count" number changes);
  * the result must equal what build.py would write (json.dumps(doc, ensure_ascii=False, indent=1)), or nothing is written;
  * nothing is written when any chosen record fails a check (all-or-nothing), and the default is a dry run;
  * harvester-only blocks ("harvest", "judge") are stripped; no other file is touched, no site output is generated.
Run build.py afterwards (that is the routine's job, not this script's).
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOL))
from harvester import paths, signals  # noqa: E402
from harvester.ids import canonical  # noqa: E402

REQUIRED = ('id', 'date', 'date_basis', 'reported_date', 'location', 'region', 'nation', 'category', 'tags', 'title', 'summary', 'stage',
            'sentence', 'verification_tier', 'collected_by', 'sources', 'videos', 'stage_tag', 'has_embed', 'posted_at')
STRIP = ('harvest', 'judge')
TIERS = ('tier1_official', 'tier2_newsroom', 'tier3_video_evidence')
ID_RX = re.compile(r'^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*$')
MARKER = '\n "incidents": [\n'
COUNT_RX = re.compile(r'\n "count": (\d+)\n}\Z')
VIGILANTE = signals.VIGILANTE
ACTIVE_CASE = re.compile(r"\b(arrested|charged|remanded|on trial|trial|appear(s|ed)? in court|denies|pleaded not guilty|suspect|alleged\w*|accused)\b", re.I)
RUMOUR = re.compile(r"\b(rumou?rs?|reportedly|allegedly claims?|unconfirmed|speculat\w+|apparently|people are saying|i heard|not verified)\b", re.I)


def _providers():
    sys.path.insert(0, str(paths.REPO))
    import providers
    return providers


def load_archive(path=None):
    p = Path(path or paths.ARCHIVE)
    text = p.read_text(encoding='utf-8')
    return text, json.loads(text)


def archive_ids(doc):
    """ids, post ids and canonical (platform, native id) of every URL already in the archive."""
    ids, posts, keys = set(), set(), set()
    for r in doc['incidents']:
        ids.add(r.get('id'))
        if r.get('x_post_id'):
            posts.add(str(r['x_post_id']))
        urls = [s.get('url') for s in r.get('sources') or []] + [v.get('url') for v in r.get('videos') or []] + \
               [v.get('embed_url') for v in r.get('videos') or []] + [r.get('image_source')]
        for u in urls:
            k = canonical(u or '')
            if k[0]:
                keys.add(k)
    return ids, posts, keys


def record_keys(rec):
    out = set()
    urls = [s.get('url') for s in rec.get('sources') or []] + [v.get('url') for v in rec.get('videos') or []] + \
           [v.get('embed_url') for v in rec.get('videos') or []]
    for u in urls:
        k = canonical(u or '')
        if k[0]:
            out.add(k)
    if rec.get('x_post_id'):
        out.add(('x', str(rec['x_post_id'])))
    return out


def flags(rec):
    """Automatic warnings for the judge worksheet (the judge still decides; hard blocks are in problems())."""
    t = ' '.join([rec.get('title') or '', rec.get('summary') or ''])
    out = []
    if signals.SEXUAL.search(t):
        out.append('sexual-offence wording: drop (no victims, no sexual-offence clips)')
    if signals.MINOR_AGE.search(t) or signals.CHILD.search(t):
        out.append('child wording: drop unless a road-safety clip with nobody identifiable')
    if VIGILANTE.search(t):
        out.append('vigilantism wording: drop')
    if ACTIVE_CASE.search(t) and rec.get('stage_tag') not in ('Convicted', 'Sentenced'):
        out.append('active case: neutral facts only (contempt caution)')
    if RUMOUR.search(t):
        out.append('rumour/speculation wording')
    if 'not stated' in (rec.get('location') or '').lower():
        out.append('location not stated: needs a confirmed place or drop')
    return out


def problems(rec, archive, today, max_age_days=14):
    """Hard checks. Returns a list of strings; empty means the record may be added."""
    ids, posts, keys = archive
    p = []
    for k in REQUIRED:
        if k not in rec:
            p.append(f'missing field {k}')
    if p:
        return p
    rid = rec['id']
    if not ID_RX.match(rid) or not rid.startswith(rec['date']):
        p.append('id must be YYYY-MM-DD-slug and start with the record date')
    if rid in ids:
        p.append('id already in archive')
    try:
        d = dt.date.fromisoformat(rec['date'])
        if d > today + dt.timedelta(days=1):
            p.append('date is in the future')
        if (today - d).days > max_age_days:
            p.append(f'date is more than {max_age_days} days old (recycled/stale)')
    except ValueError:
        p.append('date is not ISO')
    for k in ('reported_date',):
        try:
            dt.date.fromisoformat(rec[k])
        except ValueError:
            p.append(f'{k} is not ISO')
    loc = rec['location'] or ''
    if not loc.strip() or 'not stated' in loc.lower():
        p.append('no real UK location (location not stated)')
    if rec['verification_tier'] not in TIERS:
        p.append('unknown verification_tier')
    social = rec['verification_tier'] == 'tier3_video_evidence'
    if social and rec.get('videos_only') is not True:
        p.append('tier 3 social video must have videos_only true (shown as "%s")' % paths.TIER3_LABEL)
    if not social and rec.get('videos_only'):
        p.append('videos_only is only for Tier 3 social video; do not relabel an official/newsroom film as social')
    if not rec['sources'] or any(not str(s.get('url', '')).startswith('https://') for s in rec['sources']):
        p.append('needs at least one https source url')
    vids = rec['videos']
    if not vids:
        p.append('no video')
    pv = _providers()
    for v in vids:
        if not isinstance(v, dict):
            p.append('video is not an object'); continue
        if not v.get('embeddable'):
            p.append('video is not marked embeddable (embed check not passed)')
        if not str(v.get('url', '')).startswith('https://'):
            p.append('video url is not https')
        if (v.get('embed_type') == 'file' or v.get('provider') == 'file' or re.search(r'\.(mp4|webm|mov)(\?|$)', v.get('url') or '', re.I)) and social:
            p.append('social clips are embed-only: a direct video file is a re-host')
        if v.get('poster') or v.get('file'):
            p.append('harvester records never carry a local poster/file')
        prov = pv.detect(v)
        if not prov:
            p.append('site has no embed provider for this video')
        elif not pv.embed_src(v):
            p.append('site cannot build an embed src for this video')
        p += ['provider layer: ' + x for x in pv.validate_video(v, lambda _p: False)]
    if rec.get('has_embed') is not True:
        p.append('has_embed must be true')
    mine = record_keys(rec)
    dup = sorted(mine & keys) + [('x', x) for x in [str(rec.get('x_post_id'))] if x in posts and ('x', x) not in mine & keys]
    if dup:
        p.append(f'already in archive: {dup[0][0]}:{dup[0][1]}')
    for rule in ('sexual', 'child', 'vigil'):
        t = ' '.join([rec.get('title') or '', rec.get('summary') or ''])
        if rule == 'sexual' and signals.SEXUAL.search(t):
            p.append('blocked: sexual-offence content')
        if rule == 'child' and signals.MINOR_AGE.search(t):
            p.append('blocked: child wording')
        if rule == 'vigil' and VIGILANTE.search(t):
            p.append('blocked: vigilantism wording')
    j = rec.get('judge')
    if isinstance(j, dict) and j.get('verdict') not in (None, 'approve'):
        p.append(f"judge verdict is {j.get('verdict')!r}, not approve")
    return p


def render(rec):
    """One record exactly as build.py writes it (indent=1) at array depth."""
    body = json.dumps(rec, ensure_ascii=False, indent=1)
    return '\n'.join('  ' + ln for ln in body.split('\n'))


def sort_key(r):
    return (r['date'], r.get('reported_date') or '', r.get('posted_at') or '')


def splice(text, doc, new_records):
    """Return the new archive text: new records first (newest first), existing bytes untouched, count updated."""
    assert text.count(MARKER) == 1, 'unexpected archive layout (marker)'
    m = COUNT_RX.search(text)
    assert m and int(m.group(1)) == len(doc['incidents']) == doc['count'], 'archive count does not match its records'
    ordered = sorted(new_records, key=sort_key, reverse=True)
    block = ',\n'.join(render(r) for r in ordered) + ',\n'
    head, rest = text.split(MARKER)
    out = head + MARKER + block + rest
    out = COUNT_RX.sub('\n "count": %d\n}' % (doc['count'] + len(ordered)), out)
    return out, ordered, block


def verify(old_text, old_doc, new_text, ordered):
    """Raise unless: parses, old records equal and in order, new text == build.py's own formatting, old bytes intact."""
    new_doc = json.loads(new_text)
    n = len(ordered)
    assert new_doc['incidents'][n:] == old_doc['incidents'], 'existing records changed'
    assert new_doc['incidents'][:n] == ordered, 'new records changed'
    assert new_doc['count'] == len(new_doc['incidents']) == old_doc['count'] + n, 'count wrong'
    assert json.dumps(new_doc, ensure_ascii=False, indent=1) == new_text, 'formatting differs from what build.py writes'
    # byte-identity of every existing record: the old text, minus its count line, is a contiguous part of the new text
    o_head, o_rest = old_text.split(MARKER)
    assert new_text.startswith(o_head + MARKER) and COUNT_RX.sub('', o_rest) in COUNT_RX.sub('', new_text), 'old bytes moved'
    return True


def read_allow(ids_arg, allow_file):
    ids = []
    if ids_arg:
        ids += [x.strip() for x in ids_arg.split(',') if x.strip()]
    if allow_file:
        raw = Path(allow_file).read_text(encoding='utf-8').strip()
        if raw.startswith('['):
            ids += [str(x) for x in json.loads(raw)]
        else:
            ids += [ln.split('#')[0].strip() for ln in raw.splitlines() if ln.split('#')[0].strip()]
    if len(set(ids)) != len(ids):
        raise SystemExit('allowlist has duplicate ids')
    if not ids:
        raise SystemExit('empty allowlist: nothing to promote (there is no "all" option)')
    return ids


def cmd_sheet(a):
    doc = json.loads(Path(a.staging).read_text(encoding='utf-8'))
    _, adoc = load_archive(a.archive)
    arch = archive_ids(adoc)
    now = dt.datetime.now(dt.timezone.utc)
    rows = []
    for r in doc['incidents']:
        v = (r.get('videos') or [{}])[0]
        posted = r.get('posted_at')
        try:
            age = round((now - dt.datetime.fromisoformat(posted.replace('Z', '+00:00'))).total_seconds() / 3600, 1)
        except Exception:
            age = None
        h = r.get('harvest') or {}
        rows.append({'id': r['id'], 'tier': r.get('verification_tier'), 'platform': v.get('provider') or v.get('platform'),
                     'post_url': (r.get('sources') or [{}])[0].get('url'), 'embed_url': v.get('embed_url'),
                     'embed_check': v.get('embed_check'), 'posted_at': posted, 'age_h': age, 'location': r.get('location'),
                     'region': r.get('region'), 'category': r.get('category'), 'stage': r.get('stage'), 'title': r.get('title'),
                     'summary': r.get('summary'), 'confidence': h.get('confidence'), 'reasons': (h.get('reasons') or [])[:8],
                     'alt_sources': [x.get('url') for x in h.get('alt_videos') or []],
                     'hard_problems': problems(r, arch, now.date(), a.max_age_days), 'flags': flags(r)})
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    cutoff = (now.date() - dt.timedelta(days=a.recent_days)).isoformat()
    recent = [r for r in adoc['incidents'] if r['date'] >= cutoff]
    print(f'--- archive records from the last {a.recent_days} days ({len(recent)}), for the "not a duplicate" check ---')
    for r in recent:
        print(f"  {r['date']} | {r.get('location')} | {r.get('category')} | {r['title'][:110]}")
    print()
    print(f'{len(rows)} candidates in {a.staging} (archive: {len(adoc["incidents"])} records). Judge each one against docs/HARVESTER_JUDGE.md.\n')
    for i, r in enumerate(rows, 1):
        print(f"[{i}] {r['id']}\n    {r['tier']} | {r['platform']} | posted {r['posted_at']} ({r['age_h']} h ago) | {r['location']} / {r['region']} | {r['category']} / {r['stage']}")
        print(f"    post: {r['post_url']}\n    title: {r['title']}\n    summary: {(r['summary'] or '')[:360]}")
        print(f"    harvester: conf {r['confidence']} {r['reasons']} alt:{r['alt_sources']}")
        if r['hard_problems']:
            print('    HARD PROBLEMS (cannot be promoted):', '; '.join(r['hard_problems']))
        if r['flags']:
            print('    flags:', '; '.join(r['flags']))
        print()


def cmd_promote(a):
    allow = read_allow(a.ids, a.allow_file)
    if len(allow) > a.max:
        raise SystemExit(f'{len(allow)} ids exceeds --max {a.max}')
    staged = json.loads(Path(a.staging).read_text(encoding='utf-8'))
    if staged.get('status') != 'staged-not-published':
        raise SystemExit('not a harvester staging file (status must be staged-not-published)')
    by_id = {}
    for r in staged['incidents']:
        by_id.setdefault(r['id'], []).append(r)
    errors = []
    for i in allow:
        if i not in by_id:
            errors.append(f'{i}: not in the staging file')
        elif len(by_id[i]) > 1:
            errors.append(f'{i}: appears more than once in staging')
    text, doc = load_archive(a.archive)
    arch = archive_ids(doc)
    today = dt.datetime.now(dt.timezone.utc).date()
    chosen, batch_keys = [], set()
    for i in allow:
        if i not in by_id or len(by_id[i]) != 1:
            continue
        rec = by_id[i][0]
        pr = problems(rec, arch, today, a.max_age_days)
        k = record_keys(rec)
        if k & batch_keys:
            pr.append('same post/video as another id in this batch')
        batch_keys |= k
        if pr:
            errors.append(f'{i}: ' + '; '.join(pr))
        else:
            chosen.append({k: v for k, v in rec.items() if k not in STRIP})
    unknown = set()
    known_keys = {k for r in doc['incidents'] for k in r}
    for r in chosen:
        unknown |= set(r) - known_keys
    if unknown:
        errors.append('fields the archive has never used: ' + ', '.join(sorted(unknown)))
    regions = {r['region'] for r in doc['incidents']}; nations = {r['nation'] for r in doc['incidents']}
    for r in chosen:
        if r['region'] not in regions or r['nation'] not in nations:
            errors.append(f"{r['id']}: region/nation value not used by the archive")
    if errors:
        print('REFUSED (nothing written):'); [print('  -', e) for e in errors]
        raise SystemExit(2)
    new_text, ordered, _ = splice(text, doc, chosen)
    verify(text, doc, new_text, ordered)
    before = hashlib.sha256(text.encode('utf-8')).hexdigest()
    print(f"{'APPLYING' if a.apply else 'DRY RUN'}: {len(ordered)} record(s) -> {a.archive or paths.ARCHIVE}")
    for r in ordered:
        print('  +', r['id'], '|', r['verification_tier'], '| videos_only' if r.get('videos_only') else '')
    print(f"  count {doc['count']} -> {doc['count'] + len(ordered)}; existing {len(doc['incidents'])} records byte-identical (verified)")
    if not a.apply:
        print('  (dry run: pass --apply to write)')
        return
    target = Path(a.archive or paths.ARCHIVE)
    tmp = target.with_name(target.name + '.promote.tmp')
    tmp.write_text(new_text, encoding='utf-8')
    os.replace(tmp, target)
    log = paths.STAGING / 'promoted.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps({'at': dt.datetime.now(dt.timezone.utc).isoformat(), 'ids': [r['id'] for r in ordered], 'sha256_before': before,
                             'sha256_after': hashlib.sha256(new_text.encode('utf-8')).hexdigest()}) + '\n')
    print('  written. Now run build.py and the routine checks.')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('sheet', 'promote'):
        s = sub.add_parser(name); s.add_argument('staging')
        s.add_argument('--archive', help='archive path (default data/incidents.json); for tests')
        s.add_argument('--max-age-days', type=int, default=14)
    sub.choices['sheet'].add_argument('--json', action='store_true')
    sub.choices['sheet'].add_argument('--recent-days', type=int, default=3, help='list archive records from the last N days (read-only)')
    pr = sub.choices['promote']
    pr.add_argument('--ids', help='comma-separated approved ids'); pr.add_argument('--allow-file', help='file with one approved id per line (or a JSON list)')
    pr.add_argument('--apply', action='store_true', help='write the archive (default is a dry run)'); pr.add_argument('--max', type=int, default=25)
    a = ap.parse_args(argv)
    {'sheet': cmd_sheet, 'promote': cmd_promote}[a.cmd](a)


if __name__ == '__main__':
    main()
