#!/usr/bin/env python3
"""Safer Than Ever UK - static site generator (stdlib only). Run: python3 build.py"""
import json, re, html, sys, datetime as dt, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
SITE = 'Safer Than Ever UK'
TAGLINE = 'A dated, sourced archive of reported UK crime and court outcomes, set beside the official statistics.'
CAT = {'attempted_abduction': 'Attempted abduction', 'murder_homicide': 'Murder / homicide', 'knife_crime': 'Knife crime',
       'firearms_drugs': 'Firearms & drugs', 'sexual_offences': 'Sexual offences', 'domestic_abuse': 'Domestic abuse',
       'robbery': 'Robbery', 'public_disorder': 'Public disorder', 'violent_assault': 'Violent assault', 'other_serious': 'Other serious'}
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
    return i

def fmt(d): return dt.date.fromisoformat(d).strftime('%A %-d %B %Y')
def fmt_short(d): return dt.date.fromisoformat(d).strftime('%-d %b %Y')
def wk(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar(); return f'{y}-W{w:02d}'
def month_name(m): return dt.date.fromisoformat(m + '-01').strftime('%B %Y')
def wk_label(k):
    y, w = k.split('-W'); mon = dt.date.fromisocalendar(int(y), int(w), 1)
    return f"Week {int(w)}, {y} ({mon.strftime('%-d %b')} - {(mon + dt.timedelta(6)).strftime('%-d %b %Y')})"

def page(title, body, depth=0, active=''):
    up = '../' * depth
    nav = ''.join(f'<a href="{up}{h}"{" aria-current=page" if k == active else ""}>{t}</a>' for k, h, t in
                  [('home', 'index.html', 'Front page'), ('months', 'months/index.html', 'Editions'), ('stats', 'stats.html', 'Official stats'), ('method', 'methodology.html', 'Method')])
    return f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)} | {SITE}</title><meta name="description" content="{e(TAGLINE)}"><meta name="theme-color" content="#111111">
<link rel="stylesheet" href="{up}styles.css"></head><body>
<header class="mast"><a class="brand" href="{up}index.html">{SITE}</a><p class="tag">{e(TAGLINE)}</p><nav class="topnav">{nav}</nav></header>
<main>{body}</main>
<footer><p>Every entry links to its public source. Summaries are the publisher's own standfirst or a neutral restatement; nothing is estimated. Official figures: ONS, Home Office, Ministry of Justice. <a href="{up}methodology.html">Method &amp; verification</a>.</p></footer>
<script src="{up}app.js" defer></script></body></html>'''

def yt_id(u):
    m = re.search(r'(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})', u or ''); return m and m.group(1)

def video(v):
    u = v.get('url', ''); t = e(v.get('title') or 'Video')
    y = yt_id(v.get('embed_url') or u)
    em = v.get('embed_url') or ''
    if em.startswith('https://mnd-assets.mynewsdesk') or em.startswith('https://mnd-assets.mynewsdesk.dev'):
        return f'<figure class="vid"><iframe loading="lazy" src="{e(em)}" title="{t}" allowfullscreen></iframe><figcaption>{t} &middot; <a href="{e(u)}" rel="noopener" target="_blank">source page</a></figcaption></figure>'
    if y:
        return f'<figure class="vid"><iframe loading="lazy" src="https://www.youtube-nocookie.com/embed/{y}" title="{t}" allow="encrypted-media; picture-in-picture" allowfullscreen></iframe><figcaption>{t}</figcaption></figure>'
    if re.search(r'(x|twitter)\.com/[^/]+/status/\d+', u):
        return f'<blockquote class="twitter-tweet" data-dnt="true"><a href="{e(u)}">{t}</a></blockquote>'
    return f'<a class="vidcard" href="{e(u)}" rel="noopener" target="_blank"><span>&#9654;</span> {t}</a>'

def entry(i, depth, show_date=True):
    up = '../' * depth
    src = ' &middot; '.join(f'<a href="{e(s["url"])}" rel="noopener" target="_blank">{e(s.get("publisher") or "Source")}</a>' for s in i['sources'])
    vids = ''.join(video(v) for v in i['videos'])
    tier = i['verification_tier']
    meta = [f'<span class="pill c-{i["category"]}">{CAT[i["category"]]}</span>', f'<span class="pill st">{e(i["stage"])}</span>', f'<span class="pill {tier}">{TIER[tier]}</span>']
    if i['videos']: meta.append('<span class="pill vid-p">&#9654; Video</span>')
    d = f'<a class="date" href="{up}days/{i["date"]}.html">{fmt_short(i["date"])}</a> &middot; ' if show_date else ''
    sent = f'<p class="sent"><b>Outcome:</b> {e(i["sentence"])}</p>' if i.get('sentence') else ''
    if i.get('prosecution_status'): sent += f'<p class="sent ps"><b>Status:</b> {e(PSTATUS.get(i["prosecution_status"], i["prosecution_status"]))}</p>'
    return f'''<article class="entry" id="{e(i["id"])}" data-cat="{i["category"]}" data-nation="{e(i["nation"])}" data-region="{e(i["region"])}" data-stage="{i["stage"]}" data-tier="{tier}" data-video="{1 if i["videos"] else 0}">
