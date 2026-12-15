#!/usr/bin/env python3
"""Safer Than Ever UK - story de-duplication (stdlib only).

Clusters entries that report the same incident / court case and merges each cluster into one story:
best publication-quality headline, every source link (deduped by URL), highest verification tier,
merged videos/tags, richest summary.

  python3 dedupe.py              # dedupe data/incidents.json in place (writes shards too) + audit log
  python3 dedupe.py --dry-run    # print the audit log only
  python3 dedupe.py --since 2026-12-01 --audit-only

Matching (any rule, all inside a date window):
  1. same normalised source URL (any window). http/https, www, a tracking query, a trailing
     slash, a trailing /amp, and twitter.com vs x.com are the same URL
  2. same X post id, or the same video media id (twimg video snowflake, YouTube id)
  3. same police reference number (e.g. 5583/07DEC)
  4. shared distinctive person/case name (e.g. "Charlotte Lane"), |days| <= 30, plus topical overlap
  5. high TF-IDF similarity of headline+standfirst, |days| <= 14, with no conflicting names,
     places or headline quantities
Guards: clusters whose distinctive names are disjoint are never merged on text similarity alone.
A place (Newton Aycliffe, Bishop Auckland) or an organisation fragment (British Transport Police)
is not a person name. A generic location does not bridge two different regions. Fuzzy title and
place rules do not merge headlines that cite different quantities (26 images vs 406 images).
X video clips (`videos_only` or `x_post_id`) are never fuzzy-merged: each post stays its own
chronological entry unless it is the same URL, the same X post id, the same media id, or the
same police reference.
A later conviction is cross-linked rather than merged, including when the reports are only a few
days apart. `stage_tag` is written only when missing, so a later run does not relabel stored rows.
`process(..., preserve_ids=)` (used by incremental collect.py) puts those existing records back
unchanged.
"""
import copy, json, re, math, sys, argparse, datetime as dt
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
TIER_RANK = {'tier1_official': 3, 'tier3_video_evidence': 2, 'tier2_newsroom': 1}
STAGE_RANK = {'Reported': 0, 'Arrested': 1, 'Charged': 2, 'Convicted': 3, 'Sentenced': 4}

STOP = set('''a an the and or of to in on at for from by with as is was were are be been being it its this that these those after before over
under into out up down off about than then his her their him he she they them we you i who whom which what when where why how
not no but if so also more most very can could would should will may might has have had do does did said says say told tells
court hears heard man woman men women boy girl teen teenager teenage aged year years old one two three four five six seven eight
nine ten new latest update updates live recap day week news police officers officer judge jury trial case charged jailed
sentenced guilty admits admit pleads pleaded convicted found accused appears appear appeared crown man's woman's after amid
during while'''.split())
SYN = {'gran': 'grandmother', 'grandma': 'grandmother', 'grandmother': 'grandmother', 'granny': 'grandmother',
       'killing': 'kill', 'killed': 'kill', 'kills': 'kill', 'killer': 'kill', 'murdering': 'murder', 'murdered': 'murder',
       'stabbing': 'stab', 'stabbed': 'stab', 'stabbings': 'stab', 'raping': 'rape', 'raped': 'rape', 'rapist': 'rape',
       'kidnapped': 'kidnap', 'kidnapping': 'kidnap', 'abducted': 'abduct', 'abduction': 'abduct', 'mum': 'mother', 'dad': 'father',
       'shooting': 'shot', 'shot': 'shot', 'arsonists': 'arson', 'arsonist': 'arson'}
ORG_WORDS = set('''police court crown street road station park avenue close way hill news live service prosecution council prison hospital
airport university school college centre center square bridge estate hotel constabulary agency office force department gardens
drive terrace place high magistrates sheriff justice bbc reach evening standard echo mail post press record telegraph group
cps metropolitan met national crime unit team trust government ministry home secretary mp party club fc united city county
borough district north south east west northern southern eastern western royal king queen christmas new year week day
monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october
november december live recap update trial murder rape case appeal hma advocate green underground division cross end common heath town village market bay lord at in on of the'''.split())
TITLES = set('''detective chief inspector sergeant constable superintendent officer pc ds dc dci dsi supt insp sgt mr mrs ms miss dr sir lord
lady judge justice recorder honour sheriff prosecutor senior specialist head deputy assistant commissioner commander acting lead
temporary district crown advocate depute kc qc'''.split())
REF_RX = re.compile(r'\b(\d{3,5}/\d{1,2}(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\d{0,2})\b', re.I)
NAME_RX = re.compile(r"\b((?:[A-Z][a-z]+(?:['\-][A-Z]?[a-z]+)?|Mc[A-Z][a-z]+|O'[A-Z][a-z]+)(?:\s+(?:[A-Z][a-z]+(?:['\-][A-Z]?[a-z]+)?|Mc[A-Z][a-z]+|O'[A-Z][a-z]+)){1,3})\b")
OUTLET_SUFFIX = re.compile(r'\s*(?:[|\-\u2013\u2014:]\s*)(BBC News|BBC|MyLondon|My London|Evening Standard|The Standard|Standard|Sky News|'
                           r'Manchester Evening News|Liverpool Echo|Daily Record|BirminghamLive|Birmingham Live|Birmingham Mail|WalesOnline|'
                           r'Wales Online|ChronicleLive|Chronicle Live|YorkshireLive|Yorkshire Live|ExaminerLive|Belfast Live|Bristol Post|'
                           r'Bristol Live|CornwallLive|Cornwall Live|LeedsLive|Leeds Live|Nottingham Post|Oxford Mail|The Northern Echo|'
                           r'Northern Echo|Lancashire Telegraph|The Press|York Press|LBC|GOV\.UK|Metropolitan Police|Met Police|CPS|'
                           r'Crown Prosecution Service|Judiciary of Scotland|Brixton Buzz|Independent|The Independent|Guardian|The Guardian)\s*$', re.I)
