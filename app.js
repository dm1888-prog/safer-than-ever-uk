/* Teletext 2077 client. No framework. Players stay the platform's own. */
(function () {
  'use strict';
  var CAT = {attempted_abduction:'Attempted abduction',murder_homicide:'Murder / homicide',knife_crime:'Knife crime',firearms_drugs:'Firearms & drugs',sexual_offences:'Sexual offences',domestic_abuse:'Domestic abuse',robbery:'Robbery',public_disorder:'Public disorder',violent_assault:'Violent assault',theft:'Theft',road_safety:'Road safety',other_serious:'Other serious'};
  var TIER = {tier1_official:'Tier 1 Official',tier2_newsroom:'Tier 2 Press',tier3_video_evidence:'Tier 3 Video'};
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function reduced() { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }
  function finePointer() { return window.matchMedia('(hover: hover) and (pointer: fine)').matches; }
  var ROOT = document.body.getAttribute('data-root') || '';
  var DATA_V = document.body.getAttribute('data-v') || '';
  var MODE = document.body.getAttribute('data-mode') || '';
  function withVersion(url) { return DATA_V ? url + (url.indexOf('?') === -1 ? '?v=' : '&v=') + encodeURIComponent(DATA_V) : url; }
  function storyURL(id) { return new URL(ROOT + 'stories/' + encodeURIComponent(id) + '.html', location.href).href; }
  var toastT;
  function toast(msg) { var t = $('#toast'); if (!t) { t = document.createElement('div'); t.id = 'toast'; t.className = 'toast'; t.setAttribute('role', 'status'); document.body.appendChild(t); } t.textContent = msg; clearTimeout(toastT); toastT = setTimeout(function () { t.remove(); }, 1600); }

  var ROWS = (window.STEUK_CAT && STEUK_CAT.rows) || [];
  var BY = {};
  ROWS.forEach(function (r, k) { r._k = k; BY[r.i] = r; });
  var afterCat = [];
  var catStarted = false;
  function needCatalogue(fn) {
    if (ROWS.length || !window.STEUK_LAZY_CAT) { fn(); return; }
    afterCat.push(fn);
  }
  function pumpCatalogue() {
    if (!window.STEUK_LAZY_CAT) { return; }
    if (catStarted) return;
    catStarted = true;
    var s = document.createElement('script');
    s.src = withVersion(ROOT + 'data/catalogue.js');
    s.onload = function () {
      ((window.STEUK_CAT && STEUK_CAT.rows) || []).forEach(function (r, k) { r._k = k; ROWS.push(r); BY[r.i] = r; });
      var wait = afterCat.splice(0);
      wait.forEach(function (fn) { fn(); });
      if (document.body.getAttribute('data-mode') === 'watch') prefetchNext();
    };
    s.onerror = function () { afterCat.splice(0).forEach(function (fn) { fn(); }); };
    document.head.appendChild(s);
  }
  var THREADS = (window.STEUK_THREADS && STEUK_THREADS.threads) || [];
  var THREAD_OF = {};
  THREADS.forEach(function (t) { (t.story_ids || []).forEach(function (id) { THREAD_OF[id] = t; }); });

  function pd(d) { var p = String(d || '').split('-'); return new Date(Date.UTC(+p[0], (+p[1] || 1) - 1, +p[2] || 1, 12)); }
  var DAYS = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  var MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  var MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  function fmtLong(d) { var x = pd(d); return DAYS[x.getUTCDay()] + ' ' + x.getUTCDate() + ' ' + MONTHS[x.getUTCMonth()] + ' ' + x.getUTCFullYear(); }
  function fmtShort(d) { var x = pd(d); return x.getUTCDate() + ' ' + MON[x.getUTCMonth()] + ' ' + x.getUTCFullYear(); }
  function fmtWhen(v) {
    if (!v) return '';
    if (v.length <= 10) return fmtShort(v);
    var d = new Date(v);
    if (isNaN(d.getTime())) return v.slice(0, 16).replace('T', ' ');
    return d.toISOString().slice(0, 16).replace('T', ' ') + 'Z';
  }
  $$('.ts').forEach(function (n) { n.textContent = fmtWhen(n.getAttribute('data-when')); });

  var clock = $('#clock');
  function tick() { if (!clock) return; var d = new Date(); clock.dateTime = d.toISOString(); clock.textContent = d.toTimeString().slice(0, 8); }
  tick(); setInterval(tick, 1000);

  var THEME_KEY = 'steuk_theme_v1';
  function themeChoice() {
    var q = /[?&]theme=(light|dark|system)/.exec(location.search);
    if (q) return q[1];
    try { var t = localStorage.getItem(THEME_KEY); if (t === 'light' || t === 'dark' || t === 'system') return t; } catch (e) {}
    return document.documentElement.getAttribute('data-theme-choice') || 'dark';
  }
  function resolved(choice) { if (choice === 'light' || choice === 'dark') return choice; return matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'; }
  function applyTheme(choice) {
    var mode = resolved(choice), dark = mode === 'dark', root = document.documentElement;
    root.setAttribute('data-theme', mode); root.setAttribute('data-theme-choice', choice);
    root.style.colorScheme = mode; root.style.background = dark ? '#070B12' : '#F3EFE2';
    var meta = document.querySelector('meta[name="theme-color"]'); if (meta) meta.setAttribute('content', dark ? '#070B12' : '#F3EFE2');
    $$('#theme-seg [data-theme-choice]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-theme-choice') === choice)); });
    $$('blockquote.twitter-tweet').forEach(function (b) { b.setAttribute('data-theme', dark ? 'dark' : 'light'); });
  }
  applyTheme(themeChoice());
  var themeMq = matchMedia('(prefers-color-scheme: dark)');
  if (themeMq.addEventListener) themeMq.addEventListener('change', function () { if (themeChoice() === 'system') applyTheme('system'); });
  var setBtn = $('#settings-btn'), setPanel = $('#settings');
  if (setBtn && setPanel) {
    setBtn.addEventListener('click', function (ev) { ev.stopPropagation(); var o = setPanel.hidden; setPanel.hidden = !o; setBtn.setAttribute('aria-expanded', String(o)); });
    document.addEventListener('click', function (ev) { if (!setPanel.hidden && !ev.target.closest('#settings') && !ev.target.closest('#settings-btn')) { setPanel.hidden = true; setBtn.setAttribute('aria-expanded', 'false'); } });
    var seg = $('#theme-seg');
    if (seg) seg.addEventListener('click', function (ev) { var b = ev.target.closest('[data-theme-choice]'); if (!b) return; var choice = b.getAttribute('data-theme-choice'); try { localStorage.setItem(THEME_KEY, choice); } catch (e) {} applyTheme(choice); });
    var fseg = $('#field-seg');
    if (fseg) fseg.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-field-choice]'); if (!b) return;
      var choice = b.getAttribute('data-field-choice');
      try { localStorage.setItem(FIELD_KEY, choice); } catch (e) {}
      applyField(choice);
    });
  }
  var FIELD_KEY = 'steuk_field_v1';
  function fieldChoice() {
    var q = /[?&]field=(calm|standard|madd)/.exec(location.search);
    if (q) return q[1];
    try { var s = localStorage.getItem(FIELD_KEY); if (s === 'calm' || s === 'standard' || s === 'madd') return s; } catch (e) {}
    return 'standard';
  }
  function applyField(choice) {
    document.body.setAttribute('data-field', choice);
    $$('[data-field-choice]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-field-choice') === choice)); });
    if (window.STEUK_SET_FIELD) window.STEUK_SET_FIELD(choice);
  }
  applyField(fieldChoice());
  var PREF = 'steuk_prefs_v1';
  function prefs() { try { var p = JSON.parse(localStorage.getItem(PREF) || '{}'); return { photos: p.photos !== false, videos: p.videos !== false }; } catch (e) { return { photos: true, videos: true }; } }
  function applyPrefs() {
    var p = prefs();
    document.body.classList.toggle('no-photos', !p.photos);
    document.body.classList.toggle('no-videos', !p.videos);
    var a = $('#set-photos'), b = $('#set-videos'); if (a) a.checked = p.photos; if (b) b.checked = p.videos;
  }
  applyPrefs();
  var sp = $('#set-photos'), sv = $('#set-videos');
  if (sp) sp.addEventListener('change', function () { var p = prefs(); p.photos = this.checked; try { localStorage.setItem(PREF, JSON.stringify(p)); } catch (e) {} applyPrefs(); });
  if (sv) sv.addEventListener('change', function () { var p = prefs(); p.videos = this.checked; try { localStorage.setItem(PREF, JSON.stringify(p)); } catch (e) {} applyPrefs(); if (!p.videos) $$('.vslot').forEach(teardown); });

  document.addEventListener('click', function (ev) {
    var a = ev.target.closest('a[data-page]');
    if (!a || reduced()) return;
    var pn = $('#page-no');
    if (pn) pn.textContent = a.getAttribute('data-page');
  });
  if (/^#story-/.test(location.hash) && $('#feed')) location.replace(storyURL(decodeURIComponent(location.hash.slice(7))));

  var SAVED = 'steuk_saved_v1';
  function savedList() { try { return JSON.parse(localStorage.getItem(SAVED) || '[]'); } catch (e) { return []; } }
  function isSaved(id) { return savedList().indexOf(id) !== -1; }
  function toggleSave(id) {
    var s = savedList(), k = s.indexOf(id);
    if (k === -1) s.unshift(id); else s.splice(k, 1);
    try { localStorage.setItem(SAVED, JSON.stringify(s)); } catch (e) {}
    $$('[data-save="' + id + '"]').forEach(function (b) { b.setAttribute('aria-pressed', k === -1 ? 'true' : 'false'); b.textContent = k === -1 ? 'Saved' : 'Save'; });
    toast(k === -1 ? 'Stowed on this deck' : 'Released');
  }
  function shareLink(id, title) {
    var url = storyURL(id);
    if (navigator.share) { navigator.share({ title: title || document.title, url: url }).catch(function () {}); return; }
    var done = function () { toast('Coordinates copied'); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(url).then(done, function () { prompt('Copy link', url); });
    else prompt('Copy link', url);
  }

  var FOLLOW = 'steuk_follow_v1';
  function follows() { try { return JSON.parse(localStorage.getItem(FOLLOW) || '{}'); } catch (e) { return {}; } }
  function saveFollows(o) { try { localStorage.setItem(FOLLOW, JSON.stringify(o)); } catch (e) {} paintFollow(); }
  function threadMax(t) { var m = ''; (t.story_ids || []).forEach(function (id) { var r = BY[id]; if (r && r.d > m) m = r.d; }); return m; }
  function unseen(t) { var f = follows()[t.id]; if (!f) return false; return threadMax(t) > (f.seen || ''); }
  function paintFollow() {
    var n = 0;
    THREADS.forEach(function (t) { if (unseen(t)) n++; });
    var dot = $('#follow-dot'); if (dot) { dot.hidden = !n; dot.textContent = n ? ('NEW ' + n) : 'NEW'; }
    $$('[data-follow]').forEach(function (b) {
      var on = !!follows()[b.getAttribute('data-follow')];
      b.setAttribute('aria-pressed', String(on));
      b.textContent = on ? 'Following' : 'Follow case';
    });
    $$('[data-case]').forEach(function (el) {
      var t = THREADS.filter(function (x) { return x.id === el.getAttribute('data-case'); })[0];
      if (!t) return;
      el.classList.toggle('is-new', unseen(t));
    });
    $$('[data-case-for]').forEach(function (el) {
      var t = THREAD_OF[el.getAttribute('data-case-for')];
      if (!t || (t.story_ids || []).length < 2) { el.hidden = true; return; }
      el.hidden = false;
      var fresh = unseen(t);
      el.className = 'casechip' + (fresh ? ' new' : '');
      el.innerHTML = '<a href="' + esc(ROOT + 'cases.html#' + t.id) + '">CASE · ' + t.story_ids.length + (fresh ? ' · NEW' : '') + '</a>';
    });
  }
  function toggleFollow(id) {
    var o = follows();
    if (o[id]) delete o[id];
    else {
      var t = THREADS.filter(function (x) { return x.id === id; })[0];
      o[id] = { seen: t ? threadMax(t) : '' };
    }
    saveFollows(o);
    toast(o[id] ? 'Following this case' : 'Unfollowed');
  }
  var here = (location.pathname.split('/').pop() || '');
  if (here.indexOf('.html') === -1) here = '';
  var storyFile = /stories\/([^/]+)\.html/.exec(location.pathname);
  if (storyFile) {
    var sid = decodeURIComponent(storyFile[1]);
    var th = THREAD_OF[sid];
    if (th && follows()[th.id]) { var o = follows(); o[th.id].seen = threadMax(th); saveFollows(o); }
  }
  paintFollow();

  function drawCard(opts) {
    var c = document.createElement('canvas'); c.width = 1200; c.height = 630;
    var x = c.getContext('2d');
    x.fillStyle = '#070B12'; x.fillRect(0, 0, 1200, 630);
    ['#FF2A2A', '#39FF6A', '#FFE14A', '#3DFFF3'].forEach(function (col, i) { x.fillStyle = col; x.fillRect(i * 300, 0, 300, 18); });
    x.fillStyle = '#FFE14A'; x.font = '700 28px Silk, monospace'; x.fillText('SAFER THAN EVER', 48, 78);
    x.fillStyle = '#5CFFF0'; x.font = '22px Mono, monospace'; x.fillText(opts.kicker || '', 48, 118);
    x.fillStyle = '#F4F7FB'; x.font = '700 42px Silk, monospace';
    var words = String(opts.title || '').toUpperCase().split(/\s+/), line = '', y = 190;
    words.forEach(function (w) {
      var next = line ? line + ' ' + w : w;
      if (x.measureText(next).width > 1080) { x.fillText(line, 48, y); y += 52; line = w; }
      else line = next;
    });
    if (line) { x.fillText(line, 48, y); y += 52; }
    x.fillStyle = '#C5D0DC'; x.font = '24px Plex, sans-serif';
    var body = String(opts.body || ''), row = '';
    y += 10;
    body.split(/\s+/).forEach(function (w) {
      var next = row ? row + ' ' + w : w;
      if (x.measureText(next).width > 1080) { if (y < 520) x.fillText(row, 48, y); y += 32; row = w; }
      else row = next;
    });
    if (row && y < 530) x.fillText(row, 48, y);
    x.fillStyle = '#FFE14A'; x.font = '20px Mono, monospace';
    x.fillText(String(opts.foot || '').slice(0, 110), 48, 580);
    x.fillStyle = '#F4F7FB'; x.fillText(String(opts.url || '').replace(/^https?:\/\//, '').slice(0, 90), 48, 608);
    return new Promise(function (resolve) { c.toBlob(function (b) { resolve(b); }, 'image/png'); });
  }
  function shareBlob(blob, name, title) {
    var file = new File([blob], name, { type: 'image/png' });
    if (navigator.canShare && navigator.canShare({ files: [file] }) && navigator.share) {
      navigator.share({ files: [file], title: title }).catch(function () { download(blob, name); });
      return;
    }
    download(blob, name);
  }
  function download(blob, name) { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000); toast('Card printed'); }

  document.addEventListener('click', function (ev) {
    var s = ev.target.closest('[data-save]'); if (s) { ev.preventDefault(); toggleSave(s.getAttribute('data-save')); return; }
    var sh = ev.target.closest('[data-share]'); if (sh) { ev.preventDefault(); shareLink(sh.getAttribute('data-share'), sh.getAttribute('data-title')); return; }
    var f = ev.target.closest('[data-follow]'); if (f) { ev.preventDefault(); toggleFollow(f.getAttribute('data-follow')); return; }
    var card = ev.target.closest('[data-card]');
    if (card) {
      ev.preventDefault();
      var id = card.getAttribute('data-card');
      var row = BY[id];
      var title = card.getAttribute('data-title') || (row && row.t) || document.title;
      var body = (row && row.k) || ($('.stand') && $('.stand').textContent) || '';
      var kicker = (row ? (fmtShort(row.d) + '  ' + (row.l || row.r || '') + '  ' + (row.o ? 'Tier 3 social video' : (TIER[row.v] || ''))) : '');
      drawCard({ title: title, body: body, kicker: kicker, foot: 'Public source. Not a crime statistic.', url: storyURL(id) }).then(function (blob) { if (blob) shareBlob(blob, 'teletext-' + id.slice(0, 24) + '.png', title); });
    }
    var chart = ev.target.closest('[data-chart]');
    if (chart) {
      ev.preventDefault();
      drawCard({
        title: 'Charged ' + chart.getAttribute('data-charged') + '%   No suspect ' + chart.getAttribute('data-nosuspect') + '%',
        body: 'Of police-recorded offences in England and Wales in the year to June 2026. Charge or summons, and closed with no suspect identified.',
        kicker: 'P400  HOME OFFICE OUTCOMES',
        foot: 'Source: Home Office Crime Outcomes, year ending June 2026.',
        url: new URL(ROOT + 'stats.html', location.href).href
      }).then(function (blob) { if (blob) shareBlob(blob, 'teletext-outcomes.png', 'Crime outcomes'); });
    }
  });

  var booted = document.readyState === 'complete';
  var poolHot = false;
  var watchPage = !!document.querySelector('[data-watch]');
  function armPlayback() {
    if (!reduced() && !poolHot) {
      poolHot = true;
      if (booted) schedule();
    }
    pumpCatalogue();
  }
  window.addEventListener('load', function () {
    booted = true;
    if (!watchPage) return;
    // Poster stays up through first paint. Muted autoplay starts once the browser is idle.
    var go = function () { armPlayback(); };
    if (window.requestIdleCallback) requestIdleCallback(go, { timeout: 1200 });
    else setTimeout(go, 300);
  });
  // A cold load on the index leaves the poster up so the first paint is not a multi-megabyte file.
  // The first pointer or key starts the clip that is already in view, then the pool warms.
  ['pointerdown', 'pointermove', 'keydown'].forEach(function (type) {
    document.addEventListener(type, function () {
      if (reduced() && type === 'pointermove') return;
      if (!poolHot) { poolHot = true; if (booted) schedule(); }
    }, { passive: true });
  });
  function xNativeOn() {
    var q = /[?&]xnative=(0|1)/.exec(location.search);
    if (q) return q[1] === '1';
    try { if (localStorage.getItem('steuk_x_native_v1') === '0') return false; } catch (e) {}
    return true;
  }
  function ytFrom(src) { var m = /(?:embed\/|v=|youtu\.be\/)([\w-]{11})/.exec(src || ''); return m ? m[1] : ''; }
  function playSrc(slot, on) {
    var provider = slot.getAttribute('data-provider') || '';
    var base = slot.getAttribute('data-src') || '';
    var join = base.indexOf('?') === -1 ? '?' : '&';
    if (provider === 'youtube') {
      var id = slot.getAttribute('data-yt') || ytFrom(base);
      if (!id) return base;
      return 'https://www.youtube-nocookie.com/embed/' + id + '?rel=0&modestbranding=1&playsinline=1&controls=0&enablejsapi=1&iv_load_policy=3&mute=1&autoplay=' + (on ? '1' : '0') + '&origin=' + encodeURIComponent(location.origin);
    }
    if (provider === 'dailymotion') return base + join + 'controls=0&ui-start-screen-info=0' + (on ? '&autoplay=1&mute=1' : '');
    if ((provider === 'vimeo' || provider === 'streamable') && on && base.indexOf('autoplay=1') === -1) return base + join + (provider === 'vimeo' ? 'autoplay=1&muted=1' : 'autoplay=1&muted=1');
    return base;
  }
  function xFile(slot) {
    if (!xNativeOn()) return '';
    var direct = slot.getAttribute('data-xsrc');
    if (direct) return direct;
    var id = slot.getAttribute('data-xid') || '';
    return (window.STEUK_X && STEUK_X[id]) || '';
  }
  function markPlaying(slot) {
    if (!slot) return;
    slot.classList.add('is-on');
    var t0 = +(slot.getAttribute('data-t0') || 0);
    if (t0 && !slot.getAttribute('data-ttff')) {
      var ms = Math.round(performance.now() - t0);
      slot.setAttribute('data-ttff', String(ms));
      window.STEUK_TTFF = window.STEUK_TTFF || [];
      window.STEUK_TTFF.push({ provider: slot.getAttribute('data-provider'), ms: ms, taps: +(slot.getAttribute('data-taps') || 0) });
    }
    var rec = $('.rec', slot); if (rec) rec.hidden = false;
  }
  window.STEUK_FRAME = markPlaying;
  function post(frame, payload) { try { frame.contentWindow.postMessage(typeof payload === 'string' ? payload : JSON.stringify(payload), '*'); } catch (e) {} }
  var SOUND_KEY = 'steuk_sound_v1';
  var gestureSeen = false;
  function wantSound() { try { return localStorage.getItem(SOUND_KEY) === '1'; } catch (e) { return false; } }
  function rememberSound(on) { try { localStorage.setItem(SOUND_KEY, on ? '1' : '0'); } catch (e) {} }
  function paintMute(btn, mode) {
    if (!btn) return;
    btn.hidden = false;
    var text = mode === 'tap' ? 'Tap for sound' : mode === 'sound' ? 'Sound' : 'Muted';
    var label = btn.querySelector('.mute-label');
    if (label) label.textContent = text;
    else btn.textContent = text;
    var mutedI = btn.querySelector('.ico-muted');
    var soundI = btn.querySelector('.ico-sound');
    if (mutedI && soundI) { mutedI.hidden = mode === 'sound'; soundI.hidden = mode !== 'sound'; }
    btn.classList.toggle('is-sound', mode === 'sound');
    btn.setAttribute('aria-pressed', mode === 'sound' ? 'false' : 'true');
    btn.setAttribute('aria-label', text);
  }
  function fitRatio(slot, w, h) {
    if (!slot || !w || !h) return;
    slot.style.setProperty('--ar', (w / h).toFixed(4));
  }
  function flashGlyph(slot, kind) {
    if (!slot) return;
    var g = slot.querySelector('.glyph');
    if (g) g.textContent = kind === 'pause' ? '❚❚' : '▶';
    var hit = slot.querySelector('.hit');
    if (hit) hit.setAttribute('aria-label', kind === 'pause' ? 'Play' : 'Pause');
    slot.classList.add('glyph-on');
    clearTimeout(slot._flash);
    slot._flash = setTimeout(function () { slot.classList.remove('glyph-on'); }, reduced() ? 180 : 650);
  }
  function pauseSlot(slot, manual) {
    if (!slot) return;
    var video = $('video', slot);
    var frame = $('iframe', slot);
    if (video && !video.paused) { try { video.pause(); } catch (e) {} }
    if (frame && /youtube/.test(frame.src || '')) post(frame, { event: 'command', func: 'pauseVideo', args: '' });
    slot.setAttribute('data-paused', '1');
    if (manual) slot.setAttribute('data-hold', '1');
    flashGlyph(slot, 'pause');
  }
  function playSlot(slot) {
    if (!slot) return;
    slot.removeAttribute('data-hold');
    slot.removeAttribute('data-paused');
    var video = $('video', slot);
    var frame = $('iframe', slot);
    if (!video && !frame) { mount(slot, 'tap'); flashGlyph(slot, 'play'); return; }
    if (video) {
      video.playsInline = true;
      video.setAttribute('playsinline', '');
      var want = wantSound() && gestureSeen;
      video.muted = !want;
      var started = video.play();
      if (started && started.catch) started.catch(function () {
        video.muted = true;
        video.setAttribute('muted', '');
        paintMute($('.mutebtn', slot), 'tap');
        var again = video.play();
        if (again && again.catch) again.catch(function () {});
      });
    }
    if (frame && /youtube/.test(frame.src || '')) post(frame, { event: 'command', func: 'playVideo', args: '' });
    flashGlyph(slot, 'play');
  }
  function togglePlay(slot) {
    if (!slot) return;
    var video = $('video', slot);
    var frame = $('iframe', slot);
    var paused = slot.getAttribute('data-paused') === '1' || slot.getAttribute('data-hold') === '1' || (video && video.paused) || slot.getAttribute('data-live') !== '1';
    if (paused) playSlot(slot);
    else pauseSlot(slot, true);
  }
  function controllable(slot) {
    if (!slot) return false;
    if ($('video', slot)) return true;
    var frame = $('iframe', slot);
    return !!(frame && /youtube/.test(frame.src || ''));
  }
  function syncMute(slot) {
    if (!slot) return;
    var btn = $('.mutebtn', slot);
    var video = $('video', slot);
    var frame = $('iframe', slot);
    if (!controllable(slot)) { if (btn) btn.hidden = true; return; }
    var want = wantSound() && gestureSeen;
    if (video) {
      video.muted = !want;
      paintMute(btn, want ? 'sound' : (wantSound() ? 'tap' : 'muted'));
    } else if (frame && /youtube/.test(frame.src || '')) {
      post(frame, { event: 'command', func: want ? 'unMute' : 'mute', args: '' });
      paintMute(btn, want ? 'sound' : 'muted');
    }
  }
  function tryPlay(video, slot) {
    var want = wantSound() && gestureSeen;
    video.muted = !want;
    paintMute($('.mutebtn', slot), want ? 'sound' : (wantSound() ? 'tap' : 'muted'));
    bindEnded(video);
    bindScrub(slot);
    var started = video.play();
    if (started && started.then) started.then(function () {
      if (!video.muted) paintMute($('.mutebtn', slot), 'sound');
    }).catch(function () {
      if (!video.muted) {
        video.muted = true;
        paintMute($('.mutebtn', slot), 'tap');
      }
    });
    return started;
  }
  function liftMute(slot) {
    var btn = $('.mutebtn', slot);
    if (btn) slot.appendChild(btn);
  }
  function setSound(on) {
    gestureSeen = true;
    rememberSound(on);
    $$('.vslot').forEach(function (slot) {
      var video = $('video', slot);
      var frame = $('iframe', slot);
      var btn = $('.mutebtn', slot);
      if (video) {
        video.muted = !on;
        if (on) { var p = video.play(); if (p && p.catch) p.catch(function () { video.muted = true; paintMute(btn, 'tap'); }); }
        paintMute(btn, video.muted ? 'muted' : 'sound');
      } else if (frame && /youtube/.test(frame.src || '')) {
        post(frame, { event: 'command', func: on ? 'unMute' : 'mute', args: '' });
        if (on) post(frame, { event: 'command', func: 'playVideo', args: '' });
        paintMute(btn, on ? 'sound' : 'muted');
      } else if (btn) btn.hidden = true;
    });
    if (on && window.STEUK_FM_PAUSE) window.STEUK_FM_PAUSE();
    if (!on && window.STEUK_FM_RESUME) window.STEUK_FM_RESUME();
  }
  function unmute(slot) { setSound(true); if (slot) markPlaying(slot); }
  function teardown(slot) {
    if (!slot) return;
    clearTimeout(slot._xTimer);
    $$('video', slot).forEach(function (v) { try { v.pause(); } catch (e) {} if (v.classList.contains('is-x')) { v.removeAttribute('src'); v.load(); v.remove(); } });
    $$('iframe', slot).forEach(function (f) {
      if (/youtube/.test(f.src || '')) post(f, { event: 'command', func: 'pauseVideo', args: '' });
      f.remove();
    });
    var facade = $('.facade', slot); if (facade) facade.hidden = false;
    var rec = $('.rec', slot); if (rec) rec.hidden = true;
    slot.classList.remove('is-live', 'is-on');
    slot.removeAttribute('data-live');
    slot.removeAttribute('data-xfb');
  }
  function liveSlots() { return $$('.vslot').filter(function (s) { return s.getAttribute('data-live') === '1' && s.querySelector('iframe, video.is-x, video'); }); }
  function trim(keep) {
    var slots = liveSlots().sort(function (a, b) { return (+a.getAttribute('data-at') || 0) - (+b.getAttribute('data-at') || 0); });
    while (slots.length > 4) {
      var victim = slots.filter(function (s) { return keep.indexOf(s) === -1; })[0] || slots[0];
      teardown(victim);
      slots = liveSlots();
    }
  }
  function fallbackX(slot) {
    if (slot.getAttribute('data-xfb') === '1') return;
    slot.setAttribute('data-xfb', '1');
    clearTimeout(slot._xTimer);
    clearTimeout(slot._xErr);
    $$('video.is-x', slot).forEach(function (v) { try { v.removeAttribute('src'); v.load(); } catch (e) {} v.remove(); });
    $$('iframe', slot).forEach(function (f) { if (/twitter|platform\.x/.test(f.src || '')) f.remove(); });
    var facade = $('.facade', slot);
    if (facade) facade.hidden = false;
    var mute = $('.mutebtn', slot); if (mute) mute.hidden = true;
    slot.classList.remove('is-on', 'is-live');
    slot.removeAttribute('data-live');
  }
  function mount(slot, why) {
    if (!slot || document.body.classList.contains('no-videos')) return;
    if (!poolHot && why !== 'tap' && why !== 'pointer' && why !== 'inview' && why !== 'warm') return;
    if (!booted && why !== 'tap' && why !== 'pointer') return;
    var provider = slot.getAttribute('data-provider') || '';
    var auto = slot.getAttribute('data-autoplay') || 'gesture';
    if (slot.getAttribute('data-live') === '1') {
      if (why === 'tap') unmute(slot);
      else if (why === 'inview' || why === 'hover' || why === 'pointer') {
        var video = $('video', slot);
        if (video && video.paused) { var p = video.play(); if (p && p.catch) p.catch(function () {}); }
        var frame = $('iframe', slot);
        if (frame && /youtube/.test(frame.src || '')) post(frame, { event: 'command', func: 'playVideo', args: '' });
      }
      return;
    }
    if ((why === 'hover' || why === 'inview' || why === 'warm') && auto !== 'muted' && provider !== 'x') return;
    if (!slot.getAttribute('data-t0')) slot.setAttribute('data-t0', String(performance.now()));
    if (why === 'tap' || why === 'pointer') slot.setAttribute('data-taps', String((+(slot.getAttribute('data-taps') || 0)) + 1));
    if (provider === 'file') {
      var file = $('video', slot);
      if (!file) return;
      file.playsInline = true;
      file.setAttribute('playsinline', '');
      file.controls = false;
      file.addEventListener('loadedmetadata', function () { fitRatio(slot, file.videoWidth, file.videoHeight); });
      file.muted = !(wantSound() && gestureSeen);
      file.addEventListener('playing', function () { markPlaying(slot); });
      slot.setAttribute('data-live', '1'); slot.setAttribute('data-at', String(Date.now()));
      slot.classList.add('is-live');
      liftMute(slot);
      tryPlay(file, slot);
      if (why === 'tap' && wantSound()) setSound(true);
      return;
    }
    if (provider === 'x') {
      var fileUrl = xFile(slot);
      if (!fileUrl) { fallbackX(slot); trim([slot]); return; }
      var video = document.createElement('video');
      video.className = 'is-x';
      video.muted = true; video.defaultMuted = true; video.autoplay = false; video.playsInline = true; video.preload = why === 'warm' ? 'metadata' : 'auto'; video.controls = false;
      video.setAttribute('muted', ''); video.setAttribute('playsinline', ''); video.setAttribute('webkit-playsinline', '');
      video.referrerPolicy = 'no-referrer';
      video.setAttribute('referrerpolicy', 'no-referrer');
      video.addEventListener('loadedmetadata', function () { fitRatio(slot, video.videoWidth, video.videoHeight); });
      video.src = fileUrl;
      video.addEventListener('playing', function () { clearTimeout(slot._xTimer); slot._xOk = 1; markPlaying(slot); });
      video.addEventListener('error', function () {
        clearTimeout(slot._xErr);
        slot._xErr = setTimeout(function () {
          if (slot._xOk || slot.classList.contains('is-on') || video.readyState >= 2) return;
          fallbackX(slot);
        }, 900);
      });
      slot._xTimer = setTimeout(function () { if (!slot._xOk && !slot.classList.contains('is-on')) fallbackX(slot); }, 5000);
      slot.setAttribute('data-live', '1'); slot.setAttribute('data-at', String(Date.now()));
      slot.classList.add('is-live');
      slot.appendChild(video);
      liftMute(slot);
      if (why !== 'warm') tryPlay(video, slot);
      else syncMute(slot);
      trim([slot]);
      return;
    }
    var frame = document.createElement('iframe');
    frame.setAttribute('allow', 'autoplay; encrypted-media; picture-in-picture; fullscreen');
    frame.setAttribute('allowfullscreen', '');
    frame.title = slot.getAttribute('data-title') || 'Video';
    frame.src = playSrc(slot, why !== 'warm' && auto === 'muted');
    if (provider === 'youtube') frame.addEventListener('load', function () {
      post(frame, { event: 'listening', id: 1 });
      post(frame, { event: 'command', func: 'addEventListener', args: ['onStateChange'] });
    });
    if (why !== 'warm') setTimeout(function () { if (slot.getAttribute('data-live') === '1' && !slot.classList.contains('is-on')) markPlaying(slot); }, 1800);
    liftMute(slot);
    syncMute(slot);
    var facade = $('.facade', slot); if (facade && why !== 'warm') facade.hidden = true;
    slot.appendChild(frame);
    slot.setAttribute('data-live', '1'); slot.setAttribute('data-at', String(Date.now()));
    slot.classList.add('is-live');
    if (why === 'tap') slot.setAttribute('data-engaged', '1');
    trim([slot]);
  }
  function ratio(el) {
    var r = el.getBoundingClientRect();
    if (r.height < 2) return 0;
    var top = Math.max(r.top, 0), bot = Math.min(r.bottom, window.innerHeight || 0);
    return Math.max(0, bot - top) / r.height;
  }
  var userScrolled = false;
  function saveDataOn() { try { return !!(navigator.connection && navigator.connection.saveData); } catch (e) { return false; } }
  function canScrollPlay() {
    if (reduced() || saveDataOn()) return false;
    if (userScrolled) return true;
    return !!document.querySelector('[data-watch]') && poolHot;
  }
  function schedule() {
    var slots = $$('.vslot').filter(function (s) { return !s.closest('[hidden]') && !s.closest('#reel'); });
    slots.forEach(function (s) { if (ratio(s) < 0.15) s.removeAttribute('data-hold'); });
    var best = null, br = 0, idx = -1, bestDist = 1e9;
    slots.forEach(function (s, i) {
      var r = ratio(s);
      var box = s.getBoundingClientRect();
      var dist = Math.abs((box.top + box.bottom) / 2 - ((window.innerHeight || 0) / 2));
      if (r > br + 0.02 || (r > 0 && Math.abs(r - br) <= 0.02 && dist < bestDist)) {
        br = r; best = s; idx = i; bestDist = dist;
      }
    });
    slots.forEach(function (s) {
      var r = ratio(s);
      if (s === best && br >= 0.6 && s.getAttribute('data-hold') !== '1') return;
      if (r >= 0.6) return;
      var video = $('video', s);
      if (video && !video.paused) { try { video.pause(); } catch (e) {} }
      var frame = $('iframe', s);
      if (frame && /youtube/.test(frame.src || '')) post(frame, { event: 'command', func: 'pauseVideo', args: '' });
    });
    if (!canScrollPlay()) return;
    if (best && br >= 0.6 && best.getAttribute('data-hold') !== '1') mount(best, 'inview');
    if (userScrolled && best && slots[idx + 1] && slots[idx + 1].getAttribute('data-live') !== '1') mount(slots[idx + 1], 'warm');
  }
  function consider() { schedule(); }
  document.addEventListener('pointerdown', function (ev) {
    if (!gestureSeen && wantSound() && !ev.target.closest('.mutebtn')) {
      gestureSeen = true;
      setSound(true);
    }
    var slot = ev.target.closest('.vslot');
    if (!slot || ev.target.closest('.mutebtn, .srcbadge, a, .moreb, .stage-nav')) return;
    slot.setAttribute('data-arm', String(Date.now()));
    mount(slot, 'pointer');
  }, { passive: true });
  document.addEventListener('click', function (ev) {
    var mute = ev.target.closest('.mutebtn');
    if (mute) {
      ev.preventDefault();
      ev.stopPropagation();
      if (ev.stopImmediatePropagation) ev.stopImmediatePropagation();
      var slot = mute.closest('.vslot');
      if (slot && !controllable(slot) && !$('video', slot)) {
        if (slot.getAttribute('data-live') !== '1') mount(slot, 'tap');
      }
      setSound(!wantSound());
      return;
    }
    var facade = ev.target.closest('.facade');
    var slot = ev.target.closest('.vslot');
    if (!slot) return;
    if (facade) {
      ev.preventDefault();
      if (Date.now() - (+slot.getAttribute('data-arm') || 0) < 700) return;
      mount(slot, 'tap');
      return;
    }
    if (slot.getAttribute('data-provider') === 'file' && ev.target.closest('video')) return;
  });
  window.addEventListener('scroll', function () { userScrolled = true; schedule(); }, { passive: true });
  var peekTimer = 0;
  document.addEventListener('pointerover', function (ev) {
    if (!finePointer() || reduced() || saveDataOn()) return;
    var a = ev.target.closest('#related-feed a.rel');
    if (!a) return;
    clearTimeout(peekTimer);
    peekTimer = setTimeout(function () {
      a.classList.add('is-peek');
      var href = a.getAttribute('href');
      if (!href || a.querySelector('.peekvid')) return;
      fetch(href).then(function (r) { return r.text(); }).then(function (html) {
        if (!a.classList.contains('is-peek')) return;
        var m = /data-xsrc="([^"]+)"/.exec(html);
        var still = a.querySelector('.rel-still');
        if (!m || !still) return;
        var v = document.createElement('video');
        v.className = 'peekvid'; v.muted = true; v.defaultMuted = true; v.playsInline = true; v.controls = false;
        v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.setAttribute('webkit-playsinline', '');
        v.src = m[1].replace(/&amp;/g, '&');
        still.appendChild(v);
        var p = v.play(); if (p && p.catch) p.catch(function () {});
      }).catch(function () {});
    }, 220);
  });
  document.addEventListener('pointerout', function (ev) {
    var a = ev.target.closest('#related-feed a.rel');
    if (!a || a.contains(ev.relatedTarget)) return;
    clearTimeout(peekTimer);
    a.classList.remove('is-peek');
    $$('.peekvid', a).forEach(function (v) { try { v.pause(); } catch (e) {} v.remove(); });
  });
  var press = null;
  document.addEventListener('pointerdown', function (ev) {
    var hit = ev.target.closest('.hit');
    if (!hit || ev.target.closest('.mutebtn, .scrub, .stage-nav')) return;
    press = { x: ev.clientX, y: ev.clientY, id: ev.pointerId };
  }, true);
  document.addEventListener('pointerup', function (ev) {
    if (!press || ev.pointerId !== press.id) return;
    var dx = ev.clientX - press.x, dy = ev.clientY - press.y;
    var hit = ev.target.closest('.hit');
    press = null;
    if (!hit || ev.target.closest('.mutebtn, .scrub, .stage-nav')) return;
    if (Math.hypot(dx, dy) > 12) return;
    ev.preventDefault();
    ev.stopPropagation();
    togglePlay(hit.closest('.vslot'));
  }, true);
  document.addEventListener('click', function (ev) {
    if (ev.target.closest('.hit')) { ev.preventDefault(); ev.stopPropagation(); }
    var rel = ev.target.closest('#related-feed a.rel, .upnext a');
    if (!rel || !document.querySelector('[data-watch]')) return;
    if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button) return;
    ev.preventDefault();
    softWatch(rel.getAttribute('href'), true);
  }, true);
  document.addEventListener('dblclick', function (ev) {
    if (ev.target.closest('.hit, .vslot')) ev.preventDefault();
  }, true);
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function () { schedule(); }, { rootMargin: '480px 0px', threshold: [0, 0.6, 1] });
    $$('.vslot').forEach(function (s) { io.observe(s); });
    window.STEUK_OBSERVE = function (root) { $$('.vslot', root).forEach(function (s) { io.observe(s); }); };
  }
  document.addEventListener('visibilitychange', function () { if (document.hidden) $$('.vslot[data-live="1"]').forEach(function (s) { var v = $('video', s); if (v) { try { v.pause(); } catch (e) {} } }); });

  var pages = [
    ['P100', 'Latest', 'index.html'], ['P150', 'Live', 'live.html'], ['P200', 'Videos', 'videos.html'], ['P300', 'Map', 'map.html'],
    ['P400', 'Stats', 'stats.html'], ['P500', 'Cases', 'cases.html'], ['P600', 'Method', 'methodology.html'],
    ['P700', 'Articles', 'articles/index.html'], ['P720', 'Two-tier', 'two-tier/index.html'],
    ['P000', 'Test card', 'p000.html']
  ];
  var pal = $('#palette'), pq = $('#palette-q'), pl = $('#palette-list'), psel = 0;
  function openPal() { if (!pal) return; pal.hidden = false; psel = 0; renderPal(); if (pq) pq.focus(); }
  function closePal() { if (!pal) return; pal.hidden = true; }
  function palItems(q) {
    q = (q || '').trim().toLowerCase();
    var items = [];
    pages.forEach(function (p) { if (!q || p[0].toLowerCase().indexOf(q) !== -1 || p[1].toLowerCase().indexOf(q) !== -1 || q === 'test card' && p[0] === 'P000') items.push({ href: ROOT + p[2], code: p[0], label: p[1] }); });
    if (/^[a-z]{1,2}\d[a-z\d]?\s*\d[a-z]{2}$/i.test(q)) items.unshift({ href: ROOT + 'map.html?pc=' + encodeURIComponent(q.toUpperCase()), code: 'P300', label: 'Postcode ' + q.toUpperCase() });
    if (/^\d{4}-\d{2}-\d{2}$/.test(q)) items.unshift({ href: ROOT + 'days/' + q + '.html', code: q, label: 'Day ' + q });
    if (/^\d{4}-\d{2}$/.test(q)) items.unshift({ href: ROOT + 'months/' + q + '.html', code: q, label: 'Month ' + q });
    Object.keys(CAT).forEach(function (k) { if (q && (k.indexOf(q) !== -1 || CAT[k].toLowerCase().indexOf(q) !== -1)) items.push({ href: ROOT + 'index.html?cat=' + encodeURIComponent(k), code: 'CAT', label: CAT[k] }); });
    var regions = {};
    ROWS.forEach(function (r) { if (r.r) regions[r.r] = 1; if (q && r.l && r.l.toLowerCase().indexOf(q) !== -1) regions[r.l] = r.r; });
    Object.keys(regions).forEach(function (name) { if (!q || name.toLowerCase().indexOf(q) !== -1) items.push({ href: ROOT + 'index.html?region=' + encodeURIComponent(regions[name] === 1 ? name : regions[name]) + (regions[name] === 1 ? '' : '&q=' + encodeURIComponent(name)), code: 'MAP', label: name }); });
    THREADS.forEach(function (t) { if (q && (t.title || '').toLowerCase().indexOf(q) === -1 && t.id.indexOf(q) === -1) return; if (q) items.push({ href: ROOT + 'cases.html#' + t.id, code: 'CASE', label: t.title }); });
    if (q.length > 1) {
      ROWS.forEach(function (r) {
        if (items.length > 14) return;
        var hay = (r.t + ' ' + r.l + ' ' + r.r + ' ' + (CAT[r.c] || '') + ' ' + (r.k || '')).toLowerCase();
        if (hay.indexOf(q) !== -1) items.push({ href: storyURL(r.i), code: r.d, label: r.t });
      });
    }
    var seen = {};
    items = items.filter(function (it) { var k = (it.href || it.field) + it.label; if (seen[k]) return false; seen[k] = 1; return true; }).slice(0, 9);
    if (!q || /^(f|fi|fie|fiel|field|sky|c|ca|cal|calm|s|st|sta|stan|stand|standa|standar|standard|m|ma|mad|madd|intensity)$/.test(q)) {
      [{ field: 'calm', code: 'CALM', label: 'Field: Calm' }, { field: 'standard', code: 'STD', label: 'Field: Standard' }, { field: 'madd', code: 'MADD', label: 'Field: Madd' }].forEach(function (row) {
        if (!q || row.field.indexOf(q) === 0 || q === 'field' || q === 'sky' || q === 'intensity' || (q === 'f' || q === 'fi' || q === 'fie' || q === 'fiel')) items.push(row);
      });
    }
    return items.slice(0, 12);
  }
  function setField(choice) {
    try { localStorage.setItem(FIELD_KEY, choice); } catch (e) {}
    applyField(choice);
    toast(choice === 'madd' ? 'Madd engaged. Hold the rail.' : choice === 'calm' ? 'Sky set to calm.' : 'Standard night shift.');
  }
  function renderPal() {
    if (!pl) return;
    var items = palItems(pq ? pq.value : '');
    if (psel >= items.length) psel = 0;
    pl.innerHTML = items.map(function (it, i) {
      if (it.field) return '<li><button type="button" role="option" data-field-set="' + esc(it.field) + '" aria-selected="' + (i === psel) + '"><span>' + esc(it.label) + '</span><b>' + esc(it.code) + '</b></button></li>';
      return '<li><a role="option" href="' + esc(it.href) + '" aria-selected="' + (i === psel) + '"><span>' + esc(it.label) + '</span><b>' + esc(it.code) + '</b></a></li>';
    }).join('') || '<li><span style="display:block;padding:12px">Nothing on that frequency.</span></li>';
  }
  var pbtn = $('#palette-btn'); if (pbtn) pbtn.addEventListener('click', openPal);
  if (pq) pq.addEventListener('input', function () { psel = 0; renderPal(); });
  document.addEventListener('keydown', function (ev) {
    if ((ev.metaKey || ev.ctrlKey) && (ev.key === 'k' || ev.key === 'K')) { ev.preventDefault(); if (pal && pal.hidden) openPal(); else closePal(); return; }
    if (ev.key === '/' && !ev.target.closest('input, textarea') && pal && pal.hidden) { ev.preventDefault(); openPal(); return; }
    if (!pal || pal.hidden) return;
    var links = $$('[role="option"]', pl);
    if (ev.key === 'Escape') { ev.preventDefault(); closePal(); pbtn && pbtn.focus(); }
    if (ev.key === 'ArrowDown') { ev.preventDefault(); psel = Math.min(links.length - 1, psel + 1); renderPal(); }
    if (ev.key === 'ArrowUp') { ev.preventDefault(); psel = Math.max(0, psel - 1); renderPal(); }
    if (ev.key === 'Enter' && links[psel]) {
      ev.preventDefault();
      var act = links[psel].getAttribute('data-field-set');
      if (act) { setField(act); closePal(); return; }
      location.href = links[psel].href;
    }
  });
  if (pal) pal.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-field-set]');
    if (b) { ev.preventDefault(); setField(b.getAttribute('data-field-set')); closePal(); return; }
    if (ev.target === pal) closePal();
  });

  function countsFor(rows) {
    var c = {};
    rows.forEach(function (r) { if (r.r && r.r !== 'UK-wide / unspecified') c[r.r] = (c[r.r] || 0) + 1; });
    return c;
  }
  function paintMap(svg, counts, active, pulseRegions) {
    if (!svg) return;
    svg.querySelectorAll('g.region').forEach(function (g) {
      var name = g.getAttribute('data-region');
      var n = counts[name] || 0;
      var level = n >= 40 ? 5 : n >= 20 ? 4 : n >= 8 ? 3 : n >= 3 ? 2 : n > 0 ? 1 : 0;
      g.setAttribute('data-heat', String(level));
      g.classList.toggle('pulse', !!(pulseRegions && pulseRegions[name]));
      g.setAttribute('aria-pressed', String(!!active && name === active));
      g.setAttribute('aria-label', name + ', ' + n + (n === 1 ? ' report' : ' reports'));
    });
  }
  function bindMap(svg, onPick) {
    if (!svg || svg.getAttribute('data-bound')) return;
    svg.setAttribute('data-bound', '1');
    svg.addEventListener('click', function (ev) { var g = ev.target.closest('g.region'); if (g) onPick(g.getAttribute('data-region')); });
    svg.addEventListener('keydown', function (ev) { var g = ev.target.closest('g.region'); if (!g) return; if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); onPick(g.getAttribute('data-region')); } });
  }

  var feed = $('#feed');
  if (feed && ROWS.length) {
    var heroId = ($('#hero') && $('#hero').getAttribute('data-id')) || '';
    var st = { q: '', cat: '', region: '', tier: '', from: '', to: '', video: false, tab: 'latest', plat: '' };
    var params = new URLSearchParams(location.search);
    ['q', 'cat', 'region', 'tier', 'from', 'to', 'tab', 'plat'].forEach(function (k) { if (params.get(k)) st[k] = params.get(k); });
    if (params.get('video') === '1') st.video = true;
    function writeURL() {
      var p = new URLSearchParams();
      ['q', 'cat', 'region', 'tier', 'from', 'to', 'plat'].forEach(function (k) { if (st[k]) p.set(k, st[k]); });
      if (st.video && MODE !== 'videos') p.set('video', '1');
      if (st.tab && st.tab !== 'latest') p.set('tab', st.tab);
      var s = p.toString();
      history.replaceState(null, '', location.pathname + (s ? '?' + s : ''));
    }
    function filtered() {
      return ROWS.filter(function (r) {
        if (MODE === 'live') { if (!r.e && !r.x) return false; if (st.plat && r.m !== st.plat) return false; }
        else if (MODE === 'videos') { if (!r.e) return false; }
        else if (r.o) return false;
        if (st.video && !r.x) return false;
        if (st.tab === 'fresh' && r.g !== 'Breaking' && r.g !== 'Fresh') return false;
        if (st.tab === 'convicted' && r.g !== 'Convicted') return false;
        if (st.tab === 'saved' && savedList().indexOf(r.i) === -1) return false;
        if (st.tier && r.v !== st.tier) return false;
        if (st.cat && r.c !== st.cat) return false;
        if (st.region && r.r !== st.region) return false;
        if (st.from && r.d < st.from) return false;
        if (st.to && r.d > st.to) return false;
        if (st.q) {
          if (heroId && r.i === heroId && MODE === 'feed' && !st.q && !st.cat && !st.region && !st.tier && !st.from && !st.to && !st.video && st.tab === 'latest' && !st.plat) return false;
          var hay = (r.t + ' ' + r.l + ' ' + r.r + ' ' + r.n + ' ' + (r.f || '') + ' ' + (CAT[r.c] || '') + ' ' + (r.k || '') + ' ' + r.d).toLowerCase();
          var parts = st.q.toLowerCase().split(/\s+/);
          for (var i = 0; i < parts.length; i++) if (parts[i] && hay.indexOf(parts[i]) === -1) return false;
        }
        return true;
      });
    }
    var SHARDS = {}, STORE = {};
    function loadShard(m) {
      if (!SHARDS[m]) SHARDS[m] = fetch(withVersion(ROOT + 'data/incidents/' + m + '.json')).then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); }).then(function (j) { j.incidents.forEach(function (x) { STORE[x.id] = x; }); return j; }).catch(function (e) { delete SHARDS[m]; throw e; });
      return SHARDS[m];
    }
    function tierName(s) { return s.videos_only ? 'Tier 3 social video' : (TIER[s.verification_tier] || ''); }
    var PLAT = {x:'X', youtube:'YouTube', reddit:'Reddit', tiktok:'TikTok', police:'Police', vimeo:'Vimeo', dailymotion:'Dailymotion', streamable:'Streamable', instagram:'Instagram', facebook:'Facebook', mynewsdesk:'Police', file:'Police', iframe:'Player'};
    function platCode(s) {
      var v = (s.videos || []).filter(function (x) { return x.embeddable && !x.unavailable; })[0] || (s.videos || [])[0];
      if (!v) return '';
      var p = v.provider || '';
      return (p === 'file' || p === 'mynewsdesk') ? 'police' : p;
    }
    function ago(iso) {
      var t = Date.parse(iso); if (!t) return '';
      var s = Math.max(0, (Date.now() - t) / 1000);
      if (s < 3600) return Math.max(1, Math.round(s / 60)) + ' min ago';
      if (s < 86400) return Math.round(s / 3600) + 'h ago';
      return Math.round(s / 86400) + 'd ago';
    }
    function paintAgo() { $$('time[data-posted]').forEach(function (n) { var label = ago(n.getAttribute('data-posted')); if (label) n.textContent = label; }); }
    function facadeHTML(v, s) {
      if (!v || v.unavailable || !v.embeddable) return v && v.url ? '<a class="vidout" href="' + esc(v.url) + '" rel="noopener" target="_blank">Watch at source</a>' : '';
      var provider = v.provider || 'iframe';
      var auto = (provider === 'youtube' || provider === 'vimeo' || provider === 'dailymotion' || provider === 'streamable' || provider === 'file') ? 'muted' : 'gesture';
      var when = s.posted_at || s.date || '';
      var xm = (v.url && /(?:x|twitter)\.com\/([^/]+)\/status\/(\d+)/.exec(v.url));
      var handle = xm ? xm[1] : '';
      var xid = xm ? xm[2] : '';
      var xsrc = (window.STEUK_X && xid && STEUK_X[xid]) || '';
      var ym = /(?:embed\/|v=|youtu\.be\/)([\w-]{11})/.exec((v.embed_url || '') + ' ' + (v.url || ''));
      var yid = ym ? ym[1] : '';
      var bug = handle ? '@' + handle : ((s.sources && s.sources[0] && s.sources[0].publisher) || provider);
      var poster = v.poster ? '<img class="poster" src="' + esc(ROOT + v.poster) + '" alt="" loading="lazy" decoding="async">' : '<span class="nopic">NO SIGNAL</span>';
      var overlay = '<span class="cctv" aria-hidden="true"><span class="ts">' + esc(fmtWhen(when)) + '</span><span class="bug">' + esc(s.location || s.region || '') + '</span><span class="bug2">' + esc(bug) + '</span></span>';
      var pov = '<div class="pov"><a class="srcbadge" href="' + esc(v.url || '') + '" rel="noopener" target="_blank">' + esc(PLAT[provider] || provider) + '</a><p class="pov-title">' + esc(v.title || s.title) + '</p></div>';
      var mute = '<button type="button" class="mutebtn" aria-pressed="true" aria-label="Muted"><svg class="ico ico-muted" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="M4 9h3.5L12 5v14l-4.5-4H4z"/><path d="M16 9.2l4.6 5.6M20.6 9.2l-4.6 5.6" stroke="currentColor" stroke-width="1.7" fill="none"/></svg><svg class="ico ico-sound" hidden viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="M4 9h3.5L12 5v14l-4.5-4H4z"/><path d="M16 9.2a3.6 3.6 0 0 1 0 5.6M18.4 7a6.4 6.4 0 0 1 0 10" stroke="currentColor" stroke-width="1.7" fill="none"/></svg><span class="mute-label">Muted</span></button>';
      var layer = '<button type="button" class="hit" aria-label="Play or pause"></button><span class="glyph" aria-hidden="true"></span>';
      var extra = (yid ? ' data-yt="' + esc(yid) + '"' : '') + (xid ? ' data-xid="' + esc(xid) + '"' : '') + (xsrc ? ' data-xsrc="' + esc(xsrc) + '"' : '');
      var dim = /\/(\d+)x(\d+)\//.exec(xsrc || v.embed_url || v.url || '');
      var ar = dim ? ' style="--ar:' + ((+dim[1]) / (+dim[2])).toFixed(4) + '"' : '';
      if (provider === 'file' && (v.embed_url || v.url)) return '<div class="vslot is-file" data-provider="file" data-autoplay="muted" data-title="' + esc(v.title || s.title) + '"' + ar + '><video class="is-filevid" playsinline webkit-playsinline muted preload="metadata" ' + (v.poster ? 'poster="' + esc(ROOT + v.poster) + '" ' : '') + '><source src="' + esc(v.embed_url || v.url) + '" type="video/mp4"></video>' + overlay + layer + mute + pov + '<span class="rec" hidden>REC</span></div>';
      return '<div class="vslot" data-provider="' + esc(provider) + '" data-autoplay="' + auto + '" data-src="' + esc(v.embed_url || v.url || '') + '" data-page="' + esc(v.url || '') + '" data-title="' + esc(v.title || s.title) + '"' + extra + ar + '><button type="button" class="facade" aria-label="Play video: ' + esc(v.title || s.title) + '">' + poster + '<span class="play" aria-hidden="true">▶</span>' + overlay + '</button>' + layer + mute + pov + '<span class="rec" hidden>REC</span></div>';
    }
    function cardHTML(s) {
      var href = ROOT + 'stories/' + encodeURIComponent(s.id) + '.html';
      var emb = (s.videos || []).filter(function (v) { return v.embeddable && !v.unavailable; })[0];
      var tier = tierName(s);
      var src = (s.sources || [])[0] || {};
      var posted = s.posted_at || '';
      var when = posted || s.date;
      var badge = '';
      if (MODE === 'live') {
        var code = platCode(s);
        if (code) badge = '<span class="plat plat-' + esc(code) + '">' + esc(PLAT[code] || code) + '</span>';
      }
      var bug = '<p class="bugrow"><span class="stag st-' + esc(s.stage_tag || 'Fresh') + '">' + esc(s.stage_tag || 'Fresh') + '</span>' + badge + '<span class="tier">' + esc(tier) + '</span><span class="where">' + esc(s.location || s.region || '') + '</span><time datetime="' + esc(when) + '"' + (posted ? ' data-posted="' + esc(posted) + '"' : '') + '>' + esc(posted ? ago(posted) : s.date) + '</time></p>';
      var actions = '<div class="actions"><a class="open" href="' + href + '">Open</a><button type="button" data-save="' + esc(s.id) + '" aria-pressed="' + isSaved(s.id) + '">' + (isSaved(s.id) ? 'Saved' : 'Save') + '</button><button type="button" data-share="' + esc(s.id) + '" data-title="' + esc(s.title) + '">Share</button><button type="button" data-card="' + esc(s.id) + '" data-title="' + esc(s.title) + '">Card</button></div>';
      var source = '<p class="fine">Source: ' + esc(src.publisher || '') + '</p>';
      var media = facadeHTML(emb, s);
      if (emb && (MODE === 'feed' || MODE === 'videos' || MODE === 'live')) {
        return '<article class="story snap" data-id="' + esc(s.id) + '" data-region="' + esc(s.region || '') + '"><div class="snap-frame">' + bug + media + '<div class="snap-cap"><h3 class="hed"><a href="' + href + '">' + esc(s.title) + '</a></h3>' + source + '</div></div><div class="snap-rest"><button type="button" class="moreb" aria-expanded="false">Details</button><div class="snap-more" hidden><p class="stand">' + esc(s.summary || '') + '</p>' + actions + '<p class="casechip" data-case-for="' + esc(s.id) + '" hidden></p></div></div></article>';
      }
      return '<article class="story rundown" data-id="' + esc(s.id) + '" data-region="' + esc(s.region || '') + '">' + bug + '<h3 class="hed"><a href="' + href + '">' + esc(s.title) + '</a></h3><p class="stand">' + esc(s.summary || '') + '</p>' + media + '<p class="casechip" data-case-for="' + esc(s.id) + '" hidden></p>' + actions + source + '</article>';
    }
    var list = [], pos = 0, lastDay = '', loading = false, gen = 0;
    var sentinel = $('#sentinel'), statusEl = $('#status');
    function dayCount(d) { var c = 0; for (var i = 0; i < list.length; i++) { if (list[i].d === d) c++; else if (c) break; } return c; }
    function more() {
      if (loading || pos >= list.length) return;
      loading = true; var my = gen, slice = list.slice(pos, pos + 8);
      var months = {}; slice.forEach(function (r) { months[r.d.slice(0, 7)] = 1; });
      Promise.all(Object.keys(months).map(loadShard)).then(function () {
        if (my !== gen) return;
        var html = '';
        slice.forEach(function (r) {
          var s = STORE[r.i]; if (!s) return;
          if (MODE !== 'live' && r.d !== lastDay) { lastDay = r.d; var c = dayCount(r.d); html += '<h2 class="dh" data-d="' + r.d + '"><span>' + esc(fmtLong(r.d)) + '</span><a href="' + ROOT + 'days/' + r.d + '.html">' + c + '</a></h2>'; }
          html += cardHTML(s);
        });
        feed.insertAdjacentHTML('beforeend', html);
        pos += slice.length; loading = false;
        if (window.STEUK_OBSERVE) window.STEUK_OBSERVE(feed);
        paintFollow(); paintAgo();
        if (sentinel) sentinel.innerHTML = pos >= list.length ? '<p class="end">' + (list.length ? 'End of the tube.' : 'Nothing on this frequency.') + '</p>' : '';
        if (pos < list.length && sentinel && sentinel.getBoundingClientRect().top < innerHeight + 800) more();
      }).catch(function () { loading = false; if (sentinel) sentinel.innerHTML = '<p class="end">The tube hiccuped. <button class="btn ghost" id="retry" type="button">Retry the launch</button></p>'; var b = $('#retry'); if (b) b.onclick = more; });
    }
    function activeN() { var n = 0; if (st.q) n++; ['cat', 'region', 'tier', 'from', 'to', 'plat'].forEach(function (k) { if (st[k]) n++; }); if (st.video) n++; if (st.tab !== 'latest') n++; return n; }
    function reset() {
      gen++; loading = false; list = filtered();
      if (MODE === 'live') list.sort(function (a, b) { var ka = a.a || (a.d + 'T12:00:00Z'), kb = b.a || (b.d + 'T12:00:00Z'); return ka < kb ? 1 : ka > kb ? -1 : 0; });
      var have = $$('article.story', feed).map(function (a) { return a.getAttribute('data-id'); });
      var same = !activeN() && have.length && list.slice(0, have.length).every(function (r, i) { return r.i === have[i]; });
      if (!same) { feed.innerHTML = ''; pos = 0; lastDay = ''; }
      else {
        pos = have.length;
        var heads = $$('.dh', feed); lastDay = heads.length ? heads[heads.length - 1].getAttribute('data-d') : '';
      }
      if (statusEl) statusEl.innerHTML = '<span><b>' + list.length.toLocaleString('en-GB') + '</b> ' + (MODE === 'live' ? 'clip' : (MODE === 'videos' ? 'video stor' : 'stor')) + (list.length === 1 ? (MODE === 'live' ? '' : 'y') : (MODE === 'live' ? 's' : 'ies')) + '</span>' + (activeN() ? '<button type="button" class="btn ghost" id="clear2">Clear</button>' : '');
      var c2 = $('#clear2'); if (c2) c2.onclick = clearAll;
      var fb = $('#fcount'); if (fb) fb.textContent = activeN() ? String(activeN()) : '';
      writeURL();
      paintMap($('#filter-map .ledmap') || $('#filter-map'), countsFor(list), st.region, null);
      if (!list.length) { if (sentinel) sentinel.innerHTML = '<p class="end">Nothing matches.</p>'; return; }
      more();
    }
    function setTab(t) { st.tab = t; $$('.tabs [data-tab]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-tab') === t)); }); }
    function clearAll() { st = { q: '', cat: '', region: '', tier: '', from: '', to: '', video: false, tab: 'latest', plat: '' }; sync(); setTab('latest'); reset(); }
    function sync() {
      var q = $('#q'); if (q) q.value = st.q;
      ['cat', 'region', 'tier', 'from', 'to'].forEach(function (k) { var el = $('#f-' + k); if (el) el.value = st[k] || ''; });
      var v = $('#f-video'); if (v) v.checked = !!st.video;
      $$('.plats [data-plat]').forEach(function (b) { b.setAttribute('aria-pressed', String((b.getAttribute('data-plat') || '') === (st.plat || ''))); });
    }
    var qEl = $('#q'), timer;
    if (qEl) qEl.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { st.q = qEl.value.trim(); reset(); }, 80); });
    var fbtn = $('#fbtn'), drawer = $('#drawer');
    if (fbtn && drawer) fbtn.addEventListener('click', function () { drawer.hidden = !drawer.hidden; fbtn.setAttribute('aria-expanded', String(!drawer.hidden)); });
    ['cat', 'region', 'tier', 'from', 'to'].forEach(function (k) { var el = $('#f-' + k); if (el) el.addEventListener('change', function () { st[k] = el.value; reset(); }); });
    var vid = $('#f-video'); if (vid) vid.addEventListener('change', function () { st.video = vid.checked; reset(); });
    var platBar = $('.plats');
    if (platBar) platBar.addEventListener('click', function (ev) { var b = ev.target.closest('[data-plat]'); if (!b) return; st.plat = b.getAttribute('data-plat') || ''; sync(); reset(); });
    paintAgo(); setInterval(paintAgo, 60000);
    $$('.tabs [data-tab]').forEach(function (b) { b.addEventListener('click', function () { setTab(b.getAttribute('data-tab')); reset(); }); });
    var clear = $('#clear'); if (clear) clear.addEventListener('click', clearAll);
    setTab(st.tab); sync();
    bindMap($('#filter-map .ledmap') || $('#filter-map'), function (region) { st.region = st.region === region ? '' : region; sync(); reset(); if (drawer) { drawer.hidden = false; if (fbtn) fbtn.setAttribute('aria-expanded', 'true'); } });
    if ('IntersectionObserver' in window && sentinel) new IntersectionObserver(function (es) { if (es[0].isIntersecting) more(); }, { rootMargin: '800px' }).observe(sentinel);
    window.STEUK_FACADE = facadeHTML;
    window.STEUK_LOAD = loadShard;
    reset();
    var reelBtn = $('#reel-open');
    if (reelBtn) reelBtn.addEventListener('click', openReel);
  }

  function openReel() {
    var reel = $('#reel'); if (!reel) return;
    var scroller = $('#reel-scroller');
      var ids = (typeof list !== 'undefined' && list.length ? list : ROWS).filter(function (r) { return r.e; }).slice(0, 40);
    scroller.innerHTML = '<div class="static" id="static" aria-hidden="true"></div>';
    ids.forEach(function (r) {
      scroller.insertAdjacentHTML('beforeend', '<section class="reel-slide" data-id="' + esc(r.i) + '" data-region="' + esc(r.r || '') + '"><p class="bugrow"><time>' + esc(r.d) + '</time><span>' + esc(r.l || r.r || '') + '</span></p><h2 class="hed">' + esc(r.t) + '</h2><div class="slot-hold"></div><p class="fine"><a href="' + storyURL(r.i) + '">Open story</a></p></section>');
    });
    var mapHold = $('#reel-map');
    var srcSvg = $('#filter-map .ledmap');
    if (mapHold && srcSvg) mapHold.appendChild(srcSvg.cloneNode(true));
    document.body.classList.add('reel-on');
    reel.hidden = false;
    var last = -1;
    function show(i) {
      if (i === last || i < 0) return;
      if (last !== -1 && !reduced()) { var stc = $('#static'); if (stc) { stc.classList.remove('on'); void stc.offsetWidth; stc.classList.add('on'); } }
      last = i;
      var slide = scroller.querySelectorAll('.reel-slide')[i];
      if (!slide) return;
      var region = slide.getAttribute('data-region');
      paintMap($('#reel-map .ledmap'), {}, region, null);
      if (slide.getAttribute('data-ready')) { consider(slide.querySelector('.vslot')); warm(i + 1); return; }
      var row = BY[slide.getAttribute('data-id')];
      if (!row) return;
      loadShardSafe(row.d.slice(0, 7)).then(function () {
        var s = (typeof STORE !== 'undefined' ? STORE : {})[row.i]; if (!s || slide.getAttribute('data-ready')) return;
        var emb = (s.videos || []).filter(function (v) { return v.embeddable && !v.unavailable; })[0];
        var hold = $('.slot-hold', slide);
        if (hold && window.STEUK_FACADE) hold.innerHTML = window.STEUK_FACADE(emb, s);
        slide.setAttribute('data-ready', '1');
        if (window.STEUK_OBSERVE) window.STEUK_OBSERVE(slide);
        consider($('.vslot', slide));
        warm(i + 1);
      });
    }
    function warm(i) {
      var slide = scroller.querySelectorAll('.reel-slide')[i];
      if (!slide) return;
      var row = BY[slide.getAttribute('data-id')]; if (!row) return;
      loadShardSafe(row.d.slice(0, 7)).then(function () {
        var s = STORE[row.i]; if (!s) return;
        var v = (s.videos || []).filter(function (x) { return x.embeddable; })[0];
        if (!v) return;
        var link = document.createElement('link'); link.rel = 'prefetch'; link.href = v.embed_url || v.url || ''; if (link.href) document.head.appendChild(link);
      });
    }
    function indexOf() {
      var slides = scroller.querySelectorAll('.reel-slide'), best = 0, bestR = 0;
      for (var i = 0; i < slides.length; i++) { var r = ratio(slides[i]); if (r > bestR) { bestR = r; best = i; } }
      return best;
    }
    scroller.addEventListener('scroll', function () { show(indexOf()); }, { passive: true });
    show(0);
    var close = $('#reel-close');
    function shut() { document.body.classList.remove('reel-on'); reel.hidden = true; $$('.vslot', reel).forEach(teardown); scroller.innerHTML = ''; }
    if (close) close.onclick = shut;
    document.addEventListener('keydown', function esc(ev) { if (ev.key === 'Escape' && !reel.hidden) { shut(); document.removeEventListener('keydown', esc); } });
  }
  function loadShardSafe(m) {
    if (window.STEUK_LOAD) return window.STEUK_LOAD(m);
    return Promise.resolve();
  }

  var map = $('#map-mount .ledmap') || $('#map-mount');
  if (map && map.classList && map.classList.contains('ledmap') || (map && map.querySelector && map.querySelector('.ledmap'))) {
    var svg = map.classList && map.classList.contains('ledmap') ? map : map.querySelector('.ledmap');
    var replayRows = ROWS.filter(function (r) { return r.r && r.r !== 'UK-wide / unspecified'; });
    var catSel = $('#replay-cat'), monthSel = $('#replay-month'), range = $('#replay-range'), playBtn = $('#replay-play'), dateEl = $('#replay-date'), listEl = $('#map-list');
    var months = [];
    replayRows.forEach(function (r) { var m = r.d.slice(0, 7); if (months.indexOf(m) === -1) months.push(m); });
    months.sort().reverse();
    if (monthSel) monthSel.innerHTML = months.map(function (m) { return '<option value="' + m + '">' + m + '</option>'; }).join('');
    if (catSel && !catSel.options.length) catSel.innerHTML = '<option value="">All categories</option>' + Object.keys(CAT).map(function (k) { return '<option value="' + k + '">' + CAT[k] + '</option>'; }).join('');
    var playing = false, timer = null, cursor = 0, days = [];
    function monthRows() {
      var m = monthSel ? monthSel.value : (months[0] || '');
      var cat = catSel ? catSel.value : '';
      return replayRows.filter(function (r) { return r.d.slice(0, 7) === m && (!cat || r.c === cat); });
    }
    function frame(i) {
      days = [];
      var rows = monthRows();
      rows.forEach(function (r) { if (days.indexOf(r.d) === -1) days.push(r.d); });
      days.sort();
      if (!days.length) { if (dateEl) dateEl.textContent = 'No reports'; if (listEl) listEl.innerHTML = ''; paintMap(svg, {}, '', null); return; }
      if (i < 0) i = 0; if (i >= days.length) i = days.length - 1;
      cursor = i;
      var day = days[i];
      if (range) { range.max = String(days.length - 1); range.value = String(i); }
      if (dateEl) dateEl.textContent = fmtLong(day);
      var upto = rows.filter(function (r) { return r.d <= day; });
      var today = {};
      rows.filter(function (r) { return r.d === day; }).forEach(function (r) { today[r.r] = 1; });
      paintMap(svg, countsFor(upto), '', reduced() ? null : today);
      if (listEl) listEl.innerHTML = '<p class="kicker">' + rows.filter(function (r) { return r.d === day; }).length + ' on this day</p><ul class="pc-list">' + rows.filter(function (r) { return r.d === day; }).slice(0, 12).map(function (r) { return '<li><a href="' + storyURL(r.i) + '">' + esc(r.t) + '</a></li>'; }).join('') + '</ul>';
    }
    function stop() { playing = false; clearTimeout(timer); if (playBtn) playBtn.textContent = 'Play'; }
    function step() {
      if (!playing) return;
      if (cursor >= days.length - 1) { stop(); return; }
      frame(cursor + 1);
      timer = setTimeout(step, 650);
    }
    if (playBtn) playBtn.addEventListener('click', function () { if (playing) { stop(); return; } playing = true; playBtn.textContent = 'Pause'; if (cursor >= days.length - 1) frame(0); step(); });
    if (range) range.addEventListener('input', function () { stop(); frame(+range.value); });
    if (monthSel) monthSel.addEventListener('change', function () { stop(); frame(0); });
    if (catSel) catSel.addEventListener('change', function () { stop(); frame(0); });
    frame(days.length ? days.length - 1 : 0);
    if (monthSel && months[0]) { monthSel.value = months[0]; frame(0); }
    bindMap(svg, function (region) {
      var here = new URL(location.href);
      if (here.searchParams.get('region') === region) here.searchParams.delete('region'); else here.searchParams.set('region', region);
      history.replaceState(null, '', here.pathname + here.search);
      var rows = monthRows().filter(function (r) { return !region || r.r === region || new URL(location.href).searchParams.get('region') === region && r.r === region; });
      paintMap(svg, countsFor(replayRows), new URL(location.href).searchParams.get('region'), null);
      if (listEl) listEl.innerHTML = '<p class="kicker">' + esc(region) + '</p><ul class="pc-list">' + ROWS.filter(function (r) { return r.r === region && !r.o; }).slice(0, 8).map(function (r) { return '<li><a href="' + storyURL(r.i) + '"><b>' + esc(r.d) + '</b> ' + esc(r.t) + '</a></li>'; }).join('') + '</ul><p class="fine"><a href="' + ROOT + 'index.html?region=' + encodeURIComponent(region) + '">Open this region in the feed</a></p>';
    });
    var keys = $('#regionkeys');
    if (keys) {
      var names = []; replayRows.forEach(function (r) { if (names.indexOf(r.r) === -1) names.push(r.r); });
      names.sort();
      keys.innerHTML = names.map(function (n) { return '<button type="button" data-region="' + esc(n) + '">' + esc(n) + '</button>'; }).join('');
      keys.addEventListener('click', function (ev) { var b = ev.target.closest('[data-region]'); if (!b) return; var region = b.getAttribute('data-region'); $$('#regionkeys button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); paintMap(svg, countsFor(replayRows), region, null); location.href = ROOT + 'index.html?region=' + encodeURIComponent(region); });
    }
    var pcForm = $('#postcode');
    if (pcForm) pcForm.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var input = $('#pc'); var out = $('#pc-out'); if (!out) return;
      var pc = (input && input.value || '').trim();
      if (!pc) return;
      out.innerHTML = '<p class="fine">Looking up ' + esc(pc) + '…</p>';
      fetch('https://api.postcodes.io/postcodes/' + encodeURIComponent(pc)).then(function (r) { if (!r.ok) throw new Error('postcode'); return r.json(); }).then(function (j) {
        if (!j || j.status !== 200 || !j.result) throw new Error('postcode');
        var res = j.result;
        var town = res.admin_district || res.parish || '';
        var region = res.region || (res.country === 'Scotland' ? 'Scotland' : res.country === 'Wales' ? 'Wales' : res.country === 'Northern Ireland' ? 'Northern Ireland' : '');
        var matches = ROWS.filter(function (r) {
          if (r.o) return false;
          var loc = (r.l || '').toLowerCase();
          if (town && loc.indexOf(String(town).toLowerCase()) !== -1) return true;
          if (region && r.r === region) return true;
          return false;
        }).slice(0, 8);
        var html = '<p class="kicker">' + esc(res.postcode) + ' · ' + esc([town, region].filter(Boolean).join(', ')) + '</p>';
        html += '<p class="fine">Archive reports matched by town and region, not by street distance.</p><ul class="pc-list">' + (matches.map(function (r) { return '<li><a href="' + storyURL(r.i) + '"><b>' + esc(r.d) + '</b> ' + esc(r.t) + '</a></li>'; }).join('') || '<li>No archive story names this town or region.</li>') + '</ul>';
        html += '<div id="police-box"><p class="fine">Asking data.police.uk…</p></div>';
        out.innerHTML = html;
        var box = $('#police-box');
        fetch('https://data.police.uk/api/crimes-street/all-crime?lat=' + encodeURIComponent(res.latitude) + '&lng=' + encodeURIComponent(res.longitude)).then(function (r) { if (!r.ok) throw new Error('police'); return r.json(); }).then(function (crimes) {
          crimes = crimes || [];
          var month = (crimes[0] && crimes[0].month) || '';
          var tally = {};
          crimes.forEach(function (c) { var k = c.category || 'other'; tally[k] = (tally[k] || 0) + 1; });
          var top = Object.keys(tally).sort(function (a, b) { return tally[b] - tally[a]; }).slice(0, 6);
          var max = top.length ? tally[top[0]] : 1;
          var bars = top.map(function (k) { return '<div><span>' + esc(k.replace(/-/g, ' ')) + ' ' + tally[k] + '</span><i style="width:' + Math.round(100 * tally[k] / max) + '%"></i></div>'; }).join('');
          box.innerHTML = '<p class="kicker">Street-level crime' + (month ? ' · ' + esc(month) : '') + '</p><div class="bars">' + (bars || '<p>No street-level crimes returned for this point.</p>') + '</div><p class="fine">Source: data.police.uk. These are police-recorded crimes near the postcode centroid for the month shown. They are not the same count as this archive.</p>';
          if (!month) return;
          var parts = month.split('-'); var y = +parts[0], m = +parts[1];
          var prev = [];
          for (var n = 1; n <= 5; n++) { var mm = m - n; var yy = y; while (mm <= 0) { mm += 12; yy--; } prev.push(yy + '-' + (mm < 10 ? '0' : '') + mm); }
          Promise.all(prev.map(function (pm) { return fetch('https://data.police.uk/api/crimes-street/all-crime?lat=' + res.latitude + '&lng=' + res.longitude + '&date=' + pm).then(function (r) { return r.ok ? r.json() : []; }).catch(function () { return []; }); })).then(function (sets) {
            var trend = '<p class="fine">Recent months (data.police.uk): ' + esc(month) + ' ' + crimes.length;
            sets.forEach(function (set, idx) { trend += ' · ' + esc(prev[idx]) + ' ' + (set ? set.length : 0); });
            trend += '</p>';
            box.insertAdjacentHTML('beforeend', trend);
          });
        }).catch(function () { box.innerHTML = '<p class="fine">Street-level figures from data.police.uk are unavailable just now. The archive matches above are unaffected.</p>'; });
      }).catch(function () { out.innerHTML = '<p>That postcode could not be resolved. Check it, or try again when you are online.</p>'; });
    });
    var preset = new URLSearchParams(location.search).get('pc');
    if (preset && $('#pc')) { $('#pc').value = preset; pcForm && pcForm.requestSubmit ? pcForm.requestSubmit() : pcForm.dispatchEvent(new Event('submit', { cancelable: true })); }
  }

  var followOnly = $('#following-only');
  if (followOnly) followOnly.addEventListener('click', function () {
    var on = followOnly.getAttribute('aria-pressed') !== 'true';
    followOnly.setAttribute('aria-pressed', String(on));
    $$('#case-list [data-case]').forEach(function (el) { el.hidden = on && !follows()[el.getAttribute('data-case')]; });
  });

  var a2 = $('#a2hs');
  if (a2 && /iphone|ipad/i.test(navigator.userAgent) && !navigator.standalone) {
    try { if (!localStorage.getItem('steuk_a2hs_off')) a2.hidden = false; } catch (e) { a2.hidden = false; }
    a2.addEventListener('click', function () { a2.hidden = true; try { localStorage.setItem('steuk_a2hs_off', '1'); } catch (e) {} });
  }
  if ('serviceWorker' in navigator && location.protocol !== 'file:') {
    navigator.serviceWorker.register(ROOT + 'sw.js').catch(function () {});
  }
  document.addEventListener('pointerdown', function (ev) {
    var a = ev.target.closest('a[data-page]');
    if (!a || a.dataset.warm) return;
    a.dataset.warm = '1';
    var link = document.createElement('link');
    link.rel = 'prefetch'; link.as = 'document'; link.href = a.href;
    document.head.appendChild(link);
  }, { passive: true });
  (function rails() {
    var KEY = 'steuk_rails_v1';
    var root = document.documentElement;
    var SECS = ['near', 'volume', 'now', 'cases', 'outcomes', 'prison', 'related'];
    function read() { try { return JSON.parse(localStorage.getItem(KEY) || 'null') || {}; } catch (e) { return {}; } }
    function write(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }
    function desk() { return document.body.getAttribute('data-mode') !== 'watch'; }
    if (!$('#wing-l')) root.classList.add('no-wing-l');
    if (!$('#wing-r')) root.classList.add('no-wing-r');
    function sync() {
      var lOpen = !root.classList.contains('rail-l-off');
      var rOpen = !root.classList.contains('rail-r-off');
      var phone = window.innerWidth < 1600;
      document.body.classList.toggle('drawer-on', phone && ((lOpen && $('#wing-l')) || (rOpen && $('#wing-r') && desk())));
      var btn = $('#wings-btn');
      if (btn) btn.setAttribute('aria-pressed', lOpen ? 'true' : 'false');
      $$('.sechide').forEach(function (b) {
        var k = b.getAttribute('data-sec');
        var off = root.classList.contains('sec-off-' + k) || (k === 'related' && root.classList.contains('rail-rel-off'));
        b.setAttribute('aria-pressed', off ? 'true' : 'false');
        var leftish = b.classList.contains('sec-l');
        b.textContent = off ? (leftish ? '▶' : '◀') : (leftish ? '◀' : '▶');
        b.setAttribute('aria-label', (off ? 'Show ' : 'Hide ') + (k || 'section'));
      });
    }
    function save() {
      var s = read();
      s.left = !root.classList.contains('rail-l-off');
      s.right = !root.classList.contains('rail-r-off');
      s.related = !root.classList.contains('rail-rel-off');
      s.sec = s.sec || {};
      SECS.forEach(function (k) { s.sec[k] = !root.classList.contains('sec-off-' + k); });
      write(s);
      sync();
    }
    function setRail(which, open) {
      if (which === 'left') root.classList.toggle('rail-l-off', !open);
      if (which === 'right') {
        root.classList.toggle('rail-r-off', !open);
        if (!desk()) root.classList.toggle('rail-rel-off', !open);
      }
      save();
    }
    function toggle(which) {
      if (which === 'left') setRail('left', root.classList.contains('rail-l-off'));
      if (which === 'right') setRail('right', desk() ? root.classList.contains('rail-r-off') : root.classList.contains('rail-rel-off'));
    }
    function theatre() {
      var leftOff = root.classList.contains('no-wing-l') || root.classList.contains('rail-l-off');
      var rightOff = desk()
        ? (root.classList.contains('no-wing-r') || root.classList.contains('rail-r-off'))
        : root.classList.contains('rail-rel-off');
      var hide = !(leftOff && rightOff);
      if (!root.classList.contains('no-wing-l')) root.classList.toggle('rail-l-off', hide);
      if (desk()) { if (!root.classList.contains('no-wing-r')) root.classList.toggle('rail-r-off', hide); }
      else root.classList.toggle('rail-rel-off', hide);
      save();
    }
    document.addEventListener('click', function (ev) {
      var sec = ev.target.closest('.sechide');
      if (sec) {
        var k = sec.getAttribute('data-sec');
        if (k === 'related') {
          var relOff = !root.classList.contains('rail-rel-off');
          root.classList.toggle('rail-rel-off', relOff);
          root.classList.toggle('sec-off-related', relOff);
        } else {
          root.classList.toggle('sec-off-' + k);
          var wing = sec.closest('.wing');
          if (wing) {
            var allOff = true;
            $$('.railsec', wing).forEach(function (s) {
              if (!root.classList.contains('sec-off-' + s.getAttribute('data-sec'))) allOff = false;
            });
            if (allOff) root.classList.toggle(wing.classList.contains('wing-l') ? 'rail-l-off' : 'rail-r-off', true);
          }
        }
        save();
        return;
      }
      var closer = ev.target.closest('.rail-x');
      if (closer) {
        ev.preventDefault();
        ev.stopPropagation();
        var side = closer.getAttribute('data-rail') === 'left' ? 'left' : 'right';
        root.classList.remove(side === 'left' ? 'rail-l-slim' : 'rail-r-slim');
        root.classList.remove('rail-rel-slim');
        setRail(side, false);
        return;
      }
      var tab = ev.target.closest('.showtab');
      if (tab) {
        var rail = tab.getAttribute('data-rail') === 'left' ? 'left' : 'right';
        var offName = rail === 'left' ? 'rail-l-off' : (desk() ? 'rail-r-off' : 'rail-rel-off');
        var slimName = rail === 'left' ? 'rail-l-slim' : (desk() ? 'rail-r-slim' : 'rail-rel-slim');
        var wing = rail === 'left' ? $('#wing-l') : $('#wing-r');
        if (root.classList.contains(offName)) {
          root.classList.remove(offName);
          root.classList.add(slimName);
          if (rail === 'right' && !desk()) root.classList.remove('rail-r-off');
        } else if (root.classList.contains(slimName)) {
          root.classList.remove(slimName);
        } else {
          root.classList.add(offName);
          root.classList.remove(slimName);
          if (rail === 'right' && !desk()) root.classList.add('rail-rel-off');
        }
        if (!root.classList.contains(offName)) {
          if (wing) $$('.railsec', wing).forEach(function (s) { root.classList.remove('sec-off-' + s.getAttribute('data-sec')); });
          if (rail === 'right') root.classList.remove('sec-off-related');
        }
        save();
        return;
      }
      if (ev.target.closest('#wings-btn')) toggle('left');
    });
    document.addEventListener('keydown', function (ev) {
      if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
      if (ev.target.closest('input, textarea, select')) return;
      var pal = $('#palette'), set = $('#settings');
      if ((pal && !pal.hidden) || (set && !set.hidden)) return;
      if (ev.key === '?' ) {
        var keys = $('#keys');
        if (keys) { ev.preventDefault(); keys.hidden = !keys.hidden; }
        return;
      }
      if (ev.key === 'Escape') {
        var keysOpen = $('#keys');
        if (keysOpen && !keysOpen.hidden) { keysOpen.hidden = true; return; }
        root.classList.add('rail-l-off', 'rail-r-off');
        root.classList.remove('rail-l-slim', 'rail-r-slim', 'rail-rel-slim');
        if (!desk()) root.classList.add('rail-rel-off');
        save();
        return;
      }
      if (ev.key === '[') { ev.preventDefault(); root.classList.remove('rail-l-slim'); toggle('left'); }
      else if (ev.key === ']') { ev.preventDefault(); root.classList.remove('rail-r-slim', 'rail-rel-slim'); toggle('right'); }
      else if ((ev.key === 't' || ev.key === 'T') && !document.body.classList.contains('reel-on')) { ev.preventDefault(); root.classList.remove('rail-l-slim', 'rail-r-slim', 'rail-rel-slim'); theatre(); }
    });
    document.addEventListener('pointerdown', function (ev) {
      if (window.innerWidth >= 1600 || !document.body.classList.contains('drawer-on')) return;
      if (ev.target.closest('.wing, .showtab, #wings-btn, .sechide')) return;
      root.classList.add('rail-l-off');
      if (desk()) root.classList.add('rail-r-off');
      save();
    });
    window.addEventListener('resize', function () {
      var s = read();
      if (typeof s.left !== 'boolean') root.classList.toggle('rail-l-off', window.innerWidth < 1600);
      if (typeof s.right !== 'boolean') root.classList.toggle('rail-r-off', window.innerWidth < 1600);
      if (typeof s.related !== 'boolean') root.classList.remove('rail-rel-off');
      sync();
    });
    sync();
    if (document.body.getAttribute('data-mode') === 'watch') prefetchNext();
  })();
  (function parkSearch() {
    var bar = document.querySelector('.sbar');
    var pop = document.getElementById('find-pop');
    var strip = document.querySelector('.strip');
    var tools = document.querySelector('.tools');
    if (!bar || !strip || !tools) return;
    function place() {
      if (window.innerWidth >= 801) {
        strip.insertBefore(bar, strip.querySelector('.fastrow'));
        if (pop) strip.appendChild(pop);
      } else {
        tools.insertBefore(bar, tools.firstChild);
        if (pop) tools.insertBefore(pop, tools.querySelector('.drawer'));
      }
    }
    place();
    window.addEventListener('resize', place);
  })();
  window.STEUK_SOFT = 1;
  function softWatch(href, push) {
    if (!href) return;
    var url = new URL(href, location.href);
    fetch(url.href).then(function (r) { if (!r.ok) throw new Error('nav'); return r.text(); }).then(function (html) {
      var doc = new DOMParser().parseFromString(html, 'text/html');
      var incoming = doc.querySelector('#main');
      var main = document.querySelector('#main');
      if (!incoming || !main) { location.href = url.href; return; }
      $$('#main .vslot').forEach(teardown);
      main.innerHTML = incoming.innerHTML;
      document.title = doc.title;
      if (push) history.pushState({ steuk: 1 }, '', url.pathname + url.search);
      var slot = document.querySelector('#stage .vslot');
      if (slot && window.STEUK_OBSERVE) window.STEUK_OBSERVE(main);
      if (slot) { liftMute(slot); mount(slot, 'inview'); syncMute(slot); bindScrub(slot); }
      if (window.STEUK_FILL_RELATED) window.STEUK_FILL_RELATED();
      prefetchNext();
      window.scrollTo(0, 0);
    }).catch(function () { location.href = url.href; });
  }
  if (document.body.getAttribute('data-mode') === 'watch') {
    try { history.replaceState({ steuk: 1 }, '', location.href); } catch (e) {}
    window.addEventListener('popstate', function () { softWatch(location.href, false); });
  }
  document.addEventListener('click', function (ev) {
    var nav = ev.target.closest('.stage-nav');
    if (!nav || nav.disabled) return;
    var href = nav.getAttribute('data-href');
    if (!href) return;
    ev.preventDefault();
    ev.stopPropagation();
    softWatch(href, true);
  });
  (function watchSwipe() {
    if (!document.querySelector('.watch-first')) return;
    var y0 = 0;
    document.addEventListener('touchstart', function (ev) {
      if (ev.target.closest('.watch-first')) y0 = ev.touches[0].clientY;
    }, { passive: true });
    document.addEventListener('touchend', function (ev) {
      if (!ev.target.closest('.watch-first')) return;
      if (ev.target.closest('.mutebtn, .stage-nav, a, button')) return;
      var dy = y0 - ev.changedTouches[0].clientY;
      var btn = dy > 64 ? document.querySelector('.stage-next') : (dy < -64 ? document.querySelector('.stage-prev') : null);
      if (btn && btn.getAttribute('data-href')) softWatch(btn.getAttribute('data-href'), true);
    }, { passive: true });
  })();
  (function mastScroll() {
    var top = document.querySelector('.chrome-top');
    if (!top) return;
    var last = 0;
    window.addEventListener('scroll', function () {
      var y = window.scrollY || 0;
      document.body.classList.toggle('mast-slim', y > 80);
      if (reduced()) { document.body.classList.remove('mast-away'); last = y; return; }
      var down = y > last + 6 && y > 64;
      var up = y < last - 6;
      if (down) document.body.classList.add('mast-away');
      else if (up || y < 8) document.body.classList.remove('mast-away');
      last = y;
    }, { passive: true });
  })();
  var clocks = 0, brand = $('.brand');
  if (brand) brand.addEventListener('click', function (ev) {
    clocks++; if (clocks >= 7) { ev.preventDefault(); location.href = ROOT + 'p000.html'; }
  });

  document.body.classList.remove('tune');
  var ORIGINS = { youtube: 'https://www.youtube-nocookie.com', x: 'https://platform.x.com', vimeo: 'https://player.vimeo.com', tiktok: 'https://www.tiktok.com', reddit: 'https://www.redditmedia.com', dailymotion: 'https://www.dailymotion.com', streamable: 'https://streamable.com', police: 'https://www.youtube-nocookie.com' };
  var warmed = {};
  function warm(provider) {
    var origin = ORIGINS[provider];
    if (!origin || warmed[origin]) return;
    warmed[origin] = 1;
    var link = document.createElement('link');
    link.rel = 'preconnect'; link.href = origin; link.crossOrigin = 'anonymous';
    document.head.appendChild(link);
  }
  document.addEventListener('pointerover', function (ev) {
    var el = ev.target.closest('.tile, .upnext a, .vslot');
    if (el) warm(el.getAttribute('data-provider'));
  });
  var WATCH_KEY = 'steuk_watch_v1', LATER_KEY = 'steuk_later_v1', AREA_KEY = 'steuk_area_v1', VISIT_KEY = 'steuk_visit_v1', SUB_KEY = 'steuk_subs_v1';
  function readJSON(key, fallback) { try { var v = JSON.parse(localStorage.getItem(key) || ''); return v == null ? fallback : v; } catch (e) { return fallback; } }
  function writeJSON(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {} }
  function stampOf(r) { var t = Date.parse(r.a || (r.d + 'T12:00:00Z')); return isNaN(t) ? 0 : t; }
  function cloneTile(id) {
    var found = document.querySelector('.tile[data-id="' + (window.CSS && CSS.escape ? CSS.escape(id) : id) + '"]');
    if (found) { var copy = found.cloneNode(true); copy.hidden = false; return copy; }
    var r = BY[id]; if (!r) return null;
    var a = document.createElement('a');
    a.className = 'tile'; a.href = storyURL(id); a.setAttribute('data-id', id); a.setAttribute('data-provider', r.m || '');
    a.innerHTML = '<span class="tile-t">' + esc(r.t) + '</span><span class="tile-m">' + esc(r.l || r.r || '') + '</span>';
    return a;
  }
  function paintPips() {
    var watched = readJSON(WATCH_KEY, {});
    $$('.tile').forEach(function (tile) {
      var w = watched[tile.getAttribute('data-id')];
      var pip = $('.pip', tile);
      if (!pip) return;
      pip.hidden = !w;
      pip.classList.toggle('on', !!(w && w.s === 1));
      pip.classList.toggle('done', !!(w && w.s === 2));
    });
  }
  var prevVisit = 0;
  try { prevVisit = +localStorage.getItem(VISIT_KEY) || 0; } catch (e) {}
  window.addEventListener('pagehide', function () { try { localStorage.setItem(VISIT_KEY, String(Date.now())); } catch (e) {} });
  var newRail = $('#shelf-new .rail');
  if (newRail) {
    var note = $('#shelf-new .fine');
    if (!prevVisit) { if (note) note.textContent = 'First docking on this deck. These are the newest clips.'; }
    else {
      var landed = 0;
      $$('.tile', newRail).forEach(function (tile) {
        var r = BY[tile.getAttribute('data-id')];
        var show = !!(r && stampOf(r) > prevVisit);
        tile.hidden = !show;
        if (show) landed++;
      });
      if (note) note.textContent = landed ? (landed + ' landed while you were away. Not a view count.') : 'Nothing new since you last docked.';
    }
  }
  var hold = $('#shelf-continue');
  if (hold) {
    var watched = readJSON(WATCH_KEY, {});
    var ids = Object.keys(watched).filter(function (id) { return watched[id] && watched[id].s === 1; }).sort(function (a, b) { return (watched[b].at || 0) - (watched[a].at || 0); }).slice(0, 10);
    if (ids.length) {
      var rail = $('.rail', hold);
      var nodes = ids.map(cloneTile).filter(Boolean);
      rail.innerHTML = '';
      nodes.forEach(function (n) { rail.appendChild(n); });
      hold.hidden = false;
    }
  }
  function paintNear(area) {
    var rail = $('#shelf-near .rail');
    if (!rail || !area) return;
    var q = (area.place || '').toLowerCase();
    var rows = ROWS.filter(function (r) { return r.e && ((r.l || '').toLowerCase().indexOf(q) !== -1 || (area.region && r.r === area.region)); }).slice(0, 10);
    var nodes = rows.map(function (r) { return cloneTile(r.i); }).filter(Boolean);
    rail.innerHTML = '';
    nodes.forEach(function (n) { rail.appendChild(n); });
    var note = $('#shelf-near .fine');
    if (note) note.textContent = rows.length ? ('Locked on ' + (area.label || area.place) + '. Town and region only.') : 'No clip names that place yet.';
    paintPips();
  }
  var savedArea = readJSON(AREA_KEY, null);
  if (savedArea && $('#near-q')) { $('#near-q').value = savedArea.label || savedArea.place || ''; paintNear(savedArea); }
  var nearForm = $('#near-form');
  if (nearForm) nearForm.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var q = ($('#near-q').value || '').trim();
    if (!q) return;
    if (/^[a-z]{1,2}\d[a-z\d]?\s*\d[a-z]{2}$/i.test(q)) {
      fetch('https://api.postcodes.io/postcodes/' + encodeURIComponent(q)).then(function (r) { return r.json(); }).then(function (data) {
        var res = data && data.result;
        if (!res) { toast('That postcode did not lock.'); return; }
        var area = { place: res.admin_district || res.parish || q, region: '', label: q.toUpperCase() + ' · ' + (res.admin_district || '') };
        paintNear(area);
      }).catch(function () { toast('The postcode desk is quiet. Try a town name.'); });
      return;
    }
    writeJSON(AREA_KEY, { place: q, label: q }); paintNear({ place: q, label: q });
  });
  document.addEventListener('click', function (ev) {
    var chip = ev.target.closest('[data-chip]');
    if (chip) {
      var kind = chip.getAttribute('data-chip'), val = chip.getAttribute('data-val');
      $$('[data-chip="' + kind + '"]').forEach(function (b) { b.setAttribute('aria-pressed', String(b === chip)); });
      var shelf = kind === 'c' ? '#shelf-cat' : '#shelf-region';
      var rows = ROWS.filter(function (r) { return r.e && (kind === 'c' ? r.c === val : r.r === val); }).slice(0, 8);
      var rail = $(shelf + ' .rail');
      var nodes = rows.map(function (r) { return cloneTile(r.i); }).filter(Boolean);
      if (rail) { rail.innerHTML = ''; nodes.forEach(function (n) { rail.appendChild(n); }); paintPips(); }
      return;
    }
    var later = ev.target.closest('[data-later]');
    if (later) {
      ev.preventDefault();
      var id = later.getAttribute('data-later');
      var list = readJSON(LATER_KEY, []);
      var at = list.indexOf(id);
      if (at === -1) list.unshift(id); else list.splice(at, 1);
      writeJSON(LATER_KEY, list.slice(0, 40));
      later.setAttribute('aria-pressed', String(at === -1));
      toast(at === -1 ? 'Stowed for later' : 'Released from later');
    }
    var sub = ev.target.closest('[data-sub]');
    if (sub) {
      ev.preventDefault();
      var parts = sub.getAttribute('data-sub').split(':');
      var bag = readJSON(SUB_KEY, {});
      bag[parts[0]] = bag[parts[0]] || {};
      if (bag[parts[0]][parts[1]]) delete bag[parts[0]][parts[1]]; else bag[parts[0]][parts[1]] = 1;
      writeJSON(SUB_KEY, bag);
      toast(bag[parts[0]][parts[1]] ? 'Following on this deck' : 'Unfollowed');
    }
  });
  paintPips();
  var nextBox = $('#set-next');
  if (nextBox) {
    try { nextBox.checked = localStorage.getItem('steuk_autonext_v1') !== '0'; } catch (e) {}
    nextBox.addEventListener('change', function () { try { localStorage.setItem('steuk_autonext_v1', this.checked ? '1' : '0'); } catch (e) {} });
  }
  function nextAllowed(provider) {
    if (provider === 'youtube' || provider === 'vimeo' || provider === 'streamable' || provider === 'file') return true;
    if (provider === 'dailymotion') return finePointer();
    return false;
  }
  function goNext() {
    try { if (localStorage.getItem('steuk_autonext_v1') === '0') return; } catch (e) {}
    var btn = document.querySelector('.stage-next');
    if (btn && btn.getAttribute('data-href') && document.body.getAttribute('data-mode') === 'watch') {
      softWatch(btn.getAttribute('data-href'), true);
      return;
    }
    var a = $('.upnext a');
    if (!a) return;
    var href = a.getAttribute('href');
    var provider = a.getAttribute('data-provider') || '';
    if (nextAllowed(provider)) location.href = href + (href.indexOf('?') === -1 ? '?' : '&') + 'play=1';
    else location.href = href;
  }
  function bindEnded(video) {
    if (!video || video._endedBound) return;
    video._endedBound = 1;
    video.addEventListener('ended', function () { goNext(); });
  }
  function bindScrub(slot) {
    var video = $('video', slot);
    var frame = slot.closest('.vframe') || slot.parentElement;
    if (!frame) return;
    var bar = frame.parentElement && frame.parentElement.querySelector('.scrub');
    if (!bar) {
      bar = document.createElement('button');
      bar.type = 'button';
      bar.className = 'scrub';
      bar.setAttribute('aria-label', 'Clip progress');
      bar.setAttribute('role', 'slider');
      bar.setAttribute('aria-valuemin', '0');
      bar.setAttribute('aria-valuemax', '100');
      bar.innerHTML = '<i></i>';
      frame.appendChild(bar);
    }
    if (!video) { bar.hidden = true; return; }
    bar.hidden = false;
    if (bar._bound) return;
    bar._bound = 1;
    video.addEventListener('timeupdate', function () {
      var p = video.duration ? (video.currentTime / video.duration) : 0;
      var fill = bar.querySelector('i');
      if (fill) fill.style.width = (Math.max(0, Math.min(1, p)) * 100) + '%';
      bar.setAttribute('aria-valuenow', String(Math.round(p * 100)));
    });
    bar.addEventListener('click', function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      if (!video.duration) return;
      var rect = bar.getBoundingClientRect();
      var x = rect.width ? (ev.clientX - rect.left) / rect.width : 0;
      video.currentTime = Math.max(0, Math.min(1, x)) * video.duration;
    });
  }
  function prefetchNext() {
    var btn = document.querySelector('.stage-next');
    if (!btn) return;
    var href = btn.getAttribute('data-href') || '';
    if (!href) return;
    var id = (href.match(/([^/]+)\.html/) || [])[1];
    var row = id && BY[id];
    if (row && row.q) {
      var img = document.createElement('link');
      img.rel = 'prefetch'; img.as = 'image'; img.href = ROOT + row.q;
      document.head.appendChild(img);
    }
    var docl = document.createElement('link');
    docl.rel = 'prefetch'; docl.as = 'document'; docl.href = new URL(href, location.href).href;
    document.head.appendChild(docl);
  }
  var stage = $('#stage .vslot');
  if (stage) {
    var file = $('video', stage);
    if (file) file.addEventListener('ended', function () {
      var bag = readJSON(WATCH_KEY, {});
      var id = ($('[data-watch]') || {}).id;
      var sid = document.querySelector('[data-watch]');
      if (sid) { bag[sid.getAttribute('data-watch')] = { s: 2, at: Date.now() }; writeJSON(WATCH_KEY, bag); }
      goNext();
    });
    if (/[?&]play=1/.test(location.search) && stage.getAttribute('data-autoplay') === 'muted') mount(stage, 'inview');
    document.addEventListener('keydown', function (ev) {
      if (document.body.classList.contains('reel-on')) return;
      if (ev.target.closest('input, textarea, select') || (pal && !pal.hidden) || ev.metaKey || ev.ctrlKey || ev.altKey) return;
      var links = $$('.upnext a');
      var cur = -1; links.forEach(function (a, i) { if (a.classList.contains('on')) cur = i; });
      if (ev.key === 'j' || ev.key === 'J' || ev.key === 'ArrowRight') {
        ev.preventDefault();
        var nxt = document.querySelector('.stage-next');
        if (nxt && nxt.getAttribute('data-href')) softWatch(nxt.getAttribute('data-href'), true);
        else { var n = links[cur + 1] || links[0]; if (n) location.href = n.href; }
      }
      if (ev.key === 'ArrowLeft') {
        ev.preventDefault();
        var prv = document.querySelector('.stage-prev');
        if (prv && prv.getAttribute('data-href')) softWatch(prv.getAttribute('data-href'), true);
        else { var p = links[cur - 1] || links[links.length - 1]; if (p) location.href = p.href; }
      }
      if (ev.key === ' ' || ev.key === 'k' || ev.key === 'K') {
        if (ev.target.closest('button, a') && ev.key === ' ') return;
        ev.preventDefault();
        togglePlay(stage);
      }
      if (ev.key === 'm' || ev.key === 'M') { ev.preventDefault(); setSound(!wantSound()); }
      if (ev.key === 'f' || ev.key === 'F') { var node = stage; if (node.requestFullscreen) node.requestFullscreen(); }
    });
  }
  document.addEventListener('keydown', function (ev) {
    if (document.querySelector('#stage .vslot')) return;
    if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (ev.target.closest('input, textarea, select')) return;
    if (ev.key === ' ' && ev.target.closest('button, a')) return;
    if (ev.key !== ' ' && ev.key !== 'k' && ev.key !== 'K') return;
    var best = null, br = 0;
    $$('.vslot').forEach(function (s) { var r = ratio(s); if (r > br) { br = r; best = s; } });
    if (!best || br < 0.4) return;
    ev.preventDefault();
    togglePlay(best);
  });
  window.addEventListener('message', function (ev) {
    var data = ev.data;
    if (typeof data === 'string') { try { data = JSON.parse(data); } catch (e) { return; } }
    if (!data) return;
    if (data.event === 'onStateChange' && data.info === 1 && window.STEUK_FRAME) {
      var hit = null;
      $$('iframe').forEach(function (f) { if (f.contentWindow === ev.source) hit = f; });
      if (hit && hit.closest) window.STEUK_FRAME(hit.closest('.vslot'));
    }
    if (data.event !== 'onStateChange' || data.info !== 0) return;
    var sid = document.querySelector('[data-watch]');
    if (!sid) return;
    var bag = readJSON(WATCH_KEY, {});
    bag[sid.getAttribute('data-watch')] = { s: 2, at: Date.now() };
    writeJSON(WATCH_KEY, bag);
    goNext();
  });
  if (storyFile) {
    var bag = readJSON(WATCH_KEY, {});
    if (!bag[sid] || bag[sid].s !== 2) bag[sid] = { s: 1, at: Date.now() };
    writeJSON(WATCH_KEY, bag);
  }

  (function alienField() {
    var c = document.getElementById('void');
    if (!c || !c.getContext || getComputedStyle(c).display === 'none') return;
    var g = c.getContext('2d', { alpha: true });
    var w = 0, h = 0, drops = [], gap = 36;
    var glyph = '0123456789ABCDEF#+';
    var live = document.body.getAttribute('data-field') || 'standard';
    var slow = 0, eased = false;
    function paper() { return document.documentElement.getAttribute('data-theme') !== 'dark'; }
    function still() { return reduced(); }
    function spec() {
      if (still() || live === 'calm') return { lines: 14, bands: 12, step: 2, rain: 0.02, radar: 0.55, pulse: 70, glitch: 0.985, craft: 0, alpha: 0.7, hex: 6, gap: 36 };
      if (live === 'madd') return { lines: 22, bands: 16, step: 1, rain: 0.07, radar: 2.6, pulse: 200, glitch: 0.82, craft: 2, alpha: 1, hex: 8, gap: 20 };
      var step = window.innerWidth < 800 ? 2 : 1;
      return { lines: 18, bands: 14, step: step, rain: 0.04, radar: 1.25, pulse: 130, glitch: 0.95, craft: 0, alpha: 0.95, hex: window.innerWidth < 800 ? 4 : 7, gap: 26 };
    }
    function fit() {
      var dpr = 1;
      w = c.clientWidth || window.innerWidth; h = c.clientHeight || window.innerHeight;
      c.width = Math.max(1, (w * dpr) | 0); c.height = Math.max(1, (h * dpr) | 0);
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      gap = spec().gap;
      var n = Math.min(40, Math.ceil(w / gap));
      if (drops.length !== n) { drops = []; for (var i = 0; i < n; i++) drops.push({ y: Math.random() * h, v: 12 + (i % 5) * 8, ch: glyph[i % glyph.length] }); }
    }
    function hex(cx, cy, r) {
      g.beginPath();
      for (var i = 0; i < 6; i++) { var a = Math.PI / 3 * i; var px = cx + Math.cos(a) * r, py = cy + Math.sin(a) * r; if (i) g.lineTo(px, py); else g.moveTo(px, py); }
      g.closePath(); g.stroke();
    }
    function saucer(x, y, s, spin) {
      g.save(); g.translate(x, y); g.rotate(Math.sin(spin) * 0.08);
      g.fillStyle = 'rgba(244,247,251,0.92)';
      g.beginPath(); g.ellipse(0, 0, s * 1.7, s * 0.42, 0, 0, 6.3); g.fill();
      g.strokeStyle = 'rgba(61,255,243,0.95)'; g.lineWidth = 2;
      g.beginPath(); g.arc(0, -s * 0.05, s * 0.62, Math.PI, 0); g.stroke();
      g.fillStyle = 'rgba(255,77,255,0.9)'; g.fillRect(-s * 0.15, s * 0.15, s * 0.3, s * 0.22);
      g.fillStyle = 'rgba(255,225,74,0.95)';
      g.fillRect(-s, s * 0.28, s * 0.28, s * 0.16);
      g.fillRect(s * 0.7, s * 0.28, s * 0.28, s * 0.16);
      g.restore();
    }
    function easeDown() {
      if (eased || still()) return;
      if (live === 'madd') live = 'standard';
      else if (live === 'standard') live = 'calm';
      else return;
      eased = true; slow = 0;
      document.body.setAttribute('data-field-live', live);
      fit();
      toast(live === 'standard' ? 'Thrusters eased to Standard. This deck was working too hard.' : 'Sky eased to Calm so the picture stays smooth.');
    }
    function frame(now) {
      var P = spec(), lite = paper(), t = now * 0.001, frozen = still();
      g.clearRect(0, 0, w, h);
      var hy = h * 0.58, vp = w * 0.5;
      g.lineWidth = live === 'madd' ? 2.2 : (live === 'standard' ? 1.5 : 1);
      var ink = lite ? 'rgba(11,92,102,' + (0.28 + P.alpha * 0.15) + ')' : 'rgba(61,255,243,' + P.alpha + ')';
      g.strokeStyle = ink;
      var span = P.lines;
      for (var i = -span; i <= span; i += (live === 'madd' ? 1 : 1)) {
        g.beginPath(); g.moveTo(vp + i * 4, hy); g.lineTo(vp + i * (w * (live === 'madd' ? 0.11 : 0.09)), h + 8); g.stroke();
      }
      var drift = frozen ? 8 : (t * (18 + P.radar * 10)) % 36;
      for (var z = 0; z < P.bands; z++) {
        var p = Math.pow((z + drift / 36) / P.bands, 1.7);
        g.globalAlpha = lite ? 0.25 : 0.3 + p * (live === 'madd' ? 0.7 : 0.55);
        g.beginPath(); g.moveTo(0, hy + p * (h - hy)); g.lineTo(w, hy + p * (h - hy)); g.stroke();
      }
      g.globalAlpha = 1;
      g.strokeStyle = lite ? 'rgba(11,92,102,0.25)' : (live === 'madd' ? 'rgba(255,77,255,0.45)' : 'rgba(92,255,240,0.28)');
      var ox = frozen ? 0 : (t * (live === 'madd' ? 28 : 12)) % 80;
      var cols = P.hex;
      for (var row = 0; row < (live === 'madd' ? 4 : 3); row++) for (var col = 0; col < cols; col++) hex(28 + col * (live === 'madd' ? 52 : 70) + (row % 2) * 26 - ox, 28 + row * 40, live === 'madd' ? 14 : 16);
      var cx = w * 0.78, cy = h * 0.18, R = Math.min(w, h) * (live === 'madd' ? 0.2 : 0.16);
      g.strokeStyle = lite ? 'rgba(110,82,0,0.35)' : 'rgba(255,225,74,' + (live === 'madd' ? '0.85' : '0.5') + ')';
      var rings = live === 'madd' ? 4 : 3;
      for (var ring = 1; ring <= rings; ring++) { g.beginPath(); g.arc(cx, cy, R * ring / rings, 0, 6.3); g.stroke(); }
      if (!lite) {
        var ang = frozen ? 0.8 : t * P.radar;
        g.strokeStyle = live === 'madd' ? 'rgba(255,77,255,0.95)' : 'rgba(57,255,106,0.75)';
        g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(ang) * R, cy + Math.sin(ang) * R); g.stroke();
        if (live === 'madd') { g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(-ang * 1.6) * R * 0.7, cy + Math.sin(-ang * 1.6) * R * 0.7); g.stroke(); }
      }
      if (P.craft && !lite) {
        saucer(w * 0.55 + Math.cos(t * 0.85) * w * 0.22, h * 0.47 + Math.sin(t * 1.15) * 26, 18, t);
        if (P.craft > 1) saucer(w * 0.2 + Math.cos(-t * 1.25) * 28, h * 0.78 + Math.sin(t * 0.8) * 12, 11, -t);
      }
      g.font = (live === 'madd' ? 13 : 12) + 'px Silk, monospace';
      for (var k = 0; k < drops.length; k += P.step) {
        var d = drops[k];
        if (!frozen) d.y += d.v * P.rain;
        if (d.y > hy) { d.y = -12; d.ch = glyph[(k + ((now / (live === 'madd' ? 180 : 500)) | 0)) % glyph.length]; }
        g.fillStyle = lite ? 'rgba(11,92,102,0.5)' : (k % 3 ? 'rgba(61,255,243,' + (0.35 + P.alpha * 0.4) + ')' : 'rgba(255,225,74,0.55)');
        g.fillText(d.ch, k * gap, d.y);
      }
      g.strokeStyle = lite ? 'rgba(158,0,24,0.3)' : 'rgba(255,42,42,' + (live === 'madd' ? '0.8' : '0.45') + ')';
      g.beginPath(); g.moveTo(0, h * 0.9); g.lineTo(w * 0.22, h * 0.9); g.lineTo(w * 0.26, h * 0.94); g.lineTo(w, h * 0.94); g.stroke();
      var pulses = live === 'madd' ? 3 : (live === 'standard' ? 2 : 1);
      for (var pi = 0; pi < pulses; pi++) {
        var pulse = frozen ? w * (0.2 + pi * 0.2) : (((t * P.pulse) + pi * (w / pulses)) % (w + 40)) - 20;
        g.fillStyle = lite ? 'rgba(158,0,24,0.55)' : (pi % 2 ? 'rgba(255,77,255,0.9)' : 'rgba(255,225,74,0.95)');
        g.fillRect(pulse, h * (0.9 + pi * 0.012), live === 'madd' ? 22 : 14, 3);
      }
      if (!frozen && !lite && Math.sin(t * (live === 'madd' ? 1.7 : 0.37)) > P.glitch) {
        g.fillStyle = 'rgba(255,42,42,0.22)';
        g.fillRect(0, (Math.sin(t * 9) * 0.5 + 0.5) * h, w, live === 'madd' ? 4 : 2);
        if (live === 'madd') { g.fillStyle = 'rgba(61,255,243,0.15)'; g.fillRect(0, ((Math.cos(t * 5) * 0.5 + 0.5) * h), w, 8); }
      }
    }
    window.STEUK_SET_FIELD = function (choice) { live = choice; eased = false; slow = 0; document.body.setAttribute('data-field-live', choice); fit(); if (!still()) frame(performance.now()); };
    fit();
    function begin() { frame(performance.now()); if (!still()) requestAnimationFrame(loop); }
    if (still()) { begin(); window.addEventListener('resize', fit); return; }
    var last = 0;
    function loop(now) {
      requestAnimationFrame(loop);
      if (document.hidden || document.body.classList.contains('reel-on')) return;
      if (now - last < 33) return;
      last = now;
      var t0 = performance.now();
      frame(now);
      var cost = performance.now() - t0;
      window.STEUK_FIELD_COST = cost;
      if (cost > 16) slow++; else slow = Math.max(0, slow - 1);
      if (slow >= 8) easeDown();
    }
    if (window.requestIdleCallback) requestIdleCallback(begin, { timeout: 1800 });
    else setTimeout(begin, 700);
    var wait; window.addEventListener('resize', function () { clearTimeout(wait); wait = setTimeout(fit, 150); });
  })();
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest('.meter [data-field-choice]');
    if (!b) return;
    var choice = b.getAttribute('data-field-choice');
    try { localStorage.setItem(FIELD_KEY, choice); } catch (e) {}
    applyField(choice);
  });
  var xBox = $('#set-xnative');
  if (xBox) {
    try { xBox.checked = localStorage.getItem('steuk_x_native_v1') !== '0'; } catch (e) {}
    xBox.addEventListener('change', function () { try { localStorage.setItem('steuk_x_native_v1', xBox.checked ? '1' : '0'); } catch (e) {} });
  }
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest('a[data-page]');
    if (!a) return;
    try { sessionStorage.setItem('steuk_jump', a.getAttribute('data-page') || ''); } catch (e) {}
  });
  try {
    var jumped = sessionStorage.getItem('steuk_jump');
    if (jumped && !reduced()) {
      sessionStorage.removeItem('steuk_jump');
      var mission = $('#mission'), title = $('#mission-title');
      if (mission && title) { title.textContent = jumped; mission.hidden = false; document.body.classList.add('arrive'); setTimeout(function () { mission.hidden = true; document.body.classList.remove('arrive'); }, document.body.getAttribute('data-field') === 'madd' ? 720 : 380); }
    }
  } catch (e) {}
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest('.moreb');
    if (!b) return;
    var art = b.closest('.snap'); if (!art) return;
    var more = $('.snap-more', art);
    var open = b.getAttribute('aria-expanded') !== 'true';
    b.setAttribute('aria-expanded', String(open));
    if (more) more.hidden = !open;
    art.classList.toggle('is-open', open);
    document.documentElement.classList.toggle('snap-hold', !!document.querySelector('.snap.is-open'));
  });
  (function snapAssist() {
    var touching = 0, lastY = window.scrollY, vel = 0, gliding = false, timer = 0;
    function chromeTop() { var m = $('.mast'); return m ? m.getBoundingClientRect().height : 0; }
    document.addEventListener('touchstart', function () { touching++; }, { passive: true });
    document.addEventListener('touchend', function () { touching = Math.max(0, touching - 1); }, { passive: true });
    document.addEventListener('pointerdown', function (ev) { if (ev.pointerType === 'mouse') touching++; }, { passive: true });
    document.addEventListener('pointerup', function (ev) { if (ev.pointerType === 'mouse') touching = Math.max(0, touching - 1); }, { passive: true });
    function maybe() {
      if (gliding || touching || document.documentElement.classList.contains('snap-hold')) return;
      if (Math.abs(vel) > 3) return;
      var chrome = chromeTop();
      var vh = window.innerHeight || 1;
      var best = null, bestAbs = 1e9;
      $$('.snap').forEach(function (n) {
        if (n.closest('[hidden]')) return;
        var dist = n.getBoundingClientRect().top - chrome;
        var frame = $('.snap-frame', n);
        if (frame && dist < -28 && frame.getBoundingClientRect().bottom < chrome + 12) return;
        var ad = Math.abs(dist);
        if (ad < bestAbs) { bestAbs = ad; best = dist; }
      });
      if (best == null || bestAbs > vh * 0.28 || bestAbs < 3) return;
      gliding = true;
      window.scrollTo({ top: window.scrollY + best, behavior: reduced() ? 'auto' : 'smooth' });
      setTimeout(function () { gliding = false; vel = 0; }, reduced() ? 30 : 520);
    }
    window.addEventListener('scroll', function () {
      var y = window.scrollY; vel = y - lastY; lastY = y;
      if (gliding) return;
      clearTimeout(timer);
      timer = setTimeout(maybe, 170);
    }, { passive: true });
    if ('onscrollend' in window) window.addEventListener('scrollend', function () { if (!gliding) maybe(); }, { passive: true });
  })();
  (function mini() {
    var stage = $('#stage');
    if (!stage || !document.querySelector('[data-watch]')) return;
    window.addEventListener('scroll', function () { stage.classList.toggle('is-mini', window.scrollY > 240); }, { passive: true });
  })();
  (function relatedFeed() {
    var box = $('#related-feed'), sidEl = document.querySelector('[data-watch]');
    if (!box || !sidEl) return;
    var id = sidEl.getAttribute('data-watch');
    var STOP = { the:1,a:1,an:1,of:1,in:1,and:1,for:1,to:1,on:1,at:1,after:1,with:1,from:1,by:1,into:1,over:1,under:1,is:1,was:1,were:1,be:1,been:1,being:1,this:1,that:1,those:1,these:1,their:1,his:1,her:1,its:1,as:1,or:1,if:1,not:1,no:1,nor:1,but:1,than:1,then:1,so:1,such:1,only:1,own:1,same:1,other:1,about:1,across:1,have:1,has:1,had:1,who:1,whom:1,whose:1,which:1,what:1,when:1,where:1,while:1,your:1,you:1,our:1,out:1,off:1,are:1 };
    function toks(s) { var o = {}, m = String(s || '').toLowerCase().match(/[a-z0-9']+/g) || []; m.forEach(function (w) { if (w.length > 3 && !STOP[w]) o[w] = 1; }); return o; }
    var t, thread, mine, scored = [], plain = [], cursor = 0, started = false;
    function scoreSlice() {
      if (!started) {
        var watchEl = document.querySelector('[data-watch]');
        id = watchEl ? watchEl.getAttribute('data-watch') : id;
        t = BY[id]; if (!t) return;
        thread = THREAD_OF[id]; mine = toks((t.t || '') + ' ' + (t.k || ''));
        started = true;
      }
      var end = Math.min(cursor + 180, ROWS.length);
      for (var i = cursor; i < end; i++) {
        var r = ROWS[i];
        if (r.i === id) continue;
        var score = 0, why = '';
        function add(p, label) { if (p > 0) { score += p; if (!why) why = label; } }
        if (thread && THREAD_OF[r.i] === thread) add(100, 'Same case');
        var la = (t.l || '').toLowerCase(), lb = (r.l || '').toLowerCase();
        if (la && la === lb && la.indexOf('uk-wide') === -1) add(48, 'Same place');
        if (t.f && r.f && String(t.f).toLowerCase() === String(r.f).toLowerCase()) add(28, 'Same force');
        if (t.c && t.c === r.c) add(16, 'Same category');
        var ra = (t.r || '').toLowerCase(), rb = (r.r || '').toLowerCase();
        if (ra && ra === rb && ra.indexOf('uk-wide') === -1) add(18, 'Same region');
        var shared = 0, other = toks((r.t || '') + ' ' + (r.k || ''));
        Object.keys(other).forEach(function (w) { if (mine[w]) shared++; });
        if (shared) add(Math.min(28, 7 * shared), 'Similar words');
        var gap = Math.abs((pd(t.d) - pd(r.d)) / 86400000);
        if (gap <= 2) add(24, 'Close in time'); else if (gap <= 14) add(14, 'Close in time'); else if (gap <= 45) add(6, 'Close in time');
        if (score) scored.push({ r: r, s: score, w: why, d: r.d }); else plain.push(r);
      }
      cursor = end;
      if (cursor < ROWS.length) { setTimeout(scoreSlice, 0); return; }
      scored.sort(function (a, b) { return b.s - a.s || (a.d < b.d ? 1 : -1); });
      finishRelated();
    }
    function finishRelated() {
    plain.sort(function (a, b) { return a.d < b.d ? 1 : -1; });
    var order = scored.map(function (x) { return { row: x.r, why: x.w }; }).concat(plain.map(function (r) { return { row: r, why: 'Recent' }; }));
    var at = 0;
    function chunk() {
      var html = '', slice = order.slice(at, at + 8);
      slice.forEach(function (item) {
        var r = item.row;
        var tone = {'Same case':'mag','Same place':'cyn','Same force':'cyn','Same category':'blu','Same region':'grn','Similar words':'wht','Close in time':'yel','Recent':'wht'}[item.why] || 'wht';
        var still = r.q ? '<img src="' + esc(ROOT + r.q) + '" alt="" width="84" height="56" loading="lazy" decoding="async">' : '<i class="nopic"></i>';
        var badge = '';
        if (r.ds) { var sec = r.ds | 0, mm = (sec / 60) | 0, ss = sec % 60; badge = mm + ':' + (ss < 10 ? '0' : '') + ss; }
        else if (r.m) badge = String(r.m).slice(0, 3).toUpperCase();
        html += '<a class="rel" href="' + storyURL(r.i) + '" data-provider="' + esc(r.m || '') + '"><span class="rel-still">' + still + (badge ? '<b class="rel-badge">' + esc(badge) + '</b>' : '') + '</span><span class="rel-copy"><span class="rel-meta"><b class="rel-date">' + esc(r.d) + '</b> <em class="why-' + tone + '">' + esc(item.why) + '</em></span><span class="rel-hed">' + esc(r.t) + '</span><span class="rel-place">' + esc(r.l || r.r || '') + '</span></span></a>';
      });
      var liveBox = $('#related-feed');
      if (!liveBox) return;
      liveBox.insertAdjacentHTML('beforeend', html);
      at += slice.length;
      slice.slice(0, 2).forEach(function (item) {
        var link = document.createElement('link'); link.rel = 'prefetch'; link.href = storyURL(item.row.i); document.head.appendChild(link);
      });
      var sent = $('#related-sentinel');
      if (sent) sent.innerHTML = at >= order.length ? '<p class="end">End of related records.</p>' : '';
    }
    chunk();
    var sent = $('#related-sentinel');
    if (sent && 'IntersectionObserver' in window) new IntersectionObserver(function (es) { if (es[0].isIntersecting) chunk(); }, { rootMargin: '900px' }).observe(sent);
    }
    function queueRelated() {
      if (window.requestIdleCallback) requestIdleCallback(scoreSlice, { timeout: 1500 });
      else setTimeout(scoreSlice, 200);
    }
    window.STEUK_FILL_RELATED = function () {
      cursor = 0; started = false; scored = []; plain = [];
      var live = $('#related-feed');
      if (live) live.innerHTML = '';
      if (ROWS.length) queueRelated();
      else needCatalogue(queueRelated);
    };
    needCatalogue(queueRelated);
  })();
  (function searchNow() {
    var input = $('#q'), pop = $('#find-pop');
    if (!input || !pop) return;
    var rows = null, wait = null, loading = null;
    function load() {
      if (rows) return Promise.resolve(rows);
      if (loading) return loading;
      loading = new Promise(function (resolve) {
        var s = document.createElement('script');
        s.src = withVersion(ROOT + 'data/find.js');
        s.onload = function () { rows = (window.STEUK_FIND && STEUK_FIND.rows) || []; resolve(rows); };
        s.onerror = function () { rows = []; resolve(rows); };
        document.head.appendChild(s);
      });
      return loading;
    }
    function paint(q) {
      var terms = (q || '').toLowerCase().match(/[a-z0-9']+/g) || [];
      if (!terms.length || !rows) { pop.hidden = true; pop.innerHTML = ''; return; }
      var html = '', n = 0;
      for (var i = 0; i < rows.length && n < 8; i++) {
        var r = rows[i];
        var hay = (r.t + ' ' + r.l + ' ' + r.r + ' ' + (r.f || '') + ' ' + r.c + ' ' + r.n + ' ' + r.d).toLowerCase();
        var ok = true;
        for (var k = 0; k < terms.length; k++) if (hay.indexOf(terms[k]) === -1) ok = false;
        if (!ok) continue;
        n++;
        html += '<a href="' + storyURL(r.i) + '"><b>' + esc(r.d) + '</b> ' + esc(r.t) + '<small>' + esc(r.l || r.r || '') + (r.f ? ' · ' + esc(r.f) : '') + '</small></a>';
      }
      pop.innerHTML = html || '<p class="fine">No record matches.</p>';
      pop.hidden = false;
    }
    input.addEventListener('focus', function () { load().then(function () { paint(input.value.trim()); }); });
    input.addEventListener('input', function () { clearTimeout(wait); wait = setTimeout(function () { load().then(function () { paint(input.value.trim()); }); }, 40); });
    document.addEventListener('click', function (ev) { if (!ev.target.closest('#find-pop, #q')) pop.hidden = true; });
  })();
  function sinceVisit() {
    var node = $('#since');     if (!node || !ROWS.length) return;
    if (!prevVisit) { node.title = 'First visit'; node.className = 'sdot'; return; }
    var n = 0;
    ROWS.forEach(function (r) { if (stampOf(r) > prevVisit) n++; });
    node.title = n ? (n + ' new since last visit') : 'Caught up';
    node.className = 'sdot' + (n ? ' on' : '');
    $$('article.story').forEach(function (art) {
      var r = BY[art.getAttribute('data-id')];
      if (r && stampOf(r) > prevVisit) art.classList.add('is-new');
    });
  }
  needCatalogue(sinceVisit);
  function followBanner() {
    var banner = $('#case-banner'); if (!banner) return;
    var hits = [];
    THREADS.forEach(function (t) {
      var f = follows()[t.id]; if (!f) return;
      var newest = null;
      (t.story_ids || []).forEach(function (id) {
        var r = BY[id]; if (!r) return;
        if (r.d > (f.seen || '') && (r.g === 'Convicted' || r.g === 'Sentenced')) {
          if (!newest || r.d > newest.d) newest = r;
        }
      });
      if (newest) hits.push({ t: t, r: newest });
    });
    if (navigator.setAppBadge) { if (hits.length) navigator.setAppBadge(hits.length).catch(function () {}); else if (navigator.clearAppBadge) navigator.clearAppBadge().catch(function () {}); }
    if (!hits.length) return;
    var top = hits[0];
    banner.hidden = false;
    banner.innerHTML = '<a href="' + storyURL(top.r.i) + '"><b>' + hits.length + '</b> followed case' + (hits.length > 1 ? 's have' : ' has') + ' a new court record</a>';
  }
  needCatalogue(followBanner);
  (function realityPanel() {
    var panel = $('#reality'); if (!panel) return;
    var nation = panel.getAttribute('data-nation') || '';
    if (nation === 'Scotland' || nation === 'Northern Ireland') return;
    var cat = panel.getAttribute('data-cat') || '';
    var s = document.createElement('script');
    s.src = withVersion(ROOT + 'data/reality.js');
    s.onload = function () {
      var data = (window.STEUK_REALITY || {})[cat];
      if (!data || !data.lines || !data.lines.length) return;
      var html = '<h2 class="kicker">Published figures</h2><p class="fine">' + esc(data.coverage) + ' · ' + esc(data.period) + '. Not a force rate. Not this case.</p>';
      data.lines.forEach(function (line) { html += '<p class="gauge-n"><b>' + esc(line.value) + '</b> ' + esc(line.label) + '</p>' + (line.detail ? '<p class="fine">' + esc(line.detail) + '</p>' : ''); });
      html += '<p class="fine">' + esc(data.note || '') + ' <a href="' + esc(data.source_url || '') + '">' + esc(data.source || 'Source') + '</a></p>';
      panel.innerHTML = html;
      panel.hidden = false;
    };
    document.head.appendChild(s);
  })();
  (function fm() {
    var btn = $('#fm-btn'); if (!btn) return;
    var speaking = false, ctx = null, osc = null;
    function bed(on) {
      if (reduced()) return;
      if (!on) { if (osc) { try { osc.stop(); } catch (e) {} osc = null; } if (ctx) { try { ctx.suspend(); } catch (e) {} } return; }
      var AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
      ctx = ctx || new AC(); ctx.resume();
      osc = ctx.createOscillator();
      var gain = ctx.createGain();
      osc.type = 'square'; osc.frequency.value = 92;
      gain.gain.value = 0.012;
      osc.connect(gain); gain.connect(ctx.destination); osc.start();
    }
    function stop() { speaking = false; btn.setAttribute('aria-pressed', 'false'); if (window.speechSynthesis) speechSynthesis.cancel(); bed(false); }
    window.STEUK_FM_PAUSE = function () { if (speaking) { if (window.speechSynthesis) speechSynthesis.pause(); bed(false); } };
    window.STEUK_FM_RESUME = function () { if (speaking && window.speechSynthesis) { speechSynthesis.resume(); bed(true); } };
    btn.addEventListener('click', function () {
      if (speaking) { stop(); return; }
      if (!window.speechSynthesis) { toast('This browser has no speech synthesis.'); return; }
      var s = document.createElement('script');
      s.src = withVersion(ROOT + 'data/spoken.js');
      s.onload = function () {
        var rows = (window.STEUK_SPOKEN && STEUK_SPOKEN.rows) || [];
        if (!rows.length) return;
        speaking = true; btn.setAttribute('aria-pressed', 'true'); bed(true);
        var i = 0;
        function next() {
          if (!speaking || i >= rows.length) { stop(); return; }
          var u = new SpeechSynthesisUtterance(rows[i].d + '. ' + rows[i].t);
          u.rate = 1; u.lang = 'en-GB';
          u.onend = function () { i++; next(); };
          speechSynthesis.speak(u);
        }
        next();
      };
      document.head.appendChild(s);
    });
  })();
  (function wingLookup() {
    var form = $('#wing-pc'); if (!form) return;
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var q = ($('#wing-pc-q').value || '').trim();
      var out = $('#wing-pc-out'); if (!out || !q) return;
      out.innerHTML = '<p class="fine">Asking postcodes.io. This is not stored.</p>';
      fetch('https://api.postcodes.io/postcodes/' + encodeURIComponent(q)).then(function (r) { if (!r.ok) throw new Error('pc'); return r.json(); }).then(function (j) {
        var res = j && j.result; if (!res) throw new Error('pc');
        var town = res.admin_district || res.parish || '';
        var region = res.region || (res.country === 'Scotland' ? 'Scotland' : res.country === 'Wales' ? 'Wales' : res.country === 'Northern Ireland' ? 'Northern Ireland' : '');
        var matches = ROWS.filter(function (r) {
          if (r.o) return false;
          var loc = (r.l || '').toLowerCase();
          if (town && loc.indexOf(String(town).toLowerCase()) !== -1) return true;
          return region && r.r === region;
        });
        var html = '<p class="kicker">' + esc(res.postcode) + ' · ' + esc([town, region].filter(Boolean).join(', ')) + '</p>';
        html += '<p class="fine">Archive volume, not crime rate. ' + matches.length + ' archive records name this district or region. Not stored on this device.</p><ul class="pc-list">';
        html += matches.slice(0, 8).map(function (r) { return '<li><a href="' + storyURL(r.i) + '"><b>' + esc(r.d) + '</b> ' + esc(r.t) + '</a></li>'; }).join('') || '<li>No archive story names this district or region.</li>';
        html += '</ul>';
        out.innerHTML = html;
      }).catch(function () { out.innerHTML = '<p>That postcode could not be resolved. Nothing was stored.</p>'; });
    });
  })();
  (function wingMap() {
    var hold = $('#wing-map'); if (!hold) return;
    var src = document.querySelector('#filter-map .ledmap, #map-mount .ledmap');
    if (src && !hold.querySelector('.ledmap')) hold.appendChild(src.cloneNode(true));
    var svg = hold.querySelector('.ledmap'); if (!svg) return;
    needCatalogue(function () {
      paintMap(svg, (function () { var c = {}; ROWS.forEach(function (r) { if (r.r && r.r !== 'UK-wide / unspecified') c[r.r] = (c[r.r] || 0) + 1; }); return c; })(), '', null);
    });
  })();
  document.addEventListener('keydown', function (ev) {
    if (!document.body.classList.contains('reel-on')) return;
    var scroller = $('#reel-scroller'); if (!scroller) return;
    var slides = scroller.querySelectorAll('.reel-slide'); if (!slides.length) return;
    var i = 0, best = 0;
    for (var n = 0; n < slides.length; n++) { var r = slides[n].getBoundingClientRect(); var vis = Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0)); if (vis > best) { best = vis; i = n; } }
    var next = (ev.key === 'ArrowDown' || ev.key === 'j' || ev.key === 'J') ? i + 1 : (ev.key === 'ArrowUp' || ev.key === 'k' || ev.key === 'K') ? i - 1 : -1;
    if (next < 0 || !slides[next]) return;
    ev.preventDefault();
    slides[next].scrollIntoView({ behavior: reduced() ? 'auto' : 'smooth', block: 'start' });
  });

})();
