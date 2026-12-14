#!/usr/bin/env python3
"""Safer Than Ever UK - multi-source collector.

Usage:
  python3 collect.py                 # poll every enabled feed in data/feeds.json (last 14 days), add new items
  python3 collect.py --dry-run       # show what would be added, write nothing
  python3 collect.py --rebuild       # ... then run build.py
  python3 collect.py --days 30       # look-back window for feed items
  python3 collect.py --backfill cps --since 2024-01-01      # CPS news archive (Tier 1)
  python3 collect.py --backfill judiciary-scot --since 2024-01-01

Rules: only items whose title/summary match an offence keyword AND a case-stage keyword are kept;
summaries are the publisher's own standfirst text (never generated); every item keeps its source URL.
Standard library + requests + beautifulsoup4 only.
"""
import argparse, json, re, sys, time, html, hashlib, subprocess, datetime as dt
from pathlib import Path
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
import requests

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; SaferThanEverUK-archive/1.0; +https://dm1888-prog.github.io/safer-than-ever-uk/)'}

CATEGORIES = ['attempted_abduction', 'murder_homicide', 'knife_crime', 'firearms_drugs', 'sexual_offences',
              'domestic_abuse', 'robbery', 'public_disorder', 'violent_assault', 'other_serious']
RULES = [
    ('attempted_abduction', r'\b(abduct\w*|kidnap\w*|snatch(ed)? (a |the )?(child|girl|boy))'),
    ('murder_homicide', r'\b(murder\w*|manslaughter|homicide|killed|killing|unlawful(ly)? kill\w*)\b'),
    ('knife_crime', r'\b(knife|knives|stab\w*|machete|bladed|blade|zombie knife|sword)\b'),
    ('firearms_drugs', r'\b(firearms?|guns?|shot|shooting|ammunition|pistol|shotgun|cocaine|heroin|cannabis|drugs? (supply|deal\w*|trafficking|gang|line)|county lines)\b'),
    ('sexual_offences', r'\b(rape\w*|raping|sexual\w*|indecent|grooming|paedophile|child abuse|voyeur\w*|upskirt\w*|sexually)\b'),
    ('domestic_abuse', r'\b(domestic abuse|domestic violence|coercive|controlling behaviour|stalk\w*|strangl\w*|partner)\b'),
    ('robbery', r'\b(robber\w*|robbed|mugg\w*|carjack\w*|raid(ed)?)\b'),
    ('public_disorder', r'\b(riot\w*|violent disorder|disorder|affray)\b'),
    ('violent_assault', r'\b(assault\w*|attack\w*|punch\w*|grievous bodily harm|GBH|wounding|beat(en|ing)?|violence|violent)\b'),
    ('other_serious', r'\b(terror\w*|arson\w*|modern slavery|trafficking|acid|corrosive|explosive|hostage)\b'),
]
STAGES = [
    ('Sentenced', r'\b(jailed|sentenced|imprisoned|detained|life sentence|locked up|given (a )?(suspended|life)|minimum term|years? in prison|behind bars)\b'),
    ('Convicted', r'\b(convicted|found guilty|guilty of|admits?|admitted|pleaded guilty|pleads guilty)\b'),
    ('Charged', r'\b(charged|charges?|accused|in court|appears? in court|remanded|on trial|trial)\b'),
    ('Arrested', r'\b(arrest\w*|held|detained by police)\b'),
    ('Reported', r'\b(appeal|cctv|police (are )?(searching|hunt|investigat\w*)|witness\w*|incident|injured|died|death)\b'),
]
EXCLUDE = r'\b(fraud\w*|scam\w*|tax|HMRC|benefit|VAT|bribery|money laundering|health and safety|speeding|driving|driver|crash|collision|motorist|planning|cyber exercise|exercise|podcast|appeal court rejects)\b'

GAZ_FILE = DATA / 'gazetteer.json'
GAZ = json.loads(GAZ_FILE.read_text()) if GAZ_FILE.exists() else {}
NATION_OF = {'Scotland': 'Scotland', 'Wales': 'Wales', 'Northern Ireland': 'Northern Ireland'}

def clean(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))
    return re.sub(r'\s+', ' ', s).strip()

