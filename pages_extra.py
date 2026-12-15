#!/usr/bin/env python3
"""Lazy pages and indexes for iteration 02. None of this rewrites incidents.json."""
import json
from pathlib import Path

import copytext
import findindex
import ogcard
import quizbank
import reality

ROOT = Path(__file__).resolve().parent


def write_indexes(incidents, stats, data_dir):
    rows = findindex.build_rows(incidents)
    (data_dir / 'find.js').write_text('window.STEUK_FIND=' + json.dumps({'rows': rows}, ensure_ascii=False, separators=(',', ':')) + ';')
    panels = reality.build_panels(stats)
    (data_dir / 'reality.js').write_text('window.STEUK_REALITY=' + json.dumps(panels, ensure_ascii=False, separators=(',', ':')) + ';')
    spoken = []
    for inc in incidents:
        if inc.get('videos_only') and not inc.get('has_embed'):
            continue
        spoken.append({'i': inc['id'], 'd': inc.get('date') or '', 't': copytext.safe_headline(inc)})
        if len(spoken) >= 12:
            break
    (data_dir / 'spoken.js').write_text('window.STEUK_SPOKEN=' + json.dumps({'rows': spoken}, ensure_ascii=False, separators=(',', ':')) + ';')
    return len(rows), len(panels), len(spoken)


def write_cards(incidents, cat, log=print):
    folder = ROOT / 'media' / 'og'
    folder.mkdir(parents=True, exist_ok=True)
    n = 0
    for inc in incidents:
        dest = folder / f'{inc["id"]}.png'
        if not (dest.exists() and dest.stat().st_size > 32):
            dest.write_bytes(ogcard.render(inc, cat.get(inc.get('category'), inc.get('category') or '')))
        n += 1
    log(f'og cards: {n}')
    return n


def quiz_body(stats):
    payload = json.dumps({'questions': quizbank.build_quiz(stats)}, ensure_ascii=False)
    return f'''<article class="quiz" id="quiz">
<h1 class="ed tag">Five from the tables</h1>
<p class="sub">Each choice is a published figure. One of them is the period in the question. Score stays on this device.</p>
<div id="quiz-mount"></div>
<p class="fine" id="quiz-score"></p>
<button type="button" class="btn" id="quiz-share" hidden>Share score</button>
</article>
<script type="application/json" id="quiz-data">{payload}</script>
<script>
(function () {{
  var data = JSON.parse(document.getElementById('quiz-data').textContent);
  var mount = document.getElementById('quiz-mount');
  var scoreEl = document.getElementById('quiz-score');
  var share = document.getElementById('quiz-share');
  var picked = {{}};
  try {{ picked = JSON.parse(localStorage.getItem('steuk_quiz_v1') || '{{}}'); }} catch (e) {{}}
  function paint() {{
    var html = '';
    var right = 0, done = 0;
    data.questions.forEach(function (q) {{
      var choice = picked[q.id];
      if (choice) {{ done++; if (choice === q.answer) right++; }}
      html += '<fieldset class="q"><legend>' + q.prompt + '</legend>';
      q.choices.forEach(function (c) {{
        var mark = '';
        if (choice) mark = c === q.answer ? ' hit' : (c === choice ? ' miss' : '');
        html += '<button type="button" class="opt' + mark + '" data-q="' + q.id + '" data-c="' + c.replace(/"/g, '') + '"' + (choice ? ' disabled' : '') + '>' + c + '</button>';
      }});
      if (choice) html += '<p class="fine">Published answer: ' + q.answer + '. ' + q.source + ' ' + q.table + '</p><p class="fine"><a href=' + JSON.stringify(q.url) + '>Source table</a>. The other buttons are other periods or another column in that release.</p>';
      html += '</fieldset>';
    }});
    mount.innerHTML = html;
    if (done) scoreEl.textContent = right + ' of ' + data.questions.length + ' matched the asked period. Saved on this device.';
    share.hidden = done !== data.questions.length;
  }}
  mount.addEventListener('click', function (ev) {{
    var b = ev.target.closest('[data-q]');
    if (!b || b.disabled) return;
    picked[b.getAttribute('data-q')] = b.getAttribute('data-c');
    try {{ localStorage.setItem('steuk_quiz_v1', JSON.stringify(picked)); }} catch (e) {{}}
    paint();
  }});
  if (share) share.addEventListener('click', function () {{
    var right = data.questions.filter(function (q) {{ return picked[q.id] === q.answer; }}).length;
    var text = 'Safer Than Ever tables quiz: ' + right + ' of ' + data.questions.length + '. Figures are the published ones.';
    if (navigator.share) navigator.share({{ title: 'Tables quiz', text: text, url: location.href }}).catch(function () {{}});
    else if (navigator.clipboard) navigator.clipboard.writeText(text + ' ' + location.href);
  }});
  paint();
}})();
</script>'''


