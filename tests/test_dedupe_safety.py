#!/usr/bin/env python3
"""Dedupe must not fuzzy-merge or rewrite stored X clips.

Running dedupe.process over the archive used to drop videos_only rows and
relabel hundreds of existing records. These checks lock the guard:
clips stay, stored rows stay byte-for-byte, and incremental preserve_ids
(collect.py --days) does not rewrite the archive it already had.
"""
import copy, io, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import dedupe

DATA = ROOT / 'data' / 'incidents.json'

# Clips a pre-fix dedupe.process merged away on the 11 Dec 2026 archive.
DROPPED_BEFORE_FIX = [
    '2026-10-17-man-chased-down-by-police-on-electric-bike-near-eu-974039',
    '2026-10-21-man-confronted-over-alleged-shoplifting-in-poundla-1a70af',
    '2026-10-24-linton-burglary-police-release-cctv-da1037',
    '2026-11-23-phone-theft-caught-on-camera-in-london-1620e3',
    '2026-12-06-london-phone-snatcher-caught-on-video-d67075',
]


def clip(id, date, title, xid, stage_tag='Fresh'):
    url = f'https://x.com/example/status/{xid}'
    return {
        'id': id, 'date': date, 'title': title,
        'summary': title + '. Source: X post; unverified social video.',
        'stage': 'Reported', 'stage_tag': stage_tag,
        'category': 'robbery', 'tags': ['robbery'],
        'location': 'London', 'region': 'London', 'nation': 'England',
        'verification_tier': 'tier3_video_evidence',
        'videos_only': True, 'x_post_id': xid, 'has_embed': True,
        'collected_by': 'x-video-search',
        'sources': [{'title': title, 'publisher': 'Example on X', 'url': url, 'published_date': date}],
        'videos': [{'platform': 'x', 'url': url, 'embeddable': True, 'embed_type': 'x', 'title': title}],
    }


def news(id, date, title, url, stage='Reported', stage_tag='Fresh'):
    return {
        'id': id, 'date': date, 'title': title, 'summary': title,
        'stage': stage, 'stage_tag': stage_tag,
        'category': 'robbery', 'tags': ['robbery'],
        'location': 'London', 'region': 'London', 'nation': 'England',
        'verification_tier': 'tier2_newsroom', 'collected_by': 'test',
        'sources': [{'title': title, 'publisher': 'Example News', 'url': url, 'published_date': date}],
        'videos': [],
    }


# Three false clusters on the 15 Dec 2026 archive (4 distinct rows dropped).
# Each group must stay as separate stories.
FALSE_CLUSTERS = [
    # "Newton Aycliffe" extracted as a person name (sim 0.18). Same day, different offences.
    (
        '2026-12-13-darlington-woman-given-suspended-sentence-for-carr-b384b5',
        '2026-12-13-dangerous-newton-aycliffe-predator-sexually-abused-899156',
    ),
    # "Bishop Auckland" extracted as a person name (sim 0.31). Same day, different offences.
    (
        '2026-12-12-bishop-auckland-shoplifter-crashed-into-pensioner-c7001a',
        '2026-12-12-bishop-auckland-man-convicted-of-attempting-sexual-bbe69b',
    ),
    # Fuzzy title (sim 0.68) and same-region/offence (sim 0.41) across different quantities:
    # 26 images in Blackburn, 406 images in Blackburn, 8,000 images in the South East.
    (
        '2026-12-14-blackburn-paedophile-admits-making-26-indecent-ima-5cc8e8',
        '2026-12-12-italian-paedophile-jailed-after-downloading-more-t-788a55',
        '2026-12-11-blackburn-man-admits-making-406-indecent-images-of-8eb320',
    ),
]


