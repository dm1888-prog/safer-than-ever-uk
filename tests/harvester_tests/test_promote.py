"""Go-live gate: promote.py only appends allow-listed, judge-approved, valid records and leaves every stored record byte-identical;
the harvester itself can never write under data/."""
import copy
import datetime as dt
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from harvester import paths, signals
from harvester.model import Candidate
from harvester.score import decide

TOOL = Path(__file__).resolve().parents[2] / 'tools' / 'harvester'
sys.path.insert(0, str(TOOL))
import promote  # noqa: E402

REPO = TOOL.parents[1]
NOW = dt.datetime.now(dt.timezone.utc)
TODAY = NOW.date().isoformat()


def good(n=1, **over):
    sid = str(2900000000000000000 + n)
    r = {
        'id': f'{TODAY}-test-clip-{n}', 'date': TODAY, 'date_basis': 'post date', 'reported_date': TODAY,
        'location': 'Leeds', 'region': 'Yorkshire and the Humber', 'nation': 'England', 'category': 'theft', 'tags': ['theft'],
        'title': 'Man arrested after shop theft in Leeds', 'summary': 'Source: X post; unverified social video.', 'stage': 'Reported',
        'sentence': None, 'verification_tier': 'tier3_video_evidence', 'collected_by': 'harvester:x-search',
        'sources': [{'title': 't', 'publisher': 'p on X', 'url': f'https://x.com/someone/status/{sid}', 'published_date': TODAY}],
        'videos': [{'platform': 'x', 'url': f'https://x.com/someone/status/{sid}', 'embed_url': None, 'title': 'v', 'embeddable': True,
                    'embed_type': 'x', 'embed_check': 'ok', 'provider': 'x', 'duration_s': 20}],
        'stage_tag': 'Fresh', 'has_embed': True, 'posted_at': TODAY + 'T09:00:00Z', 'prosecution_status': 'no_prosecution_known_at_post_date',
        'videos_only': True, 'image_url': 'https://pbs.twimg.com/x.jpg', 'image_source': f'https://x.com/someone/status/{sid}',
        'image_alt': 'a', 'image_publisher': 'p', 'x_post_id': sid, 'x_author_followers': 10,
        'harvest': {'confidence': 0.9, 'reasons': ['inc:theft']}, 'judge': {'verdict': 'approve'},
    }
    r.update(over)
    return r


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, 'STAGING', tmp_path / 'staging')    # promoted.log must not land in the real staging dir
    arch = tmp_path / 'incidents.json'
    arch.write_bytes((REPO / 'data' / 'incidents.json').read_bytes())
    return arch, tmp_path


def stage(tmp, *recs):
    p = tmp / 'staging.json'
    p.write_text(json.dumps({'status': 'staged-not-published', 'incidents': list(recs)}))
    return str(p)


def run(arch, staging, *args):
    promote.main(['promote', staging, '--archive', str(arch), *args])


def test_dry_run_writes_nothing(env):
    arch, tmp = env
    before = arch.read_bytes()
    run(arch, stage(tmp, good()), '--ids', good()['id'])
    assert arch.read_bytes() == before


def test_apply_appends_only_allowlisted_and_keeps_old_bytes(env):
    arch, tmp = env
    old_text = arch.read_text(encoding='utf-8')
    old = json.loads(old_text)
    a, b = good(1), good(2)
    run(arch, stage(tmp, a, b), '--ids', a['id'], '--apply')
    new_text = arch.read_text(encoding='utf-8')
    new = json.loads(new_text)
    assert new['count'] == old['count'] + 1 == len(new['incidents'])
    assert new['incidents'][0]['id'] == a['id'] and all(r['id'] != b['id'] for r in new['incidents'])
    assert new['incidents'][1:] == old['incidents']
    assert 'harvest' not in new['incidents'][0] and 'judge' not in new['incidents'][0]
    # every old record's exact text is still present, in order
    for r in old['incidents'][:5] + old['incidents'][-5:]:
        assert promote.render(r) in new_text
    assert json.dumps(new, ensure_ascii=False, indent=1) == new_text      # what build.py would write


