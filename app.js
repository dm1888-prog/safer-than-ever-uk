// Safer Than Ever UK - endless chronological feed, story sheet, filters, saves, share. No frameworks.
(function () {
  'use strict';
  var CAT = {attempted_abduction:'Attempted abduction',murder_homicide:'Murder / homicide',knife_crime:'Knife crime',firearms_drugs:'Firearms & drugs',sexual_offences:'Sexual offences',domestic_abuse:'Domestic abuse',robbery:'Robbery',public_disorder:'Public disorder',violent_assault:'Violent assault',theft:'Theft',road_safety:'Road safety',other_serious:'Other serious'};
  var TIER = {tier1_official:'Tier 1 Official',tier2_newsroom:'Tier 2 Press',tier3_video_evidence:'Tier 3 Video Evidence'};
  var PSTATUS = {no_prosecution_known_at_post_date:'No arrest or charge known when the footage was published',no_known_prosecution:'No known prosecution',unprosecuted_video:'Unprosecuted (video only)'};
  function tierName(s) { return s.videos_only ? 'Tier 3 social video' : (TIER[s.verification_tier] || ''); }
  function tierMark(s) { var cls = s.videos_only ? 'tier3' : (s.verification_tier === 'tier1_official' ? 'tier1' : ''); return '<span class="' + cls + '">' + esc(tierName(s)) + '</span>'; }
  var MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  var DAYS = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  var MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function pd(d) { var p = d.split('-'); return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2], 12)); }
  function fmtLong(d) { var x = pd(d); return DAYS[x.getUTCDay()] + ', ' + x.getUTCDate() + ' ' + MONTHS[x.getUTCMonth()] + ' ' + x.getUTCFullYear(); }
  function fmtShort(d) { var x = pd(d); return x.getUTCDate() + ' ' + MON[x.getUTCMonth()] + ' ' + x.getUTCFullYear(); }
  function fmtYM(ym) { var p = ym.split('-'); return MON[+p[1] - 1] + ' ' + p[0]; }
  function iso(x) { return x.toISOString().slice(0, 10); }
  var toastT;
  function toast(msg) { var t = $('#toast'); if (!t) { t = document.createElement('div'); t.id = 'toast'; t.className = 'toast'; t.setAttribute('role', 'status'); document.body.appendChild(t); } t.textContent = msg; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(function () { t.classList.remove('on'); }, 1600); }

  // ---------- saved (localStorage) ----------
  var SAVED_KEY = 'steuk_saved_v1';
  function savedList() { try { return JSON.parse(localStorage.getItem(SAVED_KEY) || '[]'); } catch (e) { return []; } }
  function isSaved(id) { return savedList().indexOf(id) !== -1; }
  function toggleSave(id) { var s = savedList(), k = s.indexOf(id); if (k === -1) s.unshift(id); else s.splice(k, 1); try { localStorage.setItem(SAVED_KEY, JSON.stringify(s)); } catch (e) {} $$('[data-save="' + id + '"]').forEach(function (b) { b.setAttribute('aria-pressed', k === -1 ? 'true' : 'false'); b.lastChild.textContent = k === -1 ? 'Saved' : 'Save'; }); var n = $('#saved-n'); if (n) n.textContent = s.length || ''; toast(k === -1 ? 'Saved to this device' : 'Removed from saved'); }

  // ---------- share ----------
  var ROOT = (document.body.getAttribute('data-root') || '');
  // data-v is the build's content hash for incidents.json, the search index, and shards.
  // GitHub Pages caches those files for 10 minutes; the query string makes a fresh HTML
  // page request the matching JSON instead of a stale cached shard.
  var DATA_V = (document.body.getAttribute('data-v') || '');
  function withVersion(url) {
    if (!DATA_V) return url;
    return url + (url.indexOf('?') === -1 ? '?v=' : '&v=') + encodeURIComponent(DATA_V);
  }
  function permalink(id) { var base = new URL(ROOT + 'index.html', location.href); base.hash = 'story-' + id; return base.href; }
  function share(id, title, btn) {
    var url = permalink(id);
    if (navigator.share && /iPhone|iPad|Android|Mobile/i.test(navigator.userAgent)) { navigator.share({ title: title, url: url }).catch(function () {}); return; }
    var done = function () { if (btn) { var o = btn.lastChild.textContent; btn.lastChild.textContent = 'Copied'; setTimeout(function () { btn.lastChild.textContent = o; }, 1500); } toast('Link copied'); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(url).then(done, function () { prompt('Copy link', url); });
    else { prompt('Copy link', url); }
  }
  document.addEventListener('click', function (ev) {
    var s = ev.target.closest('[data-share]'); if (s) { ev.preventDefault(); ev.stopPropagation(); share(s.getAttribute('data-share'), s.getAttribute('data-title') || document.title, s); return; }
    var v = ev.target.closest('[data-save]'); if (v) { ev.preventDefault(); ev.stopPropagation(); toggleSave(v.getAttribute('data-save')); return; }
  });

  // ---------- feed media settings (localStorage) ----------
  var PREF_KEY = 'steuk_prefs_v1';
  function prefs() { try { var p = JSON.parse(localStorage.getItem(PREF_KEY) || '{}'); return { photos: p.photos !== false, videos: p.videos !== false }; } catch (e) { return { photos: true, videos: true }; } }
  function applyPrefs() { var p = prefs();
    if (!p.videos) $$('.vslot').forEach(function (s) { killMedia(s); s.removeAttribute('data-done'); s.removeAttribute('data-parked'); });
    document.body.classList.toggle('no-photos', !p.photos); document.body.classList.toggle('no-videos', !p.videos);
    var a = $('#set-photos'), b = $('#set-videos'), c = $('#set-text'); if (a) a.checked = p.photos; if (b) b.checked = p.videos; if (c) c.checked = !p.photos && !p.videos;
    if (p.videos) setTimeout(function () { hydrateVisible(document); }, 30); }
  function setPrefs(p) { try { localStorage.setItem(PREF_KEY, JSON.stringify(p)); } catch (e) {} applyPrefs(); }

  // ---------- colour theme (System / Light / Dark), persisted; boot script in <head> paints first ----------
  var THEME_KEY = 'steuk_theme_v1';
  function themeChoice() { try { var t = localStorage.getItem(THEME_KEY); if (t === 'light' || t === 'dark' || t === 'system') return t; } catch (e) {} return document.documentElement.getAttribute('data-theme-choice') || 'system'; }
  function resolvedTheme(choice) { if (choice === 'light' || choice === 'dark') return choice; return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'; }
  function tweetTheme() { return document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'; }
  function applyTheme(choice) {
    var mode = resolvedTheme(choice), dark = mode === 'dark';
    var root = document.documentElement;
    root.setAttribute('data-theme', mode); root.setAttribute('data-theme-choice', choice);
    root.style.colorScheme = mode; root.style.background = dark ? '#161513' : '#FAF9F6';
    var meta = document.querySelector('meta[name="theme-color"]'); if (meta) meta.setAttribute('content', dark ? '#161513' : '#FAF9F6');
    $$('#theme-seg [data-theme-choice]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-theme-choice') === choice)); });
    syncEmbedTheme();
  }
  function syncEmbedTheme() {
    var theme = tweetTheme();
    $$('blockquote.twitter-tweet').forEach(function (b) { b.setAttribute('data-theme', theme); });
    $$('iframe').forEach(function (f) {
      var src = f.src || '';
      if (!/platform\.(?:twitter|x)\.com|syndication\.twitter\.com/.test(src)) return;
      try { var u = new URL(src); if ((u.searchParams.get('theme') || 'light') !== theme) { u.searchParams.set('theme', theme); f.src = u.href; } } catch (e) {}
    });
    if (window.twttr && window.twttr.widgets) $$('blockquote.twitter-tweet').forEach(function (b) { if (b.parentNode) window.twttr.widgets.load(b.parentNode); });
  }
  applyTheme(themeChoice());
  var themeMq = window.matchMedia('(prefers-color-scheme: dark)');
  function onThemeMq() { if (themeChoice() === 'system') applyTheme('system'); }
  if (themeMq.addEventListener) themeMq.addEventListener('change', onThemeMq); else if (themeMq.addListener) themeMq.addListener(onThemeMq);

  var setBtn = $('#settings-btn'), setPanel = $('#settings');
  if (setBtn && setPanel) {
    setBtn.addEventListener('click', function (e) { e.stopPropagation(); var o = setPanel.hidden; setPanel.hidden = !o; setBtn.setAttribute('aria-expanded', String(o)); });
    document.addEventListener('click', function (e) { if (!setPanel.hidden && !e.target.closest('#settings') && !e.target.closest('#settings-btn')) { setPanel.hidden = true; setBtn.setAttribute('aria-expanded', 'false'); } });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !setPanel.hidden) { setPanel.hidden = true; setBtn.setAttribute('aria-expanded', 'false'); setBtn.focus(); } });
    $('#set-photos').addEventListener('change', function () { var p = prefs(); p.photos = this.checked; setPrefs(p); });
    $('#set-videos').addEventListener('change', function () { var p = prefs(); p.videos = this.checked; setPrefs(p); });
    $('#set-text').addEventListener('change', function () { setPrefs({ photos: !this.checked, videos: !this.checked }); toast(this.checked ? 'Clean text-only mode on' : 'Photos and videos on'); });
    var themeSeg = $('#theme-seg');
    if (themeSeg) themeSeg.addEventListener('click', function (e) { var b = e.target.closest('[data-theme-choice]'); if (!b) return; var choice = b.getAttribute('data-theme-choice'); try { localStorage.setItem(THEME_KEY, choice); } catch (err) {} applyTheme(choice); });
  }

  // ---------- video playback: pause on scroll-out; unload players with no pause API ----------
  // Native <video> is paused. YouTube receives pauseVideo (enablejsapi=1). X and Mynewsdesk
  // iframes cannot be paused cross-origin, so they are swapped for an unplayed control while
  // the slot's measured height is locked — that stops audio on iOS and does not move the page.
  var PARK_AT = 0.08, PLAY_AT = 0.42;
  function visibleRatio(r) {
    if (!r || r.height < 2) return 0;
    var top = Math.max(r.top, 0), bot = Math.min(r.bottom, window.innerHeight || 0);
    return Math.max(0, bot - top) / r.height;
  }
  function postYouTubePause(f) {
    try {
      var win = f.contentWindow; if (!win) return;
      win.postMessage('{"event":"listening","id":1,"channel":"widget"}', '*');
      win.postMessage(JSON.stringify({ event: 'command', func: 'pauseVideo', args: '' }), '*');
      f.setAttribute('data-pause-sent', '1');
    } catch (e) {}
  }
  function killMedia(root) {
    $$('video', root).forEach(function (v) {
      if (v === document.pictureInPictureElement || v.webkitPresentationMode === 'picture-in-picture') return;
      try { v.pause(); v.removeAttribute('src'); v.load(); } catch (e) {}
    });
    $$('iframe', root).forEach(function (f) {
      var src = f.getAttribute('src') || '';
      if (/youtube(?:-nocookie)?\.com\/embed\//.test(src)) postYouTubePause(f);
      try { f.src = 'about:blank'; } catch (e) {}
    });
  }
  function mountSlot(slot) {
    if (!slot || document.body.classList.contains('no-videos')) return;
    slot.removeAttribute('data-parked');
    slot.setAttribute('data-done', '1');
    var t = slot.getAttribute('data-type'), src = slot.getAttribute('data-src') || '', title = slot.getAttribute('data-title') || 'Video';
    if (t === 'x') { slot.innerHTML = '<blockquote class="twitter-tweet" data-dnt="true" data-conversation="none" data-theme="' + tweetTheme() + '"><a href="' + esc(src) + '">' + esc(title) + '</a></blockquote>'; loadX(slot); }
    else if (t === 'file') { slot.innerHTML = '<video controls playsinline webkit-playsinline preload="metadata" src="' + esc(src) + '"></video>'; }
    else {
      var iframeSrc = src;
      if (t === 'youtube' && iframeSrc.indexOf('enablejsapi=1') === -1) iframeSrc += (iframeSrc.indexOf('?') === -1 ? '?' : '&') + 'enablejsapi=1&rel=0';
      slot.innerHTML = '<iframe src="' + esc(iframeSrc) + '" title="' + esc(title) + '" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>';
    }
    var locked = parseFloat(slot.getAttribute('data-lock-h') || '0');
    if (locked) {
      var release = function () { if (!slot.isConnected) return; if (slot.getBoundingClientRect().height + 1 >= locked) { slot.style.minHeight = ''; slot.removeAttribute('data-lock-h'); } };
      setTimeout(release, 350); setTimeout(release, 1400);
    }
  }
  function parkHard(host) {
    var h = host.getBoundingClientRect().height;
    $$('iframe', host).forEach(function (f) {
      var src = f.getAttribute('src') || '';
      if (/youtube(?:-nocookie)?\.com\/embed\//.test(src)) postYouTubePause(f);
      try { f.src = 'about:blank'; } catch (e) {}
    });
    $$('video', host).forEach(function (v) { try { v.pause(); v.removeAttribute('src'); v.load(); } catch (e) {} });
    if (h > 2) { host.style.minHeight = h + 'px'; host.setAttribute('data-lock-h', String(Math.round(h))); }
    host.innerHTML = '<button type="button" class="vpark" aria-label="Play video"><span aria-hidden="true">&#9654;</span> Play video</button>';
    host.setAttribute('data-parked', 'hard'); host.setAttribute('data-done', '1');
  }
  function park(host) {
    if (!host || host.getAttribute('data-parked')) return;
    var type = host.getAttribute('data-type') || '';
    var frames = $$('iframe', host), videos = $$('video', host);
    var yt = false, foreign = false;
    frames.forEach(function (f) {
      var src = f.getAttribute('src') || '';
      if (/youtube(?:-nocookie)?\.com\/embed\//.test(src) || type === 'youtube') yt = true;
      else if (src && src.indexOf('about:blank') !== 0) foreign = true;
    });
    if (type === 'x' || type === 'iframe' || foreign || host.querySelector('blockquote.twitter-tweet')) { parkHard(host); return; }
    var pausedNative = false;
    videos.forEach(function (v) {
      if (v === document.pictureInPictureElement || v.webkitPresentationMode === 'picture-in-picture') return;
      try { v.pause(); pausedNative = true; } catch (e) {}
    });
    if (yt) frames.forEach(function (f) { postYouTubePause(f); setTimeout(function () { if (f.isConnected) postYouTubePause(f); }, 250); });
    if (pausedNative || yt) host.setAttribute('data-parked', 'soft');
  }
  function addHold(host, reason) {
    var parts = (host.getAttribute('data-hold') || '').split(',').filter(Boolean);
    if (parts.indexOf(reason) === -1) parts.push(reason);
    host.setAttribute('data-hold', parts.join(','));
  }
  function releaseHold(reason) {
    $$('[data-hold]').forEach(function (h) {
      var parts = (h.getAttribute('data-hold') || '').split(',').filter(function (x) { return x && x !== reason; });
      if (parts.length) h.setAttribute('data-hold', parts.join(',')); else h.removeAttribute('data-hold');
    });
    scheduleScan();
  }
  function storyOpen() { var m = document.getElementById('story'); return !!(m && !m.hidden); }
  function consider(slot) {
    if (!slot || slot.getAttribute('data-hold') || document.body.classList.contains('no-videos')) return;
    if (storyOpen() && !slot.closest('#story')) return;
    var vis = visibleRatio(slot.getBoundingClientRect()), parked = slot.getAttribute('data-parked');
    if (parked === 'hard') { if (vis >= PLAY_AT) mountSlot(slot); return; }
    if (parked === 'soft') { if (vis >= PLAY_AT) slot.removeAttribute('data-parked'); return; }
    if (!slot.getAttribute('data-done')) { if (vis >= 0.2) mountSlot(slot); return; }
    if (vis < PARK_AT) park(slot);
  }
  var hydrIO = ('IntersectionObserver' in window) ? new IntersectionObserver(function (es) { es.forEach(function (en) { consider(en.target); }); }, { rootMargin: '240px 0px', threshold: [0, 0.08, 0.2, 0.42, 0.75] }) : null;
  function observeSlots(root) { $$('.vslot', root).forEach(function (el) { if (hydrIO) hydrIO.observe(el); consider(el); }); }
  function hydrateVisible(root) { $$('.vslot', root).forEach(consider); }
  var scanQueued = false;
  function scheduleScan() { if (scanQueued) return; scanQueued = true; requestAnimationFrame(function () { scanQueued = false; $$('.vslot').forEach(consider); }); }
  document.addEventListener('scroll', scheduleScan, { capture: true, passive: true });
  window.addEventListener('resize', scheduleScan, { passive: true });
  window.addEventListener('pageshow', scheduleScan);
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) $$('.vslot').forEach(function (s) { if (s.querySelector('iframe,video,blockquote')) { addHold(s, 'vis'); park(s); } });
    else releaseHold('vis');
  });
  window.addEventListener('pagehide', function () { $$('.vslot').forEach(function (s) { if (!s.getAttribute('data-parked')) park(s); }); });
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest('.vpark'); if (!b) return;
    ev.preventDefault(); ev.stopPropagation();
    var host = b.closest('.vslot, figure.vid'); if (host) mountSlot(host);
  });
  // source list expand
  document.addEventListener('click', function (ev) { var b = ev.target.closest('[data-srcs]'); if (!b) return; ev.preventDefault(); ev.stopPropagation(); var l = document.getElementById(b.getAttribute('data-srcs')); if (l) { l.hidden = !l.hidden; b.setAttribute('aria-expanded', String(!l.hidden)); } });

  // ---------- header: auto-hide on scroll down, reveal on scroll up; tap brand -> top ----------
  var top = $('.top'), lastY = window.scrollY, ticking = false;
  function onScroll() {
    var y = window.scrollY;
    if (top && !document.body.classList.contains('locked')) {
      if (y > lastY + 6 && y > 140) top.classList.add('hide'); else if (y < lastY - 6 || y < 60) top.classList.remove('hide');
      document.documentElement.style.setProperty('--stick', (top.classList.contains('hide') ? 0 : top.offsetHeight) + 'px');
    }
    lastY = y; updatePill(); ticking = false;
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  var brand = $('.brand');
  if (brand && $('#feed')) brand.addEventListener('click', function (e) { if (window.scrollY > 10) { e.preventDefault(); window.scrollTo({ top: 0, behavior: 'smooth' }); } });

  // ---------- X embeds ----------
  var xLoaded = false;
  function loadX(root) {
    $$('blockquote.twitter-tweet', root).forEach(function (b) { b.setAttribute('data-theme', tweetTheme()); });
    if (location.protocol === 'file:' || !root.querySelector('blockquote.twitter-tweet')) return;
    if (window.twttr && window.twttr.widgets) { window.twttr.widgets.load(root); return; }
    if (xLoaded) { var w = setInterval(function () { if (window.twttr && window.twttr.widgets) { clearInterval(w); window.twttr.widgets.load(root); } }, 300); setTimeout(function () { clearInterval(w); }, 15000); return; } xLoaded = true;
    var s = document.createElement('script'); s.src = 'https://platform.x.com/widgets.js'; s.async = true; document.body.appendChild(s);
  }
  applyPrefs(); observeSlots(document);
  if (!$('#feed')) { loadX(document); return; }

  // ================= FEED =================
  var MODE = document.body.getAttribute('data-mode') || 'feed';
  var I = window.STEUK_INDEX || [], BY = {}; I.forEach(function (x, k) { BY[x.i] = x; x._k = k; });
  var SHARDS = {}, STORE = {};
  function loadShard(m) {
    if (!SHARDS[m]) SHARDS[m] = fetch(withVersion(ROOT + 'data/incidents/' + m + '.json')).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) { j.incidents.forEach(function (x) { STORE[x.id] = x; }); return j; })
      .catch(function (e) { delete SHARDS[m]; throw e; });
    return SHARDS[m];
  }
  function getStory(id) { var x = BY[id]; if (!x) return Promise.resolve(null); return loadShard(x.d.slice(0, 7)).then(function () { return STORE[id] || null; }); }

  var feed = $('#feed'), sentinel = $('#sentinel'), statusEl = $('#status');
  var st = { q: '', time: 'all', day: '', week: '', month: '', year: '', region: '', stage: '', tier: '', cat: '', video: false, tab: 'latest' };
  var params = new URLSearchParams(location.search);
  ['q', 'day', 'week', 'month', 'year', 'region', 'stage', 'tier', 'cat', 'tab'].forEach(function (k) { if (params.get(k)) st[k] = params.get(k); });
  if (st.day) st.time = 'day'; else if (st.week) st.time = 'week'; else if (st.month) st.time = 'month'; else if (st.year) st.time = 'year';

  function weekRange(v) { if (!v) return null; var d = pd(v), dow = (d.getUTCDay() + 6) % 7; var a = new Date(d.getTime() - dow * 864e5); return [iso(a), iso(new Date(a.getTime() + 6 * 864e5))]; }
  function match(x) {
    if (MODE === 'videos') { if (!x.e) return false; }
    else if (x.o) return false;
    if (st.video && !x.x) return false;
    if (st.tab === 'fresh' && x.g !== 'Breaking' && x.g !== 'Fresh') return false;
    if (st.tab === 'convicted' && x.g !== 'Convicted') return false;
    if (st.tab === 'saved' && savedList().indexOf(x.i) === -1) return false;
    if (st.stage && (st.stage === 'BF' ? (x.g !== 'Breaking' && x.g !== 'Fresh') : x.g !== st.stage)) return false;
    if (st.tier && x.v !== st.tier) return false;
    if (st.cat && x.c !== st.cat) return false;
    if (st.region && x.r !== st.region) return false;
    if (st.time === 'day' && st.day && x.d !== st.day) return false;
    if (st.time === 'week' && st.week) { var w = weekRange(st.week); if (x.d < w[0] || x.d > w[1]) return false; }
    if (st.time === 'month' && st.month && x.d.slice(0, 7) !== st.month) return false;
    if (st.time === 'year' && st.year && x.d.slice(0, 4) !== st.year) return false;
    if (st.q) { var hay = x._h || (x._h = (x.t + ' ' + x.l + ' ' + x.r + ' ' + x.n + ' ' + x.p + ' ' + x.k + ' ' + (CAT[x.c] || '') + ' ' + x.g + ' ' + x.d).toLowerCase()); var ws = st.q.toLowerCase().split(/\s+/); for (var k = 0; k < ws.length; k++) if (ws[k] && hay.indexOf(ws[k]) === -1) return false; }
    return true;
  }

  // ---------- rendering ----------
  function stagePill(g) { return '<span class="st st-' + esc(g) + '">' + esc(g) + '</span>'; }
  function videoHTML(v) {
    if (v && v.embeddable) return vslot(v);
    var u = (v && v.url) || '', t = esc((v && v.title) || 'Video');
    return '<a class="vidcard" href="' + esc(u) + '" rel="noopener" target="_blank">&#9654;&nbsp; ' + t + '</a>';
  }
  function photo(s) { return s.image_url ? '<div class="ph"><img src="' + esc(s.image_url) + '" alt="' + esc(s.image_alt || s.title) + '" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.parentNode.remove()"></div>' : ''; }
  function embedOf(s) { return (s.videos || []).filter(function (v) { return v.embeddable; })[0] || null; }
  function vslot(v) {
    if (!v) return '';
    var t = v.embed_type, src = v.url;
    if (t === 'youtube') { var y = /(?:youtube\.com\/(?:watch\?v=|embed\/|shorts\/)|youtu\.be\/)([\w-]{11})/.exec(v.embed_url || v.url); src = 'https://www.youtube-nocookie.com/embed/' + (y ? y[1] : '') + '?enablejsapi=1&rel=0'; }
    else if (t === 'iframe' || t === 'file') src = v.embed_url || v.url;
    return '<div class="vslot vs-' + esc(t) + '" data-type="' + esc(t) + '" data-src="' + esc(src) + '" data-title="' + esc(v.title || 'Video') + '"><span class="vload">Loading video&hellip;</span></div>';
  }
  function stamp(s) { return (s.stage_tag === 'Convicted' && s.offence_period) ? '<p class="stamp">Offence: ' + esc(fmtYM(s.offence_period)) + ' &rarr; ' + (s.stage === 'Sentenced' ? 'Sentenced' : 'Convicted') + ': ' + esc(fmtYM(s.date.slice(0, 7))) + '</p>' : ''; }
  function threads(s) {
    var h = '';
    if (s.original_fresh_id && BY[s.original_fresh_id]) { var o = BY[s.original_fresh_id]; h += '<a class="thread" href="#story-' + esc(o.i) + '">&#8627; Originally reported ' + (o.g === 'Charged' ? 'as a charge' : 'fresh') + ' on <b>' + esc(fmtShort(o.d)) + '</b> &mdash; ' + esc(o.t) + '</a>'; }
    (s.later_update_ids || []).slice(0, 1).forEach(function (id) { var o = BY[id]; if (o) h += '<a class="thread" href="#story-' + esc(o.i) + '">&#8618; Later update: <b>Convicted ' + esc(fmtShort(o.d)) + '</b> &mdash; ' + esc(o.t) + '</a>'; });
    return h;
  }
  function mono(name) { var w = String(name || '?').replace(/\(.*?\)/g, '').replace(/^The\s+/i, '').trim().split(/[\s\/]+/).filter(Boolean); return esc(((w[0] || '?')[0] + (w[1] ? w[1][0] : '')).toUpperCase()); }
  function rel(d) { var latest = I.length ? I[0].d : d, n = Math.round((pd(latest) - pd(d)) / 864e5); return n <= 0 ? 'Today' : n === 1 ? 'Yesterday' : n < 7 ? n + 'd ago' : fmtShort(d); }
  function hostOf(u) { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return ''; } }
  function srcList(s, open) {
    var lid = 'src-' + s.id;
    return '<ul class="srcx" id="' + esc(lid) + '"' + (open ? '' : ' hidden') + '>' + (s.sources || []).map(function (x) { return '<li><a href="' + esc(x.url) + '" rel="noopener" target="_blank"><b>' + esc(x.publisher || hostOf(x.url)) + '</b> <span>' + esc(x.title && x.title !== s.title ? x.title : hostOf(x.url)) + '</span> <i aria-hidden="true">&#8599;</i></a></li>'; }).join('') + '</ul>';
  }
  function postHTML(s) {
    var n = (s.sources || []).length, sv = isSaved(s.id), prim = (s.sources || [])[0] || {}, emb = embedOf(s);
    var linkVid = !emb && (s.videos || []).length ? (s.videos[0]) : null;
    var head = '<div class="ph-head"><span class="mono-b" aria-hidden="true">' + mono(prim.publisher) + '</span><span class="who"><b>' + esc(prim.publisher || 'Source') + '</b><span class="sub2">' + tierMark(s) + ' &middot; ' + esc(s.location || s.region) + ' &middot; <time datetime="' + s.date + '" title="' + esc(fmtLong(s.date)) + '">' + esc(rel(s.date)) + '</time></span></span>' + stagePill(s.stage_tag || 'Fresh') + '</div>';
    var social = s.videos_only ? '<p class="social-tag">Tier 3 social video</p>' : '';
    var media = (emb ? vslot(emb) : '') + photo(s);
    var vids = MODE === 'videos';
    return '<article class="post' + (emb ? ' hasv' : '') + '" data-id="' + esc(s.id) + '" tabindex="0" aria-label="' + esc(s.title) + '">' + head + social +
      '<h3>' + esc(s.title) + '</h3><p class="ex">' + esc(s.summary) + '</p>' + media + stamp(s) + threads(s) +
      (linkVid ? '<a class="vidout" href="' + esc(linkVid.url) + '" rel="noopener" target="_blank">&#9654;&nbsp; Watch the video at ' + esc(hostOf(linkVid.url)) + ' &#8599;</a>' : '') +
      (vids ? '<div class="srcs-on"><span class="lbl">Sources</span>' + srcList(s, true) + '</div>' : '') +
      '<div class="acts">' +
      (vids ? '' : '<a class="prim" href="' + esc(prim.url) + '" rel="noopener" target="_blank">' + esc(hostOf(prim.url)) + ' &#8599;</a>' + (n > 1 ? '<button class="more" data-srcs="src-' + esc(s.id) + '" aria-expanded="false">+' + (n - 1) + ' source' + (n > 2 ? 's' : '') + '</button>' : '')) +
      '<button class="sv r" data-save="' + esc(s.id) + '" aria-pressed="' + sv + '" aria-label="Save story"><span aria-hidden="true">' + (sv ? '&#9733;' : '&#9734;') + '</span><span>' + (sv ? 'Saved' : 'Save') + '</span></button>' +
      '<button data-share="' + esc(s.id) + '" data-title="' + esc(s.title) + '" aria-label="Share story"><span aria-hidden="true">&#8599;</span><span>Share</span></button></div>' +
      (vids || n < 2 ? '' : srcList(s, false)) + '</article>';
  }

  var list = [], pos = 0, lastDay = '', loading = false, gen = 0, PAGE = 12;
  function skel(n) { var h = ''; for (var k = 0; k < n; k++) h += '<div class="skel" aria-hidden="true"><i style="width:40%"></i><i></i><i></i>' + (k === 0 ? '<i></i>' : '') + '</div>'; return h; }
  function dayCount(d) { var c = 0; for (var k = 0; k < list.length; k++) { if (list[k].d === d) c++; else if (list[k].d < d) break; } return c; }
  function more() {
    if (loading || pos >= list.length) return;
    loading = true; var my = gen, slice = list.slice(pos, pos + PAGE);
    sentinel.innerHTML = skel(2);
    var months = {}; slice.forEach(function (x) { months[x.d.slice(0, 7)] = 1; });
    Promise.all(Object.keys(months).map(loadShard)).then(function () {
      if (my !== gen) return;
      var html = '';
      slice.forEach(function (x) {
        var s = STORE[x.i]; if (!s) return;
        if (x.d !== lastDay) { lastDay = x.d; var c = dayCount(x.d); html += '<h2 class="dh" data-d="' + x.d + '"><span>' + esc(fmtLong(x.d)) + '</span><a href="' + ROOT + 'days/' + x.d + '.html">' + c + ' stor' + (c === 1 ? 'y' : 'ies') + '</a></h2>'; }
        html += postHTML(s);
      });
      var frag = document.createElement('div'); frag.innerHTML = html;
      while (frag.firstChild) feed.appendChild(frag.firstChild);
      pos += slice.length; loading = false;
      observeSlots(feed);
      sentinel.innerHTML = pos >= list.length ? '<p class="end">' + (list.length ? 'You have reached the start of the archive for this view.' : '') + '</p>' : skel(1);
      if (pos < list.length && sentinel.getBoundingClientRect().top < innerHeight + 900) more();
    }).catch(function () {
      loading = false;
      sentinel.innerHTML = '<p class="end">Stories could not be loaded' + (location.protocol === 'file:' ? ' from a local file. Open the site over http(s).' : '. <button class="lnk" id="retry">Retry</button>') + '</p>';
      var r = $('#retry'); if (r) r.onclick = more;
    });
  }
  function reset() {
    gen++; loading = false; list = I.filter(match);
    if (MODE === 'videos') list.sort(function (a, b) {
      if (a.d !== b.d) return a.d < b.d ? 1 : -1;
      var ka = a.a || '', kb = b.a || '';
      if (ka !== kb) return ka < kb ? 1 : -1;
      return a._k - b._k;
    });
    pos = 0; lastDay = ''; feed.innerHTML = '';
    var active = activeCount();
    statusEl.innerHTML = '<span><span class="num">' + list.length.toLocaleString('en-GB') + '</span> ' + (MODE === 'videos' ? 'video stor' : 'stor') + (list.length === 1 ? 'y' : 'ies') + (active || st.tab !== 'latest' ? ' match' : ' &middot; newest first') + '</span>' + (active ? '<button class="lnk" id="clear2">Clear filters</button>' : '');
    var c2 = $('#clear2'); if (c2) c2.onclick = clearAll;
    var fb = $('#fcount'); if (fb) fb.textContent = active ? active : '';
    if (!list.length) { sentinel.innerHTML = '<p class="empty">' + (st.tab === 'saved' ? 'Nothing saved yet. Tap Save on any story to keep it here.' : 'No stories match these filters.') + '</p>'; return; }
    sentinel.innerHTML = skel(3); more();
  }
  function activeCount() { var n = 0; if (st.q) n++; if (st.time !== 'all' && (st[st.time])) n++; ['region', 'stage', 'tier', 'cat'].forEach(function (k) { if (st[k]) n++; }); if (st.video && MODE !== 'videos') n++; return n; }
  if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { if (es[0].isIntersecting) more(); }, { rootMargin: '1200px 0px' }).observe(sentinel);
  else window.addEventListener('scroll', function () { if (sentinel.getBoundingClientRect().top < innerHeight + 1200) more(); });

  // ---------- sticky date pill ----------
  var pill = $('#datepill');
  function updatePill() {
    if (!pill) return; var hs = feed.querySelectorAll('.dh'), cur = null, lim = (parseInt(getComputedStyle(document.documentElement).getPropertyValue('--stick')) || 94) + 30;
    for (var k = 0; k < hs.length; k++) { if (hs[k].getBoundingClientRect().top < lim) cur = hs[k]; else break; }
    if (cur && window.scrollY > 300) { pill.firstChild.textContent = fmtLong(cur.getAttribute('data-d')); pill.classList.add('on'); } else pill.classList.remove('on');
  }

  // ---------- controls ----------
  var q = $('#q'), tmr;
  if (q) { q.value = st.q; q.addEventListener('input', function () { clearTimeout(tmr); tmr = setTimeout(function () { st.q = q.value.trim(); reset(); }, 160); }); }
  var fbtn = $('#fbtn'), drawer = $('#drawer');
  if (fbtn) fbtn.addEventListener('click', function () { var o = drawer.hidden; drawer.hidden = !o; fbtn.setAttribute('aria-expanded', String(o)); });
  function setTime(t) { st.time = t; $$('#seg button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-t') === t)); }); ['day', 'week', 'month', 'year'].forEach(function (k) { var w = $('#w-' + k); if (w) w.hidden = k !== t; }); }
  $$('#seg button').forEach(function (b) { b.addEventListener('click', function () { setTime(b.getAttribute('data-t')); reset(); }); });
  function bind(id, key, isChk) { var el = $('#' + id); if (!el) return; if (isChk) el.checked = !!st[key]; else el.value = st[key] || ''; el.addEventListener('change', function () { st[key] = isChk ? el.checked : el.value; reset(); }); }
  bind('f-day', 'day'); bind('f-week', 'week'); bind('f-month', 'month'); bind('f-year', 'year'); bind('f-region', 'region'); bind('f-stage', 'stage'); bind('f-tier', 'tier'); bind('f-cat', 'cat'); if (MODE !== 'videos') bind('f-video', 'video', true);
  setTime(st.time);
  function clearAll() { st.q = ''; if (q) q.value = ''; ['day', 'week', 'month', 'year', 'region', 'stage', 'tier', 'cat'].forEach(function (k) { st[k] = ''; var el = $('#f-' + k); if (el) el.value = ''; }); if (MODE !== 'videos') { st.video = false; var v = $('#f-video'); if (v) v.checked = false; } setTime('all'); reset(); }
  var cl = $('#clear'); if (cl) cl.addEventListener('click', clearAll);
  function setTab(t) { st.tab = t; $$('.tabs [data-tab]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-tab') === t)); }); }
  $$('.tabs [data-tab]').forEach(function (b) { b.addEventListener('click', function () { setTab(b.getAttribute('data-tab')); reset(); window.scrollTo({ top: 0 }); }); });
  var fq = $('#tab-filters'); if (fq) fq.addEventListener('click', function () { if (drawer.hidden) fbtn.click(); window.scrollTo({ top: 0, behavior: 'smooth' }); setTimeout(function () { var r = $('#f-region'); if (r) r.focus(); }, 250); });
  var sn = $('#saved-n'); if (sn) sn.textContent = savedList().length || '';
  setTab(st.tab);
  var strip = $('#strip'); if (strip) { try { if (localStorage.getItem('steuk_strip_off')) strip.hidden = true; } catch (e) {} var sx = $('.x', strip); if (sx) sx.onclick = function () { strip.hidden = true; try { localStorage.setItem('steuk_strip_off', '1'); } catch (e) {} }; }

  // ---------- story sheet ----------
  var modal = $('#story'), sheet = $('.sheet', modal), scrollY0 = 0, openedHere = false, lastFocus = null;
  function lock() {
    if (document.body.classList.contains('locked')) return;
    scrollY0 = window.scrollY; document.body.style.top = (-scrollY0) + 'px'; document.body.classList.add('locked');
    var sheetEl = $('.sheet', modal);
    $$('.vslot').forEach(function (s) { if (sheetEl && sheetEl.contains(s)) return; addHold(s, 'sheet'); park(s); });
  }
  function unlock() { if (!document.body.classList.contains('locked')) return; document.body.classList.remove('locked'); document.body.style.top = ''; window.scrollTo(0, scrollY0); }
  function linkBtn(id, label) { var o = BY[id]; if (!o) return ''; return '<a class="lk" href="#story-' + esc(id) + '"><small>' + esc(label) + ' &middot; ' + esc(fmtShort(o.d)) + ' &middot; ' + esc(o.g) + '</small>' + esc(o.t) + ' &rarr;</a>'; }
  function sheetHTML(s) {
    var srcs = (s.sources || []).map(function (x, k) {
      var host = ''; try { host = new URL(x.url).hostname.replace(/^www\./, ''); } catch (e) {}
      var showT = x.title && x.title !== s.title;
      return '<li><a href="' + esc(x.url) + '" rel="noopener" target="_blank"><span style="flex:1"><b>' + esc(x.publisher || host) + (k === 0 ? '<em>Primary</em>' : '') + (x.tier === 'tier1_official' ? '<em>Official</em>' : '') + '</b>' + (showT ? '<span>' + esc(x.title) + '</span>' : '') + '<span class="mono" style="font-size:12px">' + esc(host) + (x.published_date ? ' &middot; ' + esc(fmtShort(x.published_date)) : '') + '</span></span><span class="ext" aria-hidden="true">&#8599;</span></a></li>';
    }).join('');
    var facts = [['Date', fmtLong(s.date) + (s.date_basis && s.date_basis !== 'publication' ? ' (' + s.date_basis + ')' : '')], ['Location', [s.location, s.region, s.nation].filter(function (v, k, a) { return v && a.indexOf(v) === k; }).join(', ')], ['Category', CAT[s.category] || s.category], ['Stage', s.stage_tag + (s.stage && s.stage !== s.stage_tag ? ' (' + s.stage + ')' : '')], ['Verification', tierName(s)]];
    if (s.sentence) facts.push(['Outcome', s.sentence]);
    if (s.prosecution_status) facts.push(['Status', PSTATUS[s.prosecution_status] || s.prosecution_status]);
    if (s.first_reported && s.first_reported !== s.date) facts.push(['First reported', fmtShort(s.first_reported)]);
    var links = '';
    if (s.original_fresh_id) links += linkBtn(s.original_fresh_id, 'Original fresh report');
    (s.later_update_ids || []).forEach(function (id) { links += linkBtn(id, 'Later update: Convicted'); });
    (s.linked_story_ids || []).forEach(function (id) { if (id !== s.original_fresh_id && (s.later_update_ids || []).indexOf(id) === -1) links += linkBtn(id, 'Related report'); });
    var sv = isSaved(s.id);
    return '<div class="grab" aria-hidden="true"></div><div class="sbar2"><button data-save="' + esc(s.id) + '" aria-pressed="' + sv + '"><span aria-hidden="true">' + (sv ? '&#9733;' : '&#9734;') + '</span> <span>' + (sv ? 'Saved' : 'Save') + '</span></button><button data-share="' + esc(s.id) + '" data-title="' + esc(s.title) + '"><span aria-hidden="true">&#8599;</span> <span>Share</span></button><button class="cls" id="close" aria-label="Close story">&times;</button></div>' +
      '<div class="sd"><div class="meta">' + stagePill(s.stage_tag) + '<span class="dot' + (s.videos_only ? ' tier3' : (s.verification_tier === 'tier1_official' ? ' tier1' : '')) + '">' + esc(tierName(s)) + '</span><span class="dot">' + esc(CAT[s.category] || s.category) + '</span><time class="d">' + esc(fmtShort(s.date)) + '</time></div>' +
      (s.videos_only ? '<p class="social-tag">Tier 3 social video</p>' : '') +
      '<h2 id="story-title">' + esc(s.title) + '</h2>' + (s.image_url ? photo(s) + '<p class="cap">Photo: ' + esc(s.image_publisher || 'source publisher') + ', from the linked source article</p>' : '') +
      stamp(s) + (links ? '<div>' + links + '</div>' : '') +
      '<dl class="facts">' + facts.map(function (f) { return '<dt>' + esc(f[0]) + '</dt><dd>' + esc(f[1]) + '</dd>'; }).join('') + '</dl>' +
      '<div class="body"><p>' + esc(s.summary) + '</p></div>' +
      ((s.videos || []).length ? '<h4>Video</h4>' + s.videos.map(function (v) { return v.embeddable ? videoHTML(v) : '<a class="vidcard" href="' + esc(v.url) + '" rel="noopener" target="_blank">&#9654;&nbsp; ' + esc(v.title || 'Watch at source') + ' &#8599;</a>'; }).join('') : '') +
      '<h4>Sources (' + (s.sources || []).length + ')</h4><ul class="srcs">' + srcs + '</ul>' +
      '<p class="note" style="margin-top:14px">Summaries restate the publisher\'s own standfirst. People charged are presumed innocent unless convicted.</p></div>';
  }
  function openStory(id) {
    getStory(id).then(function (s) {
      if (!s) { closeSheet(); return; }
      killMedia(sheet);
      if (modal.hidden) lastFocus = document.activeElement;
      sheet.innerHTML = sheetHTML(s); sheet.scrollTop = 0; lock(); modal.hidden = false;
      document.title = s.title + ' | Safer Than Ever UK';
      $('#close').onclick = closeStory; observeSlots(sheet); setTimeout(function () { $('#close').focus({ preventScroll: true }); }, 30);
    }).catch(function () { toast('Story could not be loaded'); });
  }
  var baseTitle = document.title;
  function closeSheet() { if (modal.hidden) return; killMedia(sheet); modal.hidden = true; sheet.innerHTML = ''; unlock(); releaseHold('sheet'); document.title = baseTitle; if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true }); }
  function closeStory() { if (openedHere) { openedHere = false; history.back(); } else { history.replaceState(null, '', location.pathname + location.search); closeSheet(); } }
  function route() { var m = /^#story-(.+)$/.exec(location.hash); if (m) openStory(decodeURIComponent(m[1])); else closeSheet(); }
  window.addEventListener('hashchange', route);
  $('.bd', modal).addEventListener('click', closeStory);
  document.addEventListener('keydown', function (e) {
    if (modal.hidden) { if (e.key === 'Enter' && e.target.classList && e.target.classList.contains('post')) { openedHere = true; location.hash = 'story-' + e.target.getAttribute('data-id'); } return; }
    if (e.key === 'Escape') closeStory();
    if (e.key === 'Tab') { var f = $$('a,button,iframe', sheet); if (!f.length) return; var a = f[0], b = f[f.length - 1]; if (e.shiftKey && document.activeElement === a) { e.preventDefault(); b.focus(); } else if (!e.shiftKey && document.activeElement === b) { e.preventDefault(); a.focus(); } }
  });
  document.addEventListener('click', function (e) {
    var a = e.target.closest('a[href^="#story-"]');
    if (a) { e.preventDefault(); var id = a.getAttribute('href').slice(7); if (modal.hidden) { openedHere = true; location.hash = 'story-' + id; } else { history.replaceState(null, '', '#story-' + id); openStory(id); } return; }
    var p = e.target.closest('.post');
    if (p && !e.target.closest('a,button,iframe,blockquote,figure,video,.vslot,.srcx')) { openedHere = true; location.hash = 'story-' + p.getAttribute('data-id'); }
  });

  reset(); route();
})();
