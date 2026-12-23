#!/usr/bin/env python3
"""HTML chrome for the Safer Than Ever static site. build.py is still the build."""
import html, json, re
from pathlib import Path
import providers

ROOT = Path(__file__).resolve().parent
SITE = 'Safer Than Ever UK'
ORIGIN = 'https://dm1888-prog.github.io/safer-than-ever-uk'
CSS_V = JS_V = DATA_V = ''
VID_N = 0
TICKER_ITEMS = []
XMAP = {}


def ticker_html(depth):
    if not TICKER_ITEMS:
        return ''
    up = '../' * depth
    bits = ''.join(f'<a href="{up}stories/{e(i)}.html">{e(label)}</a>' for i, label in TICKER_ITEMS)
    return f'<div class="ticker-track">{bits}{bits}</div>'
e = lambda s: html.escape(str(s if s is not None else ''), quote=True)

CAT = {
    'attempted_abduction': 'Attempted abduction', 'murder_homicide': 'Murder / homicide',
    'knife_crime': 'Knife crime', 'firearms_drugs': 'Firearms & drugs', 'sexual_offences': 'Sexual offences',
    'domestic_abuse': 'Domestic abuse', 'robbery': 'Robbery', 'public_disorder': 'Public disorder',
    'violent_assault': 'Violent assault', 'theft': 'Theft', 'road_safety': 'Road safety', 'other_serious': 'Other serious',
}
TIER = {'tier1_official': 'Tier 1 Official', 'tier2_newsroom': 'Tier 2 Press', 'tier3_video_evidence': 'Tier 3 Video'}
VIOLENT = {'murder_homicide', 'knife_crime', 'violent_assault', 'firearms_drugs'}
PAGES = [('feed', 'P100', 'index.html', 'Latest'), ('brief', 'P101', 'briefing.html', 'Briefing'),
         ('live', 'P150', 'live.html', 'Live'),
         ('videos', 'P200', 'videos.html', 'Videos'),
         ('map', 'P300', 'map.html', 'Map'), ('stats', 'P400', 'stats.html', 'Stats'),
         ('cases', 'P500', 'cases.html', 'Cases'),
         ('articles', 'P700', 'articles/index.html', 'Articles'),
         ('twotier', 'P720', 'two-tier/index.html', 'Two-tier')]

THEME_BOOT = r'''<script>(function(){var t="dark";try{var s=localStorage.getItem("steuk_theme_v1");if(s==="light"||s==="dark"||s==="system")t=s;}catch(err){}var q=/[?&]theme=(light|dark|system)/.exec(location.search);if(q)t=q[1];var dark=t==="dark"||(t==="system"&&matchMedia("(prefers-color-scheme: dark)").matches);if(t==="system")dark=matchMedia("(prefers-color-scheme: dark)").matches;var r=document.documentElement;r.setAttribute("data-theme",dark?"dark":"light");r.setAttribute("data-theme-choice",t);r.style.colorScheme=dark?"dark":"light";r.style.background=dark?"#070B12":"#F3EFE2";var m=document.querySelector('meta[name="theme-color"]');if(m)m.setAttribute("content",dark?"#070B12":"#F3EFE2");})();</script>'''
RAIL_BOOT = r'''<script>(function(){var w=window.innerWidth||1024;var s=null;try{s=JSON.parse(localStorage.getItem("steuk_rails_v1")||"null");}catch(e){}var left=s&&typeof s.left==="boolean"?s.left:w>=1600;var right=s&&typeof s.right==="boolean"?s.right:w>=1600;var rel=s&&typeof s.related==="boolean"?s.related:true;var r=document.documentElement;if(!left)r.classList.add("rail-l-off");if(!right)r.classList.add("rail-r-off");if(!rel)r.classList.add("rail-rel-off");if(s&&s.sec){Object.keys(s.sec).forEach(function(k){if(s.sec[k]===false)r.classList.add("sec-off-"+k);});}})();</script>'''