def recap_body(latest_day, sample):
    links = ''.join(
        f'<li><a href="stories/{item["id"]}.html"><b>{item["date"]}</b> {item["line"]}</a></li>'
        for item in sample
    )
    return f'''<article id="recap" data-day="{latest_day}">
<h1 class="ed tag">Sixty seconds</h1>
<p class="sub" id="recap-day">Verified lines from one day. Text only. No footage.</p>
<div id="recap-stage" class="recap-stage" aria-live="polite"></div>
<div class="row"><button type="button" class="btn" id="recap-play">Play the minute</button>
<a class="btn ghost" id="recap-link" href="recap.html?d={latest_day}">This day</a></div>
<noscript><ol>{links}</ol></noscript>
<ol id="recap-list" class="pc-list" hidden>{links}</ol>
<p class="fine">People who have been charged are presumed innocent unless a court has convicted them. Lines that would name a child or a victim are shortened to the place and the stage.</p>
</article>
<script>
(function () {{
  var root = document.getElementById('recap');
  var params = new URLSearchParams(location.search);
  var day = params.get('d') || root.getAttribute('data-day');
  var stage = document.getElementById('recap-stage');
  var list = document.getElementById('recap-list');
  var link = document.getElementById('recap-link');
  link.href = 'recap.html?d=' + day;
  var reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function load() {{
    var month = day.slice(0, 7);
    return fetch('data/incidents/' + month + '.json').then(function (r) {{ return r.json(); }}).then(function (doc) {{
      return (doc.incidents || []).filter(function (i) {{ return i.date === day; }});
    }});
  }}
  function line(i) {{
    var t = i.title || 'Report';
    if (/sexual|child|boy|girl|year-old|aged?\\s+\\d/i.test(t) || /murder of [A-Z]/.test(t)) {{
      return (i.stage_tag || i.stage || 'Report') + ' in ' + (i.location || i.region || 'the UK');
    }}
    return t;
  }}
  var timer = null, idx = 0, rows = [];
  function show(i) {{
    var row = rows[i];
    if (!row) return;
    stage.innerHTML = '<p class="kicker">' + (i + 1) + ' / ' + rows.length + ' · ' + row.date + '</p><h2>' + line(row) + '</h2><p class="fine">' + (row.location || row.region || '') + '</p><p><a href=stories/' + row.id + '.html>Open the record</a></p>';
  }}
  function stop() {{ clearInterval(timer); timer = null; }}
  document.getElementById('recap-play').addEventListener('click', function () {{
    if (!rows.length) return;
    if (timer) {{ stop(); this.textContent = 'Play the minute'; return; }}
    this.textContent = 'Pause';
    var step = Math.max(2500, Math.min(8000, Math.round(60000 / rows.length)));
    if (reduced) step = 0;
    show(idx);
    if (!step) {{ list.hidden = false; return; }}
    timer = setInterval(function () {{
      idx = (idx + 1) % rows.length;
      show(idx);
      if (idx === 0) {{ stop(); document.getElementById('recap-play').textContent = 'Play the minute'; }}
    }}, step);
  }});
  load().then(function (found) {{
    rows = found;
    document.getElementById('recap-day').textContent = rows.length ? (rows.length + ' records on ' + day + '. About a minute.') : ('No records on ' + day + '.');
    if (reduced) {{ list.hidden = false; stage.textContent = 'Reduced motion: the list is below, still.'; }}
    else if (rows[0]) show(0);
  }}).catch(function () {{ stage.textContent = 'That day did not load.'; }});
}})();
</script>'''


def widget_html(items, origin):
    rows = ''.join(
        f'<a href="{origin}/stories/{item["id"]}.html">{item["date"]} {item["line"]}</a>'
        for item in items
    )
    return f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Safer Than Ever ticker</title>
<style>
body{{margin:0;background:#070B12;color:#F4F7FB;font:14px/1.3 ui-sans-serif,system-ui,sans-serif}}
.bar{{display:flex;gap:22px;overflow:hidden;white-space:nowrap;padding:8px 12px}}
a{{color:#FFE14A;text-decoration:none}}
a:focus{{outline:2px solid #FFE14A}}
</style></head><body>
<div class="bar">{rows}</div>
</body></html>'''


def embed_body(origin):
    snippet = f'<iframe src="{origin}/widget.html" title="Safer Than Ever UK" style="width:100%;height:48px;border:0"></iframe>'
    return f'''<h1 class="ed tag">Embed the ticker</h1>
<p class="sub">Latest verified lines, linking back here. No cookie, no account, no tracker.</p>
<iframe src="widget.html" title="Safer Than Ever UK" style="width:100%;height:64px;border:1px solid currentColor"></iframe>
<p><textarea id="snippet" rows="3" readonly style="width:100%">{snippet}</textarea></p>
<button type="button" class="btn" id="copy-snippet">Copy snippet</button>
<script>document.getElementById('copy-snippet').onclick=function(){{var t=document.getElementById('snippet');t.select();navigator.clipboard&&navigator.clipboard.writeText(t.value);}};</script>'''
