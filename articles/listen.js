/* Read the article aloud with the device voice. No audio until Listen is pressed. */
(function () {
  var btn = document.getElementById('listen');
  var facts = document.getElementById('speak-facts');
  var verdict = document.getElementById('verdict');
  if (!btn) return;
  if (!window.speechSynthesis || typeof SpeechSynthesisUtterance !== 'function' || !facts) {
    btn.disabled = true;
    btn.textContent = 'Listen unavailable';
    return;
  }
  var speaking = false;

  function textOf(el) {
    if (!el) return '';
    var copy = el.cloneNode(true);
    copy.querySelectorAll('.cite, .cites, svg, button').forEach(function (node) { node.remove(); });
    return (copy.innerText || '').replace(/\s+/g, ' ').trim();
  }

  function chunks(value) {
    var bits = value.match(/[^.!?]+[.!?]+|[^.!?]+$/g) || [];
    var out = [];
    var cur = '';
    bits.forEach(function (bit) {
      bit = bit.trim();
      if (!bit) return;
      if ((cur + ' ' + bit).length > 180 && cur) {
        out.push(cur);
        cur = bit;
      } else {
        cur = cur ? (cur + ' ' + bit) : bit;
      }
    });
    if (cur) out.push(cur);
    return out;
  }

  function stop() {
    speaking = false;
    window.speechSynthesis.cancel();
    btn.setAttribute('aria-pressed', 'false');
    btn.textContent = 'Listen';
  }

  btn.addEventListener('click', function () {
    if (speaking) {
      stop();
      return;
    }
    var parts = chunks(textOf(facts));
    var opinion = textOf(verdict);
    if (opinion) {
      parts.push('The verdict. This part is opinion.');
      parts = parts.concat(chunks(opinion));
    }
    if (!parts.length) return;
    speaking = true;
    btn.setAttribute('aria-pressed', 'true');
    btn.textContent = 'Stop';
    var index = 0;
    function next() {
      if (!speaking || index >= parts.length) {
        stop();
        return;
      }
      var utter = new SpeechSynthesisUtterance(parts[index]);
      index += 1;
      utter.lang = 'en-GB';
      utter.rate = 1;
      utter.onend = next;
      utter.onerror = function () { stop(); };
      window.speechSynthesis.speak(utter);
    }
    window.speechSynthesis.cancel();
    next();
  });
})();
