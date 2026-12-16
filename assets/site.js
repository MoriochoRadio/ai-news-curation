/* The AI Brief — 검색 · 다크모드 · 읽는 위치 표시 · 번역 위젯 (키 없이 브라우저에서만 동작) */
(function () {
  'use strict';
  var root = document.documentElement;

  // ── 다크모드: 저장된 선택 > 시스템 설정 (첫 칠 전에 head 의 작은 스크립트가 data-theme 을 넣는다)
  var dt = document.getElementById('darkToggle');
  function paintToggle() {
    if (!dt) return;
    var dark = root.getAttribute('data-theme') === 'dark';
    dt.setAttribute('aria-pressed', dark ? 'true' : 'false');
    var label = dt.querySelector('.tb-label');
    if (label) label.textContent = dark ? '밝게' : '어둡게';
    dt.setAttribute('aria-label', dark ? '밝은 화면으로 바꾸기' : '어두운 화면으로 바꾸기');
  }
  if (dt) {
    paintToggle();
    dt.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('aibrief-theme', next); } catch (e) {}
      paintToggle();
    });
  }

  // ── 검색: 항목([data-search-item]) 필터 + 글자 노드에만 형광펜 표시
  var input = document.getElementById('siteSearch');
  var status = document.getElementById('searchStatus');
  var noHits = document.getElementById('noHits');
  var items = [].slice.call(document.querySelectorAll('[data-search-item]'));
  var groups = [].slice.call(document.querySelectorAll('[data-search-group]'));

  function unmark(el) {
    var marks = el.querySelectorAll('mark.hl');
    for (var i = 0; i < marks.length; i++) {
      var m = marks[i], p = m.parentNode;
      p.replaceChild(document.createTextNode(m.textContent), m);
      p.normalize();
    }
  }
  function mark(el, q) {
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    var nodes = [], n;
    while ((n = walker.nextNode())) {
      if (n.nodeValue.toLowerCase().indexOf(q) > -1) nodes.push(n);
    }
    nodes.forEach(function (node) {
      var text = node.nodeValue, low = text.toLowerCase(), frag = document.createDocumentFragment();
      var at = 0, idx;
      while ((idx = low.indexOf(q, at)) > -1) {
        if (idx > at) frag.appendChild(document.createTextNode(text.slice(at, idx)));
        var m = document.createElement('mark');
        m.className = 'hl';
        m.textContent = text.slice(idx, idx + q.length);
        frag.appendChild(m);
        at = idx + q.length;
      }
      if (at < text.length) frag.appendChild(document.createTextNode(text.slice(at)));
      node.parentNode.replaceChild(frag, node);
    });
  }
  function run() {
    var raw = input.value.trim(), q = raw.toLowerCase(), hits = 0;
    items.forEach(function (it) {
      unmark(it);
      var hay = (it.textContent + ' ' + (it.getAttribute('data-search-item') || '')).toLowerCase();
      var hit = !q || hay.indexOf(q) > -1;
      it.hidden = !hit;
      if (hit) { hits++; if (q) mark(it, q); }
    });
    groups.forEach(function (g) {
      var any = g.querySelector('[data-search-item]:not([hidden])');
      var hasItems = g.querySelector('[data-search-item]');
      g.hidden = !!(q && hasItems && !any) || !!(q && !hasItems);
    });
    root.classList.toggle('is-searching', !!q);
    if (noHits) noHits.hidden = !(q && hits === 0);
    if (status) status.textContent = q ? (hits ? '‘' + raw + '’ 검색 결과 ' + hits + '건' : '‘' + raw + '’와 맞는 항목 없음') : '';
  }
  if (input) {
    input.addEventListener('input', run);
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && input.value) { input.value = ''; run(); }
    });
  }

  // ── "/" 로 검색창 열기 (입력 중일 땐 무시)
  document.addEventListener('keydown', function (e) {
    if (!input || e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return;
    var t = e.target, tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || (t && t.isContentEditable)) return;
    e.preventDefault();
    input.focus();
  });

  // ── 지금 읽는 위치: 왼쪽 차례와 섹션 바로가기에 표시
  var spyLinks = [].slice.call(document.querySelectorAll('[data-spy]'));
  if (spyLinks.length && 'IntersectionObserver' in window) {
    var byId = {};
    spyLinks.forEach(function (a) { (byId[a.getAttribute('data-spy')] = byId[a.getAttribute('data-spy')] || []).push(a); });
    var targets = Object.keys(byId).map(function (id) { return document.getElementById(id); }).filter(Boolean);
    var visible = {};
    function paint() {
      var cur = null, sec = null;
      for (var i = 0; i < targets.length; i++) {
        var el = targets[i];
        if (visible[el.id]) {
          if (el.classList.contains('item')) { if (!cur) cur = el.id; }
          else if (!sec) sec = el.id;
        }
      }
      if (cur) sec = cur.split('-')[0];
      spyLinks.forEach(function (a) {
        var id = a.getAttribute('data-spy');
        var on = id === cur || id === sec;
        a.classList.toggle('is-active', on);
        if (on && a.closest('.toc-items')) {
          var box = a.closest('.rail');
          if (box) {
            var r = a.getBoundingClientRect(), b = box.getBoundingClientRect();
            if (r.top < b.top || r.bottom > b.bottom) box.scrollTop += r.top - b.top - b.height / 3;
          }
        }
      });
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { visible[en.target.id] = en.isIntersecting; });
      paint();
    }, { rootMargin: '-96px 0px -55% 0px' });
    targets.forEach(function (el) { io.observe(el); });
  }

  // ── Google 번역 위젯 (원문 영어 → 한국어, 키 불필요)
  var mount = document.getElementById('gt-mount');
  if (mount) {
    window.__aibT = function () {
      try {
        new google.translate.TranslateElement({
          pageLanguage: 'en', includedLanguages: 'ko,en', autoDisplay: false,
          layout: google.translate.TranslateElement.InlineLayout.SIMPLE
        }, 'gt-mount');
        mount.classList.add('is-ready');
      } catch (e) {}
    };
    var g = document.createElement('script');
    g.src = 'https://translate.google.com/translate_a/element.js?cb=__aibT';
    g.async = true;
    document.body.appendChild(g);
  }
})();
