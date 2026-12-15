"""Bluesky public AppView search (api.bsky.app; public.api.bsky.app returned 403 from this box).
Native video posts become candidates; posts linking to news articles / YouTube / TikTok / X
feed the link miner."""
from urllib.parse import quote

from .. import net
from ..model import Candidate


def post_url(p):
    rkey = p['uri'].rsplit('/', 1)[-1]
    return f"https://bsky.app/profile/{p['author']['handle']}/post/{rkey}", rkey


def parse_search(doc, query_id=''):
    cands, links = [], []
    for p in doc.get('posts') or []:
        e = p.get('embed') or {}
        t = e.get('$type', '')
        media = e.get('media') or {}
        video = e if 'video' in t else (media if 'video' in (media.get('$type') or '') else None)
        ext = e.get('external') or media.get('external') or {}
        url, rkey = post_url(p)
        rec = p.get('record') or {}
        text = rec.get('text') or ''
        facets = [f2.get('uri') for f in rec.get('facets') or [] for f2 in f.get('features') or [] if f2.get('uri')]
        out_links = [x for x in facets + [ext.get('uri')] if x]
        if video:
            cands.append(Candidate(
                platform='bluesky', native_id=rkey, url=url, text=text, created_at=rec.get('createdAt') or p.get('indexedAt'),
                adapter='bluesky-search', query_id=query_id, author_handle=p['author']['handle'],
                author_name=p['author'].get('displayName') or '', has_video=True, poster=video.get('thumbnail') or '',
                links=out_links, lang=','.join(rec.get('langs') or []),
                extra={'did': p['author']['did'], 'uri': p['uri'], 'labels': [l.get('val') for l in p.get('labels') or []]}))
        for lk in out_links:
            links.append({'url': lk, 'context': (text + ' ' + (ext.get('title') or '') + ' ' + (ext.get('description') or '')).strip(),
                          'via': url, 'created_at': rec.get('createdAt'), 'author': p['author']['handle']})
    return cands, links


def fetch(queries, since_iso, until_iso=None):
    cands, links, status = [], [], {}
    for q in queries:
        r = net.get(f'https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?q={quote(q)}&sort=latest&limit=100&since={quote(since_iso)}&lang=en' + (f'&until={quote(until_iso)}' if until_iso else ''))
        status[q] = r.status
        if r.ok:
            c, l = parse_search(r.json(), 'bsky:' + q)
            cands += c; links += l
    return cands, links, status


def fetch_authors(handles, since_iso, until_iso=None):
    """R6: video posts from UK police / press accounts on Bluesky (getAuthorFeed, filter=posts_with_video).
    handles: {handle: kind} with kind 'official' or 'news'."""
    cands, links, status = [], [], {}
    for h, kind in handles.items():
        r = net.get(f'https://api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor={quote(h)}&filter=posts_with_video&limit=50')
        status[h] = r.status
        if not r.ok:
            continue
        posts = [it['post'] for it in r.json().get('feed') or [] if not it.get('reason')]   # skip reposts
        c, l = parse_search({'posts': posts}, 'bsky-author:' + h)
        for x in c:
            if (x.created_at or '') < since_iso or (until_iso and (x.created_at or '') > until_iso):
                continue
            x.adapter = 'bluesky-author'
            x.official = kind == 'official'
            x.channel_prior = 1.0 if kind == 'official' else 0.3
            x.extra['kind'] = kind
            cands.append(x)
        links += l
    return cands, links, status
