"""Met Police Mynewsdesk newsroom videos (official, Tier 1). Titles are the uploaded file names,
so we keep them verbatim and let the classifier drop context-free ones like 'media cut.mp4'."""
import datetime as dt
import re
from zoneinfo import ZoneInfo

from .. import net
from ..model import Candidate

LIST = 'https://news.met.police.uk/videos'
LONDON = ZoneInfo('Europe/London')


def parse_list(html):
    seen, out = set(), []
    for m in re.finditer(r'<li[^>]*aria-labelledby="mediaPanelLabel(\d+)Video"(.*?)</li>', html, re.S):
        block = m.group(2)
        href = re.search(r'href="(https://news\.met\.police\.uk/videos/[^"?]+)', block)
        title = re.search(r'title="([^"]+)"', block)
        tags = re.findall(r'<span>([^<]{3,40})</span>', block)
        if href and href.group(1) not in seen:
            seen.add(href.group(1))
            out.append({'url': href.group(1), 'title': (title.group(1) if title else ''), 'tags': tags})
    return out


def parse_video_page(html):
    og = dict(re.findall(r'<meta property="(og:[a-z:]+)" content="([^"]*)"', html))
    t = re.search(r'datetime="(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)"', html)
    created = ''
    if t:
        local = dt.datetime.strptime(t.group(1), '%Y-%m-%d %H:%M:%S').replace(tzinfo=LONDON)
        created = local.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return {'title': og.get('og:title', ''), 'player': og.get('og:video', ''), 'poster': og.get('og:image', ''), 'created_at': created}


def clean_title(t):
    t = re.sub(r'\.+mp4$|\.mov$', '', t or '', flags=re.I)
    return re.sub(r'[_-]+', ' ', t).strip()


def fetch(limit=15, known=frozenset()):
    r = net.get(LIST)
    if not r.ok:
        return [], {'met-newsroom': r.status}
    out = []
    for item in parse_list(r.text)[:limit]:
        if item['url'].lower() in known:
            continue
        p = net.get(item['url'])
        if not p.ok:
            continue
        v = parse_video_page(p.text)
        title = clean_title(v['title'] or item['title'])
        out.append(Candidate(
            platform='mynewsdesk', native_id=item['url'].rsplit('/', 1)[-1], url=item['url'],
            text=f"{title}. Metropolitan Police video. {' '.join(item['tags'])}", created_at=v['created_at'],
            adapter='met-newsroom', query_id='met-newsroom', author_handle='metpoliceuk', author_name='Metropolitan Police',
            has_video=bool(v['player']), poster=v['poster'], channel_prior=1.0, official=True,
            extra={'player': v['player'], 'tags': item['tags'], 'raw_title': v['title']}))
    return out, {'met-newsroom': r.status}
