p='collect.py'; s=open(p).read()
s=s.replace("""    if feed.get('require_uk') and not geo(text)[0]:
        return None""","""    if feed.get('require_uk') and not geo(text)[0]:
        return None
    if re.search(r'\\b(Garda\\w*|Dublin|County (Laois|Cork|Kerry|Limerick|Galway|Kildare|Meath|Louth|Donegal|Wexford|Wicklow|Mayo|Sligo|Clare|Tipperary|Waterford|Kilkenny|Offaly|Westmeath|Longford|Cavan|Monaghan|Roscommon|Leitrim|Carlow)|Republic of Ireland)\\b', text):
        return None""")
s=s.replace("""        'videos': [],
    }""","""        'videos': [],
    } | tier3_fields(feed, st, text)

TIERS = ['tier1_official', 'tier2_newsroom', 'tier3_video_evidence']
def tier3_fields(feed, stage, text):
    \"\"\"Tier 3 = authentic footage of a real UK incident published by a police force or established newsroom,
    where no arrest/charge is reported. Only applied when the publisher itself says it is releasing CCTV/footage/video.\"\"\"
    if stage == 'Reported' and re.search(r'\\b(CCTV|footage|video|dashcam|bodycam|body-worn)\\b', text, re.I):
        return {'verification_tier': 'tier3_video_evidence', 'prosecution_status': 'no_prosecution_known_at_post_date'}
    return {}""")
# Met newsroom HTML source
s=s.replace("""def run_feeds(doc, ded, days, dry):""","""def parse_met_newsroom(h):
    from bs4 import BeautifulSoup
    s = BeautifulSoup(h, 'lxml'); out = []
    for t in s.find_all('time'):
        dtv = t.get('datetime', '')
        if not dtv.startswith('20'):
            continue
        box = t.find_parent(lambda x: x.name in ('li', 'article', 'div') and x.find('a', href=re.compile(r'/news/[a-z0-9-]+-\\d+$')))
        if not box:
            continue
        a = box.find('a', href=re.compile(r'/news/[a-z0-9-]+-\\d+$'))
        title = clean(a.get_text()) or clean((box.find(['h2', 'h3']) or a).get_text())
        p = box.find('p')
        out.append({'title': title, 'link': a['href'] if a['href'].startswith('http') else 'https://news.met.police.uk' + a['href'], 'date': dtv[:10], 'summary': clean(p.get_text()) if p else ''})
    seen = set(); return [x for x in out if x['title'] and not (x['link'] in seen or seen.add(x['link']))]

def run_feeds(doc, ded, days, dry):""")
s=s.replace("""        if not f.get('enabled', True) or f.get('type') != 'rss':
            continue
        xml = fetch(f['url'])
        items = parse_feed(xml) if xml else []""","""        if not f.get('enabled', True) or f.get('type') not in ('rss', 'html_met_newsroom'):
            continue
        xml = fetch(f['url'])
        items = (parse_feed(xml) if f['type'] == 'rss' else parse_met_newsroom(xml)) if xml else []""")
open(p,'w').write(s)
import json
fj=json.load(open('data/feeds.json'))
if not any(f['id']=='met-newsroom' for f in fj['feeds']):
    fj['feeds'].insert(3,{'id':'met-newsroom','type':'html_met_newsroom','url':'https://news.met.police.uk/latest_news','publisher':'Metropolitan Police','tier':'tier1_official','region':'London','nation':'England','enabled':True,'note':'HTML newsroom (no RSS); latest items only'})
    fj['feeds'].insert(4,{'id':'judiciary-scot-sentences','type':'html_backfill','url':'https://judiciary.scot/home/sentences-judgments/sentences-and-opinions','publisher':'Judiciary of Scotland','tier':'tier1_official','region':'Scotland','nation':'Scotland','enabled':True,'note':'no RSS; run python3 collect.py --backfill judiciary-scot --since YYYY-MM-DD'})
    fj['feeds'].insert(5,{'id':'cps-news-archive','type':'html_backfill','url':'https://www.cps.gov.uk/news','publisher':'Crown Prosecution Service','tier':'tier1_official','region':None,'nation':'England','enabled':True,'note':'archive with crime-type filters; run python3 collect.py --backfill cps --since YYYY-MM-DD'})
    fj['feeds'].append({'id':'x-police-video','type':'connector_x','url':'X full-archive search (police force and newsroom accounts, has:videos)','publisher':'UK police forces & newsrooms on X','tier':'tier3_video_evidence','region':None,'nation':None,'enabled':True,'note':'run by the scheduled routine through the X connector; see tools/x_video_ingest.md'})
    json.dump(fj,open('data/feeds.json','w'),indent=1)
print('ok')
