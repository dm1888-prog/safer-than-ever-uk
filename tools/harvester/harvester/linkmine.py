"""Cross-platform link mining.

Journalists, Reddit users and Bluesky news bots constantly point at the original clip
on X / TikTok / YouTube. We follow those pointers to the source post, then hydrate it
through the platform's own embed endpoint. That turns every UK news site, subreddit and
Bluesky feed into a discovery surface for clips we cannot search for directly (TikTok has
no public search; Reddit blocks this machine).
"""
import datetime as dt
import html as htmlmod
import json, re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote, urlparse, parse_qs, unquote

from . import net, enrich
from .ids import canonical, parse_iso, iso
from .model import Candidate

VIDEOISH = re.compile(r'\b(video|footage|cctv|moment|watch|filmed|caught on camera|dashcam|dash cam|bodycam|body-worn|clip|shocking scenes|captured|emerged)\b', re.I)
SHORTENERS = ('t.co', 'vm.tiktok.com', 'vt.tiktok.com', 'buff.ly', 'tinyurl.com', 'bit.ly', 'ow.ly', 'dlvr.it', 'trib.al', 'redd.it', 'flip.it', 'shorturl.at')
UK_NEWS_HOSTS = ('bbc.co.uk', 'bbc.com', 'theguardian.com', 'independent.co.uk', 'the-independent.com', 'standard.co.uk', 'mirror.co.uk',
                 'thesun.co.uk', 'dailymail.co.uk', 'express.co.uk', 'telegraph.co.uk', 'news.sky.com', 'itv.com', 'gbnews.com', 'lbc.co.uk',
                 'metro.co.uk', 'thetimes.com', 'thetimes.co.uk', 'channel4.com', 'stv.tv', 'mylondon.news', 'birminghammail.co.uk')


def uk_host(url):
    h = urlparse(url or '').netloc.lower()
    return h.endswith('.uk') or any(h.endswith(x) for x in UK_NEWS_HOSTS) or h.endswith('.news') or h.endswith('.scot') or h.endswith('.wales')


SKIP_HOSTS = ('reddit.com', 'redd.it', 'bsky.app', 'instagram.com', 'facebook.com', 'fb.watch', 'threads.net', 'gofundme.com', 'linktr.ee')


def _text(el, tag):
    x = el.find(tag)
    return (x.text or '').strip() if x is not None and x.text else ''


def parse_rss(xml):
    out = []
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return out
    for it in root.iter('item'):
        link = _text(it, 'link')
        if 'bing.com/news/apiclick' in link:
            link = parse_qs(urlparse(link).query).get('url', [link])[0]
        pub = _text(it, 'pubDate')
        try:
            pub = iso(parsedate_to_datetime(pub))
        except Exception:
            pub = ''
        out.append({'url': link, 'title': htmlmod.unescape(_text(it, 'title')),
                    'desc': htmlmod.unescape(re.sub('<[^>]+>', ' ', _text(it, 'description')))[:400], 'published': pub})
    return out


def bing_news(queries):
    arts, status = [], {}
    for q in queries:
        r = net.get(f'https://www.bing.com/news/search?q={quote(q)}&format=rss&setlang=en-GB&cc=GB&qft=sortbydate%3d%221%22')
        status[q] = r.status
        if r.ok:
            arts += [dict(a, query='bing:' + q) for a in parse_rss(r.text)]
    return arts, status


def feed_articles(feeds_path, uk_only=True):
    arts, status = [], {}
    feeds = json.loads(Path(feeds_path).read_text()).get('feeds', [])
    for f in feeds:
        if not f.get('enabled') or f.get('type') != 'rss':
            continue
        r = net.get(f['url'])
        status[f['id']] = r.status
        if r.ok:
            arts += [dict(a, query='feed:' + f['id'], publisher=f.get('publisher')) for a in parse_rss(r.text)]
    return arts, status


