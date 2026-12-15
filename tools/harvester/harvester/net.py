"""Polite HTTP client: one descriptive User-Agent, per-host pacing, small retry,
optional record/replay of responses for tests (fixtures) and an honest access log.

No proxies, no cookies beyond a consent flag for YouTube channel pages, no login.
"""
import hashlib, json, os, threading, time
from pathlib import Path
from urllib.parse import urlparse

import requests

UA = ('safer-than-ever-uk-harvester/0.1 (public static archive of UK safety video; '
      '+https://dm1888-prog.github.io/safer-than-ever-uk/)')
MIN_GAP_S = {'default': 1.0, 'api.bsky.app': 0.5, 'www.youtube.com': 0.4, 'cdn.syndication.twimg.com': 0.35,
             'publish.twitter.com': 0.35, 'arctic-shift.photon-reddit.com': 4.0, 'www.reddit.com': 3.0,
             'www.tiktok.com': 0.6, 'api.dailymotion.com': 0.5, 'www.bing.com': 1.5}

_last = {}
_lock = threading.Lock()
ACCESS_LOG = []          # (host, status, note) for the run report


class Resp:
    def __init__(self, status, text, url, headers=None):
        self.status, self.text, self.url, self.headers = status, text, url, headers or {}

    @property
    def ok(self):
        return 200 <= self.status < 300

    def json(self):
        return json.loads(self.text)


def _key(url):
    return hashlib.sha1(url.encode()).hexdigest()[:16]


def _pace(host):
    gap = MIN_GAP_S.get(host, MIN_GAP_S['default'])
    with _lock:
        wait = _last.get(host, 0) + gap - time.time()
        _last[host] = max(time.time(), _last.get(host, 0) + gap)
    if wait > 0:
        time.sleep(wait)


def get(url, timeout=20, headers=None, tries=2):
    """GET with pacing. HARVESTER_REPLAY=<dir> serves recorded fixtures only (no network).
    HARVESTER_RECORD=<dir> saves every response for later replay."""
    replay = os.environ.get('HARVESTER_REPLAY')
    if replay:
        p = Path(replay) / (_key(url) + '.json')
        if not p.exists():
            return Resp(599, '', url, {'x-replay': 'missing'})
        d = json.loads(p.read_text())
        return Resp(d['status'], d['text'], url)
    host = urlparse(url).netloc
    h = {'User-Agent': UA, 'Accept-Language': 'en-GB,en;q=0.8'}
    if headers:
        h.update(headers)
    last = None
    for n in range(tries):
        _pace(host)
        try:
            r = requests.get(url, headers=h, timeout=timeout, allow_redirects=True)
            last = Resp(r.status_code, r.text, r.url, dict(r.headers))
        except requests.RequestException as e:
            last = Resp(598, str(e)[:200], url)
        if last.status in (429, 500, 502, 503, 504, 598) and n + 1 < tries:
            time.sleep(3 * (n + 1))
            continue
        break
    ACCESS_LOG.append((host, last.status))
    rec = os.environ.get('HARVESTER_RECORD')
    if rec:
        Path(rec).mkdir(parents=True, exist_ok=True)
        (Path(rec) / (_key(url) + '.json')).write_text(json.dumps({'url': url, 'status': last.status, 'text': last.text}))
    return last


def access_summary():
    out = {}
    for host, st in ACCESS_LOG:
        d = out.setdefault(host, {})
        d[str(st)] = d.get(str(st), 0) + 1
    return out
