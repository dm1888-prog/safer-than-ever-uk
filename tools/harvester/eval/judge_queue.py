"""Build judge queues for the gold set and for a live run.

    python3 -m eval.judge_queue --gold eval/judge/gold_queue.json
    python3 -m eval.judge_queue --run runs/live1 --out runs/live1/judge_queue.json
"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harvester import paths
from harvester.model import Candidate
from harvester.score import decide, scoring_text
from harvester.ids import parse_iso
from harvester import judge
from harvester.dedupe import ArchiveIndex, cluster_run

ap = argparse.ArgumentParser(); ap.add_argument('--gold'); ap.add_argument('--run'); ap.add_argument('--out'); ap.add_argument('--cfg', default='{}'); ap.add_argument('--goldfile', default=str(ROOT / 'eval/gold.jsonl'))
a = ap.parse_args(); cfg = json.loads(a.cfg)
q = []
if a.gold:
    for l in open(a.goldfile):
        g = json.loads(l); c = Candidate.from_dict(g['candidate'])
        d = decide(c, parse_iso(g['eval_now']), cfg)
        if judge.eligible(c, d):
            q.append(judge.queue_item(c, scoring_text(c)))
    out = a.gold
if a.run:
    from harvester.adapters import x as xad
    run = Path(a.run)
    now = parse_iso(json.loads((run / 'report.json').read_text())['generated'])
    cands = [Candidate.from_dict(json.loads(l)) for l in open(run / 'cands.jsonl')] if (run / 'cands.jsonl').exists() else xad.load_inbox(run / 'x')
    idx = ArchiveIndex.from_file(paths.ARCHIVE)
    for grp in cluster_run(cands):
        c = grp[0]
        if len(grp) > 1:
            c.extra['context'] = ' '.join(filter(None, [c.extra.get('context', '')] + [x.text for x in grp[1:]]))[:1500]
        d = decide(c, now, cfg, idx)
        if judge.eligible(c, d):
            q.append(judge.queue_item(c, scoring_text(c)))
    out = a.out
seen = set(); q = [x for x in q if not (x['key'] in seen or seen.add(x['key']))]
Path(out).parent.mkdir(parents=True, exist_ok=True)
Path(out).write_text(json.dumps(q, ensure_ascii=False, indent=1))
print(len(q), 'items ->', out)
