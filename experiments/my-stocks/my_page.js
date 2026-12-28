/* MY 페이지 /p/my.html — 화면 확정본 = mock_my_page.py · mock_my_stocks.py, 게시 = publish_my_page.py(디자인 조각을 window.NF_MY_K 로 넣어 줌).
   한 페이지가 주소 끝 ?v= 로 일곱 화면: (없음) MY · edit 보유 종목 편집 · trade 거래(추가 매수 · 매도) · set 설정 · move 다른 기기로 옮기기 · news 보유 종목 뉴스 · alert 알림(이번 주 주요 일정).
   저장 = 이 브라우저 localStorage `as-holdings` 하나(서버 0). 옮길 때만 api.newfact.app /v1/transfer 에 사본 하나(10일).
     { v:1, h:[{m,t,q,a,g,s,u}], log:[{i,d,k,m,t,q,p,rq,ra,fx,w,n}], cash:{k,d}|null, fx:{날짜:원/달러} }
       h   = 지금 보유(시장 · 코드 · 수량 · 평균 매수가 · 목표가 · 손절가 · 고친 때)
       log = 고친 기록 — k: new 처음 적음 · buy 추가 매수 · sell 매도 · set 직접 수정 · del 삭제, rq · ra = 그 뒤 수량 · 평균. 자산 흐름 · 거래 · 수익 · 투자 분석이 여기서 센다
   자료 = 이미 공개한 파일만: <시장>/_lists.json(종가) · <시장>/<코드>.json(일봉 · 200일선 · 실적일 · 배당) · bench.json(지수) · gh-pages kr.json(환율) · schedule.json(주요 일정). */
