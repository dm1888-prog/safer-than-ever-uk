"""Same-incident clustering of ACCEPTED records (R6).

Different uploads of the same incident (e.g. five accounts posting the same court result) become one
record: the best source is kept as the primary video and the others are listed as alternative sources.
Merging is deliberately conservative - a wrong merge would hide a real, separate incident:
  * shared person name (two+ capitalised tokens, not a place, not a stop phrase), within 7 days; or
  * same named location + same category + content-word overlap (Jaccard >= 0.3) + posted within 36 h.
Nothing is rewritten: alt sources carry their own URL, publisher and post date from the source post.
"""
import re
from .ids import parse_iso
from . import signals

STOP_NAMES = {w.lower() for w in '''Met Police|Metropolitan Police|Police Scotland|British Transport|Transport Police|Crown Court|Old Bailey|
Magistrates Court|Breaking News|Sky News|Bbc News|Itv News|Gb News|Daily Mail|The Sun|Evening Standard|Manchester Evening|Evening News|
Liverpool Echo|Birmingham Live|West Midlands|West Yorkshire|South Yorkshire|Greater Manchester|North Yorkshire|Thames Valley|Roads Policing|
Policing Unit|Armed Police|Detective Inspector|Detective Sergeant|Detective Chief|Chief Inspector|Chief Constable|Home Office|Home Secretary|
Prime Minister|Sadiq Khan|Keir Starmer|Andy Burnham|Nigel Farage|Donald Trump|This Is|Watch The|Read More|Find Out|United Kingdom|
Great Britain|Northern Ireland|New Year|Christmas Day|Boxing Day|Black Friday|Premier League|Champions League|Crime Prevention|
Crimestoppers On|Call Police|Contact Police|Quote Crime|Crime Reference|Local Tv|Range Rover|Sunday Times|Black Country'''.replace('\n', '').split('|')}
NAME_RX = re.compile(r"\b([A-Z][a-z]+(?:[-'][A-Z][a-z]+)?|St\.?|Mc[A-Z][a-z]+|O'[A-Z][a-z]+)\s+((?:[A-Z][a-z]+(?:[-'][A-Z][a-z]+)?\s?){1,2})\b")
WORD = re.compile(r"[a-z]{4,}")
STOPW = set('''this that with from have been were they their there what when where which while after before about into over under
again just only also more most such than then them these those will would could should said says video footage watch police officers
officer shows shown moment caught camera breaking news today tonight yesterday morning evening night people man woman men women year
years old aged https london england britain british'''.split())


def _titlecase_caps(t):
    # ALL-CAPS posts: "ZION ST JUSTE, 21" -> "Zion St Juste, 21" so names are found
    return re.sub(r"\b[A-Z][A-Z'\-]{1,}\b", lambda m: m.group(0).capitalize(), t)


COMMON = set('''found guilty weeks months days hours road lane street avenue close drive times country local white black range rover
attempted murder robbery offences offence firearms court jailed charged sentenced convicted arrested police officer officers gang member
members city town centre high north south east west new old great little upper lower king queen royal saint park station airport hospital
school university college church mosque shop store market house home party club bar pub hotel family mother father mum dad brother sister
son daughter boy girl teen teenager driver rider cyclist pedestrian taxi bus train tram metro tube car van lorry bike scooter moped knife
gun machete shooting stabbing attack fight brawl riot crash collision fire chase pursuit footage video cctv dashcam breaking update live
news report latest exclusive shocking horrific terrifying moment watch cheers thanks happy merry christmas sunday monday tuesday wednesday
thursday friday saturday january february march april june july august september october november december'''.split())


