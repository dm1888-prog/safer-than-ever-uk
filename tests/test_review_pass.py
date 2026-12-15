#!/usr/bin/env python3
"""Review-pass controls: next clip without a reload, a progress bar, and the keys card."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReviewPass(unittest.TestCase):
    def test_queue_and_help_are_wired(self):
        js = (ROOT / 'app.js').read_text(encoding='utf-8')
        css = (ROOT / 'styles.css').read_text(encoding='utf-8')
        chrome = (ROOT / 'chrome.py').read_text(encoding='utf-8')
        self.assertIn('function prefetchNext', js)
        self.assertIn('function bindScrub', js)
        self.assertIn('function goNext', js)
        self.assertIn("softWatch(btn.getAttribute('data-href'), true)", js)
        self.assertIn('id="keys"', chrome)
        self.assertIn('.scrub{position:absolute', css)
        self.assertIn('height:44px', css)
        self.assertIn('.showtab{position:fixed', css)
        self.assertIn('width:44px', css)
        self.assertIn('SEARCHING', (ROOT / 'articles' / 'index.html').read_text(encoding='utf-8'))
        self.assertNotIn('Same fraud', (ROOT / 'index.html').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
