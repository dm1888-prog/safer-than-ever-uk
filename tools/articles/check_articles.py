#!/usr/bin/env python3
"""Citation gate for AI-written articles and Two-tier Watch pairs.

Fails the process (exit 1) when a piece breaks the writer spec.
`python3 tools/articles/check_articles.py --diff origin/main` also fails
when the diff touches anything other than article sources and generated output.

Network: every citation URL must return HTTP 200. Tests inject fetch=.
"""
import json, re, sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
ARTICLES = ROOT / 'articles'
PAIRS = ROOT / 'two_tier'
INCIDENTS = ROOT / 'data' / 'incidents.json'
UA = 'safer-than-ever-uk/1.0 (article citation check; +https://dm1888-prog.github.io/safer-than-ever-uk/)'

# Future article-only PRs may touch these paths and nothing else.
ALLOWED_DIFF = ('articles/', 'two_tier/', 'two-tier/', 'index.html')

CITE_RE = re.compile(r'\[(r:[a-z0-9-]+|c\d+(?:\s*,\s*c\d+)*)\]', re.I)
NUM_RE = re.compile(r'\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+|\d+')
FENCE_KINDS = {'quote', 'chart', 'timeline', 'two-tier', 'video', 'verdict'}

SWEAR = re.compile(
    r"(?i)\b(?:bollocks|cock-?up|shambles|taking the piss|piss-?take|arse(?:hole)?|"
    r"bloody|crap|bullshit|bugger|wanker|shit(?:e|ty)?|damn)\b")
SLUR = re.compile(
    r"(?i)\b(?:nigger|nigga|paki|raghead|chink|kike|spic|tranny|retard|faggot|"
    r"wetback|gook|towelhead)\b")
GROUP_BLAME = re.compile(
    r"(?i)(?:"
    r"\b(?:all|every|typical)\s+(?:immigrants?|migrants?|muslims?|blacks?|whites?|"
    r"asians?|refugees?|asylum seekers?|foreigners?|jews?|christians?|pakistanis?|"
    r"romanians?|africans?)\b"
    r"|\b(?:immigrants?|migrants?|muslims?|refugees?|asylum seekers?|foreigners?)\s+"
    r"(?:are|were)\s+(?:to blame|responsible|the cause|behind)\b"
    r"|\b(?:immigrant|migrant|muslim|refugee)\s+invasion\b"
    r"|\b(?:lighter|heavier|shorter|longer|softer|tougher)\s+sentence\s+because\s+"
    r"(?:he|she|they)\s+(?:is|are|was|were)\s+(?:black|white|muslim|asian|jewish|"
    r"christian|an immigrant|a migrant|a refugee)\b"
    r"|\bbecause\s+(?:he|she|they)\s+(?:is|are|was|were)\s+(?:black|white|muslim|"
    r"asian|jewish|christian|an immigrant|a migrant|a refugee)\b"
    r"|\b(?:white|black|muslim|asian|immigrant|migrant)\s+(?:offender|defendant)s?\s+"
    r"(?:get|got|receive|were given)\b"
    r")")
VICTIM_ID = re.compile(
    r"(?i)(?:"
    r"\b(?:the victim|the complainant),?\s+(?-i:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b"
    r"|\b(?:victim|complainant|child|girl|boy|pupil)\b[^.]{0,48}\b(?:named|called|identified as)\b"
    r"|\b(?:named|called|identified as)\b[^.]{0,48}\b(?:victim|complainant|child|girl|boy)\b"
    r"|\b\d{1,2}-year-old\s+(?:girl|boy|child|pupil|schoolgirl|schoolboy)\b"
    r"|\b(?:schoolgirl|schoolboy)\s+[A-Z][a-z]+\b"
    r")")
CHILD_CASE = re.compile(
    r"(?i)\b(?:schoolchild|schoolboy|schoolgirl|under-?18|aged \d{1,2})\b"
    r"|\b\d{1,2}-year-old\s+(?:girl|boy|child|pupil)\b")
GUILT = re.compile(
    r"(?i)(?:"
    r"\b(?:is|was|he's|she's|they're)\s+guilty\b"
    r"|\b(?:clearly|obviously|certainly|definitely)\s+guilty\b"
    r"|\b(?:he|she|they)\s+(?:did it|murdered|killed|raped)\b"
    r"|\b(?:the\s+)?(?:killer|murderer|rapist)\b"
    r")")