FONTS = '''<link rel="preload" href="{up}media/fonts/silkscreen-bold.woff2" as="font" type="font/woff2" crossorigin>'''


def q(token):
    return f'?v={token}' if token else ''


def asset(depth, name):
    return '../' * depth + name


def page_code(active):
    return {'feed': 'P100', 'brief': 'P101', 'live': 'P150', 'videos': 'P200', 'map': 'P300', 'stats': 'P400', 'cases': 'P500', 'method': 'P600', 'test': 'P000', 'articles': 'P700', 'twotier': 'P720', 'recap': 'P110'}.get(active, 'P101')


NAV_INK = {'feed': 'fk-red', 'brief': 'fk-yellow', 'live': 'fk-green', 'videos': 'fk-yellow', 'map': 'fk-cyan', 'stats': 'fk-magenta', 'cases': 'fk-white', 'articles': 'fk-magenta', 'twotier': 'fk-white'}


def nav(depth, active):
    up = '../' * depth
    bits = []
    for key, code, href, label in PAGES:
        cur = ' aria-current="page"' if key == active else ''
        ink = NAV_INK.get(key, 'fk-white')
        bits.append(f'<a class="{ink}" href="{up}{href}" data-page="{code}"{cur}>{code}<span>{label}</span></a>')
    return ''.join(bits)


def fastext(depth, active):
    up = '../' * depth
    keys = [('k-red', 'feed', 'P100', 'index.html', 'Latest'), ('k-green', 'brief', 'P101', 'briefing.html', 'Briefing'),
            ('k-yellow', 'videos', 'P200', 'videos.html', 'Videos'), ('k-cyan', 'map', 'P300', 'map.html', 'Map'),
            ('k-magenta', 'articles', 'P700', 'articles/index.html', 'Articles'),
            ('k-white', 'twotier', 'P720', 'two-tier/index.html', 'Two-tier')]
    bits = []
    for cls, key, code, href, label in keys:
        cur = ' aria-current="page"' if key == active else ''
        bits.append(f'<a class="{cls}" href="{up}{href}" data-page="{code}"{cur}>{code} {label}</a>')
    return ''.join(bits)


def settings():
    return (
        '<button class="iconb" id="settings-btn" aria-label="Controls" aria-expanded="false" aria-controls="settings">+</button>'
        '<div class="setp" id="settings" hidden role="dialog" aria-label="Controls"><p class="kicker">Controls</p>'
        '<div class="sheet-row"><button class="iconb" id="fm-btn" type="button" aria-pressed="false">FM</button>'
        '<button class="iconb" id="palette-btn" type="button" aria-label="Jump to a page, place or case">P?</button></div>'
        '<p class="kicker">Appearance</p>'
        '<div class="seg" id="theme-seg" role="group" aria-label="Colour theme">'
        '<button type="button" data-theme-choice="dark" aria-pressed="true">Dark</button>'
        '<button type="button" data-theme-choice="light" aria-pressed="false">Paper</button>'
        '<button type="button" data-theme-choice="system" aria-pressed="false">System</button></div>'
        '<p class="kicker">Field</p>'
        '<div class="seg" id="field-seg" role="group" aria-label="Background intensity">'
        '<button type="button" data-field-choice="calm" aria-pressed="false">Calm</button>'
        '<button type="button" data-field-choice="standard" aria-pressed="true">Standard</button>'
        '<button type="button" data-field-choice="madd" aria-pressed="false">Madd</button></div>'
        '<p class="kicker">Feed media</p>'
        '<label class="sw"><span>Photos</span><input type="checkbox" role="switch" id="set-photos" checked></label>'
        '<label class="sw"><span>Video players</span><input type="checkbox" role="switch" id="set-videos" checked></label>'
        '<label class="sw"><span>Muted next clip</span><input type="checkbox" role="switch" id="set-next" checked></label>'
        '<label class="sw"><span>X native player<small>Plays X’s own file in our frame. Off uses the X embed.</small></span><input type="checkbox" role="switch" id="set-xnative" checked></label>'
        '<p class="fine">Calm is a quiet sky. Standard is the night shift. Madd is full thrust. Saved on this deck. If motion is reduced, the sky stays a still frame. P000 is the test card.</p></div>'
    )


