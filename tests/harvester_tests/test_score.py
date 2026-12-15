import datetime as dt
from harvester.model import Candidate
from harvester.score import decide
from harvester.dedupe import ArchiveIndex

NOW = dt.datetime(2026, 12, 15, 1, 0, tzinfo=dt.timezone.utc)


def c(text, **kw):
    base = dict(platform='x', native_id='2132070108239380698', url='https://x.com/a/status/2132070108239380698', text=text,
                created_at='2026-12-14T20:00:00Z', adapter='x-search', has_video=True)
    base.update(kw)
    return Candidate(**base)


def test_accept_fresh_uk_incident():
    d = decide(c('Shoplifter tackled by security and arrested at a Tesco in Croydon today'), NOW)
    assert d.status == 'accept' and d.category == 'theft'


def test_sparse_open_search_post_goes_to_review():
    # R5: unknown X accounts need more than one incident term (inc_min_open)
    assert decide(c('Shoplifter at a Tesco in Croydon today'), NOW).status == 'review'
    assert decide(c('Shoplifter at a Tesco in Croydon today', author_handle='UB1UB2'), NOW).status == 'accept'


def test_child_victim_social_clip_goes_to_review():
    d = decide(c('CCTV shows man grab a three-year-old girl on a Streatham street, police arrest suspect'), NOW)
    assert d.status == 'review' and any('child involved' in r for r in d.reasons)


def test_reject_no_video():
    assert decide(c('Shoplifter tackled at Tesco in Croydon', has_video=False), NOW).status == 'reject'


def test_reject_old():
    d = decide(c('Shoplifter tackled at Tesco in Croydon', created_at='2026-12-01T10:00:00Z'), NOW)
    assert d.status == 'reject' and d.reasons[0].startswith('old')


def test_reject_foreign():
    assert decide(c('LAPD chase ends in crash in Los Angeles, suspect arrested'), NOW).status != 'accept'


def test_official_police_channel_prior():
    d = decide(c('We are appealing for witnesses after a robbery. CCTV released.', platform='youtube', native_id='abcdefghijk',
                 url='https://www.youtube.com/watch?v=abcdefghijk', adapter='youtube-rss', official=True, extra={'kind': 'official'}), NOW)
    assert d.status == 'accept'


def test_seed_trust_lowers_text_bar_but_not_uk_bar():
    weak = 'Sunday night in Southall: police and chaos'
    assert decide(c(weak, author_handle='UB1UB2'), NOW).status == 'accept'
    assert decide(c(weak, author_handle='randomperson'), NOW).status != 'accept'


def test_duplicate_against_archive():
    idx = ArchiveIndex([{'id': 'r1', 'date': '2026-12-13', 'title': 't', 'summary': '', 'x_post_id': '2132070108239380698',
                         'sources': [], 'videos': [{'url': 'https://x.com/a/status/2132070108239380698'}]}])
    d = decide(c('Shoplifter tackled at a Tesco in Croydon'), NOW, index=idx)
    assert d.status == 'reject' and d.reasons[0].startswith('duplicate')
