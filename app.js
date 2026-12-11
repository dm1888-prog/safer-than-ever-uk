// Client-side filtering for the archive index, plus lazy loading of X post embeds.
(function () {
  var form = document.getElementById('filters');
  if (form) {
    var q = document.getElementById('f-q'), cat = document.getElementById('f-cat'), reg = document.getElementById('f-reg'), count = document.getElementById('f-count');
    var entries = Array.prototype.slice.call(document.querySelectorAll('.entry'));
    function apply() {
      var term = (q.value || '').trim().toLowerCase(), c = cat.value, r = reg.value, shown = 0;
      entries.forEach(function (el) {
        var ok = (!c || el.dataset.category === c) && (!r || el.dataset.region === r) && (!term || el.textContent.toLowerCase().indexOf(term) !== -1);
        el.classList.toggle('hidden', !ok);
        if (ok) shown++;
      });
      document.querySelectorAll('.day, .week').forEach(function (sec) {
        sec.classList.toggle('hidden', sec.querySelectorAll('.entry:not(.hidden)').length === 0);
      });
      count.textContent = shown + ' of ' + entries.length + ' entries';
    }
    [q, cat, reg].forEach(function (el) { el.addEventListener('input', apply); el.addEventListener('change', apply); });
    form.addEventListener('reset', function () { setTimeout(apply, 0); });
    apply();
  }

  // X embeds: load widgets.js only when an X post is near the viewport and the page is online.
  var posts = document.querySelectorAll('blockquote.twitter-tweet');
  if (posts.length && location.protocol !== 'file:') {
    var loaded = false;
    var load = function () {
      if (loaded) return; loaded = true;
      var s = document.createElement('script');
      s.src = 'https://platform.x.com/widgets.js'; s.async = true; s.charset = 'utf-8';
      document.body.appendChild(s);
    };
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) { if (es.some(function (x) { return x.isIntersecting; })) { load(); io.disconnect(); } }, { rootMargin: '300px' });
      posts.forEach(function (p) { io.observe(p); });
    } else { load(); }
  }
})();
