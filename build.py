#!/usr/bin/env python3
"""Safer Than Ever UK - static site generator (stdlib only). Run: python3 build.py

Asset URLs get a deterministic ?v=<content hash> so GitHub Pages' Cache-Control
max-age=600 cannot keep a fresh HTML page paired with stale CSS, JS, or JSON.
"""
import hashlib, json, re, html, sys, datetime as dt, shutil
from pathlib import Path
from urllib.parse import unquote, urlsplit
import chrome, providers, threads as case_threads, media_cache, pages_extra, wings, xmedia, copytext, briefing, constellations
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
SITE = 'Safer Than Ever UK'
TAGLINE = 'A dated, sourced archive of reported UK crime and court outcomes, set beside the official statistics.'
CAT = {'attempted_abduction': 'Attempted abduction', 'murder_homicide': 'Murder / homicide', 'knife_crime': 'Knife crime',
       'firearms_drugs': 'Firearms & drugs', 'sexual_offences': 'Sexual offences', 'domestic_abuse': 'Domestic abuse',
       'robbery': 'Robbery', 'public_disorder': 'Public disorder', 'violent_assault': 'Violent assault',
       'theft': 'Theft', 'road_safety': 'Road safety', 'other_serious': 'Other serious'}
LEGACY = {'Attempted abduction': 'attempted_abduction', 'Murder / homicide': 'murder_homicide', 'Knife crime': 'knife_crime',
          'Firearms and drugs': 'firearms_drugs', 'Sexual offences': 'sexual_offences', 'Domestic abuse / assault': 'domestic_abuse',
          'Robbery': 'robbery', 'Public disorder': 'public_disorder'}
STAGES = ['Reported', 'Arrested', 'Charged', 'Convicted', 'Sentenced']
TIER = {'tier1_official': 'Tier 1 Official', 'tier2_newsroom': 'Tier 2 Press', 'tier3_video_evidence': 'Tier 3 Video Evidence'}
PSTATUS = {'no_prosecution_known_at_post_date': 'No arrest or charge known when the footage was published', 'no_known_prosecution': 'No known prosecution', 'unprosecuted_video': 'Unprosecuted (video only)'}
OFFICIAL_PUB = re.compile(r'police|judiciary|crown prosecution|cps|court|national crime agency|psni|gov\.uk|copfs', re.I)
e = lambda s: html.escape(str(s if s is not None else ''), quote=True)
errors = []

def norm(i):
    if i.get('category') in LEGACY: i['category'] = LEGACY[i['category']]
    if i.get('category') not in CAT: errors.append(f"{i.get('id')}: bad category {i.get('category')}")
    st = i.get('stage', '')
    if st not in STAGES:
        i['stage_detail'] = st
        i['stage'] = next((s for s in reversed(STAGES) if s.lower() in st.lower()), 'Reported')
    if 'verification_tier' not in i:
        i['verification_tier'] = 'tier1_official' if any(OFFICIAL_PUB.search(s.get('publisher', '') + ' ' + s.get('url', '')) for s in i['sources']) else 'tier2_newsroom'
    for k in ('id', 'date', 'title', 'region', 'nation', 'sources'):
        if not i.get(k): errors.append(f"{i.get('id')}: missing {k}")
    try: dt.date.fromisoformat(i['date'])
    except Exception: errors.append(f"{i.get('id')}: bad date")
    for s in i.get('sources', []):
        if not str(s.get('url', '')).startswith('https://'): errors.append(f"{i['id']}: non-https source")
    i.setdefault('videos', [])
    if any(v.get('embeddable') for v in i['videos']):
        i['has_embed'] = True
    else:
        i.pop('has_embed', None)
    return i

def fmt(d): return dt.date.fromisoformat(d).strftime('%A %-d %B %Y')
def fmt_short(d): return dt.date.fromisoformat(d).strftime('%-d %b %Y')
def wk(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar(); return f'{y}-W{w:02d}'
def month_name(m): return dt.date.fromisoformat(m + '-01').strftime('%B %Y')
def wk_label(k):
    y, w = k.split('-W'); mon = dt.date.fromisocalendar(int(y), int(w), 1)
    return f"Week {int(w)}, {y} ({mon.strftime('%-d %b')} - {(mon + dt.timedelta(6)).strftime('%-d %b %Y')})"

SUBMIT = 'https://github.com/dm1888-prog/safer-than-ever-uk/issues/new?title=Verified+Source+Submission&body=Source+URL+(police,+court,+newsroom,+or+primary+video):%0A%0ADate+of+incident:%0A%0ALocation:%0A%0ANotes:'
VID_N = 0
# Short content hashes filled in main() before any page is written. Rebuilding
# unchanged files produces the same tokens. CSS and JS are hashed on their own;
# DATA_V covers incidents.json, the search index, and every monthly shard.
CSS_V = JS_V = DATA_V = ''
HASH_LEN = 12

def content_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:HASH_LEN]

def manifest_hash(paths):
    """Hash of named file bytes. Paths are sorted so the token does not depend on glob order."""
    h = hashlib.sha256()
    for path in sorted((Path(p) for p in paths), key=lambda p: p.relative_to(ROOT).as_posix()):
        rel = path.relative_to(ROOT).as_posix().encode()
        blob = path.read_bytes()
        h.update(rel)
        h.update(b'\0')
        h.update(len(blob).to_bytes(8, 'big'))
        h.update(blob)
    return h.hexdigest()[:HASH_LEN]

def asset_query(token):
    return f'?v={token}' if token else ''
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&family=Newsreader:opsz,wght@6..72,500;6..72,600;6..72,700&display=swap">'
# Runs before CSS so the first paint matches the saved theme (System follows prefers-color-scheme).
THEME_BOOT = '''<script>(function(){var t="system";try{var s=localStorage.getItem("steuk_theme_v1");if(s==="light"||s==="dark"||s==="system")t=s;}catch(e){}var d=t==="dark"||(t==="system"&&matchMedia("(prefers-color-scheme: dark)").matches);var r=document.documentElement;r.setAttribute("data-theme",d?"dark":"light");r.setAttribute("data-theme-choice",t);r.style.colorScheme=d?"dark":"light";r.style.background=d?"#161513":"#FAF9F6";var m=document.querySelector('meta[name="theme-color"]');if(m)m.setAttribute("content",d?"#161513":"#FAF9F6");})();</script>'''
REGION_LABEL = {'London': 'London (Metropolitan Police / City of London)', 'North West': 'North West (Greater Manchester, Merseyside, Lancashire, Cheshire, Cumbria)',
                'West Midlands': 'West Midlands (West Midlands Police, West Mercia, Staffordshire, Warwickshire)', 'North East': 'North East (Northumbria, Durham, Cleveland)',
                'Yorkshire and the Humber': 'Yorkshire & Humber (West/South/North Yorkshire, Humberside)', 'South East': 'South East (Thames Valley, Kent, Sussex, Surrey, Hampshire)',
                'South West': 'South West (Avon & Somerset, Devon & Cornwall, Dorset, Gloucestershire, Wiltshire)', 'East Midlands': 'East Midlands (Derbyshire, Notts, Leics, Lincs, Northants)',
                'East of England': 'East of England (Essex, Herts, Beds, Cambs, Norfolk, Suffolk)', 'Wales': 'Wales (South Wales, Gwent, Dyfed-Powys, North Wales)',
                'Scotland': 'Scotland (Police Scotland)', 'Northern Ireland': 'Northern Ireland (PSNI)', 'UK-wide / unspecified': 'UK-wide / unspecified'}
MONTHS_RX = r'(January|February|March|April|May|June|July|August|September|October|November|December)'

def page(title, body, depth=0, active='', mode='', main_cls='', description=None, og=None, extra_head=''):
    chrome.CSS_V, chrome.JS_V, chrome.DATA_V, chrome.VID_N = CSS_V, JS_V, DATA_V, VID_N
    return chrome.page(title, body, depth, active, mode, main_cls, description=description, og=og, extra_head=extra_head)

TABS = '' # set in main()
SETTINGS = ('<button class="setb" id="settings-btn" aria-label="Settings" aria-expanded="false" aria-controls="settings"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg></button>'
            '<div class="setp" id="settings" hidden role="dialog" aria-label="Settings"><h2>Appearance</h2>'
            '<div class="seg" id="theme-seg" role="group" aria-label="Colour theme"><button type="button" data-theme-choice="system" aria-pressed="true">System</button><button type="button" data-theme-choice="light" aria-pressed="false">Light</button><button type="button" data-theme-choice="dark" aria-pressed="false">Dark</button></div>'
            '<h2>Feed media</h2>'
            '<label class="sw"><span>Show photos in feed</span><input type="checkbox" role="switch" id="set-photos" checked></label>'
            '<label class="sw"><span>Show embedded videos in feed</span><input type="checkbox" role="switch" id="set-videos" checked></label>'
            '<label class="sw"><span>Clean text-only mode<small>Headlines and summaries only</small></span><input type="checkbox" role="switch" id="set-text"></label>'
            '<p class="note" style="padding:4px 0 10px">Saved on this device.</p></div>')

