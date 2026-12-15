#!/usr/bin/env python3
import copy, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import providers, threads, reddit_collect

BAD_PAIRS = [
    ('2026-12-14-blackburn-paedophile-admits-making-26-indecent-ima-5cc8e8',
     '2026-12-11-blackburn-man-admits-making-406-indecent-images-of-8eb320'),
    ('2026-12-14-blackburn-paedophile-admits-making-26-indecent-ima-5cc8e8',
     '2026-12-12-italian-paedophile-jailed-after-downloading-more-t-788a55'),
    ('2026-12-13-darlington-woman-given-suspended-sentence-for-carr-b384b5',
     '2026-12-13-dangerous-newton-aycliffe-predator-sexually-abused-899156'),
    ('2026-12-12-bishop-auckland-shoplifter-crashed-into-pensioner-c7001a',
     '2026-12-12-bishop-auckland-man-convicted-of-attempting-sexual-bbe69b'),
]


class Providers(unittest.TestCase):
    def test_detect_and_embed_urls(self):
        samples = [
            ({'url': 'https://youtu.be/abcdefghijk'}, 'youtube', 'youtube-nocookie.com/embed/abcdefghijk'),
            ({'url': 'https://x.com/metpoliceuk/status/99'}, 'x', 'x.com/metpoliceuk/status/99'),
            ({'url': 'https://www.reddit.com/r/london/comments/abc123/title/'}, 'reddit', 'redditmedia.com/r/london/comments/abc123'),
            ({'url': 'https://www.tiktok.com/@user/video/1234567890123456789'}, 'tiktok', 'tiktok.com/embed/v2/1234567890123456789'),
            ({'url': 'https://www.instagram.com/reel/AbCdEf/'}, 'instagram', 'instagram.com/p/AbCdEf/embed'),
            ({'url': 'https://vimeo.com/12345'}, 'vimeo', 'player.vimeo.com/video/12345'),
            ({'url': 'https://www.dailymotion.com/video/x7abcde'}, 'dailymotion', 'dailymotion.com/embed/video/x7abcde'),
            ({'url': 'https://streamable.com/abcd1'}, 'streamable', 'streamable.com/e/abcd1'),
            ({'url': 'https://news.example.police.uk/clip.mp4', 'embed_type': 'file'}, 'file', ''),
            ({'embed_url': 'https://mnd-assets.mynewsdesk.com/videos/abc/player', 'url': 'https://news.met.police.uk/news/x'}, 'mynewsdesk', 'mynewsdesk.com/videos/abc/player'),
        ]
        for video, provider, needle in samples:
            self.assertEqual(providers.detect(video), provider, video)
            src = providers.embed_src(video, autoplay=True)
            if needle:
                self.assertIn(needle, src)
            if provider == 'youtube':
                self.assertIn('mute=1', src)
                self.assertIn('playsinline=1', src)
                self.assertIn('controls=0', src)
                self.assertIn('youtube-nocookie.com', src)
            if provider == 'dailymotion':
                self.assertIn('mute=1', src)
                self.assertIn('controls=0', src)
            if provider == 'file':
                self.assertEqual(src, '')
                self.assertTrue(providers.file_src(video).endswith('.mp4'))

    def test_matrix_covers_the_registry(self):
        rows = {r['provider'] for r in providers.autoplay_matrix()}
        self.assertEqual(rows, set(providers.PROVIDERS))
        gesture = {k for k, m in providers.PROVIDERS.items() if m['autoplay'] == 'gesture'}
        self.assertIn('x', gesture)
        self.assertIn('reddit', gesture)
        self.assertTrue(providers.PROVIDERS['youtube']['desktop_hover'])
        self.assertFalse(providers.PROVIDERS['x']['ios_inview'])

    def test_poster_must_be_local(self):
        bad = providers.validate_video({'provider': 'youtube', 'poster': 'https://evil.example/a.jpg', 'url': 'https://youtu.be/abcdefghijk'}, lambda p: True)
        self.assertTrue(any('poster' in p for p in bad))
        ok = providers.validate_video({'provider': 'youtube', 'poster': 'media/posters/abc.webp', 'poster_w': 640, 'poster_h': 360, 'url': 'https://youtu.be/abcdefghijk'}, lambda p: True)
        self.assertEqual(ok, [])


