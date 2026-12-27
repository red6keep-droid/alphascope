/* MY 페이지 /p/my.html — 화면 확정본 = mock_my_page.py · mock_my_stocks.py, 게시 = publish_my_page.py(디자인 조각을 window.NF_MY_K 로 넣어 줌).
   한 페이지가 주소 끝 ?v= 로 다섯 화면: (없음) MY · edit 보유 종목 편집 · set 설정 · move 다른 기기로 옮기기 · news 보유 종목 뉴스.
   저장 = 이 브라우저 localStorage `as-holdings` 하나(서버 0). 옮길 때만 api.newfact.app /v1/transfer 에 사본 하나(10일).
     { v:1, h:[{m,t,q,a,g,s,u}], log:[{i,d,k,m,t,q,p,rq,ra,fx,w,n}], cash:{k,d}|null, fx:{날짜:원/달러} }
       h   = 지금 보유(시장 · 코드 · 수량 · 평균 매수가 · 목표가 · 손절가 · 고친 때)
       log = 고친 기록 — k: new 처음 적음 · buy 추가 매수 · sell 매도 · set 직접 수정 · del 삭제, rq · ra = 그 뒤 수량 · 평균. 자산 흐름 · 거래 · 수익 · 투자 분석이 여기서 센다
   자료 = 이미 공개한 파일만: <시장>/_lists.json(종가) · <시장>/<코드>.json(일봉 · 200일선 · 실적일 · 배당) · bench.json(지수) · gh-pages kr.json(환율). */
