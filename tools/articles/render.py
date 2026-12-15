#!/usr/bin/env python3
"""Render /articles/ and /two-tier/ from articles/*.md and two_tier/*.json.

Stdlib only. Embeds use chrome.facade (no download, no iframe until a tap).
Does not write data/incidents.json.
"""
import html, json, struct, sys, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import chrome
from tools.articles.check_articles import (
    CITE_RE, ARTICLES, PAIRS, iter_articles, iter_pairs, load_records,
)

e = lambda s: html.escape(str(s if s is not None else ''), quote=True)
MONTHS = 'January February March April May June July August September October November December'.split()
ORIGIN = chrome.ORIGIN

# 5x7 glyphs, MSB is the left pixel. Decorative teletext cards only.
_G = {
    'A': '01110,10001,10001,11111,10001,10001,10001',
    'B': '11110,10001,10001,11110,10001,10001,11110',
    'C': '01110,10001,10000,10000,10000,10001,01110',
    'D': '11110,10001,10001,10001,10001,10001,11110',
    'E': '11111,10000,10000,11110,10000,10000,11111',
    'F': '11111,10000,10000,11110,10000,10000,10000',
    'G': '01110,10001,10000,10111,10001,10001,01110',
    'H': '10001,10001,10001,11111,10001,10001,10001',
    'I': '01110,00100,00100,00100,00100,00100,01110',
    'J': '00111,00010,00010,00010,10010,10010,01100',
    'K': '10001,10010,10100,11000,10100,10010,10001',
    'L': '10000,10000,10000,10000,10000,10000,11111',
    'M': '10001,11011,10101,10001,10001,10001,10001',
    'N': '10001,11001,10101,10011,10001,10001,10001',
    'O': '01110,10001,10001,10001,10001,10001,01110',
    'P': '11110,10001,10001,11110,10000,10000,10000',
    'Q': '01110,10001,10001,10001,10101,10010,01101',
    'R': '11110,10001,10001,11110,10100,10010,10001',
    'S': '01111,10000,10000,01110,00001,00001,11110',
    'T': '11111,00100,00100,00100,00100,00100,00100',
    'U': '10001,10001,10001,10001,10001,10001,01110',
    'V': '10001,10001,10001,10001,10001,01010,00100',
    'W': '10001,10001,10001,10101,10101,11011,10001',
    'X': '10001,10001,01010,00100,01010,10001,10001',
    'Y': '10001,10001,01010,00100,00100,00100,00100',
    'Z': '11111,00001,00010,00100,01000,10000,11111',
    '0': '01110,10001,10011,10101,11001,10001,01110',
    '1': '00100,01100,00100,00100,00100,00100,01110',
    '2': '01110,10001,00001,00110,01000,10000,11111',
    '3': '11110,00001,00001,01110,00001,00001,11110',
    '4': '00010,00110,01010,10010,11111,00010,00010',
    '5': '11111,10000,11110,00001,00001,10001,01110',
    '6': '00110,01000,10000,11110,10001,10001,01110',
    '7': '11111,00001,00010,00100,01000,01000,01000',
    '8': '01110,10001,10001,01110,10001,10001,01110',
    '9': '01110,10001,10001,01111,00001,00010,01100',
    '.': '00000,00000,00000,00000,00000,01100,01100',
    "'": '00100,00100,01000,00000,00000,00000,00000',
    '-': '00000,00000,00000,01110,00000,00000,00000',
    ' ': '00000,00000,00000,00000,00000,00000,00000',
}
FONT = {ch: [int(row, 2) for row in rows.split(',')] for ch, rows in _G.items()}
BG = (7, 11, 18)
YELLOW = (255, 225, 74)
CYAN = (92, 255, 240)
RED = (255, 45, 45)
GREEN = (57, 255, 106)
WHITE = (244, 247, 251)
MAGENTA = (255, 77, 255)


