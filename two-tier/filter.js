/* Sort and filter the pair index. The HTML already lists every pair, so this only reorders. */
(function () {
  var list = document.getElementById('pair-list');
  if (!list) return;
  var cards = Array.prototype.slice.call(list.querySelectorAll('.pair'));
  var offence = document.getElementById('f-offence');
  var from = document.getElementById('f-from');
  var to = document.getElementById('f-to');
  var sort = document.getElementById('f-sort');
  var empty = document.getElementById('pair-empty');
  var clear = document.getElementById('f-clear');

  function apply() {
    var wanted = offence ? offence.value : '';
    var start = from && from.value ? from.value : '';
    var end = to && to.value ? to.value : '';
    var mode = sort ? sort.value : 'gap';
    var shown = cards.filter(function (card) {
      if (wanted && card.getAttribute('data-offence') !== wanted) return false;
      var day = card.getAttribute('data-date') || '';
      if (start && day < start) return false;
      if (end && day > end) return false;
      return true;
    });
    shown.sort(function (a, b) {
      var da = a.getAttribute('data-date') || '';
      var db = b.getAttribute('data-date') || '';
      if (mode === 'new') return db.localeCompare(da);
      if (mode === 'old') return da.localeCompare(db);
      var gap = parseInt(b.getAttribute('data-gap-rank') || '0', 10) - parseInt(a.getAttribute('data-gap-rank') || '0', 10);
      return gap || db.localeCompare(da);
    });
    cards.forEach(function (card) { card.hidden = shown.indexOf(card) === -1; });
    shown.forEach(function (card) { list.appendChild(card); });
    if (empty) empty.hidden = shown.length !== 0;
  }

  [offence, from, to, sort].forEach(function (el) {
    if (!el) return;
    el.addEventListener('change', apply);
    el.addEventListener('input', apply);
  });
  if (clear) clear.addEventListener('click', function () {
    if (offence) offence.value = '';
    if (from) from.value = '';
    if (to) to.value = '';
    if (sort) sort.value = 'gap';
    apply();
  });
})();
