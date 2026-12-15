from harvester.model import Candidate
from harvester.dedupe import ArchiveIndex, cluster_run


def rec(rid, url, image=''):
    return {'id': rid, 'date': '2026-12-13', 'title': 'Phone snatch on Oxford Street', 'summary': 'x', 'image_url': image,
            'sources': [{'url': url}], 'videos': [{'url': url, 'platform': 'x'}]}


def cand(pid, plat='x', text='text', media=(), created='2026-12-14T10:00:00Z', official=False):
    return Candidate(platform=plat, native_id=pid, url=f'https://x.com/z/status/{pid}', text=text, created_at=created,
                     adapter='t', media_keys=list(media), official=official)


def test_archive_keys_and_alt_urls():
    idx = ArchiveIndex([rec('a', 'https://x.com/CrimeLdn/status/2132254768655405342')])
    alt = Candidate(platform='x', native_id='2132254768655405342', url='https://twitter.com/i/web/status/2132254768655405342?s=20',
                    text='', created_at='', adapter='t')
    assert idx.check(alt)[0] == 'duplicate'


def test_media_id_repost():
    idx = ArchiveIndex([rec('a', 'https://x.com/A/status/1', image='https://pbs.twimg.com/amplify_video_thumb/2132070062357880832/img/x.jpg')])
    assert idx.check(cand('999', media=['13_2132070062357880832']))[0] == 'repost'
    assert idx.check(cand('998', media=['13_1111']))[0] == ''


def test_text_match_is_only_possible_repost():
    idx = ArchiveIndex([{'id': 'a', 'date': '2026-12-14', 'title': 'Masked thieves empty DPD van in Notting Hill broad daylight',
                         'summary': '', 'sources': [], 'videos': [{'url': 'https://x.com/A/status/5'}]}])
    k, _ = idx.check(cand('77', text='Masked thieves empty DPD van in broad daylight Notting Hill'))
    assert k == 'possible-repost'


def test_cluster_merges_same_clip_keeps_separate_others():
    a = cand('1', text='Huge brawl outside Wetherspoons in Romford high street tonight', media=['13_42'])
    b = cand('2', text='totally different words', media=['13_42'])                      # same media id
    d = cand('4', text='Huge brawl outside Wetherspoons in Romford high street tonight!!', created='2026-12-14T09:00:00Z', official=True)
    e = cand('5', text='Phone snatcher caught by police on Oxford Street')
    groups = cluster_run([a, b, d, e])
    sizes = sorted(len(g) for g in groups)
    assert sizes == [1, 3]
    big = [g for g in groups if len(g) == 3][0]
    assert big[0].native_id == '4'           # official first