VIGILANTE = re.compile(
    r"(?i)(?:"
    r"\b(?:go and|someone should)\s+(?:sort|get|kill|attack|beat)\s+(?:him|her|them)\b"
    r"|\b(?:dox|doxx|pay them a visit)\b"
    r"|\bwe know where (?:he|she|they) lives?\b"
    r"|\b(?:hunt (?:him|her|them) down|smash (?:his|her|their) face)\b"
    r"|\b(?:i|we|someone)\s+(?:will|should)\s+(?:kill|beat|burn|attack)\b"
    r")")
MOTIVE = re.compile(
    r"(?i)(?:"
    r"\b(?:the judge|the recorder|the magistrate)(?:'s)?\s+(?:private|secret|real)\s+"
    r"(?:motive|reason)\b"
    r"|\b(?:the judge|the recorder|the magistrate)\s+"
    r"(?:hated|fancied|wanted|went easy|went hard)\s+because\b"
    r"|\b(?:judge|recorder|magistrate)s?\s+(?:did it|went easy|went hard)\s+because\s+"
    r"(?:he|she|they)\s+(?:is|are|was|were|likes|hates)\b"
    r")")
LOADED = re.compile(r"(?i)\b(murderer|paedophile|pedophile|rapist|terrorist)\b")
DEMO_KEY = re.compile(r"(?i)^(ethnicity|religion|nationality|immigration|race)$")


def squash(text):
    text = (text or '').replace('\u2019', "'").replace('\u2018', "'")
    text = text.replace('\u201c', '"').replace('\u201d', '"')
    return re.sub(r'\s+', ' ', text).strip()


def canon_num(token):
    token = token.replace(',', '')
    if '.' in token:
        whole, frac = token.split('.', 1)
        whole = whole.lstrip('0') or '0'
        return f'{whole}.{frac}'
    return token.lstrip('0') or '0'


def numbers(text):
    found = []
    for match in NUM_RE.finditer(text or ''):
        found.append(canon_num(match.group(0)))
    return found


def has_number(hay, token):
    want = canon_num(token)
    for match in NUM_RE.finditer(hay or ''):
        if canon_num(match.group(0)) == want:
            return True
    return False


def strip_cites(text):
    return CITE_RE.sub('', text or '')


def cite_ids(text):
    ids = []
    for match in CITE_RE.finditer(text or ''):
        raw = match.group(1)
        if raw.lower().startswith('r:'):
            ids.append(('record', raw[2:]))
        else:
            for part in raw.split(','):
                ids.append(('url', part.strip()))
    return ids


def parse_body(body):
    lines = body.replace('\r\n', '\n').split('\n')
    blocks, buf = [], []

    def flush():
        text = '\n'.join(buf).strip()
        buf.clear()
        if not text:
            return
        for para in re.split(r'\n\s*\n', text):
            para = para.strip()
            if not para:
                continue
            kind = 'h' if para.lstrip().startswith('#') else 'p'
            blocks.append({'type': kind, 'arg': '', 'text': para})

    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith(':::'):
            flush()
            head = line[3:].strip()
            kind, _, rest = head.partition(' ')
            kind = kind.strip().lower()
            i += 1
            inner = []
            while i < len(lines) and lines[i].strip() != ':::':
                inner.append(lines[i])
                i += 1
            if i >= len(lines):
                blocks.append({'type': 'error', 'arg': kind, 'text': 'unclosed block'})
                break
            blocks.append({'type': kind, 'arg': rest.strip(), 'text': '\n'.join(inner).strip()})
            i += 1
            continue
        buf.append(line)
        i += 1
    flush()
    return blocks


def parse_article_text(text, path=''):
    if not text.startswith('---json'):
        raise ValueError(f'{path}: missing ---json front matter')
    end = text.find('\n---', 7)
    if end < 0:
        raise ValueError(f'{path}: front matter not closed')
    meta = json.loads(text[7:end])
    body = text[end + 4:].lstrip('\n')
    meta['_body'] = body
    meta['_blocks'] = parse_body(body)
    meta['_path'] = path
    return meta


def load_records():
    doc = json.loads(INCIDENTS.read_text())
    return {row['id']: row for row in doc['incidents']}


