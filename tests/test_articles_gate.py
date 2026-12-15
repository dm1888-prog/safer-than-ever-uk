#!/usr/bin/env python3
"""Citation gate: paragraphs, numbers, verdicts, humour, two-tier rules, diff scope."""
import copy, hashlib, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.articles.check_articles import (
    check_article, check_pair, parse_body, unexpected_paths, run_gate,
)
from tools.articles.render import render_site

INCIDENTS = ROOT / 'data' / 'incidents.json'


def ok_fetch(url):
    return 200


def art(body, **over):
    base = {
        'title': 'A concluded note',
        'standfirst': 'The court imposed 4 years. [c1]',
        'date': '2026-12-15',
        'tags': ['sentencing'],
        'related': ['rec-1'],
        'ai_written': True,
        'humour_allowed': True,
        'case_status': 'concluded',
        'hero': 'decorative',
        'citations': [{
            'id': 'c1', 'url': 'https://example.com/a', 'publisher': 'Court',
            'title': 'Note', 'snippet': 'The court imposed 4 years.',
        }],
        '_body': body,
        '_path': 'mem',
    }
    base.update(over)
    base['_blocks'] = parse_body(base['_body'])
    return base


RECORDS = {
    'rec-1': {
        'id': 'rec-1', 'stage': 'Sentenced', 'category': 'theft',
        'title': 'Case', 'summary': 'A theft.', 'sentence': '4 years', 'date': '2026-12-15',
    }
}