PREFIX = re.compile(r'^\s*(CPS|UPDATE|UPDATED|BREAKING|LIVE|WATCH|VIDEO|EXCLUSIVE|Latest)\s*[:\-|]\s*', re.I)
LIVEISH = re.compile(r'\b(LIVE|live updates|RECAP|key moments|all we know|what we know|possible .* outcomes|day \d+|as it happened|in full)\b', re.I)

ORG_TAIL = {'police', 'court', 'hospital', 'bridge', 'park', 'group', 'magistrates', 'constabulary',
            'prosecution', 'council', 'prison', 'station', 'force', 'service', 'agency'}
ORG_PHRASES = {'british transport', 'transport police', 'metropolitan police', 'met police',
               'crown prosecution', 'crown court', 'palestine action', 'magistrates court'}
MEDIA_RX = (
    re.compile(r'amplify_video(?:_thumb)?/(\d{10,})'),
    re.compile(r'ext_tw_video(?:_thumb)?/(\d{10,})'),
    re.compile(r'tweet_video(?:_thumb)?/(\d{10,})'),
    re.compile(r'(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})', re.I),
)
_YT_ID = MEDIA_RX[-1]

def norm_url(u):
    """Canonical URL. Alternate forms of one link compare equal."""
    raw = (u or '').strip()
    # youtube.com/watch?v= is the same path for every film. The id is the document.
    film = _YT_ID.search(raw)
    if film:
        return 'youtube.com/watch?v=' + film.group(1).lower()
    u = re.sub(r'^https?://(?:www\.)?', '', raw, flags=re.I)
    u = u.split('#')[0].split('?')[0].rstrip('/').lower()
    u = re.sub(r'^(?:mobile\.|m\.)?(?:twitter\.com)/', 'x.com/', u)
    u = re.sub(r'^(?:mobile\.|m\.)?x\.com/', 'x.com/', u)
    if u.endswith('/amp'):
        u = u[:-4]
    return u

def media_ids(i):
    """Video media ids. The same footage is one document even when the post URL differs."""
    ids = set()
    if i.get('media_id'):
        ids.add(str(i['media_id']))
    blobs = [i.get('image_url') or '']
    for s in (i.get('sources') or []) + (i.get('videos') or []):
        blobs.append(s.get('url') or '')
        blobs.append(s.get('embed_url') or '')
    for blob in blobs:
        for rx in MEDIA_RX:
            for m in rx.finditer(blob):
                ids.add(m.group(1).lower())
    return ids

def headline_numbers(i):
    """Significant quantities cited in headlines. Years and small counts are ignored."""
    text = ' '.join([i.get('title') or ''] + [s.get('title') or '' for s in (i.get('sources') or [])])
    nums = set()
    for raw in re.findall(r'\d[\d,]*(?:\.\d+)?', text):
        n = raw.replace(',', '')
        if re.fullmatch(r'(?:19|20)\d{2}', n):
            continue
        try:
            val = float(n)
        except ValueError:
            continue
        if val >= 10:
            nums.add(str(int(val)) if val == int(val) else n)
    return nums

def _followed_by_org_tail(fragment, words):
    """True when `fragment` is only the leading words of an organisation name.

    "British Transport" in "British Transport Police" is not a person. A real name
    before a rank such as "Anthony Carroll Senior" is.
    """
    frag = [x.lower() for x in fragment]
    full = [x.lower() for x in words]
    n = len(frag)
    for s in range(len(full) - n + 1):
        if full[s:s + n] == frag and s + n < len(full) and full[s + n] in ORG_TAIL:
            return True
    return False

def clean_headline(t):
    t = re.sub(r'\s+', ' ', (t or '')).strip()
    for _ in range(2):
        t = OUTLET_SUFFIX.sub('', t).strip()
        t = PREFIX.sub('', t).strip()
    t = t.strip(' -|:')
    if t and t[0].islower(): t = t[0].upper() + t[1:]
    return t

def tokens(text):
    out = []
    for w in re.findall(r"[a-z0-9][a-z0-9'\-]*", text.lower()):
        w = w.strip("'-").replace("'s", '')
        for part in w.split('-'):
            if part.startswith('great'): continue
            part = SYN.get(part, part)
            if len(part) < 3 or part in STOP or part.isdigit() and len(part) < 2: continue
            if part.endswith('s') and len(part) > 4 and not part.endswith('ss'): part = part[:-1]
            out.append(part)
    return out