def classify(text):
    t = text.replace('attempted murder', 'attempted-mrdr').replace('Attempted murder', 'attempted-mrdr')
    tags = [c for c, rx in RULES if re.search(rx, t, re.I)]
    if 'attempted-mrdr' in t and 'violent_assault' not in tags:
        tags.append('violent_assault')
    if not tags:
        return None, []
    order = {c: n for n, c in enumerate(CATEGORIES)}
    tags = sorted(set(tags), key=order.get)
    return tags[0], tags

def stage_of(text):
    for s, rx in STAGES:
        if re.search(rx, text, re.I):
            return s
    return None

def geo(text, default_region=None, default_nation=None):
    best = None
    for place, (region, nation) in GAZ.items():
        m = re.search(r'\b' + re.escape(place) + r'\b', text)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), place, region, nation)
    if best:
        return best[1], best[2], best[3]
    return None, default_region or 'UK-wide / unspecified', default_nation or 'United Kingdom'

def slugify(s, n=60):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:n].strip('-')

def make_id(date, title, url):
    return f"{date}-{slugify(title, 50)}-{hashlib.sha1(url.encode()).hexdigest()[:6]}"

def norm_title(t):
    return ' '.join(sorted(set(w for w in re.findall(r'[a-z]{4,}', t.lower()))))

# ---------------- storage ----------------
def load_incidents():
    return json.loads((DATA / 'incidents.json').read_text())