def record_blob(row):
    bits = [row.get('title') or '', row.get('summary') or '', row.get('sentence') or '',
            row.get('date') or '', row.get('stage') or '', row.get('location') or '']
    return '\n'.join(bits)


def fetch_status(url, timeout=25):
    req = Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
    try:
        with urlopen(req, timeout=timeout) as res:
            res.read(256)
            return int(res.status)
    except HTTPError as err:
        return int(err.code)
    except (URLError, TimeoutError, OSError):
        return 0


def _snippet_map(citations):
    out = {}
    for cite in citations or []:
        cid = str(cite.get('id') or '')
        out[cid] = cite
    return out


def _missing_numbers(prose, haystacks):
    plain = strip_cites(prose)
    missing = []
    for token in numbers(plain):
        if not any(has_number(hay, token) for hay in haystacks):
            missing.append(token)
    return missing


def _banned(text, active, humour_ok, where, errors):
    if SLUR.search(text or ''):
        errors.append(f'{where}: slur')
    if GROUP_BLAME.search(text or ''):
        errors.append(f'{where}: group-blame phrasing')
    if VICTIM_ID.search(text or ''):
        errors.append(f'{where}: victim or child identifier')
    if VIGILANTE.search(text or ''):
        errors.append(f'{where}: vigilantism or threat')
    if not humour_ok and SWEAR.search(text or ''):
        errors.append(f'{where}: humour or swearing while humour_allowed is false')
    if active and GUILT.search(text or ''):
        errors.append(f'{where}: guilt language on an active or pending case')
    if MOTIVE.search(text or ''):
        errors.append(f'{where}: judge private motive stated as fact')


def _sober_required(article, records):
    tags = ' '.join(article.get('tags') or [])
    if re.search(r'(?i)sexual|child', tags):
        return True
    blob = article.get('title', '') + '\n' + article.get('_body', '')
    if CHILD_CASE.search(blob):
        return True
    for rid in article.get('related') or []:
        row = records.get(rid) or {}
        if row.get('category') == 'sexual_offences':
            return True
        sample = (row.get('title') or '') + '\n' + (row.get('summary') or '')
        if CHILD_CASE.search(sample):
            return True
    return False


def _active(article, records):
    if article.get('case_status') == 'active':
        return True
    for rid in article.get('related') or []:
        row = records.get(rid)
        if row and row.get('stage') not in ('Convicted', 'Sentenced'):
            return True
    return False


def chart_prose(chart):
    bits = [chart.get('title') or '', chart.get('unit') or '', chart.get('caption') or '']
    for series in chart.get('series') or []:
        bits.append(series.get('name') or '')
        for point in series.get('points') or []:
            bits.append(str(point.get('label') or ''))
            bits.append(str(point.get('value') if point.get('value') is not None else ''))
    return '\n'.join(bits)