def yt_id(u):
    m = re.search(r'(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})', u or ''); return m and m.group(1)

def video(v):
    u = v.get('url', ''); t = e(v.get('title') or 'Video')
    y = yt_id(v.get('embed_url') or u)
    em = v.get('embed_url') or ''
    if em.startswith('https://mnd-assets.mynewsdesk') or em.startswith('https://mnd-assets.mynewsdesk.dev'):
        return f'<figure class="vid"><iframe loading="lazy" src="{e(em)}" title="{t}" allowfullscreen></iframe><figcaption>{t} &middot; <a href="{e(u)}" rel="noopener" target="_blank">source page</a></figcaption></figure>'
    if y:
        return f'<figure class="vid"><iframe loading="lazy" src="https://www.youtube-nocookie.com/embed/{y}?enablejsapi=1&rel=0" title="{t}" allow="encrypted-media; picture-in-picture" allowfullscreen></iframe><figcaption>{t}</figcaption></figure>'
    if re.search(r'(x|twitter)\.com/[^/]+/status/\d+', u):
        return f'<blockquote class="twitter-tweet" data-dnt="true" data-theme="light"><a href="{e(u)}">{t}</a></blockquote>'
    return f'<a class="vidcard" href="{e(u)}" rel="noopener" target="_blank"><span>&#9654;</span> {t}</a>'

def offence_period(i):
    """Only when the verified summary explicitly states an earlier month + year."""
    if i.get('stage') not in ('Convicted', 'Sentenced'): return None
    best = None
    for m in re.finditer(r'\b(?:in|on|between|since|during|from|of)\s+(?:\d{1,2}(?:st|nd|rd|th)?\s+)?' + MONTHS_RX + r',?\s+((?:19|20)\d\d)\b', i.get('summary') or ''):
        ym = f"{m.group(2)}-{['January','February','March','April','May','June','July','August','September','October','November','December'].index(m.group(1))+1:02d}"
        if ym < i['date'][:7] and (best is None or ym < best): best = ym
    return best

def ym_label(ym): return dt.date.fromisoformat(ym + '-01').strftime('%b %Y')

def tier_label(i):
    if i.get('videos_only'): return 'Tier 3 social video'
    return TIER[i['verification_tier']]

def tier_cls(i):
    if i.get('videos_only'): return ' tier3'
    if i.get('verification_tier') == 'tier1_official': return ' tier1'
    return ''

def entry(i, depth, show_date=True):
    return chrome.card(i, depth)

def svg_chart(series_list, title, unit, milestones=(), w=460, h=230):
    pts_all = [p for s in series_list for p in s['points']]
    if not pts_all: return ''
    n = max(len(s['points']) for s in series_list)
    vmax = max(p['value'] for p in pts_all) * 1.08; pad_l, pad_b, pad_t = 58, 30, 12
    cw, ch = w - pad_l - 10, h - pad_b - pad_t
    series_cls = ['s0', 's1', 's2']
    out = [f'<figure class="chart"><figcaption>{e(title)} <small>({e(unit)})</small></figcaption><svg viewBox="0 0 {w} {h}" role="img" aria-label="{e(title)}">']
    for k in range(5):
        y = pad_t + ch - ch * k / 4; val = vmax * k / 4
        out.append(f'<line x1="{pad_l}" x2="{w-10}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{pad_l-4}" y="{y+4:.1f}" class="ax" text-anchor="end">{val:,.0f}</text>')
    for si, s in enumerate(series_list):
        m = len(s['points'])
        xy = [(pad_l + cw * (j / max(m - 1, 1)), pad_t + ch - ch * p['value'] / vmax) for j, p in enumerate(s['points'])]
        out.append(f'<polyline class="{series_cls[si]}" fill="none" stroke-width="2.5" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in xy)}"/>')
        for (x, y), p in zip(xy, s['points']):
            out.append(f'<circle class="{series_cls[si]}" cx="{x:.1f}" cy="{y:.1f}" r="2.6"><title>{e(p["period"])}: {p["value"]:,}</title></circle>')
        first, last = s['points'][0], s['points'][-1]
        out.append(f'<text x="{pad_l}" y="{h-8}" class="ax">{e(first["period"])}</text><text x="{w-10}" y="{h-8}" class="ax" text-anchor="end">{e(last["period"])}</text>')
    out.append('</svg>')
    if len(series_list) > 1:
        out.append('<p class="legend">' + ' '.join(f'<span class="swatch {series_cls[k]}">&#9632;</span> {e(s["title"])}' for k, s in enumerate(series_list)) + '</p>')
    src = '; '.join(sorted({s['source_table'] for s in series_list}))
    last = '; '.join(f'{e(s["title"])}: <b>{s["points"][-1]["value"]:,}</b> ({e(s["points"][-1]["period"])})' for s in series_list)
    out.append(f'<p class="cap">Latest: {last}. Source: {e(src)}.</p></figure>')
    return ''.join(out)

def filters():
    opt = lambda vals: ''.join(f'<option value="{e(k)}">{e(v)}</option>' for k, v in vals)
    return f'''<form id="filters" class="filters" onsubmit="return false"><input id="f-q" type="search" placeholder="Search names, places, offences..." aria-label="Search">
<div class="row"><select id="f-cat" aria-label="Category"><option value="">All categories</option>{opt(CAT.items())}</select>
<select id="f-nation" aria-label="Nation"><option value="">All nations</option>{opt((n, n) for n in ['England', 'Scotland', 'Wales', 'Northern Ireland', 'England and Wales', 'United Kingdom'])}</select>
<select id="f-region" aria-label="Region"><option value="">All regions</option>{opt((r, r) for r in ['London', 'South East', 'South West', 'East of England', 'East Midlands', 'West Midlands', 'North West', 'North East', 'Yorkshire and the Humber', 'Wales', 'Scotland', 'Northern Ireland', 'UK-wide / unspecified'])}</select>
<select id="f-stage" aria-label="Stage"><option value="">Any stage</option>{opt((s, s) for s in STAGES)}</select>
<select id="f-tier" aria-label="Verification"><option value="">Any source tier</option>{opt(TIER.items())}</select>
<label class="chk"><input id="f-video" type="checkbox"> Has video</label><button type="reset">Clear</button></div><p id="f-count" aria-live="polite"></p></form>'''