def save_incidents(doc):
    inc = doc['incidents']
    inc.sort(key=lambda i: (i['date'], i['id']), reverse=True)
    doc['generated'] = dt.date.today().isoformat()
    doc['count'] = len(inc)
    (DATA / 'incidents.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    shard = DATA / 'incidents'
    shard.mkdir(exist_ok=True)
    for f in shard.glob('*.json'):
        f.unlink()
    months = {}
    for i in inc:
        months.setdefault(i['date'][:7], []).append(i)
    for m, items in months.items():
        (shard / f'{m}.json').write_text(json.dumps({'month': m, 'count': len(items), 'incidents': items}, ensure_ascii=False, indent=1))

class Deduper:
    def __init__(self, incidents):
        self.urls = {s['url'].split('?')[0].rstrip('/') for i in incidents for s in i.get('sources', [])}
        self.ids = {i['id'] for i in incidents}
        self.titles = {}
        for i in incidents:
            self.titles.setdefault(i['date'][:7], []).append(set(norm_title(i['title']).split()))
    def seen(self, url, title, date):
        if url.split('?')[0].rstrip('/') in self.urls:
            return True
        words = set(norm_title(title).split())
        if len(words) >= 4:
            for w in self.titles.get(date[:7], []):
                if w and len(words & w) / len(words | w) >= 0.7:
                    return True
        return False
    def add(self, inc):
        self.ids.add(inc['id'])
        for s in inc['sources']:
            self.urls.add(s['url'].split('?')[0].rstrip('/'))
        self.titles.setdefault(inc['date'][:7], []).append(set(norm_title(inc['title']).split()))

def build_incident(feed, title, url, date, summary, extra_text='', region_hint=None, nation_hint=None):
    text = f'{title}. {summary} {extra_text}'
    if re.search(EXCLUDE, title, re.I):
        return None
    cat, tags = classify(text)
    st = stage_of(f'{title}. {summary}')
    if not cat or not st:
        return None
    if st == 'Reported' and not re.search(r'\b(police|appeal|cctv|officers?)\b', text, re.I):
        return None
    if feed.get('require_uk') and not geo(text)[0]:
        return None
    if re.search(r'\b(Garda\w*|Dublin|County (Laois|Cork|Kerry|Limerick|Galway|Kildare|Meath|Louth|Donegal|Wexford|Wicklow|Mayo|Sligo|Clare|Tipperary|Waterford|Kilkenny|Offaly|Westmeath|Longford|Cavan|Monaghan|Roscommon|Leitrim|Carlow)|Republic of Ireland)\b', text):
        return None
    place, region, nation = geo(text, region_hint or feed.get('region'), nation_hint or feed.get('nation'))
    sent = re.search(r'\b(jailed|sentenced|imprisoned|detained)\b[^.]{0,30}?\b(for (life|[\w\s-]{1,40}?(years?|months?)))', f'{title}. {summary}', re.I)
    if not sent:
        sent = re.search(r'\b(sentenced)\b[^.]{0,60}?\bto ((life imprisonment|\d+ years?( and \d+ months?)?|\w+ years?( and \w+ months?)?)( imprisonment| detention)?)', summary)
    return {
        'id': make_id(date, title, url), 'date': date, 'date_basis': 'publication', 'reported_date': date,
        'location': place or feed.get('location_default') or region, 'region': region, 'nation': nation,
        'category': cat, 'tags': tags, 'title': title, 'summary': summary, 'stage': st,
        'sentence': (sent.group(2) if sent else None),
        'verification_tier': feed['tier'], 'collected_by': feed['id'],
        'sources': [{'title': title, 'publisher': feed['publisher'], 'url': url, 'published_date': date}],
        'videos': [],
    } | tier3_fields(feed, st, text)

TIERS = ['tier1_official', 'tier2_newsroom', 'tier3_video_evidence']
def tier3_fields(feed, stage, text):
    """Tier 3 = authentic footage of a real UK incident published by a police force or established newsroom,
    where no arrest/charge is reported. Only applied when the publisher itself says it is releasing CCTV/footage/video."""
    if stage == 'Reported' and re.search(r'\b(CCTV|footage|video|dashcam|bodycam|body-worn)\b', text, re.I):
        return {'verification_tier': 'tier3_video_evidence', 'prosecution_status': 'no_prosecution_known_at_post_date'}
    return {}

# ---------------- fetching & parsing ----------------
SESSION = requests.Session(); SESSION.headers.update(UA)
def fetch(url, timeout=30, tries=2):
    for k in range(tries):
        try:
            r = SESSION.get(url, timeout=timeout)
            if r.status_code == 200:
                return r.text
            if r.status_code in (403, 404, 410):
                return None
        except requests.RequestException:
            pass
        time.sleep(1.5 * (k + 1))
    return None

def parse_date(s):
    s = (s or '').strip()
    for f in (lambda x: parsedate_to_datetime(x), lambda x: dt.datetime.fromisoformat(x.replace('Z', '+00:00')),
              lambda x: dt.datetime.strptime(x, '%d %B %Y')):
        try:
            return f(s).date().isoformat()
        except Exception:
            pass
    return None

def parse_feed(xml):
    out = []
    try:
        root = ET.fromstring(xml.encode('utf-8') if isinstance(xml, str) else xml)
    except ET.ParseError:
        return out
    for el in root.iter():
        tag = el.tag.split('}')[-1]
        if tag not in ('item', 'entry'):
            continue
        d = {}
        for c in el:
            ct = c.tag.split('}')[-1]
            if ct == 'link':
                d['link'] = c.get('href') or (c.text or '').strip() or d.get('link')
            elif ct in ('title', 'description', 'summary', 'pubDate', 'published', 'updated', 'date'):
                d.setdefault(ct, c.text or '')
        date = parse_date(d.get('pubDate') or d.get('published') or d.get('updated') or d.get('date'))
        if d.get('link') and d.get('title') and date:
            out.append({'title': clean(d['title']), 'link': d['link'].strip(), 'date': date,
                        'summary': clean(d.get('description') or d.get('summary'))[:600]})
    return out

def parse_met_newsroom(h):
    from bs4 import BeautifulSoup
    s = BeautifulSoup(h, 'lxml'); out = []
    for t in s.find_all('time'):
        dtv = t.get('datetime', '')
        if not dtv.startswith('20'):
            continue
        box = t.find_parent(lambda x: x.name in ('li', 'article', 'div') and x.find('a', href=re.compile(r'/news/[a-z0-9-]+-\d+$')))
        if not box:
            continue
        a = box.find('a', href=re.compile(r'/news/[a-z0-9-]+-\d+$'))
        title = clean(a.get_text()) or clean((box.find(['h2', 'h3']) or a).get_text())
        p = box.find('p')
        out.append({'title': title, 'link': a['href'] if a['href'].startswith('http') else 'https://news.met.police.uk' + a['href'], 'date': dtv[:10], 'summary': clean(p.get_text()) if p else ''})
    seen = set(); return [x for x in out if x['title'] and not (x['link'] in seen or seen.add(x['link']))]

def run_feeds(doc, ded, days, dry):
    feeds = json.loads((DATA / 'feeds.json').read_text())['feeds']
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    added = []
    for f in feeds:
        if not f.get('enabled', True) or f.get('type') not in ('rss', 'html_met_newsroom'):
            continue
        xml = fetch(f['url'])
        items = (parse_feed(xml) if f['type'] == 'rss' else parse_met_newsroom(xml)) if xml else []
        n = 0
        for it in items:
            if it['date'] < since or ded.seen(it['link'], it['title'], it['date']):
                continue
            summary = re.sub(r'The post .* appeared first on .*$', '', it['summary']).strip()
            inc = build_incident(f, it['title'], it['link'], it['date'], summary)
            if inc:
                ded.add(inc); added.append(inc); n += 1
        print(f"{f['id']:<32} items={len(items):>3} new={n}")
        time.sleep(0.4)
    return added

# ---------------- backfills ----------------
CPS_AREA = {'Cymru/Wales': ('Wales', 'Wales'), 'East Midlands': ('East Midlands', 'England'), 'East of England': ('East of England', 'England'),
            'London North': ('London', 'England'), 'London South': ('London', 'England'), 'Mersey-Cheshire': ('North West', 'England'),
            'North East': ('North East', 'England'), 'North West': ('North West', 'England'), 'South East': ('South East', 'England'),
            'South West': ('South West', 'England'), 'Thames and Chiltern': ('South East', 'England'), 'Wessex': ('South West', 'England'),
            'West Midlands': ('West Midlands', 'England'), 'Yorkshire and Humberside': ('Yorkshire and the Humber', 'England')}
CPS_CRIME_TYPES = {'28': 'Violent crime', '26': 'Sexual offences', '18': 'Domestic abuse', '21': 'Hate crime', '27': 'Terrorism',
                   '29': 'Youth crime', '2369': 'Organised Child Sexual Exploitation and Abuse', '19': 'Drug offences', '22': 'International and organised crime'}

def backfill_cps(ded, since, dry):
    from bs4 import BeautifulSoup
    feed = {'id': 'cps-news-archive', 'publisher': 'Crown Prosecution Service', 'tier': 'tier1_official'}
    added = []
    for ct, label in CPS_CRIME_TYPES.items():
        page = 0
        while True:
            url = f'https://www.cps.gov.uk/news?area=All&crime_type={ct}&publication_date_after={since}&page={page}'
            h = fetch(url)
            if not h:
                break
            s = BeautifulSoup(h, 'lxml')
            teasers = s.select('div.teaser--news')
            if not teasers:
                break
            for t in teasers:
                a = t.select_one('a.teaser__link'); tm = t.select_one('time')
                if not a or not tm:
                    continue
                link = 'https://www.cps.gov.uk' + a['href'] if a['href'].startswith('/') else a['href']
                title = clean(a.get_text()); date = tm['datetime'][:10]
                summary = clean(t.select_one('.teaser__content').get_text() if t.select_one('.teaser__content') else '')
                tags = [clean(x.get_text()) for x in t.select('.teaser__tags span')]
                if any(x in ('Speech', 'CPS says', 'Article') for x in tags) or date < since:
                    continue
                if ded.seen(link, title, date):
                    continue
                area = next((x for x in tags if x in CPS_AREA), None)
                rh, nh = CPS_AREA.get(area, (None, 'England and Wales' if area is None else None))
                inc = build_incident(feed, title, link, date, summary, region_hint=rh, nation_hint=nh or 'England')
                if inc:
                    inc['cps_area'] = area or 'National'
                    inc['date_basis'] = 'CPS announcement'
                    ded.add(inc); added.append(inc)
            print(f'cps crime_type={label} page={page} total_added={len(added)}', flush=True)
            page += 1
            time.sleep(0.5)
    return added

def backfill_judiciary_scot(ded, since, dry):
    from bs4 import BeautifulSoup
    feed = {'id': 'judiciary-scot-archive', 'publisher': 'Judiciary of Scotland', 'tier': 'tier1_official', 'region': 'Scotland', 'nation': 'Scotland'}
    added = []
    base = 'https://judiciary.scot/home/sentences-judgments/sentences-and-opinions'
    for page in range(1, 80):
        h = fetch(base + (f'?page={page}' if page > 1 else ''))
        if not h:
            break
        s = BeautifulSoup(h, 'lxml')
        links = sorted({a['href'] for a in s.find_all('a', href=True) if re.search(r'/sentences-and-opinions/\d{4}/\d{2}/\d{2}/', a['href'])})
        if not links:
            break
        oldest = None
        for link in links:
            if not link.startswith('http'):
                link = 'https://judiciary.scot' + link
            y, m, d = re.search(r'/(\d{4})/(\d{2})/(\d{2})/', link).groups()
            date = f'{y}-{m}-{d}'; oldest = min(oldest or date, date)
            if date < since or ded.seen(link, link, date):
                continue
            ph = fetch(link)
            if not ph:
                continue
            ps = BeautifulSoup(ph, 'lxml')
            h3 = ps.find('h3')
            if not h3:
                continue
            title = clean(h3.get_text())
            text = clean(h3.find_parent('div').get_text(' '))
            body = re.sub(r'^.*?\b[A-Z][a-z]{2} \d{1,2}, \d{4}\s*', '', text, count=1)
            summary = re.split(r'\s(?:Upon sentencing|In sentencing|The judge|Sentencing [A-Z])', body)[0]
            summary = re.split(r'(?<=[.])\s+(?=[A-Z])', summary)
            summary = ' '.join(summary[:2])[:600]
            fk = dict(feed)
            inc = build_incident(fk, title, link, date, summary, extra_text=text[:4000])
            if inc:
                st = stage_of(text[:6000])
                inc['stage'] = 'Sentenced' if re.search(r'\bsentence', text, re.I) else (st or inc['stage'])
                inc['date_basis'] = 'sentencing statement'
                if inc['region'] != 'Scotland':
                    inc['region'], inc['nation'] = 'Scotland', 'Scotland'
                ded.add(inc); added.append(inc)
            time.sleep(0.3)
        print(f'judiciary-scot page={page} oldest={oldest} total_added={len(added)}', flush=True)
        if oldest and oldest < since:
            break
    return added

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--rebuild', action='store_true')
    ap.add_argument('--days', type=int, default=14); ap.add_argument('--backfill', choices=['cps', 'judiciary-scot'])
    ap.add_argument('--since', default='2024-01-01'); ap.add_argument('--no-photos', action='store_true')
    ap.add_argument('--reddit', action='store_true', help='Stage Reddit video candidates to data/inbox/. Does not change the archive.')
    a = ap.parse_args()
    if a.reddit:
        import reddit_collect
        reddit_collect.main()
        return
    doc = load_incidents(); ded = Deduper(doc['incidents'])
    if a.backfill == 'cps':
        added = backfill_cps(ded, a.since, a.dry_run)
    elif a.backfill == 'judiciary-scot':
        added = backfill_judiciary_scot(ded, a.since, a.dry_run)
    else:
        added = run_feeds(doc, ded, a.days, a.dry_run)
    print(f'\n{len(added)} new incident(s)')
    for i in added[:15]:
        print(' ', i['date'], i['category'], i['region'], '|', i['title'][:90])
    if not a.dry_run and added:
        existing_ids = {i['id'] for i in doc['incidents']}
        doc['incidents'].extend(added)
        import dedupe                                   # cluster duplicates, stage tags, Convicted<->Fresh links
        # Existing rows — including videos_only / x_post_id clips — stay as stored.
        # Fuzzy dedupe may still cluster the new items with each other.
        dedupe.process(doc, audit_since=(dt.date.today() - dt.timedelta(days=a.days)).isoformat(), preserve_ids=existing_ids)
        import audit_videos                              # embeddable: true/false on every video
        audit_videos.audit(doc['incidents'])
        if not a.no_photos:
            import enrich_photos                         # og:image / twitter:image / JSON-LD case photos for new stories
            enrich_photos.enrich(doc['incidents'], only_missing=True, max_items=300, budget_s=180)
        save_incidents(doc)
        print('saved ->', DATA / 'incidents.json', f"({len(doc['incidents'])} total)")
    if a.rebuild and not a.dry_run:
        subprocess.run([sys.executable, str(ROOT / 'build.py')], check=True)

if __name__ == '__main__':
    main()
