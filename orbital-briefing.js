/* ORBITAL BRIEFING — 60s saucer fly-through of one archive day. 2D list is the first frame. */
(function () {
  'use strict';
  if (window.STEUK_BOOT_BRIEF) return;

  function reduced() { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }
  function lowEnd() {
    try {
      var c = document.createElement('canvas');
      return !(c.getContext('webgl2') || c.getContext('webgl'));
    } catch (e) { return true; }
  }

  function boot() {
    var root = document.getElementById('briefing');
    if (!root || root.getAttribute('data-booted') === '1') return;
    root.setAttribute('data-booted', '1');
    var packRoot = window.STEUK_BRIEF;
    if (!packRoot) {
      var s = document.createElement('script');
      var base = document.body.getAttribute('data-root') || '';
      var ver = document.body.getAttribute('data-v') || '';
      s.src = base + 'data/briefing.js' + (ver ? '?v=' + encodeURIComponent(ver) : '');
      s.onload = function () { if (window.STEUK_BRIEF) boot(); };
      document.head.appendChild(s);
      return;
    }
    var params = new URLSearchParams(location.search);
    var day = params.get('d') || root.getAttribute('data-day') || packRoot.default_day;
    var pack = (packRoot.days && packRoot.days[day]) || null;
    var playBtn = document.getElementById('ob-play');
    var pauseBtn = document.getElementById('ob-pause');
    var skipBtn = document.getElementById('ob-skip');
    var listBtn = document.getElementById('ob-list');
    var shareBtn = document.getElementById('ob-share');
    var list = document.getElementById('ob-list');
    var lockEl = document.getElementById('ob-lock');
    var capEl = document.getElementById('ob-cap');
    var phaseEl = document.getElementById('ob-phase');
    var river = document.getElementById('ob-river');
    var riverList = document.getElementById('ob-river-list');
    var shareLine = document.getElementById('ob-shareline');
    var dayLink = document.getElementById('ob-daylink');
    if (dayLink) dayLink.href = 'briefing.html?d=' + encodeURIComponent(day);
    try { localStorage.setItem('steuk_brief_v1', new Date().toISOString().slice(0, 10)); } catch (e) {}

    function paintList(data) {
      if (!list || !data) return;
      list.innerHTML = (data.stops || []).map(function (stop) {
        var when = stop.when || stop.day || '';
        return '<li class="ob-stop" data-id="' + stop.id + '"><p class="kicker">' + stop.town + ' · ' + stop.precision +
          '</p><h2><a href="' + stop.href + '">' + stop.line + '</a></h2><p class="ob-meta">' + stop.cat + ' · ' + stop.stage +
          ' · ' + stop.tier + '</p><p class="fine">' + when + ' · ' + (stop.region || '') +
          '. <a href="' + stop.url + '" rel="noopener" target="_blank">' + stop.source + '</a></p></li>';
      }).join('') || '<li>No archive rows on this day. A quiet flight.</li>';
    }
    function paintMeta(data) {
      var deck = document.getElementById('ob-deck');
      if (deck && data) {
        var lead = (packRoot.fallback && day === packRoot.default_day)
          ? 'Yesterday had no archive rows, so this transmission flies the latest day that does. '
          : 'One day in this archive. ';
        deck.textContent = lead + data.records + ' records · ' + data.sentences + ' sentences. Times stay day-level unless a posted time exists.';
      }
      if (shareLine && data) shareLine.textContent = data.share || '';
      var statLine = document.getElementById('ob-stat-line');
      if (statLine && data && data.stat) statLine.textContent = data.stat.line || '';
    }
    if (!pack) {
      if (lockEl) lockEl.textContent = 'NO DAY ON FILE';
      if (capEl) capEl.textContent = 'That date is outside this transmission window.';
      paintList({ stops: [] });
      return;
    }
    var ssrDay = root.getAttribute('data-day');
    if (day !== ssrDay) paintList(pack);
    paintMeta(pack);
    if (riverList) {
      riverList.innerHTML = (pack.river || []).map(function (row) {
        return '<li><a href="' + row.href + '">' + row.town + ' · ' + row.stage + ' · ' + row.line + '</a> · <a href="' + row.url + '" rel="noopener" target="_blank">' + row.source + '</a></li>';
      }).join('') || '<li>No convicted or sentenced rows on this day.</li>';
    }

    var slides = [];
    (pack.flight || []).forEach(function (town) {
      var hits = (pack.stops || []).filter(function (s) { return s.town === town.town; });
      slides.push({ kind: 'town', town: town, stops: hits });
    });
    slides.push({ kind: 'river' });
    slides.push({ kind: 'stat' });
    if (pack.quiet) slides = slides.slice(0, Math.min(slides.length, 4));

    var i = 0, timer = null, paused = false, flying = false;
    var use3d = !reduced() && !lowEnd();
    if (!use3d) {
      document.body.classList.add('ob-2d');
      if (list) list.hidden = false;
      if (phaseEl) phaseEl.textContent = reduced() ? 'REDUCED MOTION' : '2D TRANSMISSION';
    }

    function showSlide(n) {
      var slide = slides[n];
      if (!slide) return finish();
      if (slide.kind === 'town') {
        if (river) river.hidden = true;
        var stop = (slide.stops && slide.stops[0]) || {};
        if (lockEl) lockEl.textContent = String(slide.town.town || 'UK').toUpperCase();
        if (capEl) capEl.textContent = (stop.cat || '') + ' · ' + (stop.stage || '') + ' · ' + (stop.tier || '') + ' · ' + (slide.town.precision || '');
        if (phaseEl) phaseEl.textContent = 'STOP ' + (n + 1) + ' / ' + slides.length;
        if (window.STEUK_SIGNAL && use3d) window.STEUK_SIGNAL.flyGrid(slide.town.grid, reduced());
        if (list) {
          Array.prototype.forEach.call(list.querySelectorAll('.ob-stop'), function (li) {
            li.classList.toggle('is-on', slide.stops.some(function (s) { return s.id === li.getAttribute('data-id'); }));
          });
        }
      } else if (slide.kind === 'river') {
        if (river) river.hidden = false;
        if (lockEl) lockEl.textContent = 'JUSTICE RIVER';
        if (capEl) capEl.textContent = (pack.outcomes || 0) + ' outcomes in this archive that day. Not a ranking of harm.';
        if (phaseEl) phaseEl.textContent = 'JUSTICE RIVER';
        if (window.STEUK_SIGNAL && use3d) window.STEUK_SIGNAL.river();
      } else {
        if (lockEl) lockEl.textContent = 'ONE HONEST STAT';
        if (capEl) capEl.textContent = (pack.stat && pack.stat.line) || 'Archive volume, not crime rate.';
        if (phaseEl) phaseEl.textContent = 'TRANSMISSION END';
        if (window.STEUK_SIGNAL && use3d) window.STEUK_SIGNAL.home();
      }
    }
    function finish() {
      flying = false;
      paused = false;
      if (playBtn) playBtn.textContent = 'Play the flight';
      if (pauseBtn) pauseBtn.textContent = 'Pause';
      if (phaseEl) phaseEl.textContent = 'TRANSMISSION END';
      if (shareLine) shareLine.hidden = false;
    }
    function stepMs() {
      if (reduced()) return 0;
      var n = Math.max(1, slides.length);
      return Math.max(2800, Math.min(7000, Math.round(60000 / n)));
    }
    function tick() {
      if (paused) return;
      i += 1;
      if (i >= slides.length) { finish(); return; }
      showSlide(i);
      timer = setTimeout(tick, stepMs());
    }
    function play() {
      if (flying && paused) { paused = false; if (playBtn) playBtn.textContent = 'Playing'; timer = setTimeout(tick, stepMs()); return; }
      flying = true; paused = false; i = 0;
      if (playBtn) playBtn.textContent = 'Playing';
      showSlide(0);
      if (reduced()) { if (list) list.hidden = false; finish(); return; }
      timer = setTimeout(tick, stepMs());
    }
    function pause() {
      if (!flying) return;
      paused = !paused;
      if (pauseBtn) pauseBtn.textContent = paused ? 'Resume' : 'Pause';
      if (paused) clearTimeout(timer);
      else timer = setTimeout(tick, stepMs());
    }
    function skip() {
      clearTimeout(timer);
      i = slides.length - 1;
      showSlide(i);
      finish();
      if (list) list.hidden = false;
    }
    function showList() {
      clearTimeout(timer);
      flying = false;
      document.body.classList.add('ob-2d');
      if (list) list.hidden = false;
      if (river) river.hidden = false;
      if (phaseEl) phaseEl.textContent = 'LIST INSTEAD';
    }
    if (playBtn) playBtn.addEventListener('click', play);
    if (pauseBtn) pauseBtn.addEventListener('click', pause);
    if (skipBtn) skipBtn.addEventListener('click', skip);
    if (listBtn) listBtn.addEventListener('click', showList);
    if (shareBtn) shareBtn.addEventListener('click', function () {
      var title = pack.share || 'Orbital Briefing';
      var body = (pack.records || 0) + ' archive records, ' + (pack.sentences || 0) + ' sentences. Archive volume, not crime rate. Not a ranking of harm.';
      var url = location.href.split('#')[0];
      if (window.STEUK_DRAW_CARD) {
        window.STEUK_DRAW_CARD({
          title: title,
          body: body,
          kicker: 'P101  ORBITAL BRIEFING',
          foot: 'Public sources. Archive volume, not crime rate.',
          url: url
        }).then(function (blob) {
          if (blob && window.STEUK_SHARE_BLOB) window.STEUK_SHARE_BLOB(blob, 'orbital-' + day + '.png', title);
        });
      } else if (navigator.share) {
        navigator.share({ title: title, text: body, url: url }).catch(function () {});
      }
    });
    if (reduced() || lowEnd()) showList();
    document.addEventListener('steuk-signal-ready', function () {
      if (use3d && window.STEUK_SIGNAL) window.STEUK_SIGNAL.home();
    });
  }

  window.STEUK_BOOT_BRIEF = boot;
})();
