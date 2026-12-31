/* Newfact 댓글 — 읽기 화면 (board.js, 손으로 쓴 파일 · 빌드 없음)
   화면 = 목업 experiments/comments/mock_comments.py 가 정답. 클래스 · 글자 · 여백은 목업 그대로, CSS 는 board.css(목업에서 뽑은 것) + board-extra.css.
   하는 일
     1) 글 끝 댓글 카드 — 최신 3개 · 3초마다 넘김 · 손대면 5초 멈춤 · 점 · 24시간 안 NEW · 0개 = 안내 카드. 버튼 줄 `댓글 n` = 댓글 보기로.
     2) 댓글 보기 = /p/comment.html?k=열쇠 — 제목 줄 `… 댓글 보기` · `댓글 n` · 최신 먼저 5개 → 10개씩 더 보기 → 접기.
        날마다 새 글(시황 · 한국 증시 리포트)은 그날 댓글이 끝나면 `11.26 증시 시황 댓글 보기` 로 지난날을 이어 본다(days.json).
     3) 글 화면 = /p/comment.html?k=열쇠&c=글id — 글 · 좋아요 · 싫어요 · `답글 n` · 답글 칸 · 답글들.
     4) 로그인 · 쓰기 — 글쓰기 · 글 수정(화면 전체) · 답글 · 답글 수정 · 지우기 · 신고(이유 없음) · 좋아요 · 싫어요(하루 30) ·
        처음 쓸 때(프로필 만들기 → 운영 원칙 → 프로필 설정) · 내 프로필 = /p/comment.html?me=1.
        로그인 = window.NFAuth(테마가 줌: ready · user · login · token · onChange) 가 있으면 그것, 없으면 같은 Firebase 방식으로 여기서.
        쓰기 = api.newfact.app(window.NF_BOARD_API) · Bearer ID 토큰 · 401 이면 새 토큰으로 한 번 더 · 서버 message 를 알림창으로.
   주소 인자(댓글 보기): k = 열쇠 · c = 글 id · t = 제목 줄 글자(온 글이 넣어 줌) · u = 돌아갈 글 주소(같은 사이트 경로).
   /p/comment.html 고정 페이지 본문 = <div id="nf-board-page" data-nf-board="page"></div> (없으면 글 본문 전체에 그린다) · k 가 없으면 홈(/)으로.
   /p/board.html 토론방 본문 = <div data-nf-board="feed"></div> — 여러 자리의 댓글을 방(탭)별로 한 화면에(v1/feed/{방}.json).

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
  var AVA_RE = /^(?:[apfgj](?:0[1-9]|1[0-2])|m(?:0[1-9]|[12]\d|30))$/;   // m = Newfact 가상 투자자 얼굴(회원은 못 고름 — 서버가 막음)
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
    stockSearch: null                               // 글쓰기 `종목 붙이기` 찾기(q) → [{sym, name, sub, logo}] — 없으면 버튼을 그리지 않는다
  };
  if (W.NF_BOARD_HOOKS) Object.keys(W.NF_BOARD_HOOKS).forEach(function (k) { hooks[k] = W.NF_BOARD_HOOKS[k]; });   // 테마 · 시험 페이지가 미리 넣어 둔 것

  // ---------------------------------------------------------------- 그림 · 아이콘 (목업과 같은 SVG)
  var SV = 'aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"';
  var LOGO = '<svg viewBox="0 0 313 286" width="14" height="13" aria-hidden="true"><path d="M313 134L164.968 286H35L189.03 134H313Z" fill="#DD0000"/><path d="M164.519 0H287L128.954 147H0L164.519 0Z" fill="#000000"/></svg>';
  var BUB_PATH = '<path d="M4.5 4.5h13a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2H10l-4 3.5v-3.5H4.5a2 2 0 0 1-2-2V6.5a2 2 0 0 1 2-2z"/><path d="M8.5 10.25h.01M13.5 10.25h.01" stroke-width="2"/></svg>';
  var BUBBLE = '<svg class="cv-bub" viewBox="0 0 22 22" width="22" height="22" ' + SV + ' stroke-width="1.6">' + BUB_PATH;
  var BUBBLE_NAV = '<svg viewBox="0 0 22 22" width="22" height="22" ' + SV + ' stroke-width="1.6">' + BUB_PATH;
  // 캐릭터 왕관(11-30) = 목업 CROWN(시안 A · 금색 · 끝 구슬 셋 · 아래 띠), 이름 옆 14 = 순위 화면(그림 32 · 왕관 18)과 같은 비율(그림 24 · 이름 14)
  var CROWN = '<svg class="cv-crown" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M4 18.5h16v2H4z" fill="#E0A21B"/><path d="M4 17 3 8l5 4 4-7 4 7 5-4-1 9z" fill="#F4B942" stroke="#C9870F" stroke-width="1" stroke-linejoin="round"/><circle cx="3" cy="7.5" r="1.6" fill="#F4B942" stroke="#C9870F" stroke-width="1"/><circle cx="12" cy="4.2" r="1.8" fill="#F4B942" stroke="#C9870F" stroke-width="1"/><circle cx="21" cy="7.5" r="1.6" fill="#F4B942" stroke="#C9870F" stroke-width="1"/></svg>';
  var CHAR_PAGE = W.NF_BOARD_CHAR_PAGE || '/p/investors.html';   // 가상 투자자 자기소개 페이지(#별명 = 그 사람)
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
  // 받기 시간 한도(12-23) — 휴대폰 망에서 멈춘 요청이 도는 표시를 끝없이 붙잡지 않게: 15초면 실패로(다시 열면 새로 받음)
  function timed(p, ms) { return new Promise(function (ok, no) { var t = setTimeout(function () { no(new Error('timeout')); }, ms); p.then(function (v) { clearTimeout(t); ok(v); }, function (e) { clearTimeout(t); no(e); }); }); }
  function getJSON(path) {
    if (cache[path]) return cache[path];
    var p = timed((W.NF_BOARD_FETCH || fetch)(DATA + path + '?o=w', { credentials: 'omit' }), 15e3).then(function (r) {
      if (r.status === 404 || r.status === 403) return null;   // 아직 댓글이 없는 자리 = 파일 없음
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
    p.catch(function () { delete cache[path]; });
    return (cache[path] = p);
  }
  // ---------------------------------------------------------------- 내가 쓴 것 기록(이 탭만 · 3분) — 읽기 파일은 1분 캐시 · 뒤로 가기는 옛 화면을 되살린다(bfcache).
  // 글 · 답글 · 고침 · 지움 · 표를 적어 두고, 파일을 그릴 때마다 그 파일(updated)보다 나중 것만 얹는다. 시각 = 서버 시각에 맞춘 값(skew)
  var JK = 'nf-board-j', JTTL = 180e3, jmem = [], skew = 0;
  function setSkew(ms) { if (ms > 0) skew = ms - Date.now(); }
  function jload() {
    var a = jmem; try { a = JSON.parse(sessionStorage.getItem(JK) || '[]'); } catch (e) {}
    var now = Date.now(); return (Array.isArray(a) ? a : []).filter(function (e) { return now - e.lt < JTTL; });
  }
  function jadd(e) {
    e.lt = Date.now(); e.t = e.lt + skew;
    var a = jload(); a.push(e); jmem = a;
    try { sessionStorage.setItem(JK, JSON.stringify(a)); } catch (er) {}
  }
  function clone(x) { return JSON.parse(JSON.stringify(x)); }
  // 목록 파일(index · b/n) 위에 얹기 — top = 맨 위 파일(index)이면 내 새 글을 맨 위에
  function jmerge(key, items, upd, top) {
    items = (items || []).map(clone);
    var by = {}, added = 0, removed = 0;
    items.forEach(function (x) { by[x.id] = x; });
    jload().filter(function (e) { return e.t > (upd || 0); }).forEach(function (e) {
      var x = by[e.id];
      if (e.k === 'post') { if (top && e.key === key && !by[e.item.id]) { x = clone(e.item); items.push(x); by[x.id] = x; added++; } }
      else if (e.k === 'reply') { if (by[e.post]) by[e.post].replies = (by[e.post].replies || 0) + 1; }
      else if (x && e.k === 'edit') Object.assign(x, e.f);
      else if (x && e.k === 'react') { x.up = e.up; x.down = e.down; }
      else if (x && e.k === 'del') { if (x.replies) x.deleted = true; else { items.splice(items.indexOf(x), 1); delete by[e.id]; removed++; } }
    });
    items.sort(function (a, b) { return (b.seq || 0) - (a.seq || 0); });
    return { items: items, added: added, removed: removed };
  }
  // 글 화면 파일(t/id) 위에 얹기
  function jthread(j) {
    var p = clone(j.post), reps = (j.replies || []).map(clone), by = {};
    reps.forEach(function (r) { by[r.id] = r; });
    jload().filter(function (e) { return e.t > (j.updated || 0); }).forEach(function (e) {
      var x = e.id === p.id ? p : by[e.id];
      if (e.k === 'reply') { if (e.post === p.id && !by[e.item.id]) { var r = clone(e.item); reps.push(r); by[r.id] = r; p.replies = (p.replies || 0) + 1; } }
      else if (x && e.k === 'edit') Object.assign(x, e.f);
      else if (x && e.k === 'react') { x.up = e.up; x.down = e.down; }
      else if (x && e.k === 'del') {
        if (x === p) p = { id: p.id, deleted: true, replies: p.replies, created: p.created };
        else { reps.splice(reps.indexOf(x), 1); delete by[e.id]; p.replies = Math.max(0, (p.replies || 1) - 1); }
      }
    });
    return { post: p, replies: reps };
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
      if (!j) { j = { items: [], posts: 0 }; }   // 파일 없음 = 댓글 0(내가 막 쓴 첫 글은 기록에서)
      var raw = j.items || [], m = jmerge(f.key, raw, j.updated, true), its = m.items;
      f.total = Math.max(0, (j.posts || 0) + m.added - m.removed); f.cs = j.chunk_size || CHUNK; f.add(its);
      its = raw;   // 다음 묶음 셈은 파일 그대로의 개수로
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
        f.add(jmerge(f.key, (j && j.items) || [], j && j.updated, false).items.filter(function (x) { return x.seq < lim; }));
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
    if (o.i) s += '&i=' + encodeURIComponent(o.i);   // 시황 배너 그림 주소(온 글에서)
    if (o.h) s += '&h=' + encodeURIComponent(o.h);   // 맨 위 큰 제목(Hot Issue · 증시 전망 · Newfact 기사)
    return s;
  }
  // 댓글이 달린 글 주소 = 쓴 곳(where) → 받은 주소(u, 목록 기본 주소가 아니면) → 열쇠로 아는 주소(리포트 · 고정 페이지 · 종목). 모르면 ''
  function postHref(key, where, u) {
    var w = safePath(((where && where.url) || '').replace(/^https:\/\/(www\.)?newfact\.app/, '').replace(/[?&]m=1$/, ''));
    if (w) return w;
    if (u && u !== backOf(key)) return u;
    var m = /^(kr-report|post-us-stock-market-report)-(\d{4})-(\d{2})-(\d{2})$/.exec(key);
    if (m) return '/' + m[2] + '/' + m[3] + '/' + (m[1] === 'kr-report' ? 'korea' : 'us') + '-stock-market-report-' + m[2] + '-' + m[3] + '-' + m[4] + '.html';
    return /^(p|stock)-/.test(key) ? backOf(key) : '';
  }
  function safePath(u) { return typeof u === 'string' && /^\/(?![\/\\])/.test(u) ? u : ''; }

  // ---------------------------------------------------------------- 조각 (목업 head · item · reacts · rich · card 와 같은 HTML)
  function avatar(it) {
    if (it.owner) return '<span class="cm-avatar is-owner">' + LOGO + '</span>';
    return '<span class="cm-avatar" style="background:none;"><img src="' + IMG + 'avatars/' + avaOf(it) + '.webp" alt="" width="24" height="24"></span>';
  }
  function nameOf(it) { return it.owner ? 'Newfact' : (it.nick || '회원'); }
  // 캐릭터 = 이름 + 왕관, 이름 · 그림 = 소개 페이지 그 캐릭터 자리로. 링크 안(카드)에서는 span 으로
  function charUrl(it) { return CHAR_PAGE + '#' + encodeURIComponent(it.nick || ''); }
  function charName(it, inLink) {
    var t = esc(nameOf(it)) + CROWN;
    return inLink ? '<span class="cm-name cv-char">' + t + '</span>'
      : '<a class="cm-name cv-char" href="' + esc(charUrl(it)) + '" aria-label="' + esc(nameOf(it)) + ' — Newfact 캐릭터 소개">' + t + '</a>';
  }
  function head(it) {
    var mine = isMine(it), menu = '';
    if (!it.owner || mine) menu = ME ? '<button class="cv-menu" type="button" aria-label="' + (mine ? '수정 · 삭제' : '신고') + '" data-menu="' + it.id + '">' + DOTS + '</button>'
      : '<button class="cv-menu" type="button" aria-label="신고" data-need-login>' + DOTS + '</button>';
    var who = mine && !it.owner ? '<a class="cv-me-av" href="' + esc(meUrl()) + '" aria-label="내 프로필">' + avatar(it) + '</a><a class="cm-name cv-me-link" href="' + esc(meUrl()) + '" aria-label="내 프로필">' + esc(nameOf(it)) + '</a>'
      : it.char ? '<a class="cv-char-av" href="' + esc(charUrl(it)) + '" aria-label="' + esc(nameOf(it)) + ' 소개">' + avatar(it) + '</a>' + charName(it)
      : avatar(it) + '<span class="cm-name">' + esc(nameOf(it)) + '</span>';   // 내 이름 · 그림 = 내 프로필로
    return '<div class="cv-head">' + who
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
    var up = it.up || 0, dn = it.down || 0, v = ME && ME.reacts ? ME.reacts[it.id] : null, a = ME ? '' : ' data-need-login';
    return '<button class="cv-react' + (v === 'up' ? ' is-on' : '') + '" type="button" data-react="up" data-item="' + it.id + '"' + a + ' aria-label="좋아요 ' + up + '">' + UP_ICON + '<span>' + up + '</span></button>'
      + '<button class="cv-react' + (v === 'down' ? ' is-on' : '') + '" type="button" data-react="down" data-item="' + it.id + '"' + a + ' aria-label="싫어요 ' + dn + '">' + DOWN_ICON + '<span>' + dn + '</span></button>';
  }
  function replyLink(n, link) { return '<a class="cv-reply' + (n ? ' has' : '') + '" href="' + esc(link) + '" aria-label="답글 ' + n + '개 · 답글 쓰기">' + BUBBLE + '<span>' + n + '</span></a>'; }
  function goneRow(it, link) {   // 신고 3번 = 가림 · 지운 글(답글이 있어 자리만 남은 것)
    if (it.hidden) return '<li class="cv-item" data-id="' + it.id + '"><div class="cv-head"><span class="cm-avatar is-hidden">' + SIREN + '</span><span class="cv-hidden">신고가 쌓여 가려진 댓글입니다.</span></div></li>';
    var n = it.replies || 0;
    return '<li class="cv-item" data-id="' + it.id + '"><div class="cv-head"><span class="cm-avatar is-hidden"></span><span class="cv-hidden">삭제된 댓글입니다.</span></div>'
      + (n && link ? '<div class="cv-foot">' + replyLink(n, link) + '</div>' : '') + '</li>';
  }
  function stock(sym, tag, at) { return sym ? (hooks.stockCard(sym, tag, at) || '') : ''; }   // at = 글을 쓴 때(ms) → 그때 마지막 종가
  function item(it, link) {
    if (it.hidden || it.deleted) return goneRow(it, link);
    var n = it.replies || 0;
    return '<li class="cv-item" data-id="' + it.id + '">' + head(it)
      + '<a class="cv-main" href="' + esc(link) + '"><div class="cv-title">' + esc(it.title || '') + '</div><p class="cv-text">' + rich(it.text) + '</p>' + stock(it.sym, 'span', it.created) + '</a>'
      + '<div class="cv-foot">' + reacts(it) + replyLink(n, link) + '</div>' + menuBox(it) + '</li>';
  }
  function guard() {
    return '<p class="cv-guard" style="display:flex;gap:6px;align-items:flex-start;margin:14px 0 14px;padding:10px 12px;background:#F3F4F6;border:0;'
      + 'border-radius:8px;font-size:13px;line-height:19px;color:#6B7280;word-break:keep-all;">' + WARN + '<span>' + esc(GUARD) + '</span></p>';
  }
  function fss() { return '<p class="cv-fss"><a href="' + FSS_URL + '" target="_blank" rel="noopener">불법 주식 리딩방 금융감독원 신고<span class="cv-fss-go">' + LINK_ICON + '</span></a> 국번 없이 1332</p>'; }
  function status(t) { return '<div class="cm-status">' + esc(t) + '</div>'; }
  // 불러오지 못한 화면 = 한 줄 + 다시 불러오기(가이드라인 2절 12번, page_kit.js X.retry 와 같은 꼴)
  function retry(t) { return '<span style="display:block;padding:44px 6px;text-align:center;word-break:keep-all;"><span style="display:block;font-size:16px;line-height:24px;color:#111;">' + esc(t) + '</span><button type="button" onclick="location.reload()" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;margin:12px 0 0;padding:11px 18px;border:1px solid #B5BAC0;border-radius:8px;background:#fff;color:#111;font:inherit;font-size:16px;line-height:24px;font-weight:700;white-space:nowrap;cursor:pointer;">다시 불러오기</button></span>'; }
  // 빈 칸 안내 = 확정된 댓글 0 카드(손 흔드는 하락이)와 같은 꼴, 링크 아님(목업 empty_guide)
  function emptyGuide(t, sub) {
    return '<div class="cc-card cc-empty cv-empty"><div class="cc-row" style="justify-content:center;"><img class="cc-stk" src="' + IMG + 'stickers/c_down_happy.webp" alt="" width="56" height="56" style="margin:0;">'
      + '<div class="cc-body" style="flex:0 1 auto;"><div class="cc-title" style="margin:0;white-space:normal;font-weight:400;">' + t + '</div><p class="cc-text" style="margin-top:2px;white-space:normal;">' + sub + '</p></div></div></div>';
  }
  // 불러오는 중 = 블로그 이동 표시(#nav-veil)의 흰 원 + 로고 + 도는 줄, 제목 줄 아래(목업 LOADING)
  var LOADING = '<div class="cv-loading" role="status" aria-label="불러오는 중"><span><svg viewBox="0 0 126 116" aria-hidden="true"><path d="M66.228 0H115.534L51.9111 59.1757H0L66.228 0Z" fill="#111"/><path d="M126 53.9424L66.4091 115.131H14.0898L76.0954 53.9424H126Z" fill="#DD0000"/></svg></span></div>';
  // 보내는 중 = 같은 도는 표시를 화면 가운데에 바로(기다림 없이), 옅은 막으로 누름을 막는다 — 끝나면(성공 알림 · 오류 전에) 거둔다
  var busyEl = null, busyN = 0;
  function sending(p) {
    if (!busyN++) { busyEl = D.createElement('div'); busyEl.className = 'cv-busy'; busyEl.setAttribute('aria-busy', 'true'); busyEl.innerHTML = LOADING; D.body.appendChild(busyEl); }
    var off = function () { if (!--busyN && busyEl) { busyEl.remove(); busyEl = null; } };
    return p.then(function (r) { off(); return r; }, function (e) { off(); throw e; });
  }
  function spinIn(el) {   // 0.3초 넘게 걸릴 때만 도는 표시(빠르면 깜빡이지 않게) — 돌려받은 함수로 거둔다
    var sp = null, t = setTimeout(function () { sp = html(LOADING).firstChild; el.appendChild(sp); }, 300);
    return function () { clearTimeout(t); if (sp && sp.parentNode) sp.parentNode.removeChild(sp); };
  }

  // ---------------------------------------------------------------- 1) 글 끝 카드
  function card(it, link) {
    var k = (/\[:([a-z]+_[a-z]+):\]/.exec(it.text || '') || [])[1];
    var pic = k ? stkImg('cc-stk', 56)(k) : '';
    var n = it.replies || 0, up = it.up || 0, dn = it.down || 0;
    return '<a class="cc-card" href="' + esc(link) + '"><div class="cc-head">' + avatar(it) + (it.char ? charName(it, true) : '<span class="cm-name">' + esc(nameOf(it)) + '</span>')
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
      + shown.map(function (x) { return card(x, pageUrl({ k: ctx.key, c: x.id, t: ctx.title, u: ctx.src, i: ctx.img, h: ctx.head })); }).join('') + '</div>' + dots + '</div>';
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
    var tm = setInterval(function () { if (!D.body.contains(t)) { clearInterval(tm); return; } if (D.hidden || Date.now() - held < 5000) return; var i = d.findIndex(function (x) { return x.classList.contains('is-on'); }); go((i + 1) % cs.length); }, 3000);
  }
  function renderCards(key) {
    var nav = q('.post-nav');
    if (!nav) return;
    var ctx = { key: key, title: titleOf(key), src: location.pathname + location.search };
    if (/^market-/.test(key)) {   // 시황 = 글 맨 위 배너를 댓글 보기 맨 위에(주소만 넘김 — 댓글 보기가 글을 다시 받지 않게)
      var ln = q('link[rel="image_src"]'), im = q('.post-body img');
      ctx.img = safeImg((ln && ln.getAttribute('href')) || (im && im.getAttribute('src')) || '');
    }
    var hk = headKind(key);
    if (hk) { ctx.head = ctx.title; ctx.title = hk; headSave(key, hk); }
    if (/^stock-/.test(key)) etfSave(key);
    ctx.list = pageUrl({ k: key, t: ctx.title, u: ctx.src, i: ctx.img, h: ctx.head });
    qa('section.comments[data-post-id]').forEach(function (s) { s.hidden = true; });   // 옛 댓글 칸(Firebase)
    var old = q('.post-nav-cm', nav); if (old) old.parentNode.removeChild(old);
    qa('[data-nf-cards]').forEach(function (x) { x.parentNode.removeChild(x); });   // 다시 그릴 때(뒤로 가기로 돌아왔을 때)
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
  function setTitle(main, sub, href) {   // href = 제목을 누르면 그 글로(토론방에서 온 한국 · 미국 증시 · 종목 댓글)
    var h = q('.post-outer-container .post-title') || q('.post-title');
    if (!h) return;
    var host = q('.post-title-label', h) || h, s = q('.post-title-sub', host);
    if (s && s.textContent === sub && host.firstChild && host.firstChild.textContent === main && (host.firstChild.nodeType === 3) === !href) return;
    host.textContent = main;
    if (href) { var a = D.createElement('a'); a.href = href; a.textContent = main; a.style.cssText = 'color:inherit;text-decoration:none;'; host.textContent = ''; host.appendChild(a); }
    s = D.createElement('span'); s.className = 'post-title-sub'; s.style.cssText = 'position:relative;top:1px;'; s.textContent = sub;
    host.appendChild(s);
    D.title = main + ' ' + sub;
  }
  // 종목 댓글 보기 제목 줄 = 종목 페이지와 같은 로고 + 관심 종목 ☆(11-30, 목업 page-stock). 테마는 페이지를 열 때 한 번만 그리므로 여기서 같은 꼴로 —
  // 배지(한글 첫 글자 · 티커 두 글자, 차분한 세 색) → 우리 로고 사본이 있으면 로고. ☆ = 테마와 같은 as-watch(이 브라우저, 미국 · 한국 합쳐 100개)
  function stockMark(sym) {
    var h = q('.post-outer-container .post-title') || q('.post-title');
    if (!h || q('.title-logo', h)) return;
    var kr = /^\d{6}$/.test(sym), t = kr ? sym : sym.toUpperCase(), wk = { m: kr ? 'kr' : 'us', t: t.split('.')[0] };
    var lab = q('.post-title-label', h), host = q('.post-title-text', h) || lab || h, sub = lab && q('.post-title-sub', lab);
    var P = 'M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z';
    var load = function () { try { var a = JSON.parse(W.localStorage.getItem('as-watch') || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; } };
    var has = function () { return load().some(function (x) { return x && x.m === wk.m && x.t === wk.t; }); };
    var sb = D.createElement('button'); sb.type = 'button'; sb.className = 'as-star';
    var draw = function () { var on = has(); sb.setAttribute('aria-pressed', String(on)); sb.setAttribute('aria-label', on ? '관심 종목에서 빼기' : '관심 종목에 담기');
      sb.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + P + '" fill="' + (on ? 'currentColor' : 'none') + '" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>'; };
    var toast = function (msg, link) { var o = q('.as-toast'); if (o) o.remove(); var d = D.createElement('div'); d.className = 'as-toast';
      d.innerHTML = '<span>' + msg + '</span>' + (link ? '<a href="/p/stock-lists.html?m=' + wk.m + '#tab-%EA%B4%80%EC%8B%AC">관심 목록 보기</a>' : ''); D.body.appendChild(d);
      setTimeout(function () { d.classList.add('is-out'); setTimeout(function () { d.remove(); }, 200); }, 2500); };
    sb.addEventListener('click', function (e) {
      e.preventDefault(); e.stopPropagation();
      var a = load().filter(function (x) { return x && !(x.m === wk.m && x.t === wk.t); }), on = has();
      if (!on && a.length >= 100) { toast('관심 종목은 100개까지 담을 수 있습니다'); return; }
      if (!on) a.push(wk);
      try { W.localStorage.setItem('as-watch', JSON.stringify(a)); } catch (err) { toast('이 브라우저에서는 저장할 수 없습니다'); return; }
      draw(); toast(on ? '관심 종목에서 뺐습니다' : '관심 종목에 담았습니다', !on);
    });
    draw();
    if (sub) sub.parentNode.insertBefore(sb, sub); else host.appendChild(sb);
    var b = D.createElement('span'); b.className = 'title-logo title-badge'; b.setAttribute('aria-hidden', 'true');
    b.textContent = kr ? (host.textContent || '').trim().charAt(0) : t.replace(/[^A-Z]/g, '').slice(0, 2);
    var n = 0, C = [['#2F6F68', '#FFFFFF'], ['#5B6B3A', '#FFFFFF'], ['#86683A', '#FFFFFF']];
    for (var i = 0; i < wk.t.length; i++) n += wk.t.charCodeAt(i);
    b.style.background = C[n % 3][0]; b.style.color = C[n % 3][1];
    host.insertBefore(b, host.firstChild);
    var img = D.createElement('img'), lb = LOGO_BASE + (kr ? 'KR_' + t : encodeURIComponent(t.replace('.', '-')));
    img.alt = ''; img.className = 'title-logo';
    img.onload = function () { if (b.parentNode) b.parentNode.replaceChild(img, b); };
    img.onerror = function () { if (!img.getAttribute('data-jpg')) { img.setAttribute('data-jpg', '1'); img.src = lb + '.jpg'; } };
    img.src = lb + '.svg';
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
    if (!band || !nav) return;
    qa('.cv-fss[data-nf-moved]').forEach(function (x) { x.parentNode.removeChild(x); });   // 다시 그릴 때 옛 띠는 뺀다
    band.setAttribute('data-nf-moved', ''); nav.parentNode.insertBefore(band, nav.nextSibling);
  }

  // ================================================================ 기본 hooks — 블로그가 이미 올리는 공개 자료로(새 자료 길 없음)
  //   종목 = 간단 종목 파일 alpha-scope.pages.dev/{us|kr}/{티커}.json(1년 종가 px · 날짜 dd · 등락 chg — 종목 페이지 · 검색과 같은 파일, 예비 jsDelivr quick-{시장})
  //   종목 이름 · 로고 · 주소 = alpha-scope.pages.dev/names.json(블로그 검색 미리보기와 같은 파일)
  //   코스피 = 홈 한국 증시 카드 cards/kr-report.json(jsDelivr gh-pages, 하루 그래프 intraday) · 지난날 = alpha-scope.pages.dev/kr/bench.json(종가만)
  var GHP = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/', LOGO_BASE = GHP + 'images/logos/', PAGES = 'https://alpha-scope.pages.dev/';
  var jcache = {};
  function getAny(urls) {   // 앞 주소부터 — 실패하면 다음(예비)
    var k = urls[0];
    if (jcache[k]) return jcache[k];
    var p = (function next(i) {
      if (i >= urls.length) return Promise.reject(new Error('none'));
      return fetch(urls[i], { credentials: 'omit' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).catch(function () { return next(i + 1); });
    })(0);
    p.catch(function () { delete jcache[k]; });
    return (jcache[k] = p);
  }
  function quickOf(sym) {
    var m = /^\d{6}$/.test(sym) ? 'kr' : 'us', f = encodeURIComponent(sym.toUpperCase());
    return getAny([PAGES + m + '/' + f + '.json', 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@quick-' + m + '/' + m + '/' + f + '.json']);
  }
  var namesP = null;
  function names() {
    if (!namesP) namesP = getAny([PAGES + 'names.json']).then(function (d) {
      var by = {}; (d.stocks || []).forEach(function (r) { by[String(r.t).toUpperCase()] = r; r._n = norm(r.n); r._k = [r._n, norm(r.t)].concat(r.e ? [norm(r.e)] : [], (r.a || []).map(norm)); });
      return { rows: d.stocks || [], by: by };
    });
    namesP.catch(function () { namesP = null; });
    return namesP;
  }
  function norm(t) { return String(t || '').toLowerCase().replace(/[\s·.,\-()]/g, ''); }   // = 테마 검색 norm
  function md(day) { return +day.slice(5, 7) + '.' + day.slice(8, 10); }   // 11.27
  function dayAt(d0, off) { var t = new Date(Date.parse(d0 + 'T00:00:00Z') + off * 864e5); return t.toISOString().slice(0, 10); }
  function num(v, dec) { return (+v).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); }
  function tri(up, px) { return '<span data-tri="1" style="font-size:' + (px === 16 ? 11 : 10) + 'px;vertical-align:1px;margin-right:2px;">' + (up ? '▲' : '▼') + '</span>'; }   // = design_kit tri_span
  var C_UP = '#d93025', C_DN = '#1a73e8';
  // 홈 증시 카드 하루 그래프와 같은 셈(목업 day_chart) — 전날 종가 점선 위 빨강 · 아래 파랑 · 최고 · 최저 점, dates = 그래프 아래 날짜 셋
  function dayChart(d, dec, dates, id) {
    var Wd = 340, H = 150, T = 52, B = 32, S = 390, pc = +d.prev;
    var lo = Math.min.apply(null, d.c.concat([pc])), hi = Math.max.apply(null, d.c.concat([pc]));
    if (!(hi > lo)) return '';
    var X = function (m) { return Math.min(m, S) / S * Wd; }, Y = function (v) { return T + (hi - v) / (hi - lo) * (H - T - B); }, f1 = function (n) { return n.toFixed(1); };
    var pts = d.m.map(function (m, i) { return [X(m), Y(d.c[i])]; }), top = pts[0], bot = pts[0];
    pts.forEach(function (p) { if (p[1] < top[1]) top = p; if (p[1] > bot[1]) bot = p; });
    var by = Y(pc), ns = ' vector-effect="non-scaling-stroke"';
    var line = pts.map(function (p) { return f1(p[0]) + ',' + f1(p[1]); }).join(' ');
    var area = 'M' + f1(pts[0][0]) + ',' + f1(by) + ' L' + line.split(' ').join(' L') + ' L' + f1(pts[pts.length - 1][0]) + ',' + f1(by) + ' Z';
    var grid = [1, 2, 3].map(function (k) { return '<line x1="0" x2="' + Wd + '" y1="' + f1(H * k / 4) + '" y2="' + f1(H * k / 4) + '" stroke="#EEF1F5" stroke-width="1"' + ns + '/>'; }).join('');
    var half = function (c, clip) { return '<g clip-path="url(#' + clip + ')"><path d="' + area + '" fill="url(#g' + clip + ')"/><polyline points="' + line + '" fill="none" stroke="' + c + '" stroke-width="1.8" stroke-linejoin="round"' + ns + '/></g>'; };
    var svg = '<svg viewBox="0 0 ' + Wd + ' ' + H + '" aria-hidden="true">' + grid + '<defs>'
      + '<clipPath id="' + id + 'u"><rect x="0" y="0" width="' + Wd + '" height="' + f1(by) + '"/></clipPath>'
      + '<clipPath id="' + id + 'd"><rect x="0" y="' + f1(by) + '" width="' + Wd + '" height="' + f1(H - by) + '"/></clipPath>'
      + '<linearGradient id="g' + id + 'u" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + C_UP + '" stop-opacity=".22"/><stop offset="1" stop-color="' + C_UP + '" stop-opacity=".02"/></linearGradient>'
      + '<linearGradient id="g' + id + 'd" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="' + C_DN + '" stop-opacity=".22"/><stop offset="1" stop-color="' + C_DN + '" stop-opacity=".02"/></linearGradient></defs>'
      + half(C_UP, id + 'u') + half(C_DN, id + 'd')
      + '<line x1="0" x2="' + Wd + '" y1="' + f1(by) + '" y2="' + f1(by) + '" stroke="#9CA3AF" stroke-width="1" stroke-dasharray="2 3"' + ns + '/>'
      + '<circle cx="' + f1(top[0]) + '" cy="' + f1(top[1]) + '" r="3" fill="#fff" stroke="' + C_UP + '" stroke-width="1.5"' + ns + '/>'
      + '<circle cx="' + f1(bot[0]) + '" cy="' + f1(bot[1]) + '" r="3" fill="#fff" stroke="' + C_DN + '" stroke-width="1.5"' + ns + '/></svg>';
    function mark(p, kind, col, val) {
      var x = p[0] / Wd * 100, y = p[1] / H * 100, hx, tx, ty = kind === '최고' ? 'calc(-100% - 5px)' : '5px';
      if (x < 20) { hx = 'left:10px;'; tx = '0'; } else if (x > 80) { hx = 'right:10px;'; tx = '0'; } else { hx = 'left:' + f1(x) + '%;'; tx = '-50%'; }
      return '<span class="day-mark" style="' + hx + 'top:' + f1(y) + '%;transform:translate(' + tx + ',' + ty + ');color:' + col + ';"><span class="k">' + kind + '</span> ' + num(val, dec) + '</span>';
    }
    var body = svg + mark(top, '최고', C_UP, d.h) + mark(bot, '최저', C_DN, d.l);
    if (!dates) return '<div class="day-chart" role="img" aria-label="' + (d.sym === '^GSPC' ? 'S&amp;P 500' : 'KOSPI') + ' 하루 그래프">' + body + '</div>';
    return '<div class="day-chart" role="img" aria-label="최근 3개월 종가 그래프"><div style="position:relative;">' + body + '</div>'
      + '<div class="cc-days">' + dates.map(function (t) { return '<span>' + t + '</span>'; }).join('') + '</div></div>';
  }
  function chgSpan(c, pc, dec, px) {
    var diff = c - pc, up = diff >= 0;
    return '<span class="cc-px-c" style="color:' + (up ? C_UP : C_DN) + ';">' + (diff ? tri(up, px) : '') + num(Math.abs(diff), dec) + ' (' + Math.abs(diff / pc * 100).toFixed(2) + '%)</span>';
  }
  var STOCK_DAYS = 60;   // 종목 = 최근 60거래일 종가(목업 STOCK_DAYS)
  // ETF = 간단 종목 자료(853종목)에 없다 → ETF 페이지 봉차트 자료(data-candle 일봉)의 종가로 같은 그래프(11-30). 새 수집 0
  function candleSeries(el) {
    var j = JSON.parse(el.getAttribute('data-candle') || '{}'), b = (j.bars || []).slice(-STOCK_DAYS - 2);
    return { px: b.map(function (r) { return +r[4]; }), days: b.map(function (r) { return r[0]; }), dec: j.dec };
  }
  function etfSave(key) {
    var el = q('.post-body [data-candle]');
    if (!el || !/-etf\.html$/.test(location.pathname)) return;
    try { W.sessionStorage.setItem('nfb-bars:' + key, JSON.stringify(candleSeries(el))); } catch (e) { /* 못 맡기면 댓글 보기가 받아 옴 */ }
  }
  var etfP = {};   // ETF 페이지는 1MB 가까이 — 같은 ETF 카드가 여럿이어도 한 번만 받는다
  function etfSeries(sym, src) {
    var s = null;
    try { s = JSON.parse(W.sessionStorage.getItem('nfb-bars:stock-' + sym) || 'null'); } catch (e) { s = null; }
    if (s && s.px && s.px.length > 2) return Promise.resolve(s);
    if (etfP[sym]) return etfP[sym];
    var u = /-etf\.html$/.test(safePath(src) || '') ? safePath(src) : '/p/' + sym.toLowerCase() + '-etf.html';
    var p = etfP[sym] = fetch(u, { credentials: 'same-origin' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) {
      var el = t && q('.post-body [data-candle]', new DOMParser().parseFromString(t, 'text/html'));
      if (!el) throw new Error('no etf');
      s = candleSeries(el);
      try { W.sessionStorage.setItem('nfb-bars:stock-' + sym, JSON.stringify(s)); } catch (e) { /* 못 맡기면 다음에 다시 받음 */ }
      return s;
    });
    p.catch(function () { delete etfP[sym]; });
    return p;
  }
  function stockTop(sym, src) {
    return quickOf(sym).then(function (j) {
      var px = j.px || [], dd = j.dd || [];
      return { px: px, days: dd.length === px.length ? dd.map(function (o) { return dayAt(j.d0, o); }) : [] };
    }).catch(function () { return etfSeries(sym, src); }).then(function (j) {
      var px = j.px || [], kr = /^\d{6}$/.test(sym), dec = kr ? 0 : (j.dec != null ? j.dec : 2);
      if (px.length < 3) throw new Error('short');
      var seg = px.slice(-STOCK_DAYS - 1), days = (j.days || []).slice(-STOCK_DAYS - 1);
      var cs = seg.slice(1), n = cs.length, c = cs[n - 1], pc = px[px.length - 2];
      var d = { prev: seg[0], close: c, h: Math.max.apply(null, cs), l: Math.min.apply(null, cs), m: cs.map(function (x, k) { return Math.round(k * 390 / (n - 1)); }), c: cs };
      var dates = days.length === seg.length ? [md(days[1]), md(days[1 + Math.floor(n / 2)]), md(days[days.length - 1])] : null;
      var big = (kr ? '' : '$') + num(c, dec) + (kr ? '<small>원</small>' : '');
      return '<div class="cc-px cc-px-one"><span class="cc-px-big" style="margin-left:0;">' + big + '</span> ' + chgSpan(c, pc, dec, 16) + '</div>'
        + '<div class="cc-chart">' + dayChart(d, dec, dates, 'dc-cpage') + '</div>';
    });
  }
  function reportTop(date) {   // 그날 = 홈 카드 하루 그래프 · 지난날 = 코스피 종가 한 줄만(장중 자료는 그날 카드에만 있다)
    var line = function (c, pc) { return '<div class="cc-px cc-px-one"><b>KOSPI</b> <span>' + num(c, 2) + '</span> ' + chgSpan(c, pc, 2, 14) + '</div>'; };
    return getAny([GHP + 'cards/kr-report.json?v=' + Math.floor(Date.now() / 6e5)]).then(function (j) {
      var d = j && j.intraday;
      if (!d || d.day !== date || !d.c || d.c.length < 20) throw new Error('not today');
      return line(+d.close, +d.prev) + '<div class="cc-chart">' + dayChart(d, 2, null, 'dc-cpage') + '</div>';
    }).catch(function () {
      return getAny([PAGES + 'kr/bench.json']).then(function (b) {
        var k = b.KOSPI || {}, px = k.px || [], dd = k.dd || [];
        for (var i = dd.length - 1; i > 0; i--) if (dayAt(k.d0, dd[i]) === date) return line(px[i], px[i - 1]);
        return '';
      });
    });
  }
  function usReportTop(slug) {   // 미국 증시 리포트 = 홈 미국 카드(cards/report.json) 하루 그래프 — 카드 글 주소가 이 글일 때만(지난 글은 그날 장중 자료가 없어 빈칸)
    return getAny([GHP + 'cards/report.json?v=' + Math.floor(Date.now() / 6e5)]).then(function (j) {
      var d = j && j.intraday;
      if (!d || !d.c || d.c.length < 20 || String(j.url || '').indexOf(slug + '.html') < 0) return '';
      return '<div class="cc-px cc-px-one"><b>S&amp;P 500</b> <span>' + num(+d.close, 2) + '</span> ' + chgSpan(+d.close, +d.prev, 2, 14) + '</div>'
        + '<div class="cc-chart">' + dayChart(d, 2, null, 'dc-cpage') + '</div>';
    }).catch(function () { return ''; });
  }
  // 맨 위 = 원래 페이지 머리 그대로(11-30 사용자 A안 — 목업 issue_head · forecast_head · 기사 머리와 같게).
  // 원래 페이지에서 `댓글` 을 누를 때 잘라 이 탭에 맡겨 두고(sessionStorage), 없으면(주소로 바로 온 때) 원래 페이지를 한 번 받아 같은 자리에서 자른다.
  var HEAD_CUT = {
    // Hot Issue = 제목 · 게시 날짜 · 흰 게이지 카드(`최근 일주일 뉴스는 어느 쪽?`)까지. `주가도 같은 쪽인가?` 카드부터 아래는 잘라 냄(11-28 사용자)
    'Hot Issue': function (root) {
      var box = q('[data-head-title]', root);
      if (!box) return '';
      box = box.cloneNode(true);
      // 자르는 곳 = 게이지 카드 다음 첫 접는 카드 — 이슈마다 이름이 다르다(`주가도 같은 쪽인가?` · 이란 · 관세 · 수출 = `시장도 같은 쪽인가?`, 12-01)
      var stop = qa('summary span', box).filter(function (x) { return /^(주가|시장)도 같은/.test(x.textContent.trim()); })[0]
        || qa('details', box)[0];
      if (!stop) return '';
      while (stop.parentNode && stop.parentNode !== box) stop = stop.parentNode;
      while (stop && stop.parentNode === box) { var nx = stop.nextSibling; box.removeChild(stop); stop = nx; }
      return headClean(box);
    },
    // 증시 전망 = 증시 전망 보기 페이지와 같은 머리(11-28 확정 — 펼치는 것만 빼고 같게) — 제목(아이콘) · 급등일 줄 · 전망A · B 카드 머리 줄까지.
    // 펼치기 버튼과 펼친 안쪽(단계 · 관련 주식 정보 · 뉴스 · 신호)은 빼고, Timeline(현재 증시는? …)부터 아래는 잘라 냄
    '증시 전망': function (root) {
      var box = q('[data-head-title]', root);
      if (!box) return '';
      box = box.cloneNode(true);
      var kids = [].slice.call(box.children), g = kids.filter(function (c) { return /전망A/.test(c.textContent) && q('details', c); })[0];
      if (!g) return '';
      for (var n = g.nextSibling; n;) { var nx = n.nextSibling; box.removeChild(n); n = nx; }
      g.style.marginBottom = '0';   // 카드 아래 ~ `댓글 n` = 20 하나로(11-28 규칙, cc-after-card)
      qa('details', g).forEach(function (d) {
        [].slice.call(d.childNodes).forEach(function (c) { if (c.nodeName !== 'SUMMARY') d.removeChild(c); });
        d.removeAttribute('open');
      });
      qa('summary span', g).forEach(function (x) { var st = x.getAttribute('style') || ''; if (/width:31px;height:31px/.test(st)) x.parentNode.removeChild(x); });
      qa('summary', g).forEach(function (x) { x.setAttribute('onclick', 'return false;'); x.style.cursor = 'default'; });
      return headClean(box);
    },
    // Newfact 기사 = 기사 제목(문장 그대로 26/38 굵게) → 그 기사의 자료 사진 + 출처 줄(목업 article_top · 11-28 확정). 사진이 없는 기사는 제목만
    'Newfact 기사': function (root) {
      var h = q('h2[data-headline]', root);
      if (!h) return '';
      var box = D.createElement('div'), fig = h.nextElementSibling;
      box.innerHTML = '<h2 style="margin:4px 0 12px;padding:0 0 0 6px;font-size:26px;line-height:38px;font-weight:700;color:#111;"><span style="display:block;font-size:26px;line-height:38px;"></span></h2>';
      q('span', box).textContent = h.textContent.trim();
      if (fig && fig.nodeName === 'FIGURE') { fig = fig.cloneNode(true); fig.style.margin = '0 0 4px'; box.appendChild(fig); }   // 출처 줄 아래 4 = 기사만의 예외(11-28)
      return headClean(box);
    }
  };
  function headClean(box) {   // 테마가 페이지를 열 때 읽는 표시(제목 줄 글자 · 돌아가기)와 스크립트는 빼고 모양만
    qa('script', box).forEach(function (x) { x.parentNode.removeChild(x); });
    [box].concat(qa('*', box)).forEach(function (x) { ['data-head-title', 'data-head-date', 'data-seo-lead', 'data-title-back', 'data-title-back-label', 'data-nav', 'data-list-url'].forEach(function (a) { x.removeAttribute(a); }); });
    return box.outerHTML;
  }
  function headSave(key, kind) {
    var cut = HEAD_CUT[kind], h = '';
    if (!cut) return;
    try { h = cut(q('.post-body') || D); } catch (e) { h = ''; }
    try { if (h) W.sessionStorage.setItem('nfb-head:' + key, h); } catch (e) { /* 저장 못 하면 댓글 보기가 받아 옴 */ }
  }
  function headLoad(ctx) {
    var h = '';
    try { h = W.sessionStorage.getItem('nfb-head:' + ctx.key) || ''; } catch (e) { h = ''; }
    if (h) return Promise.resolve(h);
    var src = safePath(ctx.src) || backOf(ctx.key);
    if (src === '/') return Promise.resolve('');
    return fetch(src, { credentials: 'same-origin' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) {
      if (!t) return '';
      var doc = new DOMParser().parseFromString(t, 'text/html');
      return HEAD_CUT[ctx.title](q('.post-body', doc) || doc) || '';
    }).catch(function () { return ''; });
  }
  function bigTitle(ctx) {   // 머리를 못 가져오면 = 큰 제목만(옛 판)
    var big = ctx.title === 'Newfact 기사';
    return '<h2 style="margin:4px 0 12px;padding:0 0 0 6px;font-size:' + (big ? 26 : 22) + 'px;line-height:' + (big ? 38 : 30) + 'px;font-weight:700;color:#111;">' + esc(ctx.head) + '</h2>';
  }
  function defTop(ctx) {
    var box = D.createElement('div'), p = null, card = true, m;
    if ((m = /^stock-(.+)$/.exec(ctx.key))) p = stockTop(m[1], ctx.src);
    else if ((m = /^kr-report-(\d{4}-\d{2}-\d{2})$/.exec(ctx.key))) p = reportTop(m[1]);
    else if ((m = /^post-(us-stock-market-report-\d{4}-\d{2}-\d{2})$/.exec(ctx.key))) p = usReportTop(m[1]);   // 12-01 — 미국 리포트도 홈 카드 하루 그래프
    else if (/^market-/.test(ctx.key) && ctx.img) {
      box.innerHTML = '<figure data-bleed="1" style="margin:0 -14px;"><img class="cc-banner" src="' + esc(ctx.img) + '" alt="AI 생성 이미지" width="900" height="374" style="display:block;width:100%;height:auto;border-radius:0;"></figure>';
      return { node: box, card: true };
    } else if (HEAD_CUT[ctx.title] && (ctx.head || /^p-(issue|forecast)-/.test(ctx.key))) {   // 원래 페이지 머리(외곽선 카드로 끝남 → 아래 20) — 이슈 · 전망은 h 가 없어도(12-01)
      headLoad(ctx).then(function (h) {
        if (h) { box.innerHTML = h; return; }
        box.innerHTML = bigTitle(ctx);
        var pg = box.parentNode && box.parentNode.parentNode && q('.cc-page', box.parentNode.parentNode); if (pg) pg.classList.remove('cc-after-card');
      });
      return { node: box, card: ctx.title !== 'Newfact 기사' };   // 기사(사진) 아래는 카드 규칙 20 이 아니라 4
    } else if (ctx.head) {   // 아직 머리를 옮기지 않은 화면 = 큰 제목만
      box.innerHTML = bigTitle(ctx);
      return { node: box, card: false };
    }
    if (!p) return null;
    p.then(function (h) { if (h) box.innerHTML = h; else throw 0; }).catch(function () {   // 자료가 없으면 맨 위 없이(여백도 기본으로)
      var pg = box.parentNode && box.parentNode.parentNode && q('.cc-page', box.parentNode.parentNode); if (pg) pg.classList.remove('cc-after-card');
      box.remove();
    });
    return { node: box, card: card };
  }
  function headKind(key) {   // 맨 위 큰 제목을 따로 두는 화면 → 제목 줄 글자
    if (/^p-issue-/.test(key)) return 'Hot Issue';
    if (/^p-forecast-/.test(key) && key !== 'p-forecast-list') return '증시 전망';
    if (/^post-/.test(key) && labels(D).indexOf('Newfact 뉴스') >= 0) return 'Newfact 기사';
    return '';
  }
  function safeImg(u) { return /^https:\/\/(cdn\.jsdelivr\.net\/gh\/red6keep-droid\/alphascope@gh-pages\/images\/|img\.newfact\.app\/)[\w.\/-]+$/.test(u || '') ? u : ''; }
  // 종목 카드(목업 stock_card) — 이름 · 시장 · 그날 종가 · ▲▼ 등락. 그리는 자리엔 표시만 두고 자료가 오면 채운다
  function defStockCard(sym, tag, at) { return /^[A-Z0-9][A-Z0-9.-]{0,11}$/.test(sym || '') ? '<span data-nf-stock="' + esc(sym) + '" data-tag="' + (tag === 'a' || tag === 'div' ? tag : 'span') + '"' + (at > 0 ? ' data-at="' + Math.floor(at) + '"' : '') + '></span>' : ''; }
  // 글을 쓴 때의 가격(12-23 사용자) = 그때 이미 끝난 마지막 거래일 종가 — 한국 = 서울 15:30 · 미국 = 뉴욕 16:00 뒤에 썼으면 그날, 앞이면 전날까지.
  // 일봉 = 간단 종목 파일 px(d0 + dd 날 수) · ETF 일봉 px/days. 일봉 범위 밖(1년 넘은 글)이면 null → 오늘 값 대신 카드를 가격 없이 두지 않고 그대로(드묾)
  function closeAt(px, days, at, kr) {
    var o = {}; new Intl.DateTimeFormat('en-CA', { timeZone: kr ? 'Asia/Seoul' : 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
      .formatToParts(new Date(at)).forEach(function (x) { o[x.type] = x.value; });
    var day = o.year + '-' + o.month + '-' + o.day, after = +(o.hour + o.minute) >= (kr ? 1530 : 1600), i = days.length - 1;
    while (i >= 0 && (after ? days[i] > day : days[i] >= day)) i--;
    if (i < 0) return null;
    return { c: px[i], d: days[i], chg: { '1d': i > 0 && px[i - 1] ? (px[i] / px[i - 1] - 1) * 100 : null } };
  }
  function quickDays(j) {
    if (!j.d0 || !Array.isArray(j.dd)) return [];
    var t0 = Date.parse(j.d0 + 'T00:00:00Z');
    return j.dd.map(function (n) { return new Date(t0 + n * 864e5).toISOString().slice(0, 10); });
  }
  // 시장 이름 = 검색 목록(names.json)의 상장 거래소 ex — 뉴욕증권거래소 계열(NYSE · NYSE Arca · NYSE American)은 `뉴욕`. 모르면 나라만
  var MKT = { NASDAQ: '나스닥', NYSE: '뉴욕', ARCA: '뉴욕', AMEX: '뉴욕', CBOE: 'Cboe', KOSPI: '코스피', KOSDAQ: '코스닥' };
  function mktName(ex, kr) { return MKT[ex] || (kr ? '한국' : '미국'); }
  function cardData(sym, nm, at) {   // 종목 = 간단 종목 파일 · ETF = ETF 페이지 일봉(맨 위 그래프와 같은 길) — 같은 모양 {c, d, chg}. at 이 있으면 그때 종가
    var kr = /^\d{6}$/.test(sym);
    if (nm.x !== 1) return quickOf(sym).then(function (j) { var a = at && Array.isArray(j.px) ? closeAt(j.px, quickDays(j), at, kr) : null; return a ? Object.assign({}, j, a) : j; });
    return etfSeries(sym).then(function (s) {
      var px = s.px || [], n = px.length;
      if (n < 2) throw new Error('short');
      var a = at ? closeAt(px, s.days || [], at, kr) : null;
      return a || { c: px[n - 1], d: (s.days || [])[n - 1] || '', chg: { '1d': (px[n - 1] / px[n - 2] - 1) * 100 } };
    });
  }
  function fillStock(el) {
    el.setAttribute('data-busy', '');
    var sym = el.getAttribute('data-nf-stock'), tag = el.getAttribute('data-tag'), at = +el.getAttribute('data-at') || 0, nm = {};
    names().catch(function () { return { by: {} }; }).then(function (d) {
      nm = d.by[sym.toUpperCase()] || {};
      return cardData(sym, nm, at);
    }).then(function (j) {
      var kr = /^\d{6}$/.test(sym);
      var pct = j.chg && typeof j.chg['1d'] === 'number' ? j.chg['1d'] : null, up = (pct || 0) >= 0;
      var logo = nm.lg ? '<img src="' + LOGO_BASE + esc(nm.lg) + '?v=2" alt="" width="32" height="32" loading="lazy" style="display:inline-block;flex:none;width:32px;height:32px;border-radius:50%;margin-right:8px;background:#fff;object-fit:cover;outline:1px solid #E2E8F0;outline-offset:-1px;">' : '';
      var href = tag === 'a' && nm.u ? ' href="' + esc(String(nm.u).replace(/^https:\/\/www\.newfact\.app/, '')) + '"' : '';
      var h = '<' + tag + ' class="cv-stock"' + href + '><span class="cv-stock-top">' + logo
        + '<span class="cv-stock-name"><b>' + esc(nm.n || j.n || sym) + '</b><span>' + mktName(nm.ex || j.mk, kr) + (j.d ? ' · ' + md(j.d) + ' 종가' : '') + '</span></span>'
        + '<span class="cv-stock-px"><b>' + (kr ? num(j.c, 0) + '원' : '$' + num(j.c, 2)) + '</b>'
        + (pct == null ? '' : '<span style="color:' + (up ? '#B91C1C' : '#1D4ED8') + ';">' + tri(up, 14) + Math.abs(pct).toFixed(2) + '%</span>') + '</span></span></' + tag + '>';
      if (el.parentNode) el.outerHTML = h;
    }).catch(function () { if (el.parentNode) el.parentNode.removeChild(el); });
  }
  function watchStocks() {
    var go = function () { qa('[data-nf-stock]:not([data-busy])').forEach(fillStock); };
    new MutationObserver(function () { clearTimeout(go.t); go.t = setTimeout(go, 0); }).observe(D.body, { childList: true, subtree: true });
    go();
  }
  // 종목 붙이기 찾기 — 테마 검색 미리보기와 같은 맞추기(한글 이름은 어디든, 티커 · 코드 · 영문은 앞에서부터), 빈 칸이면 없음
  function defStockSearch(v) {
    v = norm(v);
    if (!v) return [];
    return names().then(function (d) {
      return d.rows.filter(function (r) { return r.t && r.x !== 2 && (r._n.indexOf(v) >= 0 || r._k.some(function (k, i) { return i > 0 && k.indexOf(v) === 0; })); })   // x 2 = 메뉴 페이지 · 강좌 줄(붙일 종목 아님)
        .sort(function (a, b) { var pa = a._n.indexOf(v) === 0 ? 0 : 1, pb = b._n.indexOf(v) === 0 ? 0 : 1; return pa - pb || (b.c || 0) - (a.c || 0) || (b.f || 0) - (a.f || 0) || a._n.length - b._n.length; })   // = 테마 검색 suggest: 이름 첫머리 → 시가총액(억원, 미국은 원화로) → 종목 분석 → 짧은 이름
        .map(function (r) { return { sym: String(r.t), name: r.n, sub: r.t + ' · ' + mktName(r.ex, r.m === 'kr'), logo: r.lg ? LOGO_BASE + r.lg + '?v=2' : '' }; });
    }, function () { return []; });
  }
  (function () {
    var u = W.NF_BOARD_HOOKS || {};
    if (!u.top) hooks.top = defTop;
    if (!u.stockCard) { hooks.stockCard = defStockCard; if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', watchStocks); else watchStocks(); }
    if (!u.stockSearch) hooks.stockSearch = defStockSearch;
  })();

  // ================================================================ 로그인 · 쓰기
  // ---------------------------------------------------------------- 로그인 다리 — 테마가 window.NFAuth 를 주면 그것, 없으면 같은 방식으로 여기서(같은 SDK · 설정은 테마의 앱 또는 NF_BOARD_FB)
  var fbAuth = (function () {
    var SDK = 'https://www.gstatic.com/firebasejs/10.14.1/';
    var CFG = W.NF_BOARD_FB || null;   // Firebase 웹 설정(공개 값) — 저장소에 적지 않는다: 테마가 window.NF_BOARD_FB 로 주거나 이미 띄운 앱(firebase.apps[0])을 쓴다
    var fb = null, au = null, user = null, readyP = null, subs = [];
    function load(src) { return new Promise(function (ok, no) { var s = D.createElement('script'); s.src = src; s.async = true; s.onload = ok; s.onerror = no; D.head.appendChild(s); }); }
    function ready() {
      if (readyP) return readyP;
      readyP = (W.firebase && W.firebase.auth ? Promise.resolve() : (W.firebase ? Promise.resolve() : load(SDK + 'firebase-app-compat.js')).then(function () { return load(SDK + 'firebase-auth-compat.js'); }))
        .then(function () {
          fb = W.firebase;
          if (!fb.apps.length) { if (!CFG) throw httpErr(0, 'config', '로그인 설정 없음'); fb.initializeApp(CFG); }
          au = fb.auth(); au.languageCode = 'ko';
          return new Promise(function (ok) {
            var first = true;
            au.onAuthStateChanged(function (u) { user = u || null; flag('as-signed', !!user); subs.forEach(function (cb) { cb(user); }); if (first) { first = false; ok(); } });
          });
        });
      readyP.catch(function () { readyP = null; });
      return readyP;
    }
    return {
      ready: ready,
      user: function () { return user; },
      login: function () {
        return ready().then(function () { var p = new fb.auth.GoogleAuthProvider(); p.setCustomParameters({ prompt: 'select_account' }); return au.signInWithPopup(p); })
          .then(function (r) { user = r.user; return user; });
      },
      token: function (force) { return user ? user.getIdToken(!!force) : Promise.reject(httpErr(401, 'login', '로그인이 필요합니다.')); },
      onChange: function (cb) { subs.push(cb); }
    };
  })();
  function auth() { return W.NFAuth || fbAuth; }
  function flag(k, v) { try { if (v === undefined) return localStorage.getItem(k) === '1'; if (v) localStorage.setItem(k, '1'); else localStorage.removeItem(k); } catch (e) {} return false; }
  function httpErr(status, code, msg) { var e = new Error(msg); e.status = status; e.code = code; return e; }

  // ---------------------------------------------------------------- 쓰기 API (api.newfact.app · Bearer ID 토큰 · 401 이면 새 토큰으로 한 번 더)
  var API = String(W.NF_BOARD_API || 'https://api.newfact.app').replace(/\/$/, '');
  function api(method, path, body, again) {
    return auth().token(!!again).then(function (tok) {
      var o = { method: method, credentials: 'omit', headers: { Authorization: 'Bearer ' + tok } };
      if (body) { o.headers['Content-Type'] = 'application/json'; o.body = JSON.stringify(body); }
      return timed(fetch(API + path, o), 15e3);
    }).then(function (r) {
      return r.text().then(function (t) {
        var j = {}; try { j = t ? JSON.parse(t) : {}; } catch (e) {}
        if (r.status === 401 && !again) return api(method, path, body, true);
        if (!r.ok) throw httpErr(r.status, j.error || '', j.message || '잠시 뒤 다시 시도해 주세요.');
        return j;
      });
    });
  }
  // 상태 — ME = /v1/me 결과(별명 · 그림 · 남은 수 · 이 자리에서 내가 누른 표). 로그인 전 = null
  var ME = null, VIEW = null;
  var FEED_ME = '*feed';   // 토론방 = 여러 자리가 섞인 화면 → 자리 없이 최근 표 · 내 글(/v1/me?feed=1)
  function loadMe(key) {
    if (!auth().user()) { ME = null; return Promise.resolve(null); }
    return api('GET', '/v1/me' + (key === FEED_ME ? '?feed=1' : key ? '?key=' + encodeURIComponent(key) : '')).then(function (j) { ME = j; ME.reacts = ME.reacts || {}; ME.left = ME.left || { writes: 30, reacts: 30 }; return ME; }, function () { ME = null; return null; });
  }
  function isMine(it) {   // 서버가 준 그 자리 내 글 id(ME.mine)가 먼저 — 없을 때만 별명으로
    if (!ME || !it || it.hidden || it.deleted) return false;
    if (ME.mine) return ME.mine.indexOf(it.id) >= 0 || (it.owner && ME.owner);
    return !!(it.owner ? ME.owner : (ME.nick && it.nick === ME.nick));
  }
  function meUrl() { return PAGE + (PAGE.indexOf('?') >= 0 ? '&' : '?') + 'me=1'; }
  function fail(e) {
    if (e && e.status === 401) { openWin('login'); return; }
    if (e && e.code === 'nick') { openWin('pask'); return; }
    if (e && e.code === 'agree') { openAgree(); return; }   // 가입 동의 전(12-01 전에 가입한 회원 · 동의 창을 닫은 사람)
    say((e && e.status && e.message) || '잠시 뒤 다시 시도해 주세요.');
  }

  // ---------------------------------------------------------------- 알림창(토스트) — 목업 say(): 성공 = 상승이 · 안내 = 분석이 · 실수 = 하락이
  var TOAST_PX = { up_buy: 68, mid_clap: 68 }, toastEl = null;
  function say(t, k) {
    if (!toastEl) { toastEl = D.createElement('div'); toastEl.className = 'cv-toast'; toastEl.hidden = true; D.body.appendChild(toastEl); }
    var toast = toastEl;
    toast.innerHTML = '';
    var tt = D.createElement('span'); tt.className = 'tt'; tt.textContent = t; toast.appendChild(tt);
    k = k === 'ok' ? 'up_buy' : k === 'info' ? 'mid_clap' : k === 'no' ? 'down_noear' : 'down_noear';   // no = 안 됨 설명 = 찡그린 하락이(11-30 사용자 정정)
    var tc = D.createElement('span'); tc.className = 'tc';
    var im = D.createElement('img'), px = TOAST_PX[k] || 80;
    im.src = IMG + 'stickers/c_' + k + '.webp'; im.alt = ''; im.setAttribute('data-k', k); im.width = px; im.height = px; im.style.width = im.style.height = px + 'px';
    tc.appendChild(im); toast.insertBefore(tc, toast.firstChild);
    toast.className = 'cv-toast ta-c'; toast.hidden = false;
    if (tt.offsetHeight > 26) toast.classList.add('is-multi');
    if (tt.offsetHeight > 70) toast.classList.add('is-multi3');
    void toast.offsetWidth; toast.classList.add('is-in');
    clearTimeout(say.t); clearTimeout(say.u);
    say.t = setTimeout(function () { toast.classList.remove('is-in'); toast.classList.add('is-out'); say.u = setTimeout(function () { toast.hidden = true; }, 200); }, 2500);
  }

  // ---------------------------------------------------------------- 그림 · 아이콘 (쓰기)
  var X_ICON = '<svg viewBox="0 0 16 16" ' + SV + ' stroke-width="2"><path d="M3 3l10 10M13 3 3 13"/></svg>';
  var SMILE = '<svg viewBox="0 0 16 16" ' + SV + ' stroke-width="1.6"><circle cx="8" cy="8" r="6"/><path d="M5.5 9.5c.6 1 1.5 1.5 2.5 1.5s1.9-.5 2.5-1.5M6 6.3v.2M10 6.3v.2"/></svg>';
  var CHART = '<svg viewBox="0 0 16 16" ' + SV + ' stroke-width="1.6"><path d="M2 11.5l4-4 3 3 5-6"/><path d="M10.5 4.5H14v3.5"/></svg>';
  var ROLL = '<svg viewBox="0 0 16 16" ' + SV + ' stroke-width="1.6"><path d="M13 8a5 5 0 1 1-1.5-3.6M13 2.5v3h-3"/></svg>';
  var GEAR = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/></svg>';
  var PR_BACK = '<svg viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 3.5L5.5 8 10 12.5"/></svg>';
  var ICO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
  var PEN = ICO + '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/></svg>';
  var BIN = ICO + '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/></svg>';
  var EXCL = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true" style="flex:none;display:block;" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="8" cy="8" r="6.5"/><path d="M8 4.6v4.4" stroke-linecap="round"/><circle cx="8" cy="11.2" r=".9" fill="currentColor" stroke="none"/></svg>';
  var PH = '다른 회원을 비방 · 조롱하거나 사실과 다른 정보, 분쟁의 소지가 있는 글은 운영 원칙에 따라 등록이 제한되거나 삭제될 수 있으니 유의해 주세요.';
  var BAD = /open\.kakao|t\.me\/|telegram|band\.us|텔레그램|오픈채팅|01[016789][- ]?\d{3,4}[- ]?\d{4}/i;   // = 목업 BAD(먼저 막는 것 — 서버도 막는다)
  var BAD_MSG = '오픈채팅 · 텔레그램 주소와 연락처는 올릴 수 없습니다. 지우고 다시 등록해 주세요.';
  var STK_MAX = 3, REACT_MSG = '좋아요 · 싫어요는 하루 30번까지 누를 수 있습니다. 내일 다시 눌러 주세요.';
  var STICKERS = [
    ['상승이', ['up_hello', 'up_middle', 'up_byebye', 'up_flip', 'up_panic', 'up_throw', 'up_box', 'up_flat', 'up_chicken', 'up_night', 'up_pray', 'up_treadmill', 'up_recheck', 'up_flowers', 'up_laptop', 'up_search', 'up_book', 'up_coffee', 'up_walk', 'up_news', 'up_tablet', 'up_ponder', 'up_surprised', 'up_cry', 'up_sweat', 'up_regret', 'up_relief', 'up_wait', 'up_wonder', 'up_buy']],
    ['하락이', ['down_hello', 'down_middle', 'down_byebye', 'down_hammock', 'down_nap', 'down_extinguish', 'down_airport', 'down_piggy', 'down_noear', 'down_shrug', 'down_spa', 'down_thumb', 'down_frown', 'down_float', 'down_bye', 'down_happy', 'down_calm', 'down_grumpy', 'down_sulky']],
    ['분석이', ['mid_hello', 'mid_middle', 'mid_byebye', 'mid_whistle', 'mid_balance', 'mid_chalk', 'mid_egg', 'mid_measure', 'mid_gavel', 'mid_question', 'mid_clap', 'mid_proof', 'mid_peace', 'mid_hourglass', 'mid_thanks', 'mid_travel', 'mid_workout', 'mid_sleep', 'mid_music', 'mid_eat', 'mid_photo', 'mid_map', 'mid_stretch', 'mid_think', 'mid_caution', 'mid_explain']],
    ['함께', ['pair_gym', 'pair_game', 'pair_trip', 'pair_race', 'pair_study', 'pair_wonder', 'pair_play', 'pair_cheer']]
  ];
  var RQUICK = ['up_hello', 'down_hello', 'mid_hello', 'up_surprised', 'down_happy', 'mid_thanks', 'mid_clap', 'up_cry'];
  var NICK_A = ['느긋한', '꾸준한', '침착한', '용감한', '성실한', '든든한', '신중한', '씩씩한'], NICK_B = ['개미', '장기투자자', '배당수집가', '분할매수러', '차트탐험가', '적립왕', '가계부장', '공부벌레'];
  var AVA_TABS = [['히어로', 'p'], ['동물', 'a'], ['식물', 'g'], ['음식', 'f'], ['직업', 'j']];   // 탭 순서 = 목업(11-29 밤)
  // 자주 쓴 스티커 줄 = 최근 쓴 순(이 기기에 저장) — 없으면 기본 줄
  function recent() { try { var a = JSON.parse(localStorage.getItem('nf-stk-recent') || 'null'); if (Array.isArray(a) && a.length) return a.filter(function (k) { return /^[a-z]+_[a-z]+$/.test(k); }).slice(0, 8); } catch (e) {} return RQUICK.slice(); }
  function pushRecent(k) { var a = recent().filter(function (x) { return x !== k; }); a.unshift(k); try { localStorage.setItem('nf-stk-recent', JSON.stringify(a.slice(0, 8))); } catch (e) {} }
  function quickBtn(attr, k) { return '<button type="button" data-' + attr + '="' + k + '" aria-label="스티커 넣기"><img src="' + IMG + 'stickers/c_' + k + '.webp" alt="" width="40" height="40"></button>'; }
  function stkTabs(attr) { return STICKERS.map(function (s, i) { return '<button class="cv-stk-tab" type="button" role="tab" data-' + attr + '="' + i + '" aria-selected="' + (i === 0) + '">' + s[0] + '</button>'; }).join(''); }
  function stkGrids(gattr, battr) {
    return STICKERS.map(function (s, i) {
      return '<div class="cv-stk-grid" data-' + gattr + '="' + i + '"' + (i ? ' hidden' : '') + '>' + s[1].map(function (k) {
        return '<button class="cv-stk-pick" type="button" data-' + battr + '="' + k + '" aria-label="' + s[0] + ' 스티커 넣기"><img src="' + IMG + 'stickers/c_' + k + '.webp" alt="" width="62" height="62"></button>';
      }).join('') + '</div>';
    }).join('');
  }
  function splitStk(text) {   // 글 → 위 줄 스티커 · 글자 · 아래 줄 스티커(rich 와 같은 규칙)
    text = String(text || '');
    var lead = /^(?:\s*\[:[a-z]+_[a-z]+:\])+/.exec(text), toks = function (s) { var o = [], m, re = /\[:([a-z]+_[a-z]+):\]/g; while ((m = re.exec(s))) o.push(m[1]); return o; };
    var rest = lead ? text.slice(lead[0].length) : text;
    return { top: lead ? toks(lead[0]) : [], body: rest.replace(/\[:[a-z]+_[a-z]+:\]/g, ' ').replace(/[ \t]{2,}/g, ' ').trim(), bot: toks(rest) };
  }
  function blank(t) { return !String(t || '').replace(/[\s\u00a0\u200b-\u200d\u2060\ufeff]/g, ''); }   // 폰 입력기가 남기는 빈 줄 · 보이지 않는 칸도 빈 것으로
  function tokens(row) { return qa('img', row).map(function (x) { return '[:' + x.getAttribute('data-k') + ':]'; }).join(''); }
  function stkEl(k, cls) { var im = D.createElement('img'); if (cls) im.className = cls; im.src = IMG + 'stickers/c_' + k + '.webp'; im.alt = ''; im.setAttribute('data-k', k); if (cls) { im.width = 80; im.height = 80; } im.title = '누르면 위로 · 아래로 · 삭제'; return im; }
  // 스티커 작은 메뉴 — 위로(글 위 줄) · 아래로(글 아래 줄) · 삭제
  var smenu = null;
  function closeMenu() { if (smenu) { smenu.remove(); smenu = null; } qa('.cv-stk-row img.is-sel').forEach(function (x) { x.classList.remove('is-sel'); }); }
  function stkMenu(im, box, top, bot, after) {
    closeMenu(); im.classList.add('is-sel');
    smenu = D.createElement('div'); smenu.className = 'cv-stk-menu';
    smenu.innerHTML = (im.parentNode === top ? '<button type="button" data-m="dn">↓ 아래로</button>' : '<button type="button" data-m="up">↑ 위로</button>') + '<button type="button" class="is-del" data-m="x">삭제</button>';
    var r = im.getBoundingClientRect(), b = box.getBoundingClientRect();
    smenu.style.left = (r.left - b.left) + 'px'; smenu.style.top = (r.bottom - b.top + 6) + 'px';
    box.appendChild(smenu);
    smenu.addEventListener('click', function (e) { var m = e.target.getAttribute('data-m'); if (!m) return; e.stopPropagation(); if (m === 'x') im.remove(); else (m === 'up' ? top : bot).appendChild(im); closeMenu(); if (after) after(); });
  }
  D.addEventListener('click', function (e) { if (smenu && !smenu.contains(e.target)) closeMenu(); });

  // ---------------------------------------------------------------- 창 — 로그인 · 프로필 만들기 · 운영 원칙 · 답글 지우기 (알림창 꼴, 누를 때까지 떠 있음)
  function dlgImg(k) { return '<span class="tc"><img src="' + IMG + 'stickers/c_' + k + '.webp" alt="" data-k="' + k + '" width="80" height="80" style="width:80px;height:80px;"></span>'; }
  function dlg(id, label, k, text, no, yes, yesAttr, extra) {
    return '<div class="cv-tdlg-wrap" data-win="' + id + '" hidden><div class="cv-toast cv-tdlg tdv-mid ' + (extra || '') + 'tbA is-in ta-c" role="dialog" aria-modal="true" aria-label="' + label + '">'
      + dlgImg(k) + '<span class="tt">' + text + '</span><span class="cv-tbtns"><button class="cv-tno" type="button" data-win-close>' + no + '</button>'
      + '<button class="cv-yes cv-tyes" type="button" ' + yesAttr + '>' + yes + '</button></span></div></div>';
  }
  var RULES_URL = W.NF_BOARD_RULES_URL || '/p/board-rules.html';
  var WINS = {
    login: function () { return dlg('login', '로그인', 'up_tablet', '로그인이 필요한<br>서비스입니다.', '아니요', '로그인하기', 'data-login-go'); },
    pask: function () { return dlg('pask', '프로필 만들기', 'up_tablet', '댓글을 쓰려면<br>별명이 필요합니다.', '나중에 하기', '지금 만들기', 'data-go-rules'); },
    rdel: function () { return dlg('rdel', '답글 지우기', 'mid_caution', '작성 중인 답글을<br>지울까요?', '아니요', '지우기', 'data-rdel-go', 'tdv-rdel '); },
    rules: function () {   // 운영 원칙 = 분석이 재판관(mid_gavel) · 그림 속 투명 2 · 2 · 위로 9
      return '<div class="cv-tdlg-wrap" data-win="rules" hidden><div class="cv-toast cv-tdlg tdv-mid tbA cv-trules is-in ta-c" role="dialog" aria-label="운영 원칙">'
        + '<span class="tc" style="width:80px;height:80px;margin:0 15px 0 -2px;"><img src="' + IMG + 'stickers/c_mid_gavel.webp" alt="" data-k="mid_gavel" width="80" height="80" style="width:80px;height:80px;transform:translateY(-9px);"></span>'
        + '<span class="tt">운영 원칙을<br>지켜 주세요.</span>'
        + '<div class="cv-tbody"><ul><li>다른 사람이나 회사를 사칭하거나 비방하는 글</li><li>거짓 정보로 시세를 움직이려는 글</li><li>욕설 · 혐오 표현</li><li>광고 · 리딩방 권유 · 오픈채팅과 연락처</li></ul>'
        + '<p>위 글은 올릴 수 없습니다. 신고가 3번 쌓이면 자동으로 가려지고, 되풀이하면 글쓰기가 정지됩니다.</p>'
        + '<p class="cv-tsub">사안에 따라 법적 책임이 따를 수 있습니다. <a href="' + esc(RULES_URL) + '">자세한 운영 원칙 보기</a></p></div>'
        + '<span class="cv-tbtns"><button class="cv-yes cv-tyes" type="button" data-go-pset>확인</button></span></div></div>';
    }
  };
  var after = { login: null };   // 로그인 · 별명을 마친 뒤 이어서 할 일(글쓰기 · 답글 칸)
  function win(id) {
    var w = q('[data-win="' + id + '"]');
    if (!w && WINS[id]) { D.body.appendChild(html(WINS[id]())); w = q('[data-win="' + id + '"]'); wireWin(w); }
    return w;
  }
  function wireWin(w) {
    w.addEventListener('click', function (e) {
      if ((e.target === w && !w.classList.contains('cv-full')) || e.target.closest('[data-win-close]')) { w.hidden = true; if (/^(write|pset|agree)$/.test(w.getAttribute('data-win'))) w.remove(); }
    });
  }
  function openWin(id) {
    var w = win(id); if (!w) return;
    if (id === 'login') { var a = auth(); if (a.ready) a.ready().catch(function () {}); }   // 폰 브라우저가 팝업을 막지 않게 도구를 미리 불러 둔다
    w.hidden = false;
  }
  function closeWins() { qa('[data-win]').forEach(function (w) { if (w.getAttribute('data-win') !== 'profile') { w.hidden = true; if (/^(write|pset|agree)$/.test(w.getAttribute('data-win'))) w.remove(); } }); }
  D.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeWins(); });
  D.addEventListener('click', function (e) {
    var t = e.target.closest ? e.target : null; if (!t) return;
    if (t.closest('[data-login-go]')) {
      var b = t.closest('[data-login-go]'); b.disabled = true;
      auth().login().then(function () { win('login').hidden = true; return signedIn(); }, function (er) {
        var m = String((er && (er.code || er.message)) || '');
        if (/popup-blocked/.test(m)) say('로그인 창이 열리지 않았어요. 브라우저의 팝업 차단을 잠시 풀고 다시 눌러 주세요.');
        else if (!/popup-closed|cancelled-popup/.test(m)) say('로그인하지 못했어요. 잠시 뒤에 다시 시도해 주세요.');
      }).then(function () { b.disabled = false; });
    } else if (t.closest('[data-go-rules]')) { win('pask').hidden = true; openWin('rules'); }
    else if (t.closest('[data-go-pset]')) { win('rules').hidden = true; openPset(true); }
  });
  // 로그인한 뒤 — 내 정보를 읽고 화면을 회원 모습으로 다시 그린다. 별명이 없으면 프로필 만들기
  // 순서(11-30 밤 사용자) = 구글 로그인 → 약관 동의(처음 한 번) → 프로필 만들기(별명이 없으면) → 하려던 일
  // 로그인 신호는 한 번에 두세 번 겹쳐 온다(로그인 창 결과 · 상태 알림 · 로그인 버튼) — 도는 중이면 같은 것을 돌려줘 동의 창을 다시 그리지 않는다(12-02)
  var signP = null;
  function signedIn() {
    if (signP) return signP;
    var done = function () { signP = null; };
    signP = loadMe(VIEW && VIEW.key).then(function () {
      if (VIEW) VIEW.render();
      var go = after.login; after.login = null;
      if (needAgree()) openAgree(go);
      else nickThen(go);
    });
    signP.then(done, done);
    return signP;
  }
  // 어느 화면에서 로그인하든(메뉴 로그인 포함) 새 회원이면 바로 약관 동의(12-02) — 댓글 화면 밖에서도 듣는다.
  // 페이지를 열 때 되살아난 로그인(as-signed 표시가 있던 기기의 첫 신호)은 건너뛴다 — 로그인해 둔 회원이 페이지마다 /v1/me 를 부르지 않게. 댓글 화면은 boot 가 읽는다
  (function () {
    var a = auth(); if (!a.onChange) return;
    var fresh = !flag('as-signed');
    a.onChange(function (u) {
      if (!u) { fresh = true; if (ME) { ME = null; if (VIEW) VIEW.render(); } return; }
      if (!fresh) { fresh = true; return; }
      if (!ME) signedIn();
    });
  })();
  function nickThen(go) {
    if (ME && !ME.nick && !ME.owner) { after.nick = go; openWin('pask'); }
    else if (go) go();
  }
  // 회원만 하는 일 — 로그인 전 = 로그인 창, 동의 전 = 약관 동의, 별명 전 = 프로필 만들기
  function needMember(go, nick) {
    if (!ME) { after.login = go; openWin('login'); return false; }
    if (needAgree()) { openAgree(function () { if (needMember(go, nick)) go(); }); return false; }
    if (nick && !ME.nick && !ME.owner) { after.nick = go; openWin('pask'); return false; }
    return true;
  }

  // ---------------------------------------------------------------- 글쓰기 · 글 수정 (화면 전체)
  function openWrite(ctx, edit) {
    closeWins();
    var left = ME && ME.left ? ME.left.writes : 30;
    var hasSym = !!hooks.stockSearch;
    var where = edit ? (ctx.title ? ctx.title + '에 쓴 댓글' : '') : (ctx.title ? ctx.title + '에 쓰는 댓글' : '');
    D.body.appendChild(html('<div class="cv-full" data-win="write"><div class="cv-bar cv-bar-b"><button class="cv-bar-x cv-bar-back" type="button" aria-label="뒤로" data-win-close>' + PR_BACK + '</button>'
      + '<div class="cv-bar-t">' + (edit ? '글 수정' : '글쓰기') + '</div><button class="cv-bar-ok" type="button" data-wsend>' + (edit ? '수정하기' : '등록하기') + '</button></div><div class="cv-full-body">'
      + (ctx.pick && !edit ? '<button class="bd-wroom" type="button" data-wroom aria-haspopup="dialog" aria-label="쓸 곳 바꾸기"><span class="bd-ico" data-wroom-ico></span><span class="bd-wroom-t" data-wroom-t></span>' + WROOM_CHEV + '</button><p class="cv-where" data-wroom-link hidden></p>'
        : where ? '<p class="cv-where">' + esc(where) + '</p>' : '')
      + '<input class="cv-in cv-title-in" data-wtitle maxlength="40" placeholder="제목을 입력해 주세요" aria-label="제목"><p class="cv-err cv-terr" data-wterr hidden></p>'
      + '<div class="cv-edbox"><div class="cv-stk-row" data-stk-top></div><div class="cv-ed" data-wta contenteditable="true" role="textbox" aria-multiline="true" aria-label="내용" data-ph="' + PH + '"></div><div class="cv-stk-row" data-stk-bot></div>'
      + '<div class="cv-rbar cv-wbar"><div class="cv-rquick" data-wquick>' + recent().map(function (k) { return quickBtn('wq', k); }).join('') + '</div>'
      + '<div class="cv-rtabs" data-wtabs hidden role="tablist">' + stkTabs('stab') + '</div>'
      + '<button class="cv-wmore" type="button" data-wmore aria-expanded="false">' + SMILE + '<span>더보기</span></button></div>'
      + '<div class="cv-rpick" data-wpick hidden>' + stkGrids('sgrid', 'stk') + '</div></div>'
      + '<div class="cv-attach" data-att="sym" hidden><div data-att-body></div><button class="cv-attach-x" type="button" aria-label="종목 삭제" data-att-x>' + X_ICON + '</button></div>'
      + '<div class="cv-tools cv-wtools">' + (hasSym ? '<button class="cv-tool" type="button" data-tool="sym">' + CHART + '종목 붙이기</button>' : '<span></span>')
      + '<span class="cv-wmeta">' + (edit ? '' : '오늘 남은 댓글 ' + left + '개<i aria-hidden="true"></i>') + '<span data-wcount>0 / 2000</span></span></div>'
      + '<p class="cv-err" data-werr hidden>' + BAD_MSG + '</p>'
      + (hasSym ? '<div class="cv-panel" data-panel="sym" hidden><input class="cv-in" data-symq placeholder="종목 이름 · 코드" aria-label="종목 찾기" style="margin:0 0 4px;"><div data-symlist></div><p class="cv-hint" data-symnone hidden>찾는 종목이 없습니다.</p></div>' : '')
      + '</div></div>'));
    var w = q('[data-win="write"]'); wireWin(w);
    if (ctx.pick && !edit) {   // 쓸 곳 칸(토론방 글쓰기) = 방 아이콘 + 방 이름, 다른 곳이면 아래 한 줄에 그 글 이름
      var wr = q('[data-wroom]', w), paint = function () {
        var r = ctx.room || 'board', nm = r === 'board' ? '토론방' : (ROOM_LIST.filter(function (x) { return x[0] === r; })[0] || [0, ''])[1];
        q('[data-wroom-ico]', w).innerHTML = ROOM_ICO[r] || ''; q('[data-wroom-t]', w).textContent = nm;
        var l = q('[data-wroom-link]', w); l.hidden = r === 'board'; l.textContent = r === 'board' ? '' : ctx.title + '에 쓰는 댓글';
      };
      paint(); wr.addEventListener('click', function () { pickPlace(ctx, paint); });
    }
    var wt = q('[data-wtitle]', w), wa = q('[data-wta]', w), ws = q('[data-wsend]', w), we = q('[data-werr]', w), wte = q('[data-wterr]', w);
    var stop = q('[data-stk-top]', w), sbot = q('[data-stk-bot]', w), box = q('.cv-edbox', w), wm = q('[data-wmore]', w), wrange = null, sym = edit ? edit.sym || null : null;
    function keep() { var s = W.getSelection(); if (s.rangeCount && wa.contains(s.getRangeAt(0).startContainer)) wrange = s.getRangeAt(0).cloneRange(); }
    ['keyup', 'mouseup', 'input', 'focus'].forEach(function (e) { wa.addEventListener(e, keep); });
    D.addEventListener('selectionchange', keep);
    function wtext() {
      var o = '';
      wa.childNodes.forEach(function f(n) { if (n.nodeType === 3) o += n.nodeValue; else if (n.tagName === 'BR') o += '\n'; else { if (n.tagName === 'DIV' && o) o += '\n'; n.childNodes.forEach(f); } });
      return tokens(stop) + o + tokens(sbot);
    }
    function chk() {
      q('[data-wcount]', w).textContent = wtext().length + ' / 2000'; we.hidden = true;
      if (wt.value.length >= 40) { wte.textContent = '제목은 40자까지 쓸 수 있습니다.'; wte.hidden = false; } else wte.hidden = true;
    }
    function noGuide() { if (w.classList.contains('is-typed')) return; w.classList.add('is-typed'); wt.setAttribute('placeholder', ''); }
    function wOpen(v) { q('[data-wpick]', w).hidden = !v; q('[data-wquick]', w).hidden = v; q('[data-wtabs]', w).hidden = !v; wm.setAttribute('aria-expanded', String(v)); q('span', wm).textContent = v ? '닫기' : '더보기'; }
    function putStk(k) {
      wOpen(false); noGuide();
      if (qa('img', stop).length + qa('img', sbot).length >= STK_MAX) { say('스티커는 ' + STK_MAX + '개까지 넣을 수 있습니다.', 'info'); return; }
      pushRecent(k);
      var qk = q('[data-wquick]', w), old = q('[data-wq="' + k + '"]', qk); if (old) qk.removeChild(old);   // 자주 쓴 줄 맨 앞으로
      qk.insertBefore(html(quickBtn('wq', k)), qk.firstChild); while (qa('[data-wq]', qk).length > 8) qk.removeChild(qk.lastChild);
      var im = stkEl(k, 'cv-stk-in');
      (blank(wa.textContent) ? stop : sbot).appendChild(im);   // 빈 칸 = 위 줄 · 글을 쓰는 중 = 글 끝 아래 줄(커서와 상관없이, 11-30 사용자). 왼쪽 정렬 · 눌러서 위 · 아래로 옮김
      im.addEventListener('click', function (e) { e.stopPropagation(); stkMenu(im, box, stop, sbot, chk); });
      chk();
    }
    function attach(s) {
      sym = s; var a = q('[data-att="sym"]', w);
      q('[data-att-body]', a).innerHTML = s ? (hooks.stockCard(s, 'div') || '') : '';
      a.hidden = !s;
      var p = q('[data-panel]', w); if (p) p.hidden = true;
      var tb = q('[data-tool]', w); if (tb) tb.classList.remove('is-on');
    }
    wm.addEventListener('click', function () { wOpen(wm.getAttribute('aria-expanded') !== 'true'); });
    w.addEventListener('click', function (e) {
      var b;
      if ((b = e.target.closest('[data-wq],[data-stk]'))) { putStk(b.getAttribute('data-wq') || b.getAttribute('data-stk')); }
      else if ((b = e.target.closest('[data-stab]'))) { var i = b.getAttribute('data-stab'); qa('[data-stab]', w).forEach(function (x) { x.setAttribute('aria-selected', String(x === b)); }); qa('[data-sgrid]', w).forEach(function (g) { g.hidden = g.getAttribute('data-sgrid') !== i; }); }
      else if ((b = e.target.closest('[data-tool]'))) { var p = q('[data-panel]', w); p.hidden = !p.hidden; b.classList.toggle('is-on', !p.hidden); if (!p.hidden) findSym(''); }
      else if ((b = e.target.closest('[data-sym]'))) { attach(b.getAttribute('data-sym')); }
      else if (e.target.closest('[data-att-x]')) { attach(null); }
    });
    qa('[data-stk]', w).forEach(function (b) { b.addEventListener('mousedown', function (e) { e.preventDefault(); }); });
    function findSym(v) {
      Promise.resolve(hooks.stockSearch(v)).then(function (rows) {
        rows = rows || [];
        q('[data-symlist]', w).innerHTML = rows.map(function (r) {
          return '<button class="cv-sym-row" type="button" data-sym="' + esc(r.sym) + '">' + (r.logo ? '<img src="' + esc(r.logo) + '" alt="" width="24" height="24" loading="lazy" style="display:inline-block;flex:none;width:24px;height:24px;border-radius:50%;margin-right:8px;background:#fff;object-fit:cover;outline:1px solid #E2E8F0;outline-offset:-1px;">' : '')
            + esc(r.name) + '<small>' + esc(r.sub || '') + '</small></button>';
        }).join('');
        q('[data-symnone]', w).hidden = rows.length > 0 || !v;
      });
    }
    var sq = q('[data-symq]', w); if (sq) sq.addEventListener('input', function () { findSym(sq.value.trim()); });
    wt.addEventListener('focus', noGuide); wa.addEventListener('focus', noGuide); wa.addEventListener('pointerdown', noGuide);
    wt.addEventListener('input', function () { noGuide(); chk(); }); wa.addEventListener('input', function () { noGuide(); chk(); });
    wa.addEventListener('paste', function (e) { e.preventDefault(); D.execCommand('insertText', false, (e.clipboardData || W.clipboardData).getData('text')); });
    if (edit) {   // 글 수정 = 지금 제목 · 글 · 스티커 · 종목을 채운 채로
      noGuide(); wt.value = edit.title || '';
      var sp = splitStk(edit.text); wa.textContent = sp.body;
      sp.top.forEach(function (k) { var im = stkEl(k, 'cv-stk-in'); im.addEventListener('click', function (e) { e.stopPropagation(); stkMenu(im, box, stop, sbot, chk); }); stop.appendChild(im); });
      sp.bot.forEach(function (k) { var im = stkEl(k, 'cv-stk-in'); im.addEventListener('click', function (e) { e.stopPropagation(); stkMenu(im, box, stop, sbot, chk); }); sbot.appendChild(im); });
      if (sym) attach(sym);
      chk();
    }
    var busy = false;
    ws.addEventListener('click', function () {
      if (busy) return;
      if (!wt.value.trim()) { say('제목을 입력해 주세요.'); wt.focus(); return; }
      if (!wtext().trim()) { say('내용을 입력해 주세요.'); wa.focus(); return; }
      if (BAD.test(wt.value + ' ' + wa.textContent)) { we.textContent = BAD_MSG; we.hidden = false; return; }
      busy = true; ws.disabled = true;
      var body = { title: wt.value.trim(), text: wtext().trim() };
      var p = sending(edit ? api('PUT', '/v1/item', { item: edit.id, title: body.title, text: body.text, sym: sym })
        : api('POST', '/v1/post', Object.assign({ key: ctx.key }, body, sym ? { sym: sym } : {}, ctx.where ? { where: ctx.where } : {})));
      p.then(function (j) {
        w.remove();
        if (edit) { var it = Object.assign({}, edit, j.item || {}, { edited: (j.item && j.item.edited) || Date.now() }); setSkew(j.item && j.item.edited); jadd({ k: 'edit', id: it.id, f: { title: it.title, text: it.text, sym: it.sym, edited: it.edited } }); if (VIEW && VIEW.changed) VIEW.changed(it); say('수정했습니다.', 'ok'); }
        else { if (ME && ME.left) ME.left.writes = Math.max(0, ME.left.writes - 1); if (ME && ME.mine && j.item) ME.mine.unshift(j.item.id); if (j.item) { setSkew(j.item.created); jadd({ k: 'post', key: ctx.key, item: j.item }); } if (VIEW && VIEW.added) VIEW.added(j.item); say('등록했습니다.', 'ok'); }
      }, function (e) { busy = false; ws.disabled = false; if (e.code === 'link') { we.textContent = e.message; we.hidden = false; } else fail(e); });
    });
  }

  // ---------------------------------------------------------------- 프로필 설정 (처음 = 추천 별명 · 나중 = 지금 값)
  function openPset(first) {
    closeWins();
    var cur = (ME && ME.ava && AVA_RE.test(ME.ava)) ? ME.ava : 'a01';
    var grids = AVA_TABS.map(function (t) {
      var on = t[1] === cur.charAt(0);
      return '<div class="cv-ava-grid" data-agrid="' + t[1] + '"' + (on ? '' : ' hidden') + '>' + [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12].map(function (i) {
        var id = t[1] + pad(i);
        return '<button class="cv-ava-pick' + (id === cur ? ' is-on' : '') + '" type="button" data-ava="' + id + '" aria-label="' + t[0] + ' 그림 ' + i + '"><img src="' + IMG + 'avatars/' + id + '.webp" alt="" width="48" height="48"></button>';
      }).join('') + '</div>';
    }).join('');
    D.body.appendChild(html('<div class="cv-full" data-win="pset"><div class="cv-bar cv-bar-b"><button class="cv-bar-x cv-bar-back" type="button" aria-label="뒤로" data-win-close>' + PR_BACK + '</button>'
      + '<div class="cv-bar-t">프로필 설정</div><button class="cv-bar-ok" type="button" data-pdone>완료</button></div><div class="cv-full-body">'
      + '<div class="cv-big-av"><img data-pav src="' + IMG + 'avatars/' + cur + '.webp" alt="" width="72" height="72"></div>'
      + '<div class="cv-lab">별명<button class="cv-reroll" type="button" data-reroll>' + ROLL + '추천</button><small data-pcount>0 / 12</small></div>'
      + '<input class="cv-in" data-pnick maxlength="12" placeholder="별명 2~12자" aria-label="별명">'
      + '<p class="cv-hint cv-hint-i" data-phint><span class="ic">' + EXCL + '</span><span class="tx">추천 별명입니다. 바꿔 쓰셔도 됩니다.</span></p>'
      + '<div class="cv-lab">소개<small data-icount>0 / 100</small></div>'
      + '<textarea class="cv-in" data-pintro maxlength="100" placeholder="소개를 적어 주세요. 비워 두셔도 됩니다." aria-label="소개" style="min-height:104px;"></textarea>'
      + '<div class="cv-lab">프로필 그림</div><div class="cv-stk-tabs cv-ava-tabs" role="tablist">' + AVA_TABS.map(function (t) { return '<button class="cv-stk-tab" type="button" role="tab" data-atab="' + t[1] + '" aria-selected="' + (t[1] === cur.charAt(0)) + '">' + t[0] + '</button>'; }).join('') + '</div>' + grids
      + '<div class="cv-hint-end"><p class="cv-hint cv-hint-i"><span class="ic">' + EXCL + '</span><span class="tx">댓글에는 구글 이름과 사진 대신 별명과 고른 그림이 보입니다. 별명은 30일에 한 번 바꿀 수 있습니다.</span></p></div>'
      + (ME && ME.nick && !first ? '<button class="cv-lv-link" type="button" data-go-leave>회원 탈퇴</button>' : '')   // 회원 탈퇴(11-30 밤 확정 목업 mock_comments_leave) — 처음 별명을 정하는 사람에겐 없음
      + '</div></div>'));
    var w = q('[data-win="pset"]'); wireWin(w);
    var gl = q('[data-go-leave]', w); if (gl) gl.addEventListener('click', openLeave);
    var pn = q('[data-pnick]', w), pd = q('[data-pdone]', w), ph = q('[data-phint]', w), pi = q('[data-pintro]', w), ava = cur;
    var lockAt = ME && ME.nick && ME.nick_change_at > Date.now() ? ME.nick_change_at : 0;   // 별명 30일 — 다음에 바꿀 수 있는 때(서버 me.nick_change_at)
    var lockDay = function () { var t = kst(lockAt); return t.m + '.' + pad(t.d); };   // -1 = 잠긴 것은 알지만 날짜 모름
    function phSet(t, bad) { ph.hidden = false; ph.className = 'cv-hint cv-hint-i' + (bad ? ' is-bad' : ''); q('.tx', ph).textContent = t; }
    function pchk() { q('[data-pcount]', w).textContent = pn.value.trim().length + ' / 12'; pd.disabled = pn.value.trim().length < 2; }
    function roll() { pn.value = NICK_A[Math.floor(Math.random() * NICK_A.length)] + NICK_B[Math.floor(Math.random() * NICK_B.length)]; phSet('추천 별명입니다. 바꿔 쓰셔도 됩니다.'); pchk(); }
    pn.addEventListener('input', function () { phSet('2~12자로 적어 주세요.'); pchk(); });
    pi.addEventListener('input', function () { q('[data-icount]', w).textContent = pi.value.length + ' / 100'; });
    q('[data-reroll]', w).addEventListener('click', roll);
    w.addEventListener('click', function (e) {
      var b;
      if ((b = e.target.closest('[data-atab]'))) { var p = b.getAttribute('data-atab'); qa('[data-atab]', w).forEach(function (x) { x.setAttribute('aria-selected', String(x === b)); }); qa('[data-agrid]', w).forEach(function (g) { g.hidden = g.getAttribute('data-agrid') !== p; }); }
      else if ((b = e.target.closest('[data-ava]'))) { ava = b.getAttribute('data-ava'); qa('[data-ava]', w).forEach(function (x) { x.classList.toggle('is-on', x === b); }); q('[data-pav]', w).src = IMG + 'avatars/' + ava + '.webp'; }
    });
    if (ME && ME.nick && !first) { pn.value = ME.nick; ph.hidden = true; pi.value = ME.intro || ''; pchk(); pi.dispatchEvent(new Event('input')); }
    else roll();
    var i0 = pi.value, a0 = ava;   // 연 때 값 — 별명 30일 안 두 번째 완료에서 무엇을 바꿨는지 가름
    function locked() {   // 별명 칸을 지금 별명으로 되돌리고 안내(서버를 부르지 않음)
      pn.value = ME.nick; pchk();
      phSet('별명은 30일에 한 번 바꿀 수 있습니다.' + (lockAt > 0 ? ' ' + lockDay() + '부터 바꿀 수 있어요.' : ''), true);
    }
    function done(j) {
      var keep = ME ? { reacts: ME.reacts, mine: ME.mine } : {}; ME = Object.assign(j, keep); ME.reacts = ME.reacts || {};
      w.remove();
      W.dispatchEvent(new Event('nf-me'));   // 별명 · 그림이 바뀜 — MY 페이지가 듣고 제목 줄 · 설정을 다시 그린다
      if (VIEW) VIEW.render();
      var go = after.nick; after.nick = null; if (go) go();
    }
    pd.addEventListener('click', function () {
      var v = pn.value.trim(); if (v.length < 2) return;
      if (lockAt && v !== ME.nick) { locked(); return; }
      var changed = pi.value !== i0 || ava !== a0;
      if (lockAt) {   // 별명 30일 안 · 별명은 그대로 → 설명 알림창 뒤 이전 화면(목업 pset-locked)
        if (!changed) { w.remove(); say(lockAt > 0 ? '별명은 ' + lockDay() + '부터 바꿀 수 있어 그대로 두었습니다.' : '별명은 30일에 한 번 바꿀 수 있어 그대로 두었습니다.', 'no'); return; }
        pd.disabled = true;
        sending(api('PUT', '/v1/profile', { intro: pi.value.trim(), ava: ava })).then(function (j) { done(j); say('별명은 그대로 두고 소개 · 그림만 바꿨습니다.', 'no'); },
          function (e) { pd.disabled = false; if (e.status && e.status < 500 && e.status !== 401) phSet(e.message, true); else fail(e); });
        return;
      }
      pd.disabled = true;
      var body = { intro: pi.value.trim(), ava: ava }; if (!ME || v !== ME.nick) body.nick = v;
      sending(api('PUT', '/v1/profile', body)).then(done, function (e) {
        pd.disabled = false;
        if (e.code === 'nick-wait' && ME && ME.nick) { lockAt = ME.nick_change_at > Date.now() ? ME.nick_change_at : -1; locked(); if (lockAt < 0) phSet(e.message, true); return; }   // 서버가 30일을 알려 줌 — 같은 처리(날짜를 모르면 서버 문장)
        if (e.status && e.status < 500 && e.status !== 401 && e.code !== 'agree') phSet(e.message, true); else fail(e);
      });
    });
  }

  // ---------------------------------------------------------------- 가입 동의 (12-01) — 구글 로그인 뒤 처음 한 번, 동의 셋만(별명은 다음 `프로필 만들기`)
  // 꼴 = 전망 시나리오 목업 가입 동의(my-forecast mock_myfc_join) · 회원 탈퇴 화면과 같은 부품. 서버 POST /v1/agree 가 동의한 때 · 약관 판을 남긴다.
  // 동의 안 한 회원은 서버가 별명 · 글 · 좋아요 · 신고를 403 agree 로 막는다 → fail() 이 이 창을 띄운다.
  var TERMS_URL = W.NF_TERMS_URL || '/p/terms.html', PRIVACY_URL = W.NF_PRIVACY_URL || '/p/privacy.html';
  var AGREE = [['이용약관에 동의합니다', TERMS_URL, '이용약관'], ['개인정보 수집 · 이용에 동의합니다', PRIVACY_URL, '개인정보 처리방침'], ['만 14세 이상입니다', '']];
  // 약관 보기 = 새 탭이 아니라 동의 창 위에 같은 꼴 창(12-02) — 뒤로(화면 · 브라우저 둘 다) = 동의 창으로, 맨 아래 `동의하기` = 그 칸을 체크하고 동의 창으로
  var agDocTxt = {};
  function openAgreeDoc(i, onAgree) {
    var a = AGREE[i];
    var d = html('<div class="cv-full" data-agdoc><div class="cv-bar cv-bar-b"><button class="cv-bar-x cv-bar-back" type="button" aria-label="뒤로" data-agdoc-x>' + PR_BACK + '</button>'
      + '<div class="cv-bar-t">' + esc(a[2]) + '</div></div><div class="cv-full-body"><div class="post-body cv-agdoc-body" data-agdoc-body><p class="cv-hint">불러오는 중…</p></div>'
      + '<button class="cv-lv-out cv-agdoc-ok" type="button" data-agdoc-ok>동의하기</button></div></div>');
    D.body.appendChild(d); d = D.body.lastElementChild;   // html() = 조각 → 붙인 뒤 실제 창을 잡음
    var body = q('[data-agdoc-body]', d), done = false;
    function close() { if (done) return; done = true; W.removeEventListener('popstate', onPop); d.remove(); }
    function onPop() { close(); }
    try { history.pushState({ cvAgDoc: 1 }, ''); W.addEventListener('popstate', onPop); } catch (e) {}
    function leave() { if (done) return; if (history.state && history.state.cvAgDoc) history.back(); else close(); }   // 넣어 둔 기록 한 칸을 되돌림 → popstate 가 창을 닫음
    q('[data-agdoc-x]', d).addEventListener('click', leave);
    q('[data-agdoc-ok]', d).addEventListener('click', function () { onAgree(); leave(); });
    (agDocTxt[a[1]] ? Promise.resolve(agDocTxt[a[1]]) : fetch(a[1], { credentials: 'same-origin' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }).then(function (t) {
      var pb = new DOMParser().parseFromString(t, 'text/html').querySelector('.post-body');
      if (!pb || !pb.innerHTML.trim()) throw new Error('empty');
      return (agDocTxt[a[1]] = pb.innerHTML);
    })).then(function (h) { body.innerHTML = h; }, function () {
      body.innerHTML = '<p class="cv-hint">내용을 불러오지 못했어요. <a href="' + esc(a[1]) + '">' + esc(a[2]) + ' 페이지에서 보기</a></p>';
    });
  }
  function needAgree() { return !!(ME && !ME.agreed && !ME.owner); }
  function openAgree(go) {
    after.agree = go === undefined ? null : go;
    closeWins();
    D.body.appendChild(html('<div class="cv-full" data-win="agree"><div class="cv-bar cv-bar-b"><button class="cv-bar-x cv-bar-back" type="button" aria-label="뒤로" data-win-close>' + PR_BACK + '</button>'
      + '<div class="cv-bar-t">약관 동의</div></div><div class="cv-full-body">'
      + '<p class="cv-lv-lab">Newfact를 쓰려면 아래 내용에 동의해 주세요.</p>'
      + '<label class="cv-lv-ok cv-ag-all"><input type="checkbox" data-agall><span>모두 동의합니다</span></label>'
      + '<ul class="cv-ag-list">' + AGREE.map(function (a, i) {
        return '<li><label><input type="checkbox" data-agone><span>' + esc(a[0]) + '</span><span class="cv-ag-need">(필수)</span></label>'
          + (a[1] ? '<a href="' + esc(a[1]) + '" data-agview="' + i + '">보기</a>' : '') + '</li>';
      }).join('') + '</ul>'
      + '<button class="cv-lv-out" type="button" data-aggo disabled>동의하고 계속</button>'
      + '</div></div>'));
    var w = q('[data-win="agree"]'); wireWin(w);
    var all = q('[data-agall]', w), ones = qa('[data-agone]', w), go2 = q('[data-aggo]', w);
    function sync() { var ok = ones.every(function (c) { return c.checked; }); all.checked = ok; go2.disabled = !ok; }
    all.addEventListener('change', function () { ones.forEach(function (c) { c.checked = all.checked; }); sync(); });
    ones.forEach(function (c) { c.addEventListener('change', sync); });
    qa('[data-agview]', w).forEach(function (v) {
      v.addEventListener('click', function (e) {
        e.preventDefault();
        var i = +v.getAttribute('data-agview');
        openAgreeDoc(i, function () { ones[i].checked = true; sync(); });
      });
    });
    go2.addEventListener('click', function () {
      go2.disabled = true;
      sending(api('POST', '/v1/agree', { terms: true, privacy: true, age14: true })).then(function () { return loadMe(VIEW && VIEW.key); }).then(function () {
        w.remove();
        var next = after.agree; after.agree = null;
        nickThen(next);
      }, function (e) { sync(); fail(e); });
    });
  }

  // ---------------------------------------------------------------- 회원 탈퇴 (11-30 밤 사용자: 탈퇴하면 전부 지움 · 보관 없음)
  // 서버 DELETE /v1/me = 글 · 답글 · 별명 · 표 · 신고 · 제재까지 지움. 고칠 파일이 남으면(pending) 0 이 될 때까지 다시 부른다. 끝나면 로그아웃.
  var LEAVE_GONE = ['내가 쓴 댓글과 답글', '별명 · 소개 · 프로필 그림', '좋아요 · 싫어요 · 신고 기록', '모의투자 순위 · 서버의 주문 기록'];
  function openLeave() {
    D.body.appendChild(html('<div class="cv-full" data-win="leave"><div class="cv-bar cv-bar-b"><button class="cv-bar-x cv-bar-back" type="button" aria-label="뒤로" data-win-close>' + PR_BACK + '</button>'
      + '<div class="cv-bar-t">회원 탈퇴</div></div><div class="cv-full-body">'
      + '<p class="cv-lv-lab">탈퇴하면 아래 정보가 모두 삭제됩니다.</p>'
      + '<ul class="cv-lv-list">' + LEAVE_GONE.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>'
      + '<p class="cv-hint cv-hint-i"><span class="ic">' + EXCL + '</span><span class="tx">삭제된 정보는 복구할 수 없습니다. 답글이 달린 글은 다른 사람의 답글을 지키기 위해 ‘삭제된 글입니다’로 자리만 남습니다.</span></p>'
      + '<label class="cv-lv-ok"><input type="checkbox" data-lvok><span>모두 삭제되는 것을 확인했습니다</span></label>'
      + '<button class="cv-lv-out" type="button" data-lvgo disabled>탈퇴하기</button>'
      + '</div></div>'));
    var w = q('[data-win="leave"]'); wireWin(w);
    var ok = q('[data-lvok]', w), go = q('[data-lvgo]', w);
    ok.addEventListener('change', function () { go.disabled = !ok.checked; });
    go.addEventListener('click', function () {
      go.disabled = true;
      function once(n) { return api('DELETE', '/v1/me').then(function (j) { return (j && j.pending > 0 && n < 20) ? once(n + 1) : j; }); }
      sending(once(0)).then(function () {
        ME = null;
        try { sessionStorage.removeItem(JK); } catch (e) {}
        if (W.NFBox) W.NFBox.free();   // 기기에 적은 기록은 탈퇴한 계정에서 떼어 그대로 둔다(테마 Box)
        var fb = W.firebase; try { if (fb && fb.auth) fb.auth().signOut(); } catch (e) {}
        closeWins(); qa('[data-win="pset"],[data-win="leave"]').forEach(function (x) { x.remove(); });
        say('탈퇴했습니다. 그동안 함께해 주셔서 고맙습니다.', 'info');
        setTimeout(function () { location.replace('/'); }, 1800);   // 내 프로필은 회원만 — 알림을 보여 준 뒤 홈으로
      }, function (e) { go.disabled = !ok.checked; fail(e); });
    });
  }

  // 내가 쓴 글 · 댓글 목록 — 내 프로필(renderProfile)과 MY 페이지(my-stocks/my_page.js, NFBoard.mine)가 같이 쓴다.
  // seg = MY 의 하위 탭 꼴(.seg-row.sl-joined), 없으면 프로필 화면 탭 꼴
  function mineList(root, seg) {
    function stat(it, reply) {
      return '<div class="cv-mine-foot"><span class="cv-react">' + UP_ICON + '<span>' + (it.up || 0) + '</span></span><span class="cv-react">' + DOWN_ICON + '<span>' + (it.down || 0) + '</span></span>'
        + (reply ? '' : '<span class="cv-reply">' + BUBBLE + '<span>' + (it.replies || 0) + '</span></span>') + '</div>';
    }
    // 탭 `내가 쓴 글` · `댓글` — 줄 꼴은 목업 profile_page(댓글 줄 = 어느 글 · 날짜 → 원래 글 제목(회색, 지워졌으면 `삭제된 글`) → 내 댓글 두 줄 → 좋아요 · 싫어요)
    var TABS = {
      post: { q: '', empty: ['아직 쓴 글이 없습니다', '궁금한 것을 가볍게 남겨 보세요'], row: function (it) {
        var w = it.where_label || dayTitle(it.key) || '';
        return '<a class="cv-mine" href="' + esc(pageUrl({ k: it.key, c: it.id, t: w })) + '"><span class="cv-mine-top"><small class="cv-mine-where">' + esc(w) + '</small><small class="cv-mine-when">' + when(it.created) + '</small></span>'
          + '<b>' + esc(it.title || '') + '</b>' + (it.text ? '<span class="cv-mine-text">' + esc(plain(it.text)) + '</span>' : '') + stat(it) + '</a>';
      } },
      reply: { q: 'kind=reply', empty: ['아직 쓴 댓글이 없습니다', '다른 회원의 글에 댓글을 쓰면 여기에 모입니다'], row: function (it) {
        var w = it.where_label || dayTitle(it.key) || '';
        return '<a class="cv-mine cv-mine-r" href="' + esc(pageUrl({ k: it.key, c: it.parent, t: w })) + '"><span class="cv-mine-top"><small class="cv-mine-where">' + esc(w) + '</small><small class="cv-mine-when">' + when(it.created) + '</small></span>'
          + '<span class="cv-mine-ptitle">' + (it.post_title ? esc(it.post_title) : '삭제된 글') + '</span><span class="cv-mine-text">' + esc(plain(it.text)) + '</span>' + stat(it, true) + '</a>';
      } }
    };
    root.innerHTML = (seg ? '<div class="seg-row sl-joined" role="tablist" style="margin:16px 0 12px;"><button class="seg" type="button" role="tab" data-ptab="post" aria-selected="true">내가 쓴 글</button><button class="seg" type="button" role="tab" data-ptab="reply" aria-selected="false">댓글</button></div>'
      : '<div class="cv-stk-tabs cv-prof-tabs" role="tablist"><button class="cv-stk-tab" type="button" role="tab" data-ptab="post" aria-selected="true">내가 쓴 글</button><button class="cv-stk-tab" type="button" role="tab" data-ptab="reply" aria-selected="false">댓글</button></div>')
      + '<div data-ppanel="post"></div><div data-ppanel="reply" hidden></div><div data-more></div>';
    var st = { post: { before: 0, done: false, busy: false, n: 0 }, reply: { before: 0, done: false, busy: false, n: 0 } }, cur = 'post';
    function page(k) {
      var s0 = st[k], panel = q('[data-ppanel="' + k + '"]', root), t = TABS[k];
      if (s0.done || s0.busy) return; s0.busy = true;
      var spin = !s0.n ? setTimeout(function () { panel.innerHTML = LOADING; }, 300) : null;   // 처음 받는 동안 = 도는 표시
      api('GET', '/v1/me/items' + (t.q || s0.before ? '?' + [t.q, s0.before ? 'before=' + s0.before : ''].filter(Boolean).join('&') : '')).then(function (j) {
        clearTimeout(spin); if (!s0.n) panel.innerHTML = '';
        var its = j.items || [];
        s0.n += its.length;
        if (!s0.n) panel.innerHTML = emptyGuide(t.empty[0], t.empty[1]);
        else panel.appendChild(html(its.map(t.row).join('')));
        if (its.length) s0.before = its[its.length - 1].created;
        s0.done = its.length < 20; s0.busy = false;
      }, function (e) { clearTimeout(spin); if (!s0.n) panel.innerHTML = retry(k === 'post' ? '글을 불러오지 못했습니다' : '댓글을 불러오지 못했습니다'); s0.busy = false; s0.done = true; fail(e); });
    }
    qa('[data-ptab]', root).forEach(function (b) {
      b.addEventListener('click', function () {
        cur = b.getAttribute('data-ptab');
        qa('[data-ptab]', root).forEach(function (x) { x.setAttribute('aria-selected', String(x === b)); });
        qa('[data-ppanel]', root).forEach(function (x) { x.hidden = x.getAttribute('data-ppanel') !== cur; });
        if (!st[cur].n && !st[cur].done) page(cur);   // 댓글 탭 = 처음 열 때 받는다
      });
    });
    page('post');
    if (W.IntersectionObserver) new IntersectionObserver(function (es) { if (es[0].isIntersecting && st[cur].n) page(cur); }).observe(q('[data-more]', root));   // 20개씩 — 끝에 닿으면 다음
  }

  // ---------------------------------------------------------------- 내 프로필 (/p/comment.html?me=1 · 본인만)
  function renderProfile(root) {
    setTitle('내 프로필', '');
    root.setAttribute('data-nf-page', '');
    VIEW = { key: '', render: function () { draw(); } };
    function back(e) { if (W.asTitleBack) W.asTitleBack(e, '/'); }
    var page0 = root, box = D.createElement('div'); D.body.appendChild(box);   // 화면 전체 창 = 본문 밖(본문 링크 색이 버튼에 묻지 않게, 목업과 같음)
    root = box;
    function draw() {
      page0.innerHTML = '';
      if (!ME) { root.innerHTML = ''; after.login = null; openWin('login'); return; }
      var av = ME.owner ? '' : '<div class="cv-big-av"><img src="' + IMG + 'avatars/' + avaOf({ ava: ME.ava, nick: ME.nick }) + '.webp" alt="" width="56" height="56"></div>';
      root.innerHTML = '<div class="cv-full comments" data-win="profile"><div class="cv-bar cv-bar-b"><a class="cv-bar-x cv-bar-back" href="/" aria-label="뒤로" data-back>' + PR_BACK + '</a>'
        + '<div class="cv-bar-t">내 프로필</div><button class="cv-bar-ok cv-bar-edit" type="button" data-pedit>프로필 편집</button></div><div class="cv-full-body">'
        + '<div class="cv-prof-box"><div class="cv-prof">' + av + '<div class="cv-prof-nm"><div class="cv-prof-name">' + esc(ME.nick || '') + '</div>'
        + (ME.intro ? '<p class="cv-prof-intro">' + esc(ME.intro) + '</p>' : '') + '</div></div></div>'
        + '<div data-mine-box></div></div></div>';
      q('[data-back]', root).addEventListener('click', back);
      q('[data-pedit]', root).addEventListener('click', function () { openPset(false); });
      mineList(q('[data-mine-box]', root));
    }
    draw();
  }

  // ---------------------------------------------------------------- 답글 칸 (글 화면 · 회원)
  function replyBox(left) {
    return '<button class="cv-fake" type="button" data-open-rform>답글을 남겨 보세요</button>'
      + '<div data-rform hidden><form class="cm-form cv-rbox" onsubmit="return false"><div class="cv-stk-row" data-rstk></div>'
      + '<textarea class="cm-input" data-ta maxlength="2000" rows="5" data-ph="' + PH + '" placeholder="' + PH + '" aria-label="답글 쓰기"></textarea><div class="cv-stk-row" data-rstk-bot></div>'
      + '<div class="cv-rbar cv-wbar"><div class="cv-rquick" data-rquick>' + recent().map(function (k) { return quickBtn('rq', k); }).join('') + '</div>'
      + '<div class="cv-rtabs" data-rtabs hidden>' + stkTabs('rtab') + '</div>'
      + '<button type="button" class="cv-wmore" data-rmore aria-expanded="false">' + SMILE + '<span>더보기</span></button></div>'
      + '<div class="cv-rpick" data-rpick hidden>' + stkGrids('rgrid', 'rq') + '</div>'
      + '<div class="cm-foot"><div class="cm-count-row"><span class="cm-count" data-count>0 / 2000</span><span class="cm-left">오늘 남은 댓글 ' + left + '개</span></div>'
      + '<div class="cm-foot-btns"><button class="cm-cancel" type="button" data-rcancel>취소</button><button class="cm-submit" type="submit" data-send disabled>등록</button></div></div>'
      + '<div class="cv-err" data-err hidden>' + BAD_MSG + '</div></form></div>';
  }
  // 답글 칸 움직임 — 스티커(자주 쓴 줄 · 더보기 판) · 취소(쓴 것이 있으면 한 번 묻기) · 등록 · 내 답글 고치기(칸을 그 답글 자리로 옮겨 씀)
  function wireReply(root, post, onDone) {
    var f = q('[data-rform]', root); if (!f) return;
    var of = q('[data-open-rform]', root), ta = q('[data-ta]', f), send = q('[data-send]', f), err = q('[data-err]', f), rm = q('[data-rmore]', f);
    var rt = q('[data-rstk]', f), rb = q('[data-rstk-bot]', f), box = q('.cv-rbox', f), edit = null;
    function rOpen(v) { q('[data-rpick]', f).hidden = !v; q('[data-rquick]', f).hidden = v; q('[data-rtabs]', f).hidden = !v; rm.setAttribute('aria-expanded', String(v)); q('span', rm).textContent = v ? '닫기' : '더보기'; }
    function cnt() { q('[data-count]', f).textContent = ta.value.length + ' / 2000'; send.disabled = !ta.value.trim() && !qa('img', rt).length && !qa('img', rb).length && !edit; err.hidden = true; }
    function has() { return !!(ta.value.trim() || qa('img', rt).length || qa('img', rb).length); }
    function clear() { f.hidden = true; of.style.display = ''; ta.value = ''; ta.setAttribute('placeholder', ta.getAttribute('data-ph')); qa('img', rt).concat(qa('img', rb)).forEach(function (x) { x.remove(); }); rOpen(false); cnt(); }
    function addStk(k, row) { var im = stkEl(k); im.addEventListener('click', function (e) { e.stopPropagation(); stkMenu(im, box, rt, rb, cnt); }); row.appendChild(im); }
    function endEdit() { if (!edit) return; edit.p.hidden = false; of.parentNode.insertBefore(f, of.nextSibling); q('[data-send]', f).textContent = '등록'; var lf = q('.cm-left', f); if (lf) lf.hidden = false; edit = null; clear(); }
    of.addEventListener('click', function () {
      if (!needMember(function () { var o = q('[data-open-rform]'); if (o) o.click(); }, true)) return;
      endEdit(); of.style.display = 'none'; f.hidden = false; ta.focus();
    });
    rm.addEventListener('click', function () { rOpen(rm.getAttribute('aria-expanded') !== 'true'); });
    f.addEventListener('click', function (e) {
      var b;
      if ((b = e.target.closest('[data-rq]'))) {
        var k = b.getAttribute('data-rq');
        if (rm.getAttribute('aria-expanded') === 'true') rOpen(false);
        ta.setAttribute('placeholder', '');
        if (qa('img', rt).length + qa('img', rb).length >= STK_MAX) { say('스티커는 ' + STK_MAX + '개까지 넣을 수 있습니다.', 'info'); return; }
        pushRecent(k);
        var qk = q('[data-rquick]', f), old = q('[data-rq="' + k + '"]', qk); if (old) qk.removeChild(old);
        qk.insertBefore(html(quickBtn('rq', k)), qk.firstChild); while (qa('[data-rq]', qk).length > 8) qk.removeChild(qk.lastChild);
        addStk(k, blank(ta.value) ? rt : rb);   // 빈 칸 = 위 줄 · 글을 쓰는 중 = 아래 줄(커서와 상관없이, 11-30 사용자)
        cnt();
      } else if ((b = e.target.closest('[data-rtab]'))) {
        var i = b.getAttribute('data-rtab'); qa('[data-rtab]', f).forEach(function (x) { x.setAttribute('aria-selected', String(x === b)); }); qa('[data-rgrid]', f).forEach(function (g) { g.hidden = g.getAttribute('data-rgrid') !== i; });
      } else if (e.target.closest('[data-rcancel]')) {
        if (edit) { endEdit(); return; }
        if (has()) { openWin('rdel'); return; }
        clear();
      }
    });
    win('rdel');
    var rdg = q('[data-win="rdel"] [data-rdel-go]');
    rdg.onclick = function () { win('rdel').hidden = true; clear(); };
    ta.addEventListener('input', function () { ta.setAttribute('placeholder', ''); cnt(); });
    var busy = false;
    send.addEventListener('click', function () {
      if (busy) return;
      var text = (tokens(rt) + ta.value.trim() + tokens(rb)).trim();
      if (!text) { say('내용을 입력해 주세요.'); return; }
      if (BAD.test(ta.value)) { err.hidden = false; return; }
      busy = true; send.disabled = true;
      var ed = edit;
      sending(ed ? api('PUT', '/v1/item', { item: ed.it.id, text: text }) : api('POST', '/v1/reply', { post: post.id, text: text })).then(function (j) {
        busy = false;
        if (ed) { var it = Object.assign({}, ed.it, j.item || {}, { text: text, edited: (j.item && j.item.edited) || Date.now() }); setSkew(j.item && j.item.edited); jadd({ k: 'edit', id: it.id, f: { text: it.text, edited: it.edited } }); edit = null; onDone('edit', it); say('수정했습니다.', 'ok'); }
        else { if (ME && ME.left) ME.left.writes = Math.max(0, ME.left.writes - 1); if (ME && ME.mine && j.item) ME.mine.unshift(j.item.id); if (j.item) { setSkew(j.item.created); jadd({ k: 'reply', post: post.id, item: j.item }); } clear(); onDone('add', j.item); say('등록했습니다.', 'ok'); }
      }, function (e) { busy = false; send.disabled = false; if (e.code === 'link') { err.textContent = e.message; err.hidden = false; } else fail(e); });
    });
    return {
      edit: function (li, it) {   // 내 답글 수정 — 칸을 그 답글 자리로
        endEdit();
        var p = q('.cv-text', li); if (!p) return;
        edit = { p: p, it: it };
        of.style.display = ''; p.hidden = true; p.parentNode.insertBefore(f, p.nextSibling); f.hidden = false;
        var sp = splitStk(it.text); ta.value = sp.body; ta.setAttribute('placeholder', '');
        sp.top.forEach(function (k) { addStk(k, rt); }); sp.bot.forEach(function (k) { addStk(k, rb); });
        q('[data-count]', f).textContent = ta.value.length + ' / 2000'; send.textContent = '수정'; send.disabled = false;
        var lf = q('.cm-left', f); if (lf) lf.hidden = true;   // 수정은 하루 수에 안 셈
        ta.focus();
      }
    };
  }

  // ---------------------------------------------------------------- 점 세 개 · 좋아요 · 신고 · 지우기 (화면 안 어디서나 같은 처리)
  function menuBox(it) {
    if (!ME || it.owner && !ME.owner) return '';
    if (isMine(it)) return '<div class="cv-pop cv-pop-mine" data-menu-box="' + it.id + '" hidden><button class="cm-btn" type="button" data-edit="' + it.id + '">' + PEN + '수정</button>'
      + '<button class="cm-btn is-del" type="button" data-del="' + it.id + '">' + BIN + '삭제</button></div>';
    if (it.owner) return '';
    return '<div class="cv-pop rp rp-c" data-menu-box="' + it.id + '" hidden><div class="cv-pop-h">' + SIREN + '이 댓글을 신고할까요?</div>'
      + '<p class="rp-note">신고가 3번 쌓이면 자동으로 가려지고, 운영자가 확인합니다.</p>'
      + '<div class="rp-btns"><button class="cm-btn rp-cancel" type="button">취소</button><button class="cm-btn" type="button" data-report-go="' + it.id + '">신고하기</button></div></div>';
  }
  function wireActions(root, find, onEdit, onDel) {
    root.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b || !root.contains(b)) return;
      if (b.hasAttribute('data-need-login')) { e.preventDefault(); openWin('login'); return; }
      var id;
      if ((id = b.getAttribute('data-menu'))) {
        var x = q('[data-menu-box="' + id + '"]', root); if (!x) return;
        var open = x.hidden;
        qa('.cv-pop-mine', root).forEach(function (m) { m.hidden = true; });
        if (x.classList.contains('cv-pop-mine')) { e.stopPropagation(); if (open) { x.style.top = (b.offsetTop + b.offsetHeight + 4) + 'px'; x.hidden = false; } return; }
        x.hidden = !x.hidden;
      } else if (b.classList.contains('rp-cancel')) { b.closest('.cv-pop').hidden = true; }
      else if ((id = b.getAttribute('data-report-go'))) {
        b.disabled = true;
        sending(api('POST', '/v1/report', { item: id })).then(function () { b.closest('.cv-pop').innerHTML = '<p class="cv-done">신고를 받았습니다. 같은 댓글에 신고가 3번 쌓이면 자동으로 가리고 운영자가 확인합니다.</p>'; },
          function (er) { b.disabled = false; fail(er); });
      } else if ((id = b.getAttribute('data-edit'))) { e.stopPropagation(); b.closest('.cv-pop').hidden = true; var it = find(id); if (it) onEdit(it, b.closest('.cv-item')); }
      else if ((id = b.getAttribute('data-del'))) {
        e.stopPropagation(); b.closest('.cv-pop').hidden = true;
        sending(api('DELETE', '/v1/item', { item: id })).then(function () { jadd({ k: 'del', id: id }); onDel(id); }, fail);
      } else if ((id = b.getAttribute('data-item')) && b.hasAttribute('data-react')) react(b, id, find(id));
    });
  }
  D.addEventListener('click', function (e) { qa('.cv-pop-mine').forEach(function (m) { if (!m.contains(e.target)) m.hidden = true; }); });
  // 좋아요 · 싫어요 — 누른 것을 다시 누르면 취소 · 다른 쪽을 누르면 바꿈. 하루 30번(취소는 돌려주지 않음)
  function react(b, id, it) {
    if (it && isMine(it)) { say('내 글에는 좋아요 · 싫어요를 누를 수 없습니다.', 'no'); return; }   // 서버도 막는다(400 self) — 부르지 않고 바로 안내
    var dir = b.getAttribute('data-react'), was = (ME.reacts || {})[id] || null, v = was === dir ? null : dir;
    if (v && ME.left && ME.left.reacts <= 0) { say(REACT_MSG, 'info'); return; }
    var wrap = b.parentNode, btn = function (d) { return q('[data-react="' + d + '"]', wrap); };
    var cnt = function (d) { return +q('span', btn(d)).textContent; }, setCnt = function (d, n) { q('span', btn(d)).textContent = n; btn(d).setAttribute('aria-label', (d === 'up' ? '좋아요 ' : '싫어요 ') + n); };
    var before = { up: cnt('up'), down: cnt('down') };
    if (was) { btn(was).classList.remove('is-on'); setCnt(was, Math.max(0, cnt(was) - 1)); }
    if (v) {
      b.classList.add('is-on'); setCnt(v, cnt(v) + 1);
      var sv = q('svg', b); if (sv) b.style.setProperty('--cx', (sv.offsetLeft + sv.offsetWidth / 2) + 'px');
      b.classList.remove('is-pop'); void b.offsetWidth; b.classList.add('is-pop'); setTimeout(function () { b.classList.remove('is-pop'); }, 600);
    }
    api('POST', '/v1/react', { item: id, v: v }).then(function (j) {
      ME.reacts[id] = v; if (!v) delete ME.reacts[id];
      if (v && ME.left) ME.left.reacts = Math.max(0, ME.left.reacts - 1);
      if (typeof j.up === 'number') { setCnt('up', j.up); setCnt('down', j.down); }
      if (it) { it.up = cnt('up'); it.down = cnt('down'); }
      jadd({ k: 'react', id: id, up: cnt('up'), down: cnt('down') });
    }, function (er) {
      ['up', 'down'].forEach(function (d) { setCnt(d, before[d]); btn(d).classList.toggle('is-on', d === was); });
      if (er.status === 429 && er.code === 'daily') { if (ME.left) ME.left.reacts = 0; say(REACT_MSG, 'info'); } else fail(er);
    });
  }

  // ---------------------------------------------------------------- 2) 댓글 보기
  function renderList(root, ctx) {
    var host = D.createElement('div'); root.textContent = ''; root.appendChild(host);   // 다시 그릴 때(로그인 뒤) 이벤트가 겹치지 않게 새 칸
    var unspin = spinIn(host);   // 받는 동안 = 도는 표시
    var groups = [{ key: ctx.key, label: '', feed: new Feed(ctx.key) }];
    var dm = DAY_RE.exec(ctx.key);
    var daysP = dm ? getJSON('v1/' + dm[1] + '/days.json').catch(function () { return null; }) : Promise.resolve(null);
    var topv = hooks.top({ key: ctx.key, kind: kindOf(ctx.key), title: ctx.title, img: ctx.img, head: ctx.head, src: ctx.src }) || null;
    Promise.all([groups[0].feed.need(FIRST), daysP]).then(function (r) {
      unspin();
      var f = r[0], days = r[1];
      if (dm && days && days.days) {
        var cur = dm[2] + '-' + dm[3] + '-' + dm[4];
        days.days.filter(function (d) { return d.date < cur && d.posts > 0; }).forEach(function (d) {
          var k = dm[1] + '-' + d.date;
          if (KEY_RE.test(k)) groups.push({ key: k, label: dayTitle(k), feed: new Feed(k) });
        });
      }
      var card = topv && topv.card;
      host.innerHTML = '<div data-design="2" style="font-family:var(--report-font);"><div data-nf-top></div>'
        + '<div class="comments is-open cc-page' + (card ? ' cc-after-card' : '') + '"><div class="cc-page-h">댓글 <span class="cc-n">' + f.total + '</span></div>'
        + guard() + '<ol class="cv-list"></ol>'
        + '<button type="button" data-cmore style="' + FOLD_BTN + 'width:100%;"><span></span> ' + ACC_CHEV + '</button>' + fss() + '</div></div>';
      if (topv) { var slot = q('[data-nf-top]', host); if (topv.node) slot.appendChild(topv.node); else if (topv.html) slot.innerHTML = topv.html; }
      var list = q('.cv-list', host), btn = q('[data-cmore]', host), nEl = q('.cc-n', host), gi = 0, shown = 0, first = 0, busy = false, extra = 0;
      var link = function (g, it) { var me = g.key === ctx.key; return pageUrl({ k: g.key, c: it.id, t: me ? ctx.title : g.label, u: me ? ctx.src : '', i: me ? ctx.img : '', h: me ? ctx.head : '' }); };
      var groupOf = function (id) { for (var i = 0; i < groups.length; i++) if (groups[i].feed.ids[id]) return groups[i]; return groups[0]; };
      var find = function (id) { var g = groupOf(id); return g.feed.items.filter(function (x) { return x.id === id; })[0]; };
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
      if (!first) list.insertAdjacentHTML('beforebegin', emptyGuide('첫 댓글을 남겨 보세요', '가볍게 한마디도 좋아요'));   // 댓글 0 = 안내(글쓰기는 연필로, 저절로 열지 않음)
      label();
      // 한 번 더 펼치기 — 같은 열쇠의 다음 10개, 다 보면 지난날 묶음. 다 펼쳤으면 null(= 접기 자리)
      function more() {
        var g = groups[gi];
        if (g.feed.left(shown) > 0) return g.feed.need(shown + STEP).then(function () { if (!add(STEP)) g.feed.done = true; }).catch(function () {});
        if (gi + 1 < groups.length) {
          gi++; shown = 0;
          var day = D.createElement('li'); day.className = 'cv-day'; day.textContent = groups[gi].label + '에 달린 댓글';
          list.appendChild(day);
          return groups[gi].feed.need(STEP).then(function () { add(STEP); }).catch(function () {});
        }
        return null;
      }
      // 뒤로 가기로 돌아오면 펼친 만큼 · 보던 댓글 자리 그대로 — 이 화면의 방문 기록 칸(history.state)에 둔다.
      // 새로 들어온 방문(글에서 `댓글`)은 기록 칸이 비어 처음 5개부터. 탭을 닫으면 사라진다(저장소 0)
      var steps = 0, HS = 'nfbList';
      function hsGet() { var s = W.history.state; return s && s[HS] && s[HS].k === ctx.key ? s[HS] : null; }
      function hsSet(o) {
        try { var s = Object.assign({}, W.history.state || {}); s[HS] = Object.assign({ k: ctx.key }, hsGet() || {}, o); W.history.replaceState(s, ''); } catch (e) { /* 기록 못 하면 돌아왔을 때 처음 5개 */ }
      }
      btn.addEventListener('click', function () {
        if (busy) return;
        var p = more();
        if (p) { busy = true; steps++; hsSet({ n: steps }); p.then(function () { busy = false; label(); }); return; }
        while (list.children.length > first) list.removeChild(list.lastChild);
        gi = 0; shown = first; steps = 0; hsSet({ n: 0, a: '' }); label();
        btn.scrollIntoView({ block: 'center' });
      });
      // 댓글을 눌러 나갈 때 = 그 댓글 · 화면 위에서 떨어진 거리
      host.addEventListener('click', function (e) {
        var a = e.target.closest && e.target.closest('a[href]'), li = a && a.closest('li[data-id]');
        if (li && list.contains(li)) hsSet({ a: li.getAttribute('data-id'), off: Math.round(li.getBoundingClientRect().top) });
      }, true);
      function pin(st) {   // 그 댓글을 같은 높이에 — 위 그래프 · 머리가 늦게 그려져 키가 바뀌어도 3초 동안 맞춘다(독자가 먼저 움직이면 그만)
        var li = st.a && q('li[data-id="' + st.a + '"]', list);
        if (!li) return;
        var stop = false, fix = function () { if (!stop) W.scrollTo(0, W.pageYOffset + li.getBoundingClientRect().top - (st.off || 0)); };
        ['wheel', 'touchstart', 'keydown'].forEach(function (t) { W.addEventListener(t, function () { stop = true; }, { once: true, passive: true }); });
        fix();
        if (W.ResizeObserver) { var ro = new ResizeObserver(fix); ro.observe(host); setTimeout(function () { ro.disconnect(); }, 3000); }
      }
      var st = hsGet();
      if (st) {
        if ('scrollRestoration' in W.history) W.history.scrollRestoration = 'manual';   // 브라우저가 내용이 차기 전에 옛 높이로 뛰지 않게
        busy = true;
        (function next(i) {
          var p = i < (st.n || 0) ? more() : null;
          if (!p) { busy = false; label(); pin(st); return; }
          steps++;
          p.then(function () { next(i + 1); });
        })(0);
      }
      // 쓰기 · 고치기 · 지우기 뒤 = 읽기 파일(1분 캐시)을 기다리지 않고 화면을 바로 고친다
      VIEW.added = function (it) {
        var g = groups[0]; g.feed.add([it]); g.feed.total++;
        nEl.textContent = g.feed.total;
        var eg = q('.cv-empty', host); if (eg) eg.parentNode.removeChild(eg);
        list.insertBefore(html(item(it, link(g, it))), list.firstChild);
        if (gi === 0) shown++; first++;
        label();
      };
      VIEW.changed = function (it) {
        var g = groupOf(it.id), old = find(it.id); if (old) Object.assign(old, it);
        var li = q('li[data-id="' + it.id + '"]', list); if (li) li.parentNode.replaceChild(html(item(old || it, link(g, it))), li);
      };
      wireActions(host, find, function (it) {
        var g = groupOf(it.id);
        openWrite({ key: g.key, title: g.key === ctx.key ? ctx.title : g.label }, it);
      }, function (id) {
        var g = groupOf(id), it = find(id), li = q('li[data-id="' + id + '"]', list);
        if (g === groups[0]) { g.feed.total = Math.max(0, g.feed.total - 1); nEl.textContent = g.feed.total; }
        if (it && it.replies) { it.deleted = true; if (li) li.parentNode.replaceChild(html(goneRow(it, link(g, it))), li); }
        else if (li) li.parentNode.removeChild(li);
      });
      var old = q('.cv-fab'); if (old) old.parentNode.removeChild(old);
      var fab = D.createElement('button');
      fab.className = 'cv-fab'; fab.type = 'button'; fab.setAttribute('aria-label', '글쓰기'); if (!ME) fab.setAttribute('data-guest', ''); fab.innerHTML = PENCIL;
      fab.addEventListener('click', function () { var go = function () { openWrite(ctx); }; if (needMember(go, true)) go(); });
      D.body.appendChild(fab);
      moveFss();
    }).catch(function () { unspin(); host.innerHTML = '<div class="comments is-open cc-page">' + retry('댓글을 불러오지 못했습니다') + '</div>'; });
  }

  // ---------------------------------------------------------------- 3) 글 화면
  function renderThread(root, ctx) {
    var unspin = spinIn(root);
    getJSON('v1/' + ctx.key + '/t/' + ctx.c + '.json').then(function (j) {
      unspin();
      if (!j || !j.post) {   // 막 쓴 내 글 = 글 화면 파일이 아직 없을 수 있다(1분 캐시) → 기록에서
        var mine = jload().filter(function (e) { return e.k === 'post' && e.item.id === ctx.c; })[0];
        if (mine) j = { post: mine.item, replies: [], updated: 0 };
      }
      if (!j || !j.post) { root.innerHTML = '<div class="comments is-open cc-page">' + status('지워졌거나 없는 댓글입니다.') + '</div>'; return; }
      var jm = jthread(j), p = jm.post, reps = jm.replies;
      if (!ctx.bar && p.where && !ctx.titleHref) { ctx.titleHref = postHref(ctx.key, p.where, ctx.u); if (ctx.titleHref) setTitle(ctx.title || '댓글', '댓글', ctx.titleHref); }
      var plab = '';
      if (ctx.bar) {   // 댓글 제목 위 라벨 = 그 글 이름(한 줄, 길면 …) · 누르면 그 글(주소를 모르면 글자만)
        var pn = ctx.plabel || (p.where && p.where.label) || '', ph = postHref(ctx.key, p.where, ctx.u);
        if (pn) plab = ph ? '<a class="bd-tag cv-plabel" href="' + esc(ph) + '">' + esc(pn) + '</a>' : '<span class="bd-tag cv-plabel">' + esc(pn) + '</span>';
      }
      if (VIEW.thread && VIEW.thread.post.id === p.id) { p = VIEW.thread.post; reps = VIEW.thread.replies; }   // 다시 그릴 때 = 고친 것 그대로
      VIEW.thread = { post: p, replies: reps };
      var find = function (id) { return id === p.id ? p : reps.filter(function (r) { return r.id === id; })[0]; };
      function draw() {
        var host = D.createElement('div'); root.textContent = ''; root.appendChild(host);
        var n = p.replies != null ? p.replies : reps.length;
        var top = (p.hidden || p.deleted) ? '<ol class="cv-list">' + goneRow(p, '') + '</ol>'
          : head(p) + menuBox(p) + plab + '<h1 class="cv-ptitle">' + esc(p.title || '') + '</h1><p class="cv-ptext">' + rich(p.text) + '</p>' + stock(p.sym, 'a', p.created)
            + '<div class="cv-big-react">' + reacts(p) + '</div>';
        var rows = reps.map(function (r) {
          if (r.hidden || r.deleted) return goneRow(r, '');
          return '<li class="cv-item" data-id="' + r.id + '">' + head(r) + '<p class="cv-text">' + rich(r.text) + '</p>' + stock(r.sym, 'a', r.created) + '<div class="cv-foot">' + reacts(r) + '</div>' + menuBox(r) + '</li>';
        }).join('');
        var me = ME && ME.nick ? '<div class="cv-me"><a class="cv-me-av" href="' + esc(meUrl()) + '" aria-label="내 프로필">' + avatar({ ava: ME.ava, nick: ME.nick, owner: ME.owner }) + '</a>'
          + '<a class="cm-name cv-me-link" href="' + esc(meUrl()) + '" aria-label="내 프로필">' + esc(ME.nick) + '</a><button class="cv-me-set" type="button" data-go="pset" aria-label="프로필 편집">' + GEAR + '</button></div>' : '';
        var box = ME ? me + replyBox(ME.left ? ME.left.writes : 30) : '<button class="cv-fake" type="button" data-need-login>답글을 쓰려면 로그인해 주세요</button>';
        host.innerHTML = '<div data-design="2" style="font-family:var(--report-font);"><div class="cv-page"><div class="comments is-open cc-page" style="position:relative;">' + top
          + '<div class="cv-count">답글 ' + n + '</div>' + box
          + guard() + '<ol class="cv-list cv-rlist">' + rows + '</ol>' + fss() + '</div></div></div>';
        var rbox = ME ? wireReply(host, p, function (kind, it) {
          if (kind === 'add') { reps.push(it); p.replies = (p.replies || 0) + 1; }
          else { var o = find(it.id); if (o) Object.assign(o, it); }
          draw();
        }) : null;
        wireActions(host, find, function (it, li) {
          if (it === p) openWrite(ctx, p); else if (rbox) rbox.edit(li, it);
        }, function (id) {
          if (id === p.id) { p = Object.assign({ id: p.id, deleted: true, replies: p.replies, created: p.created }); VIEW.thread.post = p; }
          else { reps = reps.filter(function (r) { return r.id !== id; }); VIEW.thread.replies = reps; p.replies = Math.max(0, (p.replies || 1) - 1); }
          draw();
        });
        var set = q('[data-go="pset"]', host); if (set) set.addEventListener('click', function () { openPset(false); });
        moveFss();
      }
      VIEW.changed = function (it) { if (it.id === p.id) Object.assign(p, it); draw(); };
      VIEW.redraw = draw;
      draw();
    }).catch(function () { unspin(); root.innerHTML = '<div class="comments is-open cc-page">' + retry('댓글을 불러오지 못했습니다') + '</div>'; });
  }


  // ---------------------------------------------------------------- 4) 토론방 (/p/board.html · 목업 experiments/comments/mock_board.py) — 여러 자리의 댓글을 한 화면에서
  // 읽기 = v1/feed/{방}.json(서버가 글 · 반응이 바뀔 때 다시 씀): 그 방 최신 100개 · 방마다 글 수. 글이 없는 방 = 탭 없음.
  // 탭 아래 카드 3개 = 반응(좋아요 + 답글) 많은 순, 같으면 최신(반응이 없으면 최신 글). 라벨 = 쓴 곳 이름(한국 · 미국 증시 글은 전체 방에서만 방 이름)
  var ROOM_ICO = {"board": "<span class=\"bd-box\" style=\"background:#1F2937;\"><svg viewBox=\"0 0 24 24\" width=\"15\" height=\"15\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d='M4 5.5h11a1.5 1.5 0 0 1 1.5 1.5v6A1.5 1.5 0 0 1 15 14.5H9l-3.5 3v-3H4A1.5 1.5 0 0 1 2.5 13V7A1.5 1.5 0 0 1 4 5.5z'/><path d='M19.5 9.5h.5a1.5 1.5 0 0 1 1.5 1.5v6a1.5 1.5 0 0 1-1.5 1.5h-1v2.5L16 18.5h-4.5'/></svg></span>", "kr": "<svg width=\"24\" height=\"24\" viewBox=\"0 0 22 22\" aria-hidden=\"true\"><g transform=\"rotate(33.7 11 11)\"><circle cx=\"11\" cy=\"11\" r=\"11\" fill=\"#0047A0\"/><path d=\"M0 11a11 11 0 0 1 22 0z\" fill=\"#CD2E3A\"/><circle cx=\"5.5\" cy=\"11\" r=\"5.5\" fill=\"#CD2E3A\"/><circle cx=\"16.5\" cy=\"11\" r=\"5.5\" fill=\"#0047A0\"/></g></svg>", "us": "<svg width=\"24\" height=\"24\" viewBox=\"0 0 22 22\" aria-hidden=\"true\"><defs><clipPath id=\"bd-us\"><circle cx=\"11\" cy=\"11\" r=\"11\"/></clipPath></defs><g clip-path=\"url(#bd-us)\"><rect width=\"22\" height=\"22\" fill=\"#fff\"/><rect y=\"0.00\" width=\"22\" height=\"1.69\" fill=\"#B22234\"/><rect y=\"3.38\" width=\"22\" height=\"1.69\" fill=\"#B22234\"/><rect y=\"6.77\" width=\"22\" height=\"1.69\" fill=\"#B22234\"/><rect y=\"10.15\" width=\"22\" height=\"1.69\" fill=\"#B22234\"/><rect y=\"13.54\" width=\"22\" height=\"1.69\" fill=\"#B22234\"/><rect y=\"16.92\" width=\"22\" height=\"1.69\" fill=\"#B22234\"/><rect y=\"20.31\" width=\"22\" height=\"1.69\" fill=\"#B22234\"/><rect width=\"11\" height=\"11.85\" fill=\"#3C3B6E\"/></g><circle cx=\"11\" cy=\"11\" r=\"10.5\" fill=\"none\" stroke=\"rgba(0,0,0,.12)\"/></svg>", "stock": "<span class=\"bd-box\" style=\"background:#6D28D9;\"><svg viewBox=\"0 0 24 24\" width=\"15\" height=\"15\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d='M4 20h16'/><path d='M7.5 16v-5M12 16V6M16.5 16v-8'/></svg></span>", "issue": "<span class=\"bd-box\" style=\"background:#E8710A;\"><svg viewBox=\"0 0 24 24\" width=\"15\" height=\"15\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d='M12 21c-3.9 0-6.5-2.6-6.5-6.2 0-3.4 2.4-5.5 3.6-8.3.5 1.7 1.4 2.8 2.6 3.4.3-2.6 1.6-4.9 3.6-6.4-.4 2.6.3 4.4 1.6 6.1 1 1.4 1.6 3 1.6 5.2 0 3.6-2.6 6.2-6.5 6.2z'/></svg></span>", "forecast": "<span class=\"bd-box\" style=\"background:#0E7490;\"><svg viewBox=\"0 0 16 16\" width=\"15\" height=\"15\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d=\"M8 2v12M4.5 14h7\"/><path d=\"M2.5 5h11\"/><path d=\"M4 5 2 9.5h4L4 5zM12 5l-2 4.5h4L12 5z\"/></svg></span>", "news": "<span class=\"bd-box\" style=\"background:#475569;\"><svg viewBox=\"0 0 16 16\" width=\"15\" height=\"15\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d=\"M3 3h8v10H4a1 1 0 0 1-1-1V3z\"/><path d=\"M11 6h2v6a1 1 0 0 1-1 1\"/><path d=\"M5 6h4M5 9h4\"/></svg></span>", "study": "<span class=\"bd-box\" style=\"background:#48427F;\"><svg viewBox=\"0 0 24 24\" width=\"15\" height=\"15\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d='M2.5 9.5L12 5l9.5 4.5L12 14z'/><path d='M6.5 11.5v4.5c0 1.3 2.5 2.5 5.5 2.5s5.5-1.2 5.5-2.5v-4.5'/><path d='M21.5 9.5v5'/></svg></span>"};   // @ROOM_ICO — build_board.py 가 목업 mock_board.ROOMS 아이콘으로 채운다
  var ROOM_LIST = [['all', '전체'], ['board', '자유'], ['kr', '한국증시'], ['us', '미국증시'], ['stock', '종목'], ['issue', '핫이슈'], ['forecast', '증시전망'], ['news', '뉴스'], ['study', '주식공부']];
  function roomOf(key) {   // = 서버 infra/board roomOf · p-board = 토론방에서 바로 쓴 글(12-23)
    return key === 'p-board' ? 'board' : /^(kr-report|market-kr)/.test(key) ? 'kr' : /^(market-us|post-us-stock-market-report-)/.test(key) ? 'us' : /^stock-/.test(key) ? 'stock'
      : /^p-issue-/.test(key) ? 'issue' : /^p-forecast-/.test(key) ? 'forecast' : /^post-stock-(basics|myths)-/.test(key) ? 'study' : /^post-/.test(key) ? 'news' : '';
  }
  function feedTitle(it) {   // 그 자리 댓글 보기의 제목 줄(t) · 큰 제목(h) — 이슈 · 전망은 종류 이름 + 큰 제목
    var hk = /^p-issue-/.test(it.key) ? 'Hot Issue' : /^p-forecast-/.test(it.key) && it.key !== 'p-forecast-list' ? '증시 전망' : '';
    return hk ? { t: hk, h: it.label || '' } : { t: it.label || '', h: '' };
  }
  function feedPath(it) { var u = (it.where && it.where.url) || ''; return safePath(u.replace(/^https:\/\/(www\.)?newfact\.app/, '')); }
  function feedLink(it, thread) { var ft = feedTitle(it); return pageUrl({ k: it.key, c: thread ? it.id : '', t: ft.t, u: feedPath(it), h: ft.h }); }
  function feedTag(it) {
    var day = it.room === 'kr' || it.room === 'us' || it.room === 'board', t = day ? ({ kr: '한국증시', us: '미국증시', board: '토론방' })[it.room] : it.label;   // 방 이름 라벨 = 전체 방에서만
    var go = day ? '' : postHref(it.key, it.where, '');
    return t ? '<a class="bd-tag' + (day ? ' bd-tag-room' : '') + '" href="' + esc(go || feedLink(it, false)) + '" aria-label="' + esc(it.label || t) + (go ? ' 글 보기' : ' 댓글 보기') + '">' + esc(t) + '</a>' : '';
  }
  function feedRow(it) { return item(it, feedLink(it, true)).replace('<a class="cv-main"', feedTag(it) + '<a class="cv-main"'); }
  function feedTop(items) {
    return items.slice().sort(function (a, b) { return ((b.up || 0) + (b.replies || 0)) - ((a.up || 0) + (a.replies || 0)) || b.created - a.created; }).slice(0, CARD_N);
  }
  function feedCards(items) {
    var shown = feedTop(items);
    if (!shown.length) return '';
    var one = shown.length === 1;
    var dots = one ? '' : '<div class="cc-dots">' + shown.map(function (x, i) { return '<button class="cc-dot" type="button" aria-label="' + (i + 1) + '번째 댓글"></button>'; }).join('') + '</div>';
    return '<div data-cc class="' + (one ? 'cc-one' : '') + '"><div class="cc-track">' + shown.map(function (x) { return card(x, feedLink(x, true)); }).join('') + '</div>' + dots + '</div>';
  }
  // 받은 파일 위에 이 탭에서 내가 한 것(3분 기록)을 얹는다 — 파일은 1분 캐시
  function feedMerge(j, room) {
    var items = (j.items || []).map(clone), by = {};
    items.forEach(function (x) { by[x.id] = x; });
    jload().filter(function (e) { return e.t > (j.updated || 0); }).forEach(function (e) {
      var x = by[e.id];
      if (e.k === 'post') {
        var it = clone(e.item); it.key = it.key || e.key; it.room = it.room || roomOf(it.key || ''); it.label = it.label || e.label || '';
        if (it.key && !by[it.id] && (room === 'all' || it.room === room)) { items.push(it); by[it.id] = it; }
      } else if (e.k === 'reply') { if (by[e.post]) by[e.post].replies = (by[e.post].replies || 0) + 1; }
      else if (x && e.k === 'edit') Object.assign(x, e.f);
      else if (x && e.k === 'react') { x.up = e.up; x.down = e.down; }
      else if (x && e.k === 'del') { items.splice(items.indexOf(x), 1); delete by[e.id]; }
    });
    items.sort(function (a, b) { return b.created - a.created; });
    return items;
  }
  function renderFeed(root) {
    setTitle('토론방', '');
    root.setAttribute('data-nf-page', '');
    var files = {}, room = 'all', shown = FIRST, items = [], allItems = [], pending = null;
    var host = D.createElement('div'); root.textContent = ''; root.appendChild(host);
    function load(r) {
      return files[r] || (files[r] = getJSON('v1/feed/' + r + '.json').then(function (j) {
        j = j || { items: [], counts: null };
        return { items: feedMerge(j, r), counts: j.counts };
      }));
    }
    var unspin = spinIn(host);
    VIEW = { key: '', render: function () { renderFeed(root); } };
    boot(FEED_ME, function () {
      load('all').then(function (a) {
        unspin();
        allItems = a.items;
        var cnt = a.counts || {};
        var rooms = ROOM_LIST.filter(function (r) { return r[0] === 'all' || cnt[r[0]] > 0 || a.items.some(function (x) { return x.room === r[0]; }); });
        var tabs = '<div class="bd-rooms bd-joined" role="tablist" aria-label="토론방">' + rooms.map(function (r) {
          var ico = ROOM_ICO[r[0]] || '';
          return '<button class="bd-room" type="button" role="tab" data-room-pick="' + r[0] + '" aria-selected="' + (r[0] === 'all') + '">'
            + (ico ? '<span class="bd-ico">' + ico + '</span>' : '') + '<span class="bd-nm">' + r[1] + '<small>토론방</small></span></button>';
        }).join('') + '</div>';
        host.innerHTML = '<div data-design="2" style="font-family:var(--report-font);">' + tabs + '<div class="bd-recent"></div><div class="bd-line"></div>'
          + '<div class="comments is-open cc-page bd-page"><ol class="cv-list bd-list" data-cur="all"></ol>'
          + '<button type="button" data-bdmore style="' + FOLD_BTN + 'width:100%;"><span></span> ' + ACC_CHEV + '</button>' + fss() + '</div></div>';
        var recent = q('.bd-recent', host), list = q('.bd-list', host), btn = q('[data-bdmore]', host);
        function paint() {
          recent.innerHTML = feedCards(items);
          var cc = q('[data-cc]', recent); if (cc) carousel(cc);
          list.setAttribute('data-cur', room);
          var st = q('.cm-status', list.parentNode); if (st) st.parentNode.removeChild(st);
          list.innerHTML = items.slice(0, shown).map(feedRow).join('');
          if (list.firstElementChild) list.firstElementChild.classList.add('bd-first');   // 첫 글 = 윗선 없음(탭 아래 구분선과 겹치지 않게)
          if (!items.length) list.insertAdjacentHTML('beforebegin', status('댓글 정보가 없습니다'));
          var rem = items.length - shown;
          if (rem > 0) { btn.style.display = 'flex'; q('span', btn).textContent = '댓글 ' + Math.min(STEP, rem) + '개 더 보기'; btn.classList.remove('is-open'); }
          else if (shown > FIRST) { btn.style.display = 'flex'; q('span', btn).textContent = '접기'; btn.classList.add('is-open'); }
          else btn.style.display = 'none';
        }
        function show(r) {
          room = r; shown = FIRST;
          load(r).then(function (f) { if (room === r) { items = f.items; paint(); } }, function () { if (room === r) { items = []; recent.innerHTML = ''; list.innerHTML = ''; list.insertAdjacentHTML('beforebegin', status('댓글을 불러오지 못했습니다.')); btn.style.display = 'none'; } });
        }
        qa('[data-room-pick]', host).forEach(function (b) {
          b.addEventListener('click', function () {
            qa('[data-room-pick]', host).forEach(function (x) { x.setAttribute('aria-selected', String(x === b)); });
            show(b.getAttribute('data-room-pick'));
          });
        });
        btn.addEventListener('click', function () {
          if (shown >= items.length) { shown = FIRST; paint(); btn.scrollIntoView({ block: 'center' }); return; }
          shown += STEP; paint();
        });
        items = a.items; paint();
        // 쓰기 · 고치기 · 지우기 뒤 = 받아 둔 방 파일 모두에 바로 얹는다
        function each(fn) { Object.keys(files).forEach(function (r) { files[r].then(function (f) { fn(f, r); }); }); }
        VIEW.added = function (it) {
          if (!pending) return;
          it = Object.assign({}, it, { key: pending.key, room: roomOf(pending.key), label: pending.where ? pending.where.label : pending.title, where: pending.where });
          each(function (f, r) { if ((r === 'all' || r === it.room) && !f.items.some(function (x) { return x.id === it.id; })) f.items.unshift(it); });
          setTimeout(paint, 0);
        };
        VIEW.changed = function (it) { each(function (f) { f.items.forEach(function (x) { if (x.id === it.id) Object.assign(x, it); }); }); setTimeout(paint, 0); };
        var find = function (id) { return items.filter(function (x) { return x.id === id; })[0]; };
        wireActions(host, find, function (it) {
          pending = null;
          openWrite({ key: it.key, title: it.label || feedTitle(it).t }, it);
        }, function (id) {
          each(function (f) { f.items = f.items.filter(function (x) { return x.id !== id; }); });
          items = items.filter(function (x) { return x.id !== id; }); paint();
        });
        // 연필 = 글쓰기 바로(12-23 사용자) — 쓸 곳 = 토론방(p-board). 제목 위 칸을 누르면 다른 곳(방 → 그 글)을 고를 수 있다(필수 아님)
        var old = q('.cv-fab'); if (old) old.parentNode.removeChild(old);
        var fab = D.createElement('button');
        fab.className = 'cv-fab'; fab.type = 'button'; fab.setAttribute('aria-label', '글쓰기'); if (!ME) fab.setAttribute('data-guest', ''); fab.innerHTML = PENCIL;
        fab.addEventListener('click', function () { var go = function () { write(boardCtx()); }; if (needMember(go, true)) go(); });
        D.body.appendChild(fab);
        moveFss();
      }, function () { unspin(); host.innerHTML = '<div class="comments is-open cc-page">' + retry('댓글을 불러오지 못했습니다') + '</div>'; });
    });
    function write(ctx) { pending = ctx; openWrite(ctx); }
  }
  var WROOM_CHEV = '<svg class="bd-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3.5L10.5 8 6 12.5"/></svg>';
  function boardCtx() { return { key: 'p-board', title: '토론방', room: 'board', pick: true, where: { url: 'https://www.newfact.app/p/board.html', label: '토론방' } }; }

  // ---------------------------------------------------------------- 쓸 곳 고르기(토론방 글쓰기 · 12-23, 목업 mock_board room_pick · sub_wins)
  // 방 → 한국 · 미국 증시 = 오늘 리포트 · 시황 / 핫이슈 · 증시 전망 · 주식 공부 = 그 글 목록 / 종목 = 종목 찾기 / 뉴스 = 가장 최근 뉴스 글.
  // 목록 = 이미 공개한 파일(리포트 카드 · issues.json · hypo.json · news-posts.json) + 블로그 라벨 피드(시황 · 주식 공부). 못 받으면 그 줄을 뺀다
  function blogFeed(label, n) {
    return timed(fetch('/feeds/posts/summary/-/' + encodeURIComponent(label) + '?alt=json&max-results=' + n), 15e3).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      return ((j && j.feed && j.feed.entry) || []).map(function (e) {
        var u = ((e.link || []).filter(function (l) { return l.rel === 'alternate'; })[0] || {}).href || '';
        return { title: (e.title && e.title.$t) || '', url: u, cats: (e.category || []).map(function (c) { return c.term; }) };
      });
    }).catch(function () { return []; });
  }
  function placeOf(o) { return { key: o.key, title: o.title, where: { url: o.url, label: String(o.title).slice(0, 40) } }; }
  function subList(room) {
    var slug = function (u) { return ((/\/([a-z0-9-]+)\.html/.exec(u || '') || [])[1]) || ''; };
    var abs = function (u) { return /^https?:/.test(u) ? u : 'https://www.newfact.app' + u; };
    if (room === 'kr' || room === 'us') {
      var card = getAny([GHP + 'cards/' + (room === 'kr' ? 'kr-report' : 'report') + '.json?v=' + Math.floor(Date.now() / 6e5)]).catch(function () { return null; });
      return Promise.all([card, blogFeed('증시 시황', 8)]).then(function (r) {
        var out = [], c = r[0], m;
        if (c && c.url && (m = /(\d{4})-(\d{2})-(\d{2})\.html/.exec(c.url))) out.push({ key: (room === 'kr' ? 'kr-report-' : 'post-us-stock-market-report-') + m[1] + '-' + m[2] + '-' + m[3], title: m[2] + '.' + m[3] + ' ' + (room === 'kr' ? '한국' : '미국') + ' 증시 리포트', url: c.url, sub: '리포트' });
        var st = r[1].filter(function (e) { return e.cats.indexOf(room === 'kr' ? '한국 증시' : '미국 증시') >= 0; })[0], d, y;
        if (st && (d = /^(\d{2})\.(\d{2})/.exec(st.title)) && (y = /\/(\d{4})\//.exec(st.url))) out.push({ key: 'market-' + room + '-' + y[1] + '-' + d[1] + '-' + d[2], title: d[1] + '.' + d[2] + ' ' + (room === 'kr' ? '한국' : '미국') + ' 증시 시황', url: st.url, sub: '시황' });
        return out;
      });
    }
    if (room === 'issue') return getAny([GHP + 'issues.json']).then(function (j) { return ((j && j.issues) || []).filter(function (i) { return slug(i.url); }).map(function (i) { return { key: 'p-' + slug(i.url), title: i.q || i.name, url: abs(i.url), sub: '진행 중' }; }); }).catch(function () { return []; });
    if (room === 'forecast') return getAny([GHP + 'hypo.json']).then(function (j) { return ((j && j.open) || []).filter(function (h) { return slug(h.url) && h.title; }).map(function (h) { return { key: 'p-' + slug(h.url), title: h.title, url: abs(h.url), sub: '진행 중' }; }); }).catch(function () { return []; });
    if (room === 'study') return blogFeed('주식 공부', 50).then(function (a) { return a.filter(function (e) { return slug(e.url); }).map(function (e) { return { key: 'post-' + slug(e.url), title: e.title, url: e.url, sub: '' }; }); });
    if (room === 'news') return getAny([GHP + 'news-posts.json']).then(function (j) { var n = ((j && j.recent) || [])[0]; return n && n.slug ? [{ key: 'post-' + n.slug, title: n.title, url: n.url, sub: '' }] : []; }).catch(function () { return []; });
    return Promise.resolve([]);
  }
  function listWin(title, rows, pick) {   // 고르기 목록 창 = 테마 팝업 틀(어느 종목인가요? 와 같은 꼴)
    var old = q('[data-win="where"]'); if (old) old.remove();
    D.body.appendChild(html('<div class="rt-pop cv-win bd-where" data-win="where"><div class="rt-pop-box" role="dialog" aria-modal="true" aria-label="' + esc(title) + '">'
      + '<div class="rt-pop-head"><div class="rt-pop-title">' + esc(title) + '</div><button type="button" class="rt-pop-close" aria-label="닫기" data-win-close>×</button></div>'
      + '<div class="cv-win-body">' + rows + '</div></div></div>'));
    var w = q('[data-win="where"]'); wireWin(w); w.hidden = false;
    return w;
  }
  function pickPlace(ctx, done) {
    var old = q('[data-win="room"]'); if (old) old.remove();
    var btns = ROOM_LIST.filter(function (r) { return r[0] !== 'all'; }).map(function (r) {
      var nm = r[0] === 'board' ? '토론방' : r[1];
      return '<button class="bd-room" type="button" data-pick="' + r[0] + '" aria-pressed="' + (ctx.room === r[0]) + '"><span class="bd-ico">' + (ROOM_ICO[r[0]] || '') + '</span><span class="bd-nm">' + esc(nm) + '</span></button>';
    }).join('');
    D.body.appendChild(html('<div class="cv-tdlg-wrap" data-win="room"><div class="cv-toast cv-tdlg tdv-mid tbA is-in ta-c" role="dialog" aria-modal="true" aria-label="토론방 선택">'
      + '<span class="tc"><img src="' + IMG + 'stickers/c_up_tablet.webp" alt="" width="80" height="80" style="width:80px;height:80px;"></span>'
      + '<span class="tt">글을 쓸 토론방을<br>선택해 주세요.</span><div class="bd-pick">' + btns + '</div></div></div>'));
    var rw = q('[data-win="room"]');
    var set = function (room, o) { Object.assign(ctx, placeOf(o), { room: room }); done(); };
    rw.addEventListener('click', function (e) { if (e.target === rw) rw.remove(); });
    qa('[data-pick]', rw).forEach(function (b) {
      b.addEventListener('click', function () {
        var room = b.getAttribute('data-pick'); rw.remove();
        if (room === 'board') { Object.assign(ctx, boardCtx()); done(); return; }
        if (room === 'stock') { pickStock(function (o) { set('stock', o); }); return; }
        var un = null;
        subList(room).then(function (arr) {
          if (!arr.length) { say('지금 고를 수 있는 글이 없습니다.', 'info'); return; }
          if (room === 'news') { set(room, arr[0]); return; }   // 뉴스 = 가장 최근 뉴스 글(고르지 않음)
          var nm = ({ kr: '한국증시', us: '미국증시', issue: '핫이슈', forecast: '증시전망', study: '주식공부' })[room];
          var w = listWin(nm, arr.map(function (o, i) { return '<button class="cv-sym-row" type="button" data-wi="' + i + '">' + esc(o.title) + (o.sub ? '<small>' + esc(o.sub) + '</small>' : '') + '</button>'; }).join(''));
          qa('[data-wi]', w).forEach(function (x) { x.addEventListener('click', function () { w.remove(); set(room, arr[+x.getAttribute('data-wi')]); }); });
        });
      });
    });
  }
  function pickStock(cb) {
    var w = listWin('어느 종목인가요?', '<input class="cv-in" data-bdq placeholder="종목 이름 · 코드" aria-label="종목 찾기" style="margin:0 0 4px;"><div data-bdres></div>');
    var inp = q('[data-bdq]', w), res = q('[data-bdres]', w), seq = 0;
    inp.addEventListener('input', function () {
      var my = ++seq;
      Promise.resolve(hooks.stockSearch(inp.value)).then(function (arr) {
        if (my !== seq) return;
        arr = arr || [];
        res.innerHTML = arr.map(function (r, i) { return '<button class="cv-sym-row" type="button" data-si="' + i + '">' + (r.logo ? '<span class="bd-logo"><img src="' + esc(r.logo) + '" alt="" width="24" height="24" style="border-radius:50%;"></span>' : '') + esc(r.name) + '<small>' + esc(r.sub || '') + '</small></button>'; }).join('');
        qa('[data-si]', res).forEach(function (b) {
          b.addEventListener('click', function () {
            var r = arr[+b.getAttribute('data-si')], sym = String(r.sym);
            w.remove(); cb({ key: 'stock-' + sym.toLowerCase(), title: r.name, url: 'https://www.newfact.app/p/stock.html?s=' + encodeURIComponent(sym) });
          });
        });
      });
    });
    setTimeout(function () { inp.focus(); }, 0);
  }

  // 로그인해 둔 기기(표시 as-signed) · 테마가 로그인을 줄 때만 로그인 도구를 깨운다 — 처음 온 방문자는 요청 0
  function boot(key, then) {
    var a = auth();
    if (!W.NFAuth && !flag('as-signed')) { then(); return; }
    // 로그인 확인 · 내 정보가 8초 안에 오지 않으면 = 로그인 전처럼 먼저 그린다(늦게 오면 그때 다시 그림)
    var done = false, go = function () { if (!done) { done = true; then(); } else if (VIEW && VIEW.render) VIEW.render(); };
    var t = setTimeout(function () { if (!done) { done = true; then(); } }, 8e3);
    Promise.resolve(a.ready ? a.ready() : null).then(function () { return loadMe(key); }).catch(function () {}).then(function () { clearTimeout(t); go(); });   // 테마 메뉴의 로그인 · 로그아웃은 위 signedIn 아래에서 듣는다
  }

  function renderPage(root) {
    var sp = new URLSearchParams(location.search), key = sp.get('k') || '';
    if (sp.get('me')) { setTitle('내 프로필', ''); var un = spinIn(root); boot('', function () { un(); renderProfile(root); }); return; }
    if (!key) { location.replace('/'); return; }   // 열쇠 없이 들어오면 홈으로
    if (!KEY_RE.test(key)) { root.innerHTML = '<div class="comments is-open cc-page">' + status('지워졌거나 없는 댓글입니다.') + '</div>'; return; }
    var c = sp.get('c') || '', t = DAY_RE.test(key) ? dayTitle(key) : (sp.get('t') || '').slice(0, 80) || (/^stock-/.test(key) ? key.slice(6).toUpperCase() : /^p-issue-/.test(key) ? 'Hot Issue' : /^p-forecast-/.test(key) ? '증시 전망' : '');   // 12-01: 링크에 t 가 없어도(내 프로필 · 다른 곳) 이슈 · 전망은 종류를 알아 머리를 그린다
    var usr = /^post-us-stock-market-report-\d{4}-(\d{2})-(\d{2})$/.exec(key); if (usr) t = usr[1] + '.' + usr[2] + ' 미국 증시 리포트';   // 12-01 — 한국 리포트 제목 줄(`11.30 한국 증시 리포트`)과 같은 꼴
    var u = safePath(sp.get('u'));
    var ctx = { key: key, c: /^[a-z0-9]{8,24}$/.test(c) ? c : '', title: t, src: u || backOf(key), img: safeImg(sp.get('i') || ''), head: (sp.get('h') || '').slice(0, 120) };
    if (u) ctx.where = { url: 'https://www.newfact.app' + u, label: (ctx.head || t).slice(0, 40) };   // 어느 글에서 썼는지(글에서 왔을 때만)
    // 한 댓글 화면(12-23): 이슈 · 전망 · 뉴스 · 주식 공부 = 제목 줄은 종류 이름, 댓글 제목 위 라벨 = 그 글 이름(누르면 그 글).
    // 한국 · 미국 증시 · 종목 = 제목 줄이 곧 그 글 이름 → 제목 줄을 누르면 그 글
    var rm = roomOf(key), KIND_T = { issue: 'Hot Issue', forecast: '증시 전망', news: '뉴스', study: '주식 공부' };
    ctx.u = u;
    if (ctx.c && KIND_T[rm]) { ctx.bar = KIND_T[rm]; ctx.plabel = ctx.head || (t === KIND_T[rm] || t === 'Newfact 기사' ? '' : t); }
    else if (ctx.c) ctx.titleHref = postHref(key, null, u);
    root.setAttribute('data-nf-page', '');
    var listUrl = pageUrl({ k: key, t: sp.get('t') || '', u: u, i: ctx.img, h: ctx.head });
    function chrome() {
      if (ctx.c) { setTitle(ctx.bar || t || '댓글', '댓글', ctx.titleHref); setBack(root, listUrl, '댓글 보기로'); }
      else {
        setTitle(t || '댓글 보기', t ? '댓글 보기' : ''); setBack(root, ctx.src, '돌아가기');
        var sm = /^stock-(.+)$/.exec(ctx.key); if (sm && t) stockMark(sm[1]);
      }
    }
    chrome();
    W.addEventListener('load', function () { setTimeout(chrome, 300); });
    VIEW = { key: key, render: function () { if (ctx.c) renderThread(root, ctx); else renderList(root, ctx); } };
    var unBoot = spinIn(root);   // 로그인 확인 · 내 정보 받는 동안도
    boot(key, function () { unBoot(); root.textContent = ''; VIEW.render(); });
  }

  // ---------------------------------------------------------------- 시작
  function start() {
    if (W.NF_BOARD_OFF) return;
    var fm = q('[data-nf-board="feed"]');
    if (fm || location.pathname === '/p/board.html') { renderFeed(fm || q('.post-body')); return; }
    var mark = q('#nf-board-page') || q('[data-nf-board="page"]');
    if (mark || location.pathname === '/p/comment.html') { renderPage(mark || q('.post-body')); return; }
    if (q('.post-body [data-no-share], .post-body [data-nf-board-off]')) return;   // 본인 · 운영자만 보는 화면 · 댓글을 끈 화면
    var key = keyOf();
    if (key) { renderCards(key); VIEW = VIEW || { key: key, render: function () { renderCards(key); } }; }
  }
  // 뒤로 가기로 돌아온 화면(bfcache) · 다시 보이는 탭 = 내가 그사이 쓴 것을 얹어 다시 그린다(파일은 받아 둔 것 + 기록)
  var drawnAt = Date.now();
  function refresh() { if (!VIEW || !VIEW.render) return; drawnAt = Date.now(); VIEW.render(); }
  W.addEventListener('pageshow', function (e) { if (e.persisted) refresh(); });
  D.addEventListener('visibilitychange', function () {
    if (D.visibilityState === 'visible' && jload().some(function (x) { return x.lt > drawnAt; })) refresh();
  });

  W.NFBoard = { keyOf: keyOf, hooks: hooks, titleOf: titleOf, pageUrl: pageUrl, say: say, version: '2026-12-26',
    /* 다른 화면이 회원 일을 할 때(모의투자 순위 my-stocks/invest_me.js) — api = 로그인을 되살린 뒤 쓰기 API(실패 = 서버 message 를 가진 오류) · need = 로그인 · 약관 동의 · 별명까지 갖춘 뒤 go */
    api: function (method, path, body) { var a = auth(); return Promise.resolve(a.ready ? a.ready() : null).then(function () { return api(method, path, body); }); },
    need: function (go) { boot('', function () { if (needMember(go, true)) go(); }); },
    /* MY 페이지(my-stocks/my_page.js)가 부른다 — 내 정보(별명 · 그림) · 내가 쓴 글 · 프로필 편집 · 탈퇴 */
    me: function () { var u = auth().user(); return ME && u && ME.uid === u.uid ? Promise.resolve(ME) : loadMe('').then(function () { return ME; }); },
    avatar: function (me) { return IMG + 'avatars/' + avaOf({ ava: me.ava, nick: me.nick }) + '.webp'; },
    mine: function (box) { mineList(box, true); }, editProfile: function () { openPset(false); }, leave: openLeave };
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', start); else start();
})();