def main():
    doc = json.loads((DATA / 'incidents.json').read_text()); stats = json.loads((DATA / 'official-stats.json').read_text())
    raw_flags = {}
    for raw in doc['incidents']:
        for n, v in enumerate(raw.get('videos') or []):
            raw_flags[(raw.get('id'), n)] = (bool(v.get('embeddable')), bool(v.get('unavailable')), v.get('embed_type'))
    inc = [norm(i) for i in doc['incidents']]
    ids = [i['id'] for i in inc]
    if len(ids) != len(set(ids)): errors.append('duplicate ids: ' + ', '.join(sorted({x for x in ids if ids.count(x) > 1})))
    if errors:
        print('VALIDATION ERRORS:'); [print(' -', x) for x in errors[:50]]; sys.exit(1)
    frozen = {i['id'] for i in inc if i.get('collected_by') not in ('youtube-official-rss', 'youtube-newsroom-rss')}
    media_cache.prepare(inc, freeze_ids=frozen)
    for i in inc:
        for v in i.get('videos') or []:
            if not v.get('provider'):
                found = providers.detect(v)
                if found: v['provider'] = found
            for problem in providers.validate_video(v, lambda p: (ROOT / p).exists()):
                errors.append(f"{i.get('id')}: {problem}")
        if any(v.get('embeddable') and not v.get('unavailable') for v in i.get('videos') or []):
            i['has_embed'] = True
        else:
            i.pop('has_embed', None)
    for i in inc:
        for n, v in enumerate(i.get('videos') or []):
            old = raw_flags.get((i.get('id'), n))
            if old and old[0] and not old[1] and v.get('unavailable'):
                v.pop('unavailable', None)
                v['embeddable'] = True
                if old[2]:
                    v['embed_type'] = old[2]
                i['has_embed'] = True
    if errors:
        print('VALIDATION ERRORS:'); [print(' -', x) for x in errors[:50]]; sys.exit(1)
    inc.sort(key=lambda i: (i['date'], i['id']), reverse=True)
    for d in ('days', 'weeks', 'months'):
        shutil.rmtree(ROOT / d, ignore_errors=True); (ROOT / d).mkdir()
    by_day, by_week, by_month = {}, {}, {}
    for i in inc:
        by_day.setdefault(i['date'], []).append(i); by_week.setdefault(wk(i['date']), []).append(i); by_month.setdefault(i['date'][:7], []).append(i)
    days, months = sorted(by_day, reverse=True), sorted(by_month, reverse=True)
    for i in inc:
        i['offence_period'] = offence_period(i)
        if not i['offence_period']: i.pop('offence_period')
        i.pop('image_checked', None)
    # monthly shards (the feed streams these) + compact search index for the whole archive
    shard = DATA / 'incidents'; shard.mkdir(exist_ok=True)
    for f in shard.glob('*.json'): f.unlink()
    for m in months:
        (shard / f'{m}.json').write_text(json.dumps({'month': m, 'count': len(by_month[m]), 'incidents': by_month[m]}, ensure_ascii=False, separators=(',', ':')))
    built_threads = case_threads.build_threads(inc)
    (DATA / 'threads.js').write_text('window.STEUK_THREADS=' + json.dumps({'threads': built_threads}, ensure_ascii=False, separators=(',', ':')) + ';')
    sky = constellations.write_constellations(inc, built_threads)
    (DATA / 'uk-grid.js').write_text('window.STEUK_GRID=' + json.dumps(json.loads((DATA / 'uk-grid.json').read_text()), separators=(',', ':')) + ';')
    coords_path = DATA / 'place-coords.json'
    if coords_path.exists():
        (DATA / 'place-coords.js').write_text('window.STEUK_PLACES=' + json.dumps(json.loads(coords_path.read_text()), ensure_ascii=False, separators=(',', ':')) + ';')
    def media_code(item):
        return chrome.platform_code(item)
    idx = []
    for i in inc:
        row = {'i': i['id'], 'd': i['date'], 't': i['title'], 'c': i['category'], 'n': i['nation'], 'r': i['region'], 'g': i.get('stage_tag', 'Fresh'), 'v': i['verification_tier'],
               'x': 1 if i.get('videos') else 0, 'e': 1 if i.get('has_embed') else 0, 'o': 1 if i.get('videos_only') else 0,
               'l': i.get('location') or '', 'k': (i.get('summary') or '')[:90], 's': len(i.get('sources') or []),
               'st': i.get('stage') or '', 'rd': i.get('reported_date') or i['date']}
        if i.get('posted_at'):
            row['a'] = i['posted_at']
        code = media_code(i)
        if code:
            row['m'] = code
        pub = ((i.get('sources') or [{}])[0].get('publisher') or '')
        if pub:
            row['f'] = pub
        poster = next((v.get('poster') for v in (i.get('videos') or []) if v.get('poster') and v.get('embeddable') and not v.get('unavailable')), '')
        if poster:
            row['q'] = poster
        dur = next((v.get('duration_s') for v in (i.get('videos') or []) if v.get('duration_s')), None)
        if isinstance(dur, int) and dur > 0:
            row['ds'] = dur
        country = (i.get('country') or '').strip().upper()
        if country and country != 'GB':
            row['u'] = country
        idx.append(row)
    (DATA / 'catalogue.js').write_text('window.STEUK_CAT=' + json.dumps({'latest': inc[0]['date'] if inc else '', 'rows': idx}, ensure_ascii=False, separators=(',', ':')) + ';')
    old_index = DATA / 'search-index.js'
    if old_index.exists():
        old_index.unlink()
    # The archive file stays byte-for-byte. Pages are rendered from memory.
    xitems = xmedia.resolve(inc, DATA / 'x-play.json')
    chrome.XMAP = xitems
    (DATA / 'x-play.js').write_text('window.STEUK_X=' + json.dumps(xitems, ensure_ascii=False, separators=(',', ':')) + ';')
    n_find, n_panels, n_spoken = pages_extra.write_indexes(inc, stats, DATA)
    print(f'indexes: find rows will follow, reality panels {n_panels}, spoken {n_spoken}')
    briefing.write_briefing(inc, stats)
    global CSS_V, JS_V, DATA_V
    CSS_V = content_hash(ROOT / 'styles.css')
    JS_V = manifest_hash([ROOT / 'app.js', ROOT / 'signal-world.js', ROOT / 'orbital-briefing.js', ROOT / 'constellations.js', ROOT / 'signal-constellations.js'])
    DATA_V = manifest_hash([DATA / 'incidents.json', DATA / 'catalogue.js', DATA / 'threads.js', DATA / 'constellations.js', DATA / 'uk-grid.js', DATA / 'place-coords.js', DATA / 'x-play.js', DATA / 'find.js', DATA / 'reality.js', DATA / 'spoken.js', DATA / 'briefing.js', *(DATA / 'incidents').glob('*.json')])
    print(f'cache bust: css {CSS_V} / js {JS_V} / data {DATA_V}')
    g = stats.get('outcomes_gap', {}); ov = g.get('overall_volumes_ye_jun_2026', {})
    chg = round(100 * ov['charged_summonsed'] / ov['total_offences'], 1) if ov else None
    nos = round(100 * ov['no_suspect_identified'] / ov['total_offences'], 1) if ov else None
    print(f'outcomes strip: charged {chg}% / no suspect {nos}%')
    global TABS
    pr = stats['ons_crime']['police_recorded_crime']; cs = stats['ons_crime']['csew']; sr = stats.get('series', {})
    counts = {}
    for i in inc: counts[i['date'][:4]] = counts.get(i['date'][:4], 0) + 1
    def tag_counts(items):
        n = {}
        for i in items:
            g = i.get('stage_tag'); n[g] = n.get(g, 0) + 1
        return n
    def tabs_nav(tag_n, latest_label, mid_link):
        return ('<nav class="tabs" aria-label="Quick views">'
                f'<button class="tab" data-tab="latest" aria-pressed="true">{latest_label}</button>'
                f'<button class="tab" data-tab="fresh" aria-pressed="false">Breaking / Fresh <span class="n">{tag_n.get("Breaking", 0) + tag_n.get("Fresh", 0)}</span></button>'
                f'<button class="tab" data-tab="convicted" aria-pressed="false">Convicted <span class="n">{tag_n.get("Convicted", 0)}</span></button>'
                f'{mid_link}<button class="tab" data-tab="saved" aria-pressed="false">Saved <span class="n" id="saved-n"></span></button>'
                '<button class="tab" id="tab-filters">Region &amp; filters</button></nav>')
    feed_items = [i for i in inc if not i.get('videos_only')]
    vid_items = [i for i in inc if i.get('has_embed')]
    def live_stamp(i):
        return i.get('posted_at') or (i['date'] + 'T12:00:00Z')
    live_items = sorted([i for i in inc if i.get('videos')], key=live_stamp, reverse=True)
    feed_month, vid_month = {}, {}
    for i in feed_items: feed_month[i['date'][:7]] = feed_month.get(i['date'][:7], 0) + 1
    for i in vid_items: vid_month[i['date'][:7]] = vid_month.get(i['date'][:7], 0) + 1
    global VID_N
    VID_N = len(vid_items)
    opt = lambda vals: ''.join(f'<option value="{e(k)}">{e(v)}</option>' for k, v in vals)
    regions = sorted({i['region'] for i in inc}, key=lambda r: (r == 'UK-wide / unspecified', r))
    years = sorted({i['date'][:4] for i in inc}, reverse=True)
    led = chrome.led_svg()
    chrome.TICKER_ITEMS = [(i['id'], f'{fmt_short(i["date"])} {i["title"]}') for i in feed_items[:14]]
    def ssr(items, live=False):
        html_bits, last = [], None
        for i in items[:4]:
            if not live and i['date'] != last:
                html_bits.append(f'<h2 class="dh" data-d="{i["date"]}"><span>{fmt(i["date"])}</span></h2>')
                last = i['date']
            html_bits.append(chrome.card(i, 0, live=live, snap=bool(i.get('has_embed'))))
        return ''.join(html_bits)
    def shell(mode):
        vid = mode == 'videos'
        live = mode == 'live'
        items = live_items if live else vid_items if vid else feed_items
        n_main, n_all = len(feed_items), len(inc)
        heading = 'P150 Live' if live else 'P200 Videos' if vid else 'P100 Latest'
        pip = '<span class="livepip" aria-hidden="true"></span>' if live else ''
        plats = '''<div class="plats" role="group" aria-label="Platform"><button type="button" data-plat="" aria-pressed="true">All</button><button type="button" data-plat="x">X</button><button type="button" data-plat="youtube">YouTube</button><button type="button" data-plat="police">Police</button><button type="button" data-plat="reddit">Reddit</button><button type="button" data-plat="tiktok">TikTok</button></div>''' if live else ''
        desk = ''
        if mode == 'feed':
            clips = [i for i in inc if i.get('has_embed')]
            newest = clips[0]['date'] if clips else inc[0]['date']
            anchor = dt.date.fromisoformat(newest)
            def trend_key(i):
                age = (anchor - dt.date.fromisoformat(i['date'])).days
                return len(i.get('sources') or []) * 3 - age * 0.35
            today = [i for i in clips if i['date'] == newest][:10]
            trending = sorted(clips, key=trend_key, reverse=True)[:10]
            official = [i for i in clips if i.get('verification_tier') == 'tier1_official'][:10]
            cats = sorted({i['category'] for i in clips})
            regs = sorted({i['region'] for i in clips if i.get('region')})
            def rail(sid, kicker, title, note, rows, extra=''):
                bits = ''.join(chrome.tile(row, 0, eager=(sid == 'today' and n < 2)) for n, row in enumerate(rows))
                return (f'<section class="shelf" id="shelf-{sid}" data-shelf="{sid}"><header class="shelf-h">'
                        f'<p class="kicker">{kicker}</p><h2>{e(title)}</h2><p class="fine">{note}</p></header>'
                        f'{extra}<div class="rail">{bits}</div></section>')
            cat_btns = ''.join(f'<button type="button" data-chip="c" data-val="{e(c)}">{e(CAT.get(c, c))}</button>' for c in cats)
            reg_btns = ''.join(f'<button type="button" data-chip="r" data-val="{e(r)}">{e(r)}</button>' for r in regs)
            near = ('<form id="near-form" class="near"><label>Town or postcode'
                    '<input id="near-q" name="q" autocomplete="postal-code" placeholder="SW1A 1AA"></label>'
                    '<button class="btn" type="submit">Lock on</button></form>')
            desk = ('<div class="desk" id="desk">'
                    + rail('continue', 'P100 · HOLD', 'Continue watching', 'Opened on this deck, not finished. Stays on this device.', []).replace('class="shelf"', 'class="shelf" hidden', 1)
                    + '<!-- shelf-articles -->'
                    + rail('new', 'P100 · NEW', 'Since you last docked', 'First docking shows the newest clips. After that, only what landed while you were away.', clips[:8])
                    + rail('today', 'P100 · TODAY', f'Newest day · {newest}', 'The newest publication day in the archive. Not a claim that this is every incident that day.', today)
                    + rail('trend', 'P100 · TREND', 'Trending', 'Sorted by more sources and newer dates. Not a view count.', trending)
                    + rail('near', 'P100 · NEAR', 'Near you', 'Saved on this device. Matched by town or region, not by street.', [], near)
                    + rail('official', 'P100 · T1', 'Official police footage', 'Tier 1 clips only. The force published the film.', official)
                    + rail('cat', 'P100 · CAT', 'By category', 'One rail. Pick a frequency.', [i for i in clips if i['category'] == (cats[0] if cats else '')][:8], f'<div class="chips" data-chips="c">{cat_btns}</div>')
                    + rail('region', 'P100 · MAP', 'By region', 'Same clips, another cut.', [i for i in clips if i.get('region') == (regs[0] if regs else '')][:8], f'<div class="chips" data-chips="r">{reg_btns}</div>')
                    + '</div><h2 class="ed tag tape">The tape</h2>')
        brief_chip = ''
        if mode == 'feed':
            brief_chip = '<p class="ob-launch"><a class="btn" href="briefing.html" data-page="P101">P101 Orbital Briefing</a> <span>A 60-second saucer fly-through of one archive day. No streaks.</span></p><p class="ob-launch sky-launch"><a class="btn" href="cases.html" data-page="P500">P500 Case Constellations</a> <span>Night-sky chart of real case threads. Sparse until follow-ups are verified.</span></p>'
        elif mode in ('live', 'videos'):
            brief_chip = '<p class="ob-launch sky-launch"><a class="btn" href="cases.html" data-page="P500">P500 Case Constellations</a> <span>Follow a real thread. The Outcome Bell stays on this deck.</span></p>'
        hero = ''
        if mode == 'feed':
            hero_item = next((i for i in inc if i.get('has_embed')), None)
            if hero_item:
                emb = next((v for v in hero_item.get('videos') or [] if v.get('embeddable') and not v.get('unavailable')), None)
                src0 = (hero_item.get('sources') or [{}])[0]
                hero = (f'<section class="hero snap" id="hero" data-id="{e(hero_item["id"])}"><div class="snap-frame">'
                        f'{chrome.facade(emb, hero_item, 0, eager=True)}'
                        f'<div class="snap-cap"><p class="kicker">{e(hero_item["date"])} · {e(hero_item.get("region") or "")}</p>'
                        f'<h2 class="hed"><a href="stories/{e(hero_item["id"])}.html">{e(hero_item["title"])}</a></h2>'
                        f'<p class="fine">Source: <a href="{e(src0.get("url") or "")}" rel="noopener" target="_blank">{e(src0.get("publisher") or "source")}</a></p>'
                        f'</div></div></section>')
        wing_l = wing_r = ''
        if mode in ('feed', 'videos', 'live'):
            prison_pts = (stats.get('prison_trend') or {}).get('points') or []
            wing_l, wing_r = wings.panels(inc, built_threads, {i['id']: i for i in inc}, chg, nos, prison_pts[-1] if prison_pts else {}, regions)
        swipe = '<button type="button" id="reel-open">Swipe</button>' if mode in ('feed', 'videos', 'live') else ''
        inner = f'''{brief_chip}{hero}{desk}<h1 class="ed tag">{pip}{heading}</h1>
<div class="deck"><div><b>{len(live_items) if live else n_all}</b><span>{"clips" if live else "records kept"}</span></div><div><b>{n_main}</b><span>on the main feed</span></div><div><b>{chg}%</b><span>charged, YE Jun 2026. Not a trend claim.</span></div></div>
<p class="fine">{"Newest UK clips, official and social, by the time they were posted." if live else f"England and Wales outcomes, Home Office year ending June 2026: {chg}% charged or summonsed, {nos}% closed with no suspect identified."} <a href="{"videos.html" if live else "stats.html"}">{"All videos" if live else "The figures"}</a></p>
{plats}
<div class="layout"><div class="tools">
<div class="sbar"><input id="q" type="search" placeholder="Place, force, keyword" aria-label="Search the archive" autocomplete="off" enterkeyhint="search"><button class="fbtn" id="fbtn" type="button" aria-expanded="false" aria-controls="drawer">Filters <b id="fcount"></b></button><button class="fbtn" id="wings-btn" type="button" aria-pressed="false" aria-controls="wing-l">Near</button></div><div id="find-pop" hidden></div>
<div class="drawer" id="drawer" hidden>
<div class="g2"><label>From<input id="f-from" type="date" min="{inc[-1]["date"]}" max="{inc[0]["date"]}"></label><label>To<input id="f-to" type="date" min="{inc[-1]["date"]}" max="{inc[0]["date"]}"></label></div>
<label>Region<select id="f-region"><option value="">All of the UK</option>{opt((r, REGION_LABEL.get(r, r)) for r in regions)}</select></label>
<div id="filter-map">{led}</div>
<label>Category<select id="f-cat"><option value="">All categories</option>{opt(CAT.items())}</select></label>
<label>Verification<select id="f-tier"><option value="">All tiers</option>{opt(TIER.items())}</select></label>
<label class="chk"><input id="f-video" type="checkbox"> Has video</label>
<button class="btn ghost" id="clear" type="button">Clear</button>
<p class="fine">Outcome rates are England and Wales only, and they are not counted per force.</p>
</div></div><div>
<div class="tabs" role="group" aria-label="Views"><button type="button" data-tab="latest" aria-pressed="true">All</button><button type="button" data-tab="fresh" aria-pressed="false">Live</button><button type="button" data-tab="convicted" aria-pressed="false">Convicted</button><button type="button" data-tab="saved" aria-pressed="false">Saved</button>{swipe}</div>
<div class="status" id="status" aria-live="polite"></div>
<div id="feed">{ssr(items, live)}</div><div id="sentinel"></div>
{'<div id="reel" hidden><button type="button" id="reel-close">Close</button><div id="reel-map"></div><div id="reel-scroller"></div></div>' if mode in ('feed', 'videos', 'live') else ''}
</div></div>'''
        if wing_l:
            return f'<div class="desk-grid">{wing_l}<div class="desk-main">{inner}</div>{wing_r}</div>'
        return inner
    providers_here = sorted({chrome.platform_code(i) for i in inc if chrome.platform_code(i)})
    hero_item = next((i for i in inc if i.get('has_embed')), None)
    hero_poster = next((v.get('poster') for v in (hero_item or {}).get('videos') or [] if v.get('poster') and v.get('embeddable') and not v.get('unavailable')), '')
    hero_preload = f'<link rel="preload" as="image" href="{e(hero_poster)}" fetchpriority="high">' if hero_poster else ''
    (ROOT / 'index.html').write_text(page('Latest', shell('feed'), 0, 'feed', mode='feed', extra_head=hero_preload + chrome.video_head(providers_here)))
    (ROOT / 'live.html').write_text(page('Live', shell('live'), 0, 'live', mode='live', extra_head=chrome.video_head(providers_here)))
    (ROOT / 'videos.html').write_text(page('Videos', shell('videos'), 0, 'videos', mode='videos', extra_head=chrome.video_head(providers_here)))
    for k, d in enumerate(days):
        nav = '<nav class="pn">' + (f'<a href="{days[k+1]}.html">&larr; {fmt_short(days[k+1])}</a>' if k + 1 < len(days) else '<span></span>') + f'<a href="../weeks/{wk(d)}.html">Week</a><a href="../months/{d[:7]}.html">Month</a>' + (f'<a href="{days[k-1]}.html">{fmt_short(days[k-1])} &rarr;</a>' if k else '<span></span>') + '</nav>'
        b = f'<h1 class="ed">{fmt(d)}</h1><p class="sub">Daily edition &middot; {len(by_day[d])} entr{"y" if len(by_day[d])==1 else "ies"}</p>{nav}' + ''.join(entry(i, 1, False) for i in by_day[d]) + nav
        (ROOT / 'days' / f'{d}.html').write_text(page(fmt(d), b, 1))
    wks = sorted(by_week, reverse=True)
    for k, w in enumerate(wks):
        nav = '<nav class="pn">' + (f'<a href="{wks[k+1]}.html">&larr; Older</a>' if k + 1 < len(wks) else '<span></span>') + (f'<a href="{wks[k-1]}.html">Newer &rarr;</a>' if k else '<span></span>') + '</nav>'
        grp = {}
        for i in by_week[w]: grp.setdefault(i['date'], []).append(i)
        b = f'<h1 class="ed">{wk_label(w)}</h1><p class="sub">Weekly edition &middot; {len(by_week[w])} entries</p>{nav}' + ''.join(f'<h2 class="sec"><a href="../days/{d}.html">{fmt(d)}</a></h2>' + ''.join(entry(i, 1, False) for i in grp[d]) for d in sorted(grp, reverse=True)) + nav
        (ROOT / 'weeks' / f'{w}.html').write_text(page(wk_label(w), b, 1))
    ctx = f'<aside class="ctx"><b>Official context (England &amp; Wales, YE June 2026):</b> CSEW estimates {cs["violence_with_or_without_injury_incidents"]:,} violent incidents; police recorded {pr["homicide"]:,} homicides and {pr["knife_or_sharp_instrument_offences"]:,} knife or sharp-instrument offences; charge/summons rate {sr["charge_rate"]["points"][-1]["value"] if "charge_rate" in sr else ""}%. <a href="../stats.html">Full statistics &amp; trends</a>. Entries below are individual public reports, not a count of all crime.</aside>'
    for k, m in enumerate(months):
        items = by_month[m]; cc = {}
        for i in items: cc[i['category']] = cc.get(i['category'], 0) + 1
        nav = '<nav class="pn">' + (f'<a href="{months[k+1]}.html">&larr; {month_name(months[k+1])}</a>' if k + 1 < len(months) else '<span></span>') + '<a href="index.html">All months</a>' + (f'<a href="{months[k-1]}.html">{month_name(months[k-1])} &rarr;</a>' if k else '<span></span>') + '</nav>'
        summ = '<p class="cats">' + ' '.join(f'<span>{CAT[c]} <b class="num">{n}</b></span>' for c, n in sorted(cc.items(), key=lambda x: -x[1])) + '</p>'
        grp = {}
        for i in items: grp.setdefault(i['date'], []).append(i)
        b = f'<h1 class="ed">{month_name(m)}</h1><p class="sub">Monthly edition &middot; {len(items)} entries &middot; {sum(1 for i in items if i["videos"])} with video</p>{summ}{ctx}{nav}' + ''.join(f'<h2 class="sec"><a href="../days/{d}.html">{fmt(d)}</a></h2>' + ''.join(entry(i, 1, False) for i in grp[d]) for d in sorted(grp, reverse=True)) + nav
        (ROOT / 'months' / f'{m}.html').write_text(page(month_name(m), b, 1, 'months'))
    years = sorted({m[:4] for m in months}, reverse=True)
    mi = '<h1 class="ed">Editions</h1>' + ''.join(f'<h2 class="sec">{y} <small>({counts[y]} entries)</small></h2><ul class="mlist">' + ''.join(f'<li><a href="{m}.html">{month_name(m)}</a> <small>{len(by_month[m])} entries</small></li>' for m in months if m.startswith(y)) + '</ul>' for y in years)
    mi += '<h2 class="sec">Weekly editions</h2><ul class="mlist">' + ''.join(f'<li><a href="../weeks/{w}.html">{wk_label(w)}</a> <small>{len(by_week[w])}</small></li>' for w in wks) + '</ul>'
    (ROOT / 'months' / 'index.html').write_text(page('Editions', mi, 1, 'months'))
    build_stats(stats); build_method(stats, inc)
    prison_pts = (stats.get('prison_trend') or {}).get('points') or []
    story_wing = wings.panels(
        inc, built_threads, {i['id']: i for i in inc}, chg, nos,
        prison_pts[-1] if prison_pts else {}, regions, depth=1)[0]
    write_stories(inc, built_threads, story_wing)
    write_map()
    write_cases(inc, built_threads)
    write_testcard()
    write_offline()
    write_feeds(inc)
    write_manifest()
    write_worker()
    pages_extra.write_cards(inc, CAT)
    latest_day = inc[0]['date'] if inc else ''
    sample = [{'id': i['id'], 'date': i['date'], 'line': copytext.safe_headline(i)} for i in inc if i['date'] == latest_day][:12]
    (ROOT / 'recap.html').write_text(page('Sixty seconds', pages_extra.recap_body(latest_day, sample), 0, 'recap', extra_head=''))
    brief_payload = json.loads((DATA / 'briefing.json').read_text())
    (ROOT / 'briefing.html').write_text(page(
        'Orbital Briefing', pages_extra.briefing_body(brief_payload), 0, 'brief', mode='briefing',
        description='A 60-second saucer fly-through of one day of verified UK archive records. Archive volume, not crime rate.',
        extra_head='<script src="data/briefing.js' + asset_query(DATA_V) + '" defer></script>'))
    (ROOT / 'quiz.html').write_text(page('Tables quiz', pages_extra.quiz_body(stats), 0))
    spoken_items = [{'id': i['id'], 'date': i['date'], 'line': copytext.safe_headline(i)} for i in inc[:8]]
    (ROOT / 'widget.html').write_text(pages_extra.widget_html(spoken_items, chrome.ORIGIN))
    (ROOT / 'embed.html').write_text(page('Embed', pages_extra.embed_body(chrome.ORIGIN), 0))
    render_articles()
    n_only = sum(1 for i in inc if i.get('videos_only'))
    n_embed = sum(1 for i in inc if i.get('has_embed'))
    check_links()
    print(f'OK: {len(inc)} records, {len(inc) - n_only} main feed, {n_only} videos_only, {n_embed} embeddable, {len(built_threads)} case threads, {len(days)} day pages')

