// Safer Than Ever UK - endless chronological feed, story sheet, filters, saves, share. No frameworks.
(function () {
  'use strict';
  var CAT = {attempted_abduction:'Attempted abduction',murder_homicide:'Murder / homicide',knife_crime:'Knife crime',firearms_drugs:'Firearms & drugs',sexual_offences:'Sexual offences',domestic_abuse:'Domestic abuse',robbery:'Robbery',public_disorder:'Public disorder',violent_assault:'Violent assault',other_serious:'Other serious'};
  var TIER = {tier1_official:'Tier 1 Official',tier2_newsroom:'Tier 2 Press',tier3_video_evidence:'Tier 3 Video'};
  var PSTATUS = {no_prosecution_known_at_post_date:'No arrest or charge known when the footage was published'};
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
  function applyPrefs() { var p = prefs(); document.body.classList.toggle('no-photos', !p.photos); document.body.classList.toggle('no-videos', !p.videos);
    var a = $('#set-photos'), b = $('#set-videos'), c = $('#set-text'); if (a) a.checked = p.photos; if (b) b.checked = p.videos; if (c) c.checked = !p.photos && !p.videos;
    if (p.videos) setTimeout(function () { hydrateVisible(document); }, 30); }
  function setPrefs(p) { try { localStorage.setItem(PREF_KEY, JSON.stringify(p)); } catch (e) {} applyPrefs(); }
  var setBtn = $('#settings-btn'), setPanel = $('#settings');
  if (setBtn && setPanel) {
    setBtn.addEventListener('click', function (e) { e.stopPropagation(); var o = setPanel.hidden; setPanel.hidden = !o; setBtn.setAttribute('aria-expanded', String(o)); });
    document.addEventListener('click', function (e) { if (!setPanel.hidden && !e.target.closest('#settings') && !e.target.closest('#settings-btn')) { setPanel.hidden = true; setBtn.setAttribute('aria-expanded', 'false'); } });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !setPanel.hidden) { setPanel.hidden = true; setBtn.setAttribute('aria-expanded', 'false'); setBtn.focus(); } });
    $('#set-photos').addEventListener('change', function () { var p = prefs(); p.photos = this.checked; setPrefs(p); });
    $('#set-videos').addEventListener('change', function () { var p = prefs(); p.videos = this.checked; setPrefs(p); });
    $('#set-text').addEventListener('change', function () { setPrefs({ photos: !this.checked, videos: !this.checked }); toast(this.checked ? 'Clean text-only mode on' : 'Photos and videos on'); });
  }

  // ---------- lazy inline video hydration (iframes + X widgets only when near the viewport) ----------
  var hydrIO = ('IntersectionObserver' in window) ? new IntersectionObserver(function (es) { es.forEach(function (en) { if (en.isIntersecting) { hydrate(en.target); hydrIO.unobserve(en.target); } }); }, { rootMargin: '600px 0px' }) : null;
  function hydrate(slot) {
    if (slot.getAttribute('data-done') || document.body.classList.contains('no-videos')) return;
    slot.setAttribute('data-done', '1');
    var t = slot.getAttribute('data-type'), src = slot.getAttribute('data-src'), title = slot.getAttribute('data-title') || 'Video';
    if (t === 'x') { slot.innerHTML = '<blockquote class="twitter-tweet" data-dnt="true" data-conversation="none" data-theme="light"><a href="' + esc(src) + '">' + esc(title) + '</a></blockquote>'; loadX(slot); }
    else if (t === 'file') { slot.innerHTML = '<video controls playsinline preload="metadata" src="' + esc(src) + '"></video>'; }
    else { slot.innerHTML = '<iframe src="' + esc(src) + '" title="' + esc(title) + '" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>'; }
  }
  function observeSlots(root) { $$('.vslot:not([data-done])', root).forEach(function (el) { if (hydrIO) hydrIO.observe(el); else hydrate(el); }); }
  function hydrateVisible(root) { $$('.vslot:not([data-done])', root).forEach(function (el) { var r = el.getBoundingClientRect(); if (r.top < innerHeight + 600 && r.bottom > -600) hydrate(el); else if (hydrIO) hydrIO.observe(el); }); }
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
    if (!SHARDS[m]) SHARDS[m] = fetch(ROOT + 'data/incidents/' + m + '.json').then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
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
    if (MODE === 'videos' && !x.e) return false;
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
    var u = v.url || '', t = esc(v.title || 'Video'), em = v.embed_url || '';
    var y = /(?:youtube\.com\/(?:watch\?v=|embed\/|shorts\/)|youtu\.be\/)([\w-]{11})/.exec(em || u);
    if (/^https:\/\/mnd-assets\.mynewsdesk/.test(em)) return '<figure class="vid"><iframe loading="lazy" src="' + esc(em) + '" title="' + t + '" allowfullscreen></iframe><figcaption>' + t + '</figcaption></figure>';
    if (y) return '<figure class="vid"><iframe loading="lazy" src="https://www.youtube-nocookie.com/embed/' + y[1] + '" title="' + t + '" allow="encrypted-media; picture-in-picture" allowfullscreen></iframe><figcaption>' + t + '</figcaption></figure>';
    if (/(x|twitter)\.com\/[^\/]+\/status\/\d+/.test(u)) return '<blockquote class="twitter-tweet" data-dnt="true" data-theme="light"><a href="' + esc(u) + '">' + t + '</a></blockquote>';
    return '<a class="vidcard" href="' + esc(u) + '" rel="noopener" target="_blank">&#9654;&nbsp; ' + t + '</a>';
  }
  function photo(s) { return s.image_url ? '<div class="ph"><img src="' + esc(s.image_url) + '" alt="' + esc(s.image_alt || s.title) + '" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.parentNode.remove()"></div>' : ''; }
  function embedOf(s) { return (s.videos || []).filter(function (v) { return v.embeddable; })[0] || null; }
  function vslot(v) {
    if (!v) return '';
    var t = v.embed_type, src = v.url;
    if (t === 'youtube') { var y = /(?:youtube\.com\/(?:watch\?v=|embed\/|shorts\/)|youtu\.be\/)([\w-]{11})/.exec(v.embed_url || v.url); src = 'https://www.youtube-nocookie.com/embed/' + (y ? y[1] : ''); }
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
    var head = '<div class="ph-head"><span class="mono-b" aria-hidden="true">' + mono(prim.publisher) + '</span><span class="who"><b>' + esc(prim.publisher || 'Source') + '</b><span class="sub2"><span class="' + (s.verification_tier === 'tier1_official' ? 'tier1' : '') + '">' + esc(TIER[s.verification_tier] || '') + '</span> &middot; ' + esc(s.location || s.region) + ' &middot; <time datetime="' + s.date + '" title="' + esc(fmtLong(s.date)) + '">' + esc(rel(s.date)) + '</time></span></span>' + stagePill(s.stage_tag || 'Fresh') + '</div>';
    var media = (emb ? vslot(emb) : '') + photo(s);
    var vids = MODE === 'videos';
    return '<article class="post' + (emb ? ' hasv' : '') + '" data-id="' + esc(s.id) + '" tabindex="0" aria-label="' + esc(s.title) + '">' + head +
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
    gen++; loading = false; list = I.filter(match); pos = 0; lastDay = ''; feed.innerHTML = '';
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
  function lock() { if (document.body.classList.contains('locked')) return; scrollY0 = window.scrollY; document.body.style.top = (-scrollY0) + 'px'; document.body.classList.add('locked'); }
  function unlock() { if (!document.body.classList.contains('locked')) return; document.body.classList.remove('locked'); document.body.style.top = ''; window.scrollTo(0, scrollY0); }
  function linkBtn(id, label) { var o = BY[id]; if (!o) return ''; return '<a class="lk" href="#story-' + esc(id) + '"><small>' + esc(label) + ' &middot; ' + esc(fmtShort(o.d)) + ' &middot; ' + esc(o.g) + '</small>' + esc(o.t) + ' &rarr;</a>'; }
  function sheetHTML(s) {
    var srcs = (s.sources || []).map(function (x, k) {
      var host = ''; try { host = new URL(x.url).hostname.replace(/^www\./, ''); } catch (e) {}
      var showT = x.title && x.title !== s.title;
      return '<li><a href="' + esc(x.url) + '" rel="noopener" target="_blank"><span style="flex:1"><b>' + esc(x.publisher || host) + (k === 0 ? '<em>Primary</em>' : '') + (x.tier === 'tier1_official' ? '<em>Official</em>' : '') + '</b>' + (showT ? '<span>' + esc(x.title) + '</span>' : '') + '<span class="mono" style="font-size:12px">' + esc(host) + (x.published_date ? ' &middot; ' + esc(fmtShort(x.published_date)) : '') + '</span></span><span class="ext" aria-hidden="true">&#8599;</span></a></li>';
    }).join('');
    var facts = [['Date', fmtLong(s.date) + (s.date_basis && s.date_basis !== 'publication' ? ' (' + s.date_basis + ')' : '')], ['Location', [s.location, s.region, s.nation].filter(function (v, k, a) { return v && a.indexOf(v) === k; }).join(', ')], ['Category', CAT[s.category] || s.category], ['Stage', s.stage_tag + (s.stage && s.stage !== s.stage_tag ? ' (' + s.stage + ')' : '')], ['Verification', TIER[s.verification_tier]]];
    if (s.sentence) facts.push(['Outcome', s.sentence]);
    if (s.prosecution_status) facts.push(['Status', PSTATUS[s.prosecution_status] || s.prosecution_status]);
    if (s.first_reported && s.first_reported !== s.date) facts.push(['First reported', fmtShort(s.first_reported)]);
    var links = '';
    if (s.original_fresh_id) links += linkBtn(s.original_fresh_id, 'Original fresh report');
    (s.later_update_ids || []).forEach(function (id) { links += linkBtn(id, 'Later update: Convicted'); });
    (s.linked_story_ids || []).forEach(function (id) { if (id !== s.original_fresh_id && (s.later_update_ids || []).indexOf(id) === -1) links += linkBtn(id, 'Related report'); });
    var sv = isSaved(s.id);
    return '<div class="grab" aria-hidden="true"></div><div class="sbar2"><button data-save="' + esc(s.id) + '" aria-pressed="' + sv + '"><span aria-hidden="true">' + (sv ? '&#9733;' : '&#9734;') + '</span> <span>' + (sv ? 'Saved' : 'Save') + '</span></button><button data-share="' + esc(s.id) + '" data-title="' + esc(s.title) + '"><span aria-hidden="true">&#8599;</span> <span>Share</span></button><button class="cls" id="close" aria-label="Close story">&times;</button></div>' +
      '<div class="sd"><div class="meta">' + stagePill(s.stage_tag) + '<span class="dot' + (s.verification_tier === 'tier1_official' ? ' tier1' : '') + '">' + esc(TIER[s.verification_tier]) + '</span><span class="dot">' + esc(CAT[s.category]) + '</span><time class="d">' + esc(fmtShort(s.date)) + '</time></div>' +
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
      if (modal.hidden) lastFocus = document.activeElement;
      sheet.innerHTML = sheetHTML(s); sheet.scrollTop = 0; lock(); modal.hidden = false;
      document.title = s.title + ' | Safer Than Ever UK';
      $('#close').onclick = closeStory; loadX(sheet); setTimeout(function () { $('#close').focus({ preventScroll: true }); }, 30);
    }).catch(function () { toast('Story could not be loaded'); });
  }
  var baseTitle = document.title;
  function closeSheet() { if (modal.hidden) return; modal.hidden = true; sheet.innerHTML = ''; unlock(); document.title = baseTitle; if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true }); }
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
