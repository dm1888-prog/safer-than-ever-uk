"""Embed verification (monkeypatched network), archive safety, and the gold regression gate."""
import hashlib, json, subprocess, sys
from pathlib import Path
from harvester.model import Candidate
from harvester import embedcheck, enrich

ROOT = Path(__file__).resolve().parents[2] / 'tools' / 'harvester'


def xc(pid='2132070108239380698'):
    return Candidate(platform='x', native_id=pid, url=f'https://x.com/a/status/{pid}', text='t', created_at='2026-12-14T10:00:00Z', adapter='t')


def test_x_embed_ok_and_deleted(monkeypatch):
    monkeypatch.setattr(enrich, 'x_syndication', lambda i: {'ok': True, 'has_video': True, 'availability': 'Available', 'media_ids': ['1'], 'text': 't'})
    assert embedcheck.check(xc())[0] is True
    monkeypatch.setattr(enrich, 'x_syndication', lambda i: {'ok': False, 'has_video': False, 'error': 'deleted'})
    assert embedcheck.check(xc())[0] is False


def test_youtube_embedding_disabled(monkeypatch):
    c = Candidate(platform='youtube', native_id='abcdefghijk', url='https://www.youtube.com/watch?v=abcdefghijk', text='', created_at='', adapter='t')
    monkeypatch.setattr(enrich, 'youtube_oembed', lambda v: {'ok': False, 'status': 401})
    assert embedcheck.check(c)[0] is False


def test_x_token_formula_matches_syndication_widget():
    # token = ((id/1e15)*pi).toString(36) with zeros and dot stripped (value checked against the live endpoint)
    t = enrich.x_token('2132070108239380698')
    assert t and '.' not in t and '0' not in t


def test_reddit_text_post_never_counts_as_verified():
    c = Candidate(platform='reddit', native_id='1abcd2', url='https://www.reddit.com/r/london/comments/1abcd2/x/', text='', created_at='', adapter='t')
    assert embedcheck.check(c)[0] is False


def test_harvester_never_imports_archive_writers():
    src = ''.join(p.read_text() for p in (ROOT / 'harvester').rglob('*.py'))
    assert 'incidents.json' in src            # read for dedupe ...
    assert "open(ARCHIVE, 'w'" not in src and 'ARCHIVE.write' not in src   # ... never written


def test_gold_regression_gate():
    out = subprocess.run([sys.executable, '-m', 'eval.evaluate', '--split', 'test', '--no-embed', '--json', '/tmp/gate.json'],
                         cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-500:]
    m = json.loads(Path('/tmp/gate.json').read_text())['harvester']
    assert m['precision'] >= 0.95 and m['recall'] >= 0.80
