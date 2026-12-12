#!/usr/bin/env python3
"""Dedupe must not fuzzy-merge or rewrite stored X clips.

Running dedupe.process over the archive used to drop videos_only rows and
relabel hundreds of existing records. These checks lock the guard:
clips stay, stored rows stay byte-for-byte, and incremental preserve_ids
(collect.py --days) does not rewrite the archive it already had.
"""
import copy, io, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import dedupe

DATA = ROOT / 'data' / 'incidents.json'

# Clips a pre-fix dedupe.process merged away on the 11 Dec 2026 archive.
DROPPED_BEFORE_FIX = [
    '2026-10-17-man-chased-down-by-police-on-electric-bike-near-eu-974039',
    '2026-10-21-man-confronted-over-alleged-shoplifting-in-poundla-1a70af',
    '2026-10-24-linton-burglary-police-release-cctv-da1037',
    '2026-11-23-phone-theft-caught-on-camera-in-london-1620e3',
    '2026-12-06-london-phone-snatcher-caught-on-video-d67075',
]


def clip(id, date, title, xid, stage_tag='Fresh'):
    url = f'https://x.com/example/status/{xid}'
    return {
        'id': id, 'date': date, 'title': title,
        'summary': title + '. Source: X post; unverified social video.',
        'stage': 'Reported', 'stage_tag': stage_tag,
        'category': 'robbery', 'tags': ['robbery'],
        'location': 'London', 'region': 'London', 'nation': 'England',
        'verification_tier': 'tier3_video_evidence',
        'videos_only': True, 'x_post_id': xid, 'has_embed': True,
        'collected_by': 'x-video-search',
        'sources': [{'title': title, 'publisher': 'Example on X', 'url': url, 'published_date': date}],
        'videos': [{'platform': 'x', 'url': url, 'embeddable': True, 'embed_type': 'x', 'title': title}],
    }


def news(id, date, title, url, stage='Reported', stage_tag='Fresh'):
    return {
        'id': id, 'date': date, 'title': title, 'summary': title,
        'stage': stage, 'stage_tag': stage_tag,
        'category': 'robbery', 'tags': ['robbery'],
        'location': 'London', 'region': 'London', 'nation': 'England',
        'verification_tier': 'tier2_newsroom', 'collected_by': 'test',
        'sources': [{'title': title, 'publisher': 'Example News', 'url': url, 'published_date': date}],
        'videos': [],
    }


class DedupeSafety(unittest.TestCase):
    def test_archive_reprocess_keeps_every_clip_and_row(self):
        doc = json.loads(DATA.read_text())
        before = {i['id']: copy.deepcopy(i) for i in doc['incidents']}
        pins = [i['id'] for i in doc['incidents'] if i.get('videos_only') or i.get('x_post_id')]
        self.assertGreaterEqual(len(pins), 96)
        merged, multi, _, _ = dedupe.process(doc, audit_since='0000-01-01', out=io.StringIO())
        after = {i['id']: i for i in merged}
        self.assertEqual(len(merged), len(before))
        self.assertEqual(multi, [])
        for pid in pins:
            self.assertIn(pid, after)
            self.assertEqual(after[pid], before[pid])
        for did in DROPPED_BEFORE_FIX:
            self.assertIn(did, after)
            self.assertEqual(after[did], before[did])
        for iid, row in before.items():
            self.assertEqual(after[iid], row)

    def test_fuzzy_similar_clips_stay_separate(self):
        a = clip('clip-a', '2026-12-06', 'Phone theft caught on camera in London', '1001')
        b = clip('clip-b', '2026-12-03', 'Phone theft caught on camera in London', '1002')
        doc = {'incidents': [copy.deepcopy(a), copy.deepcopy(b)]}
        merged, multi, _, _ = dedupe.process(doc, out=io.StringIO())
        self.assertEqual(multi, [])
        self.assertEqual({i['id'] for i in merged}, {'clip-a', 'clip-b'})
        by = {i['id']: i for i in merged}
        self.assertEqual(by['clip-a'], a)
        self.assertEqual(by['clip-b'], b)
        self.assertEqual(by['clip-a']['stage_tag'], 'Fresh')

    def test_clip_not_absorbed_by_similar_news_story(self):
        title = 'Police on e-bikes chase and catch snatching suspect at Euston'
        c = clip('clip', '2026-12-10', title, '2001', stage_tag='Fresh')
        n = news('news', '2026-12-10', title, 'https://example.com/euston')
        doc = {'incidents': [copy.deepcopy(c), copy.deepcopy(n)]}
        merged, _, _, _ = dedupe.process(doc, out=io.StringIO())
        self.assertEqual({i['id'] for i in merged}, {'clip', 'news'})

    def test_identical_x_post_still_collapses(self):
        a = clip('clip-a', '2026-12-06', 'Phone theft caught on camera in London', '3001')
        b = clip('clip-b', '2026-12-06', 'Phone theft caught on camera in London', '3001')
        doc = {'incidents': [a, b]}
        merged, multi, _, _ = dedupe.process(doc, out=io.StringIO())
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(multi), 1)
        self.assertEqual(merged[0]['x_post_id'], '3001')

    def test_incremental_preserve_ids_does_not_rewrite_existing(self):
        old = news('old', '2026-12-09', 'Phone theft caught on camera in London', 'https://example.com/old',
                   stage='Reported', stage_tag='Breaking')
        new = news('new', '2026-12-11', 'Phone theft caught on camera in London', 'https://example.com/new')
        fresh = clip('clip', '2026-12-11', 'Phone theft caught on camera in London', '4001', stage_tag='Fresh')
        stored = copy.deepcopy(old)
        doc = {'incidents': [old, new, fresh]}
        merged, _, _, _ = dedupe.process(doc, out=io.StringIO(), preserve_ids={'old'})
        by = {i['id']: i for i in merged}
        self.assertEqual(set(by), {'old', 'new', 'clip'})
        self.assertEqual(by['old'], stored)
        self.assertEqual(by['clip']['stage_tag'], 'Fresh')


if __name__ == '__main__':
    unittest.main()