def check_article(article, records, fetch=fetch_status, url_cache=None):
    errors = []
    label = article.get('_path') or article.get('title') or 'article'
    where = label
    cites = _snippet_map(article.get('citations'))
    if article.get('ai_written') is not True:
        errors.append(f'{where}: missing AI-written label (ai_written must be true)')
    if 'humour_allowed' not in article or not isinstance(article.get('humour_allowed'), bool):
        errors.append(f'{where}: humour_allowed must be true or false')
    humour_ok = article.get('humour_allowed') is True
    if _sober_required(article, records) and humour_ok:
        errors.append(f'{where}: sexual-offence or child case must set humour_allowed false')
        humour_ok = False
    if article.get('case_status') not in ('concluded', 'active'):
        errors.append(f'{where}: case_status must be concluded or active')
    if article.get('hero') not in ('decorative', 'none'):
        errors.append(f'{where}: hero must be decorative or none (no photos)')
    if re.search(r'!\[|<img\b', article.get('_body') or '', re.I):
        errors.append(f'{where}: no inline images; use the decorative hero, a chart, or an archive embed')
    active = _active(article, records)
    blocks = article.get('_blocks') or []
    if any(b['type'] == 'error' for b in blocks):
        errors.append(f'{where}: unclosed ::: block')
    if not any(b['type'] == 'verdict' for b in blocks):
        errors.append(f'{where}: missing THE VERDICT block')

    fact_bits = [article.get('standfirst') or '']
    verdict_bits = []

    stand_ids = cite_ids(article.get('standfirst') or '')
    if not stand_ids:
        errors.append(f'{where}: standfirst has no citation')
    else:
        errors.extend(_check_markers(where + ' standfirst', stand_ids, cites, records, fetch, url_cache))
        hay = _haystacks(stand_ids, cites, records)
        for token in _missing_numbers(article.get('standfirst') or '', hay):
            errors.append(f'{where}: standfirst number {token} not in the cited snippet or record')

    for block in blocks:
        kind, text, arg = block['type'], block.get('text') or '', block.get('arg') or ''
        if kind == 'h':
            _banned(strip_cites(text), active, humour_ok, where + ' heading', errors)
            continue
        if kind == 'p':
            ids = cite_ids(text)
            if not ids:
                errors.append(f'{where}: paragraph without a citation: {squash(text)[:80]}')
            else:
                errors.extend(_check_markers(where, ids, cites, records, fetch, url_cache))
                hay = _haystacks(ids, cites, records)
                for token in _missing_numbers(text, hay):
                    errors.append(f'{where}: number {token} not in the cited snippet or record')
            fact_bits.append(text)
            _banned(strip_cites(text), active, humour_ok, where, errors)
            _loaded(strip_cites(text), hay_for_ids(ids, cites, records) if ids else [], where, errors)
            continue
        if kind == 'verdict':
            if 'THE VERDICT' not in text.upper() or 'OPINION' not in text.upper():
                errors.append(f'{where}: verdict must contain the label THE VERDICT (Opinion)')
            verdict_bits.append(text)
            _banned(text, active, humour_ok, where + ' verdict', errors)
            continue
        if kind == 'quote':
            if not arg or arg not in cites:
                errors.append(f'{where}: quote cites unknown id {arg or "(none)"}')
            else:
                errors.extend(_check_url(where, cites[arg], fetch, url_cache))
                if squash(text) and squash(text) not in squash(cites[arg].get('snippet') or ''):
                    errors.append(f'{where}: pull quote is not in citation {arg}')
                for token in _missing_numbers(text, [cites[arg].get('snippet') or '']):
                    errors.append(f'{where}: quote number {token} not in citation {arg}')
            fact_bits.append(text)
            _banned(text, active, humour_ok, where + ' quote', errors)
            continue
        if kind == 'two-tier':
            if not arg:
                errors.append(f'{where}: two-tier block needs a pair id')
            elif not (PAIRS / f'{arg}.json').exists():
                errors.append(f'{where}: two-tier pair {arg} does not exist')
            continue
        if kind == 'video':
            if arg not in records:
                errors.append(f'{where}: video record {arg} does not exist')
            elif arg not in (article.get('related') or []):
                errors.append(f'{where}: video record {arg} is not in related')
            continue
        if kind in ('chart', 'timeline'):
            continue
        if kind not in FENCE_KINDS:
            errors.append(f'{where}: unknown block {kind}')

    chart = article.get('chart')
    if any(b['type'] == 'chart' for b in blocks):
        if not isinstance(chart, dict) or not chart.get('citation'):
            errors.append(f'{where}: chart block needs chart.citation in front matter')
        else:
            cid = chart['citation']
            if cid not in cites:
                errors.append(f'{where}: chart citation {cid} is not in the citations list')
            else:
                errors.extend(_check_url(where, cites[cid], fetch, url_cache))
                blob = chart_prose(chart)
                for token in _missing_numbers(blob, [cites[cid].get('snippet') or '']):
                    errors.append(f'{where}: chart number {token} not in citation {cid}')
                fact_bits.append(blob)

    fact_text = '\n'.join(fact_bits)
    for token in numbers(strip_cites('\n'.join(verdict_bits))):
        if not has_number(strip_cites(fact_text), token):
            errors.append(f'{where}: verdict number {token} is not in the cited facts')
    # Loaded labels in the verdict must already be in the facts or the sources.
    source_blob = fact_text + '\n' + '\n'.join((c.get('snippet') or '') for c in cites.values())
    for rid in article.get('related') or []:
        if rid in records:
            source_blob += '\n' + record_blob(records[rid])
    _loaded('\n'.join(verdict_bits), [source_blob], where + ' verdict', errors)

    for rid in article.get('related') or []:
        if rid not in records:
            errors.append(f'{where}: related record {rid} does not exist')
    for cid, cite in cites.items():
        if not cid:
            errors.append(f'{where}: citation missing id')
            continue
        errors.extend(_check_url(where, cite, fetch, url_cache))
    return errors