def pretty_date(iso):
    try:
        y, m, d = iso.split('-')
        return f'{int(d)} {MONTHS[int(m) - 1]} {y}'
    except (ValueError, IndexError):
        return iso or ''


def inline(text, depth):
    """Escape prose and turn citation markers into links. Markers stay out of the spoken clone via .cite."""
    safe = e(text)

    def repl(match):
        raw = match.group(1)
        if raw.lower().startswith('r:'):
            rid = raw[2:]
            href = '../' * depth + f'stories/{rid}.html'
            return f'<sup class="cite"><a href="{e(href)}">record</a></sup>'
        links = []
        for part in raw.split(','):
            cid = part.strip()
            links.append(f'<a href="#cite-{e(cid)}">{e(cid)}</a>')
        return f'<sup class="cite">{" ".join(links)}</sup>'

    return CITE_RE.sub(repl, safe)


def paragraphs(text, depth):
    bits = []
    for para in (text or '').split('\n\n'):
        para = para.strip()
        if not para:
            continue
        if para.upper().startswith('THE VERDICT'):
            continue
        bits.append(f'<p>{inline(para, depth)}</p>')
    return ''.join(bits)


def decorative_svg(seed):
    """Original abstract teletext blocks. Not a depiction of a person or an incident."""
    n = sum(ord(ch) for ch in seed) or 1
    blocks = []
    for i in range(18):
        x = (n * (i + 3) * 17) % 280
        y = (n * (i + 5) * 13) % 120
        w = 18 + (n * (i + 1)) % 36
        h = 10 + (n * (i + 2)) % 22
        cls = ('b-r', 'b-y', 'b-c', 'b-g')[i % 4]
        blocks.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}"></rect>')
    return (
        f'<svg class="hero-art" viewBox="0 0 320 180" role="img" aria-hidden="true">'
        f'<rect width="320" height="180" class="hero-bg"></rect>{"".join(blocks)}</svg>'
    )


def chart_svg(chart):
    series = chart.get('series') or []
    if not series or not series[0].get('points'):
        return ''
    w, h = 640, 280
    pad_l, pad_b, pad_t, pad_r = 16, 36, 16, 12
    values = [p['value'] for s in series for p in s['points']]
    span = max(values) - min(values) or 1
    vmin = min(values) - span * 0.6
    vmax = max(values) + span * 0.35
    cw, ch = w - pad_l - pad_r, h - pad_b - pad_t
    cls = ('s0', 's1', 's2')
    out = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{e(chart.get("title") or "Chart")}">']
    for k in range(4):
        y = pad_t + ch - ch * k / 3
        out.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{y:.1f}" y2="{y:.1f}" class="grid"></line>')
    for si, s in enumerate(series):
        m = len(s['points'])
        pts = []
        for j, p in enumerate(s['points']):
            x = pad_l + cw * (j / max(m - 1, 1))
            y = pad_t + ch - ch * ((p['value'] - vmin) / (vmax - vmin))
            pts.append((x, y, p))
        poly = ' '.join(f'{x:.1f},{y:.1f}' for x, y, _ in pts)
        out.append(f'<polyline class="{cls[si % 3]}" fill="none" stroke-width="3" points="{poly}"></polyline>')
        for x, y, p in pts:
            out.append(f'<circle class="{cls[si % 3]}" cx="{x:.1f}" cy="{y:.1f}" r="4"><title>{e(p["label"])}: {p["value"]:,}</title></circle>')
    labels = series[0]['points']
    out.append(f'<text x="{pad_l}" y="{h - 10}" class="ax">{e(labels[0]["label"])}</text>'
               f'<text x="{w - pad_r}" y="{h - 10}" class="ax" text-anchor="end">{e(labels[-1]["label"])}</text>')
    out.append('</svg>')
    legend = ' '.join(f'<span class="swatch {cls[i % 3]}"></span> {e(s.get("name") or "")}' for i, s in enumerate(series))
    caption = chart.get('caption') or ''
    rows = []
    # One row per label, columns per series. Assumes aligned labels.
    by_label = []
    seen = []
    for s in series:
        for p in s['points']:
            if p['label'] not in seen:
                seen.append(p['label'])
    for label in seen:
        cells = []
        for s in series:
            val = next((p['value'] for p in s['points'] if p['label'] == label), None)
            cells.append(f'<td>{e(f"{val:,}" if isinstance(val, int) else val)}</td>' if val is not None else '<td></td>')
        by_label.append(f'<tr><th scope="row">{e(label)}</th>{"".join(cells)}</tr>')
    head = ''.join(f'<th scope="col">{e(s.get("name") or "")}</th>' for s in series)
    table = f'<table class="numtab"><thead><tr><th scope="col">When</th>{head}</tr></thead><tbody>{"".join(by_label)}</tbody></table>'
    return (f'<figure class="chartfig">{"".join(out)}<p class="legend">{legend}</p>{table}'
            f'<figcaption class="fine">{inline(caption, 1)}</figcaption></figure>')


