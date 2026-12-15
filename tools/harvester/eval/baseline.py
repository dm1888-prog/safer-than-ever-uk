"""The old pipeline, replicated as faithfully as the repo allows:
- reddit_collect.consider(): native/embeddable video + CRIME keyword regex + GORE skip
- collect.py geo(): a gazetteer place (or an official/newsroom account, which is how the
  x-police-video feed was scoped: 'police force and newsroom accounts, has:videos')
- URL-only dedupe, no freshness window, no embed probe.
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harvester import paths  # noqa: E402
sys.path.insert(0, str(paths.REPO))
import reddit_collect  # noqa: E402  (the site's own collector, imported read-only)
from harvester.ids import norm_url
from harvester.sources import OFFICIAL_X

NEWSROOMS = {'skynews', 'bbcnews', 'bbclondonnews', 'itvnews', 'lbc', 'telegraph', 'independent', 'daily_express', 'glasgow_times'}

GAZ = None


def _geo(text):
    global GAZ
    if GAZ is None:
        import json
        GAZ = json.loads((paths.GAZETTEER).read_text())
    for place in GAZ:
        if re.search(r'\b' + re.escape(place) + r'\b', text):
            return place
    return None


def old_accept(c, archive_urls=frozenset()):
    t = c.text or ''
    if c.has_video is False:
        return False
    if reddit_collect.GORE.search(t) or not reddit_collect.CRIME.search(t):
        return False
    if norm_url(c.url) in archive_urls:
        return False
    h = (c.author_handle or '').lower()
    return bool(_geo(t) or h in OFFICIAL_X or h in NEWSROOMS or c.channel_prior >= 1)
