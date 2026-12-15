"""R7/R8 rules: stables != stab, child-age review, retrospective date, soft PR, clickbait teasers, Britons abroad,
low-confidence judge gate, plural/amount-aware same-incident clustering, parking/licensing noise."""
import datetime as dt
from harvester.model import Candidate
from harvester.score import decide, Decision
from harvester import signals, events, judge

NOW = dt.datetime(2026, 12, 15, 1, 0, tzinfo=dt.timezone.utc)


def c(text, **kw):
    base = dict(platform='x', native_id='2132070108239380698', url='https://x.com/a/status/2132070108239380698', text=text,
                created_at='2026-12-14T20:00:00Z', adapter='x-search', has_video=True)
    base.update(kw)
    return Candidate(**base)


def test_stables_is_not_a_stabbing():
    assert not signals.incident_score('Meet the horses at our police stables in Leeds')[1] or 'stab' not in ' '.join(signals.incident_score('Meet the horses at our police stables')[1])


def test_minor_age_goes_to_review():
    d = decide(c('A 15-year-old boy was attacked with a knife outside a shop in Croydon last night, police said'), NOW)
    assert d.status != 'accept'


def test_retrospective_date_flagged():
    created = dt.datetime(2026, 12, 14, tzinfo=dt.timezone.utc)
    assert signals.old_event_date('CCTV of the attack on 3 March 2024 in Leeds', created)
    assert not signals.old_event_date('Man jailed today for the attack on 3 March 2024 in Leeds', created)


def test_soft_pr_content_rejected():
    assert decide(c('Behind the scenes with our roads policing team in Kent - a day in the life', official=True, author_handle='kent_police'), NOW).status != 'accept'


def test_clickbait_teaser_penalised():
    t = 'A shocking street confrontation in Britain is caught on camera, but the real controversy begins when police step in.'
    assert signals.CLICKBAIT.search(t)
    assert decide(c(t), NOW).status != 'accept'


def test_briton_arrested_abroad_is_not_uk_incident():
    t = 'THAI POLICE ARREST BRITISH SUSPECT IN PATTAYA ARMED ROBBERY - TWO OTHERS HELD IN PHUKET! Police in Thailand said'
    assert decide(c(t, author_location='London, UK'), NOW).status != 'accept'


def test_parking_and_licensing_are_not_incidents():
    assert signals.NONINCIDENT.search('a parking warden came along and gave it a ticket in a disabled bay')
    assert signals.NONINCIDENT.search('Police drop objections: Taunton deli gets its alcohol licence')


def test_low_confidence_accept_needs_judge_support():
    d = Decision(status='accept', confidence=0.5, uk=3.0, inc=2.5, age_h=5)
    assert judge.apply(c('x'), d, {'x:2132070108239380698': 0.55}, 3.0).status == 'reject'
    d = Decision(status='accept', confidence=0.9, uk=6.0, inc=4.0, age_h=5)
    assert judge.apply(c('x'), d, {'x:2132070108239380698': 0.55}, 3.0).status == 'accept'


def _rec(title, loc='UK (location not stated)', cat='robbery', t='2026-12-08T10:00:00Z'):
    return {'title': title, 'summary': title, 'location': loc, 'category': cat, 'posted_at': t,
            'verification_tier': 'tier3_video_evidence', 'harvest': {'confidence': 0.8}, 'sources': [{'url': title}], 'videos': [{}]}


def test_amount_links_same_heist():
    a = _rec('Seven Men Jailed for Combined 88 Years After £3.8m Heathrow Samsung Cargo Robbery')
    b = _rec('£3.8 MILLION SAMSUNG HEIST! SEVEN-MAN GANG JAILED FOR 88 YEARS', t='2026-12-08T11:00:00Z')
    assert events.same_event(a, b)[0]


def test_plural_surname_links_same_case_but_not_different_cases():
    a = _rec('Life sentence for Gareth Brook who murdered his partner in Huddersfield', loc='Huddersfield', cat='murder')
    b = _rec('This moment that Gareth Brooks was sentenced for murdering Lisa', cat='murder')
    assert events.same_event(a, b)[0]
    x = _rec('Man stabbed in Croydon high street', loc='Croydon', cat='knife_crime')
    y = _rec('Woman stabbed in Leeds city centre', loc='Leeds', cat='knife_crime')
    assert not events.same_event(x, y)[0]