class Gate(unittest.TestCase):
    def test_clean_article_passes(self):
        body = 'The court imposed 4 years. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nThe 4 year term is the whole published result.\n:::'
        self.assertEqual(check_article(art(body), RECORDS, ok_fetch, {}), [])

    def test_paragraph_without_citation_fails(self):
        body = 'Nobody sourced this sentence.\n\n:::verdict\nTHE VERDICT (Opinion)\nNo new number here.\n:::'
        errs = check_article(art(body), RECORDS, ok_fetch, {})
        self.assertTrue(any('without a citation' in e for e in errs))

    def test_verdict_skips_citation_but_not_new_numbers(self):
        body = 'The court imposed 4 years. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nCall it 9 years and you have left the record.\n:::'
        errs = check_article(art(body), RECORDS, ok_fetch, {})
        self.assertTrue(any('verdict number 9' in e for e in errs))
        self.assertFalse(any('verdict' in e and 'citation' in e for e in errs))

    def test_number_must_be_in_snippet(self):
        body = 'The court imposed 4 years and then 12 more. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nStick to the 4.\n:::'
        errs = check_article(art(body), RECORDS, ok_fetch, {})
        self.assertTrue(any('number 12' in e for e in errs))

    def test_unknown_citation_and_http(self):
        body = 'The court imposed 4 years. [c9]\n\n:::verdict\nTHE VERDICT (Opinion)\nThe 4 stands.\n:::'
        errs = check_article(art(body), RECORDS, ok_fetch, {})
        self.assertTrue(any('not in the citations list' in e for e in errs))
        bad = art('The court imposed 4 years. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nThe 4 stands.\n:::')
        errs = check_article(bad, RECORDS, lambda url: 404, {})
        self.assertTrue(any('HTTP 404' in e for e in errs))

    def test_missing_record_and_label(self):
        body = 'See the file. [r:missing]\n\n:::verdict\nTHE VERDICT (Opinion)\nNo number.\n:::'
        piece = art(body, standfirst='See the file. [r:missing]', related=['missing'])
        errs = check_article(piece, RECORDS, ok_fetch, {})
        self.assertTrue(any('does not exist' in e for e in errs))
        piece = art('The court imposed 4 years. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nThe 4 stands.\n:::', ai_written=False)
        errs = check_article(piece, RECORDS, ok_fetch, {})
        self.assertTrue(any('AI-written' in e for e in errs))

    def test_humour_flag_and_sober_cases(self):
        body = 'The court imposed 4 years. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nThe capacity plan is bollocks. The 4 stands.\n:::'
        sober = art(body, humour_allowed=False)
        self.assertTrue(any('humour' in e for e in check_article(sober, RECORDS, ok_fetch, {})))
        loud = art(body, humour_allowed=True)
        self.assertEqual(check_article(loud, RECORDS, ok_fetch, {}), [])
        sexual = copy.deepcopy(RECORDS)
        sexual['rec-1'] = dict(RECORDS['rec-1'], category='sexual_offences')
        errs = check_article(loud, sexual, ok_fetch, {})
        self.assertTrue(any('humour_allowed false' in e for e in errs))

    def test_banned_patterns(self):
        body = 'The court imposed 4 years. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nAll immigrants are to blame. The 4 stands.\n:::'
        errs = check_article(art(body), RECORDS, ok_fetch, {})
        self.assertTrue(any('group-blame' in e for e in errs))
        body = 'The court imposed 4 years. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nThe victim, Jane Smith, was named. The 4 stands.\n:::'
        errs = check_article(art(body), RECORDS, ok_fetch, {})
        self.assertTrue(any('victim or child' in e for e in errs))
        active_recs = copy.deepcopy(RECORDS)
        active_recs['rec-1'] = dict(RECORDS['rec-1'], stage='Charged')
        body = 'Charged on the sheet. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nHe is guilty.\n:::'
        piece = art(body, standfirst='Charged on the sheet. [c1]', case_status='active',
                    citations=[{'id': 'c1', 'url': 'https://example.com/a', 'publisher': 'P', 'title': 'T', 'snippet': 'Charged on the sheet.'}])
        errs = check_article(piece, active_recs, ok_fetch, {})
        self.assertTrue(any('guilt language' in e for e in errs))
        body = 'The court imposed 4 years. [c1]\n\nGo and attack him.\n\n:::verdict\nTHE VERDICT (Opinion)\nThe 4 stands.\n:::'
        # The attack line needs a citation or it fails first; put it in a cited paragraph.
        body = 'The court imposed 4 years. Go and attack him. [c1]\n\n:::verdict\nTHE VERDICT (Opinion)\nThe 4 stands.\n:::'
        errs = check_article(art(body), RECORDS, ok_fetch, {})
        self.assertTrue(any('vigilantism' in e for e in errs))

    def test_pair_rules(self):
        pair = {
            'id': 'demo', '_path': 'two_tier/demo.json', 'ai_written': True, 'status': 'sentenced',
            'appeal': 'none_reported', 'same_offence': True, 'offence_type': 'fraud',
            'date_display': '11 December 2026', 'court': 'Bristol',
            'differences': ['The report does not state previous convictions.'],
            'sides': [
                {'name': 'A, 48', 'offence': 'Two counts', 'plea': 'Jury', 'sentence': 'three-and-a-half years',
                 'immediate': True, 'time_likely_served': 'Not stated.', 'guideline_range': 'Not stated.'},
                {'name': 'B, 46', 'offence': 'Two counts', 'plea': 'Jury', 'sentence': 'suspended',
                 'immediate': False, 'time_likely_served': 'Not stated.', 'guideline_range': 'Not stated.'},
            ],
            'citations': [{'id': 'c1', 'url': 'https://example.com/p', 'title': 'Police', 'publisher': 'Police',
                           'snippet': 'A, 48. B, 46. 11 December 2026.'}],
            'records': ['rec-1'],
        }
        self.assertEqual(check_pair(pair, RECORDS, ok_fetch, {}, {}), [])
        ethnic = dict(pair, ethnicity='used as the explanation')
        errs = check_pair(ethnic, RECORDS, ok_fetch, {}, {})
        self.assertTrue(any('ethnicity' in e for e in errs))
        invented = copy.deepcopy(pair)
        invented['shared_facts'] = ['The gap was 99 years.']
        errs = check_pair(invented, RECORDS, ok_fetch, {}, {})
        self.assertTrue(any('number 99' in e for e in errs))
        pending = dict(pair, appeal='pending', appeal_note='')
        errs = check_pair(pending, RECORDS, ok_fetch, {}, {})
        self.assertTrue(any('pending appeal' in e for e in errs))

    def test_diff_scope(self):
        bad = unexpected_paths(['articles/a.md', 'two_tier/a.json', 'two-tier/index.html', 'index.html', 'data/incidents.json', 'build.py'])
        self.assertEqual(bad, ['data/incidents.json', 'build.py'])
        self.assertEqual(unexpected_paths(['articles/og/card.png', 'index.html']), [])

    def test_render_leaves_incidents_byte_identical(self):
        before = hashlib.sha256(INCIDENTS.read_bytes()).hexdigest()
        render_site()
        after = hashlib.sha256(INCIDENTS.read_bytes()).hexdigest()
        self.assertEqual(before, after)

    def test_published_examples_pass_the_live_gate(self):
        errors, n_art, n_pairs = run_gate()
        self.assertEqual(errors, [], '\n'.join(errors))
        self.assertEqual(n_art, 0)
        self.assertEqual(n_pairs, 0)
        render_site()
        for folder, banned in (
            (ROOT / 'articles' / 'index.html', ('Same fraud', 'not fuller', 'He filmed', 'coming soon', 'AI-written pieces')),
            (ROOT / 'two-tier' / 'index.html', ('Larkin', 'Two-tier Watch', 'coming soon', 'Side-by-side')),
        ):
            text = folder.read_text(encoding='utf-8')
            self.assertIn('SEARCHING', text)
            for word in banned:
                self.assertNotIn(word, text)
        home = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertNotIn('id="shelf-articles"', home)


if __name__ == '__main__':
    unittest.main()
