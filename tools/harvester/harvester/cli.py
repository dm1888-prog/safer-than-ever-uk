"""Command line.

  python3 -m harvester.cli plan --run runs/R --hours 72 --budget 26     # writes runs/R/x_plan.json for the X bridge
  (X bridge: a Grok Bot TS cell / routine executes the plan with the X connector into runs/R/x/*.json)
  python3 -m harvester.cli run  --run runs/R --hours 72                 # gathers all sources, stages staging/candidates.json
  python3 -m harvester.cli run  --run runs/R --hours 72 --no-x          # everything except X

Never writes to the archive. Output: tools/harvester/staging/candidates.json (+ runs/R/report.json, runs/R/decisions.jsonl).
"""
import argparse, datetime as dt, json, time
from collections import Counter
from pathlib import Path

from . import net, queries, pipeline, judge
from .dedupe import ArchiveIndex
from .ids import parse_iso
from . import paths

ROOT = paths.TOOL
ARCHIVE = paths.ARCHIVE
STATE = paths.STATE


def cmd_plan(a):
    run = Path(a.run); run.mkdir(parents=True, exist_ok=True)
    st = queries.load_state(STATE)
    end = parse_iso(a.until) if a.until else dt.datetime.now(dt.timezone.utc)
    start = (end - dt.timedelta(hours=a.hours)).strftime('%Y-%m-%dT%H:%M:%SZ')
    p = queries.plan(st, a.budget, start, seed=a.seed)
    if a.until:
        p['end_time'] = a.until
    (run / 'x_plan.json').write_text(json.dumps(p, indent=1))
    print(f"plan: {len(p['calls'])} X calls since {start} -> {run / 'x_plan.json'}")


def cmd_run(a):
    t0 = time.time()
    run = Path(a.run); run.mkdir(parents=True, exist_ok=True)
    now = parse_iso(a.until) if a.until else dt.datetime.now(dt.timezone.utc)
    archive_before = ARCHIVE.read_bytes()
    index = ArchiveIndex.from_file(ARCHIVE)
    known = 0
    for kp in (a.known or []):   # R6 incremental mode: earlier staged outputs count as already harvested
        for rec in json.loads(Path(kp).read_text()).get('incidents', []):
            index.add_record(rec); known += 1
    srcs = [s for s in a.sources.split(',') if s]
    if a.no_x:
        srcs = [s for s in srcs if s != 'x']
    if a.from_cands:   # re-score a finished gather offline (e.g. after the judge bridge wrote verdicts)
        from .model import Candidate
        prev = json.loads((run / 'report.json').read_text())
        now = parse_iso(prev['generated'])
        cands = [Candidate.from_dict(json.loads(l)) for l in open(run / 'cands.jsonl')]
        status, timing = prev.get('source_status', {}), dict(prev.get('timing_s', {}), gather_reused=True)
    else:
        cands, status, timing = pipeline.gather(a.hours, run / 'x', srcs, now=now)
    verdicts = judge.load(a.judge) if a.judge else None
    with open(run / 'cands.jsonl', 'w') as fh:   # full candidate dump so a run can be re-scored offline (rescore)
        for c in cands:
            fh.write(json.dumps(c.to_dict(), ensure_ascii=False) + '\n')
    rows, decs = pipeline.process(cands, index, now=now, verdicts=verdicts)
    rows.sort(key=lambda r: r['posted_at'], reverse=True)
    out = paths.assert_not_archive(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    doc = {'status': 'staged-not-published',
           'note': 'Harvester candidates in the incidents.json record schema. Not part of the archive. Every candidate must pass the judge '
                   'checklist in docs/HARVESTER_JUDGE.md before tools/harvester/promote.py may add it.',
           'tier3_label': paths.TIER3_LABEL, 'embed_only': True, 'requires_judge': True,
           'generated': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'window_hours': a.hours, 'count': len(rows), 'incidents': rows}
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    with open(run / 'decisions.jsonl', 'w') as fh:
        for lead, d, g in decs:
            fh.write(json.dumps({'key': lead.key, 'url': lead.url, 'platform': lead.platform, 'adapter': lead.adapter, 'query': lead.query_id,
                                 'author': lead.author_handle, 'status': d.status, 'conf': d.confidence, 'uk': round(d.uk, 2),
                                 'inc': round(d.inc, 2), 'age_h': d.age_h and round(d.age_h, 1), 'reasons': d.reasons[:8],
                                 'cluster': len(g), 'text': lead.text[:300]}, ensure_ascii=False) + '\n')
    # bandit credit for X arms (once per gather)
    st = queries.load_state(STATE) if not a.from_cands else None
    credit = [(lead.query_id, lead.author_handle, d.status == 'accept') for lead, d, g in decs if lead.platform == 'x' and lead.adapter == 'x-search']
    if st is not None:
        queries.save_state(queries.update(st, credit), STATE)
    ages = sorted(r['harvest']['age_at_discovery_h'] for r in rows if r['harvest']['age_at_discovery_h'] is not None)
    rep = {'generated': doc['generated'], 'window_hours': a.hours, 'runtime_s': round(time.time() - t0, 1), 'timing_s': timing,
           'candidates_seen': len(cands), 'clusters': len(decs), 'accepted': len(rows),
           'review': sum(1 for _, d, _ in decs if d.status == 'review'),
           'accepted_by_platform': dict(Counter(r['videos'][0]['platform'] for r in rows)),
           'accepted_by_adapter': dict(Counter(r['harvest']['adapter'] for r in rows)),
           'accepted_by_tier': dict(Counter(r['verification_tier'] for r in rows)),
           'median_age_h': ages[len(ages) // 2] if ages else None, 'known_records_loaded': known, 'historical_until': a.until, 'judge_verdicts': len(verdicts or {}),
           'embed_verified': sum(1 for r in rows if r['videos'][0]['embeddable']), 'source_status': status,
           'http': net.access_summary(), 'archive_unchanged': ARCHIVE.read_bytes() == archive_before}
    (run / 'report.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k not in ('source_status', 'http')}, indent=1))
    if not rep['archive_unchanged']:
        raise SystemExit('archive changed during run - refusing')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plan'); p.add_argument('--run', required=True); p.add_argument('--hours', type=int, default=72)
    p.add_argument('--budget', type=int, default=26); p.add_argument('--until'); p.add_argument('--seed', type=int, default=None)
    r = sub.add_parser('run'); r.add_argument('--run', required=True); r.add_argument('--hours', type=int, default=72)
    r.add_argument('--out', default=str(paths.DEFAULT_OUT)); r.add_argument('--no-x', action='store_true')
    r.add_argument('--sources', default='x,youtube,bluesky,dailymotion,reddit,met,linkmine,feeds')
    r.add_argument('--until', help='ISO time: run a time-shifted window ending here (historical mode)')
    r.add_argument('--known', nargs='*', help='earlier staged candidates.json files to treat as already harvested')
    r.add_argument('--from-cands', action='store_true', help='reuse runs/R/cands.jsonl instead of gathering')
    r.add_argument('--judge', help='judge verdicts json (runs/R/judge_verdicts.json)')
    a = ap.parse_args()
    {'plan': cmd_plan, 'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main()
