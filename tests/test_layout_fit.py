#!/usr/bin/env python3
"""Browser checks: the video fits the first screen, and no wide empty column."""
import json
import os
import shutil
import socket
import subprocess
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHROME = os.environ.get('CHROME') or shutil.which('google-chrome') or shutil.which('google-chrome-stable')
NODE = shutil.which('node')
STORY = 'stories/2026-12-14-man-filmed-going-head-first-through-range-rover-wi-ae8e88.html'
NCA = 'stories/2026-12-14-four-gang-members-convicted-over-channel-small-boa-dd382e.html'
VIEWPORTS = [(390, 844), (390, 664), (1366, 768), (1440, 900), (1920, 1080)]
COLUMNS = [1024, 1366, 1440, 1920]

PROBE = r'''
const puppeteer = require(process.env.PUPPETEER);
const [chrome, origin, story] = process.argv.slice(1);
const sizes = JSON.parse(process.env.SIZES);
const cols = JSON.parse(process.env.COLS);
(async () => {
  const b = await puppeteer.launch({executablePath: chrome, headless: 'new', args: ['--no-sandbox']});
  const out = {fit: {}, bands: {}, native: {}};
  for (const [w, h] of sizes) {
    const p = await b.newPage();
    await p.setViewport({width: w, height: h});
    await p.goto(origin + '/' + story, {waitUntil: 'load', timeout: 30000});
    await new Promise(r => setTimeout(r, 400));
    out.fit[w + 'x' + h] = await p.evaluate(() => {
      const v = document.querySelector('.watch-first .vslot');
      const head = document.querySelector('.wf-head h1');
      if (!v) return {missing: true};
      const r = v.getBoundingClientRect();
      return {top: Math.round(r.top), bottom: Math.round(r.bottom), h: window.innerHeight, head: head ? head.getClientRects().length : 0};
    });
    await p.close();
  }
  for (const w of cols) {
    const p = await b.newPage();
    await p.setViewport({width: w, height: 900});
    await p.goto(origin + '/index.html', {waitUntil: 'load', timeout: 30000});
    out.bands['home ' + w] = await p.evaluate(emptyBands);
    await p.goto(origin + '/' + story, {waitUntil: 'load', timeout: 30000});
    out.bands['watch ' + w] = await p.evaluate(emptyBands);
    await p.close();
  }
  const p = await b.newPage();
  await p.setViewport({width: 1024, height: 768});
  await p.goto(origin + '/' + process.env.NCA, {waitUntil: 'load', timeout: 30000});
  await new Promise(r => setTimeout(r, 1200));
  out.native = await p.evaluate(() => {
    const slot = document.querySelector('#stage .vslot');
    const v = slot && slot.querySelector('video.is-x');
    return {
      xsrc: !!(slot && slot.getAttribute('data-xsrc')),
      tweet: !!(slot && slot.querySelector('iframe[src*="Tweet"]')),
      poster: !!(slot && slot.querySelector('.poster, img')),
      playing: !!(v && v.readyState >= 2 && !v.error),
    };
  });
  if (process.env.SHOT) await p.screenshot({path: process.env.SHOT});
  await p.close();
  const t = await b.newPage();
  await t.setViewport({width: 1440, height: 900});
  await t.goto(origin + '/' + story, {waitUntil: 'domcontentloaded', timeout: 30000});
  await t.evaluate(() => localStorage.setItem('steuk_rails_v1', JSON.stringify({left:false, right:false, related:false, sec:{}})));
  await t.reload({waitUntil: 'load', timeout: 30000});
  await new Promise(r => setTimeout(r, 400));
  out.theatre = await t.evaluate(() => {
    const v = document.querySelector('.watch-first .vslot');
    const stage = document.querySelector('.watch-first');
    const rel = document.querySelector('#related');
    const r = v.getBoundingClientRect();
    const rr = rel.getBoundingClientRect();
    return {
      stage: Math.round(stage.getBoundingClientRect().width),
      vw: Math.round(r.width), inner: innerWidth, rel: Math.round(rr.width),
      keys: document.querySelectorAll('.sechide').length,
      tabL: getComputedStyle(document.querySelector('.showtab-l')).display,
      tabR: getComputedStyle(document.querySelector('.showtab-r')).display,
      bottom: Math.round(r.bottom), h: innerHeight,
    };
  });
  if (process.env.RAIL_SHOT) await t.screenshot({path: process.env.RAIL_SHOT});
  await t.close();
  console.log(JSON.stringify(out));
  await b.close();
  function emptyBands() {
    const step = 16;
    const bad = [];
    const w = window.innerWidth, h = window.innerHeight;
    const cols = [];
    for (let x = 8; x < w; x += step) {
      let empty = 0, n = 0;
      for (let y = 80; y < h - 48; y += 28) {
        n++;
        const el = document.elementFromPoint(x, y);
        let content = false;
        if (el && el.closest) {
          if (el.closest('#void, #scrim, .colourbar')) content = false;
          else if (el.closest('.stage,.vslot,.watch-first,.wf-head,.related,.feed,#feed,.desk-main,.layout,.tape,.wing,.tools,.chrome-top,.fastrow,.fastext,article,.story,.deck,.sheet,.snap,.snap-frame,.hero')) content = true;
          else if (el.matches('a,button,input,select,textarea,video,img,svg,iframe,h1,h2,h3,p,li')) content = true;
        }
        if (!content) empty++;
      }
      cols.push(empty / n > 0.72);
    }
    let run = 0;
    cols.forEach((flag, i) => {
      run = flag ? run + 1 : 0;
      if (run * step > 80 && (i === cols.length - 1 || !cols[i + 1])) bad.push(run * step);
    });
    return bad;
  }
})().catch(err => { console.error(err); process.exit(1); });
'''


