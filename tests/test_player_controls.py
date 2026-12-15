#!/usr/bin/env python3
"""Mute stays a button, and the next control does not reload the page."""
import json
import os
import shutil
import socket
import subprocess
import threading
import unittest
from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = 'stories/2026-12-15-police-are-investigating-after-reports-of-three-gu-61794b.html'
CHROME = os.environ.get('CHROME') or shutil.which('google-chrome') or shutil.which('google-chrome-stable')
NODE = shutil.which('node')

PROBE = r'''
const puppeteer = require(process.env.PUPPETEER);
const [chrome, origin, story] = process.argv.slice(1);
(async () => {
  const b = await puppeteer.launch({executablePath: chrome, headless: 'new', args: ['--no-sandbox']});
  const p = await b.newPage();
  await p.setViewport({width: 1024, height: 768});
  await p.goto(origin + '/' + story, {waitUntil: 'load', timeout: 30000});
  await p.waitForSelector('video.is-x', {timeout: 8000});
  const mute = await p.evaluate(() => {
    const btn = document.querySelector('#stage .mutebtn');
    const video = document.querySelector('#stage video');
    const before = location.href;
    const t0 = performance.now();
    btn.click();
    const ms = performance.now() - t0;
    return {
      ms: Math.round(ms * 10) / 10,
      muted: video.muted,
      href: location.href === before,
      insideLink: !!btn.closest('a'),
      pressed: btn.getAttribute('aria-pressed'),
      stored: localStorage.getItem('steuk_sound_v1'),
    };
  });
  await p.reload({waitUntil: 'load'});
  await new Promise(r => setTimeout(r, 2500));
  const kept = await p.evaluate(() => {
    const btn = document.querySelector('#stage .mutebtn');
    const video = document.querySelector('#stage video');
    return {text: btn && btn.textContent, muted: !!(video && video.muted), stored: localStorage.getItem('steuk_sound_v1')};
  });
  const next = await p.evaluate(async () => {
    const before = location.href;
    const navs = performance.getEntriesByType('navigation').length;
    const soft = window.STEUK_SOFT;
    document.querySelector('.stage-next').click();
    const start = performance.now();
    while (location.href === before && performance.now() - start < 4000) {
      await new Promise(r => setTimeout(r, 50));
    }
    return {moved: location.href !== before, navs: performance.getEntriesByType('navigation').length === navs, soft: soft, href: location.pathname};
  });
  console.log(JSON.stringify({mute: mute, kept: kept, next: next}));
  await b.close();
})().catch(err => { console.error(err); process.exit(1); });
'''


class MuteNesting(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.bad = []

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag)
        if tag == 'button':
            kind = dict(attrs).get('class', '')
            if 'mutebtn' in kind and 'a' in self.stack:
                self.bad.append(kind)

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()


class PlayerControls(unittest.TestCase):
    def test_mute_button_is_not_inside_a_link(self):
        html = (ROOT / STORY).read_text(encoding='utf-8')
        parser = MuteNesting()
        parser.feed(html)
        self.assertIn('class="mutebtn"', html)
        self.assertEqual(parser.bad, [])
        self.assertIn('class="stage-nav stage-next"', html)
        self.assertIn('class="vcap"', html)

    def test_toggle_stays_on_the_page_and_next_does_not_reload(self):
        pptr = os.environ.get('PUPPETEER')
        if not pptr and Path('/tmp/node_modules/puppeteer-core/package.json').exists():
            pptr = '/tmp/node_modules/puppeteer-core'
        if not (CHROME and NODE and pptr):
            self.skipTest('chrome and puppeteer-core are required')
        sock = socket.socket()
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
        sock.close()
        handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
        httpd = ThreadingHTTPServer(('127.0.0.1', port), handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            env = os.environ.copy()
            env['PUPPETEER'] = pptr
            proc = subprocess.run(
                [NODE, '-e', PROBE, CHROME, f'http://127.0.0.1:{port}', STORY],
                cwd=str(ROOT), env=env, text=True, capture_output=True, timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr[-1500:] + proc.stdout[-500:])
            data = json.loads(proc.stdout.strip().splitlines()[-1])
        finally:
            httpd.shutdown()
        mute = data['mute']
        self.assertFalse(mute['insideLink'], mute)
        self.assertTrue(mute['href'], mute)
        self.assertFalse(mute['muted'], mute)
        self.assertEqual(mute['stored'], '1', mute)
        self.assertLess(mute['ms'], 50, mute)
        self.assertEqual(data['kept']['stored'], '1', data['kept'])
        self.assertTrue(data['kept']['muted'], data['kept'])
        self.assertIn('Tap for sound', data['kept']['text'] or '', data['kept'])
        self.assertTrue(data['next']['moved'], data['next'])
        self.assertTrue(data['next']['navs'], data['next'])
        self.assertEqual(data['next']['soft'], 1, data['next'])


if __name__ == '__main__':
    unittest.main()