EMBED_PATTERNS = [
    re.compile(r'<blockquote[^>]*class="[^"]*twitter-tweet[^"]*"[^>]*>(.*?)</blockquote>', re.S | re.I),
    re.compile(r'<blockquote[^>]*class="[^"]*tiktok-embed[^"]*"[^>]*>', re.S | re.I),
]


def extract_embeds(html):
    """Return [(url, embedded_text)] for platform clips embedded in an article body."""
    found = {}
    for m in re.finditer(r'<blockquote[^>]*class="[^"]*twitter-tweet[^"]*"[^>]*>(.*?)</blockquote>', html, re.S | re.I):
        inner = m.group(1)
        for u in re.findall(r'href="(https?://(?:www\.|mobile\.)?(?:twitter|x)\.com/[^"]+/status/\d+)[^"]*"', inner):
            txt = re.sub(r'\s+', ' ', htmlmod.unescape(re.sub('<[^>]+>', ' ', inner.split('&mdash;')[0]))).strip()
            found.setdefault(canonical(u), (u, txt))
    for m in re.finditer(r'<blockquote[^>]*class="[^"]*tiktok-embed[^"]*"[^>]*cite="([^"]+)"', html, re.I):
        found.setdefault(canonical(m.group(1)), (m.group(1), ''))
    for m in re.finditer(r'data-video-id="(\d{15,22})"', html):
        u = f'https://www.tiktok.com/embed/v2/{m.group(1)}'
        found.setdefault(('tiktok', m.group(1)), (u, ''))
    for m in re.finditer(r'(?:src|data-src)="((?:https?:)?//(?:www\.)?youtube(?:-nocookie)?\.com/embed/[\w-]{11}[^"]*)"', html):
        u = m.group(1) if m.group(1).startswith('http') else 'https:' + m.group(1)
        found.setdefault(canonical(u), (u, ''))
    # Embeds rendered client-side often leave a JSON/escaped URL behind.
    for u in re.findall(r'https?:\\?/\\?/(?:www\.)?(?:twitter|x)\.com\\?/\w{1,20}\\?/status\\?/\d{10,25}', html):
        u = u.replace('\\/', '/')
        found.setdefault(canonical(u), (u, ''))
    for u in re.findall(r'https?://(?:www\.)?tiktok\.com/@[\w.-]+/video/\d{15,22}', html):
        found.setdefault(canonical(u), (u, ''))
    return [v for k, v in found.items() if k[0]]


def article_meta(html):
    og = dict(re.findall(r'<meta[^>]+property="(og:[a-z:_]+)"[^>]+content="([^"]*)"', html))
    pub = re.search(r'"datePublished"\s*:\s*"([^"]+)"', html) or re.search(r'article:published_time"[^>]+content="([^"]+)"', html)
    return {'title': htmlmod.unescape(og.get('og:title', '')), 'desc': htmlmod.unescape(og.get('og:description', '')),
            'site': og.get('og:site_name', ''), 'published': pub.group(1) if pub else ''}


def mine_articles(arts, max_fetch=60, seen=None):
    """Fetch video-ish articles and pull out the original clips they embed."""
    seen = seen if seen is not None else set()
    links, fetched = [], 0
    for a in arts:
        u = a.get('url') or ''
        if not u or u in seen or not uk_host(u) or not VIDEOISH.search(a.get('title', '') + ' ' + a.get('desc', '')):
            continue
        seen.add(u)
        if fetched >= max_fetch:
            break
        fetched += 1
        r = net.get(u)
        if not r.ok:
            continue
        meta = article_meta(r.text)
        for eu, etxt in extract_embeds(r.text):
            links.append({'url': eu, 'embedded_text': etxt, 'context': (meta['title'] or a.get('title', '')) + '. ' + (meta['desc'] or a.get('desc', '')),
                          'via': r.url, 'via_publisher': meta['site'] or a.get('publisher', ''), 'created_at': a.get('published') or meta['published'],
                          'query': a.get('query', '')})
    return links, fetched


