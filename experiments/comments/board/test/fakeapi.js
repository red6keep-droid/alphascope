/* 시험 페이지 전용 — 가짜 로그인(window.NFAuth) + 가짜 쓰기 API(api.newfact.app 로 가는 fetch 만 가로챔).
   ?fakeapi=member(별명 있음) | first(로그인 · 별명 없음) | guest(로그인 전 → 로그인하면 별명 없음) | banned(정지된 계정)
   | locked(별명 바꾼 지 30일 안 — 12.21부터) | empty(별명 있음 · 쓴 글 · 댓글 없음)
   | old(별명 있음 · 가입 동의 전 = 12-01 전에 가입한 회원)
   상태는 이 탭(sessionStorage)에만 — ?fakeapi=…&reset=1 이면 처음부터. board.js 의 실제 코드 길은 그대로 쓴다. */
(function () {
  'use strict';
  var sp = new URLSearchParams(location.search), mode = sp.get('fakeapi');
  if (!mode) return;
  var SK = 'nf-fakeapi-' + mode, st = null;
  if (!sp.get('reset')) { try { st = JSON.parse(sessionStorage.getItem(SK)); } catch (e) {} }
  if (!st) {
    var named = mode === 'member' || mode === 'banned' || mode === 'locked' || mode === 'empty' || mode === 'old';
    st = {
      signed: mode !== 'guest', agreed: named && mode !== 'old',   // 가입 동의(12-01) — first · guest · old = 동의 전
      me: { uid: 'u-me', nick: named ? '주린이탈출' : null, ava: named ? 'a12' : null, intro: named ? '적립식으로 모으는 3년 차입니다.' : '' },
      reacts: {}, reported: {}, left: { writes: 28, reacts: 2 }, mine: [], replies: [], nicks: { '장기보유': 1 }, seq: 9000,
      nickAt: mode === 'locked' ? Date.UTC(2026, 11, 20, 15, 0) : null   // 한국 12.21 0시
    };
    if (named && mode !== 'empty') st.replies = [   // 내 댓글 예시 = 목업 MY_REPLIES 셋(post_title null = 지워진 글)
      { id: 'rep000000001', key: 'market-kr-2026-11-18', parent: 'mine00000001', text: '발표 날 밤에 야간 선물 움직임도 같이 보면 좋겠네요[:mid_thanks:]', up: 749, down: 321, created: Date.UTC(2026, 10, 18, 9, 2), post_title: '미국 물가 발표는 언제 반영되나요?', where_label: '11.18 증시 시황' },
      { id: 'rep000000002', key: 'stock-000660', parent: 'post00000002', text: '저도 수급 탭에서 외국인 순매수 확인했습니다. 사흘 만에 돌아섰네요.', up: 368, down: 524, created: Date.UTC(2026, 10, 27, 6, 40), post_title: '사흘 하락 뒤 오늘 크게 상승했네요', where_label: 'SK하이닉스' },
      { id: 'rep000000003', key: 'kr-report-2026-11-20', parent: 'post00000003', text: '업종별 등락 표가 있어서 보기 편했습니다.', up: 243, down: 891, created: Date.UTC(2026, 10, 20, 8, 11), post_title: null, where_label: '한국 증시 리포트' }
    ];
    if (named && mode !== 'empty') st.mine = [   // 내가 쓴 글 예시 = 목업 내 프로필 셋(서버 /v1/me/items 꼴 — text 없음)
      { id: 'mine00000001', key: 'market-kr-2026-11-18', title: '미국 물가 발표는 언제 반영되나요?', replies: 2, up: 175, down: 481, created: Date.UTC(2026, 10, 18, 8, 40), where_label: '한국 증시 시황' },
      { id: 'mine00000002', key: 'post-study-3', title: '분할 매수는 몇 번으로 나누는 게 좋을까요?', replies: 5, up: 322, down: 140, created: Date.UTC(2026, 10, 16, 12, 5), where_label: '주식 공부 3편' },
      { id: 'mine00000003', key: 'p-forecast-list', title: '연말 전망에서 환율 가정이 궁금합니다', replies: 0, up: 208, down: 655, created: Date.UTC(2026, 10, 14, 0, 12), where_label: '증시 전망' }
    ];
  }
  function save() { try { sessionStorage.setItem(SK, JSON.stringify(st)); } catch (e) {} }
  save();
  var subs = [], USER = { uid: 'u-me', displayName: '시험 계정' };
  window.NFAuth = {
    ready: function () { return Promise.resolve(); },
    user: function () { return st.signed ? USER : null; },
    login: function () { st.signed = true; save(); subs.forEach(function (cb) { cb(USER); }); return Promise.resolve(USER); },
    token: function () { return st.signed ? Promise.resolve('fake-token') : Promise.reject(Object.assign(new Error('login'), { status: 401 })); },
    onChange: function (cb) { subs.push(cb); }
  };
  var BLOCK = /(open\.kakao|kakao\.com\/o\/|t\.me\/|telegram|band\.us|https?:\/\/|www\.|01[016789][-. ]?[0-9]{3,4}[-. ]?[0-9]{4})/i;
  var real = window.fetch.bind(window), WHY = {};
  window.fetch = function (url, opt) {
    url = String(url);
    var wait = sp.get('slow') ? 3000 : 120;   // ?slow=1 = 모든 자료를 3초 늦게(불러오는 중 표시 보기)
    if (/\/rank\.json$/.test(url) && invStat()) return real(url, opt).then(function (r) { return r.json(); }).then(function (j) { var s = invStat(); s.pid = 'pid-me'; s.nick = st.me.nick; s.ava = st.me.ava; s.run = st.inv.run; j.rows.push(s); ['1m', '3m', 'ytd', 'all'].forEach(function (k) { j.rets[k].push(s[k].ret); }); return res(200, j); });
    if (url.indexOf('/_why/') >= 0) return real(url, opt).then(function (r) { r.clone().json().then(function (f) { (f.r || []).forEach(function (x) { WHY[x.k] = { c: x.c, s: x.s, t: x.t, d: x.d }; }); }, function () {}); return r; });   // 전망 이유 파일 — 등록 답에 글을 채우려고 기억
    if (url.indexOf('https://api.newfact.app/') !== 0) return sp.get('slow') ? new Promise(function (r) { setTimeout(r, wait); }).then(function () { return real(url, opt); }) : real(url, opt);
    return new Promise(function (r) { setTimeout(r, wait); }).then(function () { return handle(url, opt || {}); });
  };
  function invStat() {   // 순위 참가 뒤 주문이 있으면 예시 성적(정산은 없으므로)
    if (!st.inv || !st.inv.on || !st.inv.orders.length) return null; var p = { from: st.inv.start, ret: -0.011, worst: -0.03, top_w: 0.35 };
    return { ok: 1, n: 1, '1m': p, '3m': p, ytd: p, all: p };
  }
  function res(status, j) { return new Response(JSON.stringify(j), { status: status, headers: { 'Content-Type': 'application/json' } }); }
  function no(status, code, msg) { return res(status, { error: code, message: msg }); }
  function id() { var s = ''; for (var i = 0; i < 12; i++) s += 'abcdefghijklmnopqrstuvwxyz0123456789'.charAt(Math.floor(Math.random() * 36)); return s; }
  function meOut() { return { uid: 'u-me', agreed: !!st.agreed, nick: st.me.nick, intro: st.me.intro, ava: st.me.ava, banned: mode === 'banned', suspended_until: null, warns: 0, nick_change_at: st.nickAt, left: st.left, reacts: st.reacts }; }
  function check(s, name, max) {
    if (typeof s !== 'string' || !s.trim() || s.trim().length > max) return no(400, 'length', name + ' 은(는) 1~' + max + '자입니다.');
    if ((s.match(/\[:[a-z]+_[a-z]+:\]/g) || []).length > 3) return no(400, 'stickers', '스티커는 3개까지 넣을 수 있습니다.');
    if (BLOCK.test(s)) return no(400, 'link', '오픈채팅 · 텔레그램 주소와 연락처, 인터넷 주소는 올릴 수 없습니다.');
    return null;
  }
  function agreeNo() { return st.agreed ? null : no(403, 'agree', '이용약관 등에 먼저 동의해 주세요.'); }
  function writer() {
    if (!st.agreed) return agreeNo();
    if (mode === 'banned') return no(403, 'banned', '운영원칙 위반으로 이용이 정지된 계정입니다.');
    if (!st.me.nick) return no(403, 'nick', '별명을 먼저 정해 주세요.');
    if (st.left.writes <= 0) return no(429, 'daily', '하루 30개까지 쓸 수 있습니다.');
    return null;
  }
  function handle(url, o) {
    if ((o.headers || {}).Authorization !== 'Bearer fake-token' || !st.signed) return no(401, 'login', '로그인이 필요합니다.');
    var u = new URL(url), path = u.pathname, m = o.method || 'GET', b = {};
    try { b = o.body ? JSON.parse(o.body) : {}; } catch (e) {}
    var e, it, now = Date.now();
    if (m === 'GET' && path === '/v1/me') return res(200, meOut());
    if (m === 'GET' && path === '/v1/me/items') { var bf = +u.searchParams.get('before') || 9e15, src = u.searchParams.get('kind') === 'reply' ? st.replies : st.mine; return res(200, { items: src.filter(function (x) { return x.created < bf; }).slice(0, 20) }); }
    if (m === 'POST' && path === '/v1/agree') {
      if (b.terms !== true || b.privacy !== true || b.age14 !== true) return no(400, 'agree', '필수 항목에 모두 동의해 주세요.');
      st.agreed = true; save(); return res(200, meOut());
    }
    if (m === 'PUT' && path === '/v1/profile') {
      if ((e = agreeNo())) return e;
      if (b.nick !== undefined) {
        if (!/^[가-힣A-Za-z0-9]{2,12}$/.test(b.nick || '')) return no(400, 'nick', '별명은 한글 · 영문 · 숫자 2~12자입니다.');
        if (/운영자|관리자|뉴팩트|newfact|admin/i.test(b.nick)) return no(409, 'taken', '쓸 수 없는 별명입니다.');
        if (st.nicks[b.nick]) return no(409, 'taken', '이미 쓰는 분이 있는 별명입니다.');
        if (st.nickAt && st.nickAt > Date.now() && b.nick !== st.me.nick) return no(429, 'nick-wait', '별명은 30일에 한 번 바꿀 수 있습니다.');
        st.me.nick = b.nick;
      }
      if (b.intro !== undefined) st.me.intro = b.intro;
      if (b.ava !== undefined) st.me.ava = b.ava;
      save(); return res(200, meOut());
    }
    if (path.indexOf('/v1/invest') === 0) {   // 모의투자 순위 참가 — 서버(infra/board)의 답과 같은 꼴, 정산은 없음
      var v = st.inv = st.inv || { on: false, run: 0, rev: 0, left: 2, orders: [], start: null }, day = new Date(now + 324e5).toISOString().slice(0, 10);
      var out = function () { save(); return v.on ? { on: true, pid: 'pid-me', run: v.run, start: v.start, rev: v.rev, left: v.left, stat: invStat(), open: !!v.open, why: !!v.why, book: null, orders: v.orders } : { on: false, left: v.left, before: v.run > 0 }; };
      if (path === '/v1/invest' && m === 'GET') return res(200, out());
      if (path === '/v1/invest' && m === 'DELETE') { v.on = false; v.open = v.why = false; v.orders = []; return res(200, out()); }
      if (path === '/v1/invest/open') { if (!v.on) return no(409, 'state', '순위에 참가하고 있지 않습니다.'); v.open = !!b.open; v.why = v.open && !!b.why; return res(200, out()); }   // 성적표 공개 · 이유 공개
      if ((path === '/v1/invest' && m === 'PUT') || path === '/v1/invest/again') {
        if (v.run) { if (v.left < 1) return no(429, 'again', '다시 시작은 해마다 2번입니다.'); v.left--; }
        v.on = true; v.run++; v.rev++; v.start = day; v.orders = []; return res(200, out());
      }
      if (m === 'POST') { st.seq++; v.rev++; v.orders.push({ id: st.seq, side: b.side, mkt: b.mkt, code: b.code, qty: b.qty, amt: b.amt, frm: b.from, lk: b.lk, why: v.why && b.why || undefined, at: now }); save(); return res(201, { no: st.seq, at: now, rev: v.rev }); }
      v.rev++; v.orders = v.orders.filter(function (x) { return x.id !== b.no; }); save(); return res(200, { no: b.no, at: now, rev: v.rev });
    }
    if (path === '/v1/forecast/react') {   // 전망의 생각 버튼 · 좋아요 · 싫어요 — 가짜는 수를 모른다(화면이 직접 센다)
      var fr = st.fcr = st.fcr || {};
      if (m === 'GET') return res(200, { pid: mode === 'empty' || mode === 'first' || mode === 'guest' ? null : 'pidme0000000', reacts: fr });
      if ((e = agreeNo())) return e;
      if (mode === 'banned') return no(403, 'banned', '운영원칙 위반으로 이용이 정지된 계정입니다.');
      var fk = b.side !== undefined ? 'side' : 'v', fo = fr[b.id] || { side: null, v: null };
      if (fo[fk] === b[fk]) return no(409, 'same', b[fk] ? '이미 눌렀습니다.' : '누른 적이 없습니다.');
      if (b[fk]) { if (st.left.reacts <= 0) return no(429, 'daily', '생각 버튼 · 좋아요 · 싫어요는 하루 30번까지입니다.'); st.left.reacts--; }
      fo[fk] = b[fk]; fr[b.id] = fo; if (!fo.side && !fo.v) delete fr[b.id]; save();
      return res(200, { id: b.id, side: fo.side, v: fo.v });
    }
    if (path === '/v1/forecast' || path === '/v1/forecast/report') {   // 내가 생각한 전망 시나리오 — 서버(infra/board)의 답과 같은 꼴
      var fc = st.fc = st.fc || { n: 0 }, pid = mode === 'empty' || mode === 'first' || mode === 'guest' ? 'pidmenew0000' : 'pidme0000000';
      if (m === 'GET') return res(200, { open: true, pid: pid === 'pidmenew0000' && !fc.n ? null : pid, left: 3 - fc.n });
      if ((e = writer())) return e;
      if (path === '/v1/forecast/report') { if (String(b.id).indexOf(pid) === 0) return no(400, 'self', '내 전망은 신고할 수 없습니다.'); if (st.reported[b.id]) return no(409, 'same', '이미 신고했습니다.'); st.reported[b.id] = 1; save(); return res(200, { id: b.id, reported: true, hidden: false }); }
      if ((e = check(b.text, '이야기', 2000))) return e;
      if (fc.n >= 3) return no(429, 'daily', '전망은 하루 3건까지 올릴 수 있습니다.');
      fc.n++; save();
      return res(201, { item: { id: pid + '-' + now.toString(36), pid: pid, nick: st.me.nick, ava: st.me.ava || undefined, kind: b.kind, mkt: b.mkt, code: b.code, way: b.way, pct: b.pct, days: b.days, at: now, rule: 1, conf: b.conf, why: b.why && b.why.length ? b.why.map(function (k) { return WHY[k]; }) : undefined, text: b.text.trim() }, left: 3 - fc.n });
    }
    if (m === 'POST' && path === '/v1/post') {
      if ((e = check(b.title, '제목', 40) || check(b.text, '내용', 2000) || writer())) return e;
      it = { id: id(), nick: st.me.nick, ava: st.me.ava || undefined, text: b.text.trim(), created: now, up: 0, down: 0, seq: st.seq++, title: b.title.trim(), replies: 0 };
      if (b.sym) it.sym = b.sym;
      if (b.where) it.where = b.where;
      st.left.writes--; st.mine.unshift({ id: it.id, key: b.key, title: it.title, replies: 0, up: 0, down: 0, created: now, where_label: b.where ? b.where.label : '' });
      save(); return res(201, { item: it });
    }
    if (m === 'POST' && path === '/v1/reply') {
      if ((e = check(b.text, '답글', 2000) || writer())) return e;
      st.left.writes--; save();
      return res(201, { item: { id: id(), nick: st.me.nick, ava: st.me.ava || undefined, text: b.text.trim(), created: now, up: 0, down: 0 } });
    }
    if (m === 'POST' && path === '/v1/react') {
      if ((e = agreeNo())) return e;
      if (mode === 'banned') return no(403, 'banned', '운영원칙 위반으로 이용이 정지된 계정입니다.');
      var was = st.reacts[b.item] || null;
      if (was === b.v) return no(409, 'same', b.v ? '이미 눌렀습니다.' : '누른 적이 없습니다.');
      if (b.v) { if (st.left.reacts <= 0) return no(429, 'daily', '좋아요 · 싫어요는 하루 30번까지입니다.'); st.left.reacts--; st.reacts[b.item] = b.v; }
      else delete st.reacts[b.item];
      save(); return res(200, { item: b.item, v: b.v });   // 가짜는 수를 모른다 — 화면이 직접 센다
    }
    if (m === 'POST' && path === '/v1/report') {
      if ((e = agreeNo())) return e;
      if (st.reported[b.item]) return no(409, 'same', '이미 신고했습니다.');
      st.reported[b.item] = 1; save(); return res(200, { item: b.item, reported: true, hidden: false });
    }
    if (m === 'DELETE' && path === '/v1/me') { st.agreed = false; st.gone = (st.gone || 0) + 1; st.mine = []; save(); return res(200, { left: true, pending: st.gone < 2 ? 1 : 0 }); }   // 회원 탈퇴 — 처음엔 남은 파일 1(다시 부르는지 보려고)
    if (m === 'DELETE' && path === '/v1/item') { st.mine = st.mine.filter(function (x) { return x.id !== b.item; }); save(); return res(200, { item: b.item, deleted: true }); }
    if (m === 'PUT' && path === '/v1/item') {
      if ((e = check(b.text, '내용', 2000) || (b.title !== undefined ? check(b.title, '제목', 40) : null))) return e;
      if (mode === 'banned') return no(403, 'banned', '운영원칙 위반으로 이용이 정지된 계정입니다.');
      var out = { id: b.item, text: b.text.trim(), edited: now }; if (b.title !== undefined) out.title = b.title.trim(); if (b.sym !== undefined) out.sym = b.sym || undefined;
      return res(200, { item: out });
    }
    return no(404, 'none', '없는 주소입니다.');
  }
})();
