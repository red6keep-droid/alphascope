/* Newfact 댓글 — 읽기 화면 (board.js, 손으로 쓴 파일 · 빌드 없음)
   화면 = 목업 experiments/comments/mock_comments.py 가 정답. 클래스 · 글자 · 여백은 목업 그대로, CSS 는 board.css(목업에서 뽑은 것) + board-extra.css.
   하는 일
     1) 글 끝 댓글 카드 — 최신 3개 · 3초마다 넘김 · 손대면 5초 멈춤 · 점 · 24시간 안 NEW · 0개 = 안내 카드. 버튼 줄 `댓글 n` = 댓글 보기로.
     2) 댓글 보기 = /p/comment.html?k=열쇠 — 제목 줄 `… 댓글 보기` · `댓글 n` · 최신 먼저 5개 → 10개씩 더 보기 → 접기.
        날마다 새 글(시황 · 한국 증시 리포트)은 그날 댓글이 끝나면 `11.26 증시 시황 댓글 보기` 로 지난날을 이어 본다(days.json).
     3) 글 화면 = /p/comment.html?k=열쇠&c=글id — 글 · 좋아요 · 싫어요(보기만) · `답글 n` · 답글들. 로그인 전 모습(쓰기 · 누르기는 hooks 로 나중에).
   주소 인자(댓글 보기): k = 열쇠 · c = 글 id · t = 제목 줄 글자(온 글이 넣어 줌) · u = 돌아갈 글 주소(같은 사이트 경로).
   /p/comment.html 고정 페이지 본문 = <div id="nf-board-page" data-nf-board="page"></div> (없으면 글 본문 전체에 그린다) · k 가 없으면 홈(/)으로.

   keyOf() — 댓글 자리(열쇠) 정하기. 위에서부터 먼저 맞는 것 하나, 아무것도 아니면 null(댓글 칸을 그리지 않는다)
     0. window.NF_BOARD_KEY 또는 본문 [data-nf-board-key="…"] = 그 값(시험 페이지 · 열쇠를 직접 정할 페이지)
     1. 글 보기(body.item-view)가 아니면 null. /p/comment.html 자신도 null
     2. /p/stock.html?s=코드            → stock-{코드 소문자}
     3. /p/…-etf.html                  → stock-{본문 data-kr-code 또는 주소 앞 티커}
        /p/…-stock.html                → 한국 = stock-{data-kr-code 또는 주소의 6자리} · 미국 = 제목 `티커 주가` 의 티커가 주소 끝(-티커-stock)과 맞을 때만 stock-{티커 소문자}
     4. /p/이름.html                     → p-{이름}
     5. /YYYY/MM/korea-stock-market-report-YYYY-MM-DD.html → kr-report-{날짜}  (라벨 `한국 증시 리포트` 인데 주소가 다르면 null)
        라벨 `증시 시황` + 제목 `MM.DD 증시 시황` + 라벨 `한국 증시` 또는 `미국 증시`(하나만) → market-kr|us-{주소 연도}-{MM}-{DD}
        그 밖의 글 /YYYY/MM/글주소.html   → post-{글주소}
   이미지 주소 = window.NF_BOARD_IMG(기본 img.newfact.app/board/) · 자료 = window.NF_BOARD_DATA(기본 board.newfact.app/) · 댓글 보기 주소 = window.NF_BOARD_PAGE_URL */