def palette():
    return ('<div id="palette" hidden role="dialog" aria-modal="true" aria-label="Command palette">'
            '<form id="palette-form"><label class="kicker" for="palette-q">Jump</label>'
            '<input id="palette-q" type="search" placeholder="P100, a town, a case, a date" autocomplete="off" enterkeyhint="go">'
            '</form><ul id="palette-list" role="listbox"></ul>'
            '<p class="fine">Esc docks. Enter launches. Try P101, P000, or type calm, standard, madd.</p></div>')


def page(title, body, depth=0, active='', mode='', main_cls='', description=None, og=None, extra_head=''):
    up = '../' * depth
    desc = description or 'A dated, sourced archive of reported UK crime and court outcomes, beside the official statistics.'
    code = page_code(active)
    og = og or {}
    og_title = og.get('title') or f'{title} | {SITE}'
    og_desc = og.get('description') or desc
    og_url = og.get('url') or ''
    og_img = og.get('image') or ''
    image_meta = ''
    if og_img:
        image_meta = f'<meta property="og:image" content="{e(og_img)}"><meta name="twitter:image" content="{e(og_img)}">'
        card = 'summary_large_image'
    else:
        card = 'summary'
    url_meta = f'<meta property="og:url" content="{e(og_url)}">' if og_url else ''
    canonical = f'<link rel="canonical" href="{e(og_url)}">' if og_url else ''
    return f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="referrer" content="no-referrer">