def hydrate(links, known_keys=frozenset(), max_items=150):
    """Turn link records into Candidates on the clip's native platform using embed endpoints."""
    out, done = [], set(known_keys)
    for lk in links:
        if len(out) >= max_items:
            break
        url = lk.get('url') or ''
        host = urlparse(url).netloc.lower().replace('www.', '')
        if any(h in host for h in SKIP_HOSTS):
            continue
        if host in SHORTENERS or host.endswith('.tiktok.com') and not canonical(url)[0]:
            url = enrich.resolve_redirect(url) or url
        plat, nid = canonical(url)
        if not plat:
            # A news article posted on Bluesky/Reddit: mine it one hop further.
            if host and uk_host(url) and VIDEOISH.search(lk.get('context', '')) and lk.get('depth', 0) == 0:
                sub, _ = mine_articles([{'url': url, 'title': lk.get('context', ''), 'desc': '', 'published': lk.get('created_at', ''), 'query': lk.get('query', 'hop')}], max_fetch=1)
                for s in sub:
                    s['depth'] = 1
                    s['first_via'] = lk.get('via')
                out += hydrate(sub, done, max_items - len(out))
                done |= {c.key for c in out}
            continue
        key = f'{plat}:{nid}'
        if key in done:
            continue
        done.add(key)
        c = _hydrate_one(plat, nid, url, lk)
        if c:
            out.append(c)
    return out


def _hydrate_one(plat, nid, url, lk):
    ctx = lk.get('context', '')
    common = dict(adapter='linkmine', via=lk.get('via', ''), query_id=lk.get('query', '') or 'linkmine',
                  channel_prior=lk.get('prior', 0.0), extra={'context': ctx, 'via_publisher': lk.get('via_publisher', ''),
                                                             'embedded_text': lk.get('embedded_text', ''), 'first_via': lk.get('first_via', '')})
    if plat == 'x':
        d = enrich.x_syndication(nid)
        if not d.get('ok'):
            return None
        return Candidate(platform='x', native_id=nid, url=f"https://x.com/{d['handle']}/status/{nid}", text=d['text'],
                         created_at=parse_iso(d['created_at']) and iso(parse_iso(d['created_at'])) or enrich.time_from_id('x', nid),
                         author_handle=d['handle'], author_name=d['name'], has_video=d['has_video'], media_keys=d['media_ids'],
                         duration_s=d['duration_s'], poster=d['poster'], sensitive=d['sensitive'], lang=d.get('lang') or '',
                         **common)
    if plat == 'tiktok':
        d = enrich.tiktok_oembed(f'https://www.tiktok.com/@_/video/{nid}' if '/embed' in url or '@' not in url else url)
        if not d.get('ok'):
            return None
        return Candidate(platform='tiktok', native_id=nid, url=f"https://www.tiktok.com/@{d['author']}/video/{nid}", text=d['title'],
                         created_at=enrich.time_from_id('tiktok', nid), author_handle=d['author'], author_name=d['author_name'],
                         has_video=True, poster=d.get('poster', ''), **common)
    if plat == 'youtube':
        d = enrich.youtube_oembed(nid)
        if not d.get('ok'):
            return None
        c = Candidate(platform='youtube', native_id=nid, url=f'https://www.youtube.com/watch?v={nid}', text=d['title'],
                      created_at=lk.get('created_at') or '', author_handle=d['author'], author_name=d['author'], has_video=True, **common)
        c.extra['date_basis'] = 'linking post/article date (YouTube oEmbed has no upload date)'
        return c
    if plat == 'dailymotion':
        r = net.get(f'https://api.dailymotion.com/video/{nid}?fields=id,title,description,created_time,owner.screenname,owner.username,country,allow_embed,private,duration,thumbnail_480_url,url')
        if not r.ok:
            return None
        from .adapters.dailymotion import parse
        cs = parse({'list': [r.json()]}, lk.get('query', ''))
        for c in cs:
            c.adapter, c.via = 'linkmine', lk.get('via', '')
            c.extra.update(common['extra'])
        return cs[0] if cs else None
    return None