(function () {
  'use strict';
  if (window.NFBoard) return;
  var W = window, D = document;
  var slash = function (s) { return String(s).replace(/\/?$/, '/'); };
  var IMG = slash(W.NF_BOARD_IMG || 'https://img.newfact.app/board/');      // stickers/c_{키}.webp · avatars/{id}.webp
  var DATA = slash(W.NF_BOARD_DATA || 'https://board.newfact.app/');        // v1/… 읽기 파일(공개 · 1분 캐시)
  var PAGE = W.NF_BOARD_PAGE_URL || '/p/comment.html';
  var FIRST = 5, STEP = 10, CARD_N = 3, CHUNK = 50, INDEX_N = 20;
  var KEY_RE = /^(stock-[a-z0-9.-]{1,20}|p-[a-z0-9-]{1,70}|post-[a-z0-9-]{1,70}|(market-kr|market-us|kr-report)(-20[0-9]{2}-[01][0-9]-[0-3][0-9])?)$/;   // = 서버 infra/board KEY_RE
  var DAY_RE = /^(market-kr|market-us|kr-report)-(\d{4})-(\d{2})-(\d{2})$/;
  var AVA_RE = /^[apfg](0[1-9]|1[0-2])$/;
  var STK_RE = /\[:([a-z]+_[a-z]+):\]/g;
  // 프로필 그림이 없는 회원 = 별명으로 고정 배정(목업 ava_of 와 같은 값: 동물 · 히어로 24종 − 캐릭터 그림 10 − a12)
  var AVA_POOL = ['a01', 'a02', 'a03', 'a04', 'a05', 'a06', 'a07', 'a08', 'a09', 'a10', 'a11', 'p03', 'p11'];
  var FSS_URL = 'https://www.fss.or.kr/fss/main/sub1Unfair.do?menuNo=200080';
  var GUARD = '신고가 3번 쌓인 댓글은 자동으로 가려집니다. 오픈채팅 · 텔레그램 주소와 연락처는 등록되지 않습니다.';
  var EMPTY_CARD = ['down_happy', '첫 댓글을 남겨 보세요', '가볍게 한마디도 좋아요'];

  // 나중에 붙일 자리 — 기본은 아무것도 하지 않는다(로그인 · 쓰기 · 맨 위 그래프 · 종목 카드)
  var hooks = {
    top: function (ctx) { return null; },          // 댓글 보기 맨 위(종목 60일 그래프 · 코스피 하루 그래프 · 배너 · Hot Issue 머리) → {html|node, card:true(외곽선 카드 · 그래프 · 그림이면)}
    stockCard: function (sym, tag) { return ''; },  // 글에 붙은 종목 카드 HTML(값 = 우리 종가 파일)
    needLogin: function (el) {},                    // 로그인 전 점 세 개 · 좋아요 · 답글 칸 · 연필을 눌렀을 때
    write: null                                     // 연필(글쓰기) — 없으면 needLogin
  };
  if (W.NF_BOARD_HOOKS) Object.keys(W.NF_BOARD_HOOKS).forEach(function (k) { hooks[k] = W.NF_BOARD_HOOKS[k]; });   // 테마 · 시험 페이지가 미리 넣어 둔 것

  // ---------------------------------------------------------------- 그림 · 아이콘 (목업과 같은 SVG)
  var SV = 'aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"';
  var LOGO = '<svg viewBox="0 0 313 286" width="14" height="13" aria-hidden="true"><path d="M313 134L164.968 286H35L189.03 134H313Z" fill="#DD0000"/><path d="M164.519 0H287L128.954 147H0L164.519 0Z" fill="#000000"/></svg>';
  var BUB_PATH = '<path d="M4.5 4.5h13a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2H10l-4 3.5v-3.5H4.5a2 2 0 0 1-2-2V6.5a2 2 0 0 1 2-2z"/><path d="M8.5 10.25h.01M13.5 10.25h.01" stroke-width="2"/></svg>';
  var BUBBLE = '<svg class="cv-bub" viewBox="0 0 22 22" width="22" height="22" ' + SV + ' stroke-width="1.6">' + BUB_PATH;
  var BUBBLE_NAV = '<svg viewBox="0 0 22 22" width="22" height="22" ' + SV + ' stroke-width="1.6">' + BUB_PATH;
  var DOTS = '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" fill="currentColor"><circle cx="8" cy="3" r="1.3"/><circle cx="8" cy="8" r="1.3"/><circle cx="8" cy="13" r="1.3"/></svg>';
  var TH = '<svg viewBox="0 0 24 24" width="20" height="20" ' + SV + ' stroke-width="1.7">';
  var UP_ICON = TH + '<path d="M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z"/><path d="M7 10v12"/></svg>';
  var DOWN_ICON = TH + '<path d="M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88Z"/><path d="M17 14V2"/></svg>';
  var SIREN = '<svg viewBox="0 0 16 16" ' + SV + ' stroke-width="1.6"><path d="M4.5 12.5V9a3.5 3.5 0 0 1 7 0v3.5M3 12.5h10M8 2v1.3M2.8 4.2l.9.9M13.2 4.2l-.9.9"/></svg>';
  var WARN = '<svg width="14" height="14" style="flex:none;margin-top:2px;" viewBox="0 0 16 16" ' + SV + ' stroke-width="1.6"><path d="M8 2 14.5 13.5h-13z"/><path d="M8 6.5v3.2M8 11.6v.1"/></svg>';
  var PENCIL = '<svg viewBox="0 0 16 16" ' + SV + ' stroke-width="1.6"><path d="M10.5 2.5l3 3L6 13H3v-3z"/><path d="M9 14h4.5"/></svg>';
  var LINK_ICON = '<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true" style="vertical-align:-1px;" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 11.5 11.5 4.5"/><path d="M6 4.5h5.5V10"/></svg>';
  var ACC_CHEV = '<svg class="acc-chev" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex:none;transition:transform .15s;"><path d="M4 6l4 4 4-4"/></svg>';
  var FOLD_BTN = 'cursor:pointer;list-style:none;display:flex;justify-content:center;align-items:center;gap:6px;padding:8px 12px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;color:#111;font-size:14px;line-height:20px;font-weight:700;';   // = design_kit FOLD_BTN

  // ---------------------------------------------------------------- 도움
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function q(s, r) { return (r || D).querySelector(s); }
  function qa(s, r) { return [].slice.call((r || D).querySelectorAll(s)); }
  function html(s) { var t = D.createElement('template'); t.innerHTML = s; return t.content; }
  // 날짜 = 한국 시간 `11.27 16:10`(다른 해 = `2025.11.27 16:10`)
  function kst(ms) { var d = new Date(+ms + 9 * 3600e3); return { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate(), h: d.getUTCHours(), mi: d.getUTCMinutes() }; }
  function when(ms) {
    if (!ms) return '';
    var t = kst(ms), now = kst(Date.now());
    return (t.y !== now.y ? t.y + '.' : '') + pad(t.m) + '.' + pad(t.d) + ' ' + pad(t.h) + ':' + pad(t.mi);
  }
  function isNew(ms) { var a = Date.now() - ms; return a >= 0 && a < 864e5; }

  // md5(별명) → 그림 배정 — 목업 ava_of(): int(md5(별명), 16) % 풀 크기
  function md5hex(s) {
    var b = unescape(encodeURIComponent(s)), n = b.length, i, w = [], len = (((n + 8) >> 6) + 1) * 16;
    for (i = 0; i < len; i++) w[i] = 0;
    for (i = 0; i < n; i++) w[i >> 2] |= b.charCodeAt(i) << ((i % 4) * 8);
    w[n >> 2] |= 0x80 << ((n % 4) * 8);
    w[len - 2] = n * 8;
    var S = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21], K = [];
    for (i = 0; i < 64; i++) K[i] = (Math.abs(Math.sin(i + 1)) * 4294967296) | 0;
    var h = [0x67452301, 0xefcdab89 | 0, 0x98badcfe | 0, 0x10325476];
    for (var o = 0; o < len; o += 16) {
      var a = h[0], bb = h[1], c = h[2], d = h[3];
      for (i = 0; i < 64; i++) {
        var f, g;
        if (i < 16) { f = (bb & c) | (~bb & d); g = i; }
        else if (i < 32) { f = (d & bb) | (~d & c); g = (5 * i + 1) % 16; }
        else if (i < 48) { f = bb ^ c ^ d; g = (3 * i + 5) % 16; }
        else { f = c ^ (bb | ~d); g = (7 * i) % 16; }
        var x = (a + f + K[i] + w[o + g]) | 0, sh = S[(i >> 4) * 4 + (i % 4)];
        a = d; d = c; c = bb; bb = (bb + ((x << sh) | (x >>> (32 - sh)))) | 0;
      }
      h[0] = (h[0] + a) | 0; h[1] = (h[1] + bb) | 0; h[2] = (h[2] + c) | 0; h[3] = (h[3] + d) | 0;
    }
    var out = '';
    h.forEach(function (v) { for (var j = 0; j < 4; j++) out += pad16((v >>> (j * 8)) & 255); });
    return out;
  }
  function pad16(v) { return (v < 16 ? '0' : '') + v.toString(16); }
  function avaOf(it) {
    if (it.ava && AVA_RE.test(it.ava)) return it.ava;
    var hx = md5hex(it.nick || '회원'), r = 0, n = AVA_POOL.length;
    for (var i = 0; i < hx.length; i++) r = (r * 16 + parseInt(hx.charAt(i), 16)) % n;
    return AVA_POOL[r];
  }

  // ---------------------------------------------------------------- 자료 읽기 (board.newfact.app, 늘 ?o=w)
  var cache = {};
  function getJSON(path) {
    if (cache[path]) return cache[path];
    var p = (W.NF_BOARD_FETCH || fetch)(DATA + path + '?o=w', { credentials: 'omit' }).then(function (r) {
      if (r.status === 404 || r.status === 403) return null;   // 아직 댓글이 없는 자리 = 파일 없음
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
    p.catch(function () { delete cache[path]; });
    return (cache[path] = p);
  }
  // 한 자리의 글 — index.json(최신 20) 다음은 묶음 b/{n}.json(50개씩)을 아래로
  function Feed(key) { this.key = key; this.items = []; this.ids = {}; this.total = 0; this.min = Infinity; this.next = -1; this.done = false; this.ready = null; }
  Feed.prototype.add = function (arr) {
    var f = this;
    arr.forEach(function (x) { if (x && x.id && !f.ids[x.id]) { f.ids[x.id] = 1; f.items.push(x); } });
    f.items.sort(function (a, b) { return (b.seq || 0) - (a.seq || 0); });
    f.items.forEach(function (x) { if (x.seq && x.seq < f.min) f.min = x.seq; });
  };
  Feed.prototype.init = function () {
    var f = this;
    if (f.ready) return f.ready;
    return (f.ready = getJSON('v1/' + f.key + '/index.json').then(function (j) {
      if (!j) { f.done = true; return f; }
      var its = j.items || [];
      f.total = j.posts || 0; f.cs = j.chunk_size || CHUNK; f.add(its);
      f.next = its.length >= INDEX_N && f.min > 1 ? Math.floor((f.min - 2) / f.cs) : -1;
      f.done = f.next < 0;
      return f;
    }));
  };
  Feed.prototype.need = function (n) {
    var f = this;
    return f.init().then(function loop() {
      if (f.items.length >= n || f.done) return f;
      var lim = f.min;
      return getJSON('v1/' + f.key + '/b/' + f.next + '.json').then(function (j) {
        f.add(((j && j.items) || []).filter(function (x) { return x.seq < lim; }));
        f.next--; if (f.next < 0) f.done = true;
        return loop();
      });
    });
  };
  Feed.prototype.left = function (shown) { return Math.max(0, (this.done ? this.items.length : Math.max(this.total, this.items.length)) - shown); };

  // ---------------------------------------------------------------- 열쇠
  function labels(doc) { return qa('a[rel="tag"]', doc).map(function (a) { return a.textContent.trim(); }); }
  function rawTitle(doc) {
    var og = q('meta[property="og:title"]', doc);
    var h = q('.post-outer-container .post-title', doc) || q('.post-title', doc);
    return ((og && og.getAttribute('content')) || (h && h.textContent) || '').replace(/\s+/g, ' ').trim();
  }
  function krCode(doc) { var e = q('.post-body [data-kr-code]', doc); var v = e && e.getAttribute('data-kr-code'); return /^\d{6}$/.test(v || '') ? v : ''; }
  function titleTicker(doc) { var m = /(?:^|\s)([A-Z][A-Z0-9.\-]{0,5})\s+주가/.exec(rawTitle(doc)); return m ? m[1] : ''; }
  function keyOf(doc, loc) {
    doc = doc || D; loc = loc || location;
    var ok = function (k) { return k && KEY_RE.test(k) ? k : null; };
    if (W.NF_BOARD_KEY) return ok(W.NF_BOARD_KEY);
    var mk = q('.post-body [data-nf-board-key]', doc);
    if (mk) return ok(mk.getAttribute('data-nf-board-key'));
    if (!doc.body || !doc.body.classList.contains('item-view')) return null;
    var path = loc.pathname, m;
    if (path === '/p/comment.html') return null;
    if (path === '/p/stock.html') { var s = new URLSearchParams(loc.search).get('s') || ''; return /^[A-Za-z0-9.-]{1,20}$/.test(s) ? ok('stock-' + s.toLowerCase()) : null; }
    if ((m = /^\/p\/([a-z0-9-]+)\.html$/.exec(path))) {
      var name = m[1];
      if (/-etf$/.test(name)) return ok('stock-' + (krCode(doc) || name.slice(0, -4)));
      if (/-stock$/.test(name)) {
        var kc = krCode(doc) || (/-(\d{6})-stock$/.exec(name) || [])[1];
        if (kc) return ok('stock-' + kc);
        var tk = titleTicker(doc).toLowerCase(), ts = tk.replace(/\./g, '-');
        if (tk && (name === ts + '-stock' || name.slice(-(ts.length + 7)) === '-' + ts + '-stock')) return ok('stock-' + tk);
        return null;
      }
      return ok('p-' + name);
    }
    if ((m = /^\/(\d{4})\/(\d{2})\/([a-z0-9-]+)\.html$/.exec(path))) {
      var y = +m[1], mo = +m[2], slug = m[3], tags = labels(doc);
      var r = /^korea-stock-market-report-(\d{4}-\d{2}-\d{2})$/.exec(slug);
      if (r) return ok('kr-report-' + r[1]);
      if (tags.indexOf('한국 증시 리포트') >= 0) return null;
      if (tags.indexOf('증시 시황') >= 0) {
        var kr = tags.indexOf('한국 증시') >= 0, us = tags.indexOf('미국 증시') >= 0;
        var d = /^(\d{1,2})\.(\d{1,2})\s*증시 시황/.exec(rawTitle(doc));
        if (kr === us || !d) return null;
        var tm = +d[1], yy = y + (tm - mo > 6 ? -1 : mo - tm > 6 ? 1 : 0);   // 12.31 시황이 1월 주소에 실린 경우
        return ok('market-' + (kr ? 'kr' : 'us') + '-' + yy + '-' + pad(tm) + '-' + pad(+d[2]));
      }
      return ok('post-' + slug);
    }
    return null;
  }
  // 열쇠 → 제목 줄 글자 · 종류
  function dayTitle(key) {
    var m = DAY_RE.exec(key); if (!m) return '';
    return m[3] + '.' + m[4] + ' ' + (m[1] === 'kr-report' ? '한국 증시 리포트' : '증시 시황');
  }
  function kindOf(key) { return /^stock-/.test(key) ? 'stock' : /^kr-report/.test(key) ? 'report' : /^market-/.test(key) ? 'story' : /^p-/.test(key) ? 'page' : 'post'; }
  function titleOf(key, doc) {
    if (DAY_RE.test(key)) return dayTitle(key);
    var raw = rawTitle(doc || D);
    if (/^stock-/.test(key)) {
      var tk = key.slice(6).toUpperCase(), nm = raw.replace(/\s*주가(\s*·\s*실적 일정)?\s*$/, '');
      if (nm.slice(-tk.length - 1) === ' ' + tk) nm = nm.slice(0, -tk.length - 1);
      return nm.trim() || tk;
    }
    return raw;
  }
  function backOf(key) {
    var m;
    if ((m = /^p-(.+)$/.exec(key))) return '/p/' + m[1] + '.html';
    if ((m = /^stock-(.+)$/.exec(key))) return '/p/stock.html?s=' + encodeURIComponent(/^\d{6}$/.test(m[1]) ? m[1] : m[1].toUpperCase());
    if (/^kr-report/.test(key)) return '/search/label/' + encodeURIComponent('한국 증시 리포트');
    if (/^market-/.test(key)) return '/search/label/' + encodeURIComponent('증시 시황');
    return '/';
  }
  function pageUrl(o) {
    var s = PAGE + (PAGE.indexOf('?') >= 0 ? '&' : '?') + 'k=' + encodeURIComponent(o.k);
    if (o.c) s += '&c=' + encodeURIComponent(o.c);
    if (o.t) s += '&t=' + encodeURIComponent(o.t);
    if (o.u) s += '&u=' + encodeURIComponent(o.u);
    return s;
  }
  function safePath(u) { return typeof u === 'string' && /^\/(?![\/\\])/.test(u) ? u : ''; }

  // ---------------------------------------------------------------- 조각 (목업 head · item · reacts · rich · card 와 같은 HTML)
  function avatar(it) {
    if (it.owner) return '<span class="cm-avatar is-owner">' + LOGO + '</span>';
    return '<span class="cm-avatar" style="background:none;"><img src="' + IMG + 'avatars/' + avaOf(it) + '.webp" alt="" width="24" height="24"></span>';
  }
  function nameOf(it) { return it.owner ? 'Newfact' : (it.nick || '회원'); }
  function head(it) {
    var menu = it.owner ? '' : '<button class="cv-menu" type="button" aria-label="신고" data-need-login>' + DOTS + '</button>';
    return '<div class="cv-head">' + avatar(it) + '<span class="cm-name">' + esc(nameOf(it)) + '</span>'
      + '<span class="cm-date">' + when(it.created) + (it.edited ? '<span class="cv-edited">수정됨</span>' : '') + '</span>' + menu + '</div>';
  }
  // 글 → HTML: 스티커는 문장 줄에 넣지 않는다 — 글자 앞 것 = 위 줄, 나머지 = 아래 줄
  function stkImg(cls, px) { return function (k) { return '<img class="' + cls + '" src="' + IMG + 'stickers/c_' + k + '.webp" alt="" width="' + px + '" height="' + px + '">'; }; }
  function rich(text) {
    text = String(text || '');
    var row = function (ks) { return ks.length ? '<span class="cv-stk-row">' + ks.map(stkImg('cv-stk-in', 80)).join('') + '</span>' : ''; };
    var lead = /^(?:\s*\[:[a-z]+_[a-z]+:\])+/.exec(text), toks = function (s) { var o = [], m; STK_RE.lastIndex = 0; while ((m = STK_RE.exec(s))) o.push(m[1]); return o; };
    var top = lead ? toks(lead[0]) : [], rest = lead ? text.slice(lead[0].length) : text, tail = toks(rest);
    var body = rest.replace(STK_RE, ' ').replace(/[ \t]{2,}/g, ' ').trim();
    return row(top) + esc(body) + row(tail);
  }
  function plain(text) { return String(text || '').replace(STK_RE, ' ').trim(); }
  function reacts(it) {
    var up = it.up || 0, dn = it.down || 0;
    return '<button class="cv-react" type="button" data-react="up" data-need-login aria-label="좋아요 ' + up + '">' + UP_ICON + '<span>' + up + '</span></button>'
      + '<button class="cv-react" type="button" data-react="down" data-need-login aria-label="싫어요 ' + dn + '">' + DOWN_ICON + '<span>' + dn + '</span></button>';
  }
  function replyLink(n, link) { return '<a class="cv-reply' + (n ? ' has' : '') + '" href="' + esc(link) + '" aria-label="답글 ' + n + '개 · 답글 쓰기">' + BUBBLE + '<span>' + n + '</span></a>'; }
  function goneRow(it, link) {   // 신고 3번 = 가림 · 지운 글(답글이 있어 자리만 남은 것)
    if (it.hidden) return '<li class="cv-item"><div class="cv-head"><span class="cm-avatar is-hidden">' + SIREN + '</span><span class="cv-hidden">신고가 쌓여 가려진 댓글입니다.</span></div></li>';
    var n = it.replies || 0;
    return '<li class="cv-item"><div class="cv-head"><span class="cm-avatar is-hidden"></span><span class="cv-hidden">삭제된 댓글입니다.</span></div>'
      + (n && link ? '<div class="cv-foot">' + replyLink(n, link) + '</div>' : '') + '</li>';
  }
  function stock(sym, tag) { return sym ? (hooks.stockCard(sym, tag) || '') : ''; }
  function item(it, link) {
    if (it.hidden || it.deleted) return goneRow(it, link);
    var n = it.replies || 0;
    return '<li class="cv-item">' + head(it)
      + '<a class="cv-main" href="' + esc(link) + '"><div class="cv-title">' + esc(it.title || '') + '</div><p class="cv-text">' + rich(it.text) + '</p>' + stock(it.sym, 'span') + '</a>'
      + '<div class="cv-foot">' + reacts(it) + replyLink(n, link) + '</div></li>';
  }
  function guard() {
    return '<p class="cv-guard" style="display:flex;gap:6px;align-items:flex-start;margin:14px 0 14px;padding:10px 12px;background:#F3F4F6;border:0;'
      + 'border-radius:8px;font-size:13px;line-height:19px;color:#6B7280;word-break:keep-all;">' + WARN + '<span>' + esc(GUARD) + '</span></p>';
  }
  function fss() { return '<p class="cv-fss"><a href="' + FSS_URL + '" target="_blank" rel="noopener">불법 주식 리딩방 금융감독원 신고<span class="cv-fss-go">' + LINK_ICON + '</span></a> 국번 없이 1332</p>'; }
  function status(t) { return '<div class="cm-status">' + esc(t) + '</div>'; }

  // ---------------------------------------------------------------- 1) 글 끝 카드
  function card(it, link) {
    var k = (/\[:([a-z]+_[a-z]+):\]/.exec(it.text || '') || [])[1];
    var pic = k ? stkImg('cc-stk', 56)(k) : '';
    var n = it.replies || 0, up = it.up || 0, dn = it.down || 0;
    return '<a class="cc-card" href="' + esc(link) + '"><div class="cc-head">' + avatar(it) + '<span class="cm-name">' + esc(nameOf(it)) + '</span>'
      + '<span class="cc-date">' + when(it.created) + '</span></div><div class="cc-row"><div class="cc-body"><div class="cc-title">' + (isNew(it.created) ? '<span class="cc-new">NEW</span>' : '') + esc(it.title || '') + '</div>'
      + '<p class="cc-text">' + esc(plain(it.text)) + '</p></div>' + pic + '</div>'
      + '<div class="cc-foot"><span aria-label="좋아요 ' + up + '">' + UP_ICON + up + '</span><span aria-label="싫어요 ' + dn + '">' + DOWN_ICON + dn + '</span>'
      + '<span aria-label="답글 ' + n + '개">' + BUBBLE + n + '</span></div></a>';
  }
  function cardsBlock(items, ctx) {
    var shown = items.filter(function (x) { return !x.hidden && !x.deleted; }).slice(0, CARD_N);
    if (!shown.length) {
      return '<div data-cc class="cc-one"><div class="cc-track"><a class="cc-card cc-empty" href="' + esc(ctx.list) + '"><div class="cc-row" style="justify-content:center;">'
        + '<img class="cc-stk" src="' + IMG + 'stickers/c_' + EMPTY_CARD[0] + '.webp" alt="" width="56" height="56" style="margin:0;">'
        + '<div class="cc-body" style="flex:0 1 auto;"><div class="cc-title" style="margin:0;white-space:normal;font-weight:400;">' + EMPTY_CARD[1] + '</div>'
        + '<p class="cc-text" style="margin-top:2px;white-space:normal;">' + EMPTY_CARD[2] + '</p></div></div></a></div></div>';
    }
    var one = shown.length === 1;
    var dots = one ? '' : '<div class="cc-dots">' + shown.map(function (x, i) { return '<button class="cc-dot" type="button" aria-label="' + (i + 1) + '번째 댓글"></button>'; }).join('') + '</div>';
    return '<div data-cc class="' + (one ? 'cc-one' : '') + '"><div class="cc-track">'
      + shown.map(function (x) { return card(x, pageUrl({ k: ctx.key, c: x.id, t: ctx.title, u: ctx.src })); }).join('') + '</div>' + dots + '</div>';
  }
  function carousel(w) {   // = 목업 CC_JS: 3초마다 다음 카드 · 손대면 5초 멈춤 · 점 = 지금 카드
    var t = q('.cc-track', w), d = qa('.cc-dot', w);
    if (!t || !d.length) return;
    var cs = qa('.cc-card', t), held = 0;
    function cur() { var c = t.scrollLeft + t.clientWidth / 2, b = 0, bd = 1e9; cs.forEach(function (x, i) { var dd = Math.abs(x.offsetLeft + x.offsetWidth / 2 - t.offsetLeft - c); if (dd < bd) { bd = dd; b = i; } }); d.forEach(function (x, i) { x.classList.toggle('is-on', i === b); }); }
    function go(i) { var c = cs[i]; t.scrollTo({ left: c.offsetLeft - t.offsetLeft - (t.clientWidth - c.offsetWidth) / 2, behavior: 'smooth' }); }
    function hold() { held = Date.now(); }
    t.addEventListener('scroll', function () { clearTimeout(cur.t); cur.t = setTimeout(cur, 60); }, { passive: true });
    d.forEach(function (x, i) { x.addEventListener('click', function () { go(i); hold(); }); });
    ['touchstart', 'pointerdown', 'wheel'].forEach(function (e) { t.addEventListener(e, hold, { passive: true }); });
    cur();
    setInterval(function () { if (D.hidden || Date.now() - held < 5000) return; var i = d.findIndex(function (x) { return x.classList.contains('is-on'); }); go((i + 1) % cs.length); }, 3000);
  }
  function renderCards(key) {
    var nav = q('.post-nav');
    if (!nav) return;
    var ctx = { key: key, title: titleOf(key), src: location.pathname + location.search };
    ctx.list = pageUrl({ k: key, t: ctx.title, u: ctx.src });
    qa('section.comments[data-post-id]').forEach(function (s) { s.hidden = true; });   // 옛 댓글 칸(Firebase)
    var old = q('.post-nav-cm', nav); if (old) old.parentNode.removeChild(old);
    var btn = D.createElement('a');
    btn.className = 'post-nav-cm'; btn.href = ctx.list; btn.style.textDecoration = 'none';
    btn.innerHTML = BUBBLE_NAV + '<span class="cm-label">댓글</span>';
    nav.insertBefore(btn, nav.firstChild);
    var sec = D.createElement('section');
    sec.className = 'comments is-foldable is-open'; sec.setAttribute('data-nf-cards', '');
    nav.parentNode.insertBefore(sec, nav.nextSibling);
    var f = new Feed(key);
    f.init().then(function () {
      var n = f.total;
      btn.classList.toggle('has-cm', n > 0);
      btn.setAttribute('aria-label', '댓글 ' + n + '개 · 댓글 화면으로');
      q('.cm-label', btn).textContent = '댓글 ' + n;
      sec.innerHTML = '<div class="comments-panel">' + cardsBlock(f.items, ctx) + '</div>';
      carousel(q('[data-cc]', sec));
    }).catch(function () { sec.parentNode.removeChild(sec); });
  }

  // ---------------------------------------------------------------- 제목 줄 · 돌아가기 (테마 고정 제목 줄을 그대로 쓰고 글자만 바꾼다)
  function setTitle(main, sub) {
    var h = q('.post-outer-container .post-title') || q('.post-title');
    if (!h) return;
    var host = q('.post-title-label', h) || h, s = q('.post-title-sub', host);
    if (s && s.textContent === sub && host.firstChild && host.firstChild.nodeValue === main) return;
    host.textContent = main;
    s = D.createElement('span'); s.className = 'post-title-sub'; s.style.cssText = 'position:relative;top:1px;'; s.textContent = sub;
    host.appendChild(s);
    D.title = main + ' ' + sub;
  }
  function setBack(root, url, label) {
    if (!q('[data-title-back]', root)) {   // 테마가 아직 제목 줄을 만들기 전이면 이 표시를 읽는다
      var mk = D.createElement('span'); mk.hidden = true; mk.setAttribute('data-title-back', url); mk.setAttribute('data-title-back-label', label);
      root.insertBefore(mk, root.firstChild);
    }
    var b = q('.pr-back');
    if (!b || b.getAttribute('data-nf') === url) return;
    var n = b.cloneNode(true);   // 테마가 단 클릭(옛 주소)을 떼고 다시 단다
    n.href = url; n.setAttribute('aria-label', label); n.setAttribute('data-nf', url);
    n.addEventListener('click', function (e) { if (W.asTitleBack) W.asTitleBack(e, url); });
    b.parentNode.replaceChild(n, b);
  }
  function moveFss() {   // 신고 띠 = 테마 목록 · TOP 줄 아래로(목업 write_out)
    var band = q('[data-nf-page] .cv-fss'), nav = q('.post-nav');
    if (band && nav) nav.parentNode.insertBefore(band, nav.nextSibling);
  }

  // ---------------------------------------------------------------- 2) 댓글 보기
  function renderList(root, ctx) {
    var groups = [{ key: ctx.key, label: '', feed: new Feed(ctx.key) }];
    var dm = DAY_RE.exec(ctx.key);
    var daysP = dm ? getJSON('v1/' + dm[1] + '/days.json').catch(function () { return null; }) : Promise.resolve(null);
    var topv = hooks.top({ key: ctx.key, kind: kindOf(ctx.key), title: ctx.title }) || null;
    Promise.all([groups[0].feed.need(FIRST), daysP]).then(function (r) {
      var f = r[0], days = r[1];
      if (dm && days && days.days) {
        var cur = dm[2] + '-' + dm[3] + '-' + dm[4];
        days.days.filter(function (d) { return d.date < cur && d.posts > 0; }).forEach(function (d) {
          var k = dm[1] + '-' + d.date;
          if (KEY_RE.test(k)) groups.push({ key: k, label: dayTitle(k), feed: new Feed(k) });
        });
      }
      var card = topv && topv.card;
      root.innerHTML = '<div data-design="2" style="font-family:var(--report-font);"><div data-nf-top></div>'
        + '<div class="comments is-open cc-page' + (card ? ' cc-after-card' : '') + '"><div class="cc-page-h">댓글 <span class="cc-n">' + f.total + '</span></div>'
        + guard() + '<ol class="cv-list"></ol>'
        + '<button type="button" data-cmore style="' + FOLD_BTN + 'width:100%;"><span></span> ' + ACC_CHEV + '</button>' + fss() + '</div></div>';
      if (topv) { var slot = q('[data-nf-top]', root); if (topv.node) slot.appendChild(topv.node); else if (topv.html) slot.innerHTML = topv.html; }
      var list = q('.cv-list', root), btn = q('[data-cmore]', root), gi = 0, shown = 0, first = 0, busy = false;
      var link = function (g, it) { return pageUrl({ k: g.key, c: it.id, t: g.key === ctx.key ? ctx.title : g.label, u: g.key === ctx.key ? ctx.src : '' }); };
      function add(n) {
        var g = groups[gi], its = g.feed.items.slice(shown, shown + n);
        list.appendChild(html(its.map(function (it) { return item(it, link(g, it)); }).join('')));
        shown += its.length;
        return its.length;
      }
      function label() {
        var g = groups[gi], rem = g.feed.left(shown), t;
        if (rem > 0) t = '댓글 ' + Math.min(STEP, rem) + '개 더 보기';
        else if (gi + 1 < groups.length) t = groups[gi + 1].label + ' 댓글 보기';
        else if (gi > 0 || shown > first) t = '접기';
        else { btn.style.display = 'none'; return; }
        btn.style.display = 'flex';
        q('span', btn).textContent = t;
        btn.classList.toggle('is-open', t === '접기');
      }
      first = add(FIRST);
      label();
      btn.addEventListener('click', function () {
        if (busy) return;
        var g = groups[gi];
        if (g.feed.left(shown) > 0) {
          busy = true;
          g.feed.need(shown + STEP).then(function () { if (!add(STEP)) g.feed.done = true; }).catch(function () {}).then(function () { busy = false; label(); });
        } else if (gi + 1 < groups.length) {
          busy = true; gi++; shown = 0;
          var day = D.createElement('li'); day.className = 'cv-day'; day.textContent = groups[gi].label + '에 달린 댓글';
          list.appendChild(day);
          groups[gi].feed.need(STEP).then(function () { add(STEP); }).catch(function () {}).then(function () { busy = false; label(); });
        } else {
          while (list.children.length > first) list.removeChild(list.lastChild);
          gi = 0; shown = first; label();
          btn.scrollIntoView({ block: 'center' });
        }
      });
      if (!q('.cv-fab')) {
        var fab = D.createElement('button');
        fab.className = 'cv-fab'; fab.type = 'button'; fab.setAttribute('aria-label', '글쓰기'); fab.setAttribute('data-guest', ''); fab.innerHTML = PENCIL;
        fab.addEventListener('click', function () { (hooks.write || hooks.needLogin)(fab, ctx); });
        D.body.appendChild(fab);
      }
      moveFss();
    }).catch(function () { root.innerHTML = '<div class="comments is-open cc-page">' + status('댓글을 불러오지 못했습니다.') + '</div>'; });
  }

  // ---------------------------------------------------------------- 3) 글 화면 (로그인 전 모습)
  function renderThread(root, ctx) {
    getJSON('v1/' + ctx.key + '/t/' + ctx.c + '.json').then(function (j) {
      if (!j || !j.post) { root.innerHTML = '<div class="comments is-open cc-page">' + status('지워졌거나 없는 댓글입니다.') + '</div>'; return; }
      var p = j.post, reps = j.replies || [], n = p.replies != null ? p.replies : reps.length;
      var top = (p.hidden || p.deleted) ? '<ol class="cv-list">' + goneRow(p, '') + '</ol>'
        : head(p) + '<h1 class="cv-ptitle">' + esc(p.title || '') + '</h1><p class="cv-ptext">' + rich(p.text) + '</p>' + stock(p.sym, 'a')
          + '<div class="cv-big-react">' + reacts(p) + '</div>';
      var rows = reps.map(function (r) {
        if (r.hidden || r.deleted) return goneRow(r, '');
        return '<li class="cv-item">' + head(r) + '<p class="cv-text">' + rich(r.text) + '</p>' + stock(r.sym, 'a') + '<div class="cv-foot">' + reacts(r) + '</div></li>';
      }).join('');
      root.innerHTML = '<div data-design="2" style="font-family:var(--report-font);"><div class="cv-page"><div class="comments is-open cc-page">' + top
        + '<div class="cv-count">답글 ' + n + '</div><button class="cv-fake" type="button" data-need-login>답글을 쓰려면 로그인해 주세요</button>'
        + guard() + '<ol class="cv-list cv-rlist">' + rows + '</ol>' + fss() + '</div></div></div>';
      moveFss();
    }).catch(function () { root.innerHTML = '<div class="comments is-open cc-page">' + status('댓글을 불러오지 못했습니다.') + '</div>'; });
  }

  function renderPage(root) {
    var sp = new URLSearchParams(location.search), key = sp.get('k') || '';
    if (!key) { location.replace('/'); return; }   // 열쇠 없이 들어오면 홈으로
    if (!KEY_RE.test(key)) { root.innerHTML = '<div class="comments is-open cc-page">' + status('지워졌거나 없는 댓글입니다.') + '</div>'; return; }
    var c = sp.get('c') || '', t = DAY_RE.test(key) ? dayTitle(key) : (sp.get('t') || '').slice(0, 80) || (/^stock-/.test(key) ? key.slice(6).toUpperCase() : '');
    var ctx = { key: key, c: /^[a-z0-9]{8,24}$/.test(c) ? c : '', title: t, src: safePath(sp.get('u')) || backOf(key) };
    root.setAttribute('data-nf-page', '');
    var listUrl = pageUrl({ k: key, t: sp.get('t') || '', u: safePath(sp.get('u')) });
    function chrome() {
      if (ctx.c) { setTitle(t || '댓글', '댓글'); setBack(root, listUrl, '댓글 보기로'); }
      else { setTitle(t || '댓글 보기', t ? '댓글 보기' : ''); setBack(root, ctx.src, '돌아가기'); }
    }
    chrome();
    W.addEventListener('load', function () { setTimeout(chrome, 300); });
    if (ctx.c) renderThread(root, ctx); else renderList(root, ctx);
  }

  // ---------------------------------------------------------------- 시작
  function start() {
    if (W.NF_BOARD_OFF) return;
    D.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-nf-page] [data-need-login], [data-nf-cards] [data-need-login]');
      if (b) { e.preventDefault(); hooks.needLogin(b); }
    });
    var mark = q('#nf-board-page') || q('[data-nf-board="page"]');
    if (mark || location.pathname === '/p/comment.html') { renderPage(mark || q('.post-body')); return; }
    if (q('.post-body [data-no-share], .post-body [data-nf-board-off]')) return;   // 본인 · 운영자만 보는 화면 · 댓글을 끈 화면
    var key = keyOf();
    if (key) renderCards(key);
  }

  W.NFBoard = { keyOf: keyOf, hooks: hooks, titleOf: titleOf, pageUrl: pageUrl, version: '2026-11-29' };
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', start); else start();
})();
