"""Round 2 (R6): campaign/advice filter, retrospectives, foreign politicians, short captions, same-incident clustering,
Reddit oEmbed verification, Bluesky author feeds, historical-window filter."""
import datetime as dt
import json
from harvester.model import Candidate
from harvester.score import decide
from harvester import signals, events, embedcheck, enrich, judge
from harvester.adapters import bluesky
from conftest import FIX

NOW = dt.datetime(2026, 12, 15, 1, 0, tzinfo=dt.timezone.utc)


def c(text, **kw):
    base = dict(platform='x', native_id='2132070108239380698', url='https://x.com/a/status/2132070108239380698', text=text,
                created_at='2026-12-14T20:00:00Z', adapter='x-search', has_video=True)
    base.update(kw)
    return Candidate(**base)


def test_official_campaign_ad_rejected():
    t = ('WATCH: Some presents never get opened... If you drive under the influence of drink or drugs, you put your life and other '
         "people's lives at risk this Christmas. #DrinkDriveCampaign")
    assert decide(c(t, author_handle='ThamesVP', official=True), NOW).status != 'accept'


def test_education_video_rejected_but_real_appeal_kept():
    edu = 'Its never too early. "We will know what to do if it does happen to us" - our knife crime education session with pupils in Bristol'
    assert decide(c(edu, official=True, author_handle='ASPolice'), NOW).status != 'accept'
    appeal = 'Do you recognise this man? CCTV shows a robbery at a shop in Bristol on Sunday. We are appealing for witnesses.'
    assert decide(c(appeal, official=True, author_handle='ASPolice'), NOW).status == 'accept'


def test_seed_advice_post_rejected():
    t = 'Hayes drivers, keep one eye on the lane to your right at the A312 roundabouts. The lights go green, the dashcam rolls'
    assert decide(c(t, author_handle='UB1UB2'), NOW).status != 'accept'


def test_case_retrospective_is_recycled():
    assert signals.recycled_markers('Case 056: A London gang ran a car into YSL on Bond Street.')
    assert signals.recycled_markers('True crime: the Hatton Garden job')
    assert not signals.recycled_markers('Man arrested after a car was driven into a shop on Bond Street this morning')


def test_foreign_politician_noise():
    t = 'Former Bayelsa Governor and ex-Petroleum Minister has been arrested in the UK and detained at Wandsworth prison'
    assert decide(c(t), NOW).status != 'accept'


def test_short_caption_goes_to_review_and_judge_cannot_promote_it():
    d = decide(c('London, UK. Stabbing central.'), NOW)
    assert d.status == 'review'
    d2 = judge.apply(c('London, UK. Stabbing central.'), d, {'x:2132070108239380698': 0.99}, 3.0)
    assert d2.status == 'review'


def test_judge_cannot_promote_without_incident_language():
    cand = c('Merging in turn. Just wanted some feedback as a new driver', platform='reddit', native_id='1yj4zxx',
             url='https://www.reddit.com/r/drivingUK/comments/1yj4zxx/merging_in_turn/', extra={'subreddit': 'drivingUK'})
    d = decide(cand, NOW)
    d2 = judge.apply(cand, d, {cand.key: 0.95}, 3.0)
    assert d2.status != 'accept'


def rec(i, title, loc='Birmingham', cat='murder_homicide', posted='2026-12-14T10:00:00Z', tier='tier3_video_evidence', conf=0.9):
    url = f'https://x.com/u{i}/status/{1000 + i}'
    return {'id': f'r{i}', 'title': title, 'summary': '', 'location': loc, 'category': cat, 'posted_at': posted, 'date': posted[:10],
            'verification_tier': tier, 'sources': [{'url': url, 'publisher': f'u{i} on X'}],
            'videos': [{'platform': 'x', 'url': url, 'embeddable': True, 'embed_type': 'x'}], 'harvest': {'confidence': conf}}


def test_same_incident_clustering_keeps_best_and_lists_alts():
    rows = [rec(1, 'BIRMINGHAM GUNMAN CAUGHT ON CCTV: Zion St Juste, 21, went on an e-bike shooting spree'),
            rec(2, 'Zion St. Juste, 21, of Billesley, was found guilty of attempted murder', tier='tier2_newsroom'),
            rec(3, 'Two men found guilty over the killing of Chloe Watson Dransfield in Leeds', loc='Leeds'),
            rec(4, 'Man stabbed outside a chicken shop in Birmingham city centre', cat='knife_crime')]
    prim, merges = events.cluster_records(rows)
    assert len(prim) == 3 and len(merges) == 1
    zion = [p for p in prim if 'Zion' in p['title']][0]
    assert zion['id'] == 'r2'                                  # newsroom outranks anonymous upload
    assert any(s.get('role', '').startswith('alternative') and s['url'].endswith('1001') for s in zion['sources'])
    assert zion['harvest']['alt_videos'][0]['url'].endswith('1001')


def test_clustering_does_not_merge_different_incidents_same_place():
    rows = [rec(1, 'Man stabbed outside a chicken shop in Birmingham city centre', cat='knife_crime'),
            rec(2, 'Teenager stabbed on a bus in Birmingham, police appeal', cat='knife_crime', posted='2026-12-14T20:00:00Z')]
    assert len(events.cluster_records(rows)[0]) == 2


def test_reddit_verified_via_oembed(monkeypatch):
    cand = Candidate(platform='reddit', native_id='1ykujqz', url='https://www.reddit.com/r/drivingUK/comments/1ykujqz/wrong_way/',
                     text='Wrong way on a one way', created_at='2026-12-14T10:00:00Z', adapter='reddit-arcticshift', has_video=True)
    monkeypatch.setattr(enrich, 'reddit_oembed', lambda u: {'ok': True, 'status': 200})
    monkeypatch.setattr(enrich, 'arctic_post', lambda i: {'id': i, 'removed_by_category': None})
    assert embedcheck.check(cand)[0] is True
    monkeypatch.setattr(enrich, 'arctic_post', lambda i: {'id': i, 'removed_by_category': 'moderator'})
    assert embedcheck.check(cand)[0] is False
    monkeypatch.setattr(enrich, 'reddit_oembed', lambda u: {'ok': False, 'status': 404})
    assert embedcheck.check(cand)[0] is False


def test_bluesky_author_feed(monkeypatch):
    doc = json.loads((FIX / 'bsky_search.json').read_text())
    feed = {'feed': [{'post': p} for p in doc.get('posts', [])]}

    class R:
        status, ok = 200, True
        def json(self):
            return feed
    monkeypatch.setattr(bluesky.net, 'get', lambda *a, **k: R())
    cs, links, st = bluesky.fetch_authors({'lbc.co.uk': 'news'}, '2000-01-01T00:00:00Z')
    assert st == {'lbc.co.uk': 200}
    for x in cs:
        assert x.adapter == 'bluesky-author' and x.extra['kind'] == 'news' and not x.official