def _port():
    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class LayoutFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pptr = os.environ.get('PUPPETEER')
        if not pptr:
            for guess in ('/tmp/node_modules/puppeteer-core',):
                if Path(guess, 'package.json').exists():
                    pptr = guess
                    break
        if not (CHROME and NODE and pptr):
            raise unittest.SkipTest('chrome and puppeteer-core are required')
        cls.pptr = pptr
        cls.port = _port()
        handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
        cls.httpd = ThreadingHTTPServer(('127.0.0.1', cls.port), handler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, 'httpd'):
            cls.httpd.shutdown()

    def test_video_fits_and_no_empty_column(self):
        env = os.environ.copy()
        env['PUPPETEER'] = self.pptr
        env['SIZES'] = json.dumps(VIEWPORTS)
        env['COLS'] = json.dumps(COLUMNS)
        env['NCA'] = NCA
        shot = os.environ.get('LAYOUT_SHOT', '')
        if shot:
            env['SHOT'] = shot
        proc = subprocess.run(
            [NODE, '-e', PROBE, CHROME, f'http://127.0.0.1:{self.port}', STORY],
            cwd=str(ROOT), env=env, text=True, capture_output=True, timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:] + proc.stdout[-500:])
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        for key, row in data['fit'].items():
            self.assertFalse(row.get('missing'), key)
            self.assertLessEqual(row['bottom'], row['h'], f'{key} video bottom {row["bottom"]} > {row["h"]}')
            self.assertGreater(row['head'], 0, key)
        for key, bands in data['bands'].items():
            self.assertEqual(bands, [], f'{key} empty bands {bands}')
        native = data['native']
        self.assertTrue(native['xsrc'], native)
        self.assertFalse(native['tweet'], native)
        self.assertTrue(native['poster'] or native['playing'], native)
        theatre = data['theatre']
        self.assertGreaterEqual(theatre['keys'], 3, theatre)
        self.assertGreater(theatre['stage'], theatre['inner'] * 0.9, theatre)
        self.assertLess(theatre['rel'], 80, theatre)
        self.assertEqual(theatre['tabL'], 'flex', theatre)
        self.assertEqual(theatre['tabR'], 'flex', theatre)
        self.assertLessEqual(theatre['bottom'], theatre['h'], theatre)


if __name__ == '__main__':
    unittest.main()
