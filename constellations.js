/* P500 star-chart desk + Outcome Bell. Local only. No trophy styling. */
(function () {
  'use strict';
  window.STEUK_BELL = 1;
  var STAGES = ['Reported', 'Arrested', 'Charged', 'Convicted', 'Sentenced'];
  var RANK = { Reported: 0, Arrested: 1, Charged: 2, Convicted: 3, Sentenced: 4 };
  var FOLLOW = 'steuk_follow_v1';
  var STAGE_KEY = 'steuk_stage_v1';
  var CHIME_KEY = 'steuk_chime_v1';
  var ROOT = document.body.getAttribute('data-root') || '';
  var MODE = document.body.getAttribute('data-mode') || '';
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function follows() { try { return JSON.parse(localStorage.getItem(FOLLOW) || '{}'); } catch (e) { return {}; } }
  function stages() { try { return JSON.parse(localStorage.getItem(STAGE_KEY) || '{}'); } catch (e) { return {}; } }
  function saveStages(o) { try { localStorage.setItem(STAGE_KEY, JSON.stringify(o)); } catch (e) {} }
  function threads() { return (window.STEUK_THREADS && STEUK_THREADS.threads) || []; }
  function rows() {
    var by = {};
    ((window.STEUK_CAT && STEUK_CAT.rows) || []).forEach(function (r) { by[r.i] = r; });
    return by;
  }
  function threadStage(t, by) {
    var best = 'Reported';
    (t.story_ids || []).forEach(function (id) {
      var r = by[id];
      var st = (r && (r.st || r.g)) || '';
      if (st === 'Fresh' || st === 'Breaking') st = 'Reported';
      if ((RANK[st] || 0) >= (RANK[best] || 0) && RANK[st] != null) best = st;
    });
    return best;
  }
  function chimeOn() { try { return localStorage.getItem(CHIME_KEY) === '1'; } catch (e) { return false; } }
  function ring() {
    if (!chimeOn()) return;
    try {
      var ctx = new (window.AudioContext || window.webkitAudioContext)();
      var o = ctx.createOscillator();
      var g = ctx.createGain();
      o.type = 'sine'; o.frequency.value = 660;
      g.gain.value = 0.0001;
      o.connect(g); g.connect(ctx.destination);
      o.start();
      g.gain.exponentialRampToValueAtTime(0.04, ctx.currentTime + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.28);
      o.stop(ctx.currentTime + 0.3);
    } catch (e) {}
  }

  function paintNewStage() {
    var by = rows();
    var seen = stages();
    var fol = follows();
    threads().forEach(function (t) {
      var now = threadStage(t, by);
      var prev = seen[t.id];
      var changed = prev && RANK[now] > RANK[prev];
      $$('[data-case="' + t.id + '"]').forEach(function (el) {
        el.classList.toggle('is-stage', !!changed);
        var badge = el.querySelector('.stage-diff');
        if (changed && !badge) {
          badge = document.createElement('span');
          badge.className = 'stage-diff';
          badge.textContent = 'New stage';
          el.insertBefore(badge, el.firstChild);
        }
      });
    });
  }

  function outcomeBell() {
    var banner = $('#case-banner');
    if (!banner) return;
    var by = rows();
    if (!Object.keys(by).length) return;
    var fol = follows();
    var seen = stages();
    var hits = [];
    var primed = false;
    threads().forEach(function (t) {
      if (!fol[t.id]) return;
      var now = threadStage(t, by);
      if (!seen[t.id]) { seen[t.id] = now; primed = true; return; }
      if (RANK[now] > RANK[seen[t.id]]) hits.push({ t: t, from: seen[t.id], to: now });
    });
    if (primed) saveStages(seen);
    paintNewStage();
    if (!hits.length) return;
    var top = hits[0];
    banner.hidden = false;
    banner.classList.add('outcome-bell');
    banner.innerHTML = '<p class="kicker">OUTCOME BELL</p>' +
      '<p><a href="' + ROOT + 'cases.html#' + encodeURIComponent(top.t.id) + '"><b>' + hits.length +
      '</b> followed constellation' + (hits.length > 1 ? 's have' : ' has') +
      ' a new recorded stage · ' + top.from + ' → ' + top.to + '</a></p>' +
      '<p class="fine">Official stage change only. Not a trophy. Saved on this deck.</p>' +
      '<button type="button" class="btn ghost" id="bell-chime" aria-pressed="' + (chimeOn() ? 'true' : 'false') + '">' +
      (chimeOn() ? 'Chime on' : 'Chime off') + '</button> ' +
      '<button type="button" class="btn ghost" id="bell-ok">Noted</button>';
    var ch = $('#bell-chime');
    if (ch) ch.addEventListener('click', function () {
      var on = !chimeOn();
      try { localStorage.setItem(CHIME_KEY, on ? '1' : '0'); } catch (e) {}
      ch.setAttribute('aria-pressed', String(on));
      ch.textContent = on ? 'Chime on' : 'Chime off';
      if (on) ring();
    });
    var ok = $('#bell-ok');
    if (ok) ok.addEventListener('click', function () {
      hits.forEach(function (h) { seen[h.t.id] = h.to; });
      saveStages(seen);
      banner.hidden = true;
      paintNewStage();
    });
  }

  function bootDesk() {
    if (MODE !== 'cases') return;
    var chart = $('#sky-chart');
    var layoutBtn = $('#sky-layout');
    var followBtn = $('#following-only');
    if (layoutBtn && chart) {
      layoutBtn.addEventListener('click', function () {
        var real = layoutBtn.getAttribute('aria-pressed') !== 'true';
        layoutBtn.setAttribute('aria-pressed', String(real));
        chart.classList.toggle('is-real', real);
        layoutBtn.textContent = real ? 'Decorative layout' : 'Real data order';
        if (!real) return;
        $$('.sky-case', chart).forEach(function (g, gi) {
          var stars = $$('.sky-star', g);
          stars.forEach(function (a, i) {
            var c = a.querySelector('circle');
            if (!c) return;
            c.setAttribute('cx', String(80 + i * 36));
            c.setAttribute('cy', String(48 + gi * 32));
          });
          var line = g.querySelector('.sky-line');
          if (line) line.setAttribute('points', stars.map(function (a, i) {
            return (80 + i * 36) + ',' + (48 + gi * 32);
          }).join(' '));
        });
      });
    }
    var q = /[?&]c=([^&]+)/.exec(location.search);
    var hash = (location.hash || '').replace(/^#/, '');
    var focus = decodeURIComponent((q && q[1]) || hash || '');
    if (focus) {
      $$('.sky-case').forEach(function (g) { g.classList.toggle('is-follow', g.getAttribute('data-case') === focus); });
      var row = document.getElementById(focus);
      if (row && row.scrollIntoView) row.scrollIntoView({ block: 'nearest' });
    }
    function paintFollowSky() {
      var fol = follows();
      $$('.sky-case').forEach(function (g) {
        g.classList.toggle('is-lit', !!fol[g.getAttribute('data-case')]);
      });
    }
    paintFollowSky();
    document.addEventListener('click', function (ev) {
      if (ev.target.closest('[data-follow]')) setTimeout(paintFollowSky, 0);
    });
    document.addEventListener('click', function (ev) {
      var btn = ev.target.closest('[data-share-case]');
      if (!btn) return;
      var id = btn.getAttribute('data-share-case');
      var data = window.STEUK_CONST || {};
      var hit = (data.constellations || []).filter(function (c) { return c.id === id; })[0];
      var line = hit ? ('CONSTELLATION · ' + hit.share) : 'CASE CONSTELLATION';
      var url = location.origin + location.pathname + '?c=' + encodeURIComponent(id) + '#' + encodeURIComponent(id);
      if (navigator.share) { navigator.share({ title: 'Case constellation', text: line, url: url }).catch(function () {}); return; }
      if (navigator.clipboard) navigator.clipboard.writeText(line + ' ' + url);
    });
    var share = $('#sky-share');
    if (share) share.addEventListener('click', function () {
      var data = window.STEUK_CONST || {};
      var n = data.threads || 0;
      var stars = data.stars || 0;
      var line = 'CASE SKY · ' + n + ' CONSTELLATIONS · ' + stars + ' REAL RECORDS';
      var url = location.origin + location.pathname;
      if (navigator.share) { navigator.share({ title: 'Case Constellations', text: line, url: url }).catch(function () {}); return; }
      if (navigator.clipboard) navigator.clipboard.writeText(line + ' ' + url);
    });
    if (followBtn) followBtn.addEventListener('click', function () { setTimeout(paintFollowSky, 0); });
  }

  function loadSkyData(fn) {
    if (window.STEUK_CONST) { fn(); return; }
    var s = document.createElement('script');
    var ver = document.body.getAttribute('data-v') || '';
    s.src = ROOT + 'data/constellations.js' + (ver ? '?v=' + encodeURIComponent(ver) : '');
    s.onload = fn;
    s.onerror = fn;
    document.head.appendChild(s);
  }
  function ready(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
    else fn();
  }
  ready(function () {
    if ((window.STEUK_CAT && STEUK_CAT.rows) || MODE === 'watch') outcomeBell();
    else {
      var t = 0;
      var iv = setInterval(function () {
        t++;
        if ((window.STEUK_CAT && STEUK_CAT.rows) || t > 40) { clearInterval(iv); outcomeBell(); }
      }, 50);
    }
    loadSkyData(bootDesk);
  });
})();
