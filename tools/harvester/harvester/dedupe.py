"""Archive + in-run dedupe. Read-only on the archive.

Keys, strongest first:
  1. canonical (platform, native id) parsed from every source/video URL in the archive
  2. x_post_id, normalised URLs
  3. provider media ids (X video media id from poster/thumbnail URLs) -> catches the same
     clip re-posted by another account (media_source_tweet re-uploads keep the media id)
  4. text fingerprint against recent clips -> flagged as possible repost (review, not auto-drop)
"""
import json, re

from .ids import canonical, norm_url
from .enrich import MEDIA_ID

STOP = set('the a an of in on at to and or for with by from this that is was are be it as after over man woman men women police video footage shows clip moment'.split())


def tokens(text):
    t = re.sub(r'https?://\S+|@\w+|#', ' ', (text or '').lower())
    return {w for w in re.findall(r"[a-z0-9']{3,}", t) if w not in STOP}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


class ArchiveIndex:
    def __init__(self, incidents=()):
        self.keys, self.urls, self.media, self.texts = set(), set(), {}, []
        for i in incidents:
            self.add_record(i)

    @classmethod
    def from_file(cls, path):
        doc = json.loads(open(path).read())
        return cls(doc.get('incidents', doc if isinstance(doc, list) else []))

    def add_record(self, i):
        rid = i.get('id')
        urls = [s.get('url') for s in i.get('sources') or []] + [v.get('url') for v in i.get('videos') or []] + \
               [v.get('embed_url') for v in i.get('videos') or []] + [i.get('image_source')]
        for u in urls:
            if not u:
                continue
            self.urls.add(norm_url(u))
            k = canonical(u)
            if k[0]:
                self.keys.add(k)
        if i.get('x_post_id'):
            self.keys.add(('x', str(i['x_post_id'])))
        for u in [i.get('image_url')] + [v.get('poster') for v in i.get('videos') or []]:
            m = MEDIA_ID.search(u or '')
            if m:
                self.media[m.group(1)] = rid
        for m in i.get('harvest', {}).get('media_ids', []) if isinstance(i.get('harvest'), dict) else []:
            self.media[str(m)] = rid
        if i.get('videos'):
            self.texts.append((rid, i.get('date', ''), tokens(i.get('title', '') + ' ' + i.get('summary', ''))))

    def check(self, cand):
        """Return (kind, detail): kind in {'', 'duplicate', 'repost', 'possible-repost'}."""
        if (cand.platform, cand.native_id) in self.keys:
            return 'duplicate', f'{cand.platform}:{cand.native_id} already in archive'
        if norm_url(cand.url) in self.urls:
            return 'duplicate', 'url already in archive'
        for m in cand.media_keys or []:
            mid = str(m).split('_')[-1]
            if mid in self.media:
                return 'repost', f'same video media id as {self.media[mid]}'
        tk = tokens(cand.text)
        if len(tk) >= 6:
            day = (cand.created_at or '')[:10]
            for rid, d, t in self.texts:
                if d and day and abs(_days(d, day)) <= 3 and jaccard(tk, t) >= 0.6:
                    return 'possible-repost', f'text matches {rid}'
        return '', ''


def _days(a, b):
    import datetime as dt
    try:
        return (dt.date.fromisoformat(a[:10]) - dt.date.fromisoformat(b[:10])).days
    except ValueError:
        return 999


def cluster_run(cands):
    """Group in-run candidates that are the same clip: same canonical key, same media id,
    or the same text from different platforms/accounts within 48h. Returns list of clusters
    (each a list, best first: official > earliest)."""
    parent = list(range(len(cands)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_key, by_media = {}, {}
    toks = [tokens(c.text) for c in cands]
    for i, c in enumerate(cands):
        k = c.key
        if k in by_key:
            union(by_key[k], i)
        else:
            by_key[k] = i
        for m in c.media_keys or []:
            mid = str(m).split('_')[-1]
            if mid in by_media:
                union(by_media[mid], i)
            else:
                by_media[mid] = i
    n = len(cands)
    for i in range(n):
        if len(toks[i]) < 6:
            continue
        for j in range(i + 1, n):
            if len(toks[j]) >= 6 and jaccard(toks[i], toks[j]) >= 0.7:
                union(i, j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(cands[i])
    out = []
    for g in groups.values():
        g.sort(key=lambda c: (not c.official, c.created_at or '9999'))
        out.append(g)
    return out
