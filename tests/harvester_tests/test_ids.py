import datetime as dt
from harvester.ids import canonical, norm_url, x_time, tiktok_time


def test_x_url_forms_collapse():
    forms = ['https://x.com/UB1UB2/status/2132070108239380698', 'https://twitter.com/UB1UB2/status/2132070108239380698?s=20',
             'https://mobile.twitter.com/UB1UB2/status/2132070108239380698', 'https://twitter.com/i/web/status/2132070108239380698',
             'https://x.com/i/status/2132070108239380698', 'https://fxtwitter.com/UB1UB2/status/2132070108239380698/video/1']
    assert {canonical(u) for u in forms} == {('x', '2132070108239380698')}


def test_other_platforms():
    assert canonical('https://youtu.be/dQw4w9WgXcQ?t=3') == ('youtube', 'dQw4w9WgXcQ')
    assert canonical('https://www.youtube.com/shorts/dQw4w9WgXcQ') == ('youtube', 'dQw4w9WgXcQ')
    assert canonical('https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ') == ('youtube', 'dQw4w9WgXcQ')
    assert canonical('https://www.tiktok.com/@someone/video/7448123456789012345') == ('tiktok', '7448123456789012345')
    assert canonical('https://www.tiktok.com/embed/v2/7448123456789012345') == ('tiktok', '7448123456789012345')
    assert canonical('https://www.reddit.com/r/london/comments/1abcd2/some_title/') == ('reddit', '1abcd2')
    assert canonical('https://www.dailymotion.com/video/xc5e9se') == ('dailymotion', 'xc5e9se')
    assert canonical('https://bsky.app/profile/a.bsky.social/post/3n4o6hn4uo227') == ('bluesky', '3n4o6hn4uo227')
    assert canonical('https://example.com/news/1') == ('', '')


def test_snowflake_times():
    t = x_time('2132070108239380698')
    assert t.date() == dt.date(2026, 12, 13) and t.hour == 11       # post said 2026-12-13T11:08:20Z
    assert tiktok_time('6718335390845095173').year == 2019
    assert tiktok_time('123') is None


def test_norm_url():
    assert norm_url('https://www.x.com/A/status/1/') == norm_url('https://twitter.com/a/status/1')
    assert norm_url('https://m.youtube.com/watch?v=abcdefghijk&t=1') == 'youtube.com/watch?v=abcdefghijk'