<div class="meta">{''.join(meta)}</div><h3>{e(i["title"])}</h3><p class="where">{d}{e(i.get("location") or i["region"])} &middot; {e(i["region"])}, {e(i["nation"])}</p>
<p>{e(i.get("summary"))}</p>{sent}{vids}<p class="src">Sources: {src}</p></article>'''

def svg_chart(series_list, title, unit, milestones=(), w=460, h=230):
    pts_all = [p for s in series_list for p in s['points']]
    if not pts_all: return ''
    n = max(len(s['points']) for s in series_list)
    vmax = max(p['value'] for p in pts_all) * 1.08; pad_l, pad_b, pad_t = 58, 30, 12
    cw, ch = w - pad_l - 10, h - pad_b - pad_t
    colors = ['#c0392b', '#1f5f99', '#2d8a4e']
    out = [f'<figure class="chart"><figcaption>{e(title)} <small>({e(unit)})</small></figcaption><svg viewBox="0 0 {w} {h}" role="img" aria-label="{e(title)}">']
    for k in range(5):
        y = pad_t + ch - ch * k / 4; val = vmax * k / 4
        out.append(f'<line x1="{pad_l}" x2="{w-10}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{pad_l-4}" y="{y+4:.1f}" class="ax" text-anchor="end">{val:,.0f}</text>')
    for si, s in enumerate(series_list):
        m = len(s['points'])
        xy = [(pad_l + cw * (j / max(m - 1, 1)), pad_t + ch - ch * p['value'] / vmax) for j, p in enumerate(s['points'])]
        out.append(f'<polyline fill="none" stroke="{colors[si]}" stroke-width="2.5" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in xy)}"/>')
        for (x, y), p in zip(xy, s['points']):
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{colors[si]}"><title>{e(p["period"])}: {p["value"]:,}</title></circle>')
        first, last = s['points'][0], s['points'][-1]
        out.append(f'<text x="{pad_l}" y="{h-8}" class="ax">{e(first["period"])}</text><text x="{w-10}" y="{h-8}" class="ax" text-anchor="end">{e(last["period"])}</text>')
    out.append('</svg>')
    if len(series_list) > 1:
        out.append('<p class="legend">' + ' '.join(f'<span style="color:{colors[k]}">&#9632;</span> {e(s["title"])}' for k, s in enumerate(series_list)) + '</p>')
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
    inc = [norm(i) for i in doc['incidents']]
    ids = [i['id'] for i in inc]
    if len(ids) != len(set(ids)): errors.append('duplicate ids: ' + ', '.join(sorted({x for x in ids if ids.count(x) > 1})))
    if errors:
        print('VALIDATION ERRORS:'); [print(' -', x) for x in errors[:50]]; sys.exit(1)
    inc.sort(key=lambda i: (i['date'], i['id']), reverse=True)
    for d in ('days', 'weeks', 'months'):
        shutil.rmtree(ROOT / d, ignore_errors=True); (ROOT / d).mkdir()
    by_day, by_week, by_month = {}, {}, {}
    for i in inc:
        by_day.setdefault(i['date'], []).append(i); by_week.setdefault(wk(i['date']), []).append(i); by_month.setdefault(i['date'][:7], []).append(i)
    days, months = sorted(by_day, reverse=True), sorted(by_month, reverse=True)
    # search index (works on file:// and https)
    idx = [{'i': i['id'], 'd': i['date'], 't': i['title'], 'c': i['category'], 'n': i['nation'], 'r': i['region'], 's': i['stage'], 'v': i['verification_tier'], 'x': 1 if i['videos'] else 0, 'l': i.get('location') or '', 'p': ' '.join(s.get('publisher', '') for s in i['sources'])} for i in inc]
    (DATA / 'search-index.js').write_text('window.STEUK_INDEX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':')) + ';')
    pr = stats['ons_crime']['police_recorded_crime']; cs = stats['ons_crime']['csew']
    sr = stats.get('series', {})
    strip = [('CSEW violence (YE Jun 2026)', f"{cs['violence_with_or_without_injury_incidents']:,}", 'survey estimate'),
             ('Police-recorded homicide', f"{pr['homicide']:,}", 'YE Jun 2026'),
             ('Knife / sharp instrument offences', f"{pr['knife_or_sharp_instrument_offences']:,}", 'YE Jun 2026'),
             ('Charge / summons rate', f"{sr['charge_rate']['points'][-1]['value']}%" if 'charge_rate' in sr else '', 'YE Jun 2026'),
             ('Prison population', '86,796', 'w/c 7 Dec 2026 (capacity 89,083)')]
    strip_html = '<section class="strip">' + ''.join(f'<a href="stats.html" class="kpi"><b>{v}</b><span>{e(k)}</span><small>{e(n)}</small></a>' for k, v, n in strip) + '</section>'
    counts = {}
    for i in inc: counts[i['date'][:4]] = counts.get(i['date'][:4], 0) + 1
    jump = '<nav class="jump" aria-label="Editions by month">' + ''.join(f'<a href="months/{m}.html">{dt.date.fromisoformat(m+"-01").strftime("%b %Y")} <small>{len(by_month[m])}</small></a>' for m in months) + '</nav>'
    recent = inc[:60]
    body = f'''{strip_html}<section class="intro"><h1>The archive</h1><p><b>{len(inc):,}</b> sourced entries from {fmt_short(inc[-1]["date"])} to {fmt_short(inc[0]["date"])} &middot; {sum(1 for i in inc if i["verification_tier"]=="tier1_official"):,} from official bodies &middot; {sum(1 for i in inc if i["videos"])} with video.</p>{jump}</section>
{filters()}<div id="results" class="results" hidden></div><section id="recent"><h2 class="sec">Latest 60 entries</h2>{''.join(entry(i, 0) for i in recent)}<p class="more"><a href="months/index.html">All monthly editions &rarr;</a></p></section>
<script src="data/search-index.js" defer></script>'''
    (ROOT / 'index.html').write_text(page('Front page', body, 0, 'home'))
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
        summ = '<p class="cats">' + ' '.join(f'<span class="pill c-{c}">{CAT[c]} {n}</span>' for c, n in sorted(cc.items(), key=lambda x: -x[1])) + '</p>'
        grp = {}
        for i in items: grp.setdefault(i['date'], []).append(i)
        b = f'<h1 class="ed">{month_name(m)}</h1><p class="sub">Monthly edition &middot; {len(items)} entries &middot; {sum(1 for i in items if i["videos"])} with video</p>{summ}{ctx}{nav}' + ''.join(f'<h2 class="sec"><a href="../days/{d}.html">{fmt(d)}</a></h2>' + ''.join(entry(i, 1, False) for i in grp[d]) for d in sorted(grp, reverse=True)) + nav
        (ROOT / 'months' / f'{m}.html').write_text(page(month_name(m), b, 1, 'months'))
    years = sorted({m[:4] for m in months}, reverse=True)
    mi = '<h1 class="ed">Editions</h1>' + ''.join(f'<h2 class="sec">{y} <small>({counts[y]} entries)</small></h2><ul class="mlist">' + ''.join(f'<li><a href="{m}.html">{month_name(m)}</a> <small>{len(by_month[m])} entries</small></li>' for m in months if m.startswith(y)) + '</ul>' for y in years)
    mi += '<h2 class="sec">Weekly editions</h2><ul class="mlist">' + ''.join(f'<li><a href="../weeks/{w}.html">{wk_label(w)}</a> <small>{len(by_week[w])}</small></li>' for w in wks) + '</ul>'
    (ROOT / 'months' / 'index.html').write_text(page('Editions', mi, 1, 'months'))
    build_stats(stats); build_method(stats, inc)
    check_links()
    print(f'OK: {len(inc)} entries, {len(days)} day pages, {len(wks)} week pages, {len(months)} month pages')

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
    return f'''<section class="gap"><h2 class="sec">The solved vs unsolved gap</h2>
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
<li><b>Video evidence (Tier 3):</b> authentic footage of a real UK incident (CCTV, bodycam, dashcam or bystander video) published by a police force or an established newsroom, even where no arrest, charge or prosecution is known. These entries carry a status such as <i>no arrest or charge known when the footage was published</i>. Anonymous uploads, unverified reposts and anything that could be AI-generated or staged are excluded.</li>
<li><b>Social media (discovery only):</b> other posts on X or video platforms are used only to find leads; a private individual's post alone is never published.</li></ol>
<h2 class="sec">Inclusion rules (anti-rumour policy)</h2><ul class="mil"><li>An entry needs a public source URL from an official body or an established newsroom, a date and a place.</li><li>An automated item is kept only when its headline/standfirst names an offence and a case stage (reported to police, arrest, charge, conviction, sentence). Fraud, driving and regulatory cases are excluded.</li>
<li>Summaries reuse the publisher's own standfirst text; nothing is estimated, extrapolated or written up beyond the source. Sentences are shown only when the source states them.</li><li>Duplicates (same URL, or near-identical headline in the same month) are merged.</li><li>Dates are publication / announcement dates unless the entry states otherwise. Arrested or charged people are presumed innocent unless convicted.</li></ul>
<h2 class="sec">Video policy</h2><p>Videos are embedded from the original host (YouTube via privacy-enhanced embeds, X posts, publisher pages). No video is downloaded or re-hosted.</p>
<h2 class="sec">Coverage limits</h2><p>This archive is a sample of publicly reported cases, not a count of crime. The CPS archive covers England and Wales; Scotland comes from the Judiciary of Scotland and BBC Scotland/Daily Record; Northern Ireland from PSNI, BBC NI and Belfast Live. Many single-force police websites block automated access and are not yet included. For volumes, use the <a href="stats.html">official statistics</a>.</p>
<h2 class="sec">Feeds polled ({len(feeds["feeds"])})</h2><ul class="mil cols">{fl}</ul><h2 class="sec">Tested but not usable</h2><ul class="mil">{sk}</ul>'''
    (ROOT / 'methodology.html').write_text(page('Method', b, 0, 'method'))

def check_links():
    bad = []
    pages = [p for p in ROOT.rglob('*.html') if '_sources' not in p.parts and 'site' not in p.parts[len(ROOT.parts):][:1]]
    for p in pages:
        for h in re.findall(r'(?:href|src)="([^"#]+)', p.read_text()):
            if re.match(r'(https?:|mailto:|tel:|data:)', h): continue
            if h.startswith('/'): bad.append(f'{p.relative_to(ROOT)} absolute {h}'); continue
            if not (p.parent / h.split('?')[0]).resolve().exists(): bad.append(f'{p.relative_to(ROOT)} -> {h}')
    print(f'link check: {len(pages)} pages, {len(bad)} broken')
    for b in bad[:20]: print('  BROKEN', b)
    if bad: sys.exit(2)

if __name__ == '__main__':
    main()
