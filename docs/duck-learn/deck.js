/* 오리 학교 슬라이드 엔진: ← → 키 · 스와이프 · #번호 · 단계 표시(.f) · 전체 보기(O) · 퀴즈 채점 */
(function () {
  var deck = document.querySelector('.deck');
  if (!deck) return;
  var slides = Array.prototype.slice.call(deck.querySelectorAll('.slide'));
  var lessonId = document.body.getAttribute('data-lesson') || 'x';
  var cur = 0;

  // 상단 바 · 진행 막대 · 하단 조작
  var bar = document.createElement('div');
  bar.className = 'bar';
  bar.innerHTML = '<a class="home" href="index.html">🦆 오리 학교</a><span class="ttl"></span>' +
    '<span class="cnt"></span><button type="button" id="ov-btn">목차</button>';
  document.body.appendChild(bar);
  bar.querySelector('.ttl').textContent = document.title;
  var prog = document.createElement('div');
  prog.className = 'progress';
  prog.innerHTML = '<i></i>';
  document.body.appendChild(prog);
  var nav = document.createElement('div');
  nav.className = 'nav';
  nav.innerHTML = '<button type="button" id="prev">← 이전</button><span class="hint">← → 키 · 스페이스 · O 목차</span><button type="button" id="next">다음 →</button>';
  document.body.appendChild(nav);
  var ov = document.createElement('div');
  ov.className = 'overview';
  ov.hidden = true;
  var ol = document.createElement('ol');
  slides.forEach(function (s, i) {
    var h = s.querySelector('h1,h2');
    var li = document.createElement('li');
    var a = document.createElement('a');
    a.href = '#' + (i + 1);
    a.textContent = h ? h.textContent : ('슬라이드 ' + (i + 1));
    a.addEventListener('click', function (e) { e.preventDefault(); ov.hidden = true; go(i, true); });
    li.appendChild(a);
    ol.appendChild(li);
  });
  ov.appendChild(ol);
  document.body.appendChild(ov);

  function frags(s) { return Array.prototype.slice.call(s.querySelectorAll('.f')); }

  function go(i, showAll) {
    if (i < 0 || i >= slides.length) return;
    slides[cur].classList.remove('on');
    cur = i;
    var s = slides[cur];
    s.classList.add('on');
    s.scrollTop = 0;
    frags(s).forEach(function (f) { f.classList.toggle('shown', !!showAll); });
    bar.querySelector('.cnt').textContent = (cur + 1) + ' / ' + slides.length;
    prog.firstChild.style.width = ((cur + 1) / slides.length * 100) + '%';
    document.getElementById('prev').disabled = cur === 0;
    document.getElementById('next').disabled = cur === slides.length - 1;
    Array.prototype.forEach.call(ol.querySelectorAll('a'), function (a, k) { a.classList.toggle('cur', k === cur); });
    try { history.replaceState(null, '', '#' + (cur + 1)); } catch (e) {}
    try { localStorage.setItem('duck-learn:pos:' + lessonId, String(cur)); } catch (e) {}
  }
  function next() {
    var hidden = frags(slides[cur]).filter(function (f) { return !f.classList.contains('shown'); });
    if (hidden.length) { hidden[0].classList.add('shown'); return; }
    if (cur < slides.length - 1) go(cur + 1, false);
    else markDone();
  }
  function prev() { if (cur > 0) go(cur - 1, true); }
  function markDone() {
    try { localStorage.setItem('duck-learn:done:' + lessonId, '1'); } catch (e) {}
  }

  document.getElementById('next').addEventListener('click', next);
  document.getElementById('prev').addEventListener('click', prev);
  document.getElementById('ov-btn').addEventListener('click', function () { ov.hidden = !ov.hidden; });
  document.addEventListener('keydown', function (e) {
    var tag = (e.target && e.target.tagName) || '';
    if (tag === 'INPUT' || tag === 'TEXTAREA') return;
    if (e.key === 'ArrowRight' || e.key === 'PageDown' || (e.key === ' ' && tag !== 'BUTTON' && tag !== 'SUMMARY')) { e.preventDefault(); next(); }
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); prev(); }
    else if (e.key === 'o' || e.key === 'O') { ov.hidden = !ov.hidden; }
    else if (e.key === 'Escape') { ov.hidden = true; }
    else if (e.key === 'Home') { go(0, false); }
    else if (e.key === 'End') { go(slides.length - 1, true); }
  });
  var tx = null, ty = null;
  deck.addEventListener('touchstart', function (e) { tx = e.touches[0].clientX; ty = e.touches[0].clientY; }, { passive: true });
  deck.addEventListener('touchend', function (e) {
    if (tx === null) return;
    var dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty;
    if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.5) { if (dx < 0) next(); else prev(); }
    tx = ty = null;
  });

  // 퀴즈: data-answer = 정답 번호(1부터)
  var quizzes = Array.prototype.slice.call(document.querySelectorAll('.quiz'));
  var scoreKey = 'duck-learn:quiz:' + lessonId;
  var saved = {};
  try { saved = JSON.parse(localStorage.getItem(scoreKey) || '{}') || {}; } catch (e) { saved = {}; }
  function saveScore() {
    var right = 0, done = 0;
    quizzes.forEach(function (q, k) { if (saved[k] !== undefined) { done++; if (saved[k]) right++; } });
    saved._total = quizzes.length; saved._right = right; saved._done = done;
    try { localStorage.setItem(scoreKey, JSON.stringify(saved)); } catch (e) {}
  }
  quizzes.forEach(function (q, k) {
    var ans = parseInt(q.getAttribute('data-answer'), 10);
    var opts = Array.prototype.slice.call(q.querySelectorAll('button.opt'));
    var verdict = q.querySelector('.verdict');
    function reveal(choice) {
      q.classList.add('done');
      opts.forEach(function (b, j) {
        if (j + 1 === ans) b.classList.add('right');
        else if (j + 1 === choice) b.classList.add('wrong');
      });
      if (verdict) verdict.textContent = choice === ans ? '✅ 정답입니다' : '❌ 아쉬워요. 정답은 ' + ans + '번';
    }
    opts.forEach(function (b, j) {
      b.addEventListener('click', function () {
        if (q.classList.contains('done')) return;
        saved[k] = (j + 1 === ans);
        saveScore();
        reveal(j + 1);
      });
    });
    var again = q.querySelector('.again');
    if (again) again.addEventListener('click', function () {
      q.classList.remove('done');
      opts.forEach(function (b) { b.classList.remove('right', 'wrong'); });
      delete saved[k]; saveScore();
    });
  });
  saveScore();

  var start = parseInt((location.hash || '').replace('#', ''), 10);
  go(isFinite(start) && start >= 1 && start <= slides.length ? start - 1 : 0, false);
})();