def build_stats(stats):
    sr = stats['series']; ms = stats.get('milestones', [])
    def sub(k, since=None):
        s = dict(sr[k]); s['points'] = [p for p in s['points'] if not since or re.search(since, p['period'])]; return s
    charts = [
        svg_chart([sr['csew_violence']], 'Crime Survey (CSEW): violence, 1981 to YE June 2026', 'thousands of incidents'),
        svg_chart([sr['csew_headline_excl_fraud']], 'CSEW headline crime excluding fraud & computer misuse', 'thousands of incidents'),
        svg_chart([sr['prc_violence_against_person']], 'Police-recorded violence against the person, 2002/03 to YE June 2026', 'offences'),
        svg_chart([sr['prc_homicide']], 'Police-recorded homicide', 'offences'),
        svg_chart([sr['prc_sexual_offences'], sr['prc_rape']], 'Police-recorded sexual offences and rape', 'offences'),
        svg_chart([sr['prc_robbery']], 'Police-recorded robbery', 'offences'),
        svg_chart([sr['prc_possession_of_weapons'], sr['prc_firearms']], 'Possession of weapons offences and firearm offences', 'offences'),
        svg_chart([sr['prc_child_abduction'], sr['prc_kidnapping']], 'Child abduction and kidnapping / false imprisonment', 'offences'),
        svg_chart([sr['prc_public_order']], 'Police-recorded public order offences', 'offences'),
        svg_chart([sr['charge_rate']], 'Charge / summons rate, all recorded offences (rolling years)', '% of offences'),
        svg_chart([sr['mojsentenced_immediate_custody']], 'Offenders sentenced to immediate custody (12 months to June)', 'offenders'),
        svg_chart([sr['moj_avg_custodial_months']], 'Average custodial sentence, indictable offences (12 months to June)', 'months'),
    ]
    pt = stats['prison_trend']['points']
    prison = '<table class="tbl"><tr><th>Week</th><th>Prison population</th><th>Useable capacity</th></tr>' + ''.join(f'<tr><td>{p["week"]}</td><td>{p["population"]:,}</td><td>{p.get("useable_operational_capacity", "") and format(p["useable_operational_capacity"], ",")}</td></tr>' for p in pt) + f'</table><p class="cap">{e(stats["prison_trend"]["note"])} Source: <a href="https://www.gov.uk/government/publications/prison-population-weekly-estate-figures-2026">MoJ weekly estate figures</a>.</p>'
    mil = '<ul class="mil">' + ''.join(f'<li><b>{e(m["date"])}</b> {e(m["label"])}</li>' for m in ms) + '</ul>'
    o = stats['ons_crime']
    b = f'''<h1 class="ed">Official statistics</h1><p class="sub">England &amp; Wales unless stated. Figures are read directly from the published ONS, Home Office and MoJ spreadsheets.</p>
<aside class="ctx"><b>Survey vs recorded.</b> The Crime Survey for England and Wales (CSEW) asks households about crimes they experienced, reported or not, and is the ONS's preferred measure of long-term trends for the crimes it covers. Police-recorded crime counts what police record; it is affected by reporting and recording practice and the ONS says it is better seen as a measure of police activity for many offence types. Lower-volume, high-harm crimes (homicide, knife and firearm offences) are only measured through police data.</aside>
{gap_html(stats)}<h2 class="sec">Recording milestones</h2>{mil}
<div class="charts">{''.join(charts)}</div>
<h2 class="sec">Prison population vs capacity</h2>{prison}
<h2 class="sec">Sources</h2><ul class="mil"><li><a href="{e(o['source_url'])}">{e(o['release_title'])}</a> (ONS, {e(o['release_date'])}) and its <a href="{e(o['appendix_tables_url'])}">appendix tables</a></li>
<li><a href="https://www.gov.uk/government/statistics/crime-outcomes-year-to-june-2026-data-tables">Home Office Crime Outcomes, year to June 2026</a></li>
<li><a href="https://www.gov.uk/government/statistics/criminal-justice-statistics-quarterly-june-2026/criminal-justice-statistics-quarterly-june-2026-html">MoJ Criminal Justice Statistics quarterly: June 2026</a></li></ul>'''
    (ROOT / 'stats.html').write_text(page('Official statistics', b, 0, 'stats'))

