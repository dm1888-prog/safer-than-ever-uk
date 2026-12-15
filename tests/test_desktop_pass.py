#!/usr/bin/env python3
"""Desktop pass: real aspect ratios, one mute control, scroll autoplay, tap to pause."""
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
TALL = 'stories/2026-12-15-police-are-investigating-after-reports-of-three-gu-61794b.html'
WIDE = 'stories/2026-12-14-four-gang-members-convicted-over-channel-small-boa-dd382e.html'
SQUARE = 'stories/2024-02-05-urgent-appeal-can-you-help-police-locate-abdul-eze-2cf35d.html'

PROBE = r'''
const puppeteer = require(process.env.PUPPETEER);
const [chrome, origin] = process.argv.slice(1);
const pages = JSON.parse(process.env.PAGES);
function err(iw, ih, w, h) {
  if (!iw || !ih || h < 8) return null;
  return Math.abs((w / h) - (iw / ih)) / (iw / ih);
}
(async () => {
  const b = await puppeteer.launch({executablePath: chrome, headless: 'new', args: ['--no-sandbox']});
  const out = {aspect: [], mute: null, scroll: {}, tap: null};
  const p = await b.newPage();
  for (const [name, path, w, h, dpr] of pages) {
    await p.setViewport({width: w, height: h, deviceScaleFactor: dpr});
    await p.goto(origin + '/' + path, {waitUntil: 'domcontentloaded', timeout: 30000});
    await p.waitForSelector('#stage video, #stage img.poster', {timeout: 8000}).catch(() => {});
    await new Promise(r => setTimeout(r, 1200));
    out.aspect.push(await p.evaluate((name) => {
      const slot = document.querySelector('#stage .vslot');
      const img = slot && slot.querySelector('img.poster');
      const video = slot && slot.querySelector('video');
      function row(el) {
        if (!el) return null;
        const r = el.getBoundingClientRect();
        const iw = el.videoWidth || el.naturalWidth || 0;
        const ih = el.videoHeight || el.naturalHeight || 0;
        if (!iw || !ih || r.height < 8) return {skip: true, fit: getComputedStyle(el).objectFit};
        const er = Math.abs((r.width / r.height) - (iw / ih)) / (iw / ih);
        return {err: er, fit: getComputedStyle(el).objectFit, box: Math.round(r.width) + 'x' + Math.round(r.height), nat: iw + 'x' + ih};
      }
      const thumbs = [...document.querySelectorAll('.rel-still img')].slice(0, 3).map(row).filter(Boolean);
      return {name, poster: row(img), video: row(video), thumbs, ar: slot && getComputedStyle(slot).getPropertyValue('--ar').trim()};
    }, name));
  }
  await p.setViewport({width: 1280, height: 800});
  await p.goto(origin + '/' + pages[0][1], {waitUntil: 'domcontentloaded'});
  out.mute = await p.evaluate(() => {
    const slots = [...document.querySelectorAll('.vslot')];
    return slots.map(slot => ({
      n: slot.querySelectorAll('.mutebtn').length,
      controls: [...slot.querySelectorAll('video')].some(v => v.controls),
      label: (slot.querySelector('.mute-label') || {}).textContent || '',
      icon: !!slot.querySelector('.mutebtn svg'),
    }));
  });
  await p.setViewport({width: 390, height: 844, isMobile: true, hasTouch: true});
  await p.goto(origin + '/videos.html', {waitUntil: 'domcontentloaded', timeout: 30000});
  await new Promise(r => setTimeout(r, 400));
  out.scroll.mobile = await p.evaluate(async () => {
    const slots = [...document.querySelectorAll('.vslot')];
    const target = slots[2] || slots[1];
    if (!target) return {missing: true};
    target.scrollIntoView({block: 'center'});
    window.dispatchEvent(new Event('scroll'));
    const start = performance.now();
    let video = null;
    while (performance.now() - start < 8000) {
      video = target.querySelector('video');
      if (video && video.readyState >= 2 && !video.paused) break;
      await new Promise(r => setTimeout(r, 150));
    }
    const playing = !!(video && !video.paused && video.readyState >= 2);
    const ios = video ? {muted: video.muted, playsInline: video.playsInline, attr: video.hasAttribute('playsinline')} : null;
    target.scrollIntoView({block: 'end'});
    window.scrollBy(0, 900);
    window.dispatchEvent(new Event('scroll'));
    await new Promise(r => setTimeout(r, 400));
    return {playing, pausedAfter: !!(video && video.paused), ios, hold: target.getAttribute('data-hold')};
  });
  await p.setViewport({width: 1366, height: 768});
  await p.goto(origin + '/videos.html', {waitUntil: 'domcontentloaded', timeout: 30000});
  await new Promise(r => setTimeout(r, 300));
  out.scroll.desktop = await p.evaluate(async () => {
    const target = [...document.querySelectorAll('.vslot[data-xsrc]')][3];
    if (!target) return {missing: true};
    target.scrollIntoView({block: 'center'});
    window.dispatchEvent(new Event('scroll'));
    const start = performance.now();
    let video = null;
    while (performance.now() - start < 8000) {
      video = target.querySelector('video');
      if (video && video.readyState >= 2 && !video.paused) break;
      await new Promise(r => setTimeout(r, 150));
    }
    return {playing: !!(video && !video.paused)};
  });
  await p.setViewport({width: 1280, height: 800});
  await p.goto(origin + '/' + pages[0][1], {waitUntil: 'load', timeout: 30000});
  await p.waitForSelector('#stage video', {timeout: 8000});
  await new Promise(r => setTimeout(r, 500));
  out.tap = await p.evaluate(async () => {
    const slot = document.querySelector('#stage .vslot');
    const video = slot.querySelector('video');
    const hit = slot.querySelector('.hit');
    if (video.paused) { try { await video.play(); } catch (e) {} }
    const before = !video.paused;
    hit.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, clientX: 40, clientY: 40, pointerId: 1}));
    hit.dispatchEvent(new PointerEvent('pointerup', {bubbles: true, clientX: 42, clientY: 41, pointerId: 1}));
    const paused = video.paused && slot.getAttribute('data-hold') === '1';
    window.dispatchEvent(new Event('scroll'));
    await new Promise(r => setTimeout(r, 200));
    const held = video.paused && slot.getAttribute('data-hold') === '1';
    hit.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, clientX: 40, clientY: 40, pointerId: 1}));
    hit.dispatchEvent(new PointerEvent('pointerup', {bubbles: true, clientX: 41, clientY: 40, pointerId: 1}));
    return {before, paused, held, resumed: !video.paused && !slot.getAttribute('data-hold'), one: slot.querySelectorAll('.mutebtn').length};
  });
  console.log(JSON.stringify(out));
  await b.close();
})().catch(err => { console.error(err); process.exit(1); });
'''


