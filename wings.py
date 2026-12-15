#!/usr/bin/env python3
"""Laptop side panels. Every number and link is a stored record or a published table."""
import html

e = lambda s: html.escape(str(s if s is not None else ''), quote=True)


def _rundown(items, limit=6, up=''):
    bits = []
    for inc in items[:limit]:
        loc = inc.get('location') or inc.get('region') or ''
        bits.append(
            f'<li><a href="{up}stories/{e(inc["id"])}.html"><b>{e(inc.get("date") or "")}</b> '
            f'{e(inc.get("title") or "")}<small>{e(loc)}</small></a></li>'
        )
    return ''.join(bits) or '<li class="fine">Nothing in this cut.</li>'


def _key(key, label, side):
    arrow = '◀' if side == 'l' else '▶'
    ink = 'sec-l' if side == 'l' else 'sec-r'
    return (f'<button type="button" class="sechide {ink}" data-sec="{e(key)}" '
            f'aria-pressed="false" aria-label="Hide {e(label)}">{arrow}</button>')


def _sec(key, label, side, inner):
    return (f'<section class="railsec" data-sec="{e(key)}">'
            f'<h2 class="tag">{_key(key, label, side)}{e(label)}</h2>{inner}</section>')


def panels(inc, threads, by_id, charged, nos, prison, regions, depth=0):
    """Return (left_html, right_html) for the laptop wings."""
    up = '../' * depth
    counts = {}
    for region in regions:
        counts[region] = sum(1 for i in inc if i.get('region') == region and i.get('region') != 'UK-wide / unspecified')
    top = max(counts.values() or [1])
    heat = []
    for region, n in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])):
        if not n:
            continue
        heat.append(
            f'<a class="heat" href="{up}index.html?region={e(region)}"><span>{e(region)}</span>'
            f'<i style="width:{round(100 * n / top)}%"></i><b>{n}</b></a>'
        )
    near = (
        '<p class="fine">Archive volume, not crime rate. The postcode is asked and then forgotten. Nothing is stored.</p>'
        '<form id="wing-pc" class="lookup"><label>UK postcode<input id="wing-pc-q" name="pc" autocomplete="postal-code" placeholder="SW1A 1AA"></label>'
        '<button class="btn" type="submit">Show archive</button></form>'
        '<div id="wing-pc-out" aria-live="polite"></div>'
        '<div id="wing-map" class="minimap" aria-label="Archive volume by region, not a crime rate"></div>'
    )
    volume = (
        '<p class="fine">Stories in the archive, by region. Not a crime rate.</p>'
        f'<div class="heatstrip">{"".join(heat)}</div>'
    )
    left = f'''<aside class="wing wing-l" id="wing-l">
<button type="button" class="rail-x" data-rail="left" aria-label="Close Near">×</button>
{_sec("near", "Near", "l", near)}
{_sec("volume", "Volume", "l", volume)}
</aside>'''
    clips = [i for i in inc if i.get('has_embed')]
    live = sorted(clips, key=lambda i: i.get('posted_at') or (i.get('date') or '') + 'T12:00:00Z', reverse=True)[:6]
    case_bits = []
    for thread in threads[:3]:
        rows = []
        for sid in thread.get('story_ids') or []:
            item = by_id.get(sid)
            if not item:
                continue
            rows.append(f'<li><a href="{up}stories/{e(sid)}.html"><b>{e(item.get("date") or "")}</b> {e(item.get("stage_tag") or "")}</a></li>')
        if len(rows) < 2:
            continue
        case_bits.append(f'<section class="case-mini"><h3><a href="{up}cases.html#{e(thread["id"])}">{e(thread.get("title") or "Case")}</a></h3><ol class="timeline">{"".join(rows)}</ol></section>')
    pop = prison or {}
    pop_n = pop.get('population')
    cap = pop.get('useable_operational_capacity') or 0
    width = round(100 * pop_n / cap) if pop_n and cap else 0
    gauge = ''
    if pop_n and cap:
        gauge = _sec(
            'prison', 'Cells', 'r',
            (f'<div class="gauge" role="img" aria-label="Prison population {pop_n:,} of {cap:,} useable operational capacity, week of {e(pop.get("week") or "")}">'
             f'<i style="width:{width}%"></i></div><p class="gauge-n"><b>{pop_n:,}</b> / {cap:,}</p>'
             f'<p class="fine">MoJ weekly estate bulletin, week of {e(pop.get("week") or "")}. This is not the archive.</p>'))
    outcomes = ''
    if charged is not None:
        outcomes = _sec(
            'outcomes', 'Charge', 'r',
            (f'<p class="gauge-n"><b>{charged}%</b> charged</p>'
             f'<p class="fine">England and Wales, year ending June 2026: {charged}% charged or summonsed, {nos}% closed with no suspect identified. Not a trend claim. <a href="{up}stats.html">The table</a>.</p>'))
    now = _sec('now', 'Now', 'r', f'<ol class="now">{_rundown(live, 6, up)}</ol>')
    cases = _sec('cases', 'Cases', 'r', ''.join(case_bits) or '<p class="fine">No multi-record thread in this cut.</p>')
    right = f'''<aside class="wing wing-r" id="wing-r">
<button type="button" class="rail-x" data-rail="right" aria-label="Close this panel">×</button>
{now}{cases}{outcomes}{gauge}
</aside>'''
    return left, right
