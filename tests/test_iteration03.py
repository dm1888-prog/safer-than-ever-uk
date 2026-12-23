#!/usr/bin/env python3
"""Iteration 03 locks: Signal World wiring, town-level coords, honest captions."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Iteration03(unittest.TestCase):
    def test_place_coords_are_town_capped_and_archive_untouched_by_lookup(self):
        coords = json.loads((ROOT / 'data' / 'place-coords.json').read_text(encoding='utf-8'))
        self.assertEqual(coords['precision_cap'], 'town centroid')
        self.assertIn('postcodes.io', coords['source'])
        newport = coords['places']['Newport']
        self.assertEqual(newport['region'], 'Wales')
        self.assertEqual(newport['precision'], 'town')
        self.assertAlmostEqual(newport['lat'], 51.5879, places=3)
        belfast = coords['places']['Belfast']
        self.assertEqual(belfast['precision'], 'region-level')
        self.assertEqual(belfast['region'], 'Northern Ireland')
        for rec in coords['places'].values():
            self.assertIn(rec['precision'], ('town', 'region-level'))
            self.assertIn('lat', rec)
            self.assertIn('lon', rec)
            self.assertNotIn('street', rec)

    def test_signal_world_is_wired_and_honest(self):
        js = (ROOT / 'signal-world.js').read_text(encoding='utf-8')
        app = (ROOT / 'app.js').read_text(encoding='utf-8')
        chrome = (ROOT / 'chrome.py').read_text(encoding='utf-8')
        css = (ROOT / 'styles.css').read_text(encoding='utf-8')
        self.assertIn('STEUK_BOOT_SIGNAL', js)
        self.assertIn('archive volume, not crime rate', js)
        self.assertIn('Judiciary of Scotland', js)
        self.assertIn('Decorative vs data', js)
        self.assertIn('NEW SINCE', js)
        self.assertIn('prefers-reduced-motion', js)
        self.assertIn('signal-world.js', app)
        self.assertIn('largest-contentful-paint', app)
        self.assertIn('id="signal"', chrome)
        self.assertIn('place-coords.js', js)
        self.assertNotIn('place-coords.js', chrome)
        self.assertIn('#signal-hud', css)
        self.assertIn('SEARCHING', (ROOT / 'articles' / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('SEARCHING', (ROOT / 'two-tier' / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('flyGrid', js)

    def test_geocode_script_does_not_write_incidents(self):
        src = (ROOT / 'geocode_places.py').read_text(encoding='utf-8')
        self.assertIn('Does not alter any incident record', src)
        self.assertNotIn("ARCHIVE.write", src)


if __name__ == '__main__':
    unittest.main()