class Corpus:
    def __init__(self, incidents):
        self.lower_freq = Counter(w for i in incidents for w in re.findall(r'\b[a-z]{2,}\b', (i.get('title', '') + ' ' + (i.get('summary') or ''))))
        gaz = {}
        try: gaz = json.loads((DATA / 'gazetteer.json').read_text())
        except Exception: pass
        self.places = {p.lower() for p in gaz} | {w.lower() for p in gaz for w in p.split()}
        # Multi-word places (gazetteer and the archive's own locations) are not person names.
        self.loc_phrases = set()
        for p in gaz:
            pl = re.sub(r'\s+', ' ', p).strip().lower()
            if ' ' in pl:
                self.loc_phrases.add(pl)
        for i in incidents:
            loc = re.sub(r'\s*\([^)]*\)', '', i.get('location') or '')
            for part in re.split(r'[,;/|]', loc):
                part = re.sub(r'\s+', ' ', part).strip().lower()
                if ' ' in part:
                    self.loc_phrases.add(part)
        docs = [set(tokens(self.text(i))) for i in incidents]
        self.df = Counter(w for d in docs for w in d)
        self.N = len(incidents)
    @staticmethod
    def text(i):
        return f"{i.get('title', '')} {i.get('title', '')} {i.get('summary') or ''} " + ' '.join(s.get('title', '') for s in i.get('sources', [])[1:])
    def vec(self, i):
        tf = Counter(tokens(self.text(i)))
        v = {w: (1 + math.log(c)) * math.log((self.N + 1) / (self.df.get(w, 0) + 1)) for w, c in tf.items()}
        n = math.sqrt(sum(x * x for x in v.values())) or 1
        return {w: x / n for w, x in v.items()}
    def _ok(self, words):
        low = [w.lower() for w in words]
        if len(low) < 2 or any(w in ORG_WORDS or w in TITLES for w in low): return False
        if low[0] in self.places: return False
        phrase = ' '.join(low)
        if phrase in self.loc_phrases or phrase in ORG_PHRASES: return False
        if self.lower_freq.get(low[0], 0) >= 2: return False                 # common word at sentence start
        if all(self.lower_freq.get(w, 0) >= 2 for w in low[1:]): return False  # 'Dexter fanatic' style
        return True
    def names(self, i):
        """-> (strong names, weak names, surnames). Weak = preceded by a rank/title (officers, judges, victims who were officers)."""
        parts = [i.get('title', ''), i.get('summary') or ''] + [s.get('title', '') for s in i.get('sources', [])]
        txt = ' . '.join(re.sub(r"[\u2019']s\b", '', p) for p in parts)
        strong, weak, sur = set(), set(), set()
        for m in NAME_RX.finditer(txt):
            words = m.group(1).split()
            pre = txt[max(0, m.start() - 40):m.start()].split()
            titled = bool(pre) and pre[-1].lower().strip('.,') in TITLES
            while words and words[0].lower() in TITLES: words, titled = words[1:], True
            cands = [words] if len(words) == 2 else ([words, words[:2], words[1:]] if len(words) == 3 else [words[-2:], words[:2]] if len(words) >= 4 else [])
            for w in cands:
                if not self._ok(w) or _followed_by_org_tail(w, words):
                    continue
                nm = ' '.join(w[-2:]).lower() if len(w) == 3 else ' '.join(w).lower()
                if nm in self.loc_phrases or nm in ORG_PHRASES:
                    continue
                (weak if titled else strong).add(nm); break
        for m in re.finditer(r"\b(?:Mr|Mrs|Ms|Miss)\.? ([A-Z][a-z]+(?:-[A-Z][a-z]+)?)\b", txt):
            sur.add(m.group(1).lower())
        sur |= {n.split()[-1] for n in strong}
        return strong, weak, sur

def cos(a, b):
    if len(a) > len(b): a, b = b, a
    return sum(x * b.get(w, 0) for w, x in a.items())

