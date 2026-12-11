#!/usr/bin/env python3
"""Safer Than Ever UK - verified case-photo enrichment.

For each story, fetch its real source pages (politely, concurrently) and read the publisher's own
og:image / twitter:image / JSON-LD article image. Nothing is generated; only https URLs from the
story's own verified source pages are kept. Generic site logos / default social cards are filtered,
and any image URL repeated across >2 unrelated stories is stripped as a sitewide default.

  python3 enrich_photos.py                  # Dec 2026 + 2026 first, then the rest, ~4 min budget
  python3 enrich_photos.py --budget 120 --refresh
"""
import json, re, sys, time, html, argparse, threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; SaferThanEverUK-archive/1.0; +https://dm1888-prog.github.io/safer-than-ever-uk/)',
      'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-GB,en;q=0.8'}
GENERIC = re.compile(r'(logo|favicon|apple-touch|sprite|placeholder|default[-_]?(image|share|social|og)?|fallback|blank\.|spacer|'
                     r'/icons?/|crest|coat[-_]of[-_]arms|branding|brand[-_]|social[-_]?(card|share)|share[-_]?image|og[-_]default|'
                     r'bbc_news_logo|news/1024/branded|cps-logo|govuk|gov\.uk/assets|judiciary.*(logo|header)|mynewsdesk.*logo|'
                     r'site[-_]image|generic|no[-_]image|missing|avatar|gravatar|\.svg($|\?)|\.ico($|\?)|\.gif($|\?))', re.I)
PAGE_DEFAULT_HOSTS = ('www.cps.gov.uk', 'cps.gov.uk', 'www.judiciary.scot', 'judiciary.scot', 'www.judiciary.uk')  # sites whose og:image is always the crest
lock = threading.Lock(); last_hit = {}

def polite(host):
    with lock:
        wait = 0.6 - (time.time() - last_hit.get(host, 0))
        last_hit[host] = time.time() + max(wait, 0)
    if wait > 0: time.sleep(wait)

def meta_images(page, base):
    out = []
    for m in re.finditer(r'<meta\b[^>]*>', page, re.I):
        tag = m.group(0)
        p = re.search(r'(?:property|name|itemprop)\s*=\s*["\']([^"\']+)', tag, re.I)
        v = re.search(r'content\s*=\s*["\']([^"\']+)', tag, re.I)
        if not (p and v): continue
        k = p.group(1).lower()
        if k in ('og:image', 'og:image:secure_url', 'og:image:url', 'twitter:image', 'twitter:image:src', 'image'):
            out.append(('meta:' + k, html.unescape(v.group(1).strip())))
    alt = None
    for m in re.finditer(r'<meta\b[^>]*(?:og:image:alt|twitter:image:alt)[^>]*>', page, re.I):
        v = re.search(r'content\s*=\s*["\']([^"\']+)', m.group(0), re.I)
        if v: alt = html.unescape(v.group(1)).strip(); break
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)<\/script>', page, re.I | re.S):
        try: data = json.loads(m.group(1).strip())
        except Exception: continue
        stack = [data]
        while stack:
            d = stack.pop()
            if isinstance(d, list): stack.extend(d); continue
            if not isinstance(d, dict): continue
            if d.get('@type') in ('NewsArticle', 'Article', 'ReportageNewsArticle', 'WebPage', 'BlogPosting') and d.get('image'):
                im = d['image']; im = im[0] if isinstance(im, list) and im else im
                if isinstance(im, dict): im = im.get('url') or im.get('contentUrl')
                if isinstance(im, str): out.append(('jsonld', im))
            stack.extend(v for v in d.values() if isinstance(v, (dict, list)))
    res = []
    for kind, u in out:
        u = urljoin(base, u)
        if u.startswith('//'): u = 'https:' + u
        res.append((kind, u))
    return res, alt

def good(u):
    if not u.startswith('https://') or len(u) > 1000: return False
    if GENERIC.search(u): return False
    m = re.search(r'[?&](w|width)=(\d+)', u)
    if m and int(m.group(2)) < 200: return False
    return True

def fetch_story(i, session, timeout=12):
    for s in sorted(i.get('sources', []), key=lambda s: urlparse(s['url']).netloc in PAGE_DEFAULT_HOSTS):
        url = s['url']; host = urlparse(url).netloc
        if host in PAGE_DEFAULT_HOSTS: continue
        polite(host)
        try:
            r = session.get(url, headers=UA, timeout=timeout)
            if r.status_code != 200 or 'html' not in r.headers.get('content-type', ''): continue
            imgs, alt = meta_images(r.text[:400000], r.url)
        except Exception:
            continue
        for kind, u in imgs:
            if good(u):
                return {'image_url': u, 'image_source': url, 'image_publisher': s.get('publisher', ''), 'image_alt': alt or i.get('title', ''), 'kind': kind}
    return None

def enrich(incidents, only_missing=True, max_items=None, budget_s=240, workers=12, log=print):
    t0 = time.time()
    todo = [i for i in incidents if not (only_missing and (i.get('image_url') or i.get('image_checked')))]
    todo.sort(key=lambda i: (i['date'] >= '2026-12-01', i['date'][:4] == '2026', i['date']), reverse=True)
    if max_items: todo = todo[:max_items]
    session = requests.Session(); found = {}; done = 0
    with ThreadPoolExecutor(workers) as ex:
        futs = {}
        it = iter(todo)
        def submit():
            try: i = next(it)
            except StopIteration: return False
            futs[ex.submit(fetch_story, i, session)] = i; return True
        for _ in range(workers * 2): submit()
        while futs:
            for f in as_completed(list(futs)):
                i = futs.pop(f); done += 1
                try: r = f.result()
                except Exception: r = None
                i['image_checked'] = True
                if r: found[i['id']] = r
                if time.time() - t0 < budget_s: submit()
                break
    for i in incidents:
        if i['id'] in found:
            r = found[i['id']]
            i['image_url'], i['image_source'], i['image_alt'] = r['image_url'], r['image_source'], r['image_alt'][:200]
            i['image_publisher'] = r['image_publisher']
    stripped = strip_repeats(incidents, log)
    log(f'photos: checked {done} stories in {time.time()-t0:.0f}s, found {len(found)}, stripped {stripped} generic repeats')
    return found

def strip_repeats(incidents, log=print):
    def key(u): return re.sub(r'[?#].*$', '', u)
    cnt = Counter(key(i['image_url']) for i in incidents if i.get('image_url'))
    bad = {u for u, n in cnt.items() if n > 2}
    for u in sorted(bad, key=lambda u: -cnt[u])[:15]: log(f'  generic (x{cnt[u]}): {u[:120]}')
    n = 0
    for i in incidents:
        if i.get('image_url') and (key(i['image_url']) in bad or GENERIC.search(i['image_url'])):
            for k in ('image_url', 'image_source', 'image_alt', 'image_publisher'): i.pop(k, None)
            n += 1
    return n

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--budget', type=int, default=240); ap.add_argument('--refresh', action='store_true')
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT)); from collect import save_incidents
    doc = json.loads((DATA / 'incidents.json').read_text())
    enrich(doc['incidents'], only_missing=not a.refresh, budget_s=a.budget)
    save_incidents(doc)
    inc = doc['incidents']
    print('with photo:', sum(1 for i in inc if i.get('image_url')), '/', len(inc), '| Dec 2026:', sum(1 for i in inc if i.get('image_url') and i['date'] >= '2026-12'), '/', sum(1 for i in inc if i['date'] >= '2026-12'))