class DesktopPass(unittest.TestCase):
    def test_aspect_mute_scroll_and_tap(self):
        pptr = os.environ.get('PUPPETEER')
        if not pptr and Path('/tmp/node_modules/puppeteer-core/package.json').exists():
            pptr = '/tmp/node_modules/puppeteer-core'
        if not (CHROME and NODE and pptr):
            self.skipTest('chrome and puppeteer-core are required')
        html = (ROOT / TALL).read_text(encoding='utf-8')
        self.assertEqual(html.count('class="mutebtn"'), 1)
        self.assertNotIn('controls playsinline', html)
        self.assertIn('class="hit"', html)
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
            env['PAGES'] = json.dumps([
                ['9:16', TALL, 1440, 900, 1],
                ['16:9', WIDE, 1366, 768, 1],
                ['1:1', SQUARE, 1920, 1080, 2],
            ])
            proc = subprocess.run(
                [NODE, '-e', PROBE, CHROME, f'http://127.0.0.1:{port}'],
                cwd=str(ROOT), env=env, text=True, capture_output=True, timeout=90,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:] + proc.stdout[-800:])
            data = json.loads(proc.stdout.strip().splitlines()[-1])
        finally:
            httpd.shutdown()
        for row in data['aspect']:
            if row['video'] and not row['video'].get('skip'):
                self.assertLess(row['video']['err'], 0.01, row)
                self.assertEqual(row['video']['fit'], 'contain', row)
            if row['poster'] and not row['poster'].get('skip') and row['poster']['fit'] != 'cover':
                self.assertLess(row['poster']['err'], 0.01, row)
                self.assertIn(row['poster']['fit'], ('contain', 'none'), row)
            for thumb in row['thumbs']:
                if thumb.get('skip'):
                    continue
                self.assertLess(thumb['err'], 0.01, row)
        for slot in data['mute']:
            self.assertEqual(slot['n'], 1, slot)
            self.assertFalse(slot['controls'], slot)
            self.assertTrue(slot['icon'], slot)
            self.assertTrue(slot['label'], slot)
        self.assertTrue(data['scroll']['mobile']['playing'], data['scroll'])
        self.assertTrue(data['scroll']['mobile']['pausedAfter'], data['scroll'])
        ios = data['scroll']['mobile']['ios']
        self.assertTrue(ios['muted'] and ios['playsInline'] and ios['attr'], ios)
        self.assertTrue(data['scroll']['desktop']['playing'], data['scroll'])
        tap = data['tap']
        self.assertTrue(tap['before'], tap)
        self.assertTrue(tap['paused'], tap)
        self.assertTrue(tap['held'], tap)
        self.assertTrue(tap['resumed'], tap)
        self.assertEqual(tap['one'], 1, tap)


if __name__ == '__main__':
    unittest.main()
