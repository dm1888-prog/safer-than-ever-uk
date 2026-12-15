"""Reddit.

1. Official public endpoints (www/old .json and .rss) are tried first, politely, and the
   status is recorded. From this box they return 403 (JSON) and 429 (RSS) - a block we do
   not try to get around.
2. Sanctioned alternative: Arctic Shift (arctic-shift.photon-reddit.com), a public research
   archive that ingests Reddit in near real time. We only read post metadata from it and
   always link and embed the official reddit.com permalink.
"""
import datetime as dt
import time

from .. import net
from ..model import Candidate
from ..ids import canonical
from ..sources import UK_SUBS

VIDEO_DOMAINS = ('v.redd.it', 'youtube.com', 'youtu.be', 'streamable.com', 'x.com', 'twitter.com', 'tiktok.com', 'dailymotion.com', 'vm.tiktok.com')


def probe_official(sub='unitedkingdom'):
    out = {}
    for u in (f'https://www.reddit.com/r/{sub}/new.json?limit=5', f'https://www.reddit.com/r/{sub}/new/.rss'):
        out[u] = net.get(u, tries=1).status
    return out


def parse_posts(posts, query_id=''):
    cands, links = [], []
    for p in posts:
        if p.get('over_18') or p.get('removed_by_category') or p.get('spoiler'):
            continue
        dom = (p.get('domain') or '').lower()
        permalink = 'https://www.reddit.com' + (p.get('permalink') or '')
        created = dt.datetime.fromtimestamp(int(p.get('created_utc') or 0), dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        sub = p.get('subreddit') or ''
        text = (p.get('title') or '') + ('\n' + p['selftext'] if p.get('selftext') else '')
        prior = 1.0 if sub.lower() in UK_SUBS else 0.0
        native = bool(p.get('is_video')) or dom == 'v.redd.it'
        if native:
            rv = ((p.get('media') or {}).get('reddit_video') or (p.get('secure_media') or {}).get('reddit_video') or {})
            cands.append(Candidate(
                platform='reddit', native_id=p['id'], url=permalink, text=text, created_at=created, adapter='reddit-arcticshift',
                query_id=query_id or 'r/' + sub, author_handle=p.get('author') or '', author_name='r/' + sub, has_video=True,
                duration_s=rv.get('duration'), poster=(p.get('thumbnail') if (p.get('thumbnail') or '').startswith('http') else ''),
                channel_prior=prior, extra={'subreddit': sub, 'flair': p.get('link_flair_text'), 'score': p.get('score')}))
        elif any(d in dom for d in VIDEO_DOMAINS) or canonical(p.get('url') or '')[0]:
            links.append({'url': p.get('url'), 'context': text + f' (posted in r/{sub})', 'via': permalink, 'created_at': created,
                          'author': p.get('author'), 'prior': prior})
    return cands, links


def fetch_arctic(subs, since_epoch, until_epoch=None):
    cands, links, status = [], [], {}
    for s in subs:
        url = f'https://arctic-shift.photon-reddit.com/api/posts/search?subreddit={s}&after={int(since_epoch)}&limit=100&sort=desc' + (f'&before={int(until_epoch)}' if until_epoch else '')
        r = net.get(url, timeout=40)
        if r.status == 422:          # 'Timeout. Maybe slow down a bit' - back off once, as asked
            time.sleep(8)
            r = net.get(url, timeout=40)
        status[s] = r.status
        if r.ok:
            try:
                c, l = parse_posts(r.json().get('data') or [], 'r/' + s)
            except ValueError:
                status[s] = 'bad-json'; continue
            cands += c; links += l
    return cands, links, status
