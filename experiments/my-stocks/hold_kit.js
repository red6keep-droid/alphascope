/* 보유 종목 화면 한 벌 — window.NFHold(K, X, NC, R, S). 맨 위 카드 · 비중 막대 · 종목 줄(가격 | 차트) · 자산 흐름 · 거래(매수 | 매도) · 손익을 그리고 누르기도 받는다.
   쓰는 곳 = MY(my_page.js, 이 브라우저에 적은 보유 종목) · 모의투자 한 사람 화면(invest_open.js, 공개 기록). 두 화면의 형식이 같도록 그리는 코드는 여기 하나다.
   K 디자인 값 · X = NFKit(K) · NC = 봉차트(candle_chart.js) · R = 화면이 들어가는 자리(id 있음).
   자료 = use({h 보유, log 기록, cash, fx}) — 꼴은 my_page.js 맨 위 설명과 같다. log 에 fe 수수료 · tx 세금이 적혀 있으면 요율로 세지 않고 그 값을 쓴다.
   S = 화면마다 다른 것: redraw() 다시 그리기(꼭) · basis(환율) 종목 줄 아래 안내(꼭) · gk 카드 접힘을 적는 이름(꼭)
       · MY: alerts bell bellOn top edit addLink fxDay · 모의투자: until {us,kr} 평가한 날 · row(x, 목록 줄, 종목 파일) 종가 바꿔 넣기 · flowAll per flow* 전체 그래프 · tradeTop 거래가 1단 탭 · divs divTip paid · K.blank = 빈 화면(buy sell profit period flow) */
