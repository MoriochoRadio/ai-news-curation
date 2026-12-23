/* The AI Brief — 검색(이 호 안 · 지난 호 전체) · 다크모드 · 늦은 발행 안내 · 읽는 위치 표시 · 영어 글 번역
   키 없이 브라우저에서만 동작한다. 번역 도구(Google)는 단추를 눌렀을 때만 불러온다. */
(function () {
  'use strict';
  var root = document.documentElement;
  var body = document.body;

  function read(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function store(key, value) {
    try { if (value === null) localStorage.removeItem(key); else localStorage.setItem(key, value); } catch (e) {}
  }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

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
      store('aibrief-theme', next);
      paintToggle();
    });
  }

  var trStatus = document.getElementById('viewStatus');

  // ── 최신 호 화면: 오늘 호가 아직 나오지 않았으면 알린다(날짜는 한국 시간 기준)
  var stale = document.getElementById('staleNote');
  if (stale) {
    var today = new Date(Date.now() + 9 * 3600e3);
    var last = stale.getAttribute('data-date');
    var gap = Math.floor((today - Date.parse(last + 'T00:00:00Z')) / 864e5);
    if (gap >= 1) {
      stale.textContent = gap === 1
        ? '오늘(' + (today.getUTCMonth() + 1) + '월 ' + today.getUTCDate() + '일) 호는 아직 나오지 않았습니다. 어제 호를 보고 있습니다.'
        : (+last.slice(5, 7)) + '월 ' + (+last.slice(8)) + '일 뒤로 새 호가 나오지 않았습니다. 가장 최근 호를 보고 있습니다.';
      stale.hidden = false;
    }
  }

  // ── 접힌 곳(초록 · 앞선 호에 실린 글): 찾은 글이나 링크가 가리키는 글이 안에 있으면 편다
  function openAround(node) {
    for (var d = node && node.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
  }
  function openTarget() {
    var id = location.hash.slice(1), t = id && document.getElementById(id);
    if (!t || !t.closest('.more-old')) return;
    openAround(t);
    t.scrollIntoView();
  }
  window.addEventListener('hashchange', openTarget);
  openTarget();

  // ── 검색 공통: 낱말 나누기 · 형광펜 표시(글자 노드에만)
  var input = document.getElementById('siteSearch');
  var status = document.getElementById('searchStatus');
  var noHits = document.getElementById('noHits');
  var items = [].slice.call(document.querySelectorAll('[data-search-item]'));
  var groups = [].slice.call(document.querySelectorAll('[data-search-group]'));
  var scope = input ? input.getAttribute('data-scope') : '';

  function termsOf(raw) { return raw.toLowerCase().split(/\s+/).filter(Boolean); }
  function hasAll(hay, terms) {
    for (var i = 0; i < terms.length; i++) if (hay.indexOf(terms[i]) === -1) return false;
    return true;
  }
  function unmark(box) {
    var marks = box.querySelectorAll('mark.hl');
    for (var i = 0; i < marks.length; i++) {
      var m = marks[i], p = m.parentNode;
      p.replaceChild(document.createTextNode(m.textContent), m);
      p.normalize();
    }
  }
  function mark(box, terms) {
    var walker = document.createTreeWalker(box, NodeFilter.SHOW_TEXT, null);
    var nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    nodes.forEach(function (node) {
      var text = node.nodeValue, low = text.toLowerCase(), at = 0, frag = null;
      for (;;) {
        var best = -1, len = 0;
        for (var i = 0; i < terms.length; i++) {
          var idx = low.indexOf(terms[i], at);
          if (idx > -1 && (best === -1 || idx < best)) { best = idx; len = terms[i].length; }
        }
        if (best === -1) break;
        frag = frag || document.createDocumentFragment();
        if (best > at) frag.appendChild(document.createTextNode(text.slice(at, best)));
        frag.appendChild(el('mark', 'hl', text.slice(best, best + len)));
        at = best + len;
      }
      if (!frag) return;
      if (at < text.length) frag.appendChild(document.createTextNode(text.slice(at)));
      node.parentNode.replaceChild(frag, node);
    });
  }
  function syncUrl(raw) {
    if (!window.history || !history.replaceState) return;
    try {
      history.replaceState(null, '', (raw ? '?q=' + encodeURIComponent(raw) : location.pathname) + location.hash);
    } catch (e) {}
  }
  function setStatus(text, link) {
    if (!status) return;
    status.textContent = text ? text + (link ? ' ' : '') : '';
    if (text && link) status.appendChild(link);
  }

  // ── 이 호 안에서 찾기: 항목 필터 + 지난 호 전체로 넘어가는 링크
  function runIssue() {
    var raw = input.value.trim(), terms = termsOf(raw), on = terms.length > 0, hits = 0;
    items.forEach(function (it) {
      unmark(it);
      var hit = !on || hasAll(it.textContent.toLowerCase(), terms);
      it.hidden = !hit;
      if (hit) { hits++; if (on) mark(it, terms); }
    });
    groups.forEach(function (g) {
      g.hidden = on && !g.querySelector('[data-search-item]:not([hidden])');
    });
    root.classList.toggle('is-searching', on);
    // 찾는 동안 편 곳은 검색어를 지우면 다시 접는다
    [].forEach.call(document.querySelectorAll('.wrap details'), function (d) {
      var hit = on && d.querySelector(d.classList.contains('abs') ? '.abs-b mark.hl' : '[data-search-item]:not([hidden])');
      if (hit && !d.open) { d.open = true; d.setAttribute('data-auto', ''); }
      else if (!hit && d.hasAttribute('data-auto')) { d.open = false; d.removeAttribute('data-auto'); }
    });
    if (noHits) noHits.hidden = !(on && hits === 0);
    var link = null, all = input.getAttribute('data-archive');
    if (on && all) {
      link = el('a', 'status-link', '지난 호 전체에서 찾기');
      link.href = all + '?q=' + encodeURIComponent(raw);
    }
    setStatus(on ? (hits ? '‘' + raw + '’ 이 호에서 ' + hits + '건' : '‘' + raw + '’ 이 호에는 없음') : '', link);
    syncUrl(raw);
  }

  // ── 지난 호 전체에서 찾기: 색인(assets/search-index.json)을 처음 찾을 때 한 번 받는다
  var index = null, indexState = 'idle'; // idle | loading | ready | error
  var results = document.getElementById('results');
  var resultsList = document.getElementById('resultsList');
  var resultsMore = document.getElementById('resultsMore');
  var SECTION_KEYS = ['trending', 'papers', 'tools'];
  var PAGE = 30, found = [], shown = 0, lastTerms = [];

  function loadIndex() {
    if (indexState !== 'idle') return;
    indexState = 'loading';
    fetch(input.getAttribute('data-index'))
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (data) {
        data.items.forEach(function (row) { row.hay = [row[3], row[4], row[5], row[8]].join(' ').toLowerCase(); });
        data.names.forEach(function (n) { n[2] = new RegExp(n[2]); });
        index = data; indexState = 'ready'; runArchive();
      })
      .catch(function () { indexState = 'error'; runArchive(); });
  }
  function issueLabel(date) {
    var p = date.split('-'), latest = index.items.length ? index.items[0][0].slice(0, 4) : p[0];
    return (p[0] !== latest ? p[0] + '년 ' : '') + (+p[1]) + '월 ' + (+p[2]) + '일 호';
  }
  // 찾을 말 하나씩: 회사 이름이면 한글 · 영문 표기를 함께 찾는다(구글 = Google). 규칙은 색인의 names 에 있다.
  function matchers(raw, terms) {
    var whole = raw.toLowerCase(), words = [], tests = [];
    function named(t) { return index.names.filter(function (n) { return n[1].indexOf(t) > -1; })[0]; }
    (named(whole) ? [whole] : terms).forEach(function (t) {
      var n = named(t);
      if (n) { tests.push(function (hay) { return n[2].test(hay); }); words = words.concat(n[3]); }
      else { tests.push(function (hay) { return hay.indexOf(t) > -1; }); words.push(t); }
    });
    return { label: (named(whole) || [])[0], words: words, hit: function (hay) { return tests.every(function (f) { return f(hay); }); } };
  }
  function langOf(node, text) {
    var ko = /[가-힣]/.test(text);
    node.lang = ko ? 'ko' : 'en';
    if (!ko) node.setAttribute('data-tr', '');
    return node;
  }
  function resultItem(row) {
    var key = SECTION_KEYS[row[1]], li = el('li', 'item');
    var h = el('h3', 'item-title'), a = el('a');
    a.href = row[6]; a.target = '_blank'; a.rel = 'noopener';
    if (row[4]) { // 소식은 한국어 문장이 제목, 원제목은 그 아래
      a.appendChild(langOf(el('span', null, row[4].replace(/([^.])\.$/, '$1')), row[4]));
      var orig = el('span', 'story-orig', row[3]); orig.lang = 'en';
      a.appendChild(orig);
    } else if (key === 'tools') {
      var name = el('span', null, row[3]); name.setAttribute('translate', 'no');
      a.appendChild(name);
    } else a.appendChild(langOf(el('span', null, row[3]), row[3]));
    a.appendChild(el('span', 'sr-only', ' (새 창)'));
    h.appendChild(a); li.appendChild(h);
    if (row[5]) li.appendChild(langOf(el('p', 'item-desc', row[5]), row[5]));
    var meta = el('p', 'meta');
    var where = el('span'), link = el('a', 'meta-link', issueLabel(row[0]));
    link.href = 'issues/' + row[0] + '.html#' + key + '-' + row[2];
    where.appendChild(link); meta.appendChild(where);
    meta.appendChild(el('span', null, index.sections[row[1]]));
    if (row[8]) meta.appendChild(el('span', null, row[8]));
    if (row[7] > 1) meta.appendChild(el('span', null, row[7] + '개 호에 실림'));
    li.appendChild(meta);
    if (translating) markScope(true, li);
    mark(li, lastTerms);
    return li;
  }
  function showMore() {
    var end = Math.min(found.length, shown + PAGE), first = null;
    for (; shown < end; shown++) {
      var li = resultItem(found[shown]);
      first = first || li;
      resultsList.appendChild(li);
    }
    resultsMore.hidden = shown >= found.length;
    if (!resultsMore.hidden) resultsMore.textContent = '더 보기 (' + (found.length - shown) + '건 남음)';
    return first;
  }
  function runArchive() {
    var raw = input.value.trim(), terms = termsOf(raw), on = terms.length > 0, rows = 0;
    if (on && indexState === 'idle') loadIndex();
    var ready = indexState === 'ready', failed = indexState === 'error';
    // 호 목록은 날짜·호수로만 거른다(글 내용은 아래 '찾은 글'이 맡는다). 색인을 못 받았으면 첫 기사 줄까지 본다.
    items.forEach(function (it) {
      unmark(it);
      var hay = (it.getAttribute('data-search-item') + (failed ? ' ' + it.textContent : '')).toLowerCase();
      var hit = !on || hasAll(hay, terms);
      it.hidden = !hit;
      if (hit && on) { rows++; if (failed) mark(it, terms); }
    });
    groups.forEach(function (g) {
      g.hidden = on && !g.querySelector('[data-search-item]:not([hidden])');
    });
    root.classList.toggle('is-searching', on);

    var m = on && ready ? matchers(raw, terms) : null;
    [].forEach.call(document.querySelectorAll('.find-l a'), function (a) {
      if (on && (a.getAttribute('data-q').toLowerCase() === raw.toLowerCase() || (m && m.label === a.getAttribute('data-q')))) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
    found = []; shown = 0; lastTerms = m ? m.words : terms;
    resultsList.textContent = '';
    if (on && ready) {
      var news = [], head = [], rest = []; // 제목이 맞은 소식 → 제목이 맞은 논문 · 저장소 → 설명만 맞은 글
      index.items.forEach(function (row) {
        if (!m.hit(row.hay)) return;
        (!m.hit((row[3] + ' ' + row[4]).toLowerCase()) ? rest : row[1] === 0 ? news : head).push(row);
      });
      found = news.concat(head, rest);
      showMore();
    }
    results.hidden = !found.length;
    resultsMore.hidden = shown >= found.length;

    var text = '';
    if (on && indexState === 'loading') text = '지난 호 전체에서 찾는 중…';
    else if (on && failed) text = rows ? '‘' + raw + '’ 호 ' + rows + '개 (글 검색 자료를 받지 못해 날짜와 첫 기사만 찾았습니다)'
      : '글 검색 자료를 받지 못했습니다. 잠시 뒤 다시 찾아 주세요.';
    else if (on) {
      var parts = [];
      if (found.length) parts.push('글 ' + found.length + '건');
      if (rows) parts.push('호 ' + rows + '개');
      text = parts.length ? '‘' + raw + '’ ' + parts.join(', ') : '‘' + raw + '’와 맞는 글이나 호 없음';
    }
    setStatus(text);
    if (noHits) noHits.hidden = !(on && indexState !== 'loading' && !failed && !found.length && !rows);
    syncUrl(raw);
  }
  if (resultsMore) {
    resultsMore.addEventListener('click', function () {
      var first = showMore();
      var a = first && first.querySelector('a');
      if (a) a.focus();
    });
  }

  var run = scope === 'archive' && results ? runArchive : runIssue;
  if (input) {
    input.addEventListener('input', run);
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && input.value) { input.value = ''; run(); }
    });
    var q0 = '';
    try { q0 = new URLSearchParams(location.search).get('q') || ''; } catch (e) {}
    if (q0) { input.value = q0; run(); }
    // 회사 · 주제 바로가기: 쪽을 다시 받지 않고 바로 찾는다. 켜진 것을 다시 누르면 지운다.
    [].forEach.call(document.querySelectorAll('.find-l a'), function (a) {
      a.addEventListener('click', function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        input.value = a.hasAttribute('aria-current') ? '' : a.getAttribute('data-q');
        run();
      });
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

  // ── 지금 읽는 위치: 섹션 바로가기(좁은 화면)에 표시
  var spyLinks = [].slice.call(document.querySelectorAll('[data-spy]'));
  if (spyLinks.length && 'IntersectionObserver' in window) {
    var visible = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { visible[en.target.id] = en.isIntersecting; });
      var cur = spyLinks.filter(function (a) { return visible[a.getAttribute('data-spy')]; })[0];
      if (cur) spyLinks.forEach(function (a) { a.classList.toggle('is-active', a === cur); });
    }, { rootMargin: '-60px 0px -60% 0px' });
    spyLinks.forEach(function (a) { io.observe(document.getElementById(a.getAttribute('data-spy'))); });
  }

  // ── 한국어 번역(Google 번역, 키 불필요)
  //    영어 원문([data-tr])만 옮긴다. 한국어 요약·화면 글자까지 번역기에 넣으면 문장이 망가지기 때문에
  //    켜는 동안 body 를 translate="no" 로 막고 원문에만 translate="yes" 를 단다.
  var trBtn = document.getElementById('trToggle');
  var mount = document.getElementById('gt-mount');
  var translating = false;
  var gtState = 'idle', gtWaiters = []; // idle | loading | ready | error

  function markScope(on, box) {
    if (!box) { if (on) body.setAttribute('translate', 'no'); else body.removeAttribute('translate'); }
    var list = (box || document).querySelectorAll('[data-tr]');
    for (var i = 0; i < list.length; i++) {
      if (on) list[i].setAttribute('translate', 'yes'); else list[i].removeAttribute('translate');
    }
  }
  function combo() { return mount ? mount.querySelector('select.goog-te-combo') : null; }
  function gtDone(ok) {
    if (gtState !== 'loading') return;
    gtState = ok ? 'ready' : 'error';
    var list = gtWaiters; gtWaiters = [];
    list.forEach(function (fn) { fn(ok); });
  }
  function loadGT(done) {
    if (gtState === 'ready') return done(true);
    gtWaiters.push(done);
    if (gtState === 'loading') return;
    gtState = 'loading';
    window.__aibT = function () {
      try {
        new google.translate.TranslateElement({ pageLanguage: 'en', includedLanguages: 'ko,en', autoDisplay: false }, 'gt-mount');
      } catch (e) { return gtDone(false); }
      var tries = 0;
      (function wait() {
        var s = combo();
        if (s && s.options.length > 1) return gtDone(true);
        if (++tries > 60) return gtDone(false);
        setTimeout(wait, 100);
      })();
    };
    var g = document.createElement('script');
    g.src = 'https://translate.google.com/translate_a/element.js?cb=__aibT';
    g.async = true;
    g.onerror = function () { gtDone(false); };
    document.head.appendChild(g);
    setTimeout(function () { gtDone(false); }, 12000);
  }
  function pick(lang) {
    var s = combo();
    if (!s) return false;
    s.value = lang;
    if (s.value !== lang) return false;
    s.dispatchEvent(new Event('change'));
    return true;
  }
  function restoreOriginal() {
    // 번역기 띠의 '원본 표시'를 누르는 것이 가장 깨끗하다. 못 찾으면 원문 언어(영어)를 고른다.
    try {
      var frames = document.querySelectorAll('iframe.skiptranslate');
      for (var i = 0; i < frames.length; i++) {
        var doc = frames[i].contentDocument;
        var btn = doc && doc.querySelector('[id$=".restore"]');
        if (btn) { btn.click(); return; }
      }
    } catch (e) {}
    pick('en');
  }
  function paintTr(state) { // 'off' | 'busy' | 'on' | 'error'
    if (!trBtn) return;
    translating = state === 'on' || state === 'busy';
    trBtn.setAttribute('aria-pressed', state === 'on' ? 'true' : 'false');
    trBtn.classList.toggle('is-busy', state === 'busy');
    if (state === 'busy') trBtn.setAttribute('aria-busy', 'true'); else trBtn.removeAttribute('aria-busy');
    if (trStatus) {
      trStatus.textContent = state === 'busy' ? '번역 도구를 불러오는 중…'
        : state === 'on' ? '영어로 된 제목과 설명을 Google 번역으로 옮겼습니다.'
        : state === 'error' ? '번역 도구를 불러오지 못했습니다. 연결을 확인하고 다시 눌러 주세요.' : '';
    }
  }
  function setTranslate(on) {
    if (!on) {
      restoreOriginal();
      store('aibrief-translate', null);
      paintTr('off');
      // 번역기가 원문으로 되돌리며 문서 언어를 en 으로 바꿔 놓는다 — 이 사이트의 본문 언어는 한국어다
      [600, 2000].forEach(function (ms) {
        setTimeout(function () { if (!translating) { markScope(false); root.lang = 'ko'; } }, ms);
      });
      return;
    }
    paintTr('busy');
    markScope(true);
    loadGT(function (ok) {
      if (!translating) return; // 불러오는 사이에 껐다
      if (ok && pick('ko')) { store('aibrief-translate', '1'); paintTr('on'); return; }
      gtState = gtState === 'ready' ? 'ready' : 'idle'; // 다시 누르면 다시 시도
      markScope(false);
      paintTr('error');
    });
  }
  if (trBtn && mount) {
    trBtn.addEventListener('click', function () {
      if (trBtn.classList.contains('is-busy')) { paintTr('off'); markScope(false); return; }
      setTranslate(trBtn.getAttribute('aria-pressed') !== 'true');
    });
    if (read('aibrief-translate') === '1') setTranslate(true);
  }
})();
