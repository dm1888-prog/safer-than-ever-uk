"""YouTube channel RSS (no key): youtube.com/feeds/videos.xml?channel_id=..."""
import xml.etree.ElementTree as ET

from .. import net
from ..model import Candidate
from ..sources import YOUTUBE_CHANNELS

NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015',
      'm': 'http://search.yahoo.com/mrss/'}


def parse_feed(xml, channel_name='', kind='news'):
    out = []
    root = ET.fromstring(xml)
    for e in root.findall('a:entry', NS):
        vid = e.findtext('yt:videoId', '', NS)
        title = e.findtext('a:title', '', NS)
        grp = e.find('m:group', NS)
        desc = grp.findtext('m:description', '', NS) if grp is not None else ''
        thumb = grp.find('m:thumbnail', NS) if grp is not None else None
        stats = grp.find('m:community/m:statistics', NS) if grp is not None else None
        link = e.find('a:link', NS)
        url = link.get('href') if link is not None else f'https://www.youtube.com/watch?v={vid}'
        out.append(Candidate(
            platform='youtube', native_id=vid, url=url, text=(title + '\n' + (desc or '')).strip(),
            created_at=e.findtext('a:published', '', NS), adapter='youtube-rss',
            query_id='yt:' + channel_name, author_handle=e.findtext('a:author/a:name', '', NS), author_name=channel_name,
            has_video=True, poster=thumb.get('url') if thumb is not None else '',
            channel_prior=1.0 if kind in ('official', 'aggregator') else 0.3, official=(kind == 'official'),
            extra={'kind': kind, 'views': int(stats.get('views')) if stats is not None and stats.get('views') else None,
                   'shorts': '/shorts/' in url, 'title': title}))
    return out


def fetch(channels=None):
    out, status = [], {}
    for cid, name, kind in channels or YOUTUBE_CHANNELS:
        r = net.get(f'https://www.youtube.com/feeds/videos.xml?channel_id={cid}')
        status[name] = r.status
        if r.ok:
            try:
                out += parse_feed(r.text, name, kind)
            except ET.ParseError:
                status[name] = 'parse-error'
    return out, status