window.NFHold = function (K, X, NC, R, S) {
  'use strict';
  var D = document, W = window, UP = K.up, DN = K.down, NOTE = '#6B7280', H = { h: [], log: [], cash: null, fx: {} }, FX = 0;
  var esc = X.esc, md = X.md, n0 = X.n0, n2 = X.n2, money = X.money, wonU = X.wonU, wonH = X.wonH, ud = X.ud, pctS = X.pctS, cards = X.cards, getJ = X.getJ, ticks = X.ticks, tw = X.tw, axisT = X.axisT;
  var today = X.today, qty = X.qty, r1 = X.r1, flag = X.flag, tip = X.tip, small = X.small, sw = X.sw, rtag = X.rtag;
  var CDN = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@';
  function $(s, r) { return (r || D).querySelector(s); }
  function $$(s, r) { return [].slice.call((r || D).querySelectorAll(s)); }

  /* ───────── 기록에서 세기 ───────── */
  function lastFx() { var k = Object.keys(H.fx).sort(); return k.length ? +H.fx[k[k.length - 1]] : 0; }
  function fxAt(d) {   // 그날 환율 = 적어 둔 것 가운데 그날 이전 마지막, 없으면 가장 이른 것
    var k = Object.keys(H.fx).sort(), v = 0; k.forEach(function (x) { if (x <= d || !v) v = +H.fx[x]; }); return v || FX;
  }
  function posAt(m, t, day) {   // 그날 끝에 가지고 있던 수량 · 평균
    var r = null; H.log.forEach(function (x) { if (x.m === m && x.t === t && x.d <= day) r = x; });
    return r && r.rq > 0 ? { q: r.rq, a: r.ra } : null;
  }
  function firstDay() { return H.log.reduce(function (a, x) { return !a || x.d < a ? x.d : a; }, ''); }

  /* ───────── 자료 ───────── */
  var Q = X.quotes(), L = Q.L, once = Q.once, file = Q.file, list = Q.list, F = {}, B = {};
  function fxLoad() {
    return once('fx', function () { return getJ([K.kr || CDN + 'gh-pages/kr.json']).then(function (d) {
      var f = (d.figures || []).filter(function (x) { return x.name === '원/달러 환율'; })[0];
      if (!f || !(f.v > 0)) throw 0; FX = f.v; if (S.fxDay) S.fxDay(f.day, f.v);
      return FX;
    }); }).catch(function () { FX = lastFx(); return FX; });
  }
  function stock(m, t) {   // {bars, ma200, earn, dv} — 파일이 없는 종목(ETF 등)은 종목 페이지의 봉차트 자료, 200일선은 일봉에서 계산
    return once('F' + m + t, function () {
      return file(m, encodeURIComponent(t) + '.json').then(function (d) { return { bars: NC.unpack(d), ma: d.ma200, earn: d.earn && d.earn.date, dv: d.dv || [], news: d.news || [], good: d.good, bad: d.bad }; }).catch(function () {
        var r = L[m] && L[m].by[t]; if (!r || !r.u || K.pages) return {};
        return fetch(r.u).then(function (x) { if (!x.ok) throw 0; return x.text(); }).then(function (h) { return { bars: NC.fromPage(h), dv: [] }; });
      }).then(function (o) {
        if (o.bars && S.until) { o.bars = o.bars.filter(function (b) { return b[0] <= S.until[m]; }); if (o.bars.length >= 200) o.ma = 0; }   // 평가한 날까지만 — 200일선도 그날까지로 다시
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
  function row(x) { var r = (L[x.m] && L[x.m].by[x.t]) || null; return S.row ? S.row(x, r, F[x.m + x.t]) : r; }
  function name(x) { var r = row(x); return r ? r.n : x.t; }
  function href(x) { var r = row(x); return r && r.u ? r.u : '/p/stock.html?s=' + encodeURIComponent(x.t); }
  function krw(m, v, fx) { return m === 'us' ? v * (fx || FX) : v; }
  function priced() { return H.h.filter(function (x) { return row(x) && row(x).p > 0 && (x.m !== 'us' || FX); }); }
  function allStocks() { var o = {}; H.h.concat(H.log).forEach(function (x) { o[x.m + x.t] = x; }); return Object.keys(o).map(function (k) { return o[k]; }); }

  function logo(x, z, gap) { return X.logo(x.t, (row(x) || {}).lg, z, gap); }
  function left(x, sub, attr) { return X.left(logo(x, 35, 11), name(x), sub, attr); }

  /* ───────── 맨 위 카드 ───────── */
  var RG = 'display:grid;grid-template-columns:auto 1fr auto auto;column-gap:10px;align-items:baseline;font-size:15px;line-height:22px;color:#333;font-weight:400;';
  var GK = S.gk;   // 맨 위 카드를 접어 둔 표시(이 브라우저) — 다음에 열어도 접힌 그대로
  function norm(t) { return String(t || '').toLowerCase().replace(/[\s·.,\-()]/g, ''); }
  function search(q, NAMES) {   // 종가가 있는 종목 안에서 — 별명 · 영문 이름은 검색 창의 이름 파일(names.json)
    q = norm(q); if (!q) return []; var al = {}, o = [];
    (NAMES || []).forEach(function (r) { al[r.m + r.t] = (r._k || []).slice(1); });
    ['us', 'kr'].forEach(function (m) { var by = L[m] && L[m].by; for (var t in by) { var r = by[t], n = norm(r.n), i = n.indexOf(q); if (i >= 0 || norm(t).indexOf(q) === 0 || (al[m + t] || []).some(function (k) { return k.indexOf(q) === 0; })) o.push([i === 0 ? 0 : 1, -(r.c || 0) * (m === 'us' ? 1400 : 1), { m: m, t: t }]); } });
    return o.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; }).map(function (x) { return x[2]; });
  }
  function hit(x, j) {   // 찾은 종목 한 줄(누르면 data-pick = 시장 + 코드)
    return '<button type="button" data-pick="' + x.m + esc(x.t) + '" style="display:flex;align-items:center;width:100%;padding:10px 12px;background:#fff;border:0;' + (j ? 'border-top:1px solid #F1F5F9;' : '') + 'text-align:left;cursor:pointer;font:inherit;font-size:16px;line-height:24px;color:#111;">' + logo(x, 22, 6) + '<b style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(name(x)) + '</b><span style="flex:none;margin-left:auto;padding-left:10px;font-size:14px;color:' + NOTE + ';">' + (x.m === 'us' ? '미국' : '한국') + ' · ' + esc(x.t) + '</span></button>';
  }
  /* 맨 위 카드 + 비중 막대 — 총 자산(주식 + 현금) → 평가 손익(보유 종목의 매수 금액 대비) · 매수 금액 → 나라별 → 현금. MY · 모의투자 · 가상 투자자의 두 지갑이 모두 같은 꼴 · o {total 지금 금액, cash, loan, fresh 아직 주문 전, name · icon 카드 이름과 그 뒤 그림(가상 투자자의 모의투자 지갑 = 모의투자 자산 + 과녁 — 없으면 총 자산)} = 모의투자 쪽(현금이 지갑에서 옴). fresh = 주황 카드 · 빨간 금액, 비중 막대 없음 */
  function grand(o) {
    var P = priced(), T = { us: [0, 0, 0], kr: [0, 0, 0] };
    P.forEach(function (x) { var t = T[x.m]; t[0] += krw(x.m, x.q * x.a); t[1] += krw(x.m, x.q * row(x).p); t[2]++; });
    var cost = T.us[0] + T.kr[0], val = T.us[1] + T.kr[1], g = val - cost, fresh = o && o.fresh;
    var cash = o ? o.cash : H.cash ? H.cash.k + H.cash.d * FX : 0, all = o ? o.total : val + cash;
    var df = o && o.base ? Math.round(all - o.base) : g, kind = df > 0 || fresh ? 'positive' : df < 0 ? 'negative' : 'neutral', c = K.card[kind];   // 카드 색 · 총 자산 색 = 원금(o.base)보다 늘었나 줄었나. 원금을 모르는 MY 는 평가 손익
    if (!P.length && !o && !(cash > 0)) return '';
    function cell(n, amt, rate) { return '<span style="white-space:nowrap;font-size:14px;color:' + NOTE + ';padding-left:3px;">' + n + '</span><span></span><span style="white-space:nowrap;text-align:right;">' + (rate || '') + '</span><span style="white-space:nowrap;text-align:right;">' + amt + '</span>'; }
    function gl(n, v, g, base) {   // 시장 줄 = 지금 가치, 그 아래 작은 글씨로 손익 — 손익만 두면 산 금액이 0원인 것처럼 읽힌다
      return cell(n, '<span style="color:#111;">' + wonH(v, 15) + '</span>') + '<span style="grid-column:1/-1;text-align:right;white-space:nowrap;font-size:13px;line-height:20px;color:' + NOTE + ';">손익 ' + ud(g, Math.abs(g / base * 100).toFixed(1) + '%', 13) + ' · ' + ud(g, wonH(g, 13), 13, true) + '</span>';
    }
    var rule = '<span aria-hidden="true" style="grid-column:1/-1;height:1px;background:' + c[1] + ';margin:8px 0;"></span>';
    function main(n, amt, rate) { return cell('<b style="font-size:15px;font-weight:700;color:#111;">' + n + '</b>', '<b style="font-weight:700;color:#111;">' + amt + '</b>', rate && '<b style="font-weight:700;color:#111;">' + rate + '</b>'); }   // 큰 갈래 줄 = 진한 글씨
    var h = (P.length ? main('평가 손익', ud(g, wonH(g, 15), 15, true), ud(g, Math.abs(g / cost * 100).toFixed(1) + '%', 15)) + cell('매수 금액', '<span style="font-size:14px;color:' + NOTE + ';">' + wonH(cost, 14) + '</span>') : '');
    if (o && o.spent > 0) h += '<span style="grid-column:1/-1;display:flex;justify-content:space-between;gap:8px;white-space:nowrap;font-size:14px;color:' + NOTE + ';"><span style="padding-left:3px;">낸 수수료 · 환전 비용' + (o.taxed ? ' · 세금' : '') + '</span><span>−' + wonH(o.spent, 14) + '</span></span>';   // 원금에서 비용으로 나간 돈 (모의투자만). 이름이 길어 칸 셋을 다 쓴다 — 첫 칸에 두면 금액이 카드 밖으로 밀린다
    var first = true;
    order().forEach(function (m) { if (!T[m][2]) return; h += (first ? rule : '') + gl((m === 'us' ? '미국 ' : '한국 ') + T[m][2] + '종목', T[m][1], T[m][1] - T[m][0], T[m][0]); first = false; });
    h += (h ? rule : '') + main('현금', wonH(cash, 15));   // 현금 = 맨 아래. 비중은 바로 아래 막대에 있어 적지 않는다
    if (o && o.loan) h += cell('빌린 금액', wonH(o.loan, 15));
    // 이름이 길어(모의투자 자산) 좁은 화면에서 금액이 한 줄에 안 들어가면 금액이 아랫줄 오른쪽으로 내려간다 — 카드 밖으로 밀리지 않게
    var top = '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;column-gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;padding-left:3px;">' + (o && o.name ? o.name + (o.icon || '') : '총 자산') + '</span><span style="display:inline-flex;align-items:center;white-space:nowrap;margin-left:auto;"><span style="font-size:21px;line-height:28px;font-weight:800;color:' + (df > 0 || fresh ? UP : df < 0 ? DN : '#111') + ';">' + wonH(all, 21, 4) + '</span>' + K.efold[kind] + '</span></div>';
    var card = '<div data-cards="1">' + K.dcard[kind].replace('%T%', function () { return '<details data-acc="1" data-grand="1"' + (flag(GK) ? '' : ' open') + '><summary style="list-style:none;cursor:pointer;display:block;">' + top + '</summary><div style="' + RG + 'column-gap:5px;margin:6px 0 0;">' + h + '</div></details>'; }) + '</div>';
    return card + (fresh ? '' : weight(T.us[1], T.kr[1], cash));
  }
  function weight(us, kr, cash) {
    var all = us + kr + cash, seg = [['미국 주식', us, K.wcol.us], ['한국 주식', kr, K.wcol.kr], ['현금', cash, K.wcol.cash]].filter(function (x) { return x[1] > 0; });
    var bar = seg.map(function (x) { var w = x[1] / all * 100; return '<span style="display:block;width:' + w.toFixed(1) + '%;background:' + x[2][0] + ';color:' + x[2][1] + ';font-size:14px;font-weight:700;text-align:center;line-height:24px;overflow:hidden;white-space:nowrap;">' + (w >= 8 ? Math.round(w) + '%' : '') + '</span>'; }).join('');
    var leg = seg.map(function (x) { return '<span style="display:inline-flex;align-items:center;gap:5px;margin:0 12px 0 0;white-space:nowrap;"><span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:' + x[2][0] + ';"></span>' + x[0] + ' ' + Math.round(x[1] / all * 100) + '%</span>'; }).join('');
    return '<div class="ms-wt' + (flag(GK) ? ' off' : '') + '"><div><div style="margin:0 0 8px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:12px 12px 9px;"><span style="font-size:14px;line-height:20px;color:#111;font-weight:700;display:block;">주식 비중 ' + Math.round((us + kr) / all * 100) + '%</span>' +
      '<span style="display:flex;width:100%;height:24px;border-radius:6px;overflow:hidden;background:#F1F5F9;margin:5px 0 8px;">' + bar + '</span><span style="display:block;padding-left:10px;font-size:13px;line-height:24px;color:' + NOTE + ';margin:0 0 5px;">' + leg + '</span></div></div></div>';
  }


  /* ───────── 종목 줄 ───────── */
  /* 종목 줄 = 넘겨보기(mock_my_stocks.swipe_card · SWIPE_CSS 와 같은 꼴) — 왼쪽 칸 · 알림 내용은 밀리는 상자 밖(고정), 오른쪽은 지금 가격(추세 · 오늘 등락 / 종가) → 밀면 내 수익(수익률 / 수익금) */
  function usdS(v, px, ratio) { return '<span style="font-size:' + Math.round(px * (ratio || .8)) + 'px;vertical-align:1px;">$</span>' + n2(v); }
  function rows(m) {
    var TOP = 'display:flex;align-items:center;gap:8px;font-size:14px;line-height:22px;', xs = H.h.filter(function (x) { return x.m === m; }), inner = '<span class="ms-swb"></span>', over = '';
    xs.forEach(function (x, i) {
      var r = row(x), al = S.alerts ? S.alerts(x) : [], f = F[x.m + x.t], gr = 2 * i + 1, at = ' data-row-link="1" data-href="' + esc(href(x)) + '" style="grid-row:' + gr + ';', cell = function (k, h) { return '<span' + at + '" class="ms-swg ' + k + '">' + h + '</span>'; };
      if (i) inner += '<span class="ms-sws" style="grid-row:' + gr + ';"></span>';
      if (r) { var g = (r.p - x.a) * x.q, up = f && f.ma > 0 ? r.p > f.ma : null, c = r.r > 0 ? UP : r.r < 0 ? DN : '#111';
        inner += cell('now', '<span style="' + TOP + '">' + (up == null ? '' : ud(up ? 1 : -1, up ? '상승추세' : '하락추세', 14)) + (r.r == null ? '' : ud(r1(r.r), Math.abs(r.r).toFixed(1) + '%', 14)) + '</span>' +
          '<span style="font-size:16px;line-height:24px;color:' + c + ';font-family:var(--num);">' + (m === 'us' ? usdS(r.p, 16) : wonH(r.p, 16)) + '</span>') +
          cell('mine', '<span style="' + TOP + '">' + ud(g, Math.abs((r.p - x.a) / x.a * 100).toFixed(1) + '%', 14) + '</span>' +
          '<span style="font-size:16px;line-height:24px;">' + (m === 'us' && !FX ? '' : g ? ud(g, wonH(krw(m, r.p * x.q), 16), 16, true) : '<span style="color:#111;white-space:nowrap;">' + wonH(krw(m, r.p * x.q), 16) + '</span>') + '</span>');   // 아랫줄 = 지금 평가 금액(수량 × 종가, 원화) — 수익금이 아님(12-27 사용자), 색은 수익률과 같게 · 0% 면 검정(옆 칸 종가 · 총 자산과 같게)
      } else inner += cell('now', '<span style="font-size:14px;line-height:20px;color:' + NOTE + ';">종가 없음</span>') + cell('mine', '');
      over += left(x, qty(x.q) + '주 · ' + (m === 'us' ? usdS(x.a, 14, .86) : wonH(x.a, 14)), ' class="ms-swl' + (i ? '' : ' first') + (i === xs.length - 1 ? ' last' : '') + '"').replace(' style="', at);
      if (al.length) { var hid = S.bellOn(m) ? '' : ' hidden';
        inner += '<span data-alert="1"' + hid + ' class="ms-swt" style="grid-row:' + (gr + 1) + ';"></span>';
        over += '<span data-alert="1"' + hid + ' class="ms-swa" style="grid-row:' + (gr + 1) + ';"><span style="display:flex;flex-direction:column;gap:10px;">' + al.map(function (a) { return a[1]; }).join('') + '</span></span>'; }
    });
    return '<div data-cards="1" class="ms-sw" style="margin:0;" aria-label="옆으로 밀면 내 수익"><div class="ms-swc" style="grid-row:1/span ' + (2 * xs.length) + ';"><div class="ms-swk">' + inner + '</div></div>' + over + '</div>';
  }
  function closeDay(m, at) { return Q.closeDay(m, at || (S.until ? S.until[m] : '')); }

  /* ───────── 가격 | 차트 ───────── */
  var VIEW = 'price', COLS = 2, UNIT = 'D', PAN = {}, WK = {};
  function ic4(a, l) { return '<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="' + l + '"><path d="' + a + '" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>'; }
  var FSI = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>';
  /* 차트 보기에서 종을 켰을 때 — 종목 줄이 없으니 종목 알림을 차트 위 한 칸에 종목 이름과 함께 */
  function alertFlat(m) {
    if (!S.alerts || !S.bellOn(m)) return '';
    var h = H.h.filter(function (x) { return x.m === m; }).map(function (x) { var al = S.alerts(x); return al.length ? [x, al] : null; }).filter(Boolean).map(function (o, j) {
      return '<span style="display:block;padding:10px 0;' + (j ? 'border-top:1px solid #E2E8F0;' : '') + '"><span style="display:block;margin:0 0 6px;font-size:15px;line-height:22px;font-weight:700;color:#111;">' + esc(name(o[0])) + '</span><span style="display:flex;flex-direction:column;gap:10px;">' + o[1].map(function (a) { return a[1]; }).join('') + '</span></span>';
    }).join('');
    return h ? '<div data-alert-flat style="margin:0 0 10px;padding:2px 12px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:8px;">' + h + '</div>' : '';
  }
  function viewBox(m) {
    return '<div data-hc-box="' + m + '"><div class="wg-sw"><span class="wg-swl">' + sw('data-hv', [['price', '가격'], ['chart', '차트']], VIEW, '종목 표시') + (S.bell ? S.bell(m) : '') + '</span>' +
      (VIEW === 'chart' ? '<span class="wg-swr">' + sw('data-hcols', [[2, ic4('M2.5 2.5h4.5v4.5h-4.5zM9 2.5h4.5v4.5H9zM2.5 9h4.5v4.5h-4.5zM9 9h4.5v4.5H9z', '네 칸씩 보기')], [1, ic4('M2.5 2.5h11v4.5h-11zM2.5 9h11v4.5h-11z', '두 칸씩 보기')]], COLS, '한 화면에 보이는 수') + sw('data-hunit', [['D', '일봉'], ['W', '주봉']], UNIT, '차트 봉') + '</span>'
        : '<span style="display:inline-flex;align-items:center;gap:8px;min-width:0;"><span style="font-size:14px;line-height:20px;color:#6B7280;white-space:nowrap;">' + closeDay(m) + '</span>' + (S.edit ? S.edit(m) : '') + '</span>') + '</div>' +
      (S.top ? S.top(m) : '') + (VIEW === 'chart' ? alertFlat(m) + '<div data-hc-grid style="position:relative;"></div>' : rows(m)) + '</div>' +   // S.top = 종목 줄 · 차트 위에 싣는 알림(MY 의 관심 투자자 그날 거래)
      '<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0 12px;padding:6px 6px 4px;"><span style="min-width:0;font-size:14px;line-height:20px;color:' + NOTE + ';word-break:keep-all;">' + (VIEW === 'chart' ? '' : S.basis(FX)) + '</span>' + (S.addLink || '') + '</div>';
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
  var FLOW_MIN = 5;   // 선으로 읽히는 가장 적은 점 수 = 장이 열리는 한 주. 모자라면 그래프 대신 빈 화면, 모자란 기간(월별 · 주별)은 버튼도 없다
  var FL = { c: '', p: S.per || '월별' }, FN = S.flowNames || { all: '내 보유 종목', us: '미국 보유 종목', kr: '한국 보유 종목' };
  function closeAt(b, d, i) { var v = null; for (; i.n < b.length && b[i.n][0] <= d; i.n++) v = i.v = b[i.n]; return i.v; }
  function flow(c) {   // c = all | us | kr → {days, me(%), mk(%)|null}. 그날 끝에 가지고 있던 수량 × 그날 종가 ÷ (그날 수량 × 평균 매수가)
    if (c === 'all' && S.flowAll) return S.flowAll;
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
  /* 점 있는 선 그래프 = design_kit.trend_card(dots_all · fit) 와 같은 그림. ser = [[이름, 값들, 색, 비교?]] · o = {step, fit, sign, pops, when, ends, marks} */
  function line(labels, ser, fmt, o) {
    o = o || {}; var n = labels.length, vs = []; ser.forEach(function (s) { s[1].forEach(function (v) { if (v != null) vs.push(v); }); }); if (!n || !vs.length) return '';
    var T = ticks(Math.min.apply(0, vs), Math.max.apply(0, vs)), t0 = T[0], t1 = T[T.length - 1], HH = 164, Y = function (v) { return 26 + (t1 - v) / (t1 - t0) * (HH - 34); };
    var tf = axisT, ax = Math.ceil(Math.max.apply(0, T.map(function (t) { return tw(tf(t), 12); })) + 10);
    var lw = tw(fmt(ser[0][1][n - 1] || 0), 13), pad = Math.max(14, lw + 14), av = (R.clientWidth || 358) - 26 - ax, S = Math.max(o.step || 46, o.fit === false ? 0 : (av - pad) / n), wd = Math.round(n * S + pad), X = function (i) { return +(S / 2 + i * S).toFixed(1); };
    var g = T.map(function (t) { return '<line x1="0" x2="' + wd + '" y1="' + Y(t).toFixed(1) + '" y2="' + Y(t).toFixed(1) + '" stroke="#ECF0F5"/>'; }).join(''), dotsH = '', labs = '';
    ser.slice().reverse().forEach(function (s) {
      var pts = []; s[1].forEach(function (v, i) { if (v != null) pts.push([i, v]); });
      if (pts.length > 1) g += '<path d="' + pts.map(function (p, j) { return (j ? 'L' : 'M') + X(p[0]) + ',' + Y(p[1]).toFixed(1); }).join('') + '" fill="none" stroke="' + s[2] + '" stroke-width="' + (s[3] ? 1 : 2) + '" stroke-linejoin="round" stroke-linecap="round"/>';
      if (s[3]) return;
      pts.forEach(function (p) { var e = p[0] === n - 1, mk = o.marks && o.marks[p[0]]; if ((o.ends || o.marks) && !e && !mk) return;   // ends = 끝 점만 · marks = {자리: 색} 그 자리에 색 점(값 글자 없음)
        if (mk && !e) { dotsH += '<circle cx="' + X(p[0]) + '" cy="' + Y(p[1]).toFixed(1) + '" r="5" fill="' + mk + '" stroke="#fff" stroke-width="2"/>'; return; }
        dotsH += '<circle cx="' + X(p[0]) + '" cy="' + Y(p[1]).toFixed(1) + '" r="' + (e ? 5 : 3) + '" fill="#fff" stroke="' + s[2] + '" stroke-width="' + (e ? 4 : 2) + '"/>';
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
    var ms = order().filter(function (m) { return H.log.some(function (x) { return x.m === m; }); }), cs = (ms.length > 1 || S.flowAll ? [['all', '전체']] : []).concat(ms.map(function (m) { return [m, m === 'us' ? '미국' : '한국']; }));
    if (!cs.some(function (c) { return c[0] === FL.c; })) FL.c = cs[0] ? cs[0][0] : 'us';
    var f = flow(FL.c), nm = FN[FL.c], mk = { us: 'S&P 500', kr: '코스피' }[FL.c];
    var ps = !f ? [] : ['월별', '주별', '일별'].filter(function (x) { return pick(f, x).length >= FLOW_MIN; }), per = ps.indexOf(FL.p) < 0 ? ps[0] : FL.p;
    var any = ps.length || cs.some(function (c) { var o = c[0] !== FL.c && flow(c[0]); return o && o.days.length >= FLOW_MIN; });   // 어느 나라도 모자라면 고르는 줄도 두지 않는다
    var top = !cs.length || (f && !any) ? '' : '<div class="wg-sw">' + sw('data-flc', cs, FL.c, '나라') + (ps.length > 1 ? sw('data-flp', ps.map(function (x) { return [x, x]; }), per, '기간') : '') + '</div>';
    if (f && !ps.length) return top + K.blank.flow.replace('%N%', f.days.length ? '<br>(지금 ' + f.days.length + '일)' : '');
    if (!f) return top + small(S.flowNone || '보유 종목을 적은 날 이후의 종가가 나오면 그래프가 그려집니다.', 'padding:24px 6px;text-align:center;');
    var ix = pick(f, per), me = ix.map(function (i) { return f.me[i]; }), z = f.mk && ix.map(function (i) { return f.mk[i]; }), pm = '';
    var lab = ix.map(function (i) { var d = f.days[i], m = d.slice(0, 7), on = m !== pm; pm = m; return per === '월별' || on ? +d.slice(5, 7) + '월' : ''; });
    var g = line(lab, [[nm, me, K.main]].concat(z ? [[mk, z, '#94A3B8', 1]] : []), pctS, { step: per === '일별' ? 40 : 46, fit: per === '월별', when: ix.map(function (i) { return per === '월별' && i !== f.days.length - 1 ? +f.days[i].slice(5, 7) + '월 말' : md(f.days[i]); }),
      pops: me.map(function (v, i) { return nm + ' ' + pctS(v) + (z && z[i] != null ? ' · ' + mk + ' ' + pctS(z[i]) : ''); }) });
    var span = { '주별': '· 최근 6개월을 주마다 보여 줍니다.\n', '일별': '· 최근 3개월을 날마다 보여 줍니다.\n' }[per] || '';
    return top + '<div data-flow>' + g + '</div><div style="display:flex;align-items:center;gap:4px;position:relative;padding:8px 6px 4px;font-size:14px;line-height:20px;color:' + NOTE + ';">' + tip(span + '· 점을 누르면 그날 날짜와 값이 나옵니다.\n· ' + (S.flowFrom || '보유 종목을 처음 적은 날') + '(' + md(FL.c === 'all' ? f.days[0] : firstDay()) + ')부터 매일 종가로 계산합니다.' + (FL.c === 'all' ? ' ' + (S.flowAllTip || '전체 = 미국 종목을 환율로 원화로 바꿔 더한 값입니다.') : '\n· 비교 대상 : 같은 날부터 ' + mk + '가 움직인 비율입니다.')) + (FL.c === 'all' && S.flowAllName || { all: '', us: '미국 종목의 ', kr: '한국 종목의 ' }[FL.c] + '매수 금액 대비 수익률(%)') + '</div>';
  }

  /* ───────── 거래 · 손익 ───────── */
  var RP = { k: '전체', from: '', to: '' }, TR = 'buy';
  function rline(i, d, k, nm, amt, sub, memo, fees, more) {   // more = 메모 줄 오른쪽 끝에 붙이는 링크(S.why — 가상 투자자의 매수 이유 자세히 보기)
    var s = function (t) { return '<span style="font-size:14px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + t + '</span>'; };
    var L1 = ['<span style="display:flex;align-items:center;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + rtag(k) + esc(nm) + '</span>', '<span style="font-size:15px;line-height:22px;color:#333;">' + amt + '</span>'].concat(sub ? [s(sub)] : []), R1 = [s(dshow(d))].concat((fees || []).map(s)), h = '';
    for (var j = 0; j < Math.max(L1.length, R1.length); j++) h += '<span style="display:flex;align-items:center;min-width:0;' + (j === 1 ? 'margin-top:6px;' : '') + '">' + (L1[j] || '') + '</span><span style="display:flex;align-items:center;justify-content:flex-end;' + (j === 1 ? 'margin-top:6px;' : '') + '">' + (R1[j] || '') + '</span>';
    return '<span style="display:block;padding:19px 12px;' + (i ? K.sep : '') + '"><span style="display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:20px;align-items:center;">' + h + (memo ? '<span style="grid-column:1;margin:4px 0 0;font-size:14px;line-height:20px;color:' + NOTE + ';white-space:normal;word-break:keep-all;">“' + esc(memo) + '”</span>' : more ? '<span></span>' : '') + (more ? '<span style="grid-column:2;display:flex;justify-content:flex-end;align-self:end;margin:4px 0 0;">' + more + '</span>' : '') + '</span></span>';
  }
  function bline(i, x, more, sub) {   // 매도 줄도 같은 꼴(가격 파랑 · 매도한 수량 × 매도 가격, sub = 펼친 글 첫 줄 `정산 금액 …`). 가상 투자자의 매수 줄(S.why → more = {chev 접기 화살표, body 그래프 자리}) — 접으면 종목 | 날짜 · 수량 × 매수 가격(빨강), 펼치면 매수 이유 문장 + 그래프. 수수료는 적지 않는다
    var WD = x.k === 'buy' ? '매수' : '매도';
    var BTN = 'display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:10px;align-items:center;width:100%;margin:0;padding:0;border:0;background:none;font:inherit;text-align:left;color:inherit;cursor:pointer;';
    var head = '<span style="display:grid;grid-template-columns:auto minmax(0,1fr) auto;column-gap:0;align-items:center;min-width:0;">' + rtag(WD) +   // 수량 × 가격 = 종목 이름의 왼쪽 끝 선에 맞춘다(라벨 다음 칸)
      '<span style="min-width:0;font-size:16px;line-height:24px;font-weight:700;color:#111;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(name(x)) + '</span><span style="margin-left:12px;font-size:14px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + dshow(x.d) + '</span>' +
      '<span style="grid-column:2 / span 2;margin-top:6px;font-size:15px;line-height:22px;color:#333;">' + qty(x.q) + '주 × <span style="color:' + (x.k === 'buy' ? K.up : K.down) + ';font-weight:700;">' + money(x.m, x.p) + '</span></span></span>';
    if (!more) return '<span style="display:block;padding:19px 12px;' + (i ? K.sep : '') + '">' + head + '</span>';
    return '<span style="display:block;padding:19px 12px;' + (i ? K.sep : '') + '"><button type="button" data-fav-row aria-expanded="false" aria-label="' + esc(name(x)) + ' ' + WD + ' 이유와 그래프" style="' + BTN + '">' + head + '<span data-fav-chev style="display:flex;align-items:center;height:44px;">' + more.chev + '</span></button>' +
      '<div hidden>' + (sub ? '<span style="display:block;margin-top:12px;font-size:14px;line-height:20px;color:' + NOTE + ';">' + sub + '</span>' : '') + (x.n ? '<span style="display:block;margin-top:12px;font-size:15px;line-height:24px;color:#333;word-break:keep-all;">' + esc(x.n) + '</span>' : '') + '<span style="display:block;margin-top:14px;">' + more.body + '</span></div></span>';
  }
  function dshow(d) { return (d.slice(0, 4) === today().slice(0, 4) ? '' : d.slice(0, 4) + '.') + md(d); }
  function rlist(xs, noun) { return xs.length > 5 ? K.foldCard.replace('%A%', function () { return xs.slice(0, 5).join(''); }).replace('%B%', function () { return xs.slice(5).join(''); }).split('%L%').join(noun + ' ' + (xs.length - 5) + '건 더 보기') : cards(xs.join('')); }
  function sells() {
    return H.log.filter(function (x) { return x.k === 'sell'; }).map(function (x) {
      var f = K.fee[x.m], amt = x.p * x.q, fee = x.fe == null ? amt * f : x.fe, tax = x.tx == null ? (x.m === 'kr' ? amt * K.tax : 0) : x.tx, got = amt - fee - tax, cost = x.pa * x.q * (1 + f), fx = x.fx || fxAt(x.d);
      return { x: x, fee: fee, tax: tax, got: got, pct: (got - cost) / cost * 100, g: krw(x.m, got - cost, fx), fx: fx };
    });
  }
  function tradeTab() {
    var log = H.log.slice().reverse(), KN = { 'new': '적음', buy: '매수', set: '수정' }, h;
    if (TR === 'buy') h = log.filter(function (x) { return KN[x.k]; }).map(function (x, i) { return x.k === 'buy' && S.why ? bline(i, x, S.why(x)) : rline(i, x.d, KN[x.k], name(x), qty(x.k === 'buy' ? x.q : x.rq) + '주 × ' + money(x.m, x.k === 'buy' ? x.p : x.ra), '', x.n, x.k === 'buy' ? ['수수료 ' + money(x.m, x.fe == null ? x.p * x.q * K.fee[x.m] : x.fe)] : [], x.k === 'buy' && S.why ? S.why(x) : ''); });
    else h = sells().reverse().map(function (s, i) { var x = s.x; return S.why && S.why(x) ? bline(i, x, S.why(x), '정산 금액 ' + money(x.m, s.got)) : rline(i, x.d, '매도', name(x), qty(x.q) + '주 × ' + money(x.m, x.p), '정산 금액 ' + money(x.m, s.got), x.n, ['수수료 ' + money(x.m, s.fee)].concat(s.tax ? ['증권거래세 ' + money(x.m, s.tax)] : [])); });
    var bs = [['buy', '매수'], ['sell', '매도']];   // 1단 탭 바로 아래(모의투자) = 테두리 탭, 이미 테두리 탭 안(MY) = 알약 — 같은 꼴의 탭 줄이 겹치지 않게
    var tc = TR === 'buy' ? UP : DN, ink = function (h) { return h.replace('aria-selected="true"', 'aria-selected="true" style="color:' + tc + ' !important;' + (S.tradeTop ? 'border-color:' : 'box-shadow:inset 0 0 0 1px ') + tc + ' !important;"'); };   // 고른 탭 = 거래 줄 라벨(X.rtag)과 같은 색 — 매수 빨강 · 매도 파랑
    return ink(S.tradeTop ? X.tabs('data-tr', bs, TR, true) : sw('data-tr', bs, TR, '거래').replace('class="mkt-tabs', 'style="margin:0 0 10px;" class="mkt-tabs')) + (h.length ? rlist(h, TR === 'buy' ? '매수' : '매도') : K.blank[TR]);
  }
  function divs(from, to) {
    var o = [], s0 = firstDay(), t = today();
    allStocks().forEach(function (x) { if (x.m !== 'us') return; ((F[x.m + x.t] || {}).dv || []).forEach(function (v) {
      if (v[0] <= s0 || v[0] > t || v[0] < from || v[0] > to) return; var y = new Date(Date.parse(v[0]) - 864e5).toISOString().slice(0, 10), p = posAt(x.m, x.t, y); if (p) o.push({ x: x, d: v[0], q: p.q, v: v[1] }); }); });
    return o.sort(function (a, b) { return a.d < b.d ? 1 : -1; });
  }
  function back(n) { var t = new Date(today() + 'T00:00:00Z'); t.setUTCMonth(t.getUTCMonth() - n); return t.toISOString().slice(0, 10); }
  function shead(t, tp, body, open) { return '<details data-acc="1"' + (open ? ' open' : '') + ' style="margin:0 0 8px;"><summary style="list-style:none;cursor:pointer;display:flex;align-items:center;position:relative;margin:24px 0 8px;padding:0 6px;">' + tip(tp) + '<span style="font-weight:700;color:#111;font-size:16px;line-height:24px;">' + t + '</span><span style="margin-left:auto;">' + K.fold + '</span></summary>' + body + '</details>'; }
  function paidCard(t, tp, rs, open) { return shead(t, tp, cards(rs.map(function (r, i) { return '<span style="' + K.row + (i < rs.length - 1 ? 'padding-bottom:4px;' : '') + (i ? 'padding-top:4px;' : '') + '"><span style="display:flex;align-items:center;gap:7px;font-size:15px;line-height:22px;color:#111;"><span aria-hidden="true" style="width:3px;height:3px;border-radius:50%;background:#111;"></span>' + r[0] + '</span><span style="font-size:16px;line-height:24px;">' + wonH(r[1], 16) + '</span></span>'; }).join('')), open); }
  function profitTab() {   // 매도 · 배당 기록이 하나도 없으면 수수료 · 세금을 펼쳐 빈 화면과 한 화면에, 있으면 접어서 목록 뒤에
    if (RP.k !== '직접 입력') { RP.to = today(); RP.from = RP.k === '1개월' ? back(1) : RP.k === '3개월' ? back(3) : firstDay(); }
    var f = RP.from || '0000', t = RP.to || '9999', all = sells(), P = all.filter(function (s) { return s.x.d >= f && s.x.d <= t; }).reverse(), sum = P.reduce(function (a, s) { return a + s.g; }, 0), c = K.card[sum > 0 ? 'positive' : sum < 0 ? 'negative' : 'neutral'], cal = K.icon.cal;
    var box = function (k, l) { return '<span style="position:relative;display:block;flex:1 1 0;min-width:0;"><span style="position:absolute;left:10px;top:0;bottom:0;display:flex;align-items:center;color:' + NOTE + ';pointer-events:none;z-index:1;">' + cal + '</span><input type="date" data-rd="' + k + '" aria-label="' + l + '" value="' + RP[k] + '" style="height:41px;box-sizing:border-box;padding:0 8px 0 30px;border:1px solid #6B7280;border-radius:8px;background:#fff;font:inherit;font-size:15px;color:#111;display:block;width:100%;min-width:0;-webkit-appearance:none;appearance:none;"></span>'; };
    var DV = S.divs || divs, dv = DV(f, t), none = !all.length && !DV('0000', '9999').length, h = none ? '' : '<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:0 0 8px;">' + sw('data-rp', ['전체', '1개월', '3개월', '직접 입력'].map(function (x) { return [x, x]; }), RP.k, '기간') + (RP.k === '직접 입력' ? '' : '<span style="margin-left:auto;display:inline-flex;align-items:center;gap:4px;font-size:14px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + cal + '<span>' + dshow(f) + ' ~ ' + dshow(t) + '</span></span>') + '</div>' +
      (RP.k === '직접 입력' ? '<div style="display:flex;align-items:center;gap:8px;margin:0 0 10px;">' + box('from', '시작 날짜') + '<span style="color:' + NOTE + ';">~</span>' + box('to', '끝 날짜') + '</div>' : '');
    if (!P.length) h += dv.length ? '' : K.blank[h ? 'period' : 'profit'];   // 한 번도 매도 · 배당이 없으면 기간 고르는 줄도 두지 않는다
    else h += '<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;background:' + c[0] + ';border:1px solid ' + c[1] + ';border-radius:10px;padding:12px 14px;margin:0 0 8px;"><span style="font-size:16px;line-height:24px;color:#111;">총 손익 금액</span><span style="font-size:16px;line-height:24px;">' + ud(sum, '<b>' + n0(sum) + '</b>' + wonU(16), 16, true) + '</span></div>' +
      rlist(P.map(function (s, i) { var x = s.x; return '<span style="' + K.row + (i ? K.sep : '') + '">' + left(x, dshow(x.d) + ' · ' + qty(x.q) + '주 · 평균 ' + money(x.m, x.pa)) + '<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;"><b style="font-size:15px;line-height:22px;">' + ud(r1(s.pct), Math.abs(s.pct).toFixed(1) + '%', 15) + '</b><span style="font-size:16px;line-height:24px;">' + ud(s.g, wonH(s.g, 16), 16, true) + '</span></span></span>'; }), '손익');
    if (dv.length) h += shead('받은 배당', S.divTip || '· 받은 배당 : 고른 기간의 미국 주식 배당입니다. 미국에서 세금 15%를 떼고 받습니다.\n· 날짜 : 배당을 받을 사람이 정해지는 날(배당락일)입니다. 계좌에는 그 뒤에 들어옵니다.\n· 한국 주식 배당은 아직 넣지 않았습니다.',
      cards(dv.map(function (v, i) { var a = v.q * v.v; return rline(i, v.d, '배당', name(v.x), '<span style="font-size:14px;">' + qty(v.q) + '주 × ' + (v.x.m === 'us' ? '$' + (+v.v.toFixed(4)) + ' − 세금 15%' : n0(v.v) + '원 − 세금 15.4%') + '</span>', '', '', ['받은 금액 <span style="font-size:16px;color:#111;">' + money(v.x.m, v.net == null ? a * .85 : v.net) + '</span>']); }).join('')), !P.length);
    var put = function (c) { return h + (c && none ? '<div data-blank-foot style="display:flow-root;">' + c + '</div>' : c); };
    if (S.paid) return put(S.paid(paidCard, none));
    var y = today().slice(0, 4), ys = all.filter(function (s) { return s.x.d.slice(0, 4) === y; }), fee = 0, tax = 0, ug = 0;
    ys.forEach(function (s) { fee += krw(s.x.m, s.fee, s.fx); tax += s.tax; if (s.x.m === 'us') ug += s.g; });
    H.log.forEach(function (x) { if (x.k === 'buy' && x.d.slice(0, 4) === y) fee += krw(x.m, x.p * x.q * K.fee[x.m], x.fx || fxAt(x.d)); });
    return put(!fee && !tax ? '' : paidCard('올해 낸 수수료 · 세금', K.feeTip + '\n· 증권거래세 : 한국 주식 매도 금액의 ' + (K.tax * 100).toFixed(2) + '%\n· 미국 주식 양도세 : 한 해 동안 매도로 난 이익 · 손실을 원화로 더해 250만원을 뺀 뒤 22%(양도소득세 20% + 지방소득세 2%), 다음 해 5월 신고\n· 적은 매수 · 매도 기록만 셉니다.',
      [['매매 수수료', fee], ['증권거래세', tax], ['미국 주식 양도세 (예상)', Math.max(0, ug - 25e5) * .22]], none));
  }

  /* ───────── 누르기 ───────── */
  D.addEventListener('click', function (e) {
    var t = e.target, b; if (!t.closest) return;
    if ((b = t.closest('[data-hv]'))) { VIEW = b.getAttribute('data-hv'); S.redraw(); return; }
    if ((b = t.closest('[data-hcols]'))) { COLS = +b.getAttribute('data-hcols'); S.redraw(); return; }
    if ((b = t.closest('[data-hunit]'))) { UNIT = b.getAttribute('data-hunit'); PAN = {}; S.redraw(); return; }
    if ((b = t.closest('[data-hfull]'))) { var k = b.getAttribute('data-hfull'), c = candle({ m: k.slice(0, 2), t: k.slice(2) }); if (c && c.__c) c.__c.toggleFull(); return; }
    if ((b = t.closest('[data-flc]'))) { FL.c = b.getAttribute('data-flc'); S.redraw(); return; }
    if ((b = t.closest('[data-flp]'))) { FL.p = b.getAttribute('data-flp'); S.redraw(); return; }
    if ((b = t.closest('[data-tr]'))) { TR = b.getAttribute('data-tr'); S.redraw(); return; }
    if ((b = t.closest('[data-rp]'))) { RP.k = b.getAttribute('data-rp'); S.redraw(); return; }
    if ((b = t.closest('#' + R.id + ' details[data-fold] > summary'))) { e.preventDefault(); var dt = b.parentNode, mo = dt.previousElementSibling; if (!mo || !mo.hasAttribute('data-my-more')) { mo = b.nextElementSibling; mo.setAttribute('data-my-more', ''); mo.hidden = true; mo.style.display = 'none'; dt.parentNode.insertBefore(mo, dt); } var sh = mo.hidden; mo.hidden = !sh; mo.style.display = sh ? 'block' : 'none'; b.querySelector('span').textContent = sh ? '접기' : dt.getAttribute('data-label'); var cv = b.querySelector('.acc-chev'); if (cv) cv.style.transform = sh ? 'rotate(180deg)' : ''; return; }
    if (t.closest('.rt-tab')) setTimeout(function () { $$('[data-hc-box]').forEach(function (x) { home(); grid(x); }); toEnd(R); if (W.__msswFit) W.__msswFit(); }, 0);
  });
  D.addEventListener('change', function (e) { var k = e.target.getAttribute && e.target.getAttribute('data-rd'); if (k) { RP[k] = e.target.value; S.redraw(); } });
  D.addEventListener('toggle', function (e) { var d = e.target; if (d.matches && d.matches('[data-grand]')) { var w = $('.ms-wt'); if (w) w.classList.toggle('off', !d.open); try { if (d.open) localStorage.removeItem(GK); else localStorage.setItem(GK, '1'); } catch (x) {} } }, true);
  var DR = null;
  D.addEventListener('pointerdown', function (e) { var c = e.target.closest && e.target.closest('[data-hcell]'); if (!c || e.target.closest('[data-hfull]')) return; var k = c.getAttribute('data-hcell'); DR = { c: c, k: k, x: e.clientX, p: PAN[k] || 0 }; try { c.setPointerCapture(e.pointerId); } catch (x) {} });
  D.addEventListener('pointermove', function (e) { if (!DR) return; var dx = e.clientX - DR.x; if (!DR.mv && Math.abs(dx) < 6) return; DR.mv = 1; PAN[DR.k] = DR.p + Math.round(dx / 4); $('[data-th]', DR.c).innerHTML = thumb(DR.k, +DR.c.getAttribute('data-w'), 164); });
  ['pointerup', 'pointercancel'].forEach(function (k) { D.addEventListener(k, function () { DR = null; }); });
  var RW = W.innerWidth; W.addEventListener('resize', function () { if (W.innerWidth === RW) return; RW = W.innerWidth; S.redraw(); });

  /* c = us · kr 종목 줄 | flow 자산 | trade 거래 | profit 손익 */
  function view(c) { return c === 'us' || c === 'kr' ? viewBox(c) : c === 'flow' ? flowTab() : c === 'trade' ? tradeTab() : profitTab(); }
  function after(p) { $$('[data-hc-box]', p).forEach(grid); toEnd(p); if (W.__msswFit) W.__msswFit(); if ($('[data-flow]', p) && W.nfGraphMotion) W.nfGraphMotion(p); }   // 넣은 뒤 — 차트 · 넘겨 보기 자리
  return { closeDay: closeDay, use: function (h) { return (H = h); }, setFx: function (v) { FX = v; }, fx: function () { return FX; }, L: L, F: F, B: B, list: list, stock: stock, bench: bench, fxLoad: fxLoad, lastFx: lastFx, fxAt: fxAt, posAt: posAt, firstDay: firstDay,
    mkts: mkts, homeM: homeM, order: order, row: row, name: name, href: href, krw: krw, allStocks: allStocks, logo: logo, left: left, sells: sells, dayMove: dayMove, line: line, toEnd: toEnd, dshow: dshow,
    norm: norm, search: search, hit: hit, grand: grand, view: view, home: home, after: after };
};
