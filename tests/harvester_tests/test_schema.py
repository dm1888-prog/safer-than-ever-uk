import datetime as dt
from harvester.model import Candidate
from harvester.score import decide
from harvester.schema import to_record, validate, neutral_headline

NOW = dt.datetime(2026, 12, 15, 1, 0, tzinfo=dt.timezone.utc)


def make(**kw):
    base = dict(platform='x', native_id='2132070108239380698', url='https://x.com/UB1UB2/status/2132070108239380698',
                text='🚨 Shoplifter tackled by security at a Tesco in Hillingdon https://t.co/abc @someone', created_at='2026-12-14T23:30:00Z',
                adapter='x-search', author_handle='UB1UB2', author_name='UB1UB2 West London', has_video=True, author_followers=69381)
    base.update(kw)
    return Candidate(**base)


def test_record_shape_tier3():
    cnd = make()
    d = decide(cnd, NOW)
    r = to_record(cnd, d, (True, None, 'x', 'x', 'X syndication: video'), NOW)
    assert validate(r) == []
    assert r['videos_only'] is True and r['verification_tier'] == 'tier3_video_evidence'
    assert r['x_post_id'] == cnd.native_id and r['date'] == '2026-12-14'
    assert 'https://' not in r['title'] and '@' not in r['title']
    assert r['videos'][0]['embeddable'] is True and r['videos'][0]['provider'] == 'x'
    assert r['sources'][0]['url'] == cnd.url
    assert r['id'].startswith('2026-12-14-')
    assert r['location'] == 'Hillingdon' and r['region'] == 'London'


def test_record_tier1_official_youtube():
    cnd = make(platform='youtube', native_id='abcdefghijk', url='https://www.youtube.com/watch?v=abcdefghijk', official=True,
               adapter='youtube-rss', author_handle='Merseyside Police', author_name='Merseyside Police',
               text='CCTV appeal after robbery in Liverpool city centre', extra={'kind': 'official'})
    d = decide(cnd, NOW)
    r = to_record(cnd, d, (True, 'https://www.youtube-nocookie.com/embed/abcdefghijk', 'youtube', 'youtube', 'oEmbed 200'), NOW)
    assert r['verification_tier'] == 'tier1_official' and 'videos_only' not in r
    assert r['videos'][0]['embed_url'].startswith('https://www.youtube-nocookie.com/embed/')


def test_validate_rejects_non_embeddable():
    cnd = make()
    r = to_record(cnd, decide(cnd, NOW), (False, None, 'x', 'x', 'deleted'), NOW)
    assert 'non-embeddable video' in validate(r)


def test_headline_is_from_post_only():
    t = neutral_headline('BREAKING: Huge brawl outside Wetherspoons in Romford tonight 😳 #Romford https://t.co/x')
    assert t.startswith('Huge brawl outside Wetherspoons in Romford tonight')
    assert 'BREAKING' not in t and 'http' not in t