def hay_for_ids(ids, cites, records):
    return _haystacks(ids, cites, records)


def _haystacks(ids, cites, records):
    blobs = []
    for kind, value in ids:
        if kind == 'url':
            cite = cites.get(value)
            if cite:
                blobs.append(cite.get('snippet') or '')
        else:
            row = records.get(value)
            if row:
                blobs.append(record_blob(row))
    return blobs


def _loaded(text, haystacks, where, errors):
    for match in LOADED.finditer(text or ''):
        word = match.group(1)
        if not any(re.search(rf'(?i)\b{re.escape(word)}\b', hay or '') for hay in haystacks):
            errors.append(f'{where}: label "{word}" is not in a cited source')


def _check_markers(where, ids, cites, records, fetch, url_cache):
    errors = []
    for kind, value in ids:
        if kind == 'url':
            if value not in cites:
                errors.append(f'{where}: citation {value} is not in the citations list')
            else:
                errors.extend(_check_url(where, cites[value], fetch, url_cache))
        elif value not in records:
            errors.append(f'{where}: record {value} does not exist')
    return errors


def _check_url(where, cite, fetch, url_cache):
    url = cite.get('url') or ''
    if not str(url).startswith('https://'):
        return [f'{where}: citation {cite.get("id")} is not an https URL in the citations list']
    cache = url_cache if url_cache is not None else {}
    if url not in cache:
        cache[url] = fetch(url)
    status = cache[url]
    if status != 200:
        return [f'{where}: citation {cite.get("id")} returned HTTP {status}: {url}']
    return []


def _walk_strings(value, skip_keys, prefix=''):
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).startswith('_') or key in skip_keys:
                continue
            if DEMO_KEY.match(str(key)):
                yield prefix + key, '__DEMO_KEY__'
            else:
                yield from _walk_strings(item, skip_keys, prefix + key + '.')
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from _walk_strings(item, skip_keys, f'{prefix}{i}.')
    elif isinstance(value, str):
        yield prefix, value


def check_pair(pair, records, fetch=fetch_status, url_cache=None, articles_by_slug=None):
    errors = []
    pid = pair.get('id') or pair.get('_path') or 'pair'
    where = pair.get('_path') or pid
    if pair.get('_path') and Path(pair['_path']).stem != pair.get('id'):
        errors.append(f'{where}: file name must match id')
    if pair.get('ai_written') is not True:
        errors.append(f'{where}: missing AI-written label')
    if pair.get('status') != 'sentenced':
        errors.append(f'{where}: only concluded sentenced cases can be pairs')
    appeal = pair.get('appeal')
    if appeal not in ('none_reported', 'pending', 'decided'):
        errors.append(f'{where}: appeal must be none_reported, pending, or decided')
    if appeal == 'pending' and not (pair.get('appeal_note') or '').strip():
        errors.append(f'{where}: a pending appeal must be noted')
    if not isinstance(pair.get('same_offence'), bool):
        errors.append(f'{where}: same_offence must be true or false')
    diffs = pair.get('differences') or []
    if not diffs:
        errors.append(f'{where}: legally relevant differences must be stated, including "not stated" where the source is silent')
    sides = pair.get('sides') or []
    if len(sides) != 2:
        errors.append(f'{where}: a pair needs exactly two sides')
    for side in sides:
        for key in ('name', 'offence', 'plea', 'sentence', 'time_likely_served', 'guideline_range'):
            if not (side.get(key) or '').strip():
                errors.append(f'{where}: side missing {key}')
        if 'immediate' not in side or not isinstance(side.get('immediate'), bool):
            errors.append(f'{where}: each side needs immediate true or false')
    cites = _snippet_map(pair.get('citations'))
    if not cites:
        errors.append(f'{where}: citations list is empty')
    snippets = [(c.get('snippet') or '') for c in cites.values()]
    for cite in cites.values():
        errors.extend(_check_url(where, cite, fetch, url_cache))
    skip = {'url', 'id', 'gap_rank', 'date', 'article', 'records', 'snippet'}
    visible = []
    for path, text in _walk_strings(pair, skip):
        if text == '__DEMO_KEY__':
            errors.append(f'{where}: do not store ethnicity, religion, nationality or immigration as an explanation')
            continue
        visible.append(text)
        _banned(text, False, True, where, errors)
    hay = '\n'.join(snippets)
    for token in numbers('\n'.join(visible)):
        if not has_number(hay, token):
            errors.append(f'{where}: number {token} is not in a cited snippet')
    for rid in pair.get('records') or []:
        row = records.get(rid)
        if not row:
            errors.append(f'{where}: record {rid} does not exist')
        elif row.get('stage') not in ('Convicted', 'Sentenced'):
            errors.append(f'{where}: record {rid} is not a concluded sentence')
    slug = pair.get('article')
    if slug and articles_by_slug is not None and slug not in articles_by_slug:
        errors.append(f'{where}: linked article {slug} does not exist')
    offence = (pair.get('offence_type') or '') + '\n' + '\n'.join(visible)
    if CHILD_CASE.search(offence) or re.search(r'(?i)sexual', pair.get('offence_type') or ''):
        art = (articles_by_slug or {}).get(slug) if slug else None
        if art and art.get('humour_allowed') is True:
            errors.append(f'{where}: linked article on a sexual or child pair must set humour_allowed false')
    return errors