def rect(buf, w, h, x, y, rw, rh, color):
    x0, y0 = max(0, int(x)), max(0, int(y))
    x1, y1 = min(w, int(x + rw)), min(h, int(y + rh))
    if x1 <= x0 or y1 <= y0:
        return
    paint = bytes(color) * (x1 - x0)
    span = (x1 - x0) * 3
    for yy in range(y0, y1):
        i = (yy * w + x0) * 3
        buf[i:i + span] = paint


def blit_text(buf, w, h, x, y, text, color, scale=4):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[' '])
        if ch != ' ':
            for ry, bits in enumerate(glyph):
                for rx in range(5):
                    if bits & (1 << (4 - rx)):
                        rect(buf, w, h, cx + rx * scale, y + ry * scale, scale, scale, color)
        cx += 6 * scale
        if cx > w - 40:
            break
    return cx


def wrap(text, limit=28):
    words, lines, cur = text.upper().split(), [], ''
    for word in words:
        trial = word if not cur else cur + ' ' + word
        if len(trial) > limit and cur:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines[:6]


def write_png(path, buf, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(buf[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b'')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def og_card(path, kicker, title):
    w, h = 1200, 630
    buf = bytearray(bytes(BG) * w * h)
    rect(buf, w, h, 0, 0, w, 16, RED)
    rect(buf, w, h, 0, 16, w, 16, GREEN)
    rect(buf, w, h, 0, 32, w, 16, YELLOW)
    rect(buf, w, h, 0, 48, w, 16, CYAN)
    rect(buf, w, h, 36, 96, w - 72, h - 140, (16, 25, 42))
    # Abstract blocks. No figure, no scene.
    n = sum(ord(ch) for ch in title) or 1
    for i in range(8):
        color = (RED, YELLOW, CYAN, GREEN, MAGENTA)[i % 5]
        rect(buf, w, h, 860 + (i * 17) % 80, 140 + (n * i) % 280, 36 + (i * 13) % 50, 18 + (i * 7) % 28, color)
    blit_text(buf, w, h, 64, 120, kicker, CYAN, 4)
    if title == 'SEARCHING':
        blit_text(buf, w, h, 64, 220, 'SEARCHING', YELLOW, 6)
        blit_text(buf, w, h, 64, 560, 'SAFER THAN EVER UK', CYAN, 3)
        write_png(path, buf, w, h)
        return
    blit_text(buf, w, h, 64, 170, 'AI-WRITTEN', YELLOW, 4)
    y = 250
    for line in wrap(title, 26):
        blit_text(buf, w, h, 64, y, line, WHITE, 5)
        y += 48
    blit_text(buf, w, h, 64, 560, 'SAFER THAN EVER UK', CYAN, 3)
    write_png(path, buf, w, h)


def video_html(record, depth):
    if not record:
        return ''
    video = next((v for v in record.get('videos') or [] if v.get('embeddable') and not v.get('unavailable')), None)
    if not video:
        return '<p class="fine">No embeddable film on that archive record.</p>'
    return (
        '<figure class="embed">'
        + chrome.facade(video, record, depth)
        + '<figcaption class="fine">Archive embed. Press play and it loads from the original host. This site does not download or re-host the file.</figcaption></figure>'
    )


def timeline_html(ids, records, depth):
    if not ids:
        return ''
    items = []
    up = '../' * depth
    for rid in ids:
        row = records.get(rid)
        if not row:
            continue
        items.append(
            f'<li><time datetime="{e(row.get("date") or "")}">{e(pretty_date(row.get("date") or ""))}</time> '
            f'<a href="{up}stories/{e(rid)}.html">{e(row.get("title") or rid)}</a> '
            f'<span class="fine">{e(row.get("stage") or "")}</span></li>'
        )
    if not items:
        return ''
    return f'<section class="strip"><h2>On the archive tape</h2><ol class="timeline">{"".join(items)}</ol></section>'


def pair_card(pair, depth, link_self=True, heading='h2'):
    up = '../' * depth
    pid = pair['id']
    href = f'{up}two-tier/{e(pid)}.html'
    title = pair.get('title') or pid
    head = f'<a href="{href}">{e(title)}</a>' if link_self else e(title)
    same = pair.get('same_offence')
    warn = '' if same else '<p class="warn">Not the same offence. Read the differences before you compare the tariffs.</p>'
    appeal = pair.get('appeal') or ''
    appeal_line = f'<p class="fine">Appeal: {e(appeal.replace("_", " "))}. {e(pair.get("appeal_note") or "")}</p>'
    sides = []
    for side in pair.get('sides') or []:
        custody = 'Immediate custody' if side.get('immediate') else 'Not immediate custody'
        sides.append(
            f'<div class="side"><h3>{e(side.get("name") or "")}</h3>'
            f'<p><b>Offence.</b> {e(side.get("offence") or "")}</p>'
            f'<p><b>Plea.</b> {e(side.get("plea") or "")}</p>'
            f'<p><b>Sentence.</b> {e(side.get("sentence") or "")}</p>'
            f'<p><b>Custody.</b> {custody}</p>'
            f'<p><b>Time likely served.</b> {e(side.get("time_likely_served") or "")}</p>'
            f'<p><b>Guideline range.</b> {e(side.get("guideline_range") or "")}</p></div>'
        )
    diffs = ''.join(f'<li>{e(item)}</li>' for item in pair.get('differences') or [])
    shared = ''.join(f'<p>{e(item)}</p>' for item in pair.get('shared_facts') or [])
    cites = []
    for cite in pair.get('citations') or []:
        cid = cite.get('id') or ''
        anchor = f'{pid}-{cid}'
        cites.append(f'<li id="cite-{e(anchor)}"><a href="{e(cite.get("url") or "")}" rel="noopener">{e(cite.get("publisher") or cite.get("title") or "source")}</a> — {e(cite.get("title") or "")}</li>')
    article = pair.get('article')
    art = f'<a class="open" href="{up}articles/{e(article)}.html">Full article</a>' if article else ''
    share = f'<a class="open" href="{href}">Pair page</a>' if link_self else ''
    return (
        f'<article class="pair" id="pair-{e(pid)}" data-offence="{e(pair.get("offence_type") or "")}" '
        f'data-date="{e(pair.get("date") or "")}" data-gap-rank="{int(pair.get("gap_rank") or 0)}">'
        f'<p class="kicker">TWO-TIER WATCH</p><{heading}>{head}</{heading}>'
        f'<p class="fine">{e(pair.get("date_display") or pretty_date(pair.get("date") or ""))} · {e(pair.get("court") or "")} · {e(pair.get("offence_type") or "")}</p>'
        f'{warn}{appeal_line}{shared}<div class="pair-grid">{"".join(sides)}</div>'
        f'<h3>Legally relevant differences</h3><ul class="diffs">{diffs}</ul>'
        f'<p class="actions">{art}{share}</p>'
        f'<ol class="cites">{"".join(cites)}</ol></article>'
    )


def render_blocks(article, records, pairs_by_id, depth):
    bits = []
    for block in article.get('_blocks') or []:
        kind, text, arg = block['type'], block.get('text') or '', block.get('arg') or ''
        if kind == 'h':
            bits.append(f'<h2>{inline(text.lstrip("#").strip(), depth)}</h2>')
        elif kind == 'p':
            bits.append(f'<p>{inline(text, depth)}</p>')
        elif kind == 'quote':
            cite = next((c for c in article.get('citations') or [] if c.get('id') == arg), {})
            bits.append(
                f'<blockquote class="pull"><p>{e(text)}</p>'
                f'<footer>{e(cite.get("publisher") or "Source")} <sup class="cite"><a href="#cite-{e(arg)}">{e(arg)}</a></sup></footer></blockquote>'
            )
        elif kind == 'chart':
            bits.append(chart_svg(article.get('chart') or {}))
        elif kind == 'timeline':
            bits.append(timeline_html(article.get('related') or [], records, depth))
        elif kind == 'video':
            bits.append(video_html(records.get(arg), depth))
        elif kind == 'two-tier':
            pair = pairs_by_id.get(arg)
            bits.append(pair_card(pair, depth) if pair else '')
        elif kind == 'verdict':
            bits.append('')  # rendered after the facts wrapper
    return ''.join(bits)


def verdict_html(article, depth):
    block = next((b for b in article.get('_blocks') or [] if b['type'] == 'verdict'), None)
    if not block:
        return ''
    body = paragraphs(block.get('text') or '', depth)
    return (
        '<aside class="verdict" id="verdict">'
        '<p class="opinion-tag">THE VERDICT (Opinion)</p>'
        f'{body}</aside>'
    )


def cites_html(citations):
    items = []
    for cite in citations or []:
        cid = cite.get('id') or ''
        items.append(
            f'<li id="cite-{e(cid)}"><span class="cite-id">{e(cid)}</span> '
            f'<a href="{e(cite.get("url") or "")}" rel="noopener">{e(cite.get("title") or cite.get("url") or "")}</a>'
            f' <span class="fine">{e(cite.get("publisher") or "")}</span></li>'
        )
    return f'<section class="sources"><h2>Citations</h2><ol class="cites">{"".join(items)}</ol></section>'


def article_page(article, slug, records, pairs_by_id):
    title = article.get('title') or slug
    stand = inline(article.get('standfirst') or '', 1)
    hero = ''
    if article.get('hero') == 'decorative':
        hero = (
            '<figure class="hero">' + decorative_svg(slug)
            + '<figcaption class="fine">Decorative teletext pattern. Not a photograph of a person, place or incident.</figcaption></figure>'
        )
    tone = ('Humour here aims at institutions, policy and convicted conduct. Not at victims.'
            if article.get('humour_allowed') else 'Tone on this piece is straight.')
    facts = f'<p class="stand">{stand}</p>{hero}' + render_blocks(article, records, pairs_by_id, 1)
    body = (
        f'<article class="piece"><p class="ai-flag">AI-written</p>'
        f'<p class="kicker">P700 · {e(pretty_date(article.get("date") or ""))}</p>'
        f'<h1>{e(title)}</h1>'
        f'<p class="actions"><button type="button" class="listen" id="listen" aria-pressed="false">Listen</button></p>'
        f'<p class="fine">{e(tone)}</p>'
        f'<div id="speak"><div id="speak-facts">{facts}</div>{verdict_html(article, 1)}</div>'
        f'{cites_html(article.get("citations"))}</article>'
    )
    desc = CITE_RE.sub('', article.get('standfirst') or '')
    desc = ' '.join(desc.split())[:180]
    og_img = f'{ORIGIN}/articles/og/{slug}.png'
    og = {'title': title, 'description': desc, 'url': f'{ORIGIN}/articles/{slug}.html',
          'image': og_img, 'type': 'article'}
    extra = '<link rel="stylesheet" href="desk.css"><script src="listen.js" defer></script>'
    return chrome.page(title, body, 1, 'articles', description=desc, og=og, extra_head=extra)


def hold_screen(code):
    """A blank channel. No headlines, no promises."""
    return (
        f'<section class="hold" aria-label="{e(code)}">'
        f'<p class="hold-code">{e(code)}</p>'
        f'<p class="hold-line">SEARCHING<span class="blink" aria-hidden="true">_</span></p>'
        f'<p class="hold-count" aria-hidden="true">{e(code)} 000</p>'
        f'</section>'
    )


def articles_index(articles):
    if not articles:
        og = {'title': 'P700', 'description': 'P700',
              'url': f'{ORIGIN}/articles/index.html', 'image': f'{ORIGIN}/articles/og/index.png', 'type': 'website'}
        return chrome.page('P700', hold_screen('P700'), 1, 'articles', description='P700', og=og)
    cards = []
    for slug, article in articles:
        cards.append(
            f'<a class="tile" href="{e(slug)}.html"><span class="tile-still"><span class="nopic">AI</span></span>'
            f'<span class="tile-t">{e(article.get("title") or slug)}</span>'
            f'<span class="tile-m">{e(pretty_date(article.get("date") or ""))} · AI-written</span></a>'
        )
    empty = '<p class="fine">No article has cleared the desk. Zero is a valid day. The gate does not invent one.</p>' if not cards else ''
    body = (
        '<p class="kicker">P700</p><h1>Articles</h1>'
        '<p class="stand">AI-written pieces. Every fact has a citation. The verdict at the foot of each piece is opinion, and it is labelled.</p>'
        f'<p class="fine"><a href="../two-tier/index.html">P720 Two-tier Watch</a> is the side-by-side index.</p>'
        f'{empty}<div class="rail">{"".join(cards)}</div>'
    )
    og = {'title': 'Articles', 'description': 'AI-written, cited pieces from Safer Than Ever UK.',
          'url': f'{ORIGIN}/articles/index.html', 'image': f'{ORIGIN}/articles/og/index.png', 'type': 'website'}
    extra = '<link rel="stylesheet" href="desk.css">'
    return chrome.page('Articles', body, 1, 'articles', description=og['description'], og=og, extra_head=extra)


def pairs_index(pairs):
    if not pairs:
        og = {'title': 'P720', 'description': 'P720',
              'url': f'{ORIGIN}/two-tier/index.html', 'image': f'{ORIGIN}/two-tier/og/index.png', 'type': 'website'}
        extra = '<link rel="stylesheet" href="../articles/desk.css">'
        return chrome.page('P720', hold_screen('P720'), 1, 'twotier', description='P720', og=og, extra_head=extra)
    offences = sorted({p.get('offence_type') or 'other' for p in pairs})
    options = '<option value="">All offence types</option>' + ''.join(
        f'<option value="{e(name)}">{e(name)}</option>' for name in offences)
    cards = ''.join(pair_card(p, 1) for p in pairs)
    empty_hidden = '' if pairs else ' hidden'
    vacant = '' if pairs else '<p class="fine" id="pair-vacant">No concluded pair has cleared the citation gate. This page does not invent one.</p>'
    body = (
        '<p class="kicker">P720</p><h1>Two-tier Watch</h1>'
        '<p class="stand">Side-by-side sentences from concluded cases. Same rules as the articles: official sources first, every number in a cited snippet, no demographic explanation.</p>'
        '<form class="filters" id="pair-filters" action="index.html" onsubmit="return false">'
        f'<label>Offence <select id="f-offence" name="offence">{options}</select></label>'
        '<label>From <input id="f-from" name="from" type="date"></label>'
        '<label>To <input id="f-to" name="to" type="date"></label>'
        '<label>Sort <select id="f-sort" name="sort">'
        '<option value="gap">Sentence gap</option><option value="new">Newest</option><option value="old">Oldest</option>'
        '</select></label>'
        '<button class="btn" type="button" id="f-clear">Clear</button></form>'
        f'<p class="fine" id="pair-empty" hidden>Nothing in that cut.</p>{vacant}'
        f'<div id="pair-list"{empty_hidden}>{cards}</div>'
        '<script type="application/json" id="pair-meta">{"ready":true}</script>'
    )
    og = {'title': 'Two-tier Watch', 'description': 'Cited, side-by-side sentences from concluded UK cases.',
          'url': f'{ORIGIN}/two-tier/index.html', 'image': f'{ORIGIN}/two-tier/og/index.png', 'type': 'website'}
    extra = '<link rel="stylesheet" href="../articles/desk.css"><script src="filter.js" defer></script>'
    return chrome.page('Two-tier Watch', body, 1, 'twotier', description=og['description'], og=og, extra_head=extra)


def pair_page(pair):
    body = '<p class="kicker">P720</p>' + pair_card(pair, 1, link_self=False, heading='h1') + '<p class="fine"><a href="index.html">All pairs</a></p>'
    title = pair.get('title') or pair['id']
    desc = (pair.get('shared_facts') or ['Cited sentencing comparison.'])[0][:180]
    og = {'title': title, 'description': desc, 'url': f'{ORIGIN}/two-tier/{pair["id"]}.html',
          'image': f'{ORIGIN}/two-tier/og/{pair["id"]}.png', 'type': 'article'}
    extra = '<link rel="stylesheet" href="../articles/desk.css">'
    return chrome.page(title, body, 1, 'twotier', description=desc, og=og, extra_head=extra)


def shelf_html(articles):
    if not articles:
        return ''
    tiles = []
    for slug, article in articles[:8]:
        tiles.append(
            f'<a class="tile" href="articles/{e(slug)}.html"><span class="tile-still"><span class="nopic">AI</span></span>'
            f'<span class="tile-t">{e(article.get("title") or slug)}</span>'
            f'<span class="tile-m">{e(pretty_date(article.get("date") or ""))} · AI-written</span></a>'
        )
    rail = ''.join(tiles) if tiles else '<p class="fine">No article on the desk.</p>'
    return (
        '<section class="shelf" id="shelf-articles" data-shelf="articles"><header class="shelf-h">'
        '<p class="kicker">P700 · COPY</p><h2>Articles</h2>'
        '<p class="fine">AI-written. Every fact cited. The verdict is labelled opinion. '
        '<a href="two-tier/index.html">P720 Two-tier</a>.</p></header>'
        f'<div class="rail">{rail}</div></section>'
    )


def patch_index(articles):
    path = ROOT / 'index.html'
    if not path.exists():
        return
    text = path.read_text()
    if 'data-page="P700"' not in text:
        old = '<a href="cases.html" data-page="P500"><b>P500</b> Cases</a>'
        extra = ('<a href="articles/index.html" data-page="P700"><b>P700</b> Articles</a>'
                 '<a href="two-tier/index.html" data-page="P720"><b>P720</b> Two-tier</a>')
        if old not in text:
            raise SystemExit('index.html nav hook not found')
        text = text.replace(old, old + extra, 1)
    shelf = shelf_html(articles)
    import re
    found = re.search(r'<section class="shelf" id="shelf-articles"[\s\S]*?</section>', text)
    if found:
        text = text[:found.start()] + shelf + text[found.end():]
    elif '<!-- shelf-articles -->' in text and shelf:
        text = text.replace('<!-- shelf-articles -->', shelf, 1)
    else:
        needle = '<section class="shelf" id="shelf-new"'
        if needle not in text:
            raise SystemExit('index.html shelf hook not found')
        text = text.replace(needle, shelf + needle, 1)
    path.write_text(text)


def clean_generated(folder, keep):
    if not folder.exists():
        return
    for path in folder.glob('*.html'):
        if path.name not in keep:
            path.unlink()


def bind_chrome(records):
    import build
    chrome.CSS_V = build.content_hash(ROOT / 'styles.css')
    chrome.JS_V = build.content_hash(ROOT / 'app.js')
    data_paths = [ROOT / 'data' / 'incidents.json', ROOT / 'data' / 'catalogue.js',
                  ROOT / 'data' / 'threads.js', ROOT / 'data' / 'uk-grid.js',
                  ROOT / 'data' / 'x-play.js', ROOT / 'data' / 'find.js',
                  ROOT / 'data' / 'reality.js', ROOT / 'data' / 'spoken.js']
    shard = ROOT / 'data' / 'incidents'
    if shard.exists():
        data_paths.extend(shard.glob('*.json'))
    chrome.DATA_V = build.manifest_hash(data_paths)
    chrome.VID_N = sum(
        1 for row in records.values()
        if any(v.get('embeddable') and not v.get('unavailable') for v in row.get('videos') or [])
    )


def render_site():
    records = load_records()
    bind_chrome(records)
    articles = []
    for article in iter_articles():
        slug = Path(article['_path']).stem
        articles.append((slug, article))
    articles.sort(key=lambda item: (item[1].get('date') or '', item[0]), reverse=True)
    pairs = iter_pairs()
    pairs.sort(key=lambda p: (int(p.get('gap_rank') or 0), p.get('date') or ''), reverse=True)
    pairs_by_id = {p['id']: p for p in pairs}

    ARTICLES.mkdir(exist_ok=True)
    (ARTICLES / 'og').mkdir(exist_ok=True)
    tier = ROOT / 'two-tier'
    tier.mkdir(exist_ok=True)
    (tier / 'og').mkdir(exist_ok=True)

    keep_html = {'index.html'}
    for slug, article in articles:
        (ARTICLES / f'{slug}.html').write_text(article_page(article, slug, records, pairs_by_id))
        og_card(ARTICLES / 'og' / f'{slug}.png', 'P700', article.get('title') or slug)
        keep_html.add(f'{slug}.html')
    (ARTICLES / 'index.html').write_text(articles_index(articles))
    og_card(ARTICLES / 'og' / 'index.png', 'P700', 'SEARCHING' if not articles else 'ARTICLES')
    clean_generated(ARTICLES, keep_html)
    og_dir = ARTICLES / 'og'
    if og_dir.exists():
        for path in og_dir.glob('*.png'):
            if path.name != 'index.png' and path.stem not in {slug for slug, _ in articles}:
                path.unlink()

    keep_tier = {'index.html'}
    (tier / 'index.html').write_text(pairs_index(pairs))
    og_card(tier / 'og' / 'index.png', 'P720', 'SEARCHING' if not pairs else 'TWO-TIER WATCH')
    for pair in pairs:
        (tier / f'{pair["id"]}.html').write_text(pair_page(pair))
        og_card(tier / 'og' / f'{pair["id"]}.png', 'P720', pair.get('title') or pair['id'])
        keep_tier.add(f'{pair["id"]}.html')
    clean_generated(tier, keep_tier)
    og_dir = tier / 'og'
    if og_dir.exists():
        for path in og_dir.glob('*.png'):
            if path.name != 'index.png' and path.stem not in {p['id'] for p in pairs}:
                path.unlink()
    patch_index(articles)
    print(f'articles: {len(articles)} pieces, {len(pairs)} two-tier pairs')
    return len(articles), len(pairs)


if __name__ == '__main__':
    render_site()