class DedupeSafety(unittest.TestCase):
    def test_archive_reprocess_keeps_every_clip_and_row(self):
        doc = json.loads(DATA.read_text())
        before = {i['id']: copy.deepcopy(i) for i in doc['incidents']}
        pins = [i['id'] for i in doc['incidents'] if i.get('videos_only') or i.get('x_post_id')]
        self.assertGreaterEqual(len(pins), 96)
        merged, multi, _, _ = dedupe.process(doc, audit_since='0000-01-01', out=io.StringIO())
        after = {i['id']: i for i in merged}
        self.assertEqual(len(merged), len(before))
        self.assertEqual(multi, [])
        for pid in pins:
            self.assertIn(pid, after)
            self.assertEqual(after[pid], before[pid])
        for did in DROPPED_BEFORE_FIX:
            self.assertIn(did, after)
            self.assertEqual(after[did], before[did])
        for iid, row in before.items():
            self.assertEqual(after[iid], row)

    def test_fuzzy_similar_clips_stay_separate(self):
        a = clip('clip-a', '2026-12-06', 'Phone theft caught on camera in London', '1001')
        b = clip('clip-b', '2026-12-03', 'Phone theft caught on camera in London', '1002')
        doc = {'incidents': [copy.deepcopy(a), copy.deepcopy(b)]}
        merged, multi, _, _ = dedupe.process(doc, out=io.StringIO())
        self.assertEqual(multi, [])
        self.assertEqual({i['id'] for i in merged}, {'clip-a', 'clip-b'})
        by = {i['id']: i for i in merged}
        self.assertEqual(by['clip-a'], a)
        self.assertEqual(by['clip-b'], b)
        self.assertEqual(by['clip-a']['stage_tag'], 'Fresh')

    def test_clip_not_absorbed_by_similar_news_story(self):
        title = 'Police on e-bikes chase and catch snatching suspect at Euston'
        c = clip('clip', '2026-12-10', title, '2001', stage_tag='Fresh')
        n = news('news', '2026-12-10', title, 'https://example.com/euston')
        doc = {'incidents': [copy.deepcopy(c), copy.deepcopy(n)]}
        merged, _, _, _ = dedupe.process(doc, out=io.StringIO())
        self.assertEqual({i['id'] for i in merged}, {'clip', 'news'})

    def test_identical_x_post_still_collapses(self):
        a = clip('clip-a', '2026-12-06', 'Phone theft caught on camera in London', '3001')
        b = clip('clip-b', '2026-12-06', 'Phone theft caught on camera in London', '3001')
        doc = {'incidents': [a, b]}
        merged, multi, _, _ = dedupe.process(doc, out=io.StringIO())
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(multi), 1)
        self.assertEqual(merged[0]['x_post_id'], '3001')

    def test_incremental_preserve_ids_does_not_rewrite_existing(self):
        old = news('old', '2026-12-09', 'Phone theft caught on camera in London', 'https://example.com/old',
                   stage='Reported', stage_tag='Breaking')
        new = news('new', '2026-12-11', 'Phone theft caught on camera in London', 'https://example.com/new')
        fresh = clip('clip', '2026-12-11', 'Phone theft caught on camera in London', '4001', stage_tag='Fresh')
        stored = copy.deepcopy(old)
        doc = {'incidents': [old, new, fresh]}
        merged, _, _, _ = dedupe.process(doc, out=io.StringIO(), preserve_ids={'old'})
        by = {i['id']: i for i in merged}
        self.assertEqual(set(by), {'old', 'new', 'clip'})
        self.assertEqual(by['old'], stored)
        self.assertEqual(by['clip']['stage_tag'], 'Fresh')

    def test_false_clusters_stay_distinct(self):
        doc = json.loads(DATA.read_text())
        before = {i['id']: copy.deepcopy(i) for i in doc['incidents']}
        merged, multi, _, _ = dedupe.process(doc, audit_since='0000-01-01', out=io.StringIO())
        after = {i['id']: i for i in merged}
        self.assertEqual(len(merged), len(before))
        self.assertEqual(multi, [])
        for group in FALSE_CLUSTERS:
            for iid in group:
                self.assertIn(iid, before)
                self.assertEqual(after[iid], before[iid])

    def test_convicted_clip_is_not_cross_linked_by_force_name(self):
        """'British Transport Police' is a force, not a person.

        A convicted Stratford knife clip must not gain original_fresh_id /
        linked_story_ids pointing at unrelated BTP stories, and reprocessing
        must not write those fields onto rows already in the archive.
        """
        doc = json.loads(DATA.read_text())
        before = {i['id']: copy.deepcopy(i) for i in doc['incidents']}
        # Not the stored CrimeLdn post. The same X post id is one document and
        # must still collapse; this fixture only checks the force name.
        row = clip(
            'clip-btp', '2026-12-15',
            'Bodycam shows boy, 15, found with large knife on Tube platform at Stratford',
            '9000000000000000111', stage_tag='Convicted',
        )
        row['stage'] = 'Sentenced'
        row['location'] = 'Stratford station, London'
        row['category'] = 'knife_crime'
        row['tags'] = ['knife_crime']
        row['summary'] = (
            'British Transport Police bodycam footage shows officers finding a large knife '
            'concealed in the waistband of a 15-year-old boy on a Tube platform at Stratford station.'
        )
        stored = copy.deepcopy(row)
        doc['incidents'] = [row] + doc['incidents']
        merged, multi, _, _ = dedupe.process(doc, audit_since='0000-01-01', out=io.StringIO())
        after = {i['id']: i for i in merged}
        self.assertEqual(multi, [])
        self.assertEqual(len(merged), len(before) + 1)
        self.assertEqual(after['clip-btp'], stored)
        self.assertNotIn('original_fresh_id', after['clip-btp'])
        self.assertNotIn('linked_story_ids', after['clip-btp'])
        for iid, prev in before.items():
            self.assertEqual(after[iid], prev)

    def test_alternate_url_forms_still_collapse(self):
        title = 'Phone theft caught on camera in London'
        rows = [
            news('a', '2026-12-06', title, 'https://www.example.com/story/phone/?utm_source=rss'),
            news('b', '2026-12-06', title, 'http://example.com/story/phone'),
            news('c', '2026-12-06', title, 'https://example.com/story/phone/'),
            news('d', '2026-12-06', title, 'https://example.com/story/phone/amp'),
        ]
        merged, multi, _, _ = dedupe.process({'incidents': rows}, out=io.StringIO())
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(multi), 1)
        self.assertEqual(len(merged[0]['sources']), 1)

    def test_twitter_and_x_hosts_still_collapse(self):
        a = clip('clip-a', '2026-12-06', 'Phone theft caught on camera in London', '3001')
        b = clip('clip-b', '2026-12-06', 'A different headline for the same post', '3001')
        b['sources'][0]['url'] = 'https://twitter.com/example/status/3001'
        b['videos'][0]['url'] = 'https://mobile.twitter.com/example/status/3001?s=20'
        merged, multi, _, _ = dedupe.process({'incidents': [a, b]}, out=io.StringIO())
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(multi), 1)
        self.assertEqual(merged[0]['x_post_id'], '3001')

    def test_same_media_id_still_collapses(self):
        a = clip('clip-a', '2026-12-06', 'Phone theft caught on camera in Stratford', '111')
        b = clip('clip-b', '2026-12-01', 'Boy stopped with a knife at Brixton', '222')
        thumb = 'https://pbs.twimg.com/amplify_video_thumb/2132668030643511296/img/abc.jpg'
        a['image_url'] = thumb
        b['image_url'] = 'https://pbs.twimg.com/amplify_video_thumb/2132668030643511296/img/other.jpg'
        merged, multi, _, _ = dedupe.process({'incidents': [a, b]}, out=io.StringIO())
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(multi), 1)
        yt_a = news('yt-a', '2026-12-06', 'Footage of a robbery in Camden', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=12')
        yt_b = news('yt-b', '2026-12-08', 'Camden robbery video', 'https://youtu.be/dQw4w9WgXcQ')
        merged, multi, _, _ = dedupe.process({'incidents': [yt_a, yt_b]}, out=io.StringIO())
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(multi), 1)

    def test_shared_person_name_still_merges(self):
        a = news('a', '2026-12-01', 'Charlotte Lane jailed for robbery in Camden', 'https://example.com/lane-a')
        b = news('b', '2026-12-02', 'Charlotte Lane sentenced over Camden robbery', 'https://example.com/lane-b')
        merged, multi, _, _ = dedupe.process({'incidents': [a, b]}, out=io.StringIO())
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(multi), 1)