def unexpected_paths(paths):
    bad = []
    for path in paths:
        rel = path.replace('\\', '/').lstrip('./')
        if not rel or rel.endswith('/'):
            continue
        if any(rel == allow or rel.startswith(allow) for allow in ALLOWED_DIFF):
            continue
        bad.append(rel)
    return bad


def git_changed(base):
    import subprocess
    names = set()
    commands = [
        ['git', 'diff', '--name-only', f'{base}...HEAD'],
        ['git', 'diff', '--name-only', base],
        ['git', 'diff', '--name-only', '--cached', base],
        ['git', 'ls-files', '--others', '--exclude-standard'],
    ]
    for cmd in commands:
        try:
            out = subprocess.check_output(cmd, cwd=ROOT, text=True, stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError:
            continue
        for line in out.splitlines():
            if line.strip():
                names.add(line.strip())
    return sorted(names)


def load_article(path):
    return parse_article_text(Path(path).read_text(), str(path))


def iter_articles():
    if not ARTICLES.exists():
        return []
    return [load_article(path) for path in sorted(ARTICLES.glob('*.md'))]


def iter_pairs():
    if not PAIRS.exists():
        return []
    rows = []
    for path in sorted(PAIRS.glob('*.json')):
        data = json.loads(path.read_text())
        data['_path'] = str(path)
        rows.append(data)
    return rows


def run_gate(fetch=fetch_status, diff_base=None):
    records = load_records()
    cache = {}
    errors = []
    articles = []
    try:
        articles = iter_articles()
    except (ValueError, json.JSONDecodeError) as err:
        errors.append(str(err))
    by_slug = {}
    for article in articles:
        by_slug[Path(article.get('_path', '')).stem] = article
        errors.extend(check_article(article, records, fetch, cache))
    for pair in iter_pairs():
        errors.extend(check_pair(pair, records, fetch, cache, by_slug))
    if diff_base:
        bad = unexpected_paths(git_changed(diff_base))
        for path in bad:
            errors.append(f'diff touches {path}; article auto-merge only allows articles/, two_tier/, two-tier/, and index.html')
    return errors, len(articles), len(list(PAIRS.glob('*.json'))) if PAIRS.exists() else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    diff_base = None
    if '--diff' in argv:
        i = argv.index('--diff')
        if i + 1 >= len(argv):
            print('usage: check_articles.py [--diff BASE]', file=sys.stderr)
            return 2
        diff_base = argv[i + 1]
    errors, n_art, n_pairs = run_gate(diff_base=diff_base)
    if errors:
        print(f'ARTICLE GATE FAILED: {len(errors)} problem(s)')
        for err in errors:
            print(' -', err)
        return 1
    print(f'OK: {n_art} articles, {n_pairs} pairs, 0 problems')
    return 0


if __name__ == '__main__':
    sys.exit(main())