def names(text):
    t = _titlecase_caps(text or '').replace('St. ', 'St ')
    places = {p.lower() for p in signals.place_hits(t)[0] + signals.place_hits(t)[1]}
    out = set()
    for m in NAME_RX.finditer(t):
        full = re.sub(r'\s+', ' ', (m.group(1) + ' ' + m.group(2)).strip()).replace('St.', 'St')
        toks = full.split(' ')
        low = full.lower()
        if low in STOP_NAMES or any(s in low for s in STOP_NAMES):
            continue
        if low in places or any(tk.lower() in places for tk in toks):
            continue
        if any(tk.lower() in STOPW or tk.lower() in COMMON for tk in toks if tk != 'St'):
            continue
        if toks[0] in ('The', 'A', 'An', 'In', 'On', 'At', 'Of', 'And', 'But', 'For', 'Police', 'Officers', 'Watch', 'Breaking', 'Shocking',
                       'Footage', 'Man', 'Woman', 'Two', 'Three', 'Four', 'Five', 'Mr', 'Mrs', 'Ms', 'Pc', 'Ps', 'Dc', 'Ds', 'Di', 'Uk', 'Cctv'):
            if toks[0] in ('Mr', 'Mrs', 'Ms', 'Pc', 'Ps', 'Dc', 'Ds', 'Di') and len(toks) >= 2:
                full = ' '.join(toks[1:])
                if len(full.split()) < 2:
                    continue
            else:
                continue
        out.add(' '.join(w[:-1] if w.endswith('s') and len(w) > 4 else w for w in full.lower().split()))
    return out


def words(text):
    return {w for w in WORD.findall((text or '').lower()) if w not in STOPW}


def _rec_text(r):
    return (r.get('title') or '') + ' ' + (r.get('summary') or '')


AMT_RX = re.compile(r"£\s?(\d+(?:\.\d+)?)\s?(m|million|bn|billion|k)\b", re.I)


def amounts(text):
    out = set()
    for n, unit in AMT_RX.findall(text or ''):
        u = unit.lower()
        out.add(n + {'million': 'm', 'billion': 'bn'}.get(u, u))
    return out


def same_event(a, b):
    ta, tb = _rec_text(a), _rec_text(b)
    da, db = parse_iso(a.get('posted_at')), parse_iso(b.get('posted_at'))
    hours = abs((da - db).total_seconds()) / 3600 if da and db else 999
    na, nb = names(ta), names(tb)
    if na & nb and hours <= 24 * 7:
        return True, 'name:' + sorted(na & nb)[0]
    wa, wb = words(ta), words(tb)
    jj = len(wa & wb) / max(1, len(wa | wb))
    if jj >= 0.5 and hours <= 36:
        return True, f'text j={jj:.2f}'
    ma, mb = amounts(ta), amounts(tb)
    if ma & mb and hours <= 36 and (a.get('category') == b.get('category') or a.get('location') == b.get('location')):
        return True, 'amount:' + sorted(ma & mb)[0]
    la, lb = a.get('location', ''), b.get('location', '')
    if la and la == lb and 'not stated' not in la and a.get('category') == b.get('category') and hours <= 36:
        wa, wb = words(ta), words(tb)
        j = len(wa & wb) / max(1, len(wa | wb))
        if j >= 0.3:
            return True, f'place+category+text j={j:.2f}'
    return False, ''


TIER_RANK = {'tier1_official': 0, 'tier2_newsroom': 1, 'tier3_video_evidence': 2}


def rank(r):
    h = r.get('harvest', {})
    return (TIER_RANK.get(r.get('verification_tier'), 3), -(h.get('confidence') or 0), r.get('posted_at') or '')


def cluster_records(rows):
    """Return (primaries, merges) where merges = [(primary_id, alt_id, why)]."""
    n = len(rows)
    parent = list(range(n))
    why = {}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            ok, w = same_event(rows[i], rows[j])
            if ok:
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[rj] = ri; why[(i, j)] = w
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    primaries, merges = [], []
    for idxs in groups.values():
        g = sorted((rows[i] for i in idxs), key=rank)
        best = g[0]
        for alt in g[1:]:
            v = alt['videos'][0]
            best['sources'].append({'title': alt['title'], 'publisher': alt['sources'][0]['publisher'], 'url': alt['sources'][0]['url'],
                                    'published_date': alt['date'], 'role': 'alternative video of the same incident'})
            best.setdefault('harvest', {}).setdefault('alt_videos', []).append(
                {'platform': v['platform'], 'url': v['url'], 'embed_url': v.get('embed_url'), 'embed_type': v.get('embed_type'),
                 'embeddable': v.get('embeddable'), 'embed_check': v.get('embed_check'), 'posted_at': alt.get('posted_at')})
            merges.append((best['id'], alt['id']))
        primaries.append(best)
    return primaries, merges