def gap_html(stats):
    g = stats.get('outcomes_gap')
    if not g: return ''
    ov = g['overall_volumes_ye_jun_2026']
    rows = ''
    for r in g['by_offence_group']:
        c, n = r['charged_summonsed_pct'], r['no_suspect_identified_pct']
        rows += f'<tr><th scope="row">{e(r["offence_group"].replace("of which: ", "&nbsp;&nbsp;- ") if False else r["offence_group"])}</th><td class="num">{c}%</td><td class="num">{n}%</td><td class="num">{r["evidential_difficulties_victim_not_supporting_pct"]}%</td><td class="bar"><span class="b-c" style="width:{c}%"></span><span class="b-n" style="width:{n}%"></span></td></tr>'
    charged = round(100 * ov['charged_summonsed'] / ov['total_offences'], 1)
    none = round(100 * ov['no_suspect_identified'] / ov['total_offences'], 1)
    return f'''<section class="gap"><h2 class="sec">The solved vs unsolved gap</h2>
<p><button type="button" class="btn" data-chart data-charged="{charged}" data-nosuspect="{none}">Share this figure</button></p>
<p class="big">Of <b>{ov["total_offences"]:,}</b> offences police recorded in England &amp; Wales in the year to June 2026, <b>{ov["charged_summonsed"]:,}</b> had resulted in a charge or summons and <b>{ov["no_suspect_identified"]:,}</b> were closed with <i>no suspect identified</i> (Home Office outcome 18).</p>
<p>The court sentencings in this archive are the <b>solved and prosecuted fraction</b>. Police appeals and Tier 3 video-evidence entries sit in the other columns: incidents where, when published, nobody had been charged.</p>
<div class="tblwrap"><table class="tbl gaptbl"><thead><tr><th>Offence group</th><th>Charged / summonsed</th><th>No suspect identified</th><th>Victim does not support action</th><th class="bar"><span class="lg b-c"></span> charged <span class="lg b-n"></span> no suspect</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="cap">{e(g["note"])} Source: <a href="{e(g["source_url"])}">{e(g["source"])}</a>.</p></section>'''

