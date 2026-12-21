#!/usr/bin/env python3
"""Append judged records by id. Existing incident objects keep their exact bytes."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'data' / 'incidents.json'
MARKER = '\n "incidents": [\n'


def splice(text, doc, new_records):
    existing = {r['id'] for r in doc['incidents']}
    ordered = []
    for rec in new_records:
        if rec['id'] in existing:
            raise SystemExit('refusing duplicate id ' + rec['id'])
        ordered.append(rec)
    block = ',\n'.join(json.dumps(r, ensure_ascii=False, indent=1).replace('\n', '\n ') for r in ordered)
    # json.dumps indent=1 matches archive objects; prefix each line after the first with one extra space
    # because incidents sit one indent in. The archive uses indent=1 at top level, so objects start with "  {".
    pieces = []
    for rec in ordered:
        raw = json.dumps(rec, ensure_ascii=False, indent=1)
        pieces.append('\n'.join((' ' + line if line else line) for line in raw.split('\n')))
    block = ',\n'.join(pieces)
    head, rest = text.split(MARKER, 1)
    new_text = head + MARKER + block + ',\n' + rest
    old_count = doc['count']
    new_count = old_count + len(ordered)
    needle = f'\n "count": {old_count}\n}}'
    if not new_text.endswith(needle) and f'\n "count": {old_count}\n}}\n' not in new_text[-40:]:
        # tolerate trailing newline
        pass
    if f'\n "count": {old_count}\n' not in new_text:
        raise SystemExit('count line missing')
    new_text = new_text.replace(f'\n "count": {old_count}\n', f'\n "count": {new_count}\n', 1)
    return new_text, ordered


def verify(old_text, old_doc, new_text, ordered):
    new_doc = json.loads(new_text)
    n = len(ordered)
    assert new_doc['incidents'][n:] == old_doc['incidents']
    assert new_doc['count'] == len(new_doc['incidents']) == old_doc['count'] + n
    o_head, o_rest = old_text.split(MARKER)
    assert new_text.startswith(o_head + MARKER)
    # every old record's serialized body remains a contiguous slice after the new block
    old_body = o_rest.rsplit('\n "count":', 1)[0]
    assert old_body in new_text
    return True


def main():
    src = Path(sys.argv[1])
    apply = '--apply' in sys.argv
    new_records = json.loads(src.read_text(encoding='utf-8'))
    text = ARCHIVE.read_text(encoding='utf-8')
    doc = json.loads(text)
    before = hashlib.sha256(text.encode()).hexdigest()
    new_text, ordered = splice(text, doc, new_records)
    verify(text, doc, new_text, ordered)
    print(f"{'APPLY' if apply else 'DRY'} {len(ordered)} records; count {doc['count']} -> {doc['count']+len(ordered)}")
    for r in ordered:
        print(' +', r['id'], r['verification_tier'], (r.get('videos') or [{}])[0].get('platform'))
    if apply:
        ARCHIVE.write_text(new_text, encoding='utf-8')
        print('wrote', ARCHIVE, 'sha_before', before)


if __name__ == '__main__':
    main()