<title>{e(title)} | {SITE}</title>
<meta name="description" content="{e(desc)}">{canonical}
<meta name="theme-color" content="#070B12">
<meta name="color-scheme" content="dark light">
{THEME_BOOT}
{RAIL_BOOT}
<link rel="icon" href="{up}favicon.ico" sizes="any">
<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
<link rel="manifest" href="{up}manifest.webmanifest">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Safer Than Ever">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<link rel="alternate" type="application/rss+xml" title="Latest stories" href="{up}feed.xml">
<link rel="alternate" type="application/atom+xml" title="Latest stories" href="{up}feed.atom">
<link rel="alternate" type="application/feed+json" title="Latest stories" href="{up}feed.json">
<link rel="alternate" type="application/rss+xml" title="Videos" href="{up}videos.xml">
<meta property="og:site_name" content="{SITE}">
<meta property="og:type" content="{e(og.get('type') or 'website')}">
<meta property="og:title" content="{e(og_title)}">
<meta property="og:description" content="{e(og_desc)}">
{url_meta}{image_meta}
<meta name="twitter:card" content="{card}">
<meta name="twitter:title" content="{e(og_title)}">
<meta name="twitter:description" content="{e(og_desc)}">
{FONTS.format(up=up)}
<link rel="stylesheet" href="{up}styles.css{q(CSS_V)}">
<script type="speculationrules">{{"prefetch":[{{"source":"document","where":{{"href_matches":"*/stories/*"}},"eagerness":"moderate"}}]}}</script>
{extra_head}</head>
<body class="tune" data-root="{up}" data-mode="{e(mode)}" data-v="{e(DATA_V)}" data-page="{code}" data-country="GB">
<canvas id="void" aria-hidden="true"></canvas>
<canvas id="signal" aria-hidden="true"></canvas>
<div id="scrim" aria-hidden="true"></div>
<aside id="signal-hud" hidden>
<p class="kicker">SIGNAL WORLD</p>
<p class="sw-lock" id="sw-lock">UK ARCHIVE</p>
<p class="sw-meta" id="sw-meta">Town-level saucer cam. No street pins.</p>
<p class="sw-arrive" id="sw-arrive" hidden></p>
<p class="fine">Pulse field: archive volume, not crime rate. Last 24 hours of records in this archive.</p>
<p class="fine">Scotland is heavily represented because many rows come from the Judiciary of Scotland sentencing feed. That is coverage, not a crime rate.</p>
<button type="button" class="sw-legbtn" id="sw-legend" aria-expanded="false">Decorative vs data</button>
<div class="sw-legend" id="sw-legend-box" hidden>
<p><b>DATA</b> voxel height and pulse = last-24h archive volume by region. Scan beam and HUD = the record in view. Arrival strikes = records since your last visit. Constellation stars = real records in a linked case thread.</p>
<p><b>DECORATIVE</b> starfield, sun angle, saucer silhouette, voxel colour by region, constellation star positions. Not a danger score.</p>
<p><a href="{up}cases.html">P500 Case Constellations</a> · sky filling: only linked threads light the sky.</p>
</div>
</aside>
<svg class="defs" width="0" height="0" aria-hidden="true"><filter id="spray"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.4"/></filter></svg>
<div id="flash" class="flash" aria-hidden="true"></div>
<div id="mission" class="mission" hidden><p class="kicker">CHANNEL</p><p class="mission-title" id="mission-title"></p></div>
<a class="skip" href="#main">Skip to content</a>
<div class="chrome-top">
<div class="colourbar" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
<header class="mast" id="mast"><div class="strip">
<a class="brand" href="{up}index.html" data-page="P100" title="Safer Than Ever"><b>SAFER</b></a>
<nav class="fastrow" aria-label="Pages">{nav(depth, active)}</nav>
<span class="sdot" id="since" title=""></span>
<span class="follow-dot" id="follow-dot" hidden>NEW</span>
<p class="clock" id="clock" aria-hidden="true"></p>
{settings()}
</div></header>
<div class="ticker" id="ticker" aria-label="Latest headlines">{ticker_html(depth)}</div>
</div>
<div id="case-banner" class="banner" hidden></div>
<main id="main" class="{e(main_cls)}">{body}</main>
<footer class="colophon"><p>Every story links to a public source. Summaries restate the publisher. Nothing here is a crime statistic. <a href="{up}briefing.html">P101 Briefing</a> · <a href="{up}methodology.html">Method</a> · <a href="{up}months/index.html">Editions</a> · <a href="{up}recap.html">Today</a> · <a href="{up}quiz.html">Quiz</a> · <a href="{up}embed.html">Embed</a> · <a href="{up}feed.xml">RSS</a></p>
<p class="a2hs" id="a2hs" hidden>iPhone: Share, then bolt this deck to your Home Screen. It refills from the network and will not pretend an old edition is live.</p>
</footer>
<nav class="fastext" aria-label="Fast text">{fastext(depth, active)}</nav>
<button type="button" class="showtab showtab-l" data-rail="left" aria-label="Near panel"><span class="tabmark" aria-hidden="true"></span></button>
<button type="button" class="showtab showtab-r" data-rail="right" aria-label="Side panel"><span class="tabmark" aria-hidden="true"></span></button>
<div id="keys" hidden role="dialog" aria-label="Keyboard shortcuts"><p class="kicker">KEYS</p><ul><li><b>M</b><span>Mute</span></li><li><b>J / →</b><span>Next clip</span></li><li><b>K / ←</b><span>Previous clip</span></li><li><b>Space</b><span>Play or pause</span></li><li><b>[ ]</b><span>Side panels</span></li><li><b>T</b><span>Theatre</span></li><li><b>Esc</b><span>Close</span></li><li><b>?</b><span>This card</span></li></ul></div>
{palette()}
{'' if mode == 'watch' else f'<script src="{up}data/catalogue.js{q(DATA_V)}" defer></script>'}
{('<script>window.STEUK_LAZY_CAT=1</script>' if mode == 'watch' else '')}
<script src="{up}data/threads.js{q(DATA_V)}" defer></script>
<script src="{up}data/uk-grid.js{q(DATA_V)}" defer></script>
<script src="{up}data/x-play.js{q(DATA_V)}" defer></script>
<script src="{up}constellations.js{q(JS_V)}" defer></script>
<script src="{up}app.js{q(JS_V)}" defer></script>
</body></html>'''


def fmt_dur(seconds):
    try:
        seconds = int(seconds)
    except (TypeError, ValueError):
        return ''
    if seconds <= 0:
        return ''
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    if h:
        return f'{h}:{m:02d}:{s:02d}'
    return f'{m}:{s:02d}'


def facade(video, incident, depth=0, eager=False):
    if not video or video.get('unavailable') or not video.get('embeddable'):
        url = (video or {}).get('url') or ''
        if not url:
            return ''
        return f'<a class="vidout" href="{e(url)}" rel="noopener" target="_blank">Watch at source</a>'
    provider = video.get('provider') or providers.detect(video) or 'iframe'
    meta = providers.PROVIDERS.get(provider, providers.PROVIDERS['iframe'])
    up = '../' * depth
    title = video.get('title') or incident.get('title') or 'Video'
    when = incident.get('posted_at') or incident.get('date') or ''
    place = incident.get('location') or incident.get('region') or ''
    handle = providers.x_handle(video)
    bug = ('@' + handle) if handle else ((incident.get('sources') or [{}])[0].get('publisher') or provider)
    poster = video.get('poster') or ''
    w = int(video.get('poster_w') or 640)
    h = int(video.get('poster_h') or 360)
    dur = fmt_dur(video.get('duration_s'))
    load = 'eager' if eager else 'lazy'
    pri = ' fetchpriority="high"' if eager else ''
    if poster:
        img = f'<img class="poster" src="{up}{e(poster)}" width="640" height="360" alt="" decoding="{"sync" if eager else "async"}" loading="{load}"{pri}>'
    else:
        img = '<span class="nopic">NO SIGNAL</span>'
    overlay = (f'<span class="cctv" aria-hidden="true"><span class="ts" data-when="{e(when)}"></span>'
               f'<span class="bug">{e(place)}</span><span class="bug2">{e(bug)}</span></span>')
    pov = (f'<div class="pov"><a class="srcbadge" href="{e(video.get("url") or "")}" rel="noopener" target="_blank">{e(meta["label"])}</a>'
           f'<p class="pov-title">{e(title)}</p></div>')
    mute = '<button type="button" class="mutebtn" aria-pressed="true" aria-label="Muted">Muted</button>'
    rec = '<span class="rec" hidden>REC</span>'
    dur_html = f'<span class="vdur">{e(dur)}</span>' if dur else ''
    src = providers.embed_src(video, autoplay=False)
    shape = ' wide'
    xid_for_shape = providers.x_status_id(video) if provider == 'x' else ''
    shape_url = (XMAP.get(xid_for_shape) or '') + ' ' + (video.get('embed_url') or '') + ' ' + (video.get('url') or '')
    dims = re.search(r'/(\d+)x(\d+)/', shape_url)
    if dims:
        rw, rh = int(dims.group(1)), int(dims.group(2))
        ratio = rw / rh if rh else 1
        if 0.9 <= ratio <= 1.12:
            shape = ' square'
        elif rh > rw * 1.15:
            shape = ' tall'
        elif 1.2 <= ratio <= 1.45:
            shape = ' box'
    extra = ''
    if provider == 'youtube':
        yid = providers.yt_id(video)
        if yid:
            extra += f' data-yt="{e(yid)}"'
    if provider == 'x':
        xid = providers.x_status_id(video)
        if xid:
            extra += f' data-xid="{e(xid)}"'
            xsrc = XMAP.get(xid) or ''
            if xsrc:
                extra += f' data-xsrc="{e(xsrc)}"'
    file_url = providers.file_src(video) if provider == 'file' else ''
    if provider == 'file' and file_url:
        poster_attr = f' poster="{up}{e(poster)}"' if poster else ''
        return (f'<div class="vslot is-file wide" data-provider="file" data-autoplay="muted" data-title="{e(title)}">'
                f'<video class="xnative" controls playsinline webkit-playsinline preload="metadata"{poster_attr} width="{w}" height="{h}">'
                f'<source src="{e(file_url)}" type="video/mp4"></video>{overlay}{mute}{pov}{rec}</div>')
    return (f'<div class="vslot{shape}" data-provider="{e(provider)}" data-autoplay="{e(meta["autoplay"])}" '
            f'data-src="{e(src or video.get("url") or "")}" data-page="{e(video.get("url") or "")}" data-title="{e(title)}"{extra}>'
            f'<button type="button" class="facade" aria-label="Play video: {e(title)}">{img}'
            f'<span class="play" aria-hidden="true">▶</span>{dur_html}{overlay}</button>{mute}{pov}{rec}</div>')


PLAT = {'x': 'X', 'youtube': 'YouTube', 'reddit': 'Reddit', 'tiktok': 'TikTok', 'police': 'Police',
        'vimeo': 'Vimeo', 'dailymotion': 'Dailymotion', 'streamable': 'Streamable',
        'instagram': 'Instagram', 'facebook': 'Facebook', 'iframe': 'Player'}


def platform_code(incident):
    for video in incident.get('videos') or []:
        if video.get('unavailable'):
            continue
        provider = video.get('provider') or providers.detect(video)
        if provider in ('file', 'mynewsdesk'):
            return 'police'
        if provider:
            return provider
    return ''


def card(i, depth=0, live=False, snap=False):
    up = '../' * depth
    href = f'{up}stories/{e(i["id"])}.html'
    tier = 'Tier 3 social video' if i.get('videos_only') else TIER.get(i.get('verification_tier'), '')
    tier_cls = ' t1' if i.get('verification_tier') == 'tier1_official' and not i.get('videos_only') else (' t3' if i.get('videos_only') or i.get('verification_tier') == 'tier3_video_evidence' else '')
    violent = ' violent' if i.get('category') in VIOLENT else ''
    stage = i.get('stage_tag') or 'Fresh'
    posted = i.get('posted_at') or ''
    when = posted or i.get('date') or ''
    loc = i.get('location') or i.get('region') or ''
    code = platform_code(i) if live else ''
    badge = f'<span class="plat plat-{e(code)}">{e(PLAT.get(code, code or "Video"))}</span>' if live and code else ''
    emb = next((v for v in i.get('videos') or [] if v.get('embeddable') and not v.get('unavailable')), None)
    media = facade(emb, i, depth, eager=bool(snap)) if emb else ''
    if not emb and i.get('videos'):
        u = i['videos'][0].get('url') or ''
        if u:
            media += f'<a class="vidout" href="{e(u)}" rel="noopener" target="_blank">Watch at source</a>'
    photo = ''
    if i.get('image_url') and not emb:
        photo = f'<img class="shot" src="{e(i["image_url"])}" alt="{e(i.get("image_alt") or "")}" loading="lazy" decoding="async" referrerpolicy="no-referrer" width="640" height="360">'
    n = len(i.get('sources') or [])
    src = (i.get('sources') or [{}])[0]
    bugrow = (f'<p class="bugrow"><span class="stag st-{e(stage)}">{e(stage)}</span>{badge}<span class="tier{tier_cls}">{e(tier)}</span>'
              f'<span class="where">{e(loc)}</span><time datetime="{e(when)}"{" data-posted=\"" + e(posted) + "\"" if posted else ""}>{e(when)}</time></p>')
    actions = (f'<div class="actions"><a class="open" href="{href}">Open{(" · " + str(n) + " sources") if n > 1 else ""}</a>'
               f'<button type="button" data-save="{e(i["id"])}" aria-pressed="false">Save</button>'
               f'<button type="button" data-share="{e(i["id"])}" data-title="{e(i.get("title"))}">Share</button>'
               f'<button type="button" data-card="{e(i["id"])}">Card</button></div>')
    source = f'<p class="fine">Source: <a href="{e(src.get("url") or href)}" rel="noopener" target="_blank">{e(src.get("publisher") or "source")}</a></p>'
    if snap and emb:
        return f'''<article class="story snap{violent}" data-id="{e(i["id"])}" data-region="{e(i.get("region") or "")}">
