"""Dailymotion public Data API (no key), country=gb filter, newest first."""
import datetime as dt
from urllib.parse import quote

from .. import net
from ..model import Candidate

FIELDS = 'id,title,description,created_time,owner.screenname,owner.username,country,allow_embed,private,duration,thumbnail_480_url,explicit,language,url'


def parse(doc, query_id=''):
    out = []
    for v in doc.get('list') or []:
        out.append(Candidate(
            platform='dailymotion', native_id=v['id'], url=v.get('url') or f"https://www.dailymotion.com/video/{v['id']}",
            text=((v.get('title') or '') + '\n' + (v.get('description') or '')).strip(),
            created_at=dt.datetime.fromtimestamp(v['created_time'], dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            adapter='dailymotion-api', query_id=query_id, author_handle=v.get('owner.username') or '',
            author_name=v.get('owner.screenname') or '', has_video=True, duration_s=v.get('duration'),
            poster=v.get('thumbnail_480_url') or '', lang=v.get('language') or '', sensitive=bool(v.get('explicit')),
            geo_country=(v.get('country') or '').upper() if (v.get('country') or '').upper() != 'GB' else '',
            channel_prior=0.25 if (v.get('country') or '').upper() == 'GB' else 0.0,
            extra={'allow_embed': v.get('allow_embed'), 'private': v.get('private')}))
    return out


def fetch(queries, since_ts, until_ts=None):
    out, status = [], {}
    for q in queries:
        r = net.get(f'https://api.dailymotion.com/videos?search={quote(q)}&country=gb&sort=recent&limit=50'
                    f'&created_after={int(since_ts)}&fields={FIELDS}' + (f'&created_before={int(until_ts)}' if until_ts else ''))
        status[q] = r.status
        if r.ok:
            out += parse(r.json(), 'dm:' + q)
    return out, status


# UK-only Dailymotion publishers (country=GB, local/regional newsrooms). prior 1.0 = everything they post is UK.
DM_USERS = {'uklocaltv': 1.0}


def fetch_users(users, since_ts, until_ts=None):
    out, status = [], {}
    for u, prior in users.items():
        r = net.get(f'https://api.dailymotion.com/user/{u}/videos?sort=recent&limit=100&created_after={int(since_ts)}&fields={FIELDS}' + (f'&created_before={int(until_ts)}' if until_ts else ''))
        status[u] = r.status
        if r.ok:
            cs = parse(r.json(), 'dm-user:' + u)
            for c in cs:
                c.channel_prior = prior
                c.extra['kind'] = 'news'
            out += cs
    return out, status