def build_method(stats, inc):
    feeds = json.loads((DATA / 'feeds.json').read_text())
    fl = ''.join(f'<li>{e(f["publisher"])} <small>({TIER[f["tier"]]})</small></li>' for f in feeds['feeds'])
    sk = ''.join(f'<li>{e(s["name"])}: {e(s["status"])}</li>' for s in feeds['skipped_feeds'])
    b = f'''<h1 class="ed">Method &amp; verification</h1>
<h2 class="sec">Three-layer ingestion</h2><ol class="mil"><li><b>Official primary sources (Tier 1):</b> Crown Prosecution Service news archive, Judiciary of Scotland sentencing statements, Courts and Tribunals Judiciary sentencing remarks, National Crime Agency, police forces with open feeds (PSNI, Avon and Somerset).</li>
<li><b>Established newsrooms (Tier 2):</b> BBC News (UK, England, London, Scotland, Wales, Northern Ireland), Sky News, Evening Standard, Reach plc regional court desks and Newsquest crime desks, all reporting police statements or court proceedings.</li>
<li><b>Video evidence (Tier 3):</b> authentic footage of a real UK incident (CCTV, bodycam, dashcam or bystander video) published by a police force or an established newsroom, even where no arrest, charge or prosecution is known. These entries carry a status such as <i>no arrest or charge known when the footage was published</i>.</li>
<li><b>X social video (Tier 3 social video):</b> authentic UK safety, crime and disorder videos from X are published directly in the <a href="videos.html">Videos</a> section with the post headline, the embedded video and the X source link. Each is labelled Tier 3 social video. A matching news-outlet story is not required. Standalone clips are marked so they do not crowd the main news feed. Anonymous uploads, unverified reposts and anything that could be AI-generated or staged are excluded.</li></ol>
<h2 class="sec">Inclusion rules (anti-rumour policy)</h2><ul class="mil"><li>A news or court entry needs a public source URL from an official body or an established newsroom, a date and a place. A Tier 3 social video may cite the X post itself as its source.</li><li>An automated news item is kept only when its headline/standfirst names an offence and a case stage (reported to police, arrest, charge, conviction, sentence). Fraud, driving and regulatory cases are excluded from the automated news feeds.</li>
<li>Summaries reuse the publisher's own standfirst text; nothing is estimated, extrapolated or written up beyond the source. Sentences are shown only when the source states them.</li><li>Duplicates (same URL, or near-identical headline in the same month) are merged.</li><li>Dates are publication / announcement dates unless the entry states otherwise. Arrested or charged people are presumed innocent unless convicted.</li></ul>
<h2 class="sec">Video policy</h2><p>Videos are embedded from the original host (YouTube via privacy-enhanced embeds, X posts, publisher pages). The Videos section lists every embeddable clip, newest first, including Tier 3 social videos that have no separate news-outlet story. Playback stops when a video scrolls off screen or its story is closed, and X embeds follow the light or dark theme. No video is downloaded or re-hosted.</p>
<h2 class="sec">Coverage limits</h2><p>This archive is a sample of publicly reported cases, not a count of crime. The CPS archive covers England and Wales; Scotland comes from the Judiciary of Scotland and BBC Scotland/Daily Record; Northern Ireland from PSNI, BBC NI and Belfast Live. Many single-force police websites block automated access and are not yet included. For volumes, use the <a href="stats.html">official statistics</a>.</p>
<h2 class="sec">Feeds polled ({len(feeds["feeds"])})</h2><ul class="mil cols">{fl}</ul><h2 class="sec">Tested but not usable</h2><ul class="mil">{sk}</ul>'''
    (ROOT / 'methodology.html').write_text(page('Method', b, 0, 'method'))

def local_link_path(href):
    """On-disk path for a local href/src, or None when the link is external or empty.

    Query strings (the ?v= cache buster) and fragments are stripped before the
    path is checked, so styles.css?v=abc still resolves to styles.css.
    """
    if re.match(r'(https?:|mailto:|tel:|data:|javascript:)', href): return None
    parts = urlsplit(href)
    if parts.scheme or parts.netloc: return None
    path = unquote(parts.path)
    if not path: return None
    return path

