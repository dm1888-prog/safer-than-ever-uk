#!/usr/bin/env python3
"""Iteration 02: related ranking, search index, safe lines, reality, quiz, X URLs."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import copytext, findindex, ogcard, quizbank, reality, related, xmedia

ARCHIVE = ROOT / 'data' / 'incidents.json'
STATS = ROOT / 'data' / 'official-stats.json'


def row(i, **kw):
    base = {
        'id': i, 'date': '2026-06-01', 'title': 'Report', 'summary': 'A short published line.',
        'location': 'Leeds', 'region': 'Yorkshire and the Humber', 'category': 'robbery',
        'sources': [{'publisher': 'West Yorkshire Police', 'url': 'https://example.com/' + i}],
    }
    base.update(kw)
    return base


class Related(unittest.TestCase):
    def test_case_beats_place_and_recency_is_last(self):
        target = row('a', date='2026-06-01', title='Robbery on Albion Street')
        same = row('b', date='2026-05-01', title='Another hearing in the Albion Street robbery', location='Leeds')
        place = row('c', date='2026-06-02', title='A different Leeds case about a bicycle', category='theft',
                    sources=[{'publisher': 'BBC News'}])
        old = row('d', date='2024-01-01', title='Quiet day in Truro', summary='Nothing ties this row to the others.',
                  location='Truro', region='South West', category='theft',
                  sources=[{'publisher': 'Devon and Cornwall Police'}])
        ranked = related.rank(target, [target, old, place, same], {'a': 'case-1', 'b': 'case-1'})
        self.assertEqual([item['id'] for item in ranked], ['b', 'c', 'd'])
        self.assertEqual(ranked[0]['reason'], 'Same case')
        self.assertGreater(ranked[0]['score'], ranked[1]['score'])
        self.assertEqual(ranked[-1]['score'], 0)
        self.assertEqual(ranked[-1]['reason'], 'Recent')

    def test_keywords_and_force_are_real_signals(self):
        target = row('a', title='Officers appealed over a stolen digger', summary='The digger was taken overnight.')
        force = row('b', date='2024-02-02', title='Unrelated appeal', location='York', region='Yorkshire and the Humber',
                    category='theft', sources=[{'publisher': 'West Yorkshire Police'}])
        words = row('c', date='2024-03-03', title='Stolen digger found', summary='overnight', location='Hull',
                    region='Yorkshire and the Humber', category='theft', sources=[{'publisher': 'Humberside Police'}])
        ranked = {item['id']: item for item in related.rank(target, [target, force, words], {})}
        self.assertGreater(ranked['b']['score'], 0)
        self.assertEqual(ranked['b']['reason'], 'Same force')
        self.assertGreater(ranked['c']['score'], 0)

    def test_does_not_invent_ids_or_mutate(self):
        rows = [row('a'), row('b', date='2020-01-01', location='Truro', region='South West', category='theft',
                              sources=[{'publisher': 'Other'}], title='Other')]
        before = copy.deepcopy(rows)
        ranked = related.rank(rows[0], rows, {})
        self.assertEqual(rows, before)
        self.assertEqual({item['id'] for item in ranked}, {'b'})


class Search(unittest.TestCase):
    def test_place_force_and_keyword(self):
        rows = findindex.build_rows([
            row('a', title='Robbery on Albion Street', location='Leeds'),
            row('b', title='Sentence at Truro Crown Court', location='Truro', region='South West',
                sources=[{'publisher': 'Devon and Cornwall Police'}]),
        ])
        self.assertEqual([hit['i'] for hit in findindex.search(rows, 'Leeds')], ['a'])
        self.assertEqual([hit['i'] for hit in findindex.search(rows, 'Devon')], ['b'])
        self.assertEqual([hit['i'] for hit in findindex.search(rows, 'albion robbery')], ['a'])
        self.assertEqual(findindex.search(rows, ''), [])

    def test_archive_index_uses_only_real_ids(self):
        doc = json.loads(ARCHIVE.read_text())
        before = ARCHIVE.read_bytes()
        rows = findindex.build_rows(doc['incidents'])
        ids = {inc['id'] for inc in doc['incidents']}
        self.assertEqual({row['i'] for row in rows}, ids)
        leeds = next(inc for inc in doc['incidents'] if 'leeds' in (inc.get('location') or '').lower())
        hits = findindex.search(rows, leeds['location'].split(',')[0], limit=50)
        self.assertIn(leeds['id'], {hit['i'] for hit in hits})
        force = findindex.force_of(leeds)
        if force:
            self.assertTrue(any(force.lower() in (hit.get('f') or '').lower() for hit in findindex.search(rows, force.split()[0], limit=30)))
        self.assertEqual(ARCHIVE.read_bytes(), before)
        self.assertTrue(all(row['u'] == 'GB' or len(row['u']) == 2 for row in rows))


class SafeAndCards(unittest.TestCase):
    def test_safe_headline_drops_victim_and_child_lines(self):
        self.assertEqual(
            copytext.safe_headline({'title': 'Man jailed for the murder of Jane Smith', 'location': 'Leeds', 'stage_tag': 'Convicted', 'category': 'murder_homicide'}),
            'Convicted in Leeds',
        )
        self.assertEqual(
            copytext.safe_headline({'title': 'Boy aged 15 found with a knife', 'location': 'Camden', 'stage': 'Reported', 'category': 'knife_crime'}),
            'Reported in Camden',
        )
        sexual = copytext.safe_headline({'title': 'Court report names the complainant', 'location': 'Bristol', 'stage_tag': 'Convicted', 'category': 'sexual_offences'})
        self.assertNotIn('complainant', sexual.lower())
        self.assertIn('Bristol', sexual)

    def test_card_is_png_without_using_a_photo_field(self):
        row = {'title': 'Van taken from a yard', 'date': '2026-12-15', 'region': 'London', 'stage_tag': 'Reported', 'category': 'theft', 'image_url': 'https://example.com/face.jpg'}
        blob = ogcard.render(row, 'Theft')
        self.assertTrue(blob.startswith(b'\x89PNG\r\n\x1a\n'))
        self.assertNotIn(b'face.jpg', blob)
        self.assertLess(len(blob), 80000)

    def test_country_defaults_without_writing(self):
        self.assertEqual(copytext.country_of({}), 'GB')
        self.assertEqual(copytext.country_of({'country': 'fr'}), 'FR')
        self.assertEqual(copytext.country_of({'country': ''}), 'GB')


class RealityAndQuiz(unittest.TestCase):
    def setUp(self):
        self.stats = json.loads(STATS.read_text())

    def test_only_published_figures_and_no_scotland_panel(self):
        panel = reality.panel_for(self.stats, 'murder_homicide', 'England')
        self.assertIsNotNone(panel)
        self.assertIn('512', panel['lines'][0]['value'])
        self.assertIn('8.3 per million', panel['lines'][1]['value'])
        self.assertIsNone(reality.panel_for(self.stats, 'murder_homicide', 'Scotland'))
        self.assertIsNone(reality.panel_for(self.stats, 'domestic_abuse', 'England'))
        self.assertIsNone(reality.panel_for(self.stats, 'road_safety', 'Wales'))
        self.assertNotIn('force rate', panel['title'].lower())

    def test_quiz_answers_match_the_tables(self):
        before = STATS.read_bytes()
        questions = quizbank.build_quiz(self.stats)
        self.assertEqual(len(questions), 5)
        homicide = self.stats['series']['prc_homicide']['points'][-1]['value']
        self.assertEqual(questions[0]['answer'], f'{homicide:,.0f}')
        charge = self.stats['series']['charge_rate']['points'][-1]['value']
        self.assertTrue(questions[1]['answer'].startswith(f'{charge:g}'))
        pop = self.stats['prison_trend']['points'][-1]['population']
        self.assertIn(f'{pop:,}', [q['answer'] for q in questions])
        for q in questions:
            self.assertIn(q['answer'], q['choices'])
            self.assertTrue(q['url'].startswith('https://'))
            self.assertTrue(q['source'])
        self.assertEqual(STATS.read_bytes(), before)


class XMedia(unittest.TestCase):
    def test_picks_fast_mp4_on_x_cdn_only(self):
        doc = {'mediaDetails': [{'type': 'video', 'video_info': {'variants': [
            {'content_type': 'application/x-mpegURL', 'url': 'https://video.twimg.com/a.m3u8'},
            {'content_type': 'video/mp4', 'bitrate': 2176000, 'url': 'https://video.twimg.com/high.mp4'},
            {'content_type': 'video/mp4', 'bitrate': 632000, 'url': 'https://video.twimg.com/low.mp4'},
            {'content_type': 'video/mp4', 'bitrate': 1000, 'url': 'https://evil.example/no.mp4'},
        ]}}]}
        self.assertEqual(xmedia.pick_mp4(doc), 'https://video.twimg.com/low.mp4')
        doc2 = json.loads((ROOT / 'data' / 'incidents.json').read_text())
        play = json.loads((ROOT / 'data' / 'x-play.json').read_text())['items']
        missing = []
        for inc in doc2['incidents']:
            for video in inc.get('videos') or []:
                if video.get('provider') == 'x' and video.get('embeddable') and not video.get('unavailable'):
                    sid = xmedia.status_id(video.get('url') or '')
                    if sid and sid not in play:
                        missing.append(sid)
        self.assertEqual(missing, [])
        self.assertEqual(xmedia.pick_mp4({'mediaDetails': []}), '')
        self.assertEqual(xmedia.status_id('https://x.com/met/status/99'), '99')


if __name__ == '__main__':
    unittest.main()
