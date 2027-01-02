/* 독자 모의투자(/p/invest.html?v=me) — 저장 · 정산 · 주문 창. 화면은 invest_open.js 가 가상 투자자와 같은 부품(hold_kit.js)으로 그린다. window.NFInvest(K, X).
   저장 = 이 브라우저 localStorage `as-invest` 하나: {v:1, run 회차, w 지갑(settle.js 의 꼴), rec 기록 줄, eq [[날, 내 돈]], re {해: 다시 시작한 수}, past 지난 회차}.
   순위 참가(내 수익 공개)를 켠 회원만 서버(infra/board /v1/invest)에 주문을 함께 낸다 — pub {pid, run, rev, left, stat} · note {주문 번호: [이유, 메모]}(서버에 보내지 않음). 서버가 받아야 주문이 된다.
   서버의 rev 가 여기 것과 다르면(정산됨 · 다른 기기에서 주문) 서버 지갑으로 바꾼다(sync).
   체결 = 주문한 뒤 처음 오는 장 마감 종가. 페이지를 열 때 밀린 날을 차례로 정산한다 — 날짜 · 원/달러 · 한국 배당 = quick-bots 의 bots.json(fx · div), 종가 · 분할 · 미국 배당 = 종목 파일(px 는 정산과 같은 값, 차트 봉은 반올림된 값이라 쓰지 않음).
   계산은 settle.js(가상 투자자 정산과 같은 엔진) 하나만 쓴다. */