def write_stories(inc, built, wing_l=''):
    by = {i['id']: i for i in inc}
    of = case_threads.thread_index(built)
    threads_by = {t['id']: t for t in built}
    folder = ROOT / 'stories'
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir()
    ids = [i['id'] for i in inc]
    for n, i in enumerate(inc):
        th = threads_by.get(of.get(i['id']))
        timeline = ''
        if th and len(th['story_ids']) > 1:
            rows = []
            for sid in th['story_ids']:
                o = by[sid]
                mark = ' class="now"' if sid == i['id'] else ''
                rows.append(f'<li{mark}><a href="{e(sid)}.html"><b>{e(o["date"])} · {e(o.get("stage_tag") or "")}</b> {e(o["title"])}</a></li>')
            timeline = (f'<h2 class="sec" id="timeline">This case</h2>'
                        f'<button type="button" data-follow="{e(th["id"])}">Follow case</button>'
                        f'<ol class="timeline">{"".join(rows)}</ol>'
                        f'<p class="fine">These are separate records. Nothing here has been merged.</p>')
        newer = ids[n - 1] if n else ''
        older = ids[n + 1] if n + 1 < len(ids) else ''
        nav = '<nav class="pn">' + (f'<a href="{e(newer)}.html">Newer</a>' if newer else '<span></span>') + '<a href="../index.html">Feed</a>' + (f'<a data-next href="{e(older)}.html">Older</a>' if older else '<span></span>') + '</nav>'
        facts = [('Date', i['date']), ('Place', ', '.join(x for x in [i.get('location'), i.get('region'), i.get('nation')] if x)),
                  ('Category', CAT.get(i.get('category'), i.get('category'))), ('Stage', i.get('stage_tag') or i.get('stage')),
                  ('Verification', 'Tier 3 social video' if i.get('videos_only') else TIER.get(i.get('verification_tier'), ''))]
        if i.get('sentence'):
            facts.append(('Outcome', i['sentence']))
        fact_html = ''.join(f'<dt>{e(a)}</dt><dd>{e(b)}</dd>' for a, b in facts)
        srcs = []
        for s in i.get('sources') or []:
            srcs.append(f'<li><a href="{e(s.get("url"))}" rel="noopener" target="_blank"><span><b>{e(s.get("publisher") or "Source")}</b><br>{e(s.get("title") or "")}</span><span>↗</span></a></li>')
        vids = []
        first_frame = True
        for video in i.get('videos') or []:
            bit = chrome.facade(video, i, 1, eager=first_frame)
            if bit and 'class="vslot' in bit:
                first_frame = False
            vids.append(bit)
        vids = ''.join(vids)
        related = []
        mine = of.get(i['id'])
        for o in inc:
            if o['id'] == i['id'] or not o.get('has_embed'):
                continue
            score = 0
            if mine and of.get(o['id']) == mine:
                score += 6
            if o.get('location') and o.get('location') == i.get('location'):
                score += 5
            if o.get('category') == i.get('category'):
                score += 3
            if o.get('region') == i.get('region'):
                score += 2
            if score:
                related.append((score, o['date'], o))
        related.sort(key=lambda row: (row[0], row[1]), reverse=True)
        next_rows = [o for _, _, o in related[:8]]
        if len(next_rows) < 4:
            for o in inc:
                if o['id'] != i['id'] and o.get('has_embed') and o not in next_rows:
                    next_rows.append(o)
                if len(next_rows) >= 8:
                    break
        up_next = ''.join(
            f'<li><a href="{e(o["id"])}.html" data-provider="{e(chrome.platform_code(o))}"><b>{e(o["date"])}</b> {e(o["title"])}</a></li>'
            for o in next_rows)
        summary = (i.get('summary') or '')[:220]
        poster = next((v.get('poster') for v in i.get('videos') or [] if v.get('poster')), '')
        card = f'{chrome.ORIGIN}/media/og/{i["id"]}.png'
        image = card
        tier = 'Tier 3 social video' if i.get('videos_only') else TIER.get(i.get('verification_tier'), '')
        place = i.get('location') or i.get('region') or ''
        when = (i.get('posted_at') or i.get('date') or '')[:16].replace('T', ' ')
        src0 = (i.get('sources') or [{}])[0]
        head = (f'<header class="wf-head"><h1>{e(i["title"])}</h1>'
                f'<p class="wf-meta"><a class="srcbadge" href="{e(src0.get("url") or "")}" rel="noopener" target="_blank">{e(src0.get("publisher") or "Source")}</a>'
                f'<span>{e(tier)}</span><span>{e(place)}</span><time datetime="{e(i.get("posted_at") or i.get("date") or "")}">{e(when)}</time></p></header>')
        prev_btn = (f'<button type="button" class="stage-nav stage-prev" data-href="{e(newer)}.html" aria-label="Previous video">‹</button>' if newer else '<button type="button" class="stage-nav stage-prev" disabled aria-label="Previous video">‹</button>')
        next_btn = (f'<button type="button" class="stage-nav stage-next" data-href="{e(older)}.html" aria-label="Next video">›</button>' if older else '<button type="button" class="stage-nav stage-next" disabled aria-label="Next video">›</button>')
        cap = (f'<p class="vcap">Video posted by <a href="{e(src0.get("url") or "")}" rel="noopener" target="_blank">{e(src0.get("publisher") or "the source")}</a></p>' if vids else '')
        scrub = '<button type="button" class="scrub" aria-label="Clip progress" role="slider" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i></i></button>' if ('data-xsrc=' in vids or 'data-provider="file"' in vids) else ''
        stage = (f'<div class="stage" id="stage"><div class="vframe">{vids}{prev_btn}{next_btn}{scrub}</div>{cap}</div>' if vids else '')
        watch = (f'<div class="watch-first">{head}{stage}<a class="wf-peek" href="#details">▼ DETAILS</a></div>' if vids else head)
        body = f'''<article class="sheet" data-watch="{e(i["id"])}" data-cat="{e(i.get("category") or "")}" data-nation="{e(i.get("nation") or "")}">
{wing_l}
{watch}
<section id="details" class="wf-details">{nav}
<p class="stand">{e(i.get("summary") or "")}</p>
<div class="actions"><button type="button" data-share="{e(i["id"])}" data-title="{e(i["title"])}">Share</button>
<button type="button" data-card="{e(i["id"])}" data-title="{e(i["title"])}">Card</button>
<button type="button" data-save="{e(i["id"])}">Save</button>
<button type="button" data-later="{e(i["id"])}">Watch later</button>
<button type="button" data-sub="area:{e(i.get("location") or i.get("region") or "")}">Follow area</button>
<button type="button" data-sub="cat:{e(i.get("category") or "")}">Follow category</button></div>
<aside id="reality" class="reality" hidden data-cat="{e(i.get("category") or "")}" data-nation="{e(i.get("nation") or "")}"></aside>
{timeline}
<dl class="facts">{fact_html}</dl>
<h2 class="sec">Sources</h2><ul class="srcs">{''.join(srcs)}</ul>
<p class="fine">The summary restates the publisher. People who have been charged are presumed innocent unless a court has convicted them. J and K move through related records. [ and ] hide the side rails. T hides both. Space plays. M mutes.</p>
</section>
<section class="related upnext railsec" id="related" data-sec="related" data-for="{e(i["id"])}" aria-label="Related records">
<h2 class="sec tag"><button type="button" class="sechide sec-r" data-sec="related" aria-pressed="false" aria-label="Hide related">▶</button>Related</h2>
<div id="related-feed"></div>
<div id="related-sentinel"></div>
<noscript><ol>{up_next}</ol></noscript>
</section>
</article>'''
        safe = copytext.safe_headline(i)
        og = {'title': safe, 'description': safe, 'url': f'{chrome.ORIGIN}/stories/{i["id"]}.html', 'image': image, 'type': 'article'}
        keys = []
        for v in i.get('videos') or []:
            code = v.get('provider') or ''
            if code in ('file', 'mynewsdesk'):
                code = 'police'
            if code:
                keys.append(code)
        preload = f'<link rel="preload" as="image" href="../{e(poster)}" fetchpriority="high">' if poster else ''
        (folder / f'{i["id"]}.html').write_text(page(i['title'], body, 1, mode='watch', description=safe, og=og, extra_head=preload + chrome.video_head(keys)))
    print(f'stories: {len(inc)}')


def write_map():
    led = chrome.led_svg()
    body = f'''<h1 class="ed">P300 Map</h1>
<p class="sub">Archive reports by region. The light is a count of stories, not a crime rate.</p>
<div id="map-mount">{led}</div>
<div class="regionkeys" id="regionkeys"></div>
<div class="replay"><p class="kicker">Time replay</p>
<div class="g2"><label>Month<select id="replay-month"></select></label><label>Category<select id="replay-cat"></select></label></div>
<p id="replay-date"></p>
<div class="row"><button type="button" class="btn" id="replay-play">Play</button><input id="replay-range" type="range" min="0" max="0" value="0" aria-label="Replay day"></div>
<p class="fine">A month plays in about 20 seconds. Each step is one real day in the archive.</p></div>
<form class="lookup" id="postcode"><label>UK postcode<input id="pc" name="pc" autocomplete="postal-code" inputmode="text" placeholder="SW1A 1AA"></label><button class="btn" type="submit">Look up</button></form>
<div id="pc-out" aria-live="polite"></div>
<div id="map-list"></div>'''
    (ROOT / 'map.html').write_text(page('Map', body, 0, 'map', mode='map'))


