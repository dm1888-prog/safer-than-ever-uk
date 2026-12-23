#!/usr/bin/env python3
"""Iteration 05 locks: Case Constellations, honest sky, P500 fallback, P700 frozen."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Iteration05(unittest.TestCase):
    def test_constellations_are_real_threads_and_decorative_layout(self):
        src = (ROOT / 'constellations.py').read_text(encoding='utf-8')
        self.assertIn('Does not rewrite incidents.json', src)
        self.assertIn('decorative layout', src)
        data = json.loads((ROOT / 'data' / 'constellations.json').read_text(encoding='utf-8'))
        threads = json.loads((ROOT / 'data' / 'threads.js').read_text(encoding='utf-8').split('=', 1)[1].rstrip(';'))
        self.assertEqual(data['threads'], len(threads['threads']))
        self.assertGreaterEqual(data['stars'], 2)
        ids = {t['id']: t['story_ids'] for t in threads['threads']}
        for cons in data['constellations']:
            self.assertEqual([s['id'] for s in cons['stars']], ids[cons['id']])
            self.assertEqual(cons['n'], len(cons['stars']))
            for star in cons['stars']:
                self.assertIn(star['stage'], data['stages'])
                self.assertTrue(star['href'].startswith('stories/'))

    def test_p500_svg_fallback_and_honesty(self):
        html = (ROOT / 'cases.html').read_text(encoding='utf-8')
        js = (ROOT / 'constellations.js').read_text(encoding='utf-8')
        sky = (ROOT / 'signal-constellations.js').read_text(encoding='utf-8')
        world = (ROOT / 'signal-world.js').read_text(encoding='utf-8')
        app = (ROOT / 'app.js').read_text(encoding='utf-8')
        self.assertIn('id="sky-chart"', html)
        self.assertIn('Stage legend', html)
        self.assertIn('Follow constellation', html)
        self.assertIn('decorative layout', html.lower())
        self.assertIn('sky is sparse', html.lower())
        self.assertIn('presumed innocent', html.lower())
        self.assertIn('Judiciary of Scotland', html)
        self.assertIn('OUTCOME BELL', js)
        self.assertIn('steuk_stage_v1', js)
        self.assertIn('Chime off', js)
        self.assertIn('attachSky', world)
        self.assertIn('drawArraysInstanced', sky)
        self.assertIn('signal-constellations.js', app)
        self.assertIn('largest-contentful-paint', app)
        self.assertIn('not a trophy', html.lower())
        self.assertNotIn('justice served', html.lower())
        self.assertIn('SEARCHING', (ROOT / 'articles' / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('SEARCHING', (ROOT / 'two-tier' / 'index.html').read_text(encoding='utf-8'))

    def test_builder_does_not_write_incidents(self):
        src = (ROOT / 'constellations.py').read_text(encoding='utf-8')
        self.assertNotIn('incidents.json', src.split('Does not rewrite incidents.json', 1)[1])


if __name__ == '__main__':
    unittest.main()