class Threads(unittest.TestCase):
    def test_archive_threads_do_not_glue_the_false_pairs(self):
        doc = json.loads((ROOT / 'data' / 'incidents.json').read_text())
        before = copy.deepcopy(doc['incidents'])
        built = threads.build_threads(doc['incidents'])
        self.assertEqual(doc['incidents'], before)
        membership = {}
        for t in built:
            self.assertGreaterEqual(len(t['story_ids']), 2)
            self.assertEqual(len(t['story_ids']), len(set(t['story_ids'])))
            for iid in t['story_ids']:
                self.assertNotIn(iid, membership)
                membership[iid] = t['id']
        for a, b in BAD_PAIRS:
            self.assertFalse(a in membership and membership.get(a) == membership.get(b), (a, b))
        self.assertGreaterEqual(len(built), 8)

    def test_same_person_title_links_without_merging(self):
        def row(i, title, date, cat='murder_homicide', loc='Sheffield'):
            return {
                'id': i, 'date': date, 'title': title, 'summary': title,
                'category': cat, 'location': loc, 'region': 'Yorkshire and the Humber', 'nation': 'England',
                'sources': [{'url': f'https://example.com/{i}', 'title': title, 'publisher': 'Example'}],
                'videos': [], 'stage': 'Charged', 'stage_tag': 'Charged',
            }
        a = row('a', '15-year-old charged with murder of Harvey Willgoose at Sheffield school', '2025-02-05')
        b = row('b', 'Youth sentenced for murdering 15-year-old Harvey Willgoose in Sheffield', '2025-10-22', loc='Sheffield')
        b['stage'] = 'Sentenced'
        b['stage_tag'] = 'Convicted'
        built = threads.build_threads([a, b])
        self.assertEqual(len(built), 1)
        self.assertEqual(set(built[0]['story_ids']), {'a', 'b'})
        self.assertEqual([a['title'], b['title']], [a['title'], b['title']])


class Reddit(unittest.TestCase):
    def test_stages_a_video_and_skips_gore_and_text(self):
        video = {
            'id': 'abc123', 'over_18': False, 'spoiler': False, 'is_video': True,
            'created_utc': 1765700000, 'title': 'CCTV shows phone snatcher chased by police in Camden',
            'permalink': '/r/london/comments/abc123/cctv/', 'domain': 'v.redd.it', 'url': 'https://v.redd.it/zzz',
            'media': {'reddit_video': {'fallback_url': 'https://v.redd.it/zzz/DASH.mp4'}},
        }
        gore = dict(video, id='gore1', title='Graphic gore video from abroad', permalink='/r/london/comments/gore1/x/')
        text = dict(video, id='text1', is_video=False, domain='self.london', title='Police petition thread',
                    permalink='/r/london/comments/text1/x/', media={})
        doc = reddit_collect.stage([
            ('london', 'London', 'London', 'England', [video, gore, text]),
        ], incidents=[{'id': 'old', 'sources': [{'url': 'https://www.reddit.com/r/london/comments/keep/'}], 'videos': []}])
        self.assertEqual(doc['status'], 'staged-not-published')
        self.assertEqual(doc['count'], 1)
        row = doc['incidents'][0]
        self.assertTrue(row['videos_only'])
        self.assertEqual(row['verification_tier'], 'tier3_video_evidence')
        self.assertEqual(row['videos'][0]['provider'], 'reddit')
        self.assertIn('r/london', row['summary'])
        self.assertTrue(row['sources'][0]['url'].startswith('https://www.reddit.com/'))

    def test_does_not_touch_archive_bytes(self):
        path = ROOT / 'data' / 'incidents.json'
        before = path.read_bytes()
        reddit_collect.stage([('london', 'London', 'London', 'England', [])], incidents=[])
        self.assertEqual(path.read_bytes(), before)


class OfficialHtml(unittest.TestCase):
    def test_extracts_youtube_and_mp4_only(self):
        import media_cache
        html = '''
        <iframe src="https://www.youtube.com/embed/abcdefghijk"></iframe>
        <a href="https://news.met.police.uk/videos/officers.mp4">file</a>
        <script>var x = "https://evil.example/not-a-video";</script>
        '''
        found = media_cache.videos_from_html(html, 'https://news.met.police.uk/news/example')
        providers_found = sorted(v['provider'] for v in found)
        self.assertEqual(providers_found, ['file', 'youtube'])
        self.assertTrue(any(v['url'].endswith('.mp4') for v in found))


if __name__ == '__main__':
    unittest.main()
