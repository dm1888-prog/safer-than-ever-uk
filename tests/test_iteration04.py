#!/usr/bin/env python3
"""Iteration 04 locks: Orbital Briefing wiring, honest captions, P101 nav."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Iteration04(unittest.TestCase):
    def test_briefing_page_and_nav(self):
        chrome = (ROOT / 'chrome.py').read_text(encoding='utf-8')
        app = (ROOT / 'app.js').read_text(encoding='utf-8')
        html = (ROOT / 'briefing.html').read_text(encoding='utf-8')
        self.assertIn("('brief', 'P101', 'briefing.html', 'Briefing')", chrome)
        self.assertIn('briefing.html', chrome)
        self.assertIn("['P101', 'Briefing', 'briefing.html']", app)
        self.assertIn('orbital-briefing.js', app)
        self.assertIn('STEUK_DRAW_CARD', app)
        self.assertIn('P101', html)
        self.assertIn('archive volume, not crime rate', html.lower())
        self.assertIn('List instead', html)
        self.assertIn('id="ob-skip"', html)
        self.assertIn('id="ob-pause"', html)
        self.assertIn('id="ob-share"', html)
        self.assertIn('SEARCHING', (ROOT / 'articles' / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('SEARCHING', (ROOT / 'two-tier' / 'index.html').read_text(encoding='utf-8'))

    def test_briefing_script_is_honest_and_lazy(self):
        js = (ROOT / 'orbital-briefing.js').read_text(encoding='utf-8')
        world = (ROOT / 'signal-world.js').read_text(encoding='utf-8')
        app = (ROOT / 'app.js').read_text(encoding='utf-8')
        self.assertIn('prefers-reduced-motion', js)
        self.assertIn('List instead', (ROOT / 'briefing.html').read_text(encoding='utf-8'))
        self.assertIn('STEUK_SIGNAL', world)
        self.assertIn('flyGrid', world)
        self.assertIn('largest-contentful-paint', app)
        self.assertIn('JUSTICE RIVER', js)
        data = json.loads((ROOT / 'data' / 'briefing.json').read_text(encoding='utf-8'))
        self.assertIn('default_day', data)
        day = data['days'][data['default_day']]
        self.assertIn('share', day)
        self.assertTrue(day['share'].startswith('TRANSMISSION'))
        self.assertIn('archive volume, not crime rate', data['note'].lower())

    def test_briefing_builder_does_not_write_incidents(self):
        src = (ROOT / 'briefing.py').read_text(encoding='utf-8')
        self.assertIn('Does not rewrite incidents.json', src)
        self.assertNotIn('incidents.json', src.split('Does not rewrite incidents.json', 1)[1])


if __name__ == '__main__':
    unittest.main()
