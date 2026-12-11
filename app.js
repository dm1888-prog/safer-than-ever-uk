// Safer Than Ever UK: instant search + filters over the full archive index, lazy X embeds. No frameworks.
(function () {
  var CAT = {attempted_abduction:'Attempted abduction',murder_homicide:'Murder / homicide',knife_crime:'Knife crime',firearms_drugs:'Firearms & drugs',sexual_offences:'Sexual offences',domestic_abuse:'Domestic abuse',robbery:'Robbery',public_disorder:'Public disorder',violent_assault:'Violent assault',other_serious:'Other serious'};
  var TIER = {tier1_official:'Tier 1 Official',tier2_newsroom:'Tier 2 Press',tier3_video_evidence:'Tier 3 Video Evidence'};
  var $ = function (id) { return document.getElementById(id); };
  var form = $('filters');
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  if (form) {
    var ids = ['f-q','f-cat','f-nation','f-region','f-stage','f-tier','f-video'], res = $('results'), recent = $('recent'), count = $('f-count'), timer;
    function apply() {
      var I = window.STEUK_INDEX || [];
      var q = $('f-q').value.trim().toLowerCase(), c = $('f-cat').value, n = $('f-nation').value, r = $('f-region').value, s = $('f-stage').value, t = $('f-tier').value, v = $('f-video').checked;
      if (!q && !c && !n && !r && !s && !t && !v) { res.hidden = true; recent.hidden = false; count.textContent = I.length + ' entries in the archive'; return; }
      var words = q.split(/\s+/).filter(Boolean);
      var hits = I.filter(function (x) {
        if ((c && x.c !== c) || (n && x.n !== n) || (r && x.r !== r) || (s && x.s !== s) || (t && x.v !== t) || (v && !x.x)) return false;
        if (!words.length) return true;
        var hay = (x.t + ' ' + x.l + ' ' + x.r + ' ' + x.n + ' ' + x.p + ' ' + CAT[x.c]).toLowerCase();
        return words.every(function (w) { return hay.indexOf(w) !== -1; });
      });
      count.textContent = hits.length + ' matching entries' + (hits.length > 200 ? ' (showing newest 200)' : '');
      res.innerHTML = hits.slice(0, 200).map(function (x) {
        return '<a class="hit" href="days/' + x.d + '.html#' + encodeURIComponent(x.i) + '"><span class="hd">' + x.d + ' &middot; ' + esc(x.r) + '</span><b>' + esc(x.t) + '</b><span class="hm"><span class="pill c-' + x.c + '">' + CAT[x.c] + '</span> <span class="pill st">' + x.s + '</span> <span class="pill ' + x.v + '">' + TIER[x.v] + '</span>' + (x.x ? ' <span class="pill vid-p">&#9654; Video</span>' : '') + '</span></a>';
      }).join('');
      res.hidden = false; recent.hidden = true;
    }
    ids.forEach(function (id) { var el = $(id); el.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(apply, 120); }); el.addEventListener('change', apply); });
    form.addEventListener('reset', function () { setTimeout(apply, 0); });
    if (window.STEUK_INDEX) apply(); else window.addEventListener('load', apply);
  }
  var posts = document.querySelectorAll('blockquote.twitter-tweet');
  if (posts.length && location.protocol !== 'file:') {
    var loaded = false, load = function () { if (loaded) return; loaded = true; var s = document.createElement('script'); s.src = 'https://platform.x.com/widgets.js'; s.async = true; document.body.appendChild(s); };
    if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function (es) { if (es.some(function (x) { return x.isIntersecting; })) { load(); io.disconnect(); } }, { rootMargin: '400px' }); posts.forEach(function (p) { io.observe(p); }); } else load();
  }
})();