def days(a, b):
    return abs((dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days)

def pinned_clip(i):
    """Standalone X posts. Fuzzy clustering must not merge or drop them."""
    return bool(i.get('videos_only') or i.get('x_post_id'))

def x_post_ids(i):
    ids = set()
    if i.get('x_post_id'):
        ids.add(str(i['x_post_id']))
    for s in (i.get('sources') or []) + (i.get('videos') or []):
        m = re.search(r'/status/(\d+)', s.get('url') or '')
        if m:
            ids.add(m.group(1))
    return ids

def _doc_keys(i):
    urls = {norm_url(s.get('url')) for s in i.get('sources', []) if s.get('url')}
    refs = set(r.upper() for r in REF_RX.findall((i.get('summary') or '') + ' ' + i.get('title', '')))
    return urls, x_post_ids(i), media_ids(i), refs

def same_document(a, b):
    ua, xa, ma, ra = _doc_keys(a)
    ub, xb, mb, rb = _doc_keys(b)
    return bool((ua & ub) or (xa & xb) or (ma & mb) or (ra & rb))

def _identity_groups(items):
    """Split items so only the same URL, X post, media id or police ref share a group."""
    if not items:
        return []
    parent = list(range(len(items)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    keys = [_doc_keys(i) for i in items]
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            ua, xa, ma, ra = keys[a]
            ub, xb, mb, rb = keys[b]
            if (ua & ub) or (xa & xb) or (ma & mb) or (ra & rb):
                parent[find(b)] = find(a)
    groups = defaultdict(list)
    for n, item in enumerate(items):
        groups[find(n)].append(item)
    return list(groups.values())

GENERIC_PLACES = {'', 'london', 'scotland', 'wales', 'northern ireland', 'uk-wide / unspecified', 'england', 'south east', 'south west', 'east of england', 'east midlands', 'west midlands', 'north west', 'north east', 'yorkshire and the humber', 'thames valley'}
QTY_RX = re.compile(
    r'\b(?:more than\s+|over\s+|at least\s+|up to\s+)?(\d{1,3}(?:,\d{3})+|\d{1,7})\s+'
    r'(?:indecent\s+|child\s+)?(images?|photos?|pictures?|videos?|clips?|counts?|charges?|offences?)\b', re.I)

def qty_map(i):
    """Significant counts in a headline or standfirst, keyed by what was counted."""
    text = f"{i.get('title') or ''} {i.get('summary') or ''}"
    out = {}
    for m in QTY_RX.finditer(text):
        key = m.group(2).lower().rstrip('s')
        out.setdefault(key, set()).add(int(m.group(1).replace(',', '')))
    return out

def qty_conflict(a, b):
    """406 indecent images is not the same case as 26 indecent images."""
    ma, mb = qty_map(a), qty_map(b)
    for k in ma.keys() & mb.keys():
        if ma[k].isdisjoint(mb[k]):
            return True
    return False

def place_key(i):
    return (i.get('location') or '').split(',')[0].strip().lower()

def headline_score(t, src_pub=''):
    t2 = clean_headline(t); s = 0.0
    n = len(t2.split())
    s += 3 if 7 <= n <= 16 else (1 if 5 <= n <= 18 else -4)
    if re.match(r'^(update|all we know|what we know|watch|here)', t2, re.I): s -= 3
    if LIVEISH.search(t2): s -= 6
    if re.match(r'^HMA v ', t2): s -= 5
    if re.search(r"['\u2018\u2019\"]", t2): s -= 0.8                         # quote-led tabloid lines
    if re.search(r'\b(shocking|sickening|horrific|disgusting|evil|thug|monster|brave|chilling|laughing|smiling|gloats?|caged|vile|twisted|beast)\b', t2, re.I): s -= 2.5
    if re.search(r'\b[A-Z]{4,}\b', t2): s -= 1.5                               # SHOUTY caps
    if re.search(r'\b(jailed|sentenced|guilty|admits|charged|convicted|murder|manslaughter|abduct|rape|stab)', t2, re.I): s += 1.5
    if re.search(r'\b(in|at) [A-Z][a-z]+', t2): s += 1                         # names a place
    if re.search(r'\d', t2): s += 0.3
    if re.search(r'BBC|Crown Prosecution|Police|Judiciary', src_pub): s += 1.0  # calm, neutral house styles
    return s

def best_headline(items):
    cands = []
    for i in items:
        cands.append((i.get('title', ''), i['sources'][0].get('publisher', '') if i.get('sources') else ''))
        for s in i.get('sources', []):
            cands.append((s.get('title', ''), s.get('publisher', '')))
    cands = [(clean_headline(t), p) for t, p in cands if t]
    cands.sort(key=lambda tp: (headline_score(*tp) - (3 if TABLOID.search(tp[0]) else 0), -abs(len(tp[0]) - 80)), reverse=True)
    return cands[0][0] if cands else items[0].get('title', '')

TABLOID = re.compile(r'\b(brute|thug|monster|evil|sick(ening)?|vile|twisted|beast|shocking|horrific|disgusting|smirk\w*|gloat\w*|caged|fiend|pervert|yob)\b', re.I)
def best_summary(items):
    sums = [(i.get('summary') or '').strip() for i in items]
    sums = [s for s in sums if s]
    if not sums: return ''
    def sc(s):
        n = len(s); tab = -400 if TABLOID.search(s) else 0
        return tab + (min(n, 600) - (0 if n <= 900 else (n - 900) * 0.5)) + (60 if re.search(r'\b\d{1,3}\b', s) else 0) + (80 if NAME_RX.search(s) else 0)
    return max(sums, key=sc)

def merge_cluster(items):
    items = sorted(items, key=lambda i: (('collected_by' not in i), TIER_RANK.get(i.get('verification_tier'), 0), len(i.get('summary') or '')), reverse=True)
    base = dict(items[0])                                                     # curated > tier > richest
    curated = [i for i in items if 'collected_by' not in i]
    dates = sorted(i['date'] for i in items)
    base['date'] = curated[0]['date'] if curated else dates[-1]
    base['reported_date'] = min(i.get('reported_date') or i['date'] for i in items)
    if not curated and len(set(dates)) > 1:
        base['date_basis'] = 'latest report'; base['first_reported'] = dates[0]
    base['title'] = curated[0]['title'] if curated else best_headline(items)
    base['summary'] = curated[0].get('summary') if curated else best_summary(items)
    base['verification_tier'] = max((i.get('verification_tier', 'tier2_newsroom') for i in items), key=lambda t: TIER_RANK.get(t, 0))
    st = max(items, key=lambda i: STAGE_RANK.get(i.get('stage'), 0)); base['stage'] = st.get('stage', 'Reported')
    base['sentence'] = next((i['sentence'] for i in items if i.get('sentence')), None)
    # most specific location (contains a comma or is not a region name)
    regions = {'London', 'South East', 'South West', 'East of England', 'East Midlands', 'West Midlands', 'North West', 'North East',
               'Yorkshire and the Humber', 'Wales', 'Scotland', 'Northern Ireland', 'UK-wide / unspecified', 'England', 'Thames Valley'}
    locs = [i.get('location') for i in items if i.get('location') and i.get('location') not in regions]
    if not curated and locs:
        base['location'] = Counter(locs).most_common(1)[0][0]
        src = next(i for i in items if i.get('location') == base['location'])
        base['region'], base['nation'] = src.get('region', base['region']), src.get('nation', base['nation'])
    if base.get('region') == 'UK-wide / unspecified':
        o = next((i for i in items if i.get('region') != 'UK-wide / unspecified'), None)
        if o: base['region'], base['nation'] = o['region'], o['nation']
    seen, srcs = set(), []
    for i in sorted(items, key=lambda i: TIER_RANK.get(i.get('verification_tier'), 0), reverse=True):
        for s in i.get('sources', []):
            k = norm_url(s.get('url'))
            if k in seen: continue
            seen.add(k); s = dict(s); s.setdefault('tier', i.get('verification_tier')); srcs.append(s)
    base['sources'] = srcs
    vs, vseen = [], set()
    for i in items:
        for v in i.get('videos', []):
            k = norm_url(v.get('embed_url') or v.get('url'))
            if k not in vseen: vseen.add(k); vs.append(v)
    base['videos'] = vs
    tags = []
    for i in items:
        for t in i.get('tags', []) + [i.get('category')]:
            if t and t not in tags: tags.append(t)
    base['tags'] = tags
    for k in ('image_url', 'image_source', 'image_alt'):
        v = next((i[k] for i in items if i.get(k)), None)
        if v: base[k] = v
    for k in ('prosecution_status', 'stage_detail', 'cps_area', 'priority'):
        v = next((i[k] for i in items if i.get(k)), None)
        if v is not None: base[k] = v
    if base['verification_tier'] != 'tier3_video_evidence': base.pop('prosecution_status', None) if base.get('stage') != 'Reported' else None
    base['merged_ids'] = sorted({x for i in items for x in ([i['id']] + i.get('merged_ids', []))} - {base['id']})
    if not base['merged_ids']: base.pop('merged_ids')
    return base

def cluster(incidents, log=None, preserve_ids=None):
    """Return list of clusters (lists of incidents) plus reason edges."""
    preserve_ids = set(preserve_ids or ())
    C = Corpus(incidents)
    n = len(incidents)
    vecs = [C.vec(i) for i in incidents]
    nm3 = [C.names(i) for i in incidents]
    names = [x[0] for x in nm3]; weak = [x[1] for x in nm3]; surs = [x[2] for x in nm3]
    name_df = Counter(nm for s in names for nm in s)
    span = defaultdict(list)
    for k, st in enumerate(names):
        for nm in st: span[nm].append(incidents[k]['date'])
    generic = {nm for nm, ds in span.items() if len(ds) >= 3 and days(min(ds), max(ds)) > 45}
    names = [st - generic for st in names]; weak = [st - generic for st in weak]
    OFFICIAL = re.compile(r'Crown Prosecution|Judiciary|Police|Constabulary|PSNI|National Crime Agency', re.I)
    pub = [(i.get('sources') or [{}])[0].get('publisher', '') for i in incidents]
    FURTHER = re.compile(r'\b(further|more|another|second|third|fourth|fifth|sixth)\b', re.I)
    refs = [set(r.upper() for r in REF_RX.findall((i.get('summary') or '') + ' ' + i.get('title', ''))) for i in incidents]
    urls = [{norm_url(s.get('url')) for s in i.get('sources', [])} for i in incidents]
    xids = [x_post_ids(i) for i in incidents]
    mids = [media_ids(i) for i in incidents]
    hnums = [headline_numbers(i) for i in incidents]
    parent = list(range(n)); csur = [set(s) for s in surs]
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    edges = []
    order = sorted(range(n), key=lambda k: incidents[k]['date'])
    for a_pos, a in enumerate(order):
        for b in order[a_pos + 1:]:
            ia, ib = incidents[a], incidents[b]
            gap = days(ia['date'], ib['date'])
            same_x = bool(xids[a] & xids[b])
            same_media = bool(mids[a] & mids[b])
            if gap > 30 and not (urls[a] & urls[b]) and not same_x and not same_media:
                if gap > 400: break
                continue
            reason = None
            sim = cos(vecs[a], vecs[b])
            shared = {x for x in names[a] & names[b] if name_df[x] <= 12}
            pa, pb = place_key(ia), place_key(ib)
            same_place = pa == pb and pa not in GENERIC_PLACES
            same_region = ia.get('region') == ib.get('region') and ia.get('region') != 'UK-wide / unspecified'
            # A region-wide label such as "South East" must not glue a story to a different region.
            if pa in GENERIC_PLACES or pb in GENERIC_PLACES:
                loose_place = same_region
            else:
                loose_place = same_place or same_region
            same_cat = ia['category'] == ib['category'] or ia['category'] in ib.get('tags', []) or ib['category'] in ia.get('tags', [])
            ra, rb = find(a), find(b)
            conflict = bool(csur[ra]) and bool(csur[rb]) and not (csur[ra] & csur[rb])   # different people named
            outcome_a, outcome_b = ia.get('stage') in ('Convicted', 'Sentenced'), ib.get('stage') in ('Convicted', 'Sentenced')
            nums_conflict = bool(hnums[a]) and bool(hnums[b]) and not (hnums[a] & hnums[b])
            # A later conviction is cross-linked, not folded into the earlier report, even inside 3 days.
            if outcome_a != outcome_b and not (urls[a] & urls[b]) and not (refs[a] & refs[b]) and not same_x and not same_media:
                continue
            if urls[a] & urls[b]: reason = 'same URL'
            elif same_media: reason = 'same media id ' + ','.join(sorted(mids[a] & mids[b]))
            elif refs[a] & refs[b]: reason = 'police ref ' + ','.join(refs[a] & refs[b])
            elif shared and gap <= 30 and (sim >= 0.12 or same_cat):
                reason = f'name: {", ".join(sorted(shared))} (sim {sim:.2f})'
            elif conflict:
                continue
            elif names[a] and names[b] and not (names[a] & names[b]) and pub[a] == pub[b]:
                continue                                                    # same desk, different named people
            elif pub[a] == pub[b] and OFFICIAL.search(pub[a]) and (sim < 0.62 or FURTHER.search(ia['title'] + ' ' + ib['title'])):
                continue                                                    # official desks publish distinct cases
            elif (FURTHER.search(ia['title']) or FURTHER.search(ib['title'])) and re.search(r'charged|charges', ia['title'] + ib['title'], re.I) and sim < 0.75:
                continue
            elif (weak[a] | names[a]) & (weak[b] | names[b]) and gap <= 3 and sim >= 0.15:
                reason = f'titled name: {", ".join(sorted((weak[a] | names[a]) & (weak[b] | names[b])))} (sim {sim:.2f})'
            elif surs[a] & surs[b] and not (names[a] and names[b]) and gap <= 3 and sim >= 0.30 and loose_place:
                reason = f'surname: {", ".join(sorted(surs[a] & surs[b]))} (sim {sim:.2f})'
            elif gap <= 14 and sim >= 0.50 and (loose_place or sim >= 0.62) and not nums_conflict:
                reason = f'text sim {sim:.2f}'
            elif gap <= 3 and same_cat and same_place and sim >= 0.30 and not nums_conflict:
                reason = f'same place+offence, sim {sim:.2f}'
            elif gap <= 3 and same_cat and loose_place and sim >= 0.40 and not nums_conflict:
                reason = f'same region+offence, sim {sim:.2f}'
            # Clips stay separate chronological entries. Incremental runs also refuse to
            # fuzzy-merge into a row that is already in the archive.
            if pinned_clip(ia) or pinned_clip(ib) or ia['id'] in preserve_ids or ib['id'] in preserve_ids:
                if urls[a] & urls[b]:
                    reason = 'same URL'
                elif same_x:
                    reason = 'same x post ' + ','.join(sorted(xids[a] & xids[b]))
                elif same_media:
                    reason = 'same media id ' + ','.join(sorted(mids[a] & mids[b]))
                elif refs[a] & refs[b]:
                    reason = 'police ref ' + ','.join(sorted(refs[a] & refs[b]))
                else:
                    reason = None
            if reason:
                if ra != rb:
                    parent[rb] = ra; csur[ra] |= csur[rb]
                edges.append((a, b, reason))
    groups = defaultdict(list)
    for k in range(n): groups[find(k)].append(k)
    strong = {(a, b) for a, b, r in edges if r.startswith(('same URL', 'same media', 'same x post', 'police ref', 'name:', 'titled name'))}
    strong |= {(b, a) for a, b in strong}
    out = []
    for g in groups.values():
        if len(g) > 2:                                                       # anti-chaining: drop weakly attached members
            keep = []
            for k in g:
                if any((k, o) in strong for o in g if o != k): keep.append(k); continue
                mean = sum(cos(vecs[k], vecs[o]) for o in g if o != k) / (len(g) - 1)
                if mean >= 0.24: keep.append(k)
                else: out.append([k]); edges.append((k, k, f'PRUNED from cluster (mean sim {mean:.2f})'))
            g = keep
        if g: out.append(g)
    groups = {k: g for k, g in enumerate(out)}
    return [[incidents[k] for k in g] for g in groups.values()], edges, names

def dedupe(incidents, audit=True, audit_since='0000', out=sys.stdout, preserve_ids=None):
    clusters, edges, names = cluster(incidents, preserve_ids=preserve_ids)
    idx = {id(i): k for k, i in enumerate(incidents)}
    merged, multi = [], []
    for c in clusters:
        # A fuzzy neighbour must not swallow an X clip. Identical posts (same URL / post id / media id / ref) still collapse.
        pinned = [i for i in c if pinned_clip(i)]
        rest = [i for i in c if not pinned_clip(i)]
        for g in _identity_groups(pinned):
            if len(g) == 1:
                merged.append(g[0])
            else:
                merged.append(merge_cluster(g)); multi.append(g)
        if len(rest) == 1:
            merged.append(rest[0])
        elif len(rest) > 1:
            merged.append(merge_cluster(rest)); multi.append(rest)
    if audit:
        reasons = defaultdict(list)
        for a, b, r in edges: reasons[a].append((b, r)); reasons[b].append((a, r))
        sel = sorted([c for c in multi if max(i['date'] for i in c) >= audit_since], key=lambda c: max(i['date'] for i in c), reverse=True)
        print(f'AUDIT: {len(incidents)} entries -> {len(merged)} stories; {len(multi)} merged clusters ({sum(len(c) for c in multi)} entries); showing {len(sel)} since {audit_since}', file=out)
        for c in sel:
            m = merge_cluster(c)
            print(f'\n== {m["date"]}  "{m["title"]}"  [{len(m["sources"])} sources, {m["verification_tier"]}]', file=out)
            for i in sorted(c, key=lambda i: i['date']):
                rs = '; '.join(sorted({r for b, r in reasons[idx[id(i)]]}))[:110]
                print(f'   - {i["date"]} {i["sources"][0].get("publisher", "")[:22]:<22} | {i["title"][:95]}  <{rs}>', file=out)
    return merged, multi

# ---------------- stage tags & cross-links ----------------
LEGAL_APPEAL = re.compile(r"\b(Court of Appeal|appeal (against|bid|over|to have|judges?)|appeal(ed|s)? (his|her|their) (sentence|conviction|jail)|lose[sd]? (bid|appeal)|"
                          r"jail term (reduced|increased|cut)|sentence (cut|reduced|increased|too lenient|appeal)|unduly lenient|reject(s|ed)? appeal|appealing sentence|bid to have)", re.I)
STAGE_TAGS = ['Breaking', 'Fresh', 'Charged', 'Convicted', 'Appeal']
def stage_tag(i, latest):
    t = i.get('title', '') + ' ' + (i.get('summary') or '')[:200]
    if LEGAL_APPEAL.search(t): return 'Appeal'
    st = i.get('stage', 'Reported')
    if st in ('Convicted', 'Sentenced'): return 'Convicted'
    if st == 'Charged': return 'Charged'
    return 'Breaking' if days(i['date'], latest) <= 2 else 'Fresh'

def assign_stage_tags(incidents):
    """Fill stage_tag only when a row does not already have one.

    Recomputing Breaking/Fresh from 'days since the newest story' on every run was
    relabelling curated X clips (Fresh -> Breaking) and rolling older Breaking rows
    forward whenever a newer day was ingested.
    """
    latest = max((i['date'] for i in incidents), default='')
    if not latest:
        return Counter()
    for i in incidents:
        if not i.get('stage_tag'):
            i['stage_tag'] = stage_tag(i, latest)
    return Counter(i.get('stage_tag') for i in incidents)

def link_stories(incidents, out=None, preserve_ids=None):
    """Cross-link Convicted stories to earlier Fresh/Breaking/Charged/Appeal posts about the same case (never merged).

    Existing link fields are left in place when the recomputed value is the same, so a re-run
    does not rewrite the record. Manual milestone links (for example an arrest clip's
    ``original_fresh_id``) are kept: only Convicted rows have those fields replaced.
    ``preserve_ids`` rows are not written at all.
    """
    preserve_ids = set(preserve_ids or ())
    C = Corpus(incidents)
    nm = [C.names(i) for i in incidents]
    strong = [x[0] | x[1] for x in nm]
    span = defaultdict(list)
    for k, st in enumerate(strong):
        for n in st: span[n].append(incidents[k]['date'])
    generic = {n for n, ds in span.items() if len(set(ds)) >= 4 and days(min(ds), max(ds)) > 400}
    strong = [st - generic for st in strong]
    refs = [set(r.upper() for r in REF_RX.findall((i.get('summary') or '') + ' ' + i.get('title', ''))) for i in incidents]
    vecs = [C.vec(i) for i in incidents]
    fresh_of, links_of, later_of = {}, {}, {}
    pairs = []
    for a, ia in enumerate(incidents):
        if ia.get('stage_tag') != 'Convicted': continue
        cands = []
        for b, ib in enumerate(incidents):
            if b == a or ib['date'] >= ia['date'] or ib.get('stage_tag') == 'Convicted': continue
            gap = days(ia['date'], ib['date'])
            if gap > 1200: continue
            sim = cos(vecs[a], vecs[b]); why = None
            if refs[a] & refs[b]: why = 'police ref'
            elif strong[a] & strong[b] and (sim >= 0.10 or ia['category'] == ib['category']): why = 'name: ' + ', '.join(sorted(strong[a] & strong[b]))
            elif place_key(ia) == place_key(ib) and place_key(ia) not in GENERIC_PLACES and ia['category'] == ib['category'] and sim >= 0.42:
                why = f'place+offence sim {sim:.2f}'
            if why: cands.append((b, why))
        if not cands: continue
        order = {'Breaking': 0, 'Fresh': 0, 'Appeal': 1, 'Charged': 2}
        cands.sort(key=lambda c: (order.get(incidents[c[0]]['stage_tag'], 3), incidents[c[0]]['date']))
        fresh_of[ia['id']] = incidents[cands[0][0]]['id']
        links_of[ia['id']] = [incidents[b]['id'] for b, _ in sorted(cands, key=lambda c: incidents[c[0]]['date'])]
        for b, why in cands:
            ib = incidents[b]
            later_of.setdefault(ib['id'], []).append(ia['id'])
            links_of.setdefault(ib['id'], [])
            if ia['id'] not in links_of[ib['id']]: links_of[ib['id']].append(ia['id'])
            pairs.append((ia, ib, why))
    def _set(i, key, value):
        if i['id'] in preserve_ids: return
        if i.get(key) != value: i[key] = value
    def _clear(i, key):
        if i['id'] in preserve_ids: return
        if key in i: i.pop(key)
    for i in incidents:
        if i.get('stage_tag') == 'Convicted':
            if i['id'] in fresh_of: _set(i, 'original_fresh_id', fresh_of[i['id']])
            else: _clear(i, 'original_fresh_id')
            if i['id'] in links_of and i['id'] in fresh_of: _set(i, 'linked_story_ids', links_of[i['id']])
            elif i['id'] not in fresh_of: _clear(i, 'linked_story_ids')
        elif i['id'] in links_of: _set(i, 'linked_story_ids', links_of[i['id']])
        if i['id'] in later_of: _set(i, 'later_update_ids', later_of[i['id']])
        elif i.get('later_update_ids'): _clear(i, 'later_update_ids')
    if out:
        print(f'\nCROSS-LINKS: {len({id(a) for a, _, _ in pairs})} Convicted stories linked to {len({id(b) for _, b, _ in pairs})} earlier reports ({len(pairs)} links)', file=out)
        for ia, ib, why in sorted(pairs, key=lambda x: x[0]['date'], reverse=True):
            print(f'   {ia["date"]} CONVICTED "{ia["title"][:70]}"  <-  {ib["date"]} {ib["stage_tag"].upper()} "{ib["title"][:60]}"  <{why}>', file=out)
    return pairs

def _restore_preserved(merged, multi, originals):
    """Put pre-existing rows back byte-for-byte after an incremental dedupe.

    A new row that is the same document as an existing one (URL, X post id or police ref)
    is dropped instead of being folded into the stored row. Any other new row that a merge
    swallowed is put back on its own.
    """
    preserve_ids = set(originals)
    drop_new = set()
    readd = []
    present = {i['id'] for i in merged}
    for c in multi:
        old = [i for i in c if i['id'] in preserve_ids]
        new = [i for i in c if i['id'] not in preserve_ids]
        if not old:
            continue
        for n in new:
            if any(same_document(n, o) for o in old):
                drop_new.add(n['id'])
            elif n['id'] not in present:
                readd.append(n)
    out, seen = [], set()
    for i in merged:
        if i['id'] in drop_new:
            continue
        out.append(originals[i['id']] if i['id'] in originals else i)
        seen.add(i['id'])
    for n in readd:
        if n['id'] not in seen and n['id'] not in drop_new:
            out.append(n); seen.add(n['id'])
    for pid, rec in originals.items():
        if pid not in seen:
            out.append(rec); seen.add(pid)
    return out

def process(doc, audit_since='2026-12-01', out=sys.stdout, preserve_ids=None):
    """Full pipeline used by collect.py and main(): dedupe -> stage tags -> cross-links.

    ``preserve_ids`` is the set of story ids already in the archive. Incremental collect
    passes it so those rows are not fuzzy-merged, relabelled or otherwise rewritten.
    """
    preserve_ids = set(preserve_ids or ())
    originals = {i['id']: copy.deepcopy(i) for i in doc['incidents'] if i['id'] in preserve_ids}
    merged, multi = dedupe(doc['incidents'], audit_since=audit_since, out=out, preserve_ids=preserve_ids)
    if originals:
        merged = _restore_preserved(merged, multi, originals)
    tags = assign_stage_tags(merged)
    pairs = link_stories(merged, out=out, preserve_ids=preserve_ids)
    if originals:
        # Stage tags and cross-links must not rewrite a stored row either.
        have = set()
        stamped = []
        for i in merged:
            stamped.append(originals[i['id']] if i['id'] in originals else i)
            have.add(i['id'])
        for pid, rec in originals.items():
            if pid not in have:
                stamped.append(rec)
        merged = stamped
    doc['incidents'] = merged
    print(f'\nSTAGE TAGS: {dict(tags)}', file=out)
    return merged, multi, tags, pairs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--since', default='2026-12-01', help='audit log window')
    a = ap.parse_args()
    doc = json.loads((DATA / 'incidents.json').read_text())
    before = len(doc['incidents'])
    merged, multi, tags, pairs = process(doc, audit_since=a.since)
    print(f'\n{before} -> {len(merged)} entries ({before - len(merged)} duplicates merged into {len(multi)} stories)')
    if not a.dry_run:
        sys.path.insert(0, str(ROOT))
        from collect import save_incidents
        save_incidents(doc); print('saved', DATA / 'incidents.json')

if __name__ == '__main__':
    main()
