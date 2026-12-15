"""X query planner with bandit budget allocation and seed-graph expansion.

Each query is an arm. After a run, arm stats get (accepted, rejected) counts. Next run
draws a Thompson sample from Beta(acc+1, rej+1) x observed yield to decide how many pages
each arm gets inside the call budget. High-precision new authors found by keyword arms are
promoted into an 'expansion' from: arm (seed-graph expansion).
"""
import json, random
from pathlib import Path

from .sources import OFFICIAL_X, SEED_X

BASE = 'has:videos -is:retweet -is:reply lang:en'
PLACES = ('London OR Manchester OR Birmingham OR Leeds OR Liverpool OR Bristol OR Sheffield OR Newcastle OR Nottingham OR Leicester '
          'OR Glasgow OR Edinburgh OR Cardiff OR Belfast OR Croydon OR Peckham OR Brixton OR Tottenham OR Hackney OR Southall OR Ilford '
          'OR Bradford OR Coventry OR Wolverhampton OR Luton OR Slough OR Southampton OR Portsmouth OR Brighton OR Oldham OR Rochdale OR Bolton')
UKCTX = '(UK OR Britain OR England OR Scotland OR Wales OR "Met Police" OR "British Transport Police" OR Tesco OR Sainsbury OR TfL OR Tube OR Greggs)'


def _from(handles):
    return '(' + ' OR '.join(f'from:{h}' for h in handles) + ')'


def default_arms():
    off = sorted(OFFICIAL_X)
    half = len(off) // 2
    arms = {
        'official-a': f'has:videos -is:retweet {_from(off[:half])}',
        'official-b': f'has:videos -is:retweet {_from(off[half:])}',
        'seeds': f'has:videos -is:retweet {_from(sorted(SEED_X))}',
        'knife': f'{BASE} (stabbing OR stabbed OR knife OR machete OR "zombie knife" OR blade) ({PLACES})',
        'theft': f'{BASE} (shoplifter OR shoplifting OR "phone snatch" OR snatcher OR thieves OR robbery OR robbed OR mugged OR burglar) ({PLACES} OR Tesco OR Sainsbury OR Boots OR Greggs OR "JD Sports")',
        'violence': f'{BASE} (brawl OR "mass brawl" OR fight OR attacked OR assault OR punched OR "kicked off") ({PLACES})',
        'disorder': f'{BASE} (disorder OR riot OR "anti-social" OR antisocial OR yobs OR thugs OR lawless OR chaos) {UKCTX}',
        'police-action': f'{BASE} ("police chase" OR pursuit OR arrested OR tasered OR "bodycam" OR "body worn" OR "failed to stop") {UKCTX}',
        'road': f'{BASE} (dashcam OR "dash cam" OR "road rage" OR "near miss" OR "dangerous driving" OR "hit and run" OR "wrong way") (UK OR M25 OR M1 OR M6 OR M60 OR M62 OR motorway OR roundabout OR {PLACES.split(" OR ")[0]})',
        'transport': f'{BASE} (Tube OR TfL OR Overground OR "train station" OR bus OR "Elizabeth line") (fight OR attack OR stabbing OR robbery OR assault OR "fare dodger" OR thug OR arrested)',
        'cctv': f'{BASE} (CCTV OR "caught on camera" OR "doorbell camera" OR "ring doorbell") (police OR appeal OR thief OR attack) {UKCTX}',
        'nations': f'{BASE} (stabbing OR fight OR robbery OR arrested OR disorder OR crash OR attack) (Glasgow OR Edinburgh OR Aberdeen OR Dundee OR Cardiff OR Swansea OR Newport OR Belfast OR Derry OR "Police Scotland" OR PSNI)',
    }
    return {k: {'query': v, 'acc': 0, 'rej': 0, 'results': 0, 'runs': 0} for k, v in arms.items()}


def load_state(path):
    p = Path(path)
    if p.exists():
        st = json.loads(p.read_text())
        base = default_arms()
        for k, v in base.items():
            st['arms'].setdefault(k, v)
            st['arms'][k]['query'] = st['arms'][k].get('query') or v['query']
        return st
    return {'arms': default_arms(), 'author_stats': {}}


def save_state(st, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(st, indent=1))


def plan(st, budget_calls=24, start_time='', seed=None):
    rnd = random.Random(seed)
    arms = st['arms']
    # promote authors with >=2 accepts and precision >= 0.75 that are not seeds/official
    promo = [a for a, s in st.get('author_stats', {}).items()
             if s['acc'] >= 2 and s['acc'] / max(1, s['acc'] + s['rej']) >= 0.75
             and a not in SEED_X and a.lower() not in OFFICIAL_X]
    if promo:
        arms.setdefault('expansion', {'acc': 0, 'rej': 0, 'results': 0, 'runs': 0})
        arms['expansion']['query'] = f'has:videos -is:retweet {_from(sorted(promo)[:20])}'
    scores = {}
    for k, a in arms.items():
        p = rnd.betavariate(a['acc'] + 1, a['rej'] + 1)
        yield_ = (a['acc'] + 1) / (a['runs'] + 1)
        scores[k] = p * (1 + yield_)
    order = sorted(arms, key=lambda k: -scores[k])
    calls = []
    # every arm gets one page (exploration), the rest go to the best arms as extra pages
    for k in order:
        calls.append({'arm': k, 'query': arms[k]['query'], 'page': 1})
    extra = max(0, budget_calls - len(calls))
    for k in order[:extra]:
        calls.append({'arm': k, 'query': arms[k]['query'], 'page': 2})
    return {'start_time': start_time, 'calls': calls[:budget_calls]}


def update(st, results):
    """results: list of (arm, author, accepted_bool)"""
    seen_arms = set()
    for arm, author, ok in results:
        a = st['arms'].setdefault(arm, {'acc': 0, 'rej': 0, 'results': 0, 'runs': 0, 'query': ''})
        a['acc' if ok else 'rej'] += 1
        a['results'] += 1
        seen_arms.add(arm)
        if author:
            s = st.setdefault('author_stats', {}).setdefault(author, {'acc': 0, 'rej': 0})
            s['acc' if ok else 'rej'] += 1
    for arm in seen_arms:
        st['arms'][arm]['runs'] += 1
    return st