(function () {
  'use strict';
  var R = document.getElementById('nf-my'), K = window.NF_MY_K, NC = window.NFCandle;   // NC = 봉차트 파일(candle_chart.js)이 내놓는 봉 자료 · 작은 봉차트 함수
  if (!R || !K || !NC) return;
  var D = document, W = window, UP = K.up, DN = K.down, NOTE = '#6B7280', HERE = '/p/my.html';
  var sp = new URLSearchParams(location.search), V = sp.get('v') || '';
  if (!/^(edit|trade|set|move|news|alert)$/.test(V) || (V === 'move' && !K.move)) V = '';
  if (K.here) HERE = K.here;
  function url(v, more) { return HERE + (v ? '?v=' + v + (more || '') : ''); }
  var HKEY = 'as-holdings', HMAX = 30, API = 'https://api.newfact.app';

  /* ───────── 공용 ───────── */
  var X = W.NFKit(K), esc = X.esc, md = X.md, n0 = X.n0, n2 = X.n2, money = X.money, wonH = X.wonH, ud = X.ud, pctS = X.pctS, cards = X.cards, today = X.today, until = X.until, qty = X.qty, r1 = X.r1, flag = X.flag, tip = X.tip, small = X.small, sw = X.sw;   // page_kit.js
  function $(s, r) { return (r || D).querySelector(s); }
  function $$(s, r) { return [].slice.call((r || D).querySelectorAll(s)); }
  function num(v) { var x = parseFloat(String(v || '').replace(/[,\s$원주]/g, '')); return isFinite(x) ? x : 0; }
  function moneyH(m, v, px) { return m === 'us' ? '$' + n2(v) : wonH(v, px); }
  function toast(t) { var o = $('.sl-toast'); if (o) o.remove(); var d = D.createElement('div'); d.className = 'sl-toast'; d.setAttribute('role', 'status'); d.innerHTML = '<span>' + esc(t) + '</span>'; D.body.appendChild(d); setTimeout(function () { d.remove(); }, 2600); }
  function pill(k, t) { return K.pill[k].replace('%T%', esc(t)); }
  function lock(on) { if (W.nfSheetLock) W.nfSheetLock(on); }
  /* 저장 알림창 — 캐릭터 + 알릴 말 + `확인`. 닫으면 after 를 한 번 부른다(다음 화면으로 넘기기). 쓰던 입력 칸은 놓아 자판을 내린다 */
  var AFTER = null;
  function say(t, after) {
    var p = $('[data-mi-pop="saved"]'), d = D.createElement('div'); if (p) { p.remove(); lock(false); }
    if (D.activeElement && D.activeElement.blur) D.activeElement.blur();
    d.innerHTML = K.pops.saved.replace('%T%', function () { return esc(t); }); p = $('[data-mi-pop]', d); D.body.appendChild(p); p.hidden = false; lock(true); AFTER = after || null;
  }
  /* 입력 칸 단위(data-u) — won = 쓰는 동안 천 단위 쉼표 · 다 쓰면 끝에 `원`, usd = 다 쓰면 앞에 `$`, qty = 다 쓰면 끝에 `주`, px = 추가 창 가격(고른 종목의 나라를 따름).
     칸을 다시 누르면 단위를 떼고 숫자만 남긴다. 값을 읽을 때는 num() 이 단위 · 쉼표를 뗀다 */
  function unitOf(i) { var u = i.getAttribute('data-u'), l; if (u === 'px') { l = i.closest('[data-line]'); u = l && l._x ? (l._x.m === 'us' ? 'usd' : 'won') : ''; } return u; }
  function bare(i) {
    var s = i.value.replace(/[^\d.]/g, ''), k = s.indexOf('.'), a = (k < 0 ? s : s.slice(0, k)).replace(/^0+(?=\d)/, ''), b = k < 0 || unitOf(i) === 'won' ? '' : '.' + s.slice(k + 1).replace(/\./g, '');
    return a.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + b;
  }
  function unitOn(i) { var u = unitOf(i), v = bare(i).replace(/\.$/, ''); i.value = !v || !u ? v : u === 'usd' ? '$' + v : v + (u === 'won' ? '원' : '주'); }
  function unitLive(i) {   // 쓰는 동안 쉼표 — 커서는 앞에 있던 숫자 개수만큼의 자리로
    var c = i.selectionStart, n = c == null ? -1 : i.value.slice(0, c).replace(/[^\d.]/g, '').length, v = bare(i), p = 0; if (v === i.value) return; i.value = v; if (n < 0) return;
    for (; n > 0 && p < v.length; p++) if (/[\d.]/.test(v.charAt(p))) n--;
    try { i.setSelectionRange(p, p); } catch (e) {}
  }
  function units(r) { $$('input[data-u]', r).forEach(function (i) { if (i !== D.activeElement) unitOn(i); }); }
  function dots(xs) { return xs.map(function (t) { return K.dot.replace('%T%', t); }).join(''); }

  /* ───────── 저장 ───────── */
  function load() {
    var o = null; try { o = JSON.parse(localStorage.getItem(HKEY) || 'null'); } catch (e) {}
    return clean(o);
  }
  function clean(o) {
    if (!o || typeof o !== 'object' || Array.isArray(o)) o = {};
    var ok = function (x) { return x && (x.m === 'us' || x.m === 'kr') && /^[A-Za-z0-9.\-]{1,12}$/.test(x.t); };
    return { v: 1,
      h: (Array.isArray(o.h) ? o.h : []).filter(function (x) { return ok(x) && x.q > 0 && x.a > 0; }).slice(0, HMAX),
      log: (Array.isArray(o.log) ? o.log : []).filter(function (x) { return ok(x) && /^\d{4}-\d\d-\d\d$/.test(x.d); }),
      cash: o.cash && typeof o.cash === 'object' ? { k: Math.max(0, +o.cash.k || 0), d: Math.max(0, +o.cash.d || 0) } : cashFrom((Array.isArray(o.log) ? o.log : []).filter(ok)),
      fx: o.fx && typeof o.fx === 'object' ? o.fx : {} };
  }
  var H = load();
  function save() {
    try { localStorage.setItem(HKEY, JSON.stringify(H)); } catch (e) { toast('저장 공간이 모자라 저장하지 못했습니다'); return false; }
    try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) {}
    return true;
  }
  function find(m, t) { return H.h.filter(function (x) { return x.m === m && x.t === t; })[0]; }
  function note(k, x, o) {
    H.log.push({ i: Date.now().toString(36) + Math.random().toString(36).slice(2, 5), d: today(), k: k, m: x.m, t: x.t, q: o.q || 0, p: o.p || 0, pa: o.pa || 0, rq: o.rq, ra: o.ra, fx: x.m === 'us' ? (HD.fx() || lastFx()) : 0, w: o.w || '', n: (o.n || '').slice(0, 200) });
  }
  /* 현금 = 매도하면 더하고 추가 매수하면 뺀다(원화 · 달러 따로, 0 아래로는 안 내려감). 현금을 적은 적이 없으면 첫 매도 금액부터 센다 — 매도 전의 매수는 뺄 현금이 없어 그대로 */
  function cashAdd(c, m, v) { if (!c && v <= 0) return null; c = c || { k: 0, d: 0 }; var k = m === 'us' ? 'd' : 'k'; c[k] = Math.max(0, Math.round((c[k] + v) * 100) / 100); return c; }
  function cashMove(m, v) { H.cash = cashAdd(H.cash, m, v); }
  function cashFrom(log) { return log.reduce(function (c, x) { return x.k === 'sell' || x.k === 'buy' ? cashAdd(c, x.m, (x.k === 'sell' ? 1 : -1) * (+x.q || 0) * (+x.p || 0)) : c; }, null); }   // 현금을 적기 전에 남긴 매도 · 매수 기록에서
  function buyMore(x, q, p, why, memo) {
    var pa = x.a, nq = x.q + q; x.a = (x.q * x.a + q * p) / nq; x.q = nq; x.u = Date.now();
    note('buy', x, { q: q, p: p, pa: pa, rq: x.q, ra: x.a, w: why, n: memo }); cashMove(x.m, -q * p);
  }

  /* ───────── 보유 종목 화면 한 벌 = hold_kit.js (모의투자와 함께 씀). 이 화면에만 있는 것(알림 · 편집 · 저장)을 넘긴다 ───────── */
  var ADD = K.addLink.replace('보유 종목 추가', '보유 자산 추가');   // 누르면 올라오는 창 = `보유 종목 추가 | 현금 추가` 탭
  var HD = W.NFHold(K, X, NC, R, { gk: 'as-my-grand', redraw: function () { pane(); }, alerts: function (x) { return shown(x); }, bell: function (m) { return bell(m); }, bellOn: function (m) { return favOpen(m); }, top: function (m) { return favOpen(m) ? topBox(m) : ''; }, basis: basis, addLink: ADD,
    edit: function (m) { return '<a href="' + url('trade') + '#tab-' + encodeURIComponent(m === 'us' ? '미국 종목' : '한국 종목') + '" data-my-trade style="' + K.iconBtn + 'width:auto;padding:0 12px;font:inherit;font-size:14px;line-height:20px;font-weight:700;white-space:nowrap;text-decoration:none;">거래</a><a href="' + url('edit') + '" aria-label="보유 종목 편집" title="보유 종목 편집" style="' + K.iconBtn + 'text-decoration:none;">' + K.icon.edit + '</a>'; },   // 종가 날짜 뒤 = 거래(보던 시장 탭으로) · 연필
    fxDay: function (d, v) { if (H.h.length && H.fx[d] !== v) { H.fx[d] = v; save(); } } });
  HD.use(H);
  var L = HD.L, F = HD.F, B = HD.B, list = HD.list, stock = HD.stock, bench = HD.bench, fxLoad = HD.fxLoad, lastFx = HD.lastFx, fxAt = HD.fxAt, posAt = HD.posAt, mkts = HD.mkts, homeM = HD.homeM, order = HD.order, row = HD.row, name = HD.name, href = HD.href, krw = HD.krw,
    allStocks = HD.allStocks, logo = HD.logo, left = HD.left, sells = HD.sells, line = HD.line, toEnd = HD.toEnd, dayMove = HD.dayMove, dshow = HD.dshow;
  function basis(FX) {   // 종목 줄 아래 안내
    return tip(['· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.', '· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다.', '· 수수료 · 세금 : 반영하지 않습니다.',
      '· 미국 종목 : 금액은 현재 환율(1달러 ' + n0(FX) + '원)로 원화로 바꾸고, 수익률은 달러 그대로 계산합니다.', '· 저장 위치 : 이 브라우저에만 저장합니다. 방문 기록을 지우면 함께 지워집니다.',
      K.move ? '· 다른 기기로 옮기기 : 보낸 내용만 10일 동안 보관하고, 받으면 바로 지웁니다. 운영자는 열람하지 않습니다.' : '', '· 추천 없음 : 공개 페이지의 정보를 보유 종목만 모아 보여 드립니다. 종목 추천이나 매매 판단을 드리지 않습니다.'].filter(Boolean).join('\n')) +
      '<span style="white-space:nowrap;">추세 200일 평균선</span>';
  }

  /* ───────── 뼈대 — 테마 탭 장치보다 먼저 넣는다(탭은 테마가 h2 로 만든다) ───────── */
  var WAIT = '<p style="font-size:15px;line-height:24px;color:' + NOTE + ';margin:12px 0;padding-left:6px;">불러오는 중…</p>';
  var FAV = W.NFFav && W.NF_FAV_K ? W.NFFav(W.NF_FAV_K) : null;   // 관심 투자자(invest_fav.js) — `관심투자자` 탭 · 알림 칸의 글 줄
  function tab(n, id, h) { return '<h2 data-tab="' + n + '">' + n + '</h2><div id="' + id + '">' + (h == null ? WAIT : h) + '</div>'; }
  var HEADS = { edit: '보유 종목 편집', trade: '거래', set: '설정', move: '다른 기기로 옮기기', news: '내 보유 종목 뉴스', alert: '알림' };
  function skeleton() {
    var lead = '<span data-lead="1" hidden></span>' + (V ? '<span data-head-title="' + HEADS[V] + '" data-title-back="' + url(V === 'move' ? 'set' : '') + '" hidden></span>' : '');
    if (V === 'trade' && !H.h.length) return lead + small('적어 둔 종목이 없습니다.', 'padding:20px 0;text-align:center;');
    if (V === 'edit' || V === 'trade') return lead + order().filter(function (m) { return H.h.some(function (x) { return x.m === m; }); }).map(function (m) { return tab(m === 'us' ? '미국 종목' : '한국 종목', 'my-ed-' + m); }).join('') + (V === 'edit' ? tab('보유 현금', 'my-cash') : '');
    if (V === 'news') return lead + tab('뉴스', 'my-news') + tab('일정', 'my-sched');
    if (V) return lead + '<div id="my-' + V + '"></div>';
    return lead + tab('보유종목', 'my-hold', H.h.length ? null : K.hero) + '<div id="as-lists"></div><span class="sl-title-day" hidden></span>' + tab('관심종목', 'sl-watch') + (FAV ? tab('관심투자자', 'my-fav', '') : '') +   // 탭 차례 = 보유종목 · 관심종목 · 관심투자자 · 투자분석 · 내가 쓴 글
      (H.log.filter(function (x) { return x.k === 'buy' || x.k === 'sell'; }).length >= 3 ? tab('투자분석', 'my-report') : '') + tab('내가 쓴 글', 'my-posts');   // 투자분석 탭 = 추가 매수 · 매도를 합쳐 3번 이상 적은 뒤에만(12-27 사용자: 조건이 안 되면 탭을 보이지 않는다)
  }
  R.innerHTML = skeleton();
  if (FAV && !V) { FAV.hold = K; FAV.changed = function () { pane(); }; FAV.list($('#my-fav')); FAV.prime().then(function () { pane(); }); }   // 담아 둔 사람의 거래를 받은 뒤 종 · 알림 칸을 다시 그린다

  /* ───────── 종목 줄 · 알림 ───────── */
  function dday(d) { return Math.round((Date.parse(d) - Date.parse(today())) / 864e5); }
  function earn(x) { var e = (F[x.m + x.t] || {}).earn; return e && dday(e) >= 0 ? e : ''; }
  var SOON = 3;   // 일정 알림 = 사흘 전부터 그날까지(D-3 · D-2 · D-1 · D-DAY)
  function dn(d) { var n = dday(d); return n ? 'D-' + n : 'D-DAY'; }
  function mdw(d) { return md(d) + ' (' + '일월화수목금토'.charAt(new Date(d + 'T00:00:00Z').getUTCDay()) + ')'; }
  function alerts(x) {
    var r = row(x), o = [], e = earn(x), n = newsGet(x), T = 'font-size:14px;line-height:20px;color:#333;white-space:normal;word-break:keep-all;min-width:0;', RW = 'display:flex;align-items:center;gap:8px;min-height:31px;';
    function lv(k, kind, nm, v) { o.push([k + v, '<span style="display:block;">' + pill(kind, nm) + '<span style="display:block;margin-top:4px;' + T + '">종가 ' + money(x.m, r.p) + ' · 적어 둔 ' + nm.slice(0, 3) + ' ' + money(x.m, v) + '</span></span>']); }
    if (r && x.s > 0 && r.p < x.s) lv('s', 'negative', '손절가 아래', x.s);
    if (r && x.g > 0 && r.p > x.g) lv('g', 'positive', '목표가 위', x.g);
    /* 상승 · 하락 요인 = 종목 파일의 `good` · `bad`(최근 7일 그 방향 뉴스 건수 + 많아야 5건, stock-quick/down_news.py). 파일에 없거나 7일 넘게 묵었으면 그날 뉴스 화면에서 받아 둔 것 */
    [['good', 'positive', '상승 요인', 'p'], ['bad', 'negative', '하락 요인', 'n']].forEach(function (g) {
      var f = (HD.F[x.m + x.t] || {})[g[0]];
      if (f && !(Date.parse(today()) - Date.parse(f.d) < 7 * 864e5)) f = null;
      var its = f ? f.i.map(function (i) { return { t: i.t, tm: i.tm, w: i.w, pt: i.t, pb: i.p }; }) : n ? n.items.filter(function (i) { return i.k === g[1]; }) : [];
      var num = Math.max(its.length, f ? f.n : (n && n.wk && n.wk[g[1]]) || 0), bp = pill(g[1], g[2] + ' ' + num + '건');   // 건수 = 최근 7일 전체, 펼치면 그 가운데 주요 기사
      if (num && !its.length) o.push([g[3] + '7', '<span style="' + RW + '">' + bp + '<span style="' + T + '">최근 7일 뉴스</span></span>']);
      if (its.length) o.push([g[3] + its[0].tm, '<details data-acc="1"><summary style="' + RW + 'list-style:none;cursor:pointer;"><span style="display:flex;align-items:center;gap:8px;min-width:0;">' + bp + '<span style="' + T + '">최근 7일' + (num > its.length ? ' · 주요 ' + its.length + '건' : ' 뉴스') + '</span></span>' + K.plus + '</summary><span style="display:block;margin:2px 0 0;">' +
        its.map(function (i, j) { var id = 'myal-' + g[3] + x.m + esc(x.t) + '-' + j, ln = !i.pb && i.u && !('pb' in i);   // 누르면 뉴스 화면과 같은 팝업, 팝업 글이 없는 기사만 원문 링크
          return '<span' + (i.pb ? ' data-news-pop="' + id + '" role="button" tabindex="0" aria-haspopup="dialog"' : '') + ' style="display:block;padding:8px 0;' + (i.pb ? 'cursor:pointer;' : '') + (j ? 'border-top:1px solid #E2E8F0;' : '') + '"><' + (ln ? 'a href="' + esc(i.u) + '" target="_blank" rel="noopener"' : 'span') + ' style="display:block;font-size:15px;line-height:22px;color:#111;text-decoration:none;white-space:normal;word-break:keep-all;">' + esc(i.t) + (ln ? '</a>' : '</span>') + '<span style="display:block;margin-top:2px;font-size:13px;line-height:19px;color:' + NOTE + ';">' + esc(i.w) + '</span></span>' + popBody(i, id); }).join('') + '</span></details>']);
    });
    if (e && dday(e) <= SOON) o.push(['e' + e, '<span style="' + RW + '">' + pill('area', dn(e)) + '<span style="' + T + '">실적 발표 ' + mdw(e) + '</span></span>', 1]);   // 셋째 칸 1 = 종을 누르지 않아도 펼쳐 둔다
    return o;
  }

  /* ───────── 가격 | 차트 ───────── */
  var BELL = {}, SCH = null;
  /* 시장 전체 일정(FOMC · 휴장 …) — 사흘 앞까지, 그 시장 탭의 종목 줄 위 한 칸에(관심 투자자 예정 줄도 같은 카드). 일본 · 홍콩만의 일정은 알림 화면에만 있다 */
  function events(m) {
    var o = []; (SCH ? SCH.weeks : []).forEach(function (w) { w.days.forEach(function (d) { var n = dday(d.day); if (n < 0 || n > SOON) return; d.items.forEach(function (i) { if ((i.m || []).indexOf(m) >= 0) o.push({ d: d.day, w: i.w, t: /^\d/.test(i.t) ? i.t : '' }); }); }); });
    return o;
  }
  function eventKeys(m) { return events(m).map(function (i) { return 'c' + i.d + i.w; }); }
  function topBox(m) {
    var h = events(m).map(function (i) {
      return '<span style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding:6px 0;font-size:15px;line-height:22px;color:#111;"><span style="display:flex;align-items:center;gap:8px;min-width:0;">' + pill('area', dn(i.d)) + '<span style="min-width:0;white-space:normal;word-break:keep-all!important;">' + esc(i.w) + '</span></span><span style="flex:none;color:' + NOTE + ';white-space:nowrap;">' + mdw(i.d) + (i.t ? ' ' + i.t : '') + '</span></span>';
    }).join('') + (FAV ? FAV.alerts(favMs(m)) : '');
    return h ? '<div data-top-alerts style="margin:0 0 10px;' + K.box + 'padding-top:6px;padding-bottom:6px;">' + h + '</div>' : '';
  }
  function favMs(m) { var ms = order().filter(function (o) { return H.h.some(function (x) { return x.m === o; }); }); return [m].concat(m === ms[0] ? ['kr', 'us'].filter(function (o) { return ms.indexOf(o) < 0; }) : []); }   // 관심 투자자 거래를 싣는 탭 = 그 시장 탭, 보유 종목이 없는 시장의 거래는 첫 탭에
  function akey(m) { return H.h.filter(function (x) { return x.m === m; }).map(function (x) { return alerts(x).map(function (a) { return x.t + a[0]; }).join('+'); }).filter(Boolean).concat(eventKeys(m), FAV ? FAV.keys(favMs(m)) : []).join(','); }
  function seenKey(m) { try { return localStorage.getItem('as-alert-seen-' + m); } catch (e) { return ''; } }
  /* 사흘 앞 일정이 있거나 관심 투자자가 그날 거래했으면 종을 누르지 않아도 그 글 줄만 펼쳐 둔다 — 종을 눌러 끄면 닫히고, 그날 것은 다시 저절로 펼치지 않는다 */
  function soon(m) { return eventKeys(m).length || (FAV && FAV.keys(favMs(m)).length) || H.h.some(function (x) { return x.m === m && alerts(x).some(function (a) { return a[2]; }); }); }
  function favOpen(m) { return BELL[m] == null ? !!(soon(m) && seenKey(m) !== akey(m)) : BELL[m]; }
  function shown(x) { var a = alerts(x); return BELL[x.m] == null && favOpen(x.m) ? a.filter(function (i) { return i[2]; }) : a; }
  function bell(m) {
    var k = akey(m); if (!k) return '';
    var seen = seenKey(m);
    var h = K.bell.replace(/__N__/g, k.split(',').length).replace('__ON__', favOpen(m));
    return seen === k ? h.replace(/<b>.*?<\/b>/, '') : h;
  }
  /* ───────── 보유 종목 탭 그리기 ───────── */
  var CT = '';
  function hold() {
    var b = $('#my-hold'); if (!b) return; HD.home();
    if (!H.h.length && !H.log.length) { if (!$('[data-my-hero]', b)) b.innerHTML = K.hero; return; }
    if (mkts().some(function (m) { return !L[m]; })) { b.innerHTML = fail ? small('종가를 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.', 'padding:20px 6px;') : WAIT; return; }
    var T = order().filter(function (m) { return H.h.some(function (x) { return x.m === m; }); }).map(function (m) { return [m, m === 'us' ? '미국' : '한국']; }).concat([['flow', '자산'], ['trade', '거래'], ['profit', '수익']]);
    if (!T.some(function (t) { return t[0] === CT; })) CT = T[0][0];
    b.innerHTML = HD.grand() + X.tabs('data-ct', T, CT, true) + '<div data-cp></div>' + (H.h.length ? '' : '<div style="text-align:right;padding:6px;">' + ADD + '</div>');
    pane();
  }
  function pane() { var p = $('[data-cp]'); if (!p) return; HD.home(); p.innerHTML = HD.view(CT); HD.after(p); }

  /* ───────── 보유 종목 추가 창 ───────── */
  function sheet() {
    var s = $('[data-ms-sheet]'); if (s) return s;
    var d = D.createElement('div'); d.innerHTML = K.sheet; s = $('[data-ms-sheet]', d); $$('[data-ms-q]', s).forEach(function (i) { i.setAttribute('data-u', 'qty'); }); $$('[data-ms-price]', s).forEach(function (i) { i.setAttribute('data-u', 'px'); });
    var box = $('.ms-sheet-box', s), w = D.createElement('div'), one = D.createElement('div'), two = D.createElement('div');   // 두 탭을 한 칸에 겹쳐 둔다 — 창 크기가 늘 같다
    [].slice.call(box.children, 1).forEach(function (c) { one.appendChild(c); }); one.setAttribute('data-step', 'stock'); two.setAttribute('data-step', 'cash'); w.style.cssText = 'display:grid;grid-template-columns:minmax(0,1fr);'; one.style.cssText = two.style.cssText = 'grid-area:1/1;min-width:0;'; two.style.cssText += 'display:flex;flex-direction:column;';
    box.setAttribute('aria-label', '보유 자산 추가');   // 창 제목 자리 = 탭 둘(1단 탭과 같은 빨간 막대, `.ms-tabs`)
    $('.ms-sheet-head', s).classList.add('ms-tabs'); $('.ms-sheet-head b', s).outerHTML = '<span role="tablist">' + [['stock', '보유 종목 추가'], ['cash', '현금 추가']].map(function (t) { return '<button type="button" role="tab" data-as="' + t[0] + '">' + t[1] + '</button>'; }).join('') + '</span>';
    w.appendChild(one); w.appendChild(two); box.appendChild(w);
    D.body.appendChild(s); wireSheet(s); return s;
  }
  var ADDED = 0;   // 이 창에서 저장한 종목 수
  function step(s, k) {   // 탭 바꾸기 — 적던 값은 두 탭 모두 그대로
    $$('[data-as]', s).forEach(function (b) { b.setAttribute('aria-selected', b.getAttribute('data-as') === k); });
    $$('[data-step]', s).forEach(function (p) { p.style.visibility = p.getAttribute('data-step') === k ? '' : 'hidden'; });
    var sk = $('[data-cash-skip]', s); sk.style.display = ADDED ? '' : 'none'; sk.parentNode.style.gridTemplateColumns = ADDED ? '1fr 1fr' : '1fr'; cashPv(s);   // `건너뛰기` = 종목을 저장하고 이어서 온 때만 $('.ms-sheet-box', s).scrollTop = 0;
  }
  function cashPv(s) {   // 지금 현금 → 적는 동안 `저장하면` 금액. 지금 현금도 적은 것도 없으면 빈 줄 없이
    var c = H.cash || { k: 0, d: 0 }, k = num($('[data-sk]', s).value), d = num($('[data-sd]', s).value), pv = $('[data-cpv]', s);
    pv.textContent = (k || d ? '저장하면 ' : '지금 ') + money('kr', c.k + k) + ' · ' + money('us', c.d + d); pv.style.display = c.k || c.d || k || d ? 'block' : 'none';
  }
  function added(t) {   // 추가 창을 마침 — 종목은 앞 단계에서 이미 저장했다(건너뛰기 · 닫기도 여기로)
    ADDED = 0; closeSheet(); if (V !== 'edit') { CT = ''; all(); scrollTo(0, 0); }
    say(t, V === 'edit' ? function () { location.reload(); } : null);
  }
  function openSheet() {
    var s = sheet(), b = $('[data-step="cash"]', s); ADDED = 0;
    b.innerHTML = two(inp('원화 (원)', 'data-sk data-u="won"', '', '원') + inp('달러 ($)', 'data-sd data-u="usd"', '', '$')) + hint('', ' data-cpv').replace('margin:8px 0 0;', 'margin:8px 0 0;text-align:right;') + two(btn('건너뛰기', 'data-cash-skip', 'color:' + NOTE + ';font-weight:400;') + btn('보유 현금 저장', 'data-cash-ok', 'border-color:#111;')).replace('margin:0px 0 0;', 'margin:auto 0 0;padding-top:12px;');
    step(s, 'stock'); $$('[data-line]', s).forEach(function (l, i) { if (i > 4) l.remove(); else clearLine(l); });
    s.hidden = false; D.body.classList.add('menu-open'); lock(true); requestAnimationFrame(function () { requestAnimationFrame(function () { s.classList.add('on'); }); });
    ['us', 'kr'].forEach(function (m) { list(m).catch(function () {}); }); fxLoad(); W.ASSearch && W.ASSearch.loadNames && W.ASSearch.loadNames().then(function (r) { NAMES = r; }).catch(function () {});
  }
  function closeSheet() { if (ADDED) return added(ADDED + '종목을 저장했습니다'); var s = sheet(); if (!s.classList.contains('on')) return; s.classList.remove('on'); D.body.classList.remove('menu-open'); lock(false); setTimeout(function () { if (!s.classList.contains('on')) s.hidden = true; }, 300); }
  function clearLine(l) { l._x = null; $$('input', l).forEach(function (i) { i.value = ''; i.style.borderColor = ''; }); $('[data-ms-price]', l).placeholder = '$ · 원'; }
  var NAMES = null;
  function wireSheet(s) {
    s.addEventListener('input', function (e) {
      var i = e.target, l = i.closest('[data-line]'); if (i.matches('[data-sk],[data-sd]')) cashPv(s); if (!l) return; i.style.borderColor = '';
      if (!i.hasAttribute('data-ms-stock')) return; l._x = null; sugg(i, l);
    });
    s.addEventListener('focusin', function (e) { if (e.target.hasAttribute('data-ms-stock') && e.target.value && !e.target.closest('[data-line]')._x) sugg(e.target, e.target.closest('[data-line]')); });
    s.addEventListener('focusout', function (e) { if (e.target.hasAttribute('data-ms-stock')) setTimeout(function () { var b = $('[data-sg]', e.target.parentNode); if (b) b.remove(); }, 120); });
    s.addEventListener('mousedown', function (e) { if (e.target.closest('[data-sg]')) e.preventDefault(); });
    s.addEventListener('click', function (e) {
      var b;
      if (e.target === s || e.target.closest('[data-ms-sheet-x]')) return closeSheet();
      if ((b = e.target.closest('[data-pick]'))) { var l = b.closest('[data-line]'), k = b.getAttribute('data-pick'); setX(l, { m: k.slice(0, 2), t: k.slice(2) }); $('[data-sg]', l).remove(); $('[data-ms-q]', l).focus(); return; }
      if (e.target.closest('[data-ms-more]')) { var ls = $$('[data-line]', s), n = ls[ls.length - 1].cloneNode(true); ls[ls.length - 1].after(n); clearLine(n); $('[data-ms-stock]', n).placeholder = ''; $('[data-ms-stock]', n).focus(); return; }
      if (e.target.closest('[data-cash-skip]')) return closeSheet();
      if (e.target.closest('[data-cash-ok]')) {
        var ki = $('[data-sk]', s), k = num(ki.value), d = num($('[data-sd]', s).value); if (!(k > 0) && !(d > 0)) { toast('금액을 적어 주세요'); ki.focus(); return; }
        if ($$('[data-line] input', s).some(function (i) { return i.value.trim(); }) && !addAll(s)) return step(s, 'stock');   // 종목 탭에 적다 만 것이 있으면 함께 저장
        cashMove('kr', k); cashMove('us', d); if (save()) added(ADDED ? ADDED + '종목과 현금을 저장했습니다' : '현금을 추가했습니다'); return;
      }
      if ((b = e.target.closest('[data-as]'))) return step(s, b.getAttribute('data-as'));
      if (e.target.closest('[data-ms-go]') && addAll(s)) step(s, 'cash');
    });
  }
  function setX(l, x) { l._x = x; $('[data-ms-stock]', l).value = name(x); $('[data-ms-stock]', l).style.borderColor = ''; $('[data-ms-price]', l).placeholder = x.m === 'us' ? '$' : '원'; units(l); }
  function sugg(i, l) {
    var q = i.value; Promise.all(['us', 'kr'].map(function (m) { return list(m).catch(function () {}); })).then(function () {
      if (i.value !== q || l._x || D.activeElement !== i) return; var b = $('[data-sg]', i.parentNode); if (b) b.remove(); var r = HD.search(q, NAMES); if (!r.length) return;
      b = D.createElement('div'); b.setAttribute('data-sg', ''); var up = i.getBoundingClientRect().top > 230; b.style.cssText = 'position:absolute;left:0;' + (up ? 'bottom' : 'top') + ':calc(100% + 4px);z-index:5;min-width:260px;max-height:' + (up ? Math.min(320, Math.floor(i.getBoundingClientRect().top - 20)) : 220) + 'px;overflow-y:auto;background:#fff;border:1px solid #E2E8F0;border-radius:10px;box-shadow:0 6px 20px rgba(15,23,42,.12);';
      b.innerHTML = r.map(HD.hit).join('');
      i.parentNode.appendChild(b);
    });
  }
  function addAll(s) {
    var xs = [], bad = null, msg = '', nw = {};
    $$('[data-line]', s).forEach(function (l) {
      var a = $('[data-ms-stock]', l), q = $('[data-ms-q]', l), p = $('[data-ms-price]', l); if (!a.value.trim() && !q.value.trim() && !p.value.trim()) return;
      if (!l._x) { var r = HD.search(a.value, NAMES).filter(function (x) { return HD.norm(name(x)) === HD.norm(a.value) || HD.norm(x.t) === HD.norm(a.value); }); if (r.length === 1) setX(l, r[0]); }
      [[a, l._x, '종목을 목록에서 골라 주세요'], [q, num(q.value) > 0, '수량을 적어 주세요'], [p, num(p.value) > 0, '평균 매수가를 적어 주세요']].forEach(function (c) { if (c[1]) return; c[0].style.borderColor = UP; if (!bad) { bad = c[0]; msg = c[2]; } });
      if (l._x) { xs.push([l._x, num(q.value), num(p.value)]); if (!find(l._x.m, l._x.t)) nw[l._x.m + l._x.t] = 1; }
    });
    if (bad) { toast(msg); bad.focus(); return false; }
    if (!xs.length) { toast('종목을 적어 주세요'); $('[data-ms-stock]', s).focus(); return false; }
    if (H.h.length + Object.keys(nw).length > HMAX) { toast('보유 종목은 ' + HMAX + '개까지 적을 수 있습니다'); return false; }
    xs.forEach(function (c) { var x = find(c[0].m, c[0].t); if (x) return buyMore(x, c[1], c[2], '', ''); x = { m: c[0].m, t: c[0].t, q: c[1], a: c[2], u: Date.now() }; H.h.push(x); note('new', x, { rq: x.q, ra: x.a }); });
    if (!save()) return false; if (D.activeElement && D.activeElement.blur) D.activeElement.blur(); $$('[data-line]', s).forEach(clearLine); ADDED += xs.length; return true;
  }

  /* ───────── 보유 종목 편집 ───────── */
  var OPEN = '', SEG = 'set', DIRTY = false;   // OPEN = 연 칸(edt 직접 수정 · trd 거래 · del 삭제 확인)-시장코드. 거래 화면 = 추가 매수 · 매도, 편집 화면 = 직접 수정(지금 수량 · 평균 매수가)
  function inp(l, at, v, ph) { return '<span><span style="display:block;margin:0 0 4px;font-size:14px;line-height:20px;color:' + NOTE + ';">' + l + '</span><input ' + at + ' autocomplete="off" inputmode="decimal" value="' + (v || '') + '" placeholder="' + (ph || '') + '" style="display:block;width:100%;box-sizing:border-box;height:52px;padding:0 12px;border:1px solid #6B7280;border-radius:8px;font:inherit;font-size:18px;line-height:26px;color:#111;background:#fff;min-width:0;"></span>'; }
  function two(h, mt) { return '<span style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:' + (mt || 0) + 'px 0 0;">' + h + '</span>'; }
  function hint(t, at) { return '<span' + (at || '') + ' style="display:block;margin:8px 0 0;font-size:14px;line-height:20px;color:' + NOTE + ';word-break:keep-all;">' + t + '</span>'; }
  function fnum(m, v) { return v > 0 ? m === 'us' ? n2(v) : n0(v) : ''; }
  function btn(t, at, st) { return '<button type="button" ' + at + ' style="' + K.whiteBtn + 'font-family:inherit;' + (st || '') + '">' + t + '</button>'; }
  function memo(side) {
    var w = side === 'buy' ? '매수' : '매도', b = function (t) { return '<span style="display:inline-flex;align-items:center;gap:7px;"><span aria-hidden="true" style="width:2px;height:2px;border-radius:50%;background:currentColor;"></span>' + t + '</span>'; }, lab = 'display:block;margin:10px 0 4px;font-size:14px;line-height:20px;color:' + NOTE + ';';
    return '<span style="' + lab + '">' + b(w + ' 이유 (선택)') + '</span><span class="mi-whys" style="margin:0;">' + K.why[side].map(function (t) { return '<a role="button" tabindex="0" aria-pressed="false" data-ms-why="' + esc(t) + '">' + esc(t) + '</a>'; }).join('') + '</span><span style="' + lab + '">' + b(w + ' 이유 메모 (선택)') + '</span>' +
      '<textarea data-memo rows="2" maxlength="200" placeholder="' + (side === 'buy' ? '예: 다음 실적 발표 전까지 들고 간다' : '예: 적어 둔 이유가 더는 맞지 않는다') + '" style="display:block;width:100%;box-sizing:border-box;padding:10px 12px;border:1px solid #CBD5E1;border-radius:8px;font:inherit;font-size:16px;line-height:24px;color:#111;background:#fff;resize:vertical;"></textarea>';
  }
  function panel(x) {
    var c = x.m === 'us' ? '$' : '원', U = ' data-u="' + (x.m === 'us' ? 'usd' : 'won') + '"', Q = ' data-u="qty"', px = fnum(x.m, (row(x) || {}).p), h;   // px = 매수 · 매도 가격 칸에 먼저 적어 두는 마지막 종가(고칠 수 있다)
    if (OPEN.slice(0, 3) === 'del') return '<span style="display:block;padding:0 12px 16px;"><span style="display:block;font-size:15px;line-height:22px;color:#333;margin:0 0 8px;white-space:normal;">' + esc(name(x)) + '을(를) 보유 종목에서 삭제할까요?</span>' + two(btn('취소', 'data-x', 'color:' + NOTE + ';font-weight:400;') + btn('삭제', 'data-del', 'border-color:var(--accent);color:var(--accent);')) + '</span>';
    if (SEG === 'buy') h = two(inp('매수 수량 (주)', 'data-q' + Q, '', '주') + inp('매수 가격 (' + c + ')', 'data-p' + U, px, c)) + hint('', ' data-pv').replace('margin:8px 0 0;', 'margin:8px 0 0;text-align:right;') + memo('buy');
    else if (SEG === 'sell') h = two(inp('매도 수량 (주)', 'data-q' + Q, '', '주') + inp('매도 가격 (' + c + ')', 'data-p' + U, px, c)) + hint('수량만 줄고 평균 매수가는 그대로입니다.') + memo('sell');
    else h = two(inp('지금 수량 (주)', 'data-q' + Q, qty(x.q)) + inp('지금 평균 매수가 (' + c + ')', 'data-p' + U, fnum(x.m, x.a))) + two(inp('목표가 (' + c + ') (선택)', 'data-g' + U, fnum(x.m, x.g), c) + inp('예상 손절가 (' + c + ') (선택)', 'data-s' + U, fnum(x.m, x.s), c), 10) + hint('증권사 앱에 보이는 숫자를 그대로 적으면 됩니다.');
    return '<span style="display:block;padding:0 12px 16px;white-space:normal;">' + (SEG === 'set' ? '' : '<span class="seg-row sl-joined" role="tablist" style="display:flex;margin:0 0 10px;">' + [['buy', '추가 매수'], ['sell', '매도']].map(function (s) { return '<button class="seg" type="button" role="tab" data-ms-seg="' + s[0] + '" aria-selected="' + (s[0] === SEG) + '">' + s[1] + '</button>'; }).join('') + '</span>') + h + two(btn('취소', 'data-x', 'color:' + NOTE + ';font-weight:400;') + btn('저장', 'data-ok', 'border-color:#111;'), 10) + '</span>';
  }
  function ib(g, l, at) { return '<button type="button" ' + at + ' aria-label="' + l + '" title="' + l + '" style="' + K.iconBtn + 'padding:0;">' + g + '</button>'; }
  var WAS = {}; H.h.forEach(function (x) { WAS[x.m + x.t] = { q: x.q, a: x.a }; });   // 이 화면을 열 때의 수량 · 평균 매수가 — 편집 화면에서 달라진 값은 빨간 굵은 글자
  function diff(x, f, t) { var o = V === 'edit' && WAS[x.m + x.t]; return o && o[f] !== x[f] ? '<b data-chg style="font-weight:700;color:var(--accent);">' + t + '</b>' : t; }
  function edit(m) {
    var b = $('#my-ed-' + m); if (!b) return; var xs = H.h.filter(function (x) { return x.m === m; });
    b.innerHTML = (xs.length ? cards(xs.map(function (x, i) {
      var k = x.m + x.t, on = OPEN.slice(4) === k;
      return '<span data-ms-row="' + esc(k) + '"' + (on ? ' class="on"' : '') + ' style="display:block;' + (i ? K.sep : '') + '"><span style="' + K.row + '">' + left(x, diff(x, 'q', qty(x.q) + '주') + ' · ' + diff(x, 'a', moneyH(m, x.a, 14)), ' data-open="' + (V === 'trade' ? 'trd-' : 'edt-') + esc(k) + '" data-ms-open') + '<span style="flex:none;display:flex;gap:6px;">' +
        (on ? (OPEN.slice(0, 3) === 'trd' ? '' : ib(K.icon.trash, '삭제', 'data-open="del-' + esc(k) + '"')) + ib(K.icon.close, '닫기', 'data-x') : V === 'trade' ? '<button type="button" data-open="trd-' + esc(k) + '" style="' + K.iconBtn + 'width:auto;padding:0 12px;font:inherit;font-size:14px;line-height:20px;font-weight:700;white-space:nowrap;">거래</button>' : ib(K.icon.edit, '수정', 'data-open="edt-' + esc(k) + '"')) + '</span></span>' + (on ? panel(x) : '') + '</span>';
    }).join('')) : small('적어 둔 종목이 없습니다.', 'padding:20px 0;text-align:center;')) + (V === 'edit' && OPEN ? '' : '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:46px;padding:6px 6px 4px;">' + (V === 'trade' ? '<span></span>' : ADD) + (DIRTY ? '<a href="' + url('') + '" style="' + K.whiteBtn + 'border-color:#111;min-width:96px;text-decoration:none;">완료</a>' : '') + '</div>');   // 편집 칸을 연 동안에는 아래 줄 없음
    units(b); preview(b);
  }
  function preview(b) {
    var pv = $('[data-pv]', b); if (!pv) return; var x = find(OPEN.slice(4, 6), OPEN.slice(6)), q = num($('[data-q]', b).value), p = num($('[data-p]', b).value);
    pv.textContent = q > 0 && p > 0 ? '저장하면 ' + qty(x.q + q) + '주 · 새 평균 ' + money(x.m, (x.q * x.a + q * p) / (x.q + q)) : '지금 ' + qty(x.q) + '주 · 평균 ' + money(x.m, x.a);
  }
  function editClick(e) {
    var b = e.target.closest('#my-ed-us,#my-ed-kr'); if (!b) return; var m = b.id.slice(-2), t, x = OPEN && find(OPEN.slice(4, 6), OPEN.slice(6));
    if ((t = e.target.closest('[data-open]'))) { var k = t.getAttribute('data-open'); OPEN = OPEN === k ? '' : k; SEG = OPEN.slice(0, 3) === 'trd' ? 'buy' : 'set'; ['us', 'kr'].forEach(edit); return; }
    if (e.target.closest('[data-x]')) { OPEN = ''; edit(m); return; }
    if ((t = e.target.closest('[data-ms-seg]'))) { SEG = t.getAttribute('data-ms-seg'); edit(m); return; }
    if ((t = e.target.closest('[data-ms-why]'))) { var on = t.getAttribute('aria-pressed') === 'true'; $$('[data-ms-why]', b).forEach(function (a) { a.setAttribute('aria-pressed', 'false'); }); t.setAttribute('aria-pressed', !on); return; }
    if (e.target.closest('[data-del]') && x) {   // 오늘 처음 적은 종목 = 잘못 적은 것이라 기록까지, 전부터 있던 종목 = 기록은 남기고 오늘부터 뺀다
      var mine = H.log.filter(function (l) { return l.m === x.m && l.t === x.t; });
      if (mine.every(function (l) { return l.d === today() && l.k !== 'sell'; })) H.log = H.log.filter(function (l) { return mine.indexOf(l) < 0; }); else note('del', x, { rq: 0, ra: x.a });
      H.h = H.h.filter(function (h) { return h !== x; }); done(m, '삭제했습니다'); return;
    }
    if (e.target.closest('[data-ok]') && x) {
      var qi = $('[data-q]', b), pi = $('[data-p]', b), q = num(qi.value), p = num(pi.value), w = $('[data-ms-why][aria-pressed="true"]', b), n = $('[data-memo]', b), gi = $('[data-g]', b), si = $('[data-s]', b);
      w = w ? w.getAttribute('data-ms-why') : ''; n = n ? n.value.trim() : '';
      if (!(q > 0)) { qi.style.borderColor = UP; qi.focus(); toast('수량을 적어 주세요'); return; }
      if (!(p > 0)) { pi.style.borderColor = UP; pi.focus(); toast('가격을 적어 주세요'); return; }
      if (SEG === 'sell' && q > x.q + 1e-9) { qi.style.borderColor = UP; qi.focus(); toast('가진 수량은 ' + qty(x.q) + '주입니다'); return; }
      if (SEG === 'buy') buyMore(x, q, p, w, n);
      else if (SEG === 'sell') { var rq = Math.round((x.q - q) * 1e6) / 1e6; note('sell', x, { q: q, p: p, pa: x.a, rq: rq, ra: x.a, w: w, n: n }); cashMove(m, q * p); x.q = rq; x.u = Date.now(); if (rq <= 0) H.h = H.h.filter(function (h) { return h !== x; }); }
      else { var avg = num(fnum(m, x.a)) === p ? x.a : p; if (q !== x.q || avg !== x.a) { x.q = q; x.a = avg; x.u = Date.now(); note('set', x, { rq: q, ra: avg }); } }
      if (gi) { x.g = num(gi.value); x.s = num(si.value); }
      done(m, '저장했습니다');
    }
  }
  var ONE = V !== 'trade';
  function one() {   // 거래 화면에서 연 시장의 종목이 하나뿐이면 그 칸을 바로 연다(처음 한 번, 종가를 읽은 뒤)
    if (ONE) return; ONE = true; var hs = ''; try { hs = decodeURIComponent(location.hash); } catch (e) {}
    var of = function (m) { return H.h.filter(function (x) { return x.m === m; }); }, xs = /한국/.test(hs) ? of('kr') : /미국/.test(hs) ? of('us') : of(order()[0]).length ? of(order()[0]) : of(order()[1]);
    if (!OPEN && xs.length === 1) { OPEN = 'trd-' + xs[0].m + xs[0].t; SEG = 'buy'; }
  }
  function done(m, t) { if (!save()) return; OPEN = ''; DIRTY = true; edit(m); cash(); if (V !== 'edit') say(t); }   // 편집 화면은 알림창 없이 바로 목록 — 고친 값(빨강) · `완료`
  function cash() {
    var b = $('#my-cash'); if (!b) return; var c = H.cash || { k: 0, d: 0 };
    b.innerHTML = '<div data-cards="1" style="margin:0 0 8px;"><span style="' + K.multi + 'padding:14px 12px 16px;">' + two(inp('원화 (원)', 'data-ck data-u="won"', fnum('kr', c.k), '원') + inp('달러 ($)', 'data-cd data-u="usd"', fnum('us', c.d), '$')) + K.excl.replace('%T%', '추가 매수를 적으면 그 금액만큼 자동으로 차감되고, 매도를 적으면 그 금액만큼 자동으로 더해집니다.') + btn('저장', 'data-cash', 'border-color:#111;width:100%;margin:12px 0 0;') + '</span></div>';
    units(b);
  }

  /* ───────── 뉴스 · 일정 ─────────
     종목 페이지에 이미 있는 `뉴스` 구획을 읽어 보유 종목 것만 모은다. 같은 날 다시 열면 이 탭에 담아 둔 것을 쓴다(sessionStorage). */
  var NK = 'my-news3-', NS = 'all', NN = 5, DKO = { '긍정': 'positive', '부정': 'negative', '불확실': 'uncertain', '중립': 'neutral', '상승': 'positive', '하락': 'negative' };
  function newsGet(x) { try { var o = JSON.parse(sessionStorage.getItem(NK + x.m + x.t) || 'null'); return o && o.d === today() ? o : null; } catch (e) { return null; } }
  function popBody(i, id) { return i.pb ? '<div data-news-pop-body="' + id + '" data-news-pop-title="' + esc(i.pt) + '" hidden>' + (K.popFix || []).reduce(function (h, f) { return h.split(f[0]).join(f[1]); }, i.pb) + '</div>' : ''; }   // 뉴스 팝업 글 — 뉴스 화면 · 하락 요인 줄이 같이 씀
  function newsLoad(x) {
    var o = newsGet(x), r = row(x); if (o) return Promise.resolve(o);
    var put = function (o) { o.d = today(); try { sessionStorage.setItem(NK + x.m + x.t, JSON.stringify(o)); } catch (e) {} return o; };
    if (!r || !r.u || /stock\.html\?/.test(r.u)) return stock(x.m, x.t).then(function (f) { return put({ td: {}, wk: {}, items: (f.news || []).map(function (n) { return { t: n.t, tm: n.d.slice(5).replace('-', '.') + ' 00:00', w: n.d.slice(5).replace('-', '.') + ' · ' + n.src, k: '', u: /^https:\/\//.test(n.u) ? n.u : '' }; }) }); });
    return fetch(r.u).then(function (q) { if (!q.ok) throw 0; return q.text(); }).then(function (h) {
      var doc = new DOMParser().parseFromString(h, 'text/html'), h2 = [].filter.call(doc.querySelectorAll('h2'), function (e) { return e.textContent.trim() === '뉴스'; })[0], o = { td: {}, wk: {}, items: [] }, e = h2 && h2.nextElementSibling;
      for (; e && e.tagName !== 'H2'; e = e.nextElementSibling) {
        if (e.querySelector('[data-bars]')) { var tx = e.textContent.replace(/\s+/g, ' '), m, re = /(오늘|최근 7일) ?(\d+)건(.*?)(?=(?:오늘|최근 7일) ?\d+건|$)/g; while ((m = re.exec(tx))) { var box = m[1] === '오늘' ? o.td : o.wk, c; var r2 = /(긍정|부정|불확실|중립|상승|하락)\S* (\d+)%/g; while ((c = r2.exec(m[3]))) box[DKO[c[1]]] = Math.round(m[2] * c[2] / 100); box.n = +m[2]; }
          [['positive', '#F8C4BF'], ['negative', '#BCD3F5']].forEach(function (c) {   // 막대의 폭(소수 한 자리)으로 정확한 건수 — 그 색의 마지막 막대 = 최근 7일
            var nb = [].filter.call(e.querySelectorAll('span'), function (s) { return /width:[\d.]+%/.test(s.getAttribute('style') || '') && s.getAttribute('style').indexOf('background:' + c[1]) > 0; }).pop();
            if (nb && o.wk[c[0]]) o.wk[c[0]] = Math.round(o.wk.n * parseFloat(/width:([\d.]+)%/.exec(nb.getAttribute('style'))[1]) / 100); }); }
        var ul = e.matches('ul[data-more-list]') ? e : e.querySelector('ul[data-more-list]');
        if (ul) [].forEach.call(ul.children, function (li) {
          var p = li.querySelector('[data-news-pop]') || li, a = p.querySelector('a[href^="https://"]'), ps = [].slice.call(p.children), when = /(\d\d\.\d\d \d\d:\d\d)([^<]*)/.exec(p.textContent), k = '', area = '';
          [].forEach.call(p.querySelectorAll('span'), function (s) { if (s.children.length) return; var t = s.textContent.trim(); if (DKO[t]) k = DKO[t]; else if (!area && /border-radius:\s?4px/.test(s.getAttribute('style') || '')) area = t; });
          var pid = p.getAttribute('data-news-pop'), bd = pid ? doc.querySelector('[data-news-pop-body="' + pid + '"]') : null;   // 종목 페이지의 뉴스 팝업 글(우리 요약) — 줄을 누르면 MY 에서도 같은 팝업
          if (ps[0]) o.items.push({ pt: bd ? bd.getAttribute('data-news-pop-title') || '' : '', pb: bd ? bd.innerHTML : '', t: ps[0].textContent.trim(), s: ps[1] && !/\d\d\.\d\d \d\d:\d\d/.test(ps[1].textContent) ? ps[1].textContent.trim() : '', k: k, a: area, tm: when ? when[1] : '', w: when ? (when[1] + when[2]).trim() : '', u: a ? a.href : '' });
        });
      }
      return put(o);
    });
  }
  function newsBars(td, wk, zero) {
    var N = K.dir, ks = ['positive', 'negative', 'uncertain', 'neutral'], tot = function (c) { return c.n != null ? c.n : ks.reduce(function (a, k) { return a + (c[k] || 0); }, 0); };
    function bar(c) { var s = ks.reduce(function (a, k) { return a + (c[k] || 0); }, 0); return s ? '<span style="display:flex;width:100%;height:24px;border-radius:6px;overflow:hidden;background:#F1F5F9;margin:2px 0 5px;">' + ks.filter(function (k) { return c[k]; }).map(function (k) { var w = c[k] / s * 100; return '<span style="width:' + w.toFixed(1) + '%;background:' + K.pastel[k][0] + ';color:' + K.pastel[k][1] + ';font-size:14px;font-weight:700;text-align:center;line-height:24px;overflow:hidden;">' + (w >= 8 ? Math.round(w) + '%' : '') + '</span>'; }).join('') + '</span><span style="display:block;padding-left:10px;font-size:13px;line-height:24px;color:' + NOTE + ';">' + ks.filter(function (k) { return c[k]; }).map(function (k) { return '<span style="display:inline-flex;align-items:center;gap:5px;margin-right:12px;white-space:nowrap;"><span style="width:9px;height:9px;border-radius:2px;background:' + K.pastel[k][0] + ';"></span>' + N[k] + ' ' + Math.round(c[k] / s * 100) + '%</span>'; }).join('') + '</span>' : ''; }
    var a = tot(td), b = tot(wk), ttl = function (t) { return '<span style="font-size:14px;line-height:20px;color:#111;font-weight:700;">' + t + '</span>'; }, no = a ? '' : '<span style="display:block;margin:4px 0;font-size:14px;line-height:20px;color:' + NOTE + ';">' + zero + '</span>', box = '<div data-cards="1" style="margin:0 0 8px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:12px;">';
    if (!b) return box + ttl('오늘 ' + a + '건') + no + bar(td) + '</div>';
    return box + '<details data-acc="1"><summary style="list-style:none;cursor:pointer;display:block;"><span style="display:flex;justify-content:space-between;align-items:center;height:31px;">' + ttl('오늘 ' + a + '건') + '<span style="display:inline-flex;align-items:center;font-size:14px;line-height:20px;color:#333;">최근 7일' + K.fold + '</span></span>' + no + bar(td) + '</summary><span style="display:block;margin-top:14px;">' + ttl('최근 7일 ' + b + '건') + bar(wk) + '</span></details></div>';
  }
  var NW = {}, NLEFT = 0;
  function news() {
    var b = $('#my-news'); if (!b) return; if (!H.h.length) { b.innerHTML = K.noNews; return; }
    var xs = H.h.filter(function (x) { return NW[x.m + x.t]; }), add = function (a, c) { Object.keys(c).forEach(function (k) { a[k] = (a[k] || 0) + c[k]; }); }, td = {}, wk = {}, it = [], cnt = function (x) { return (NW[x.m + x.t].wk.n || 0) + NW[x.m + x.t].items.length / 1e3; };
    xs.sort(function (a, c) { return cnt(c) - cnt(a); });
    var cur = NS === 'all' ? xs : xs.filter(function (x) { return x.m + x.t === NS; }), seen = {};
    cur.forEach(function (x) { var o = NW[x.m + x.t]; add(td, o.td); add(wk, o.wk); o.items.forEach(function (i) { var k = i.t.slice(0, 60); if (seen[k]) return; seen[k] = 1; it.push([i, x]); }); });
    var mo = +today().slice(5, 7), ord = function (t) { return (+t.slice(0, 2) > mo ? '0' : '1') + t; };   // 해가 바뀐 주 = 12월 기사가 1월 기사보다 앞선 날
    it.sort(function (a, c) { return ord(a[0].tm) < ord(c[0].tm) ? 1 : -1; });
    var sc = $('[data-nbar]', b), sx = sc ? sc.scrollLeft : 0, KN = K.dir;
    b.innerHTML = newsBars(td, wk, NS === 'all' ? '오늘은 보유 종목을 다룬 뉴스가 없습니다.' : '오늘은 이 종목을 다룬 뉴스가 없습니다.') + '<div class="seg-row sl-joined sl-content" data-nbar role="tablist" aria-label="뉴스 종목" style="margin:12px 0 4px;">' + [['all', '전체']].concat(xs.map(function (x) { return [x.m + x.t, name(x)]; })).map(function (p) { return '<button class="seg" type="button" data-nf="' + esc(p[0]) + '" aria-selected="' + (p[0] === NS) + '" style="flex:none;">' + esc(p[1]) + '</button>'; }).join('') + '</div>' +
      '<ul style="margin:0 0 8px;padding:0;list-style:none;">' + it.slice(0, NN).map(function (p, j) { var i = p[0]; var ln = !i.pb && i.u && !('pb' in i);   // 팝업 글이 없는 간단 종목 기사만 원문 링크. 종목 페이지 기사는 줄을 누르면 뉴스 팝업(원문은 팝업 안 작은 링크)
        return '<li' + (i.pb ? ' data-news-pop="mynp-' + j + '" aria-haspopup="dialog"' : '') + ' style="margin:0;padding:18px 6px;' + (i.pb ? 'cursor:pointer;' : '') + (j ? 'border-top:1px solid #E2E8F0;' : '') + '">' + (ln ? '<a href="' + esc(i.u) + '" target="_blank" rel="noopener"' : '<span') + ' style="display:block;color:#111;font-weight:700;text-decoration:none;font-size:17px;line-height:27px;word-break:keep-all;">' + esc(i.t) + (ln ? '</a>' : '</span>') + (i.s && i.s !== i.t ? '<span style="display:block;color:#333;font-size:16px;line-height:26px;margin-top:4px;word-break:keep-all;">' + esc(i.s) + '</span>' : '') +
        '<span style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:8px 0 0;">' + (i.k ? '<span style="display:inline-flex;gap:2px;">' + (i.a ? pill('area', i.a) : '') + pill(i.k, KN[i.k]) + '</span>' : '') + '<span style="color:' + NOTE + ';font-size:14px;line-height:20px;">' + (NS === 'all' ? esc(name(p[1])) + ' · ' : '') + esc(i.w) + '</span></span></li>'; }).join('') + '</ul>' + it.slice(0, NN).map(function (p, j) { return popBody(p[0], 'mynp-' + j); }).join('') +   // 팝업 글머리 줄 = Newfact 브리핑 팝업과 같은 행간 · 들여쓰기
      (it.length > NN ? '<button type="button" data-nmore style="cursor:pointer;display:flex;width:100%;justify-content:center;align-items:center;gap:6px;padding:12px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;color:#111;font:inherit;font-size:14px;line-height:20px;font-weight:700;">뉴스 ' + Math.min(10, it.length - NN) + '건 더 보기</button>' : '') + (NLEFT ? WAIT : '');
    if ((sc = $('[data-nbar]', b))) sc.scrollLeft = sx;
  }
  function newsAll() {
    var q = H.h.slice(); NLEFT = q.length; if (!q.length) return news();
    function next() { var x = q.shift(); if (!x) return; newsLoad(x).catch(function () { return { td: {}, wk: {}, items: [] }; }).then(function (o) { NW[x.m + x.t] = o; NLEFT--; news(); next(); }); }
    next(); next(); next();   // 한 번에 세 종목씩
  }
  function sched() {
    var b = $('#my-sched'); if (!b) return; var xs = H.h.filter(earn).sort(function (a, c) { return earn(a) < earn(c) ? -1 : 1; });
    b.innerHTML = xs.length ? cards(xs.map(function (x, i) { var e = earn(x), n = dday(e); return '<span style="' + K.row + (i ? K.sep : '') + '"><span style="display:flex;align-items:center;min-width:0;flex:1 1 auto;">' + logo(x, 22, 6) + '<b style="min-width:0;font-size:16px;line-height:24px;color:#111;overflow:hidden;text-overflow:ellipsis;">' + esc(name(x)) + '</b><span aria-hidden="true" style="margin:0 6px;color:#9CA3AF;">·</span><span style="flex:none;font-size:14px;color:' + NOTE + ';">실적 발표</span></span><span style="flex:none;display:inline-flex;align-items:center;gap:5px;font-size:16px;line-height:24px;color:#111;">' + (n <= 10 ? pill('area', n ? 'D-' + n : 'D-day') : '') + dshow(e) + '</span></span>'; }).join('')) : K.noSched;
  }

  /* ───────── 로그인 · 제목 줄 · 내가 쓴 글 ───────── */
  var ME = null, USER = null;
  function signIn() { return until(function () { return W.NFAuth; }).then(function (a) { return a.login(); }).then(function (u) { return who(u); }).catch(function (e) { var m = String((e && (e.code || e.message)) || ''); if (!/popup-closed|cancelled-popup/.test(m)) toast(/popup-blocked/.test(m) ? '로그인 창이 막혔습니다. 팝업 차단을 풀고 다시 눌러 주세요' : '로그인하지 못했습니다. 잠시 뒤 다시 눌러 주세요'); throw e; }); }
  function who(u) { USER = u || null; ME = null; if (!u) { signed(); return Promise.resolve(); } title(); settings();   // 로그인한 것은 바로 보인다 — 별명 · 그림은 내 정보가 오면
    return until(function () { return W.NFBoard && W.NFBoard.me && W.NFBoard; }).then(function (b) { return b.me(); }).then(function (m) { if (USER === u) ME = m; }).catch(function () {}).then(function () { if (USER === u) signed(); }); }
  function face(z) { return ME && !ME.owner && ME.nick && W.NFBoard ? '<img src="' + esc(W.NFBoard.avatar(ME)) + '" alt="" width="' + z + '" height="' + z + '" style="flex:none;width:' + z + 'px;height:' + z + 'px;border-radius:50%;object-fit:cover;background:#F1F5F9;">' : '<span style="flex:none;display:flex;align-items:center;justify-content:center;width:' + z + 'px;height:' + z + 'px;border-radius:50%;background:#F1F5F9;color:' + NOTE + ';"><svg viewBox="0 0 24 24" width="' + Math.round(z * .62) + '" height="' + Math.round(z * .62) + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + K.icon.my + '</svg></span>'; }
  function nick() { return ME && ME.owner ? 'Newfact 운영자' : (ME && ME.nick) || '내 계정'; }
  function outBtn() {   // 설정 제목 줄 오른쪽 `로그아웃` — 전체 메뉴 버튼 앞, 같은 테두리 · 같은 높이 36
    var h = $('.pr-sticky'), o = $('[data-my-out]'); if (!h || !USER) { if (o) o.remove(); return; } if (o) return;
    o = X.textBtn('로그아웃'); o.setAttribute('data-my-out', ''); o.setAttribute('data-act', 'logout'); X.titleBtn(o);
  }
  function title() {
    if (V === 'set') outBtn();
    if (V) return; var h = $('.pr-sticky'), old = h && $('[data-my-who]', h), w = X.titleWho('button', face(32), USER ? nick() : '로그인'); if (!w || old) return;
    if (!$('.menu-set')) { var g = D.createElement('a'); g.className = 'pr-back'; g.href = url('set'); g.setAttribute('aria-label', '설정'); g.style.marginRight = '6px'; g.innerHTML = K.icon.gear; X.titleBtn(g); }   // 알림 · 설정은 전체 메뉴에 있다 — 메뉴에 아직 없는 테마에서만 설정을 여기에 둔다
    w.onclick = function () { if (!USER) signIn().catch(function () {}); else location.href = url('set'); };
  }
  function signed() { title(); posts(); settings(); if (V === 'move') move(MV); }
  function posts() {
    var b = $('#my-posts'); if (!b) return;
    if (!USER) { b.innerHTML = K.noPosts; return; }
    if (!ME || !W.NFBoard) { b.innerHTML = small('글을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.', 'padding:20px 6px;'); return; }
    if (b.__u === USER.uid) return; b.__u = USER.uid; b.innerHTML = '<div class="comments"></div>'; W.NFBoard.mine(b.firstChild);
  }

  /* ───────── 설정 ───────── */
  function sname(n, s) { return '<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + n + '</span>' + (s ? '<span style="display:block;font-size:14px;line-height:20px;color:' + NOTE + ';word-break:keep-all;">' + s + '</span>' : '') + '</span>'; }
  function scard(xs) { return '<div data-cards="1" style="margin:0 0 8px;"><span style="' + K.multi + '">' + xs.map(function (h, i) { return '<span style="' + K.row + (i ? K.sep : '') + 'white-space:normal;">' + h + '</span>'; }).join('') + '</span></div>'; }
  function act(n, k, red) { return '<button type="button" data-act="' + k + '" style="display:block;width:100%;padding:0;border:0;background:none;text-align:left;font:inherit;font-size:16px;line-height:24px;font-weight:700;color:' + (red ? UP : '#111') + ';cursor:pointer;">' + n + '</button>'; }
  function golink(n, h) { return '<a href="' + h + '" style="display:flex;justify-content:space-between;align-items:center;width:100%;color:#111;text-decoration:none;">' + sname(n) + K.icon.chev + '</a>'; }
  function hd(t) { return '<div role="heading" aria-level="2" style="margin:28px 0 11px;padding-left:6px;font-size:20px;line-height:28px;font-weight:700;color:#111;">' + t + '</div>'; }
  function settings() {
    var b = $('#my-set'); if (!b) return; var h = '';
    if (USER) h += scard(['<span style="display:flex;align-items:center;gap:12px;min-width:0;">' + face(48) + '<b style="min-width:0;font-size:17px;line-height:26px;color:#111;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(nick()) + '</b></span>' + (ME && !ME.owner ? btn('편집', 'data-act="prof"', 'flex:none;font-size:14px;padding:6px 12px;') : '')]);
    h += '<div style="height:16px;"></div>' + scard([sname('홈 첫 화면', '홈을 열면 먼저 보이는 시장입니다. 보유 종목의 미국 · 한국 순서도 이 시장이 먼저입니다.') + sw('data-set-home', [['us', '미국'], ['kr', '한국']], homeM(), '홈 첫 화면').replace('class="mkt-tabs', 'style="flex:none;" class="mkt-tabs')]);
    var mv = K.move ? [golink('다른 기기로 옮기기', url('move'))] : [];
    h += hd('계정') + scard(USER ? mv.concat([act('이 브라우저에서 모두 지우기', 'wipe', 1)], ME && !ME.owner ? [act('탈퇴하고 모든 내용 지우기', 'leave', 1)] : [], ME && ME.owner ? [act('운영 현황', 'ops')] : []) : [act('로그인', 'login')].concat(mv, act('이 브라우저에서 모두 지우기', 'wipe', 1)));
    b.innerHTML = h;
  }
  function pop(k) { var p = $('[data-mi-pop="' + k + '"]'); if (!p) { var d = D.createElement('div'); d.innerHTML = K.pops[k]; p = $('[data-mi-pop]', d); D.body.appendChild(p); } p.hidden = false; lock(true); }
  function doAct(k) {
    if (k === 'login') signIn().catch(function () {});
    else if (k === 'prof') W.NFBoard.editProfile(); else if (k === 'leave') W.NFBoard.leave(); else if (k === 'ops') { if (W.NFAuth.ops) W.NFAuth.ops(); } else pop(k);
  }
  function wipe() { ['as-holdings', 'as-watch', 'as-watch-g', 'as-recent', 'as-home-mkt', 'as-alert-seen-us', 'as-alert-seen-kr', GK].forEach(function (k) { try { localStorage.removeItem(k); } catch (e) {} }); try { Object.keys(sessionStorage).forEach(function (k) { if (!k.indexOf(NK)) sessionStorage.removeItem(k); }); } catch (e) {} location.replace(url('')); }

  /* ───────── 알림 — 이번 주 주요 일정(토 · 일에는 다음 주) ───────── */
  function schedule() { var G = 'red6keep-droid/alphascope'; return K.sched ? Promise.resolve(K.sched) : X.getJ(['https://raw.githubusercontent.com/' + G + '/gh-pages/schedule.json', 'https://cdn.jsdelivr.net/gh/' + G + '@gh-pages/schedule.json']); }
  function alertPage() {
    var b = $('#my-alert'); if (!b) return; b.innerHTML = WAIT;
    schedule().then(function (s) {
      var t = today(), w = s.weeks.filter(function (x) { return x.to >= t; })[0]; if (!w) throw 0;
      var read = []; w.days.forEach(function (d) { var n = dday(d.day); if (n >= 0 && n <= SOON) d.items.forEach(function (i) { if ((i.m || []).length) read.push(d.day + i.w); }); });
      try { localStorage.setItem('as-alert-read', JSON.stringify(read)); } catch (e) {} if (W.nfBell) W.nfBell();   // 본 것으로 적으면 전체 메뉴 종의 빨간 숫자가 사라진다(테마 bell). 새로 사흘 앞에 든 일정은 다시 센다
      b.innerHTML = '<div role="heading" aria-level="2" style="margin:16px 0 4px;padding-left:6px;font-size:20px;line-height:28px;font-weight:700;color:#111;">' + esc(w.name) + ' 주요 일정</div>' +
        (w.days.length ? w.days.map(function (d) {
          return '<div style="margin:20px 0 8px;padding-left:6px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + (+d.day.slice(5, 7)) + '월 ' + (+d.day.slice(8)) + '일 (' + esc(d.wd) + ')</div>' +
            scard(d.items.map(function (i) { return '<span style="min-width:0;font-size:16px;line-height:24px;color:#111;word-break:keep-all;">' + esc(i.w) + '</span>' + (i.t ? '<span style="flex:none;font-size:14px;line-height:24px;color:' + NOTE + ';white-space:nowrap;">' + esc(i.t) + '</span>' : ''); }));
        }).join('') : small('이번 주 주요 일정이 없습니다.', 'padding:20px 0;'));
    }).catch(function () { b.innerHTML = small('일정을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.', 'padding:20px 0;'); });
  }

  /* ───────── 다른 기기로 옮기기 ───────── */
  var MV = 'start', GOT = null, UNTIL = 0;
  function ls(k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function kd(ms) { var t = new Date(ms + 324e5); return (t.getUTCMonth() + 1) + '월 ' + t.getUTCDate() + '일'; }
  function bundle() { return { v: 1, h: H, w: ls('as-watch') || [], wg: ls('as-watch-g') || {}, home: homeM() }; }
  function mrows(o) {
    var w = o.w || [], h = clean(o.h).h, l = function (n, v, t, f) { return '<details data-acc="1" style="display:block;' + (f ? '' : K.sep) + '"><summary style="list-style:none;cursor:pointer;' + K.row + '"><span class="mv-lab">' + n + '</span><span style="display:inline-flex;align-items:center;gap:4px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + v + K.fold + '</span></summary><div style="padding:0 12px 12px;font-size:14px;line-height:22px;color:' + NOTE + ';white-space:normal;word-break:keep-all;">' + t + '</div></details>'; };
    var nm = function (xs) { return xs.length ? esc(xs.map(name).join(' · ')) + '<br>' : ''; };
    return '<div data-cards="1" style="margin:0 0 8px;"><span style="' + K.multi + '">' + l('보유 종목', h.length + '개', nm(h) + '수량 · 평균 매수가 · 매수 · 매도 기록 · 메모 · 현금', 1) + l('관심 종목', w.length + '개', nm(w) + '그룹 이름 · 차례') + l('설정', '', '홈 첫 화면') + '</span></div>';
  }
  function mdone(img, t, s) { return '<div style="display:flex;flex-direction:column;justify-content:center;align-items:center;min-height:calc(100svh - 240px);text-align:center;"><img src="' + K.stk + 'c_' + img + '.webp" alt="" width="96" height="96" style="width:96px;height:96px;object-fit:contain;"><div style="margin-top:12px;font-size:18px;line-height:27px;font-weight:700;color:#111;">' + t + '</div><div style="margin-top:4px;font-size:15px;line-height:23px;color:' + NOTE + ';word-break:keep-all;">' + s + '</div></div>'; }
  function move(k) {
    var b = $('#my-move'); if (!b) return; MV = k; var tt = function (t) { return '<div style="margin:16px 0 8px;padding:0 6px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + t + '</div>'; }, bb = function (x, y) { return '<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:12px 0 16px;">' + x + y + '</div>'; };
    if (k === 'start') b.innerHTML = '<p style="' + K.lead + '">폰 · PC 를 바꿀 때 같은 구글 계정으로 옮깁니다.</p>' + tt('이 기기의 내용') + mrows(bundle()) +
      '<div data-cards="1" style="margin:0 0 8px;"><span style="' + K.multi + '"><details data-acc="1" style="display:block;"><summary style="list-style:none;cursor:pointer;' + K.row + '"><span class="mv-lab">읽어보세요</span>' + K.fold + '</summary><ul style="margin:0;padding:0 12px 6px 20px;list-style:none;font-size:15px;color:#333;white-space:normal;word-break:keep-all;">' + dots(['보낸 내용은 10일 동안 보관하고, 받으면 지웁니다.', '다시 보내면 앞서 보낸 내용은 새 내용으로 바뀝니다.', '보내도 이 기기에 적어 둔 내용은 그대로 남습니다.', '운영자는 보낸 내용을 열람하지 않습니다.']) + '</ul></details></span></div>' +
      '<label style="display:flex;align-items:flex-start;gap:8px;padding:6px;font-size:15px;line-height:22px;color:#333;word-break:keep-all;cursor:pointer;"><input type="checkbox" data-mv-agree style="flex:none;width:18px;height:18px;margin:2px 0 0;accent-color:#111;"><span>위 내용을 다른 기기로 옮기는 데에만 쓰고 10일 안에 지우는 데 동의합니다.</span></label>' +
      bb(btn('보내기', 'data-mv-send', 'background:#F97316;border-color:#F97316;color:#fff;'), btn('받아 오기', 'data-mv-recv'));
    if (k === 'sent') b.innerHTML = mdone('up_walk', '보냈습니다', '다른 기기에서 이 화면을 열고 <b style="color:#111;">받아 오기</b>를 누르세요.<br>' + kd(UNTIL) + '까지 보관합니다.');
    if (k === 'recv') b.innerHTML = tt(kd(GOT.sent) + '에 보낸 내용') + mrows(GOT.o) + small('받으면 이 기기의 내용이 이 내용으로 바뀝니다.', 'margin:8px 0 0;') + bb(btn('취소', 'data-mv-back'), btn('이 내용으로 바꾸기', 'data-mv-take', 'background:#F97316;border-color:#F97316;color:#fff;'));
    if (k === 'got') b.innerHTML = mdone('down_thumb', '받아 왔습니다', '보유 종목 · 관심 종목 · 설정을 바꿨습니다.<br>보관한 내용은 지웠습니다.');
  }
  function api(me, body) { return W.NFAuth.token().then(function (t) { return fetch(API + '/v1/transfer', { method: me, headers: { Authorization: 'Bearer ' + t, 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined }); }).then(function (r) { if (!r.ok) throw new Error('api ' + r.status); return r.json(); }); }
  function need(f) { return (USER ? Promise.resolve() : signIn()).then(f); }
  function moveClick(e) {
    var b = e.target.closest('[data-mv-send],[data-mv-recv],[data-mv-back],[data-mv-take]'); if (!b) return;
    var err = function () { b.disabled = false; if (USER) toast('연결하지 못했습니다. 잠시 뒤 다시 눌러 주세요'); };
    if (b.hasAttribute('data-mv-back')) return move('start');
    if (b.hasAttribute('data-mv-send')) { if (!$('[data-mv-agree]').checked) return toast('동의에 표시해 주세요'); b.disabled = true; need(function () { return api('PUT', { agree: true, data: JSON.stringify(bundle()) }); }).then(function (r) { UNTIL = r.until; move('sent'); }).catch(err); return; }
    if (b.hasAttribute('data-mv-recv')) { b.disabled = true; need(function () { return api('GET'); }).then(function (r) { b.disabled = false; var o = r.data && JSON.parse(r.data); if (!o || o.v !== 1) return toast('보관된 내용이 없습니다. 10일이 지났거나 이미 받았습니다'); GOT = { sent: r.sent, o: o }; move('recv'); }).catch(err); return; }
    b.disabled = true; var o = GOT.o;
    try { localStorage.setItem(HKEY, JSON.stringify(clean(o.h))); localStorage.setItem('as-watch', JSON.stringify((Array.isArray(o.w) ? o.w : []).slice(0, 100))); localStorage.setItem('as-watch-g', JSON.stringify(o.wg || {})); if (o.home === 'us' || o.home === 'kr') localStorage.setItem('as-home-mkt', o.home); } catch (x) { return err(); }
    H = HD.use(load()); api('DELETE').then(function () { move('got'); }, function () { move('got'); var s = $('#my-move'); s.innerHTML = s.innerHTML.replace('보관한 내용은 지웠습니다.', '보관한 내용은 10일 안에 지워집니다.'); });
  }

  /* ───────── 관심 종목 빈 화면 = MY 꼴로(목록 · 검색 창은 stock_lists.js 그대로) ───────── */
  function watchEmpty() { var e = $('#sl-watch [data-sl-empty]'); if (!e || e.__my) return !!e; e.__my = 1; var f = e.firstElementChild; if (f) f.outerHTML = K.noWatch; return true; }

  /* ───────── 누르기 ───────── */
  D.addEventListener('click', function (e) {
    var t = e.target, b; if (!t.closest) return;
    if (t.closest('[data-ms-add]')) { e.preventDefault(); openSheet(); return; }
    if ((b = t.closest('[data-ct]'))) { CT = b.getAttribute('data-ct'); $$('[data-ct]').forEach(function (x) { x.setAttribute('aria-selected', x === b); }); pane(); return; }
    if ((b = t.closest('[data-hbell]'))) { BELL[CT] = !favOpen(CT); try { localStorage.setItem('as-alert-seen-' + CT, akey(CT)); } catch (x) {} pane(); return; }
    if ((b = t.closest('[data-nf]'))) { NS = b.getAttribute('data-nf'); NN = 5; news(); return; }
    if (t.closest('[data-nmore]')) { NN += 10; news(); return; }
    if ((b = t.closest('[data-act]'))) { doAct(b.getAttribute('data-act')); return; }
    if ((b = t.closest('[data-set-home]'))) { try { localStorage.setItem('as-home-mkt', b.getAttribute('data-set-home')); } catch (x) {} settings(); location.reload(); return; }   // 누르면 바로 저장 — 아래 메뉴 · 로고의 홈 주소는 테마가 페이지를 열 때 정하므로 다시 읽어 맞춘다
    if (t.closest('[data-my-login]')) { signIn().catch(function () {}); return; }
    if ((b = t.closest('[data-mi-close],[data-mi-pop]'))) { var p = b.closest('[data-mi-pop]'); if (b !== p || t === p) { p.hidden = true; lock(false); if (p.getAttribute('data-mi-pop') === 'saved') { var af = AFTER; AFTER = null; p.remove(); if (af) af(); return; } if (b.classList.contains('cv-tyes')) { var w = p.getAttribute('data-mi-pop'); if (w === 'wipe') wipe(); if (w === 'logout') until(function () { return W.firebase && W.firebase.auth; }).then(function () { return W.firebase.auth().signOut(); }).then(function () { location.replace(url('')); }); } } return; }
    if ((b = t.closest('[data-cash]'))) { H.cash = { k: num($('[data-ck]').value), d: num($('[data-cd]').value) }; if (save()) { DIRTY = true; ['us', 'kr'].forEach(edit); say('보유 현금을 저장했습니다', function () { location.href = url(''); }); } return; }   // 확인을 누르면 MY 로
    editClick(e); moveClick(e);
  });
  D.addEventListener('input', function (e) { var b = e.target.closest && e.target.closest('#my-ed-us,#my-ed-kr'); if (b && e.target.tagName === 'INPUT') { e.target.style.borderColor = '#6B7280'; preview(b); } });
  D.addEventListener('input', function (e) { var i = e.target; if (i.getAttribute && i.getAttribute('data-u')) unitLive(i); });
  D.addEventListener('focusin', function (e) { var i = e.target; if (i.getAttribute && i.getAttribute('data-u')) { var v = bare(i); if (v !== i.value) i.value = v; } });
  D.addEventListener('focusout', function (e) { var i = e.target; if (i.getAttribute && i.getAttribute('data-u')) unitOn(i); });
  D.addEventListener('keydown', function (e) { if (e.key === 'Escape' && $('[data-ms-sheet].on')) closeSheet(); if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches('a[role=button][tabindex]')) { e.preventDefault(); e.target.click(); } });
  W.addEventListener('storage', function (e) { if (e.key === HKEY && !OPEN) { H = HD.use(load()); all(); } });

  /* ───────── 시작 ───────── */
  var fail = false;
  function draw() { hold(); if (W.nfMyReport) W.nfMyReport($('#my-report')); ['us', 'kr'].forEach(edit); cash(); sched(); }
  function all() {
    var ms = mkts(), us = ms.indexOf('us') >= 0 || !!(H.cash && H.cash.d > 0); fail = false; draw();
    return Promise.all(ms.map(list).concat(us ? [fxLoad()] : [])).then(function () { one(); draw(); }, function () { fail = true; draw(); throw 0; }).then(function () {
      if (V === 'news') newsAll(); if (V === 'set' || V === 'move' || V === 'alert') return;
      return Promise.all(allStocks().map(function (x) { return stock(x.m, x.t); }).concat(V ? [] : ms.map(bench))).then(function () { if (!OPEN) draw(); });
    }).catch(function (e) { if (e) console.error('[MY]', e); if (V === 'news') { news(); sched(); } });
  }
  W.NFMy = { H: function () { return H; }, F: F, B: B, posAt: posAt, fxAt: fxAt, sells: sells, name: name, line: line, ud: ud, cards: cards, tip: tip, sw: sw, K: K, r1: r1, pctS: pctS, wonH: wonH, krw: krw, sector: function (x) { var r = row(x); return (r && r.s) || (r && L[x.m].etf[x.t] ? 'ETF' : '기타'); }, dayMove: dayMove, toEnd: toEnd, today: today, logo: logo, order: order };
  if (V === 'set') settings();
  if (V === 'alert') alertPage();
  if (!V && H.h.length) schedule().then(function (s) { SCH = s; pane(); }).catch(function () {});   // 못 받으면 일정 줄만 없다
  if (V === 'move') { move('start'); Promise.all(['us', 'kr'].map(list)).then(function () { move(MV); }, function () {}); }
  all();
  if (V === '') { posts(); (function w(n) { if (!watchEmpty() && n) setTimeout(function () { w(n - 1); }, 200); })(100); }
  W.addEventListener('nf-me', function () { if (USER) who(USER); });   // 프로필을 저장한 뒤(board.js) — 고른 그림 · 별명을 바로 보인다
  function late() {
    title();
    var was = flag('as-signed');   // 로그인 신호는 늘 듣는다(다른 곳에서 로그인해도 따라 바뀌게) · 로그인 도구는 로그인해 둔 기기에서만 부른다
    until(function () { return W.NFAuth; }).then(function (a) { a.onChange(function (u) { if ((u && u.uid) !== (USER && USER.uid)) who(u); }); if (was) return a.ready().then(function () { return who(a.user()); }); }).catch(function () { signed(); });
    if (V === 'move' && sp.get('r') === '1') $('[data-mv-recv]').focus();
  }
  if (D.readyState === 'complete') late(); else W.addEventListener('load', function () { setTimeout(late, 0); });
})();
