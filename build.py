#!/usr/bin/env python3
r"""Build the static 'Safer Than Ever UK' site from data/*.json.

Usage:  python3 build.py
Reads   data/incidents.json, data/official-stats.json
Writes  index.html, stats.html, days/<YYYY-MM-DD>.html, weeks/<YYYY-Www>.html,
        data/*.json copies, .nojekyll   (all relative links -> works on GitHub Pages,
        any sub-path, or opened locally via file://)

To add entries: append objects to data/incidents.json (keep ids unique) and re-run.
"""
import datetime as dt
import html
import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SITE_NAME = "Safer Than Ever UK"
TAGLINE = "A chronological public-record archive of reported UK safety incidents, court outcomes and official statistics"

e = html.escape


def load():
    inc = json.loads((DATA / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    stats = json.loads((DATA / "official-stats.json").read_text(encoding="utf-8"))
    ids = [i["id"] for i in inc]
    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        raise SystemExit(f"Duplicate incident ids: {dup}")
    for i in inc:
        dt.date.fromisoformat(i["date"])
        if not i.get("sources"):
            raise SystemExit(f"{i['id']} has no sources")
    inc.sort(key=lambda x: (x["date"], x.get("reported_date") or "", x["id"]), reverse=True)
    return inc, stats


def fmt_date(s):
    d = dt.date.fromisoformat(s)
    return d.strftime("%A %-d %B %Y")


def fmt_short(s):
    return dt.date.fromisoformat(s).strftime("%-d %b %Y")


def week_key(s):
    y, w, _ = dt.date.fromisoformat(s).isocalendar()
    return f"{y}-W{w:02d}"


def week_label(key):
    y, w = key.split("-W")
    mon = dt.date.fromisocalendar(int(y), int(w), 1)
    sun = mon + dt.timedelta(days=6)
    return f"Week {int(w)}: {mon.strftime('%-d %b')} – {sun.strftime('%-d %b %Y')}"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def page(title, body, depth=0, description=TAGLINE):
    p = "../" * depth
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · {SITE_NAME}</title>
<meta name="description" content="{e(description)}">
<link rel="stylesheet" href="{p}styles.css">
<script src="{p}app.js" defer></script>
</head>
<body>
<header class="masthead">
  <div class="wrap">
    <p class="kicker">Public-record archive</p>
    <a class="brand" href="{p}index.html">{SITE_NAME}</a>
    <p class="tagline">{e(TAGLINE)}</p>
    <nav aria-label="Main">
      <a href="{p}index.html">Archive</a>
      <a href="{p}stats.html">Official statistics</a>
      <a href="{p}data/incidents.json">incidents.json</a>
      <a href="{p}data/official-stats.json">official-stats.json</a>
    </nav>
  </div>
</header>
<main class="wrap">
{body}
</main>
<footer class="wrap">
  <p>Entries summarise published reports and link to their sources. Anyone charged with or accused of an offence is innocent unless convicted. Figures are reproduced from official releases with their publication dates. Built {dt.date.today().isoformat()}.</p>
</footer>
</body>
</html>
"""


X_STATUS = re.compile(r"^https://(?:x|twitter)\.com/[^/]+/status/\d+")
YT = re.compile(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([A-Za-z0-9_-]{6,})")


def render_video(v):
    url = v.get("url", "")
    title = v.get("title") or url
    embed = v.get("embed_url")
    platform = v.get("platform", "news")
    m = YT.search(embed or url)
    if m:
        src = f"https://www.youtube-nocookie.com/embed/{m.group(1)}"
        return f"""<figure class="video">
  <div class="video-frame"><iframe src="{e(src)}" title="{e(title)}" loading="lazy" allow="accelerometer; encrypted-media; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>
  <figcaption>{e(title)} · <a href="{e(url)}" rel="noopener noreferrer" target="_blank">Open on YouTube</a></figcaption>
</figure>"""
    if platform == "x" and X_STATUS.match(url):
        return f"""<figure class="video video-x">
  <blockquote class="twitter-tweet" data-dnt="true"><a href="{e(url)}" rel="noopener noreferrer" target="_blank">{e(title)}</a></blockquote>
  <figcaption class="fallback">X post: <a href="{e(url)}" rel="noopener noreferrer" target="_blank">{e(url)}</a></figcaption>
</figure>"""
    if embed:
        return f"""<figure class="video">
  <div class="video-frame"><iframe src="{e(embed)}" title="{e(title)}" loading="lazy" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>
  <figcaption>{e(title)} · <a href="{e(url)}" rel="noopener noreferrer" target="_blank">Open source</a></figcaption>
</figure>"""
    return f"""<a class="video-card" href="{e(url)}" rel="noopener noreferrer" target="_blank">
  <span class="play" aria-hidden="true">▶</span>
  <span><strong>Video</strong> ({e(platform)})<br>{e(title)}</span>
</a>"""


def render_incident(i, depth=0, show_date=False):
    p = "../" * depth
    meta = [i["location"], i["region"] if i["region"] != i.get("nation") else None, i.get("nation")]
    meta = " · ".join(e(x) for x in meta if x)
    stage_cls = "stage-" + slug(i.get("stage", "").split(";")[0].split("(")[0])
    out = [f'<article class="entry" id="{e(i["id"])}" data-category="{e(i["category"])}" data-region="{e(i["region"])}" data-nation="{e(i.get("nation",""))}" data-stage="{e(i.get("stage",""))}">']
    badges = f'<span class="badge cat">{e(i["category"])}</span> <span class="badge {stage_cls}">{e(i["stage"])}</span>'
    if i.get("priority"):
        badges += ' <span class="badge priority">Priority case</span>'
    out.append(f'<p class="badges">{badges}</p>')
    out.append(f'<h3><a href="{p}days/{i["date"]}.html#{e(i["id"])}">{e(i["title"])}</a></h3>')
    date_line = f'<time datetime="{i["date"]}">{fmt_date(i["date"])}</time>'
    basis = i.get("date_basis")
    if basis and basis != "incident":
        date_line += f' <span class="muted">({e(basis)})</span>'
    if i.get("reported_date") and i["reported_date"] != i["date"]:
        date_line += f' · <span class="muted">first reported {fmt_short(i["reported_date"])}</span>'
    out.append(f'<p class="meta">{date_line}<br>{meta}</p>')
    out.append(f'<p class="summary">{e(i["summary"])}</p>')
    if i.get("sentence"):
        out.append(f'<p class="sentence"><strong>Sentence:</strong> {e(i["sentence"])}</p>')
    vids = i.get("videos") or []
    if vids:
        out.append('<div class="videos">' + "\n".join(render_video(v) for v in vids) + "</div>")
    srcs = []
    for s in i["sources"]:
        pd = f' <span class="muted">({fmt_short(s["published_date"])})</span>' if s.get("published_date") else ""
        srcs.append(f'<li><a href="{e(s["url"])}" rel="noopener noreferrer" target="_blank">{e(s["title"])}</a> — {e(s["publisher"])}{pd}</li>')
    out.append('<details class="sources" open><summary>Sources (' + str(len(srcs)) + ')</summary><ul>' + "".join(srcs) + "</ul></details>")
    out.append("</article>")
    return "\n".join(out)


def filters(inc):
    cats = sorted({i["category"] for i in inc})
    regs = sorted({i["region"] for i in inc})
    opt = lambda xs: "".join(f'<option value="{e(x)}">{e(x)}</option>' for x in xs)
    return f"""<form class="filters" id="filters" aria-label="Filter entries">
  <label>Search <input type="search" id="f-q" placeholder="keyword, place, name"></label>
  <label>Category <select id="f-cat"><option value="">All</option>{opt(cats)}</select></label>
  <label>Region <select id="f-reg"><option value="">All</option>{opt(regs)}</select></label>
  <button type="reset">Reset</button>
  <span id="f-count" class="muted" aria-live="polite"></span>
</form>"""


def stats_strip(stats):
    o = stats["ons_crime"]; pr = stats["moj_prison_population"]; oc = stats["home_office_crime_outcomes"]
    items = [
        (f'{o["csew"]["headline_crime_incidents"]/1e6:.1f}m', "CSEW headline crime incidents", f'YE June 2026 · {o["csew"]["headline_crime_change"].lower()}'),
        (f'{o["police_recorded_crime"]["knife_or_sharp_instrument_offences"]:,}', "Knife/sharp instrument offences (police recorded)", "YE June 2026 · −6%"),
        (f'{o["police_recorded_crime"]["homicide"]:,}', "Homicides (police recorded)", "YE June 2026 · −1%"),
        (f'{oc["charged_summonsed_pct"]}%', "Recorded offences charged/summonsed", "YE June 2026 · Home Office"),
        (f'{pr["population_total"]:,}', "Prison population, England & Wales", f'as of {fmt_short(pr["as_of"])}'),
    ]
    cells = "".join(f'<div class="stat"><span class="num">{e(a)}</span><span class="lbl">{e(b)}</span><span class="sub">{e(c)}</span></div>' for a, b, c in items)
    return f'<section class="stats-strip" aria-label="Latest official statistics">{cells}<p class="more"><a href="stats.html">All official statistics and sources →</a></p></section>'


def build_index(inc, stats):
    by_week = defaultdict(lambda: defaultdict(list))
    for i in inc:
        by_week[week_key(i["date"])][i["date"]].append(i)
    parts = [stats_strip(stats), filters(inc)]
    parts.append(f'<p class="muted">{len(inc)} verified entries. Grouped by week and day, newest first. Dates are incident dates for open cases and court/report dates for outcomes (see each entry).</p>')
    for wk in sorted(by_week, reverse=True):
        n = sum(len(v) for v in by_week[wk].values())
        parts.append(f'<section class="week"><h2><a href="weeks/{wk}.html">{e(week_label(wk))}</a> <span class="muted">· {n} entries</span></h2>')
        for d in sorted(by_week[wk], reverse=True):
            parts.append(f'<section class="day"><h3 class="dayhead"><a href="days/{d}.html">{fmt_date(d)}</a></h3>')
            for i in by_week[wk][d]:
                parts.append(render_incident(i))
            parts.append("</section>")
        parts.append("</section>")
    return page("Archive", "\n".join(parts))


def nav_days(days, cur, depth):
    p = "../" * depth
    idx = days.index(cur)
    newer = days[idx - 1] if idx > 0 else None
    older = days[idx + 1] if idx < len(days) - 1 else None
    a = f'<a href="{p}days/{newer}.html">← Newer: {fmt_short(newer)}</a>' if newer else "<span></span>"
    b = f'<a href="{p}days/{older}.html">Older: {fmt_short(older)} →</a>' if older else "<span></span>"
    return f'<nav class="pager" aria-label="Days">{a}<a href="{p}index.html">All editions</a>{b}</nav>'


def build_days(inc):
    by_day = defaultdict(list)
    for i in inc:
        by_day[i["date"]].append(i)
    days = sorted(by_day, reverse=True)
    out = {}
    for d in days:
        wk = week_key(d)
        body = [f'<p class="kicker">Daily edition · <a href="../weeks/{wk}.html">{e(week_label(wk))}</a></p>',
                f"<h1>{fmt_date(d)}</h1>", nav_days(days, d, 1)]
        body += [render_incident(i, 1) for i in by_day[d]]
        body.append(nav_days(days, d, 1))
        out[d] = page(fmt_date(d), "\n".join(body), 1)
    return out


def build_weeks(inc):
    by_week = defaultdict(lambda: defaultdict(list))
    for i in inc:
        by_week[week_key(i["date"])][i["date"]].append(i)
    weeks = sorted(by_week, reverse=True)
    out = {}
    for wk in weeks:
        body = [f'<p class="kicker">Weekly edition</p><h1>{e(week_label(wk))}</h1>']
        for d in sorted(by_week[wk], reverse=True):
            body.append(f'<section class="day"><h2 class="dayhead"><a href="../days/{d}.html">{fmt_date(d)}</a></h2>')
            body += [render_incident(i, 1) for i in by_week[wk][d]]
            body.append("</section>")
        out[wk] = page(week_label(wk), "\n".join(body), 1)
    return out


LABELS = {
    "headline_crime_incidents": "CSEW headline crime incidents",
}


def human(k):
    return LABELS.get(k, k.replace("_", " ").replace("pct", "%").replace("csew", "CSEW").replace("ycs", "YCS").capitalize())


def render_value(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return f"{v:,}"
    if isinstance(v, float):
        return f"{v:g}"
    return e(str(v))


def render_block(obj, level=3):
    rows, nested, lists = [], [], []
    for k, v in obj.items():
        if isinstance(v, dict):
            nested.append(f"<h{level}>{e(human(k))}</h{level}>" + render_block(v, min(level + 1, 6)))
        elif isinstance(v, list):
            lists.append(f"<h{level}>{e(human(k))}</h{level}><ul>" + "".join(f"<li>{e(str(x))}</li>" for x in v) + "</ul>")
        else:
            val = render_value(v)
            if isinstance(v, str) and v.startswith("http"):
                val = f'<a href="{e(v)}" rel="noopener noreferrer" target="_blank">{e(v)}</a>'
            rows.append(f"<tr><th scope=\"row\">{e(human(k))}</th><td>{val}</td></tr>")
    table = f'<div class="tablewrap"><table class="stats">{"".join(rows)}</table></div>' if rows else ""
    return table + "".join(nested) + "".join(lists)


def build_stats(stats):
    body = ["<h1>Official statistics</h1>", f'<p class="muted">{e(stats.get("note", ""))}</p>']
    o = stats["ons_crime"]
    body.append('<section class="statblock"><h2>ONS: Crime in England and Wales — CSEW and police recorded crime</h2>')
    body.append('<div class="twocol">')
    body.append('<div><h3>Crime Survey for England and Wales (survey)</h3>' + render_block(o["csew"]) + "</div>")
    body.append('<div><h3>Police recorded crime (Home Office data)</h3>' + render_block(o["police_recorded_crime"]) + "</div>")
    body.append("</div>")
    meta = {k: o[k] for k in ("release_title", "publisher", "release_date", "next_release", "period", "coverage", "source_url", "appendix_tables_url") if k in o}
    body.append("<h3>Release details</h3>" + render_block(meta))
    body.append("<h3>Recording practice context</h3><ul>" + "".join(f"<li>{e(x)}</li>" for x in o["recording_practice_context"]) + "</ul></section>")
    for key, title in [("home_office_crime_outcomes", "Home Office: crime outcomes (charge/summons rates)"),
                       ("moj_prison_population", "Ministry of Justice / HMPPS: prison population"),
                       ("moj_sentencing", "Ministry of Justice: criminal justice and sentencing statistics")]:
        if key in stats:
            body.append(f'<section class="statblock"><h2>{e(title)}</h2>' + render_block(stats[key]) + "</section>")
    return page("Official statistics", "\n".join(body))


def main():
    inc, stats = load()
    for sub in ("days", "weeks"):
        d = ROOT / sub
        if d.exists():
            shutil.rmtree(d)
        d.mkdir()
    (ROOT / "index.html").write_text(build_index(inc, stats), encoding="utf-8")
    (ROOT / "stats.html").write_text(build_stats(stats), encoding="utf-8")
    for d, htm in build_days(inc).items():
        (ROOT / "days" / f"{d}.html").write_text(htm, encoding="utf-8")
    for w, htm in build_weeks(inc).items():
        (ROOT / "weeks" / f"{w}.html").write_text(htm, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    # keep data sorted newest-first on disk as well
    doc = json.loads((DATA / "incidents.json").read_text(encoding="utf-8"))
    doc["incidents"] = inc
    (DATA / "incidents.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built {len(inc)} incidents across {len({i['date'] for i in inc})} days.")


if __name__ == "__main__":
    main()
