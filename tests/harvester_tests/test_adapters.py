"""Adapters against recorded public responses (tests/fixtures, captured 15 Dec 2026)."""
import json
from conftest import FIX
from harvester.adapters import x as xad, youtube, bluesky, dailymotion, reddit, newsroom
from harvester import linkmine
from harvester.ids import canonical


def test_x_bridge_response():
    doc = json.loads((FIX / 'x_search.json').read_text())
    cs = xad.parse_response(doc, 'knife')
    assert cs and all(c.platform == 'x' and c.native_id.isdigit() for c in cs)
    assert all(canonical(c.url) == ('x', c.native_id) for c in cs)
    assert all(c.created_at.endswith('Z') for c in cs)
    assert any(c.has_video for c in cs)
    assert all(c.query_id == 'knife' for c in cs)


def test_youtube_rss():
    cs = youtube.parse_feed((FIX / 'youtube_rss.xml').read_text(), 'Merseyside Police', 'official')
    assert len(cs) >= 5
    c = cs[0]
    assert c.platform == 'youtube' and len(c.native_id) == 11 and c.official and c.channel_prior == 1.0
    assert c.url.endswith(c.native_id) and c.created_at


def test_bluesky_search():
    out = bluesky.parse_search(json.loads((FIX / 'bsky_search.json').read_text()), 'dashcam')
    cs = out[0] if isinstance(out, tuple) else out
    for c in cs:
        assert c.platform == 'bluesky' and c.url.startswith('https://bsky.app/profile/')


def test_dailymotion():
    cs = dailymotion.parse(json.loads((FIX / 'dailymotion.json').read_text()), 'uklocaltv')
    assert cs and all(c.platform == 'dailymotion' and canonical(c.url) == ('dailymotion', c.native_id) for c in cs)


def test_arctic_shift_reddit():
    doc = json.loads((FIX / 'arctic_shift.json').read_text())
    out = reddit.parse_posts(doc.get('data', doc), 'UKDashCam')
    cs = out[0] if isinstance(out, tuple) else out
    assert isinstance(cs, list)
    for c in cs:
        assert c.platform == 'reddit' and c.created_at


def test_bing_rss_unwraps_apiclick():
    arts = linkmine.parse_rss((FIX / 'bing_news.xml').read_text())
    assert arts
    assert all('bing.com/news/apiclick' not in a['url'] for a in arts)


def test_met_newsroom_list():
    # Named .snapshot, not .html: build.py link-checks every *.html file in the repo,
    # and this saved newsroom page is full of root-relative links.
    items = newsroom.parse_list((FIX / 'met_list.html.snapshot').read_text())
    assert items


def test_article_embed_extraction():
    html = r'''<blockquote class="twitter-tweet"><a href="https://twitter.com/UB1UB2/status/2132070108239380698?ref_src=x">x</a></blockquote>
    <blockquote class="tiktok-embed" cite="https://www.tiktok.com/@a.b/video/7448123456789012345"></blockquote>
    <iframe src="https://www.youtube.com/embed/abcdefghijk?rel=0"></iframe>
    <script>{"url":"https:\/\/x.com\/CrimeLdn\/status\/2132254768655405342"}<\/script>'''
    keys = {(e[0], e[1]) if isinstance(e, tuple) and len(e) >= 2 and not str(e[0]).startswith('http') else canonical(e if isinstance(e, str) else e[0]) for e in linkmine.extract_embeds(html)}
    assert {('x', '2132070108239380698'), ('tiktok', '7448123456789012345'), ('youtube', 'abcdefghijk'), ('x', '2132254768655405342')} <= keys


def test_uk_host_filter():
    assert linkmine.uk_host('https://www.bbc.co.uk/news/x')
    assert not linkmine.uk_host('https://www.foxnews.com/us/x')
