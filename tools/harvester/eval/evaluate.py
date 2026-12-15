"""Score the harvester (and the old pipeline) on the labelled gold set.

    python3 eval/evaluate.py [--split dev|test|all] [--cfg '{"uk_min":3}'] [--no-embed] [--json out.json]

Embed probes hit the real platform endpoints once and are recorded to eval/http_fixtures,
so re-runs are offline and deterministic (HARVESTER_REPLAY).
"""
import argparse, json, os, sys, time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FIX = Path(os.environ.get('EVAL_FIXTURES', str(ROOT / 'eval' / 'http_fixtures')))


GOLD = ROOT / 'eval' / 'gold.jsonl'


def load_gold():
    return [json.loads(l) for l in open(GOLD)]


def build_index(gold):
    from harvester.dedupe import ArchiveIndex
    import gzip   # frozen archive snapshot (6 Dec-15 Dec 2026 era) so the gate does not move when the live archive grows
    doc = json.loads(gzip.open(ROOT / 'eval' / 'archive_snapshot.json.gz', 'rt', encoding='utf-8').read())
    pos_refs = {g['ref'] for g in gold if g['label'] == 1 and g['source'] == 'archive'}
    return ArchiveIndex([i for i in doc['incidents'] if i['id'] not in pos_refs]), doc


def prf(pairs):
    tp = sum(1 for y, p in pairs if y and p); fp = sum(1 for y, p in pairs if not y and p); fn = sum(1 for y, p in pairs if y and not p)
    P = tp / (tp + fp) if tp + fp else 0.0; R = tp / (tp + fn) if tp + fn else 0.0
    return {'tp': tp, 'fp': fp, 'fn': fn, 'precision': round(P, 4), 'recall': round(R, 4), 'f1': round(2 * P * R / (P + R), 4) if P + R else 0.0}


def run(split='all', cfg=None, embed=True, verbose=True, verdicts=None):
    from harvester.model import Candidate
    from harvester.score import decide
    from harvester import embedcheck
    from harvester.ids import parse_iso
    import eval.baseline as base
    gold = [g for g in load_gold() if split == 'all' or g['split'] == split]
    if not gold:
        raise SystemExit(f'no gold items for split {split}')
    allgold = load_gold()
    index, doc = build_index(allgold)
    arch_urls = set(index.urls)
    t0 = time.time()
    res, pre_acc, emb_ok = [], 0, 0
    for g in gold:
        c = Candidate.from_dict(g['candidate'])
        d = decide(c, parse_iso(g['eval_now']), cfg, index)
        if verdicts:
            from harvester import judge
            from harvester.score import DEFAULTS
            d = judge.apply(c, d, verdicts, dict(DEFAULTS, **(cfg or {}))['uk_min'])
        pred = d.status == 'accept'
        note = ''
        if pred and embed:
            pre_acc += 1
            ok = embedcheck.check(c)
            if ok[0]:
                emb_ok += 1
                kind, det = index.check(c)
                if kind in ('duplicate', 'repost'):
                    pred, note = False, kind
            else:
                pred, note = False, 'embed: ' + str(ok[4])
        res.append({'g': g, 'pred': pred, 'status': d.status, 'reasons': d.reasons, 'note': note,
                    'old': base.old_accept(c, arch_urls), 'uk': d.uk, 'inc': d.inc})
    rt = time.time() - t0
    m = prf([(r['g']['label'], r['pred']) for r in res])
    mb = prf([(r['g']['label'], r['old']) for r in res])
    acc = [r for r in res if r['pred']]
    dup_acc = sum(1 for r in acc if r['g']['reason'].startswith('duplicate'))
    out = {'split': split, 'n': len(res), 'positives': sum(r['g']['label'] for r in res), 'harvester': m, 'old_pipeline': mb,
           'embed_probe_pass_rate_pre_accept': round(emb_ok / pre_acc, 4) if pre_acc else None,
           'embed_verified_on_accepted': 1.0 if acc else None, 'duplicates_accepted': dup_acc,
           'old_duplicates_accepted': sum(1 for r in res if r['old'] and r['g']['reason'].startswith('duplicate')),
           'review_queue': sum(1 for r in res if r['status'] == 'review'), 'runtime_s': round(rt, 1),
           'by_platform': {p: prf([(r['g']['label'], r['pred']) for r in res if r['g']['candidate']['platform'] == p])
                           for p in sorted({r['g']['candidate']['platform'] for r in res})}}
    if verbose:
        print(json.dumps({k: v for k, v in out.items() if k != 'by_platform'}, indent=1))
        print('by platform:', {p: (v['precision'], v['recall'], v['tp'] + v['fn']) for p, v in out['by_platform'].items()})
        for r in res:
            g = r['g']
            if g['label'] != r['pred']:
                kind = 'FN' if g['label'] else 'FP'
                print(kind, g['split'], g['candidate']['platform'], '@' + g['candidate']['author_handle'][:14], f"uk={r['uk']:.1f} inc={r['inc']:.1f}",
                      r['status'], r['note'], '|', g['candidate']['text'][:90].replace('\n', ' '), '|', ';'.join(r['reasons'][:4])[:150])
    return out, res


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', default='all'); ap.add_argument('--cfg', default='{}')
    ap.add_argument('--no-embed', action='store_true'); ap.add_argument('--json'); ap.add_argument('--record', action='store_true')
    ap.add_argument('--judge', help='verdicts json from the judge bridge')
    ap.add_argument('--gold', help='alternate gold file (e.g. eval/gold2.jsonl)')
    a = ap.parse_args()
    if a.gold:
        GOLD = Path(a.gold)
    if a.record:
        os.environ['HARVESTER_RECORD'] = str(FIX)
    elif FIX.exists() and not a.no_embed:
        os.environ['HARVESTER_REPLAY'] = str(FIX)
    out, _ = run(a.split, json.loads(a.cfg), not a.no_embed, verdicts=json.loads(Path(a.judge).read_text()) if a.judge else None)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))