<div class="snap-frame">{bugrow}{media}
<div class="snap-cap"><h3 class="hed"><a href="{href}">{e(i.get("title"))}</a></h3>{source}</div></div>
<div class="snap-rest"><button type="button" class="moreb" aria-expanded="false">Details</button>
<div class="snap-more" hidden><p class="stand">{e(i.get("summary") or "")}</p>{actions}
<p class="casechip" data-case-for="{e(i["id"])}" hidden></p></div></div></article>'''
    return f'''<article class="story rundown{violent}" data-id="{e(i["id"])}" data-region="{e(i.get("region") or "")}">
{bugrow}
<h3 class="hed"><a href="{href}">{e(i.get("title"))}</a></h3>
<p class="stand">{e(i.get("summary") or "")}</p>
{media}{photo}
<p class="casechip" data-case-for="{e(i["id"])}" hidden></p>
{actions}{source}
</article>'''


def led_svg():
    grid = json.loads((ROOT / 'data' / 'uk-grid.json').read_text())
    cols, rows, blob = grid['cols'], grid['rows'], grid['cells']
    codes = {v: k for k, v in grid['codes'].items()}
    pitch = 8
    groups = {name: [] for name in codes.values()}
    for r in range(rows):
        for c in range(cols):
            ch = blob[r * cols + c]
            if ch == '.' or ch not in codes:
                continue
            groups[codes[ch]].append((c * pitch + 1, r * pitch + 1))
    parts = [f'<svg class="ledmap" viewBox="0 0 {cols * pitch} {rows * pitch}" role="group" aria-label="United Kingdom, LED regions">']
    parts.append(f'<rect class="sea" x="0" y="0" width="{cols * pitch}" height="{rows * pitch}"></rect>')
    for name, cells in groups.items():
        if not cells:
            continue
        rects = ''.join(f'<rect class="led" x="{x}" y="{y}" width="{pitch - 2}" height="{pitch - 2}"></rect>' for x, y in cells)
        parts.append(f'<g class="region" data-region="{e(name)}" role="button" tabindex="0" aria-label="{e(name)}">{rects}</g>')
    parts.append('</svg>')
    return ''.join(parts)


def video_head(keys=None):
    """Preconnect the players this page will actually start. Speculation lives on every page."""
    pre, extra, _prefetch = providers.preconnect_hosts(list(keys or []))
    bits = []
    for host in pre:
        bits.append(f'<link rel="preconnect" href="{host}" crossorigin>')
    seen = set()
    for host in list(extra) + ['https://video.twimg.com', 'https://cdn.syndication.twimg.com', 'https://www.youtube-nocookie.com']:
        if host in seen:
            continue
        seen.add(host)
        bits.append(f'<link rel="dns-prefetch" href="{host}">')
    return ''.join(bits)


def tile(i, depth=0, eager=False):
    up = '../' * depth
    href = f'{up}stories/{e(i["id"])}.html'
    emb = next((v for v in i.get('videos') or [] if v.get('embeddable') and not v.get('unavailable')), None)
    poster = (emb or {}).get('poster') or ''
    provider = (emb or {}).get('provider') or platform_code(i)
    if poster:
        load = 'eager' if eager else 'lazy'
        pri = ' fetchpriority="high"' if eager else ''
        img = f'<img src="{up}{e(poster)}" width="320" height="180" alt="" decoding="async" loading="{load}"{pri}>'
    else:
        img = '<span class="nopic">NO SIGNAL</span>'
    loc = i.get('location') or i.get('region') or ''
    return (f'<a class="tile" href="{href}" data-id="{e(i["id"])}" data-provider="{e(provider)}" '
            f'data-date="{e(i.get("posted_at") or i.get("date") or "")}">'
            f'<span class="tile-still">{img}<i class="pip" hidden></i></span>'
            f'<span class="tile-t">{e(i.get("title") or "")}</span>'
            f'<span class="tile-m">{e(loc)} · {e((i.get("date") or "")[5:])}</span></a>')
