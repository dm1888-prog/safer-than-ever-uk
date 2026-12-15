"""Gold v2: a held-out set from a time-shifted window that no tuning ever touched (runs/freshA: 9-12 Dec 2026).

Step 1 (blind sample):  python3 -m eval.build_gold2 sample   -> eval/gold2_unlabelled.json
   Stratified by platform, seed 2026, archive duplicates removed (they are 'already harvested', not a judgement call).
   The labeller sees platform, author, post time and text only - never a score or decision.
Step 2 (freeze labels): labels typed into eval/gold2_labels.json {idx: 0/1, ...}; python3 -m eval.build_gold2 freeze -> eval/gold2.jsonl
Scored once with:       python3 -m eval.evaluate --gold eval/gold2.jsonl --split all
"""
import json, os, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harvester import paths
from harvester.model import Candidate
from harvester.dedupe import ArchiveIndex

RUN = ROOT / 'runs' / os.environ.get('GOLD_RUN', 'freshA')
TAG = os.environ.get('GOLD_TAG', 'gold2')
SPLIT = os.environ.get('GOLD_SPLIT', 'heldout2')
SEED = int(os.environ.get('GOLD_SEED', '2026'))
QUOTA = {'x': 60, 'youtube': 40, 'dailymotion': 25, 'reddit': 35, 'bluesky': 30, 'tiktok': 20}
UNTIL = os.environ.get('GOLD_UNTIL', '2026-12-12T01:00:00Z'); SINCE = os.environ.get('GOLD_SINCE', '2026-12-09T01:00:00Z')


def sample():
    idx = ArchiveIndex.from_file(paths.ARCHIVE)
    cands = [Candidate.from_dict(json.loads(l)) for l in open(RUN / 'cands.jsonl')]
    seen, pool = set(), {}
    for c in cands:
        if c.key in seen or not c.created_at or not (SINCE <= c.created_at <= UNTIL):
            continue
        seen.add(c.key)
        if idx.check(c)[0] in ('duplicate', 'repost'):
            continue
        pool.setdefault(c.platform, []).append(c)
    rnd = random.Random(SEED)
    out = []
    for plat, q in QUOTA.items():
        xs = pool.get(plat, [])
        rnd.shuffle(xs)
        out += xs[:q]
    rows = [{'idx': i, 'platform': c.platform, 'author': c.author_handle, 'created_at': c.created_at, 'url': c.url,
             'text': (c.text or '')[:420].replace('\n', ' ')} for i, c in enumerate(out)]
    (ROOT / f'eval/{TAG}_unlabelled.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    (ROOT / f'eval/{TAG}_pool.jsonl').write_text(''.join(json.dumps(c.to_dict(), ensure_ascii=False) + '\n' for c in out))
    print({p: len(pool.get(p, [])) for p in QUOTA}, '->', len(rows))


def freeze():
    labels = {k: v for k, v in json.loads((ROOT / f'eval/{TAG}_labels.json').read_text()).items() if not k.startswith('_')}
    pool = [json.loads(l) for l in open(ROOT / f'eval/{TAG}_pool.jsonl')]
    with open(ROOT / f'eval/{TAG}.jsonl', 'w') as fh:
        for i, c in enumerate(pool):
            lab = labels.get(str(i))
            if lab is None:
                continue   # ambiguous: excluded, listed in labels file as null
            fh.write(json.dumps({'gold_id': f'{TAG}-{i}', 'label': int(lab), 'reason': 'hand' , 'source': RUN.name, 'split': SPLIT,
                                 'eval_now': UNTIL, 'ref': c['url'], 'candidate': c}, ensure_ascii=False) + '\n')
    print('frozen', sum(1 for _ in open(ROOT / f'eval/{TAG}.jsonl')))


if __name__ == '__main__':
    {'sample': sample, 'freeze': freeze}[sys.argv[1]]()
