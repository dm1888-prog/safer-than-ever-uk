"""End-to-end run: gather -> link-mine -> cluster -> decide -> embed-check -> dedupe -> stage."""
import datetime as dt
import json, time
from pathlib import Path

from . import net, linkmine, embedcheck, schema, judge
from .adapters import x as xad, youtube, bluesky, dailymotion, reddit, newsroom
from .dedupe import ArchiveIndex, cluster_run
from .score import decide
from .sources import BLUESKY_QUERIES, BLUESKY_HANDLES, DAILYMOTION_QUERIES, BING_NEWS_QUERIES, SUBREDDITS
from . import events

from . import paths
ROOT = paths.TOOL


def gather(hours=72, x_inbox=None, sources=('x', 'youtube', 'bluesky', 'dailymotion', 'reddit', 'met', 'linkmine', 'feeds'),
           now=None, log=print, limits=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    limits = limits or {}
    since = now - dt.timedelta(hours=hours)
    since_iso = since.strftime('%Y-%m-%dT%H:%M:%SZ')
    # R6 historical mode: 'now' in the past -> a time-shifted window [now-hours, now] that never overlapped tuning
    historical = (dt.datetime.now(dt.timezone.utc) - now).total_seconds() > 1800
    until_iso = now.strftime('%Y-%m-%dT%H:%M:%SZ') if historical else None
    until_ts = now.timestamp() if historical else None
    cands, links, status, timing = [], [], {}, {}

    def stamp(name, t0):
        timing[name] = round(time.time() - t0, 1)

    if 'x' in sources and x_inbox and Path(x_inbox).exists():
        t0 = time.time()
        xs = xad.load_inbox(x_inbox)
        cands += xs
        for c in xs:   # X posts that link out to TikTok / YouTube clips
            for u in c.links:
                if 'twitter.com' not in u and 'x.com' not in u:
                    links.append({'url': u, 'context': c.text, 'via': c.url, 'created_at': c.created_at, 'query': 'x-link:' + c.query_id})
        status['x'] = {'posts': len(xs)}
        stamp('x', t0); log(f'x: {len(xs)} posts from inbox')
    if 'youtube' in sources:
        t0 = time.time()
        ys, st = youtube.fetch()
        ys = [c for c in ys if (c.created_at or '') >= since_iso]
        cands += ys; status['youtube'] = st; stamp('youtube', t0); log(f'youtube: {len(ys)} recent videos')
    if 'bluesky' in sources:
        t0 = time.time()
        bs, bl, st = bluesky.fetch(limits.get('bluesky_queries', BLUESKY_QUERIES), since_iso, until_iso)
        ba, bal, st2 = bluesky.fetch_authors(BLUESKY_HANDLES, since_iso, until_iso)
        seen_b = {c.key for c in bs}
        bs += [c for c in ba if c.key not in seen_b]; bl += bal; st.update({'author:' + k: v for k, v in st2.items()})
        cands += bs; links += [dict(l, query='bsky-link') for l in bl]; status['bluesky'] = st
        stamp('bluesky', t0); log(f'bluesky: {len(bs)} video posts, {len(bl)} links')
    if 'dailymotion' in sources:
        t0 = time.time()
        ds, st = dailymotion.fetch(DAILYMOTION_QUERIES, since.timestamp(), until_ts)
        du, st2 = dailymotion.fetch_users(dailymotion.DM_USERS, since.timestamp(), until_ts)
        seen = {c.key for c in du}
        ds = du + [c for c in ds if c.key not in seen]
        st.update(st2)
        cands += ds; status['dailymotion'] = st; stamp('dailymotion', t0); log(f'dailymotion: {len(ds)}')
    if 'reddit' in sources:
        t0 = time.time()
        status['reddit_official'] = reddit.probe_official()
        rs, rl, st = reddit.fetch_arctic(limits.get('subreddits', SUBREDDITS), since.timestamp(), until_ts)
        cands += rs; links += [dict(l, query='reddit-link') for l in rl]; status['reddit_arcticshift'] = st
        stamp('reddit', t0); log(f'reddit: {len(rs)} native videos, {len(rl)} video links')
    if 'met' in sources:
        t0 = time.time()
        ms, st = newsroom.fetch()
        ms = [c for c in ms if (c.created_at or '') >= since_iso]
        cands += ms; status['met'] = st; stamp('met', t0); log(f'met newsroom: {len(ms)}')
    arts = []
    if 'linkmine' in sources:
        t0 = time.time()
        a, st = linkmine.bing_news(limits.get('bing_queries', BING_NEWS_QUERIES)); arts += a; status['bing'] = st
        stamp('bing', t0)
    if 'feeds' in sources:
        t0 = time.time()
        a, st = linkmine.feed_articles(paths.FEEDS); arts += a; status['feeds'] = st
        stamp('feeds', t0)
    if arts:
        t0 = time.time()
        arts = [a for a in arts if not a.get('published') or (a['published'] >= since_iso and (not until_iso or a['published'] <= until_iso))]
        ml, fetched = linkmine.mine_articles(arts, max_fetch=limits.get('max_articles', 80))
        links += ml
        status['articles'] = {'candidates': len(arts), 'fetched': fetched, 'embeds': len(ml)}
        stamp('articles', t0); log(f'articles: {len(arts)} recent, fetched {fetched}, {len(ml)} embedded clips')
    if links:
        t0 = time.time()
        known = {c.key for c in cands}
        hs = linkmine.hydrate(links, known, max_items=limits.get('max_hydrate', 200))
        cands += hs; status['linkmine'] = {'links': len(links), 'hydrated': len(hs)}
        stamp('hydrate', t0); log(f'linkmine: {len(links)} links -> {len(hs)} hydrated clips')
    if until_iso:   # drop anything posted after the simulated 'now'
        n0 = len(cands)
        cands = [c for c in cands if not c.created_at or c.created_at <= until_iso]
        status['historical'] = {'until': until_iso, 'dropped_after_until': n0 - len(cands)}
    return cands, status, timing


def process(cands, index, now=None, cfg=None, check_embeds=True, log=print, verdicts=None, cluster_events=True):
    now = now or dt.datetime.now(dt.timezone.utc)
    clusters = cluster_run(cands)
    rows, decisions = [], []
    for g in clusters:
        lead = g[0]
        if len(g) > 1:
            lead.extra['also_seen_at'] = [c.url for c in g[1:] if c.url != lead.url][:6]
            # merge context: other copies may carry the place name
            lead.extra['context'] = ' '.join(filter(None, [lead.extra.get('context', '')] + [c.text for c in g[1:]]))[:1500]
        d = decide(lead, now, cfg, index)
        if verdicts:
            from .score import DEFAULTS
            d = judge.apply(lead, d, verdicts, dict(DEFAULTS, **(cfg or {}))['uk_min'])
        emb = None
        if d.status == 'accept' and check_embeds:
            emb = embedcheck.check(lead)
            if not emb[0]:
                d.status, d.reasons = 'reject', d.reasons + ['embed failed: ' + str(emb[4])]
            else:
                kind, detail = index.check(lead)   # media ids may have been hydrated by the embed check
                if kind in ('duplicate', 'repost'):
                    d.status, d.reasons = 'reject', d.reasons + [f'{kind}: {detail}']
        decisions.append((lead, d, g))
        if d.status == 'accept':
            rec = schema.to_record(lead, d, emb or (True, None, lead.platform, lead.platform, 'not checked'), now)
            errs = schema.validate(rec)
            if errs:
                d.status, d.reasons = 'reject', d.reasons + ['schema: ' + ','.join(errs)]
                continue
            rows.append(rec)
            index.add_record(rec)   # in-run dedupe for later clusters
    if cluster_events and rows:
        rows, merges = events.cluster_records(rows)
        merged = {alt for _, alt in merges}
        for lead, d, g in decisions:
            pass
        log(f'events: {len(merges)} same-incident uploads folded into {len({p for p, _ in merges})} records')
    return rows, decisions