window.NFInvest = function (K, X) {
  'use strict';
  var D = document, W = window, KEY = 'as-invest', E = W.NFSettle(K.cal.off, K.cal), FEE = K.rate.fee, LOCK = K.rate.lock, SWAP = 1 + K.rate.fx, CDN = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@';
  var TRADES = E.TRADES, EVENTS = ['분할 고침', '배당', '양도세', '미납 세금'], esc = X.esc, n0 = X.n0, money = X.money, wonH = X.wonH;
  var S = null, FX = 0, HD = null, REDRAW = null, DONE = null;
  function $(s, r) { return (r || D).querySelector(s); }
  function load() { try { var o = JSON.parse(localStorage.getItem(KEY) || 'null'); S = o && o.v === 1 && o.w && o.w.pos && Array.isArray(o.rec) ? o : null; } catch (e) { S = null; } return S; }
  function save(o) { try { localStorage.setItem(KEY, JSON.stringify(o)); S = o; return true; } catch (e) { return false; } }
  function begin(old, r) {   // r = 서버가 준 새 회차(순위 참가 중일 때)
    var o = { v: 1, run: old ? old.run + 1 : 1, w: E.newWallet('me', r ? r.start : X.today()), rec: [], eq: [], re: old ? old.re : {}, past: old ? old.past : [] };
    if (r) { o.pub = pubOf(r); o.note = {}; } return save(o);
  }

  /* ───────── 순위 참가 — 로그인 · 별명 · 약관 동의 · 요청은 댓글(board.js)의 것 ───────── */
  function board() { return X.until(function () { return W.NFBoard && W.NFBoard.api && W.NFBoard; }); }
  function srv(m, p, b) { return board().then(function (n) { return n.api(m, '/v1/invest' + p, b); }); }
  function pubOf(r) { return { pid: r.pid, run: r.run, rev: r.rev, left: r.left, stat: r.stat, start: r.start, open: !!r.open, why: !!r.why }; }
  function adopt(r, keep) {   // 서버 지갑으로 바꾸기 → 새로 생긴 기록 줄. 이유 · 메모는 이 브라우저에 적어 둔 것(note)을 다시 붙인다
    var o = JSON.parse(JSON.stringify(S)), was = keep ? o.rec.length : 0, b = r.book || { w: E.newWallet('me', r.start), rec: [], eq: [] }, note = keep && o.note || {};
    function memo(x) { var k = /^#(\d+)$/.exec(x.memo || ''), t; if (k) { t = note[k[1]] || ['', '']; x.why = x.why || t[0]; x.memo = t[1]; } return x; }
    o.w = b.w; o.w.orders = r.orders.map(function (x) { return memo(E.orderOf(x)); }); o.rec = b.rec.map(memo); o.eq = b.eq; o.note = note; o.pub = pubOf(r);
    if (!save(o)) throw new Error('저장 공간'); return keep ? S.rec.slice(was) : [];
  }
  function sync() {   // 참가 중인 브라우저만 묻는다. 연결이 안 되면 여기 있는 것으로 보여 준다
    if (!S || !S.pub) return Promise.resolve([]);
    return srv('GET', '').then(function (r) {
      if (r.on && r.run === S.pub.run && r.rev === S.pub.rev) { S.pub = pubOf(r); save(S); return []; }
      if (r.on) return srv('GET', '?book=1').then(function (f) { return adopt(f, f.run === S.pub.run); });
      delete S.pub; save(S); return [];   // 다른 기기에서 껐다 — 지갑은 그대로
    }).catch(function (e) { if (W.console) console.warn('[모의투자] 서버', e); return []; });
  }
  function shelve() {   // 지금 회차를 지난 회차로 — 한 번도 주문하지 않은 지갑은 남기지 않는다
    load(); var o = JSON.parse(JSON.stringify(S)); if (o.rec.length || o.w.orders.length) o.past.push({ run: o.run, from: o.w.start, to: X.today(), ret: (E.value(o.w, FX).equity / o.w['in'] - 1) * 100 }); else o.run--; return o;
  }
  function oops(e) { toast(e && e.status && e.message ? esc(e.message) : '연결하지 못했습니다.<br>잠시 뒤 다시 눌러 주세요.', 'down_noear'); }
  function press() {   // `내 수익 공개` 스위치
    if (S.pub) return pop('pubOff');
    board().then(function (n) { n.need(function () { srv('GET', '').then(function (r) {
      if (r.on) return pop('carry');
      var used = S.rec.length || S.w.orders.length, ls = K.pubLines; pop('pubOn', function (h) { return h.replace('%L%', function () { return [used ? ls.used : ls.fresh, ls.send, ls.count, ls.why, ls.show].concat(r.before ? [ls.again] : [], [ls.off]).map(function (t) { return K.dot.replace('%T%', t); }).join(''); }); });
    }).catch(oops); }); }, oops);
  }

  /* ───────── 장 시각 · 정산 = settle.js ───────── */
  function fillText(m, day) {   // 체결 시각(한국 시간)
    var d = E.addSessions(m, day, 1), c = E.closeAt(m, d), t = [0, 4, 5].map(function (h) { return new Date(Date.parse(d + 'T' + c + ':00Z') + (m === 'kr' ? -9 : h) * 36e5); }).filter(function (x) { var l = E.local(m, x); return l.d === d && l.t === c; })[0], k = E.local('kr', t), h = +k.t.slice(0, 2), mi = +k.t.slice(3);
    return +k.d.slice(5, 7) + '월 ' + +k.d.slice(8) + '일(' + '일월화수목금토'.charAt(new Date(k.d + 'T00:00:00Z').getUTCDay()) + ') ' + (h < 5 ? '새벽 ' : h < 12 ? '아침 ' : '오후 ') + (h % 12 || 12) + '시' + (mi ? ' ' + mi + '분' : '');
  }

  var FILE = {};
  function bars(m, t) {   // {px: {날: 종가}, dv} — 파일이 아예 없는 종목(404)만 null, 통신이 끊긴 것은 오류로
    var none = 0, us = [(K.pages || 'https://alpha-scope.pages.dev/'), CDN + 'quick-' + m + '/'].map(function (b) { return b + m + '/' + encodeURIComponent(t) + '.json'; });   // 앞이 안 되면 다음 것(hold_kit.js file 과 같은 차례)
    function get(i, err) { if (i === us.length) { if (none === us.length) return null; throw err; } return fetch(us[i]).then(function (r) { if (r.status === 404) none++; if (!r.ok) throw new Error(r.status); return r.json(); }).catch(function (e) { return get(i + 1, e); }); }
    return FILE[m + t] = FILE[m + t] || Promise.resolve(get(0))
      .then(function (d) { return d && E.bars(d); }).catch(function (e) { delete FILE[m + t]; throw e; });
  }
  function rate(top) { var fx = top.fx || {}; Object.keys(fx).sort().forEach(function (d) { FX = fx[d].us || fx[d].kr || FX; }); }   // 마지막 환율
  function settle(top) {   // → 새로 생긴 기록 줄
    rate(top);
    return E.replay(S, top, bars).then(function (r) {
      if (r.w === S.w) return r.fresh;
      var n = JSON.parse(JSON.stringify(S)); n.w = r.w; n.rec = r.rec; n.eq = r.eq; if (!save(n)) throw new Error('저장 공간'); return r.fresh;
    });
  }

  /* 종목 페이지(invest_order.js)에서 정산했으면 체결 안내는 모의투자 화면을 열 때 — 새 기록 줄을 tell 에 두었다가 한 번 꺼낸다 */
  function later(ls) { if (!ls.length) return; load(); var n = JSON.parse(JSON.stringify(S)); n.tell = (n.tell || []).concat(ls); save(n); }
  function told() { load(); var ls = S.tell || []; if (ls.length) { delete S.tell; save(S); } return ls; }
  /* 시작 화면 주소의 from = 보던 종목 페이지 — from(true) 시작할 때 적어 두고, from() 다시 열린 화면에서 그 종목의 매수 창으로 돌아간다(돌아가면 true) */
  function from(put) {
    try {
      if (put) { var u = decodeURIComponent((/[?&]from=([^&]+)/.exec(location.search) || [])[1] || ''); if (/^\/\w[\w\/.-]*\.html$/.test(u)) sessionStorage.setItem('nf-iv-from', u); return; }
      var b = sessionStorage.getItem('nf-iv-from'); if (!b) return false; sessionStorage.removeItem('nf-iv-from'); sessionStorage.setItem('nf-iv-open', 'buy'); location.replace(b); return true;
    } catch (e) { return false; }
  }

  /* 가상 투자자의 공개 파일(bots_public.py)과 같은 꼴 — 화면이 두 쪽을 똑같이 그린다 */
  function file() {
    var w = S.w, v = E.value(w, FX), T = function (x) { return TRADES.indexOf(x.kind) >= 0; }, info = function (m, c) { var r = HD && HD.L[m] && HD.L[m].by[c]; return r ? { n: r.n, lg: r.lg } : {}; };
    function plus(a, b) { Object.keys(b).forEach(function (k) { if (b[k]) a[k] = b[k]; }); return a; }
    var cost = { fee: 0, tax: 0, fx: 0, interest: 0 };
    S.rec.forEach(function (x) { if (T(x)) { cost.fee += (x.fee || 0) * (x.mkt === 'us' ? FX : 1); if (x.mkt === 'kr') cost.tax += x.tax || 0; } if (x.kind === '환전') cost.fx += x.cost || 0; });
    return { start: w.start, seed: w['in'], fx: FX, now: v, cost: cost, tax: w.tax, equity: S.eq.length ? S.eq : [[w.start, v.equity]],
      pos: Object.keys(w.pos).map(function (c) { var p = w.pos[c]; return plus({ t: c, m: p.mkt, qty: p.qty, avg: p.avg, last: p.last, day: p.last_day }, info(p.mkt, c)); }).sort(function (a, b) { return b.qty * b.last * (b.m === 'us' ? FX : 1) - a.qty * a.last * (a.m === 'us' ? FX : 1); }),
      trades: S.rec.filter(T).map(function (x) { return plus(JSON.parse(JSON.stringify(x)), info(x.mkt, x.code)); }), events: S.rec.filter(function (x) { return EVENTS.indexOf(x.kind) >= 0; }) };
  }

  /* ───────── 주문할 수 있는 금액 · 수량 — 기다리는 매수는 종가가 올라도 살 수 있게 넉넉히 묶는다 ───────── */
  function free() {
    var krw = S.w.krw, usd = S.w.usd;
    S.w.orders.forEach(function (o) { if (o.side === 'fx') { if (o.from === 'krw') krw -= o.amt; else usd -= o.amt; } });
    S.w.orders.forEach(function (o) { if (o.side === 'buy') { if (o.mkt === 'us') usd -= o.lk; else krw -= o.lk; } });
    if (usd < 0) { krw += usd * FX * SWAP; usd = 0; } return { krw: Math.max(0, Math.floor(krw)), usd: Math.floor(usd * 100 + 1e-6) / 100 };
  }
  function canBuy(m, c) { var f = free(); return Math.max(0, Math.floor((m === 'us' ? f.usd + f.krw / (FX * SWAP) : f.krw) / (c * LOCK[m] * (1 + FEE[m])))); }
  function canSell(t) { var p = S.w.pos[t]; return p ? S.w.orders.reduce(function (q, o) { return o.side === 'sell' && o.code === t ? q - o.qty : q; }, p.qty) : 0; }
  function push(o) {
    load(); if (!S) return false;   // 다른 창에서 고친 것이 있으면 그 위에
    var n = JSON.parse(JSON.stringify(S)); n.w.seq = n.w.orders.reduce(function (a, x) { return Math.max(a, x.no); }, n.w.seq) + 1; o.no = n.w.seq; o.at = Date.now(); n.w.orders.push(o); return save(n);
  }
  function moved(rev) { if (rev === S.pub.rev + 1) S.pub.rev = rev; }   // 그사이 다른 기기에서 바뀐 것이 있으면 옛 번호로 두어 다음에 열 때 서버 것을 받는다
  function whyNo(b, o) { var i = S.pub.why && o.why ? K.why[o.side].indexOf(o.why) + 1 : 0; if (i) b.why = i; return b; }   // 이유 공개를 켠 회원만 — 고른 이유의 차례(글이 아님). 메모는 보내지 않는다
  function send(o) {   // 주문 → 됐는지. 순위 참가 중이면 서버가 받은 시각 · 번호로
    if (!S.pub) return Promise.resolve(push(o));
    return srv('POST', '/order', o.side === 'fx' ? { side: 'fx', mkt: o.mkt, from: o.from, amt: o.amt } : whyNo({ side: o.side, mkt: o.mkt, code: o.code, qty: o.qty, lk: o.lk }, o)).then(function (r) {
      load(); var n = JSON.parse(JSON.stringify(S)); o.no = r.no; o.at = r.at; o.day = E.tag(o.side === 'fx' ? 'kr' : o.mkt, new Date(r.at)); n.w.orders.push(o);
      if (o.why || o.memo) (n.note = n.note || {})[r.no] = [o.why, o.memo]; var ok = save(n); moved(r.rev); save(S); return ok;
    });
  }
  function drop(no) {
    var o = S.w.orders.filter(function (x) { return x.no === no; })[0]; if (!o || !E.canCancel(o, new Date())) { REDRAW(); return; }
    (S.pub ? srv('DELETE', '/order', { no: no }) : Promise.resolve(null)).then(function (r) { load(); var n = JSON.parse(JSON.stringify(S)); n.w.orders = n.w.orders.filter(function (x) { return x.no !== no; }); save(n); if (r) { moved(r.rev); save(S); } REDRAW(); }).catch(oops);
  }

  /* ───────── 창 ───────── */
  function lock(on) { if (W.nfSheetLock) W.nfSheetLock(on); }
  function num(v) { var x = parseFloat(String(v || '').replace(/[^\d.]/g, '')); return isFinite(x) ? x : 0; }
  function row(a, b, c) { return '<div class="mi-row' + (c ? ' ' + c : '') + '"><span>' + a + '</span><span>' + b + '</span></div>'; }
  function sheet(title, day, body, foot) {
    var o = $('[data-iv-sheet]'), on = !!o; if (o) o.remove(); o = D.createElement('div'); o.className = 'mi-sheet'; o.setAttribute('data-iv-sheet', ''); o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
    o.innerHTML = '<div><div class="mi-top"><b>' + title + '</b>' + (day ? '<span class="mi-day">' + day + '</span>' : '') + '<button type="button" class="mi-x" data-iv-x aria-label="닫기" style="padding:0;">' + K.x + '</button></div><div class="mi-body">' + body + '</div>' + (foot ? '<div class="mi-foot">' + foot + '</div>' : '') + '</div>';
    D.body.appendChild(o); if (!on) lock(true); return o;
  }
  function tipPop(t, body) {   // ? 안내 창 — 테마의 창(.rt-pop)은 글 본문 안의 ? 만 받는다
    var p = D.createElement('div'); p.className = 'rt-pop'; p.innerHTML = '<div class="rt-pop-box" role="dialog" aria-modal="true"><div class="rt-pop-head"><div class="rt-pop-title">' + esc(t) + '</div><button type="button" class="rt-pop-close" aria-label="닫기">×</button></div><div class="rt-pop-body">' + body.split('\n').map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div></div>';
    p.addEventListener('click', function (e) { if (e.target === p || e.target.className === 'rt-pop-close') p.remove(); }); D.body.appendChild(p);
  }
  function shut() { var o = $('[data-iv-sheet]'); if (o) { o.remove(); lock(false); } }
  function chips() { return '<div class="mi-chips">' + [[.1, '10%'], [.25, '25%'], [.5, '50%'], [1, '최대']].map(function (x) { return '<a role="button" tabindex="0" data-iv-chip="' + x[0] + '">' + x[1] + '</a>'; }).join('') + '</div>'; }
  function whenLine(t) { return '<div class="mi-when">' + K.clock + '<span>' + t + ' 그 전까지 ' + (K.cancelAt || '거래 탭') + '에서 취소할 수 있습니다.</span></div>'; }
  function toast(t, c) { var d = D.createElement('div'); d.className = 'cv-toast is-in ta-c is-multi'; d.setAttribute('role', 'status'); d.innerHTML = '<span class="tc"><img src="' + K.stk + 'c_' + (c || 'up_buy') + '.webp" alt="" width="80" height="80" style="width:80px;height:80px;"></span><span class="tt">' + t + '</span>'; D.body.appendChild(d); setTimeout(function () { d.remove(); }, 2000); }

  function said() { try { var t = sessionStorage.getItem('nf-iv-said'); sessionStorage.removeItem('nf-iv-said'); if (t) toast(t); } catch (e) {} }

  function find() {   // 종목 고르기 — 빈칸이면 보유 종목, 그다음 시가총액 큰 순
    var o = sheet('종목 찾기', '', '<input class="mi-inp" data-iv-find aria-label="종목 이름 · 코드" autocomplete="off" placeholder="종목 이름 · 코드"><div data-iv-hits style="margin:8px 0;min-height:46vh;"></div>'), i = $('[data-iv-find]', o), box = $('[data-iv-hits]', o);
    function show() {
      if (!box.isConnected) return; var q = i.value.trim(), xs = q ? HD.search(q, NAMES) : Object.keys(S.w.pos).map(function (c) { return { m: S.w.pos[c].mkt, t: c }; }).concat(HD.order().reduce(function (a, m) { return a.concat(Object.keys((HD.L[m] || { by: {} }).by).map(function (t) { return { m: m, t: t }; }).filter(function (x) { return !S.w.pos[x.t]; }).sort(function (a, b) { return (HD.L[m].by[b.t].c || 0) - (HD.L[m].by[a.t].c || 0); }).slice(0, 10)); }, []));
      xs = xs.filter(function (x) { return HD.L[x.m] && !HD.L[x.m].etf[x.t]; }).slice(0, 40);
      box.innerHTML = xs.length ? xs.map(HD.hit).join('') : '<p style="' + K.small + 'padding:12px 0;margin:0;">' + (HD.L.us || HD.L.kr ? '찾는 종목이 없습니다.' : '종목 목록을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.') + '</p>';
    }
    i.addEventListener('input', show); Promise.all(['us', 'kr'].map(function (m) { return HD.list(m).catch(function () {}); })).then(show); names().then(show);
  }
  var NAMES = null; function names() { return NAMES || !W.ASSearch || !W.ASSearch.loadNames ? Promise.resolve() : W.ASSearch.loadNames().then(function (d) { NAMES = d; }, function () {}); }

  function order(m, t, side) {
    var r = HD.L[m].by[t], c = r.p, p = S.w.pos[t], max = { buy: canBuy(m, c), sell: canSell(t) }, day = E.tag(m), f = free(), why = '';
    var px = m === 'us' ? '<span style="font-size:15px;color:#111;">$</span><span style="font-size:17px;color:#111;">' + X.n2(c) + '</span>' : '<span style="font-size:17px;color:#111;">' + n0(c) + '</span><span style="font-size:15px;"> 원</span>', bought = S.rec.filter(function (x) { return x.kind === '매수' && x.code === t && x.memo; }).pop();
    var o = sheet(esc(r.n) + ' · 모의투자', HD.closeDay(m, HD.L[m].d).replace(' ', m === 'us' ? ' 새벽 ' : ' '), '<div class="mi-seg"><a role="button" tabindex="0" data-iv-side="buy">매수</a><a role="button" tabindex="0" data-iv-side="sell">매도</a></div><div data-iv-form></div>', '<button type="button" class="mi-go" data-iv-go></button>'), form = $('[data-iv-form]', o), go = $('[data-iv-go]', o);
    function draw() {
      o.setAttribute('data-side', side); why = ''; ['buy', 'sell'].forEach(function (s) { $('[data-iv-side="' + s + '"]', o).className = s === side ? 'on-' + s : ''; });
      var buy = side === 'buy', wait = p ? p.qty - max.sell : 0;
      form.innerHTML = '<div class="mi-rows mi-card"><div class="mi-row mi-price"><span class="nm">' + X.logo(t, r.lg, 22, 0) + '<b>' + esc(r.n) + '</b><span style="font-size:14px;color:#111;">' + (buy ? '매수가' : '매도가') + '</span></span><span><b style="color:#111;">' + px + '</b></span></div><div class="mi-grp">' +
        (buy ? row('주문 가능', m === 'us' ? (f.usd ? money('us', f.usd) + ' + ' : '') + '원화 ' + wonH(f.krw, 15, 1) : wonH(f.krw, 15, 1)) + row('구매 가능 수량', '최대 ' + n0(max.buy) + '주')
          : row('보유', p ? n0(p.qty) + '주 · 평균 ' + (m === 'us' ? money('us', p.avg) : wonH(p.avg, 15, 1)) : '없음') + (wait ? row('매도예정', n0(wait) + '주') : '') + row('판매 가능 수량', n0(max.sell) + '주')) + '</div></div>' +
        '<label class="mi-lab" for="iv-q">수량 (주)</label><input class="mi-inp" id="iv-q" data-iv-q inputmode="numeric" autocomplete="off">' + chips() + '<div class="mi-rows mi-calc"><div data-iv-calc></div>' + whenLine(fillText(m, day) + ', ' + (m === 'us' ? '미국 ' : '') + '장 마감 종가로 체결됩니다.') + '</div>' +
        (!buy && bought ? '<div class="mi-why"><b>' + X.md(bought.day) + ' 매수할 때 적은 이유</b><br>“' + esc(bought.memo) + '”</div>' : '') +
        '<span class="mi-lab">' + (buy ? '매수' : '매도') + ' 이유 (선택)</span><div class="mi-whys">' + K.why[side].map(function (x) { return '<a role="button" tabindex="0" aria-pressed="false" data-iv-why>' + esc(x) + '</a>'; }).join('') + '</div>' +
        '<label class="mi-lab" for="iv-memo">' + (buy ? '매수 이유 메모 (선택 · 본인만 봄 · 매도할 때 다시 보여 드립니다)' : '매도 이유 메모 (선택 · 본인만 봄)') + '</label><input class="mi-inp" id="iv-memo" data-iv-memo placeholder="' + (buy ? '예: 다음 실적 발표 전까지 들고 간다' : '예: 적어 둔 이유가 더는 맞지 않는다') + '" style="font-size:16px;margin:0 0 12px;" maxlength="100" autocomplete="off">';
      go.textContent = buy ? '매수 주문' : '매도 주문'; go.style.background = buy ? K.up : K.down; calc();
    }
    function qn() { return Math.floor(num($('[data-iv-q]', o).value)); }
    function calc() {
      var q = qn(), a = q * c, fe = a * FEE[m], h, tx, g, lk = a * LOCK[m] * (1 + FEE[m]), M = function (v) { return m === 'us' ? money('us', v) : wonH(v, 15); }, rate = '수수료 ' + (FEE[m] * 100).toFixed(m === 'us' ? 2 : 3) + '%' + K.orderTip;
      if (q > max[side]) h = row('수량이 많습니다', '최대 ' + n0(max[side]) + '주');
      else if (side === 'buy') h = row('예상 금액 (마지막 종가 기준)', M(a)) + row(rate, M(fe)) + row('주문에 필요한 금액 (종가 +' + Math.round((LOCK[m] - 1) * 100) + '% 여유)', M(lk), 'sum') + (m === 'us' ? row('원화에서 자동 환전', lk > f.usd ? '약 ' + wonH((lk - f.usd) * FX * SWAP, 15) : '없음 (달러로 충분)') : '');
      else { tx = m === 'kr' ? a * K.rate.tax : 0; g = p ? (c - p.avg) * q - fe - tx : 0; h = row('예상 금액 (마지막 종가 기준)', M(a)) + row(rate, '− ' + M(fe)) + (m === 'kr' ? row('증권거래세 0.20%', '− ' + M(tx)) : '') + row('받을 금액 (예상)', M(a - fe - tx), 'sum') + row('손익 (예상)', '<span style="color:' + (g >= 0 ? K.up : K.down) + ';">' + (g >= 0 ? '+' : '−') + M(Math.abs(g)) + '</span>') + (m === 'us' ? row('SEC 수수료', '없음 (키움 기준)') + row('양도세', '올해 판 이익 · 손실에 더해져 내년 5월 22%') : ''); }
      $('[data-iv-calc]', o).innerHTML = h; var bad = !(q > 0) || q > max[side]; go.disabled = bad; go.style.opacity = bad ? .4 : 1;
    }
    o.addEventListener('input', function (e) { if (e.target.hasAttribute('data-iv-q')) { var v = e.target.value.replace(/\D/g, ''); e.target.value = v ? n0(+v) : ''; calc(); } });
    o.addEventListener('click', function (e) {
      var i = e.target.closest('[data-tip]'); if (i) return tipPop('수수료 · 유의 사항', i.getAttribute('data-tip'));
      var b = e.target.closest('[data-iv-side],[data-iv-chip],[data-iv-why],[data-iv-go]'); if (!b) return;
      if (b.hasAttribute('data-iv-side')) { side = b.getAttribute('data-iv-side'); draw(); return; }
      if (b.hasAttribute('data-iv-chip')) { $('[data-iv-q]', o).value = n0(Math.floor(max[side] * b.getAttribute('data-iv-chip'))); calc(); return; }
      if (b.hasAttribute('data-iv-why')) { var on = b.getAttribute('aria-pressed') !== 'true'; [].forEach.call(o.querySelectorAll('[data-iv-why]'), function (x) { x.setAttribute('aria-pressed', String(on && x === b)); }); why = on ? b.textContent : ''; return; }
      var q = qn(); load(); max = { buy: canBuy(m, c), sell: canSell(t) }; if (!(q > 0) || q > max[side]) { calc(); return; }
      var x = { side: side, mkt: m, code: t, qty: q, day: E.tag(m), why: why, memo: $('[data-iv-memo]', o).value.trim() }; if (side === 'buy') x.lk = Math.ceil(q * c * LOCK[m] * (1 + FEE[m]) * 100) / 100;
      go.disabled = true; send(x).then(function (ok) {
        var t = ok ? esc(r.n) + ' ' + n0(q) + '주<br>' + (x.side === 'buy' ? '매수' : '매도') + ' 주문을 접수했습니다.' : '저장 공간이 모자라<br>주문하지 못했습니다.'; shut(); REDRAW();
        if (ok && DONE) { try { sessionStorage.setItem('nf-iv-said', t); } catch (e) {} DONE(); } else toast(t);   // 종목 페이지에서 한 주문 = 모의투자 화면으로 가서 알림(said)
      }).catch(function (e) { go.disabled = false; oops(e); });
    });
    draw();
  }

  function swap(from) {   // 환전 — 다음 정산 환율, 환전 비용 1%
    var kr = from === 'krw', m = kr ? 'kr' : 'us', f = free()[from], o = sheet(kr ? K.fxLab.krw : K.fxLab.usd, '', '<div class="mi-rows">' + row(kr ? '환전 가능 원화' : '환전 가능 달러', money2(from, f), 'sum') + '</div>' +
      '<label class="mi-lab" for="iv-a">' + (kr ? '환전할 원화' : '환전할 달러') + '</label><input class="mi-inp" id="iv-a" data-iv-a inputmode="' + (kr ? 'numeric' : 'decimal') + '" autocomplete="off">' + chips() + '<div class="mi-rows mi-calc"><div data-iv-calc></div>' + whenLine('다음 장 마감 뒤 환율로 환전됩니다.') + '</div>', '<button type="button" class="mi-go" data-iv-go style="background:#fff;border:1px solid #111;color:#111;">환전하기</button>'), i = $('[data-iv-a]', o), go = $('[data-iv-go]', o);
    function money2(k, v) { return k === 'krw' ? wonH(v, 15) : money('us', v); }
    function val() { var v = num(i.value); return kr ? Math.floor(v) : Math.floor(v * 100 + 1e-6) / 100; }
    function calc() { var v = val(), bad = !(v > 0) || v > f; $('[data-iv-calc]', o).innerHTML = v > f ? row('환전 가능 금액보다 많습니다', '최대 ' + money2(from, f)) : row('1달러 (마지막 환율)', wonH(FX, 15)) + row('환전 비용 1%', '') + row('받을 ' + (kr ? '달러' : '원화') + ' (예상)', kr ? money('us', v / (FX * SWAP)) : wonH(v * FX * (1 - K.rate.fx), 15), 'sum'); go.disabled = bad; go.style.opacity = bad ? .4 : 1; }
    i.addEventListener('input', function () { if (kr) { var v = i.value.replace(/\D/g, ''); i.value = v ? n0(+v) : ''; } else i.value = i.value.replace(/[^\d.]/g, ''); calc(); });
    o.addEventListener('click', function (e) { var b = e.target.closest('[data-iv-chip],[data-iv-go]'); if (!b) return; if (b.hasAttribute('data-iv-chip')) { var v = f * b.getAttribute('data-iv-chip'); i.value = kr ? n0(Math.floor(v)) : (Math.floor(v * 100 + 1e-6) / 100).toFixed(2); calc(); return; }
      var a = val(); load(); if (!(a > 0) || a > free()[from]) { f = free()[from]; calc(); return; } go.disabled = true; send({ side: 'fx', mkt: m, from: from, amt: a, day: E.tag('kr') }).then(function (ok) { shut(); toast(ok ? '환전을 접수했습니다.' : '저장 공간이 모자라<br>접수하지 못했습니다.'); REDRAW(); }).catch(function (e) { go.disabled = false; oops(e); }); }); calc();
  }

  /* 거래 탭 맨 위 = 미체결. m = us · kr(그 시장 주문) · fx(환전)만, 없으면 전부 */
  function pending(m) {
    var xs = S.w.orders.filter(function (o) { return !m || (o.side === 'fx' ? 'fx' : o.mkt) === m; }); if (!xs.length) return '';
    return '<div style="margin:16px 0 8px;padding:0 6px;">' + K.h + '미체결 ' + xs.length + '건</span></div>' + X.cards(xs.map(function (o, i) {
      var fx = o.side === 'fx', r = !fx && HD.L[o.mkt] && HD.L[o.mkt].by[o.code] || {};
      return '<span style="' + K.row + (i ? K.sep : '') + '"><span style="display:block;min-width:0;flex:1 1 auto;"><span style="display:flex;align-items:center;gap:6px;margin-bottom:8px;' + K.small + 'white-space:nowrap;">' + X.rtag(fx ? '환전' : o.side === 'buy' ? '매수예정' : '매도예정', true) + '<span style="min-width:0;white-space:normal;word-break:keep-all;">' + (fx ? '다음 장 마감 뒤' : n0(o.qty) + '주 · ' + fillText(o.mkt, o.day)) + '</span></span>' +
        '<span style="display:flex;align-items:center;gap:8px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + (fx ? (o.from === 'krw' ? wonH(o.amt, 16) + ' → 달러' : money('us', o.amt) + ' → 원화') : X.logo(o.code, r.lg, 24, 0) + '<span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(r.n || o.code) + '</span>') + '</span></span>' + (E.canCancel(o, new Date()) ? '<button type="button" data-iv-cancel="' + o.no + '" style="' + K.whiteBtn + 'flex:none;margin-left:8px;font-family:inherit;font-size:14px;padding:6px 12px;">취소</button>' : '') + '</span>';
    }).join(''));
  }
  function pubCard() { return K.pub ? (S.pub ? K.swOn + (S.pub.open ? K.repOn + (S.pub.why ? K.whyOn : K.whyOff) : K.repOff) : K.swOff) : ''; }
  function openSet(open, why) { srv('PUT', '/open', { open: open, why: why }).then(function (r) { load(); S.pub = pubOf(r); save(S); REDRAW(); }).catch(oops); }   // 성적표 공개 · 이유 공개
  function off() { return X.flag('as-invest-off'); }   // `모의투자 켜기`를 껐나 — 종목 페이지의 매수 · 매도 줄(invest_bar.js)과 하단 메뉴 칸(테마)이 숨는다. 지갑은 그대로
  function again() { var y = X.today().slice(0, 4), left = S.pub ? S.pub.left : 2 - (S.re[y] || 0); return { y: y, left: left }; }
  function setting() {
    var a = again(); return (off() ? K.swNo : K.swYes) + pubCard() + X.cards('<span style="' + K.row + 'white-space:normal;"><span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;color:#111;">다시 시작</span><span style="display:block;' + K.small + '">10억원으로 돌아가고, 지금 회차 기록은 남습니다. 해마다 2번 · 올해 ' + a.left + '번 남았습니다.</span></span>' +
      (a.left > 0 ? '<button type="button" data-iv-reset style="' + K.danger + 'flex:none;font-family:inherit;padding:6px 12px;font-size:14px;line-height:20px;">다시 시작</button>' : '') + '</span>' +
      S.past.map(function (p) { return '<span style="' + K.row + K.sep + '"><span style="font-size:16px;line-height:24px;color:#111;">' + p.run + '회차<span style="display:block;' + K.small + '">' + p.from.replace(/-/g, '.') + ' ~ ' + p.to.replace(/-/g, '.') + '</span></span><span style="font-size:16px;line-height:24px;">' + X.ud(p.ret, Math.abs(p.ret).toFixed(1) + '%', 16) + '</span></span>'; }).reverse().join(''));
  }
  function pop(k, fill) { var d = D.createElement('div'), p; d.innerHTML = fill ? fill(K.pops[k]) : K.pops[k]; p = $('[data-mi-pop]', d); D.body.appendChild(p); p.hidden = false; lock(true); p.addEventListener('click', function (e) { var b = e.target.closest('[data-mi-close]'); if (e.target !== p && !b) return; p.remove(); lock(false); if (b && b.classList.contains('cv-tyes')) YES[k](); }); }
  var YES = {
    reset: function () {
      load(); var a = again(), o = shelve(); if (a.left < 1) return; o.re[a.y] = (o.re[a.y] || 0) + 1;
      (S.pub ? srv('POST', '/again', {}) : Promise.resolve(null)).then(function (r) { if (begin(o, r)) location.reload(); }).catch(oops);
    },
    repOn: function () { openSet(true, false); },
    pubOn: function () { srv('PUT', '', {}).then(function (r) { if (begin(shelve(), r)) location.reload(); }).catch(oops); },
    carry: function () { srv('GET', '?book=1').then(function (r) { if (!begin(shelve(), r)) throw 0; adopt(r); location.reload(); }).catch(oops); },
    pubOff: function () { srv('DELETE', '').then(function () { load(); delete S.pub; if (save(S)) location.reload(); }).catch(oops); },
    fill: function () { var t = [].filter.call(D.querySelectorAll('.rt-tab'), function (b) { return b.textContent.trim() === '거래'; })[0]; if (t) t.click(); }
  };
  function filled(ls) {   // 정산 뒤 처음 열었을 때 한 번 — 체결 · 취소
    var xs = ls.filter(function (x) { return x.kind === '매수' || x.kind === '매도' || x.kind === '취소'; }), ok = xs.filter(function (x) { return x.kind !== '취소'; }).length; if (!xs.length) return;
    var li = xs.slice(0, 8).map(function (x) { var r = HD.L[x.mkt] && HD.L[x.mkt].by[x.code]; return K.dot.replace('%T%', function () { return '<b>' + esc(r ? r.n : x.code) + '</b> ' + n0(x.qty) + '주 ' + (x.kind === '취소' ? '취소 · ' + esc(x.why) : '<b style="color:' + (x.kind === '매수' ? K.up : K.down) + ';">' + x.kind + '</b> ' + (x.mkt === 'us' ? money('us', x.px) : n0(x.px) + '원') + (x.part ? ' · 금액이 모자라 나머지는 취소' : '')); }); }).join('') + (xs.length > 8 ? K.dot.replace('%T%', '그 밖에 ' + (xs.length - 8) + '건') : '');
    pop('fill', function (h) { return h.replace('%T%', ok ? '모의투자 주문 ' + ok + '건이<br>체결됐어요' : '주문이<br>체결되지 않았어요').replace('%C%', ok ? 'up_buy' : 'down_noear').replace('%L%', function () { return li; }); });
  }
  D.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-iv-open],[data-iv-x],[data-pick],[data-iv-cancel],[data-iv-reset],[data-iv-fx],[data-iv-pub],[data-iv-rep],[data-iv-whyp],[data-iv-off],[data-iv-sheet]'); if (!b || !S) return;
    if (b.hasAttribute('data-iv-pub')) return press();
    if (b.hasAttribute('data-iv-rep')) return S.pub && (S.pub.open ? openSet(false, false) : pop('repOn'));
    if (b.hasAttribute('data-iv-whyp')) return S.pub && S.pub.open && openSet(true, !S.pub.why);
    if (!HD) return;
    if (b.hasAttribute('data-iv-off')) { try { if (off()) localStorage.removeItem('as-invest-off'); else localStorage.setItem('as-invest-off', '1'); } catch (x) {} W.dispatchEvent(new Event('nf-invest-off')); REDRAW(); return; }
    if (b.hasAttribute('data-iv-sheet')) { if (e.target === b) shut(); return; }
    if (b.hasAttribute('data-iv-x')) return shut();
    if (b.hasAttribute('data-iv-open')) return find();
    if (b.hasAttribute('data-iv-fx')) return swap(b.getAttribute('data-iv-fx'));
    if (b.hasAttribute('data-iv-reset')) return pop('reset');
    if (b.hasAttribute('data-pick')) { var k = b.getAttribute('data-pick'); return order(k.slice(0, 2), k.slice(2), canSell(k.slice(2)) > 0 && !canBuy(k.slice(0, 2), HD.L[k.slice(0, 2)].by[k.slice(2)].p) ? 'sell' : 'buy'); }
    drop(+b.getAttribute('data-iv-cancel')); REDRAW();
  });
  D.addEventListener('keydown', function (e) { if (e.key === 'Escape') shut(); });
  return { load: load, begin: begin, sync: sync, rate: rate, pub: function () { return S && S.pub; }, pubCard: pubCard, waitDay: function () { return E.plus(S.pub.start, 30); }, settle: settle, later: later, told: told, from: from, order: order, canSell: canSell, oops: oops, file: file, pending: pending, setting: setting, filled: filled, said: said, use: function (h, f, done) { HD = h; REDRAW = f; DONE = done; }, fillText: fillText };
};