def write_cases(inc, built):
    by = {i['id']: i for i in inc}
    sky = constellations.build_constellations(inc, built)
    items = []
    for t in built:
        rows = ''.join(
            f'<li><a href="stories/{e(sid)}.html"><b>{e(by[sid]["date"])} · {e(by[sid].get("stage") or by[sid].get("stage_tag") or "")}</b> {e(by[sid]["title"])}</a></li>'
            for sid in t['story_ids'] if sid in by
        )
        items.append(
            f'<li id="{e(t["id"])}" data-case="{e(t["id"])}">'
            f'<button type="button" data-follow="{e(t["id"])}">Follow constellation</button>'
            f'<button type="button" class="btn ghost" data-share-case="{e(t["id"])}">Share</button>'
            f'<h2 class="sec"><a href="cases.html?c={e(t["id"])}#{e(t["id"])}">{e(t["title"])}</a></h2>'
            f'<ol class="timeline">{rows}</ol></li>'
        )
    body = f'''<h1 class="ed">P500 Case Constellations</h1>
<p class="sub">{sky["threads"]} constellations · {sky["stars"]} real records. Each line is still its own record.</p>
<p class="fine">{e(sky["note"])}</p>
{constellations.legend_html()}
<div class="sky-keys">
<button type="button" class="btn ghost" id="following-only" aria-pressed="false">Following</button>
<button type="button" class="btn ghost" id="sky-layout" aria-pressed="false">Real data order</button>
<button type="button" class="btn" id="sky-share">Share sky card</button>
</div>
<figure class="sky-desk">{constellations.svg_chart(sky)}
<figcaption class="fine">Decorative layout seeded from each case id. Star count, dates, places and stages are real. Charged cases stay official facts only. A person is presumed innocent unless a court has convicted.</figcaption>
</figure>
<ul class="pc-list" id="case-list">{''.join(items)}</ul>'''
    (ROOT / 'cases.html').write_text(page('Case Constellations', body, 0, 'cases', mode='cases'))


def write_testcard():
    bars = ''.join(f'<i style="background:{c}"></i>' for c in ['#fff', '#FFE14A', '#3DFFF3', '#39FF6A', '#FF2A2A', '#3A4BFF', '#FF4DFF', '#111'])
    body = f'''<article class="testcard"><h1 class="ed">P000</h1>
<p class="sub">Test card. This page is not a report and contains no incident.</p>
<div class="testbars" aria-hidden="true">{bars}</div>
<div class="circle">SAFER<br>THAN EVER</div>
<p>If you can read this, the tube is pressurised. Ride back on P100. This card is not a report.</p></article>'''
    (ROOT / 'p000.html').write_text(page('Test card', body, 0, 'test'))


def write_offline():
    body = '''<h1 class="ed">Tube hold</h1><p>The tube lost pressure. This is the last edition this deck stowed. It refills from the network when you are back, and it will not pretend an old edition is live.</p><p><a href="index.html">Rejoin the deck</a></p>'''
    (ROOT / 'offline.html').write_text(page('Offline', body, 0))


def _rfc(day):
    y, m, d = (int(x) for x in day.split('-'))
    return dt.datetime(y, m, d, 12, tzinfo=dt.timezone.utc).strftime('%a, %d %b %Y %H:%M:%S GMT')


def write_feeds(inc):
    stories = [i for i in inc if not i.get('videos_only')][:40]
    videos = [i for i in inc if i.get('has_embed')][:40]
    def items(rows):
        out = []
        for i in rows:
            url = f'{chrome.ORIGIN}/stories/{i["id"]}.html'
            out.append((i, url))
        return out
    def rss(title, path, rows):
        body = ''.join(f'<item><title>{e(i["title"])}</title><link>{url}</link><guid>{url}</guid><pubDate>{_rfc(i["date"])}</pubDate><description>{e(i.get("summary") or "")}</description></item>' for i, url in items(rows))
        xml = f'<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>{e(title)}</title><link>{chrome.ORIGIN}/</link><description>{e(TAGLINE)}</description>{body}</channel></rss>'
        (ROOT / path).write_text(xml)
    def atom(title, path, rows):
        body = ''.join(f'<entry><title>{e(i["title"])}</title><link href="{url}"/><id>{url}</id><updated>{i["date"]}T12:00:00Z</updated><summary>{e(i.get("summary") or "")}</summary></entry>' for i, url in items(rows))
        xml = f'<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>{e(title)}</title><link href="{chrome.ORIGIN}/"/><updated>{rows[0]["date"]}T12:00:00Z</updated><id>{chrome.ORIGIN}/{path}</id>{body}</feed>'
        (ROOT / path).write_text(xml)
    def jfeed(title, path, rows):
        doc = {'version': 'https://jsonfeed.org/version/1.1', 'title': title, 'home_page_url': chrome.ORIGIN + '/', 'feed_url': chrome.ORIGIN + '/' + path,
               'items': [{'id': url, 'url': url, 'title': i['title'], 'content_text': i.get('summary') or '', 'date_published': i['date'] + 'T12:00:00Z'} for i, url in items(rows)]}
        (ROOT / path).write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    rss('Safer Than Ever UK', 'feed.xml', stories)
    atom('Safer Than Ever UK', 'feed.atom', stories)
    jfeed('Safer Than Ever UK', 'feed.json', stories)
    rss('Safer Than Ever UK videos', 'videos.xml', videos)
    atom('Safer Than Ever UK videos', 'videos.atom', videos)
    jfeed('Safer Than Ever UK videos', 'videos.json', videos)


def write_manifest():
    doc = {
        'name': 'Safer Than Ever UK', 'short_name': 'Safer Than Ever', 'start_url': './index.html', 'scope': './',
        'display': 'standalone', 'background_color': '#070B12', 'theme_color': '#070B12',
        'description': TAGLINE,
        'icons': [
            {'src': 'assets/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
            {'src': 'assets/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'},
        ],
    }
    (ROOT / 'manifest.webmanifest').write_text(json.dumps(doc, indent=1))


def write_worker():
    version = f'{DATA_V}-{CSS_V}-{JS_V}'
    (ROOT / 'sw.js').write_text(f'''/* Safer Than Ever service worker. Section pages are stale-while-revalidate so a channel change can paint from cache. Stories and data stay network-first. */
const VERSION = 'steuk-{version}';
const SHELL = ['./offline.html', './index.html', './briefing.html', './videos.html', './live.html', './map.html', './stats.html', './cases.html', './styles.css?v={CSS_V}', './app.js?v={JS_V}', './constellations.js?v={JS_V}', './assets/favicon.svg', './assets/icon-192.png', './assets/icon-512.png', './manifest.webmanifest'];
self.addEventListener('install', (event) => {{
  event.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
}});
self.addEventListener('activate', (event) => {{
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
}});
function isData(url) {{
  return /\\/(data\\/|feed\\.|videos\\.(xml|atom|json)|catalogue\\.js|threads\\.js|constellations\\.js|uk-grid\\.js|place-coords\\.js|briefing\\.js)/.test(url.pathname) || url.pathname.endsWith('.json');
}}
async function networkFirst(request) {{
  const cache = await caches.open(VERSION);
  try {{
    const fresh = await fetch(request);
    if (fresh && fresh.ok) cache.put(request, fresh.clone());
    return fresh;
  }} catch (err) {{
    const cached = await cache.match(request);
    if (cached) return cached;
    if (request.mode === 'navigate') {{
      const offline = await cache.match('./offline.html');
      if (offline) return offline;
    }}
    throw err;
  }}
}}
self.addEventListener('fetch', (event) => {{
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin || event.request.method !== 'GET') return;
  const doc = event.request.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/');
  const section = /\\/(index|live|videos|map|stats|cases|methodology|quiz|recap|briefing|embed)\\.html$/.test(url.pathname) || /\\/$/.test(url.pathname);
  const poster = /\\/media\\/(posters|fonts|og)\\//.test(url.pathname);
  if (poster || section) event.respondWith(caches.open(VERSION).then(async (cache) => {{
    const hit = await cache.match(event.request);
    const fresh = fetch(event.request).then((res) => {{ if (res && res.ok) cache.put(event.request, res.clone()); return res; }}).catch(() => hit);
    return hit || fresh;
  }}));
  else if (doc || isData(url)) event.respondWith(networkFirst(event.request));
}});
''')


def check_links():
    bad = []
    pages = [p for p in ROOT.rglob('*.html') if '_sources' not in p.parts and 'site' not in p.parts[len(ROOT.parts):][:1]]
    for p in pages:
        for h in re.findall(r'(?:href|src)="([^"]*)"', p.read_text()):
            path = local_link_path(h)
            if path is None: continue
            if path.startswith('/'): bad.append(f'{p.relative_to(ROOT)} absolute {h}'); continue
            if not (p.parent / path).resolve().exists(): bad.append(f'{p.relative_to(ROOT)} -> {h}')
    print(f'link check: {len(pages)} pages, {len(bad)} broken')
    for b in bad[:20]: print('  BROKEN', b)
    if bad: sys.exit(2)

def render_articles():
    """Write article and two-tier pages. Does not read incidents back out to disk."""
    import importlib.util
    path = ROOT / 'tools' / 'articles' / 'render.py'
    spec = importlib.util.spec_from_file_location('steuk_articles_render', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.render_site()


if __name__ == '__main__':
    if '--articles' in sys.argv:
        render_articles()
        check_links()
    else:
        main()