@pytest.mark.parametrize('bad,why', [
    (lambda: good(location='UK (location not stated)'), 'location'),
    (lambda: good(title='Vigilante group films paedophile hunters sting'), 'blocked'),
    (lambda: good(summary='A 15-year-old boy was filmed in the attack'), 'blocked: child'),
    (lambda: good(summary='Man jailed for rape in Leeds'), 'sexual'),
    (lambda: good(videos_only=False), 'videos_only'),
    (lambda: good(verification_tier='tier1_official'), 'do not relabel'),
    (lambda: good(videos=[dict(good()['videos'][0], embeddable=False)]), 'embeddable'),
    (lambda: good(videos=[dict(good()['videos'][0], url='https://example.com/clip.mp4', embed_type='file', provider='file')]), 're-host'),
    (lambda: good(videos=[]), 'no video'),
    (lambda: good(date='2020-01-01', id='2020-01-01-test-clip-9'), 'days old'),
    (lambda: good(judge={'verdict': 'drop'}), 'not approve'),
    (lambda: good(region='Narnia'), 'region'),
    (lambda: good(secret_field=1), 'never used'),
])
def test_bad_records_are_refused_and_nothing_is_written(env, bad, why, capsys):
    arch, tmp = env
    before = arch.read_bytes()
    rec, ok = bad(), good(3)
    with pytest.raises(SystemExit):
        run(arch, stage(tmp, rec, ok), '--ids', ','.join([rec['id'], ok['id']]), '--apply')
    assert why.lower() in capsys.readouterr().out.lower()
    assert arch.read_bytes() == before         # all-or-nothing: the good record was not added either


def test_duplicates_of_the_archive_are_refused(env):
    arch, tmp = env
    doc = json.loads(arch.read_text(encoding='utf-8'))
    x = next(r for r in doc['incidents'] if r.get('x_post_id'))
    dup = good(4, x_post_id=x['x_post_id'], sources=[dict(good()['sources'][0], url=x['sources'][0]['url'])],
               videos=[dict(good()['videos'][0], url=x['videos'][0]['url'])] if x['videos'] else good()['videos'])
    with pytest.raises(SystemExit):
        run(arch, stage(tmp, dup), '--ids', dup['id'], '--apply')
    same_id = good(5, id=doc['incidents'][0]['id'])
    with pytest.raises(SystemExit):
        run(arch, stage(tmp, same_id), '--ids', same_id['id'], '--apply')


def test_allowlist_rules(env):
    arch, tmp = env
    s = stage(tmp, good())
    with pytest.raises(SystemExit):
        run(arch, s)                                  # no allowlist
    with pytest.raises(SystemExit):
        run(arch, s, '--ids', 'not-a-staged-id')      # unknown id
    with pytest.raises(SystemExit):
        run(arch, s, '--ids', good()['id'] + ',' + good()['id'])   # duplicate id
    allow = tmp / 'allow.txt'
    allow.write_text('# approved by the judge\n' + good()['id'] + '  # ok\n')
    run(arch, s, '--allow-file', str(allow), '--apply')
    assert json.loads(arch.read_text(encoding='utf-8'))['incidents'][0]['id'] == good()['id']


def test_same_post_twice_in_one_batch_refused(env):
    arch, tmp = env
    a = good(6); b = good(6, id=a['id'] + '-b')
    with pytest.raises(SystemExit):
        run(arch, stage(tmp, a, b), '--ids', a['id'] + ',' + b['id'], '--apply')


def test_sheet_flags_and_json(env, capsys):
    arch, tmp = env
    r = good(7, title='Man charged after stabbing in Leeds', location='UK (location not stated)')
    promote.main(['sheet', stage(tmp, r), '--archive', str(arch), '--json'])
    row = json.loads(capsys.readouterr().out)[0]
    assert any('location' in p for p in row['hard_problems']) and any('active case' in f for f in row['flags'])


# ---- the harvester side -------------------------------------------------------------------------------------------------

def test_harvester_refuses_to_write_under_data():
    for bad in (REPO / 'data' / 'incidents.json', REPO / 'data' / 'x.json', REPO / 'data'):
        with pytest.raises(SystemExit):
            paths.assert_not_archive(bad)
    assert paths.assert_not_archive(paths.DEFAULT_OUT) == paths.DEFAULT_OUT.resolve()


def test_paths_resolve_inside_the_repo_layout():
    assert paths.REPO == REPO and paths.ARCHIVE.exists() and paths.GAZETTEER.exists()


def test_tier3_label_matches_the_site():
    spec = importlib.util.spec_from_file_location('site_build', REPO / 'build.py')
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(REPO))
    spec.loader.exec_module(mod)
    assert mod.tier_label({'videos_only': True}) == paths.TIER3_LABEL == 'Tier 3 social video'


def test_vigilante_posts_are_never_auto_accepted():
    t = 'Paedophile hunters film a sting and confront a man outside a house in Leeds, police arrived and arrested him'
    c = Candidate(platform='x', native_id='2132070108239380698', url='https://x.com/a/status/2132070108239380698', text=t,
                  created_at=(NOW - dt.timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M:%SZ'), adapter='x-search', has_video=True)
    assert signals.VIGILANTE.search(t)
    assert decide(c, NOW).status != 'accept'