(function () {
  'use strict';
  var R = document.getElementById('nf-my'), K = window.NF_MY_K, NC = window.NFCandle;   // NC = 봉차트 파일(candle_chart.js)이 내놓는 봉 자료 · 작은 봉차트 함수
  if (!R || !K || !NC) return;
  var D = document, W = window, UP = K.up, DN = K.down, NOTE = '#6B7280', HERE = '/p/my.html';
  var sp = new URLSearchParams(location.search), V = sp.get('v') || '';
  if (!/^(edit|set|move|news)$/.test(V) || (V === 'move' && !K.move)) V = '';
  if (K.here) HERE = K.here;
  function url(v, more) { return HERE + (v ? '?v=' + v + (more || '') : ''); }
  var PAGES = K.local || 'https://alpha-scope.pages.dev/', CDN = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@';
  var HKEY = 'as-holdings', HMAX = 30, API = 'https://api.newfact.app';

  /* ───────── 공용 ───────── */
  function $(s, r) { return (r || D).querySelector(s); }
  function $$(s, r) { return [].slice.call((r || D).querySelectorAll(s)); }
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function today() { return new Date(Date.now() + 324e5).toISOString().slice(0, 10); }   // 한국 날짜
  function md(d) { return +d.slice(5, 7) + '.' + d.slice(8, 10); }
  function num(v) { var x = parseFloat(String(v || '').replace(/[,\s$원주]/g, '')); return isFinite(x) ? x : 0; }
  function n0(v) { return Math.round(Math.abs(v)).toLocaleString('en-US'); }
  function n2(v) { return Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function qty(q) { return (+q).toLocaleString('en-US', { maximumFractionDigits: 6 }); }
  function money(m, v) { return m === 'us' ? '$' + n2(v) : n0(v) + '원'; }
  function wonU(px, s) { return '<span style="font-weight:400;font-size:' + (px - (s || 2)) + 'px;"> 원</span>'; }
  function wonH(v, px, s) { return n0(v) + wonU(px, s); }
  function moneyH(m, v, px) { return m === 'us' ? '$' + n2(v) : wonH(v, px); }
  function tri(px) { return Math.round(px * 0.714); }
  function ud(v, html, px, notri) {
    var c = v > 0 ? UP : v < 0 ? DN : '#9CA3AF', t = notri ? '' : v > 0 ? '▲' : v < 0 ? '▼' : '';
    return '<span style="color:' + c + ';white-space:nowrap;">' + (t ? '<span data-tri="1" style="font-size:' + tri(px) + 'px;vertical-align:1px;margin-right:2px;">' + t + '</span>' : '') + html + '</span>';
  }
  function pctS(v) { return Math.abs(v) < 0.05 ? '0.0%' : (v > 0 ? '+' : '−') + Math.abs(v).toFixed(1) + '%'; }
  function r1(v) { return Math.round(v * 10) / 10; }
  function toast(t) { var o = $('.sl-toast'); if (o) o.remove(); var d = D.createElement('div'); d.className = 'sl-toast'; d.setAttribute('role', 'status'); d.innerHTML = '<span>' + esc(t) + '</span>'; D.body.appendChild(d); setTimeout(function () { d.remove(); }, 2600); }
  function flag(k) { try { return localStorage.getItem(k) === '1'; } catch (e) { return false; } }
  function tip(t) { return K.tip.split('%T%').join(esc(t)); }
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
  function cards(h, attr) { return '<div data-cards="1"' + (attr || '') + ' style="margin:0 0 8px;"><span data-grid="2" style="' + K.multi + '">' + h + '</span></div>'; }
  function small(t, st) { return '<p style="font-size:14px;line-height:22px;color:' + NOTE + ';margin:0 0 6px;padding-left:6px;word-break:keep-all;' + (st || '') + '">' + t + '</p>'; }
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
      cash: o.cash && typeof o.cash === 'object' ? { k: Math.max(0, +o.cash.k || 0), d: Math.max(0, +o.cash.d || 0) } : null,
      fx: o.fx && typeof o.fx === 'object' ? o.fx : {} };
  }
  var H = load(), FX = 0;
  function save() {
    try { localStorage.setItem(HKEY, JSON.stringify(H)); } catch (e) { toast('저장 공간이 모자라 저장하지 못했습니다'); return false; }
    try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) {}
    return true;
  }
  function find(m, t) { return H.h.filter(function (x) { return x.m === m && x.t === t; })[0]; }
  function lastFx() { var k = Object.keys(H.fx).sort(); return k.length ? +H.fx[k[k.length - 1]] : 0; }
  function fxAt(d) {   // 그날 환율 = 적어 둔 것 가운데 그날 이전 마지막, 없으면 가장 이른 것
    var k = Object.keys(H.fx).sort(), v = 0; k.forEach(function (x) { if (x <= d || !v) v = +H.fx[x]; }); return v || FX;
  }
  function note(k, x, o) {
    H.log.push({ i: Date.now().toString(36) + Math.random().toString(36).slice(2, 5), d: today(), k: k, m: x.m, t: x.t, q: o.q || 0, p: o.p || 0, pa: o.pa || 0, rq: o.rq, ra: o.ra, fx: x.m === 'us' ? (FX || lastFx()) : 0, w: o.w || '', n: (o.n || '').slice(0, 200) });
  }
  function cashMove(m, v) { if (!H.cash) return; var k = m === 'us' ? 'd' : 'k'; H.cash[k] = Math.max(0, Math.round((H.cash[k] + v) * 100) / 100); }
  function posAt(m, t, day) {   // 그날 끝에 가지고 있던 수량 · 평균
    var r = null; H.log.forEach(function (x) { if (x.m === m && x.t === t && x.d <= day) r = x; });
    return r && r.rq > 0 ? { q: r.rq, a: r.ra } : null;
  }
  function firstDay() { return H.log.reduce(function (a, x) { return !a || x.d < a ? x.d : a; }, ''); }
  function buyMore(x, q, p, why, memo) {
    var pa = x.a, nq = x.q + q; x.a = (x.q * x.a + q * p) / nq; x.q = nq; x.u = Date.now();
    note('buy', x, { q: q, p: p, pa: pa, rq: x.q, ra: x.a, w: why, n: memo }); cashMove(x.m, -q * p);
  }

  /* ───────── 자료 ───────── */
  var L = { us: null, kr: null }, F = {}, B = {}, busy = {};
  function getJ(us) {
    return us.reduce(function (p, u) { return p.catch(function () { return fetch(u, { cache: 'default' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }); }, Promise.reject());
  }
  function once(k, f) { return busy[k] || (busy[k] = f().catch(function (e) { delete busy[k]; throw e; })); }
  function file(m, f) { return getJ([PAGES + m + '/' + f].concat(K.local ? [] : [CDN + 'quick-' + m + '/' + m + '/' + f])); }
  function list(m) {
    return once('L' + m, function () { return file(m, '_lists.json').then(function (d) { var by = {}, etf = {}; (d.etf || []).forEach(function (r) { etf[r.t] = 1; }); (d.rows || []).concat(d.etf || []).forEach(function (r) { by[r.t] = r; }); L[m] = { d: d.d, by: by, etf: etf }; return L[m]; }); });
  }
  function fxLoad() {
    return once('fx', function () { return getJ([K.kr || CDN + 'gh-pages/kr.json']).then(function (d) {
      var f = (d.figures || []).filter(function (x) { return x.name === '원/달러 환율'; })[0];
      if (!f || !(f.v > 0)) throw 0; FX = f.v; if (H.h.length && H.fx[f.day] !== f.v) { H.fx[f.day] = f.v; save(); }
      return FX;
    }); }).catch(function () { FX = lastFx(); return FX; });
  }
  function stock(m, t) {   // {bars, ma200, earn, dv} — 파일이 없는 종목(ETF 등)은 종목 페이지의 봉차트 자료, 200일선은 일봉에서 계산
    return once('F' + m + t, function () {
      return file(m, encodeURIComponent(t) + '.json').then(function (d) { return { bars: NC.unpack(d), ma: d.ma200, earn: d.earn && d.earn.date, dv: d.dv || [], news: d.news || [] }; }).catch(function () {
        var r = L[m] && L[m].by[t]; if (!r || !r.u || K.local) return {};
        return fetch(r.u).then(function (x) { if (!x.ok) throw 0; return x.text(); }).then(function (h) { return { bars: NC.fromPage(h), dv: [] }; });
      }).then(function (o) {
        if (o.bars && !(o.ma > 0) && o.bars.length >= 200) o.ma = o.bars.slice(-200).reduce(function (a, b) { return a + b[4]; }, 0) / 200;
        F[m + t] = o; return o;
      }).catch(function () { F[m + t] = {}; return {}; });
    });
  }
  function bench(m) {
    return once('B' + m, function () { return file(m, 'bench.json').then(function (d) { var x = m === 'us' ? d.US : d.KOSPI, t0 = Date.parse(x.d0 + 'T00:00:00Z'); B[m] = x.px.map(function (p, i) { return [new Date(t0 + x.dd[i] * 864e5).toISOString().slice(0, 10), p]; }); return B[m]; }); }).catch(function () { B[m] = null; });
  }
  function mkts() { var o = {}; H.h.concat(H.log).forEach(function (x) { o[x.m] = 1; }); return Object.keys(o); }
  function homeM() { var m = ''; try { m = localStorage.getItem('as-home-mkt'); } catch (e) {} return m === 'kr' ? 'kr' : 'us'; }
  function order() { return homeM() === 'kr' ? ['kr', 'us'] : ['us', 'kr']; }
  function row(x) { return (L[x.m] && L[x.m].by[x.t]) || null; }
  function name(x) { var r = row(x); return r ? r.n : x.t; }
  function href(x) { var r = row(x); return r && r.u ? r.u : '/p/stock.html?s=' + encodeURIComponent(x.t); }
  function krw(m, v, fx) { return m === 'us' ? v * (fx || FX) : v; }
  function priced() { return H.h.filter(function (x) { return row(x) && row(x).p > 0 && (x.m !== 'us' || FX); }); }
  function allStocks() { var o = {}; H.h.concat(H.log).forEach(function (x) { o[x.m + x.t] = x; }); return Object.keys(o).map(function (k) { return o[k]; }); }

  function logo(x, z, gap) {
    var r = row(x) || {}, st = 'display:inline-block;flex:none;width:' + z + 'px;height:' + z + 'px;border-radius:50%;vertical-align:0;margin-right:' + gap + 'px;';
    if (r.lg) return '<img src="' + K.logo + esc(r.lg) + '?v=' + K.logoVer + '" alt="" width="' + z + '" height="' + z + '" loading="lazy" style="' + st + 'background:#fff;object-fit:cover;outline:1px solid #E2E8F0;outline-offset:-1px;">';
    var n = 0; String(x.t).split('').forEach(function (c) { n += c.charCodeAt(0); }); var c = K.badge[n % K.badge.length];
    return '<span aria-hidden="true" style="' + st + 'line-height:' + z + 'px;background:' + c[0] + ';color:' + c[1] + ';font-size:' + Math.max(8, Math.round(z * .42)) + 'px;font-weight:700;text-align:center;overflow:hidden;">' + esc(x.t.replace(/[-.]/g, '').slice(0, 2)) + '</span>';
  }
  function left(x, sub, attr) {
    return '<span' + (attr || '') + ' style="display:flex;align-items:center;min-width:0;flex:1 1 auto;"><span style="flex:none;display:flex;align-items:center;">' + logo(x, 35, 11) + '</span><span style="min-width:0;padding-right:8px;">' +
      '<span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + esc(name(x)) + '</span>' +
      '<span style="display:block;margin-top:3px;font-size:14px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + sub + '</span></span></span>';
  }

  /* ───────── 뼈대 — 테마 탭 장치보다 먼저 넣는다(탭은 테마가 h2 로 만든다) ───────── */
  var WAIT = '<p style="font-size:15px;line-height:24px;color:' + NOTE + ';margin:12px 0;padding-left:6px;">불러오는 중…</p>';
  function tab(n, id, h) { return '<h2 data-tab="' + n + '">' + n + '</h2><div id="' + id + '">' + (h == null ? WAIT : h) + '</div>'; }
  var HEADS = { edit: '보유 종목 편집', set: '설정', move: '다른 기기로 옮기기', news: '내 보유 종목 뉴스' };
  function skeleton() {
    var lead = '<span data-lead="1" hidden></span>' + (V ? '<span data-head-title="' + HEADS[V] + '" data-title-back="' + url(V === 'move' ? 'set' : '') + '" hidden></span>' : '');
    if (V === 'edit') return lead + order().filter(function (m) { return H.h.some(function (x) { return x.m === m; }); }).map(function (m) { return tab(m === 'us' ? '미국 종목' : '한국 종목', 'my-ed-' + m); }).join('') + tab('보유 현금', 'my-cash');
    if (V === 'news') return lead + tab('뉴스', 'my-news') + tab('일정', 'my-sched');
    if (V) return lead + '<div id="my-' + V + '"></div>';
    return lead + tab('보유종목', 'my-hold', H.h.length ? null : K.hero) + (H.log.filter(function (x) { return x.k === 'buy' || x.k === 'sell'; }).length >= 3 ? tab('투자분석', 'my-report') : '') +   // 투자분석 탭 = 추가 매수 · 매도를 합쳐 3번 이상 적은 뒤에만(12-27 사용자: 조건이 안 되면 탭을 보이지 않는다)
       '<div id="as-lists"></div><span class="sl-title-day" hidden></span>' + tab('관심종목', 'sl-watch') + tab('내가 쓴 글', 'my-posts');
  }
  R.innerHTML = skeleton();

  /* ───────── 보유 종목 : 맨 위 카드 ───────── */
  var RG = 'display:grid;grid-template-columns:auto 1fr auto auto;column-gap:10px;align-items:baseline;font-size:15px;line-height:22px;color:#333;font-weight:400;';
  function grand() {
    var P = priced(), T = { us: [0, 0, 0], kr: [0, 0, 0] };
    P.forEach(function (x) { var t = T[x.m]; t[0] += krw(x.m, x.q * x.a); t[1] += krw(x.m, x.q * row(x).p); t[2]++; });
    var cost = T.us[0] + T.kr[0], val = T.us[1] + T.kr[1], g = val - cost, kind = g > 0 ? 'positive' : g < 0 ? 'negative' : 'neutral', c = K.card[kind];
    if (!P.length) return '';
    function cell(n, amt, rate) { return '<span style="white-space:nowrap;font-size:14px;color:' + NOTE + ';padding-left:3px;">' + n + '</span><span></span><span style="white-space:nowrap;text-align:right;">' + (rate || '') + '</span><span style="white-space:nowrap;text-align:right;">' + amt + '</span>'; }
    function gl(n, g, base) { return cell(n, ud(g, wonH(g, 15), 15, true), ud(g, Math.abs(g / base * 100).toFixed(1) + '%', 15)); }
    var rule = '<span aria-hidden="true" style="grid-column:1/-1;height:1px;background:' + c[1] + ';margin:8px 0;"></span>';
    var h = '<span style="grid-column:1/-1;text-align:right;white-space:nowrap;font-size:14px;color:' + NOTE + ';">' + wonH(cost, 14) + '</span>' + gl('수익 금액', g, cost);
    var first = true;
    order().forEach(function (m) { if (!T[m][2]) return; h += (first ? rule : '') + gl((m === 'us' ? '미국 ' : '한국 ') + T[m][2] + '종목', T[m][1] - T[m][0], T[m][0]); first = false; });
    var cash = H.cash ? H.cash.k + H.cash.d * FX : 0;
    if (cash > 0) h += rule + cell('현금', wonH(cash, 15), '<span style="font-size:14px;color:' + NOTE + ';">비중 ' + (cash / (val + cash) * 100).toFixed(1) + '%</span>');
    var top = '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;padding-left:3px;">총 평가 금액</span><span style="display:inline-flex;align-items:center;white-space:nowrap;"><span style="font-size:21px;line-height:28px;font-weight:800;color:' + (g > 0 ? UP : g < 0 ? DN : '#111') + ';">' + wonH(val, 21, 4) + '</span>' + K.efold[kind] + '</span></div>';
    var card = '<div data-cards="1">' + K.dcard[kind].replace('%T%', function () { return '<details data-acc="1" data-grand="1" open><summary style="list-style:none;cursor:pointer;display:block;">' + top + '</summary><div style="' + RG + 'margin:6px 0 0;">' + h + '</div></details>'; }) + '</div>';
    return card + weight(T.us[1], T.kr[1], cash);
  }
  function weight(us, kr, cash) {
    var all = us + kr + cash, seg = [['미국 주식', us, K.wcol.us], ['한국 주식', kr, K.wcol.kr], ['현금', cash, K.wcol.cash]].filter(function (x) { return x[1] > 0; });
    var bar = seg.map(function (x) { var w = x[1] / all * 100; return '<span style="display:block;width:' + w.toFixed(1) + '%;background:' + x[2][0] + ';color:' + x[2][1] + ';font-size:14px;font-weight:700;text-align:center;line-height:24px;overflow:hidden;white-space:nowrap;">' + (w >= 8 ? Math.round(w) + '%' : '') + '</span>'; }).join('');
    var leg = seg.map(function (x) { return '<span style="display:inline-flex;align-items:center;gap:5px;margin:0 12px 0 0;white-space:nowrap;"><span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:' + x[2][0] + ';"></span>' + x[0] + ' ' + Math.round(x[1] / all * 100) + '%</span>'; }).join('');
    return '<div class="ms-wt"><div><div style="margin:0 0 8px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:12px 12px 9px;"><span style="font-size:14px;line-height:20px;color:#111;font-weight:700;display:block;">주식 비중 ' + Math.round((us + kr) / all * 100) + '%</span>' +
      '<span style="display:flex;width:100%;height:24px;border-radius:6px;overflow:hidden;background:#F1F5F9;margin:5px 0 8px;">' + bar + '</span><span style="display:block;padding-left:10px;font-size:13px;line-height:24px;color:' + NOTE + ';margin:0 0 5px;">' + leg + '</span></div></div></div>';
  }

  /* ───────── 종목 줄 · 알림 ───────── */
  function dday(d) { return Math.round((Date.parse(d) - Date.parse(today())) / 864e5); }
  function earn(x) { var e = (F[x.m + x.t] || {}).earn; return e && dday(e) >= 0 ? e : ''; }
  function alerts(x) {
    var r = row(x), o = [], e = earn(x), n = newsGet(x), T = 'font-size:14px;line-height:20px;color:#333;white-space:normal;word-break:keep-all;min-width:0;', RW = 'display:flex;align-items:center;gap:8px;min-height:31px;';
    function lv(k, kind, nm, v) { o.push([k + v, '<span style="display:block;">' + pill(kind, nm) + '<span style="display:block;margin-top:4px;' + T + '">종가 ' + money(x.m, r.p) + ' · 적어 둔 ' + nm.slice(0, 3) + ' ' + money(x.m, v) + '</span></span>']); }
    if (r && x.s > 0 && r.p < x.s) lv('s', 'negative', '손절가 아래', x.s);
    if (r && x.g > 0 && r.p > x.g) lv('g', 'positive', '목표가 위', x.g);
    var bad = n ? n.items.filter(function (i) { return i.k === 'negative'; }) : [];
    if (bad.length) o.push(['n' + bad[0].tm, '<details data-acc="1"><summary style="' + RW + 'list-style:none;cursor:pointer;"><span style="display:flex;align-items:center;gap:8px;min-width:0;">' + pill('negative', '하락 요인 ' + bad.length + '건') + '<span style="' + T + '">최근 7일 뉴스</span></span>' + K.plus + '</summary><span style="display:block;margin:2px 0 0;">' +
      bad.map(function (i, j) { return '<span style="display:block;padding:8px 0;' + (j ? 'border-top:1px solid #E2E8F0;' : '') + '"><span style="display:block;font-size:15px;line-height:22px;color:#111;white-space:normal;word-break:keep-all;">' + esc(i.t) + '</span><span style="display:block;margin-top:2px;font-size:13px;line-height:19px;color:' + NOTE + ';">' + esc(i.w) + '</span></span>'; }).join('') + '</span></details>']);
    if (e && dday(e) <= 10) o.push(['e' + e, '<span style="' + RW + '">' + pill('area', '실적 발표') + '<span style="' + T + '">' + md(e) + '(' + '일월화수목금토'.charAt(new Date(e + 'T00:00:00Z').getUTCDay()) + ')</span></span>']);
    return o;
  }
  /* 종목 줄 = 넘겨보기(mock_my_stocks.swipe_card · SWIPE_CSS 와 같은 꼴) — 왼쪽 칸 · 알림 내용은 밀리는 상자 밖(고정), 오른쪽은 지금 가격(추세 · 오늘 등락 / 종가) → 밀면 내 수익(수익률 / 수익금) */
  function usdS(v, px, ratio) { return '<span style="font-size:' + Math.round(px * (ratio || .8)) + 'px;vertical-align:1px;">$</span>' + n2(v); }
  function rows(m) {
    var TOP = 'display:flex;align-items:center;gap:8px;font-size:14px;line-height:22px;', xs = H.h.filter(function (x) { return x.m === m; }), inner = '<span class="ms-swb"></span>', over = '';
    xs.forEach(function (x, i) {
      var r = row(x), al = alerts(x), f = F[x.m + x.t], gr = 2 * i + 1, at = ' data-row-link="1" data-href="' + esc(href(x)) + '" style="grid-row:' + gr + ';', cell = function (k, h) { return '<span' + at + '" class="ms-swg ' + k + '">' + h + '</span>'; };
      if (i) inner += '<span class="ms-sws" style="grid-row:' + gr + ';"></span>';
      if (r) { var g = (r.p - x.a) * x.q, up = f && f.ma > 0 ? r.p > f.ma : null, c = r.r > 0 ? UP : r.r < 0 ? DN : '#111';
        inner += cell('now', '<span style="' + TOP + '">' + (up == null ? '' : ud(up ? 1 : -1, up ? '상승추세' : '하락추세', 14)) + (r.r == null ? '' : ud(r1(r.r), Math.abs(r.r).toFixed(1) + '%', 14)) + '</span>' +
          '<span style="font-size:16px;line-height:24px;color:' + c + ';font-family:var(--num);">' + (m === 'us' ? usdS(r.p, 16) : wonH(r.p, 16)) + '</span>') +
          cell('mine', '<span style="' + TOP + '">' + ud(g, Math.abs((r.p - x.a) / x.a * 100).toFixed(1) + '%', 14) + '</span>' +
          '<span style="font-size:16px;line-height:24px;">' + (m === 'us' && !FX ? '' : ud(g, wonH(krw(m, r.p * x.q), 16), 16, true)) + '</span>');   // 아랫줄 = 지금 평가 금액(수량 × 종가, 원화) — 수익금이 아님(12-27 사용자), 색은 수익률과 같게
      } else inner += cell('now', '<span style="font-size:14px;line-height:20px;color:' + NOTE + ';">종가 없음</span>') + cell('mine', '');
      over += left(x, qty(x.q) + '주 · ' + (m === 'us' ? usdS(x.a, 14, .86) : wonH(x.a, 14)), ' class="ms-swl' + (i ? '' : ' first') + (i === xs.length - 1 ? ' last' : '') + '"').replace(' style="', at);
      if (al.length) { var hid = BELL[m] ? '' : ' hidden';
        inner += '<span data-alert="1"' + hid + ' class="ms-swt" style="grid-row:' + (gr + 1) + ';"></span>';
        over += '<span data-alert="1"' + hid + ' class="ms-swa" style="grid-row:' + (gr + 1) + ';"><span style="display:flex;flex-direction:column;gap:10px;">' + al.map(function (a) { return a[1]; }).join('') + '</span></span>'; }
    });
    return '<div data-cards="1" class="ms-sw" style="margin:0;" aria-label="옆으로 밀면 내 수익"><div class="ms-swc" style="grid-row:1/span ' + (2 * xs.length) + ';"><div class="ms-swk">' + inner + '</div></div>' + over + '</div>';
  }
  function closeDay(m) { var d = (L[m] || {}).d; if (!d) return ''; var t = new Date(d + 'T00:00:00Z'); if (m === 'us') t.setUTCDate(t.getUTCDate() + 1); return md(t.toISOString().slice(0, 10)) + ' 종가'; }   // 한국 날짜 — 미국 장은 다음 날 새벽에 끝남(design_kit.kst_close_day)

  /* ───────── 가격 | 차트 ───────── */
  var VIEW = 'price', COLS = 2, UNIT = 'D', PAN = {}, BELL = {}, WK = {};
  function akey(m) { return H.h.filter(function (x) { return x.m === m; }).map(function (x) { return alerts(x).map(function (a) { return x.t + a[0]; }).join('+'); }).filter(Boolean).join(','); }
  function bell(m) {
    var k = akey(m); if (!k) return '';
    var seen = ''; try { seen = localStorage.getItem('as-alert-seen-' + m); } catch (e) {}
    var h = K.bell.replace(/__N__/g, k.split(',').length).replace('__ON__', !!BELL[m]);
    return seen === k ? h.replace(/<b>.*?<\/b>/, '') : h;
  }
  function sw(at, xs, on, lab) { return '<div class="mkt-tabs seg-row" role="tablist" aria-label="' + lab + '">' + xs.map(function (x) { return '<button class="seg" type="button" ' + at + '="' + x[0] + '" aria-selected="' + (String(on) === String(x[0])) + '">' + x[1] + '</button>'; }).join('') + '</div>'; }
  function ic4(a, l) { return '<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="' + l + '"><path d="' + a + '" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>'; }
  var FSI = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>';
  function viewBox(m) {
    return '<div data-hc-box="' + m + '"><div class="wg-sw"><span class="wg-swl">' + sw('data-hv', [['price', '가격'], ['chart', '차트']], VIEW, '종목 표시') + (VIEW === 'chart' ? '' : bell(m)) + '</span>' +
      (VIEW === 'chart' ? '<span class="wg-swr">' + sw('data-hcols', [[2, ic4('M2.5 2.5h4.5v4.5h-4.5zM9 2.5h4.5v4.5H9zM2.5 9h4.5v4.5h-4.5zM9 9h4.5v4.5H9z', '네 칸씩 보기')], [1, ic4('M2.5 2.5h11v4.5h-11zM2.5 9h11v4.5h-11z', '두 칸씩 보기')]], COLS, '한 화면에 보이는 수') + sw('data-hunit', [['D', '일봉'], ['W', '주봉']], UNIT, '차트 봉') + '</span>'
        : '<span style="display:inline-flex;align-items:center;gap:8px;min-width:0;"><span style="font-size:14px;line-height:20px;color:#6B7280;white-space:nowrap;">' + closeDay(m) + '</span><a href="' + url('edit') + '" aria-label="보유 종목 편집" title="보유 종목 편집" style="' + K.iconBtn + 'text-decoration:none;">' + K.icon.edit + '</a></span>') + '</div>' +
      (VIEW === 'chart' ? '<div data-hc-grid style="position:relative;"></div>' : rows(m)) + '</div>' +
      '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:6px 6px 4px;"><span style="min-width:0;font-size:14px;line-height:20px;color:' + NOTE + ';word-break:keep-all;">' + (VIEW === 'chart' ? '' : basis()) + '</span>' + K.addLink + '</div>';
  }
  function basis() {
    return tip(['· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.', '· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다.', '· 수수료 · 세금 : 반영하지 않습니다.',
      '· 미국 종목 : 금액은 현재 환율(1달러 ' + n0(FX) + '원)로 원화로 바꾸고, 수익률은 달러 그대로 계산합니다.', '· 저장 위치 : 이 브라우저에만 저장합니다. 방문 기록을 지우면 함께 지워집니다.',
      K.move ? '· 다른 기기로 옮기기 : 보낸 내용만 10일 동안 보관하고, 받으면 바로 지웁니다. 운영자는 열람하지 않습니다.' : '', '· 추천 없음 : 공개 페이지의 정보를 보유 종목만 모아 보여 드립니다. 종목 추천이나 매매 판단을 드리지 않습니다.'].filter(Boolean).join('\n')) +
      '<span style="white-space:nowrap;">종가 기준 ·</span> <span style="white-space:nowrap;">추세 200일 평균선</span>';
  }
  /* 차트 보기의 그림 = 봉차트 파일(candle_chart.js)의 NFCandle — 관심 탭과 같은 함수 */
  function bars(k) { var b = (F[k] || {}).bars || []; if (UNIT !== 'W' || !b.length) return b; return WK[k] || (WK[k] = NC.week(b)); }
  function thumb(k, w, HH) { var o = NC.mini(bars(k), w, HH, UNIT, PAN[k]); if (!o) return ''; PAN[k] = o.pan; return o.svg; }
  function candle(x) { var k = x.m + x.t, b = (F[k] || {}).bars; return b ? NC.mount('data-hc', k, name(x), x.m === 'us' ? 2 : 0, b, logo(x, 24, 0)) : null; }   // 종목 페이지 봉차트 한 벌 — 화면 밖 칸에 만들어 두고 옮겨 쓴다
  function home() { $$('[data-hc-grid] [data-hc]').forEach(NC.park); }
  function grid(box) {
    var g = $('[data-hc-grid]', box); if (!g || !g.clientWidth) return; var m = box.getAttribute('data-hc-box'), bw = g.clientWidth, cw = ((COLS === 1 ? bw : Math.floor((bw - 8) / 2)) - 14) & ~1, sh = 164;
    var xs = H.h.filter(function (x) { return x.m === m; });
    g.innerHTML = '<div class="wg-grid"' + (COLS === 1 ? ' style="grid-template-columns:1fr;"' : '') + '>' + xs.map(function (x) {
      var k = x.m + x.t, r = row(x) || {}, pc = r.r == null ? '' : ud(r1(r.r), Math.abs(r.r).toFixed(1) + '%', 14), p = r.p ? money(m, r.p) : '', n = esc(name(x)), fs = '<button type="button" class="wg-fs" data-hfull="' + k + '" aria-label="' + n + ' 전체 화면">' + FSI + '</button>';
      if (COLS === 1) return '<div class="wg-cell wg-big"><span class="wg-ch"><span class="wg-lg">' + logo(x, 32, 0) + '</span><span class="wg-nm"><span class="wg-l1"><b>' + n + '</b><span class="wg-pc">' + pc + '</span><span class="wg-x1">' + p + '</span></span></span>' + fs + '</span><div data-hslot="' + k + '"></div></div>';
      return '<div class="wg-cell" data-hcell="' + k + '" data-w="' + cw + '" style="height:230px;"><span class="wg-ch wg-ch4"><span class="wg-nm"><span class="wg-l1"><span class="wg-lg wg-lg4">' + logo(x, 20, 0) + '</span><b>' + n + '</b></span><span class="wg-l2">' + pc + '<span class="wg-x1">' + p + '</span></span></span>' + fs + '</span><span data-th>' + thumb(k, cw, sh) + '</span></div>';
    }).join('') + '</div>';
    if (COLS === 1) xs.forEach(function (x) { var s = $('[data-hslot="' + x.m + x.t + '"]', g), e = candle(x); if (!s || !e) return; s.appendChild(e); NC.show(e, UNIT); });
  }

  /* ───────── 자산 흐름 ───────── */
  var FL = { c: '', p: '월별' };
  function closeAt(b, d, i) { var v = null; for (; i.n < b.length && b[i.n][0] <= d; i.n++) v = i.v = b[i.n]; return i.v; }
  function flow(c) {   // c = all | us | kr → {days, me(%), mk(%)|null}. 그날 끝에 가지고 있던 수량 × 그날 종가 ÷ (그날 수량 × 평균 매수가)
    var s0 = firstDay(), st = allStocks().filter(function (x) { return (c === 'all' || x.m === c) && ((F[x.m + x.t] || {}).bars); }), ds = {}, cur = {};
    if (!s0 || !st.length) return null;
    if (c !== 'all') s0 = H.log.reduce(function (a, x) { return x.m === c && (!a || x.d < a) ? x.d : a; }, '');
    st.forEach(function (x) { F[x.m + x.t].bars.forEach(function (b) { if (b[0] >= s0) ds[b[0]] = 1; }); cur[x.m + x.t] = { n: 0, v: null }; });
    var out = { days: [], me: [], mk: c === 'all' || !B[c] ? null : [] }, bi = { n: 0, v: null }, b0 = 0;
    Object.keys(ds).sort().forEach(function (d) {
      var cost = 0, val = 0, fx = fxAt(d);
      st.forEach(function (x) { var k = x.m + x.t, b = closeAt(F[k].bars, d, cur[k]), p = posAt(x.m, x.t, d); if (!b || !p) return; cost += krw(x.m, p.q * p.a, c === 'all' ? fx : 1); val += krw(x.m, p.q * b[4], c === 'all' ? fx : 1); });
      var z = out.mk ? closeAt(B[c], d, bi) : null; if (!cost) return;
      if (z && !b0) b0 = z[1];
      out.days.push(d); out.me.push(r1((val / cost - 1) * 100)); if (out.mk) out.mk.push(z ? r1((z[1] / b0 - 1) * 100) : null);
    });
    return out;
  }
  function dayMove(m) {   // 하루 등락 [날짜, 내 종목 %, 지수 %] — 전날 가지고 있던 수량으로(투자 분석 `지수가 크게 하락한 날`)
    var s0 = firstDay(), st = allStocks().filter(function (x) { return x.m === m && (F[x.m + x.t] || {}).bars; }), b = B[m], o = []; if (!b || !st.length) return null;
    var by = st.map(function (x) { var d = {}; F[x.m + x.t].bars.forEach(function (z) { d[z[0]] = z[4]; }); return d; });
    for (var i = 1; i < b.length; i++) { var p = b[i - 1][0], d = b[i][0], v0 = 0, v1 = 0; if (p < s0) continue; st.forEach(function (x, j) { var h = posAt(x.m, x.t, p); if (h && by[j][p] && by[j][d]) { v0 += h.q * by[j][p]; v1 += h.q * by[j][d]; } }); if (v0) o.push([d, (v1 / v0 - 1) * 100, (b[i][1] / b[i - 1][1] - 1) * 100]); }
    return o;
  }
  function pick(f, per) {
    var ix = f.days.map(function (_, i) { return i; });
    if (per === '일별') return ix.slice(-63);
    if (per === '주별') ix = ix.slice(-130);
    var o = {}; ix.forEach(function (i) { var d = new Date(f.days[i] + 'T00:00:00Z'), k = f.days[i].slice(0, 7); if (per === '주별') { d.setUTCDate(d.getUTCDate() - (d.getUTCDay() + 6) % 7); k = d.toISOString().slice(0, 10); } o[k] = i; });
    return Object.keys(o).map(function (k) { return o[k]; });
  }
  function ticks(lo, hi) {
    if (hi <= lo) { lo -= 1; hi += 1; } var raw = (hi - lo) / 4, mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), st = [1, 2, 2.5, 5, 10].map(function (x) { return x * mag; }).filter(function (x) { return raw <= x * 1.0000001; })[0], o = [];
    for (var t = Math.floor(lo / st) * st; t <= hi + st * .999; t += st) o.push(Math.round(t * 1e6) / 1e6); return o;
  }
  function tw(t, px) { return String(t).length * px * .62; }
  /* 점 있는 선 그래프 = design_kit.trend_card(dots_all · fit) 와 같은 그림. ser = [[이름, 값들, 색, 비교?]] */
  function line(labels, ser, fmt, o) {
    o = o || {}; var n = labels.length, vs = []; ser.forEach(function (s) { s[1].forEach(function (v) { if (v != null) vs.push(v); }); }); if (!n || !vs.length) return '';
    var T = ticks(Math.min.apply(0, vs), Math.max.apply(0, vs)), t0 = T[0], t1 = T[T.length - 1], HH = 164, Y = function (v) { return 26 + (t1 - v) / (t1 - t0) * (HH - 34); };
    var tf = function (t) { return (t < 0 ? '−' : '') + String(Math.abs(t)); }, ax = Math.ceil(Math.max.apply(0, T.map(function (t) { return tw(tf(t), 12); })) + 10);
    var lw = tw(fmt(ser[0][1][n - 1] || 0), 13), pad = Math.max(14, lw + 14), av = (R.clientWidth || 358) - 26 - ax, S = Math.max(o.step || 46, o.fit === false ? 0 : (av - pad) / n), wd = Math.round(n * S + pad), X = function (i) { return +(S / 2 + i * S).toFixed(1); };
    var g = T.map(function (t) { return '<line x1="0" x2="' + wd + '" y1="' + Y(t).toFixed(1) + '" y2="' + Y(t).toFixed(1) + '" stroke="#ECF0F5"/>'; }).join(''), dotsH = '', labs = '';
    ser.slice().reverse().forEach(function (s) {
      var pts = []; s[1].forEach(function (v, i) { if (v != null) pts.push([i, v]); });
      if (pts.length > 1) g += '<path d="' + pts.map(function (p, j) { return (j ? 'L' : 'M') + X(p[0]) + ',' + Y(p[1]).toFixed(1); }).join('') + '" fill="none" stroke="' + s[2] + '" stroke-width="' + (s[3] ? 1 : 2) + '" stroke-linejoin="round" stroke-linecap="round"/>';
      if (s[3]) return;
      pts.forEach(function (p) { var e = p[0] === n - 1; dotsH += '<circle cx="' + X(p[0]) + '" cy="' + Y(p[1]).toFixed(1) + '" r="' + (e ? 5 : 3) + '" fill="#fff" stroke="' + s[2] + '" stroke-width="' + (e ? 4 : 2) + '"/>';
        labs += e ? '<text x="' + (X(p[0]) + 13) + '" y="' + (Y(p[1]) + 4.5).toFixed(1) + '" font-size="13" font-weight="700" fill="' + (o.sign === false ? '#111' : p[1] > 0 ? UP : p[1] < 0 ? DN : '#111') + '">' + esc(fmt(p[1])) + '</text>' : '<text x="' + X(p[0]) + '" y="' + (Y(p[1]) - 8).toFixed(1) + '" text-anchor="middle" font-size="12" fill="#111">' + esc(fmt(p[1])) + '</text>'; });
    });
    var c0 = ser[0][2], xl = labels.map(function (l, i) { return l ? '<text x="' + X(i) + '" y="' + (HH + 18) + '" text-anchor="middle" font-size="12" fill="' + (i === n - 1 ? K.mainInk : NOTE) + '">' + esc(l) + '</text>' : ''; }).join('') + '<circle cx="' + X(n - 1) + '" cy="' + (HH + 1) + '" r="1.5" fill="' + c0 + '"/>';
    var hits = (o.pops || []).map(function (p, i) { return '<rect data-tcpop="' + esc(p) + '" data-x="' + X(i) + '" data-y="' + Y(ser[0][1][i] || 0).toFixed(1) + '" data-h="' + HH + '" data-d="' + esc(o.when[i]) + '" x="' + (X(i) - S / 2).toFixed(1) + '" y="0" width="' + S.toFixed(1) + '" height="' + HH + '" fill="transparent" style="cursor:pointer;"/>'; }).join('');
    var axis = T.map(function (t) { return '<span style="position:absolute;right:0;top:' + (Y(t) - 9).toFixed(0) + 'px;white-space:nowrap;font-size:12px;line-height:18px;color:' + NOTE + ';">' + tf(t) + '</span>'; }).join('');
    var chips = ser.map(function (s) { return '<span style="display:inline-flex;align-items:center;gap:5px;white-space:nowrap;"><svg width="18" height="10" aria-hidden="true"><line x1="1" x2="17" y1="5" y2="5" stroke="' + s[2] + '" stroke-width="' + (s[3] ? 1 : 2) + '" stroke-linecap="round"/>' + (s[3] ? '' : '<circle cx="9" cy="5" r="3" fill="#fff" stroke="' + s[2] + '" stroke-width="2"/>') + '</svg><span>' + (s[3] ? '비교 대상 : ' : '') + esc(s[0]) + '</span></span>'; }).join('');
    var over = wd > av + 1;
    return '<span style="' + K.multi + 'margin:0 -5px;"><span style="display:block;padding:10px 12px 0;"><span style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;column-gap:12px;font-size:13px;line-height:24px;color:' + NOTE + ';margin:5px 0 4px;padding-left:5px;">' + (over ? '<span data-lhint="1" style="white-space:nowrap;margin-right:auto;">‹ 넘겨 보기</span>' : '') + '<span style="display:flex;flex-wrap:wrap;justify-content:flex-end;column-gap:12px;margin-left:auto;">' + chips + '</span></span>' +
      '<span style="display:block;position:relative;"><span data-lscroll="1" style="display:block;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch;margin-right:' + ax + 'px;"><span style="display:inline-block;vertical-align:top;position:relative;"><svg width="' + wd + '" height="' + (HH + 26) + '" viewBox="0 0 ' + wd + ' ' + (HH + 26) + '" style="display:block;">' + g + dotsH + labs + xl + hits + '</svg></span></span>' + axis + '</span></span></span>';
  }
  function toEnd(r) { $$('[data-lscroll]', r).forEach(function (s) { s.scrollLeft = s.scrollWidth; }); }
  function flowTab() {
    var ms = order().filter(function (m) { return H.log.some(function (x) { return x.m === m; }); }), cs = (ms.length > 1 ? [['all', '전체']] : []).concat(ms.map(function (m) { return [m, m === 'us' ? '미국' : '한국']; }));
    if (!cs.some(function (c) { return c[0] === FL.c; })) FL.c = cs[0] ? cs[0][0] : 'us';
    var f = flow(FL.c), nm = { all: '내 보유 종목', us: '미국 보유 종목', kr: '한국 보유 종목' }[FL.c], mk = { us: 'S&P 500', kr: '코스피' }[FL.c];
    var top = '<div class="wg-sw">' + sw('data-flc', cs, FL.c, '나라') + sw('data-flp', ['월별', '주별', '일별'].map(function (x) { return [x, x]; }), FL.p, '기간') + '</div>';
    if (!f || !f.days.length) return top + small('보유 종목을 적은 날 이후의 종가가 나오면 그래프가 그려집니다.', 'padding:24px 6px;text-align:center;');
    var ix = pick(f, FL.p), me = ix.map(function (i) { return f.me[i]; }), z = f.mk && ix.map(function (i) { return f.mk[i]; }), pm = '';
    var lab = ix.map(function (i) { var d = f.days[i], m = d.slice(0, 7), on = m !== pm; pm = m; return FL.p === '월별' || on ? +d.slice(5, 7) + '월' : ''; });
    var g = line(lab, [[nm, me, K.main]].concat(z ? [[mk, z, '#94A3B8', 1]] : []), pctS, { step: FL.p === '일별' ? 40 : 46, fit: FL.p === '월별', when: ix.map(function (i) { return FL.p === '월별' && i !== f.days.length - 1 ? +f.days[i].slice(5, 7) + '월 말' : md(f.days[i]); }),
      pops: me.map(function (v, i) { return nm + ' ' + pctS(v) + (z && z[i] != null ? ' · ' + mk + ' ' + pctS(z[i]) : ''); }) });
    var span = { '주별': '· 최근 6개월을 주마다 보여 줍니다.\n', '일별': '· 최근 3개월을 날마다 보여 줍니다.\n' }[FL.p] || '';
    return top + '<div data-flow>' + g + '</div><div style="display:flex;align-items:center;gap:4px;position:relative;padding:8px 6px 4px;font-size:14px;line-height:20px;color:' + NOTE + ';">' + tip(span + '· 점을 누르면 그날 날짜와 값이 나옵니다.\n· 보유 종목을 처음 적은 날(' + md(firstDay()) + ')부터 매일 종가로 계산합니다.' + (FL.c === 'all' ? ' 전체 = 미국 종목을 환율로 원화로 바꿔 더한 값입니다.' : '\n· 비교 대상 : 같은 날부터 ' + mk + '가 움직인 비율입니다.')) + { all: '', us: '미국 종목의 ', kr: '한국 종목의 ' }[FL.c] + '매수 금액 대비 수익률(%)</div>';
  }

  /* ───────── 거래 · 수익 ───────── */
  var RP = { k: '전체', from: '', to: '' }, TR = 'buy';
  function rtag(k) { var c = { '매수': UP, '매도': DN }[k] || NOTE; return '<span style="display:inline-block;margin-right:6px;padding:0 6px;border:1px solid ' + c + ';border-radius:4px;color:' + c + ';font-size:13px;line-height:20px;font-weight:700;">' + k + '</span>'; }
  function rline(i, d, k, nm, amt, sub, memo, fees) {
    var s = function (t) { return '<span style="font-size:14px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + t + '</span>'; };
    var L1 = ['<span style="display:flex;align-items:center;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + rtag(k) + esc(nm) + '</span>', '<span style="font-size:15px;line-height:22px;color:#333;">' + amt + '</span>'].concat(sub ? [s(sub)] : []), R1 = [s(dshow(d))].concat((fees || []).map(s)), h = '';
    for (var j = 0; j < Math.max(L1.length, R1.length); j++) h += '<span style="display:flex;align-items:center;min-width:0;' + (j === 1 ? 'margin-top:6px;' : '') + '">' + (L1[j] || '') + '</span><span style="display:flex;align-items:center;justify-content:flex-end;' + (j === 1 ? 'margin-top:6px;' : '') + '">' + (R1[j] || '') + '</span>';
    return '<span style="display:block;padding:19px 12px;' + (i ? K.sep : '') + '"><span style="display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:20px;align-items:center;">' + h + (memo ? '<span style="grid-column:1;margin:4px 0 0;font-size:14px;line-height:20px;color:' + NOTE + ';white-space:normal;word-break:keep-all;">“' + esc(memo) + '”</span>' : '') + '</span></span>';
  }
  function dshow(d) { return (d.slice(0, 4) === today().slice(0, 4) ? '' : d.slice(0, 4) + '.') + md(d); }
  function rlist(xs, noun) { return xs.length > 5 ? K.foldCard.replace('%A%', function () { return xs.slice(0, 5).join(''); }).replace('%B%', function () { return xs.slice(5).join(''); }).split('%L%').join(noun + ' ' + (xs.length - 5) + '건 더 보기') : cards(xs.join('')); }
  function sells() {
    return H.log.filter(function (x) { return x.k === 'sell'; }).map(function (x) {
      var f = K.fee[x.m], amt = x.p * x.q, fee = amt * f, tax = x.m === 'kr' ? amt * K.tax : 0, got = amt - fee - tax, cost = x.pa * x.q * (1 + f), fx = x.fx || fxAt(x.d);
      return { x: x, fee: fee, tax: tax, got: got, pct: (got - cost) / cost * 100, g: krw(x.m, got - cost, fx), fx: fx };
    });
  }
  function tradeTab() {
    var log = H.log.slice().reverse(), KN = { 'new': '적음', buy: '매수', set: '수정' }, h;
    if (TR === 'buy') h = log.filter(function (x) { return KN[x.k]; }).map(function (x, i) { return rline(i, x.d, KN[x.k], name(x), qty(x.k === 'buy' ? x.q : x.rq) + '주 × ' + money(x.m, x.k === 'buy' ? x.p : x.ra), '', x.n, x.k === 'buy' ? ['수수료 ' + money(x.m, x.p * x.q * K.fee[x.m])] : []); });
    else h = sells().reverse().map(function (s, i) { var x = s.x; return rline(i, x.d, '매도', name(x), qty(x.q) + '주 × ' + money(x.m, x.p), '정산 금액 ' + money(x.m, s.got), x.n, ['수수료 ' + money(x.m, s.fee)].concat(s.tax ? ['증권거래세 ' + money(x.m, s.tax)] : [])); });
    return sw('data-tr', [['buy', '매수'], ['sell', '매도']], TR, '거래').replace('class="mkt-tabs', 'style="margin:0 0 10px;" class="mkt-tabs') + (h.length ? rlist(h, TR === 'buy' ? '매수' : '매도') : small(TR === 'buy' ? '적은 매수 기록이 없습니다.' : '적은 매도 기록이 없습니다.', 'padding:24px 0;text-align:center;'));
  }
  function divs(from, to) {
    var o = [], s0 = firstDay(), t = today();
    allStocks().forEach(function (x) { if (x.m !== 'us') return; ((F[x.m + x.t] || {}).dv || []).forEach(function (v) {
      if (v[0] <= s0 || v[0] > t || v[0] < from || v[0] > to) return; var y = new Date(Date.parse(v[0]) - 864e5).toISOString().slice(0, 10), p = posAt(x.m, x.t, y); if (p) o.push({ x: x, d: v[0], q: p.q, v: v[1] }); }); });
    return o.sort(function (a, b) { return a.d < b.d ? 1 : -1; });
  }
  function back(n) { var t = new Date(today() + 'T00:00:00Z'); t.setUTCMonth(t.getUTCMonth() - n); return t.toISOString().slice(0, 10); }
  function shead(t, tp, body) { return '<details data-acc="1" style="margin:0 0 8px;border-bottom:1px solid #E2E8F0;"><summary style="list-style:none;cursor:pointer;display:flex;align-items:center;position:relative;margin:24px 0 8px;padding:0 6px;">' + tip(tp) + '<span style="font-weight:700;color:#111;font-size:16px;line-height:24px;">' + t + '</span><span style="margin-left:auto;">' + K.fold + '</span></summary>' + body + '</details>'; }
  function profitTab() {
    if (RP.k !== '직접 입력') { RP.to = today(); RP.from = RP.k === '1개월' ? back(1) : RP.k === '3개월' ? back(3) : firstDay(); }
    var f = RP.from || '0000', t = RP.to || '9999', S = sells(), P = S.filter(function (s) { return s.x.d >= f && s.x.d <= t; }).reverse(), sum = P.reduce(function (a, s) { return a + s.g; }, 0), c = K.card[sum > 0 ? 'positive' : sum < 0 ? 'negative' : 'neutral'], cal = K.icon.cal;
    var box = function (k, l) { return '<span style="position:relative;display:block;flex:1 1 0;min-width:0;"><span style="position:absolute;left:10px;top:0;bottom:0;display:flex;align-items:center;color:' + NOTE + ';pointer-events:none;z-index:1;">' + cal + '</span><input type="date" data-rd="' + k + '" aria-label="' + l + '" value="' + RP[k] + '" style="height:41px;box-sizing:border-box;padding:0 8px 0 30px;border:1px solid #6B7280;border-radius:8px;background:#fff;font:inherit;font-size:15px;color:#111;display:block;width:100%;min-width:0;-webkit-appearance:none;appearance:none;"></span>'; };
    var h = '<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:0 0 8px;">' + sw('data-rp', ['전체', '1개월', '3개월', '직접 입력'].map(function (x) { return [x, x]; }), RP.k, '기간') + (RP.k === '직접 입력' ? '' : '<span style="margin-left:auto;display:inline-flex;align-items:center;gap:4px;font-size:14px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + cal + '<span>' + dshow(f) + ' ~ ' + dshow(t) + '</span></span>') + '</div>' +
      (RP.k === '직접 입력' ? '<div style="display:flex;align-items:center;gap:8px;margin:0 0 10px;">' + box('from', '시작 날짜') + '<span style="color:' + NOTE + ';">~</span>' + box('to', '끝 날짜') + '</div>' : '');
    if (!P.length) h += small('이 기간에 판 종목이 없습니다.', 'padding:20px 0;text-align:center;');
    else h += '<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;background:' + c[0] + ';border:1px solid ' + c[1] + ';border-radius:10px;padding:12px 14px;margin:0 0 8px;"><span style="font-size:16px;line-height:24px;color:#111;">총 수익 금액</span><span style="font-size:16px;line-height:24px;">' + ud(sum, '<b>' + n0(sum) + '</b>' + wonU(16), 16, true) + '</span></div>' +
      cards(P.map(function (s, i) { var x = s.x; return '<span style="' + K.row + (i ? K.sep : '') + '">' + left(x, dshow(x.d) + ' · ' + qty(x.q) + '주 · 평균 ' + money(x.m, x.pa)) + '<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;"><b style="font-size:15px;line-height:22px;">' + ud(r1(s.pct), Math.abs(s.pct).toFixed(1) + '%', 15) + '</b><span style="font-size:16px;line-height:24px;">' + ud(s.g, wonH(s.g, 16), 16, true) + '</span></span></span>'; }).join(''));
    var dv = divs(f, t);
    if (dv.length) h += shead('받은 배당', '· 받은 배당 : 고른 기간의 미국 주식 배당입니다. 미국에서 세금 15%를 떼고 받습니다.\n· 날짜 : 배당을 받을 사람이 정해지는 날(배당락일)입니다. 계좌에는 그 뒤에 들어옵니다.\n· 한국 주식 배당은 아직 넣지 않았습니다.',
      cards(dv.map(function (v, i) { var a = v.q * v.v; return rline(i, v.d, '배당', name(v.x), '<span style="font-size:14px;">' + qty(v.q) + '주 × $' + (+v.v.toFixed(4)) + ' − 세금 15%</span>', '', '', ['받은 금액 <span style="font-size:16px;color:#111;">$' + n2(a * .85) + '</span>']); }).join('')));
    var y = today().slice(0, 4), ys = S.filter(function (s) { return s.x.d.slice(0, 4) === y; }), fee = 0, tax = 0, ug = 0;
    ys.forEach(function (s) { fee += krw(s.x.m, s.fee, s.fx); tax += s.tax; if (s.x.m === 'us') ug += s.g; });
    H.log.forEach(function (x) { if (x.k === 'buy' && x.d.slice(0, 4) === y) fee += krw(x.m, x.p * x.q * K.fee[x.m], x.fx || fxAt(x.d)); });
    if (fee || tax) h += shead('올해 낸 수수료 · 세금', K.feeTip + '\n· 증권거래세 : 한국 주식 매도 금액의 ' + (K.tax * 100).toFixed(2) + '%\n· 미국 주식 양도세 : 한 해 동안 매도로 난 이익 · 손실을 원화로 더해 250만원을 뺀 뒤 22%(양도소득세 20% + 지방소득세 2%), 다음 해 5월 신고\n· 적은 매수 · 매도 기록만 셉니다.',
      cards([['매매 수수료', fee], ['증권거래세', tax], ['미국 주식 양도세 (예상)', Math.max(0, ug - 25e5) * .22]].map(function (r, i) { return '<span style="' + K.row + (i < 2 ? 'padding-bottom:4px;' : '') + (i ? 'padding-top:4px;' : '') + '"><span style="display:flex;align-items:center;gap:7px;font-size:15px;line-height:22px;color:#111;"><span aria-hidden="true" style="width:3px;height:3px;border-radius:50%;background:#111;"></span>' + r[0] + '</span><span style="font-size:16px;line-height:24px;">' + wonH(r[1], 16) + '</span></span>'; }).join('')));
    return h;
  }

  /* ───────── 보유 종목 탭 그리기 ───────── */
  var CT = '';
  function hold() {
    var b = $('#my-hold'); if (!b) return; home();
    if (!H.h.length && !H.log.length) { if (!$('[data-my-hero]', b)) b.innerHTML = K.hero; return; }
    if (mkts().some(function (m) { return !L[m]; })) { b.innerHTML = fail ? small('종가를 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.', 'padding:20px 6px;') : WAIT; return; }
    var T = order().filter(function (m) { return H.h.some(function (x) { return x.m === m; }); }).map(function (m) { return [m, m === 'us' ? '미국' : '한국']; }).concat([['flow', '자산'], ['trade', '거래'], ['profit', '수익']]);
    if (!T.some(function (t) { return t[0] === CT; })) CT = T[0][0];
    b.innerHTML = grand() + '<div class="seg-row sl-joined sl-content" role="tablist" style="margin:12px 0 12px;">' + T.map(function (t) { return '<button class="seg" type="button" role="tab" data-ct="' + t[0] + '" aria-selected="' + (t[0] === CT) + '">' + t[1] + '</button>'; }).join('') + '</div><div data-cp></div>' + (H.h.length ? '' : '<div style="text-align:right;padding:6px;">' + K.addLink + '</div>');
    pane();
  }
  function pane() {
    var p = $('[data-cp]'); if (!p) return; home();
    p.innerHTML = CT === 'us' || CT === 'kr' ? viewBox(CT) : CT === 'flow' ? flowTab() : CT === 'trade' ? tradeTab() : profitTab();
    $$('[data-hc-box]', p).forEach(grid); toEnd(p); if (W.__msswFit) W.__msswFit(); if (CT === 'flow' && W.nfGraphMotion) W.nfGraphMotion(p);
  }

  /* ───────── 보유 종목 추가 창 ───────── */
  function sheet() {
    var s = $('[data-ms-sheet]'); if (s) return s;
    var d = D.createElement('div'); d.innerHTML = K.sheet; s = $('[data-ms-sheet]', d); $$('[data-ms-q]', s).forEach(function (i) { i.setAttribute('data-u', 'qty'); }); $$('[data-ms-price]', s).forEach(function (i) { i.setAttribute('data-u', 'px'); });
    D.body.appendChild(s); wireSheet(s); return s;
  }
  function openSheet() {
    var s = sheet(); $$('[data-line]', s).forEach(function (l, i) { if (i > 4) l.remove(); else clearLine(l); });
    s.hidden = false; D.body.classList.add('menu-open'); lock(true); requestAnimationFrame(function () { requestAnimationFrame(function () { s.classList.add('on'); }); });
    ['us', 'kr'].forEach(function (m) { list(m).catch(function () {}); }); fxLoad(); W.ASSearch && W.ASSearch.loadNames && W.ASSearch.loadNames().then(function (r) { NAMES = r; }).catch(function () {});
  }
  function closeSheet() { var s = sheet(); if (!s.classList.contains('on')) return; s.classList.remove('on'); D.body.classList.remove('menu-open'); lock(false); setTimeout(function () { if (!s.classList.contains('on')) s.hidden = true; }, 300); }
  function clearLine(l) { l._x = null; $$('input', l).forEach(function (i) { i.value = ''; i.style.borderColor = ''; }); $('[data-ms-price]', l).placeholder = '$ · 원'; }
  function norm(t) { return String(t || '').toLowerCase().replace(/[\s·.,\-()]/g, ''); }
  var NAMES = null;
  function search(q) {   // 종가가 있는 종목 안에서 — 별명 · 영문 이름은 검색 창의 이름 파일(names.json)
    q = norm(q); if (!q) return []; var al = {}, o = [];
    (NAMES || []).forEach(function (r) { al[r.m + r.t] = (r._k || []).slice(1); });
    ['us', 'kr'].forEach(function (m) { var by = L[m] && L[m].by; for (var t in by) { var r = by[t], n = norm(r.n), i = n.indexOf(q); if (i >= 0 || norm(t).indexOf(q) === 0 || (al[m + t] || []).some(function (k) { return k.indexOf(q) === 0; })) o.push([i === 0 ? 0 : 1, -(r.c || 0) * (m === 'us' ? 1400 : 1), { m: m, t: t }]); } });
    return o.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; }).map(function (x) { return x[2]; });
  }
  function wireSheet(s) {
    s.addEventListener('input', function (e) {
      var i = e.target, l = i.closest('[data-line]'); if (!l) return; i.style.borderColor = '';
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
      if (e.target.closest('[data-ms-go]')) addAll(s);
    });
  }
  function setX(l, x) { l._x = x; $('[data-ms-stock]', l).value = name(x); $('[data-ms-stock]', l).style.borderColor = ''; $('[data-ms-price]', l).placeholder = x.m === 'us' ? '$' : '원'; units(l); }
  function sugg(i, l) {
    var q = i.value; Promise.all(['us', 'kr'].map(function (m) { return list(m).catch(function () {}); })).then(function () {
      if (i.value !== q || l._x || D.activeElement !== i) return; var b = $('[data-sg]', i.parentNode); if (b) b.remove(); var r = search(q); if (!r.length) return;
      b = D.createElement('div'); b.setAttribute('data-sg', ''); var up = i.getBoundingClientRect().top > 230; b.style.cssText = 'position:absolute;left:0;' + (up ? 'bottom' : 'top') + ':calc(100% + 4px);z-index:5;min-width:260px;max-height:' + (up ? Math.min(320, Math.floor(i.getBoundingClientRect().top - 20)) : 220) + 'px;overflow-y:auto;background:#fff;border:1px solid #E2E8F0;border-radius:10px;box-shadow:0 6px 20px rgba(15,23,42,.12);';
      b.innerHTML = r.map(function (x, j) { return '<button type="button" data-pick="' + x.m + esc(x.t) + '" style="display:flex;align-items:center;width:100%;padding:10px 12px;background:#fff;border:0;' + (j ? 'border-top:1px solid #F1F5F9;' : '') + 'text-align:left;cursor:pointer;font:inherit;font-size:16px;line-height:24px;color:#111;">' + logo(x, 22, 6) + '<b style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(name(x)) + '</b><span style="flex:none;margin-left:auto;padding-left:10px;font-size:14px;color:' + NOTE + ';">' + (x.m === 'us' ? '미국' : '한국') + ' · ' + esc(x.t) + '</span></button>'; }).join('');
      i.parentNode.appendChild(b);
    });
  }
  function addAll(s) {
    var xs = [], bad = null, msg = '', nw = {};
    $$('[data-line]', s).forEach(function (l) {
      var a = $('[data-ms-stock]', l), q = $('[data-ms-q]', l), p = $('[data-ms-price]', l); if (!a.value.trim() && !q.value.trim() && !p.value.trim()) return;
      if (!l._x) { var r = search(a.value).filter(function (x) { return norm(name(x)) === norm(a.value) || norm(x.t) === norm(a.value); }); if (r.length === 1) setX(l, r[0]); }
      [[a, l._x, '종목을 목록에서 골라 주세요'], [q, num(q.value) > 0, '수량을 적어 주세요'], [p, num(p.value) > 0, '평균 매수가를 적어 주세요']].forEach(function (c) { if (c[1]) return; c[0].style.borderColor = UP; if (!bad) { bad = c[0]; msg = c[2]; } });
      if (l._x) { xs.push([l._x, num(q.value), num(p.value)]); if (!find(l._x.m, l._x.t)) nw[l._x.m + l._x.t] = 1; }
    });
    if (bad) { toast(msg); bad.focus(); return; }
    if (!xs.length) { toast('종목을 적어 주세요'); $('[data-ms-stock]', s).focus(); return; }
    if (H.h.length + Object.keys(nw).length > HMAX) { toast('보유 종목은 ' + HMAX + '개까지 적을 수 있습니다'); return; }
    xs.forEach(function (c) { var x = find(c[0].m, c[0].t); if (x) return buyMore(x, c[1], c[2], '', ''); x = { m: c[0].m, t: c[0].t, q: c[1], a: c[2], u: Date.now() }; H.h.push(x); note('new', x, { rq: x.q, ra: x.a }); });
    if (!save()) return; closeSheet();
    if (V !== 'edit') { CT = ''; all(); scrollTo(0, 0); }
    say(xs.length + '종목을 저장했습니다', V === 'edit' ? function () { location.reload(); } : null);
  }

  /* ───────── 보유 종목 편집 ───────── */
  var OPEN = '', SEG = 'set', DIRTY = false;   // 종목 줄을 열면 `직접 수정`(지금 수량 · 평균 매수가가 적힌 칸)부터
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
    var c = x.m === 'us' ? '$' : '원', U = ' data-u="' + (x.m === 'us' ? 'usd' : 'won') + '"', Q = ' data-u="qty"', g = function () { return two(inp('목표가 (' + c + ') (선택)', 'data-g' + U, fnum(x.m, x.g), c) + inp('예상 손절가 (' + c + ') (선택)', 'data-s' + U, fnum(x.m, x.s), c), 10); }, h;
    if (OPEN.slice(0, 3) === 'del') return '<span style="display:block;padding:0 12px 16px;"><span style="display:block;font-size:15px;line-height:22px;color:#333;margin:0 0 8px;white-space:normal;">' + esc(name(x)) + '을(를) 보유 종목에서 삭제할까요?</span>' + two(btn('취소', 'data-x', 'color:' + NOTE + ';font-weight:400;') + btn('삭제', 'data-del', 'border-color:var(--accent);color:var(--accent);')) + '</span>';
    if (SEG === 'buy') h = two(inp('매수 수량 (주)', 'data-q' + Q, '', '주') + inp('매수 가격 (' + c + ')', 'data-p' + U, '', c)) + hint('', ' data-pv').replace('margin:8px 0 0;', 'margin:8px 0 0;text-align:right;') + g() + memo('buy');
    else if (SEG === 'sell') h = two(inp('매도 수량 (주)', 'data-q' + Q, '', '주') + inp('매도 가격 (' + c + ')', 'data-p' + U, '', c)) + hint('수량만 줄고 평균 매수가는 그대로입니다.') + memo('sell');
    else h = two(inp('수량 (주)', 'data-q' + Q, qty(x.q)) + inp('평균 매수가 (' + c + ')', 'data-p' + U, fnum(x.m, x.a))) + g() + hint('증권사 앱에 보이는 숫자를 그대로 적으면 됩니다.');
    return '<span style="display:block;padding:0 12px 16px;white-space:normal;"><span class="seg-row sl-joined" role="tablist" style="display:flex;margin:0 0 10px;">' + [['buy', '추가 매수'], ['sell', '매도'], ['set', '직접 수정']].map(function (s) { return '<button class="seg" type="button" role="tab" data-ms-seg="' + s[0] + '" aria-selected="' + (s[0] === SEG) + '">' + s[1] + '</button>'; }).join('') + '</span>' + h + two(btn('취소', 'data-x', 'color:' + NOTE + ';font-weight:400;') + btn('저장', 'data-ok', 'border-color:#111;'), 10) + '</span>';
  }
  function ib(g, l, at) { return '<button type="button" ' + at + ' aria-label="' + l + '" title="' + l + '" style="' + K.iconBtn + 'padding:0;">' + g + '</button>'; }
  function edit(m) {
    var b = $('#my-ed-' + m); if (!b) return; var xs = H.h.filter(function (x) { return x.m === m; });
    b.innerHTML = (xs.length ? cards(xs.map(function (x, i) {
      var k = x.m + x.t, on = OPEN.slice(4) === k;
      return '<span data-ms-row="' + esc(k) + '"' + (on ? ' class="on"' : '') + ' style="display:block;' + (i ? K.sep : '') + '"><span style="' + K.row + '">' + left(x, qty(x.q) + '주 · ' + moneyH(m, x.a, 14), ' data-open="edt-' + esc(k) + '" data-ms-open') + '<span style="flex:none;display:flex;gap:6px;">' +
        (on ? ib(K.icon.trash, '삭제', 'data-open="del-' + esc(k) + '"') + ib(K.icon.close, '닫기', 'data-x') : ib(K.icon.edit, '수정', 'data-open="edt-' + esc(k) + '"')) + '</span></span>' + (on ? panel(x) : '') + '</span>';
    }).join('')) : small('적어 둔 종목이 없습니다.', 'padding:20px 0;text-align:center;')) + '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:46px;padding:6px 6px 4px;">' + K.addLink + (DIRTY ? '<a href="' + url('') + '" style="' + K.whiteBtn + 'border-color:#111;min-width:96px;text-decoration:none;">완료</a>' : '') + '</div>';
    units(b); preview(b);
  }
  function preview(b) {
    var pv = $('[data-pv]', b); if (!pv) return; var x = find(OPEN.slice(4, 6), OPEN.slice(6)), q = num($('[data-q]', b).value), p = num($('[data-p]', b).value);
    pv.textContent = q > 0 && p > 0 ? '저장하면 ' + qty(x.q + q) + '주 · 새 평균 ' + money(x.m, (x.q * x.a + q * p) / (x.q + q)) : '지금 ' + qty(x.q) + '주 · 평균 ' + money(x.m, x.a);
  }
  function editClick(e) {
    var b = e.target.closest('#my-ed-us,#my-ed-kr'); if (!b) return; var m = b.id.slice(-2), t, x = OPEN && find(OPEN.slice(4, 6), OPEN.slice(6));
    if ((t = e.target.closest('[data-open]'))) { var k = t.getAttribute('data-open'); OPEN = OPEN === k ? '' : k; SEG = 'set'; ['us', 'kr'].forEach(edit); return; }
    if (e.target.closest('[data-x]')) { OPEN = ''; edit(m); return; }
    if ((t = e.target.closest('[data-ms-seg]'))) { SEG = t.getAttribute('data-ms-seg'); edit(m); return; }
    if ((t = e.target.closest('[data-ms-why]'))) { var on = t.getAttribute('aria-pressed') === 'true'; $$('[data-ms-why]', b).forEach(function (a) { a.setAttribute('aria-pressed', 'false'); }); t.setAttribute('aria-pressed', !on); return; }
    if (e.target.closest('[data-del]') && x) {   // 오늘 처음 적은 종목 = 잘못 적은 것이라 기록까지, 전부터 있던 종목 = 기록은 남기고 오늘부터 뺀다
      var mine = H.log.filter(function (l) { return l.m === x.m && l.t === x.t; });
      if (mine.every(function (l) { return l.d === today() && l.k !== 'sell'; })) H.log = H.log.filter(function (l) { return mine.indexOf(l) < 0; }); else note('del', x, { rq: 0, ra: x.a });
      H.h = H.h.filter(function (h) { return h !== x; }); done(m, '삭제했습니다'); return;
    }
    if (e.target.closest('[data-ok]') && x) {
      var qi = $('[data-q]', b), pi = $('[data-p]', b), q = num(qi.value), p = num(pi.value), w = $('[data-ms-why][aria-pressed="true"]', b), n = $('[data-memo]', b), gi = $('[data-g]', b), si = $('[data-s]', b), goal = SEG === 'buy' && !qi.value.trim() && !pi.value.trim() && gi && (num(gi.value) !== num(fnum(m, x.g)) || num(si.value) !== num(fnum(m, x.s)));
      w = w ? w.getAttribute('data-ms-why') : ''; n = n ? n.value.trim() : '';
      if (!goal) {
        if (!(q > 0)) { qi.style.borderColor = UP; qi.focus(); toast('수량을 적어 주세요'); return; }
        if (!(p > 0)) { pi.style.borderColor = UP; pi.focus(); toast('가격을 적어 주세요'); return; }
        if (SEG === 'sell' && q > x.q + 1e-9) { qi.style.borderColor = UP; qi.focus(); toast('가진 수량은 ' + qty(x.q) + '주입니다'); return; }
        if (SEG === 'buy') buyMore(x, q, p, w, n);
        else if (SEG === 'sell') { var rq = Math.round((x.q - q) * 1e6) / 1e6; note('sell', x, { q: q, p: p, pa: x.a, rq: rq, ra: x.a, w: w, n: n }); cashMove(m, q * p); x.q = rq; x.u = Date.now(); if (rq <= 0) H.h = H.h.filter(function (h) { return h !== x; }); }
        else { var avg = num(fnum(m, x.a)) === p ? x.a : p; if (q !== x.q || avg !== x.a) { x.q = q; x.a = avg; x.u = Date.now(); note('set', x, { rq: q, ra: avg }); } }
      }
      if (gi) { x.g = num(gi.value); x.s = num(si.value); }
      done(m, '저장했습니다');
    }
  }
  function done(m, t) { if (!save()) return; OPEN = ''; DIRTY = true; edit(m); cash(); say(t); }
  function cash() {
    var b = $('#my-cash'); if (!b) return; var c = H.cash || { k: 0, d: 0 };
    b.innerHTML = '<div data-cards="1" style="margin:0 0 8px;"><span style="' + K.multi + 'padding:14px 12px 16px;">' + two(inp('원화 (원)', 'data-ck data-u="won"', fnum('kr', c.k), '원') + inp('달러 ($)', 'data-cd data-u="usd"', fnum('us', c.d), '$')) + K.excl.replace('%T%', '추가 매수를 적으면 그 금액만큼 자동으로 차감되고, 매도를 적으면 그 금액만큼 자동으로 더해집니다.') + btn('저장', 'data-cash', 'border-color:#111;width:100%;margin:12px 0 0;') + '</span></div>';
    units(b);
  }

  /* ───────── 뉴스 · 일정 ─────────
     종목 페이지에 이미 있는 `뉴스` 구획을 읽어 보유 종목 것만 모은다. 같은 날 다시 열면 이 탭에 담아 둔 것을 쓴다(sessionStorage). */
  var NK = 'my-news2-', NS = 'all', NN = 5, DKO = { '긍정': 'positive', '부정': 'negative', '불확실': 'uncertain', '중립': 'neutral', '상승': 'positive', '하락': 'negative' };
  function newsGet(x) { try { var o = JSON.parse(sessionStorage.getItem(NK + x.m + x.t) || 'null'); return o && o.d === today() ? o : null; } catch (e) { return null; } }
  function newsLoad(x) {
    var o = newsGet(x), r = row(x); if (o) return Promise.resolve(o);
    var put = function (o) { o.d = today(); try { sessionStorage.setItem(NK + x.m + x.t, JSON.stringify(o)); } catch (e) {} return o; };
    if (!r || !r.u || /stock\.html\?/.test(r.u)) return stock(x.m, x.t).then(function (f) { return put({ td: {}, wk: {}, items: (f.news || []).map(function (n) { return { t: n.t, tm: n.d.slice(5).replace('-', '.') + ' 00:00', w: n.d.slice(5).replace('-', '.') + ' · ' + n.src, k: '', u: /^https:\/\//.test(n.u) ? n.u : '' }; }) }); });
    return fetch(r.u).then(function (q) { if (!q.ok) throw 0; return q.text(); }).then(function (h) {
      var doc = new DOMParser().parseFromString(h, 'text/html'), h2 = [].filter.call(doc.querySelectorAll('h2'), function (e) { return e.textContent.trim() === '뉴스'; })[0], o = { td: {}, wk: {}, items: [] }, e = h2 && h2.nextElementSibling;
      for (; e && e.tagName !== 'H2'; e = e.nextElementSibling) {
        if (e.querySelector('[data-bars]')) { var tx = e.textContent.replace(/\s+/g, ' '), m, re = /(오늘|최근 7일) ?(\d+)건(.*?)(?=(?:오늘|최근 7일) ?\d+건|$)/g; while ((m = re.exec(tx))) { var box = m[1] === '오늘' ? o.td : o.wk, c; var r2 = /(긍정|부정|불확실|중립|상승|하락)\S* (\d+)%/g; while ((c = r2.exec(m[3]))) box[DKO[c[1]]] = Math.round(m[2] * c[2] / 100); box.n = +m[2]; } }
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
        '<span style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:8px 0 0;">' + (i.k ? '<span style="display:inline-flex;gap:2px;">' + (i.a ? pill('area', i.a) : '') + pill(i.k, KN[i.k]) + '</span>' : '') + '<span style="color:' + NOTE + ';font-size:14px;line-height:20px;">' + (NS === 'all' ? esc(name(p[1])) + ' · ' : '') + esc(i.w) + '</span></span></li>'; }).join('') + '</ul>' + it.slice(0, NN).map(function (p, j) { return p[0].pb ? '<div data-news-pop-body="mynp-' + j + '" data-news-pop-title="' + esc(p[0].pt) + '" hidden>' + (K.popFix || []).reduce(function (h, f) { return h.split(f[0]).join(f[1]); }, p[0].pb) + '</div>' : ''; }).join('') +   // 팝업 글머리 줄 = Newfact 브리핑 팝업과 같은 행간 · 들여쓰기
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
  function until(f, n) { return new Promise(function (ok, no) { (function go(i) { if (f()) return ok(f()); if (i <= 0) return no(new Error('late')); setTimeout(function () { go(i - 1); }, 200); })(n || 50); }); }
  function signIn() { return until(function () { return W.NFAuth; }).then(function (a) { return a.login(); }).then(function (u) { return who(u); }).catch(function (e) { var m = String((e && (e.code || e.message)) || ''); if (!/popup-closed|cancelled-popup/.test(m)) toast(/popup-blocked/.test(m) ? '로그인 창이 막혔습니다. 팝업 차단을 풀고 다시 눌러 주세요' : '로그인하지 못했습니다. 잠시 뒤 다시 눌러 주세요'); throw e; }); }
  function who(u) { USER = u || null; ME = null; if (!u) { signed(); return Promise.resolve(); } title(); settings();   // 로그인한 것은 바로 보인다 — 별명 · 그림은 내 정보가 오면
    return until(function () { return W.NFBoard && W.NFBoard.me && W.NFBoard; }).then(function (b) { return b.me(); }).then(function (m) { if (USER === u) ME = m; }).catch(function () {}).then(function () { if (USER === u) signed(); }); }
  function face(z) { return ME && !ME.owner && ME.nick && W.NFBoard ? '<img src="' + esc(W.NFBoard.avatar(ME)) + '" alt="" width="' + z + '" height="' + z + '" style="flex:none;width:' + z + 'px;height:' + z + 'px;border-radius:50%;object-fit:cover;background:#F1F5F9;">' : '<span style="flex:none;display:flex;align-items:center;justify-content:center;width:' + z + 'px;height:' + z + 'px;border-radius:50%;background:#F1F5F9;color:' + NOTE + ';"><svg viewBox="0 0 24 24" width="' + Math.round(z * .62) + '" height="' + Math.round(z * .62) + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + K.icon.my + '</svg></span>'; }
  function nick() { return ME && ME.owner ? 'Newfact 운영자' : (ME && ME.nick) || '내 계정'; }
  function title() {
    if (V) return; var h = $('.pr-sticky'), l = h && ($('.post-title-label', h) || $('.post-title', h)); if (!l) return;
    var w = $('[data-my-who]', h); if (!w) {
      [].slice.call(l.childNodes).forEach(function (n) { if (n.nodeType === 3) n.nodeValue = ''; }); w = D.createElement('button'); w.type = 'button'; w.setAttribute('data-my-who', ''); w.style.cssText = 'display:inline-flex;align-items:center;gap:10px;min-width:0;border:0;background:none;padding:0;font:inherit;color:inherit;cursor:pointer;'; l.insertBefore(w, l.firstChild);
      var g = D.createElement('a'); g.className = 'pr-back'; g.href = url('set'); g.setAttribute('aria-label', '설정'); g.style.marginRight = '6px'; g.innerHTML = K.icon.gear; var tg = $('.nav-toggle', h); if (tg && tg.parentNode) tg.parentNode.insertBefore(g, tg); else ($('.post-title-meta', h) || l).appendChild(g);
      w.onclick = function () { if (!USER) signIn().catch(function () {}); else location.href = url('set'); };
    }
    w.innerHTML = face(32) + '<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(USER ? nick() : '로그인') + '</span>';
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
    if (USER) h += scard(['<span style="display:flex;align-items:center;gap:12px;min-width:0;">' + face(48) + '<b style="font-size:17px;line-height:26px;color:#111;overflow:hidden;text-overflow:ellipsis;">' + esc(nick()) + '</b></span>' + (ME && !ME.owner ? btn('편집', 'data-act="prof"', 'flex:none;font-size:14px;padding:6px 12px;') : '')]);
    h += '<div style="height:16px;"></div>' + scard([sname('홈 첫 화면', '홈을 열면 먼저 보이는 시장입니다. 보유 종목의 미국 · 한국 순서도 이 시장이 먼저입니다.') + sw('data-set-home', [['us', '미국'], ['kr', '한국']], homeM(), '홈 첫 화면').replace('class="mkt-tabs', 'style="flex:none;" class="mkt-tabs')]);
    var mv = K.move ? [golink('다른 기기로 옮기기', url('move'))] : [];
    h += hd('계정') + scard(USER ? mv.concat([act('로그아웃', 'logout'), act('이 브라우저에서 모두 지우기', 'wipe', 1)], ME && !ME.owner ? [act('탈퇴하고 모든 내용 지우기', 'leave', 1)] : [], ME && ME.owner ? [act('운영 현황', 'ops')] : []) : [act('로그인', 'login')].concat(mv, act('이 브라우저에서 모두 지우기', 'wipe', 1)));
    b.innerHTML = h;
  }
  function pop(k) { var p = $('[data-mi-pop="' + k + '"]'); if (!p) { var d = D.createElement('div'); d.innerHTML = K.pops[k]; p = $('[data-mi-pop]', d); D.body.appendChild(p); } p.hidden = false; lock(true); }
  function doAct(k) {
    if (k === 'login') signIn().catch(function () {});
    else if (k === 'prof') W.NFBoard.editProfile(); else if (k === 'leave') W.NFBoard.leave(); else if (k === 'ops') { if (W.NFAuth.ops) W.NFAuth.ops(); } else pop(k);
  }
  function wipe() { ['as-holdings', 'as-watch', 'as-watch-g', 'as-recent', 'as-home-mkt', 'as-alert-seen-us', 'as-alert-seen-kr'].forEach(function (k) { try { localStorage.removeItem(k); } catch (e) {} }); try { Object.keys(sessionStorage).forEach(function (k) { if (!k.indexOf(NK)) sessionStorage.removeItem(k); }); } catch (e) {} location.replace(url('')); }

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
    H = load(); api('DELETE').then(function () { move('got'); }, function () { move('got'); var s = $('#my-move'); s.innerHTML = s.innerHTML.replace('보관한 내용은 지웠습니다.', '보관한 내용은 10일 안에 지워집니다.'); });
  }

  /* ───────── 관심 종목 빈 화면 = MY 꼴로(목록 · 검색 창은 stock_lists.js 그대로) ───────── */
  function watchEmpty() { var e = $('#sl-watch [data-sl-empty]'); if (!e || e.__my) return !!e; e.__my = 1; var f = e.firstElementChild; if (f) f.outerHTML = K.noWatch; return true; }

  /* ───────── 누르기 ───────── */
  D.addEventListener('click', function (e) {
    var t = e.target, b; if (!t.closest) return;
    if (t.closest('[data-ms-add]')) { e.preventDefault(); openSheet(); return; }
    if ((b = t.closest('[data-ct]'))) { CT = b.getAttribute('data-ct'); $$('[data-ct]').forEach(function (x) { x.setAttribute('aria-selected', x === b); }); pane(); return; }
    if ((b = t.closest('[data-hbell]'))) { BELL[CT] = !BELL[CT]; try { localStorage.setItem('as-alert-seen-' + CT, akey(CT)); } catch (x) {} pane(); return; }
    if ((b = t.closest('[data-hv]'))) { VIEW = b.getAttribute('data-hv'); pane(); return; }
    if ((b = t.closest('[data-hcols]'))) { COLS = +b.getAttribute('data-hcols'); pane(); return; }
    if ((b = t.closest('[data-hunit]'))) { UNIT = b.getAttribute('data-hunit'); PAN = {}; pane(); return; }
    if ((b = t.closest('[data-hfull]'))) { var k = b.getAttribute('data-hfull'), c = candle({ m: k.slice(0, 2), t: k.slice(2) }); if (c && c.__c) c.__c.toggleFull(); return; }
    if ((b = t.closest('[data-flc]'))) { FL.c = b.getAttribute('data-flc'); pane(); return; }
    if ((b = t.closest('[data-flp]'))) { FL.p = b.getAttribute('data-flp'); pane(); return; }
    if ((b = t.closest('[data-tr]'))) { TR = b.getAttribute('data-tr'); pane(); return; }
    if ((b = t.closest('[data-rp]'))) { RP.k = b.getAttribute('data-rp'); pane(); return; }
    if ((b = t.closest('[data-nf]'))) { NS = b.getAttribute('data-nf'); NN = 5; news(); return; }
    if (t.closest('[data-nmore]')) { NN += 10; news(); return; }
    if ((b = t.closest('[data-act]'))) { doAct(b.getAttribute('data-act')); return; }
    if ((b = t.closest('[data-set-home]'))) { try { localStorage.setItem('as-home-mkt', b.getAttribute('data-set-home')); } catch (x) {} settings(); location.reload(); return; }   // 누르면 바로 저장 — 아래 메뉴 · 로고의 홈 주소는 테마가 페이지를 열 때 정하므로 다시 읽어 맞춘다
    if (t.closest('[data-my-login]')) { signIn().catch(function () {}); return; }
    if ((b = t.closest('[data-mi-close],[data-mi-pop]'))) { var p = b.closest('[data-mi-pop]'); if (b !== p || t === p) { p.hidden = true; lock(false); if (p.getAttribute('data-mi-pop') === 'saved') { var af = AFTER; AFTER = null; p.remove(); if (af) af(); return; } if (b.classList.contains('cv-tyes')) { var w = p.getAttribute('data-mi-pop'); if (w === 'wipe') wipe(); if (w === 'logout') until(function () { return W.firebase && W.firebase.auth; }).then(function () { return W.firebase.auth().signOut(); }).then(function () { location.replace(url('')); }); } } return; }
    if ((b = t.closest('#nf-my details[data-fold] > summary'))) { e.preventDefault(); var dt = b.parentNode, mo = dt.previousElementSibling; if (!mo || !mo.hasAttribute('data-my-more')) { mo = b.nextElementSibling; mo.setAttribute('data-my-more', ''); mo.hidden = true; mo.style.display = 'none'; dt.parentNode.insertBefore(mo, dt); } var sh = mo.hidden; mo.hidden = !sh; mo.style.display = sh ? 'block' : 'none'; b.querySelector('span').textContent = sh ? '접기' : dt.getAttribute('data-label'); var cv = b.querySelector('.acc-chev'); if (cv) cv.style.transform = sh ? 'rotate(180deg)' : ''; return; }
    if ((b = t.closest('[data-cash]'))) { H.cash = { k: num($('[data-ck]').value), d: num($('[data-cd]').value) }; if (save()) { DIRTY = true; ['us', 'kr'].forEach(edit); say('보유 현금을 저장했습니다', function () { location.href = url(''); }); } return; }   // 확인을 누르면 MY 로
    editClick(e); moveClick(e);
    if (t.closest('.rt-tab')) setTimeout(function () { $$('[data-hc-box]').forEach(function (x) { home(); grid(x); }); }, 0);
  });
  D.addEventListener('input', function (e) { var b = e.target.closest && e.target.closest('#my-ed-us,#my-ed-kr'); if (b && e.target.tagName === 'INPUT') { e.target.style.borderColor = '#6B7280'; preview(b); } });
  D.addEventListener('input', function (e) { var i = e.target; if (i.getAttribute && i.getAttribute('data-u')) unitLive(i); });
  D.addEventListener('focusin', function (e) { var i = e.target; if (i.getAttribute && i.getAttribute('data-u')) { var v = bare(i); if (v !== i.value) i.value = v; } });
  D.addEventListener('focusout', function (e) { var i = e.target; if (i.getAttribute && i.getAttribute('data-u')) unitOn(i); });
  D.addEventListener('change', function (e) { var k = e.target.getAttribute && e.target.getAttribute('data-rd'); if (k) { RP[k] = e.target.value; pane(); } });
  D.addEventListener('keydown', function (e) { if (e.key === 'Escape' && $('[data-ms-sheet].on')) closeSheet(); if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches('a[role=button][tabindex]')) { e.preventDefault(); e.target.click(); } });
  D.addEventListener('toggle', function (e) { var d = e.target; if (d.matches && d.matches('[data-grand]')) { var w = $('.ms-wt'); if (w) w.classList.toggle('off', !d.open); } }, true);
  var DR = null;
  D.addEventListener('pointerdown', function (e) { var c = e.target.closest && e.target.closest('[data-hcell]'); if (!c || e.target.closest('[data-hfull]')) return; var k = c.getAttribute('data-hcell'); DR = { c: c, k: k, x: e.clientX, p: PAN[k] || 0 }; try { c.setPointerCapture(e.pointerId); } catch (x) {} });
  D.addEventListener('pointermove', function (e) { if (!DR) return; var dx = e.clientX - DR.x; if (!DR.mv && Math.abs(dx) < 6) return; DR.mv = 1; PAN[DR.k] = DR.p + Math.round(dx / 4); $('[data-th]', DR.c).innerHTML = thumb(DR.k, +DR.c.getAttribute('data-w'), 164); });
  ['pointerup', 'pointercancel'].forEach(function (k) { D.addEventListener(k, function () { DR = null; }); });
  var RW = W.innerWidth; W.addEventListener('resize', function () { if (W.innerWidth === RW) return; RW = W.innerWidth; pane(); });
  W.addEventListener('storage', function (e) { if (e.key === HKEY && !OPEN) { H = load(); all(); } });

  /* ───────── 시작 ───────── */
  var fail = false;
  function draw() { hold(); if (W.nfMyReport) W.nfMyReport($('#my-report')); ['us', 'kr'].forEach(edit); cash(); sched(); }
  function all() {
    var ms = mkts(), us = ms.indexOf('us') >= 0; fail = false; draw();
    return Promise.all(ms.map(list).concat(us ? [fxLoad()] : [])).then(draw, function () { fail = true; draw(); throw 0; }).then(function () {
      if (V === 'news') newsAll(); if (V === 'set' || V === 'move') return;
      return Promise.all(allStocks().map(function (x) { return stock(x.m, x.t); }).concat(V ? [] : ms.map(bench))).then(function () { if (!OPEN) draw(); });
    }).catch(function (e) { if (e) console.error('[MY]', e); if (V === 'news') { news(); sched(); } });
  }
  W.NFMy = { H: function () { return H; }, F: F, B: B, posAt: posAt, fxAt: fxAt, sells: sells, name: name, line: line, ud: ud, cards: cards, tip: tip, sw: sw, K: K, r1: r1, pctS: pctS, wonH: wonH, krw: krw, sector: function (x) { var r = row(x); return (r && r.s) || (r && L[x.m].etf[x.t] ? 'ETF' : '기타'); }, dayMove: dayMove, toEnd: toEnd, today: today, logo: logo, order: order };
  if (V === 'set') settings();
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