def town_story(id, date, title, summary, url, category, location, region='North East'):
    row = news(id, date, title, url, stage='Sentenced', stage_tag='Convicted')
    row['summary'] = summary
    row['category'] = category
    row['tags'] = [category]
    row['location'] = location
    row['region'] = region
    row['sources'][0]['publisher'] = 'The Northern Echo (Newsquest)'
    row['sources'][0]['title'] = title
    return row


class DedupeFalseMerge(unittest.TestCase):
    def test_town_names_are_not_people(self):
        axe = town_story(
            'axe', '2026-12-13',
            'Darlington woman given suspended sentence for carrying axe in public',
            'Darlington woman Michelle Kelly receives a suspended sentence, Newton Aycliffe Magistrates’ Court hears.',
            'https://example.com/axe', 'knife_crime', 'Darlington')
        predator = town_story(
            'predator', '2026-12-13',
            "'Dangerous' Newton Aycliffe predator sexually abused girl who took own life",
            'A teenage girl who was preyed on by a Newton Aycliffe child sex offender took her own life.',
            'https://example.com/predator', 'sexual_offences', 'Newton Aycliffe, County Durham')
        shop = town_story(
            'shop', '2026-12-12',
            'Bishop Auckland shoplifter crashed into pensioner while fleeing shop breaking her hip',
            'A shoplifter crashed into an elderly woman as he fled a clothing store.',
            'https://example.com/shop', 'theft', 'Newgate Street, Bishop Auckland')
        comms = town_story(
            'comms', '2026-12-12',
            'Bishop Auckland man convicted of attempting sexual communication with a child',
            'Bishop Auckland man Andrew Black, 53, convicted of attempting sexual communication with a child.',
            'https://example.com/comms', 'sexual_offences', 'Bishop Auckland')
        rows = [axe, predator, shop, comms]
        C = dedupe.Corpus(rows)
        for row in rows:
            strong, weak, _ = C.names(row)
            blob = strong | weak
            self.assertNotIn('newton aycliffe', blob)
            self.assertNotIn('bishop auckland', blob)
        self.assertIn('andrew black', C.names(comms)[0] | C.names(comms)[1])
        self.assertIn('michelle kelly', C.names(axe)[0] | C.names(axe)[1])
        merged, multi, _, _ = dedupe.process({'incidents': [copy.deepcopy(r) for r in rows]}, out=io.StringIO())
        self.assertEqual(multi, [])
        self.assertEqual({i['id'] for i in merged}, {'axe', 'predator', 'shop', 'comms'})

    def test_different_image_counts_do_not_chain(self):
        def img(id, date, n, location, region, url):
            title = f'{location} man admits making {n} indecent images of children'
            row = news(id, date, title, url, stage='Sentenced', stage_tag='Convicted')
            row['summary'] = f'A {location} man admitted making {n} indecent images of children.'
            row['category'] = 'sexual_offences'
            row['tags'] = ['sexual_offences']
            row['location'] = location
            row['region'] = region
            row['sources'][0]['publisher'] = 'Lancashire Telegraph (Newsquest)' if region == 'North West' else 'Oxford Mail (Newsquest)'
            return row
        a = img('a26', '2026-12-14', 26, 'Blackburn', 'North West', 'https://example.com/26')
        b = img('b406', '2026-12-11', 406, 'Blackburn', 'North West', 'https://example.com/406')
        c = img('c8k', '2026-12-12', 8000, 'South East', 'South East', 'https://example.com/8000')
        c['title'] = 'Italian paedophile jailed after downloading more than 8,000 indecent images'
        c['summary'] = 'An Italian paedophile has been locked up after downloading more than 8,000 indecent images of children.'
        merged, multi, _, _ = dedupe.process({'incidents': [a, b, c]}, out=io.StringIO())
        self.assertEqual(multi, [])
        self.assertEqual({i['id'] for i in merged}, {'a26', 'b406', 'c8k'})

    def test_distinct_youtube_films_stay_separate(self):
        def film(id, vid, title, location):
            row = news(id, '2026-12-11', title, f'https://www.youtube.com/watch?v={vid}', stage='Sentenced', stage_tag='Convicted')
            row['location'] = location
            row['region'] = 'West Midlands'
            row['category'] = 'firearms_drugs'
            row['tags'] = ['firearms_drugs']
            row['verification_tier'] = 'tier1_official'
            row['sources'][0]['publisher'] = 'West Midlands Police'
            row['videos'] = [{'platform': 'youtube', 'url': f'https://www.youtube.com/watch?v={vid}', 'embeddable': True}]
            return row
        a = film('smethwick', 'AAAAAAAAAAA', 'Four men jailed following a shooting in Smethwick', 'Smethwick')
        b = film('sutton', 'BBBBBBBBBBB', 'E-bike gunmen jailed after shootings in Sutton Coldfield', 'Sutton Coldfield')
        self.assertNotEqual(dedupe.norm_url(a['sources'][0]['url']), dedupe.norm_url(b['sources'][0]['url']))
        same = 'https://www.youtube.com/watch?v=AAAAAAAAAAA&t=12'
        self.assertEqual(dedupe.norm_url(a['sources'][0]['url']), dedupe.norm_url(same))
        merged, multi, _, _ = dedupe.process({'incidents': [a, b]}, out=io.StringIO())
        self.assertEqual(multi, [])
        self.assertEqual({i['id'] for i in merged}, {'smethwick', 'sutton'})

    def test_same_url_still_merges_news(self):
        a = news('a', '2026-12-11', 'Phone theft caught on camera in London', 'https://example.com/same')
        b = news('b', '2026-12-11', 'Phone theft caught on camera in London', 'https://example.com/same')
        merged, multi, _, _ = dedupe.process({'incidents': [a, b]}, out=io.StringIO())
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(multi), 1)


if __name__ == '__main__':
    unittest.main()
