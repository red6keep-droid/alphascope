/* MY · 모의투자의 `투자분석` 탭 — 매수 · 매도 기록(log)에서만 센다. 화면 확정본 = mock_invest_report.py. 자료 · 그리기 부품은 my_page.js 가 window.NFMy 로, invest_open.js 가 둘째 인자로 넘겨 준다(words = 모의투자 쪽 말로 바꿀 글 [[앞, 뒤], …]).
   셀 기록이 없는 카드는 그리지 않는다(빈 카드 · 0% 를 보이지 않음). 목업에 있으나 아직 없는 카드 = 회원 평균이 있어야 하는 `나는 어떤 방식으로 거래하나?`,
   재료 방향 자료가 있어야 하는 `재료 방향대로 매수했나`, 올해 첫날 기록이 있어야 하는 `가만히 있었다면`.
   셈: 매수 한 건 = 한 묶음(lot). 매도하면 그때 남은 묶음이 모두 같은 비율로 준다(평균 매수가 방식과 같은 결과). 처음 적은 종목은 산 날을 모르므로 수익률 비교는 적은 날 종가부터. */
(function () {
  'use strict';
  var N, K, TAB = '손익', MK = {}, OPEN = {}, ROOT = null;
  var TABS = ['손익', '매수', '매도', '거래 방식'], SAY = { '손익': 'bars', '매수': 'clip', '매도': 'scope', '거래 방식': 'finger' }, NM = { all: '전체', us: '미국', kr: '한국' };
  var NOTE = '#6B7280', C2 = '#94A3B8', TEAL, AF = 60;
  var esc = window.NFKit({}).esc;
  function b(t) { return '<b>' + t + '</b>'; }
  function pc(a, c) { return c ? Math.round(a / c * 100) : 0; }
  function avg(a) { return a.length ? a.reduce(function (x, y) { return x + y; }, 0) / a.length : 0; }
  function sum(a, f) { return a.reduce(function (x, y) { return x + f(y); }, 0); }
  function f1(v) { return N.pctS(v); }
  function days(a, c) { return Math.round((Date.parse(c) - Date.parse(a)) / 864e5); }
  function sgn(v) { return Math.abs(v) < 0.05 ? '0.0%' : N.ud(v, Math.abs(v).toFixed(1) + '%', 16); }
  function won(v) { v = Math.round(Math.abs(v) / 1e4); return v >= 1e4 ? Math.floor(v / 1e4) + '억' + (v % 1e4 ? ' ' + (v % 1e4).toLocaleString('en-US') + '만원' : '원') : v ? v.toLocaleString('en-US') + '만원' : '1만원 미만'; }
  function swon(v) { return N.ud(v, won(v), 16); }

  /* ───────── 그림 ───────── */
  var T = function (t) { return K.chartTitle + esc(t).replace(/\(([^()]*)\)/g, '<span style="font-weight:400;font-size:13px;">($1)</span>') + '</span>'; };
  function box(t, sw, h) { return T(t) + '<span style="' + K.multi + 'margin:0 -5px;">' + (sw ? '<span style="display:flex;justify-content:flex-end;gap:6px;padding:10px 10px 2px;">' + sw + '</span>' : '') + '<span style="display:block;padding:10px 12px 0;">' + h + '</span></span>'; }
  /* 세로 막대 — items = [[이름, [값, …], [색, …]]]. 색 없으면 부호 색 */
  function wide(s) { return s.split('').reduce(function (a, c) { return a + (c.charCodeAt(0) > 0x2E80 ? 10.6 : 7.2); }, 0); }
  function lab(n) {   // 막대 아래 종목 이름 = 두 줄까지. 띄어쓴 곳에서 먼저 나누고, 넘치면 …
    var out = [''], fit = function (s) { var c = s; while (wide(c) > 58) c = c.slice(0, -1); return c === s ? s : c.slice(0, -1).trim() + '…'; };
    n.split(' ').forEach(function (w) { var k = out.length - 1, j = out[k] ? out[k] + ' ' + w : w; if (!out[k] || wide(j) <= 58) out[k] = j; else out.push(w); });
    if (out.length === 1 && wide(n) > 58) { var i = 1; while (wide(n.slice(0, i + 1)) <= 58) i++; out = [n.slice(0, i), n.slice(i)]; }
    return out.length > 2 ? fit(out[0]) + '\n' + fit(out[1] + ' ' + out.slice(2).join(' ')) : out.map(fit).join('\n');
  }
  function bars(t, sw, items, fmt, sign, leg) {
    if (!items.length) return '';   // 그릴 막대가 없으면 빈칸(멈추지 않게)
    var W = Math.max(260, (ROOT.clientWidth || 358) - 26 - 28), n = items.length, all = [], H = 150; items.forEach(function (x) { all = all.concat(x[1]); });
    var hi = Math.max.apply(0, all.concat([0])), lo = Math.min.apply(0, all.concat([0])), rg = hi - lo || 1, top = 22, bot = lo < 0 ? 20 : 4, Y = function (v) { return top + (hi - v) / rg * (H - top - bot); };
    var S = Math.max(W / n, 44, Math.max.apply(0, items.map(function (x) { return Math.max.apply(0, x[0].split('\n').map(wide)) + 2; }))), TW = S * n, k = items[0][1].length, bw = Math.min(34, Math.floor((S - 14) / k)), g = '', lines = 1;
    items.forEach(function (x, i) {
      var cx = i * S + S / 2; x[1].forEach(function (v, j) { var c = (x[2] && x[2][j]) || (v < 0 ? K.barDn : K.barUp), x0 = cx - k * bw / 2 + j * bw + 1, y = Math.min(Y(v), Y(0)), h = Math.max(1, Math.abs(Y(v) - Y(0)));
        g += '<rect x="' + x0.toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + (bw - 2) + '" height="' + h.toFixed(1) + '" rx="3" fill="' + c + '"/><text x="' + (x0 + bw / 2 - 1).toFixed(1) + '" y="' + (v < 0 ? y + h + 14 : y - 5).toFixed(1) + '" text-anchor="middle" font-size="12" fill="' + (sign ? v > 0 ? K.up : v < 0 ? K.down : '#111' : '#111') + '">' + esc(fmt(v)) + '</text>'; });
      var ls = x[0].split('\n'); lines = Math.max(lines, ls.length); g += '<text text-anchor="middle" font-size="12" fill="' + NOTE + '">' + ls.map(function (s, q) { return '<tspan x="' + cx.toFixed(1) + '" y="' + (H + 16 + q * 16) + '">' + esc(s) + '</tspan>'; }).join('') + '</text>';
    });
    var hh = H + 10 + lines * 16;
    return box(t, sw, (leg ? '<span style="display:flex;justify-content:flex-end;gap:12px;font-size:13px;line-height:24px;color:' + NOTE + ';">' + leg.map(function (l) { return '<span style="display:inline-flex;align-items:center;gap:5px;white-space:nowrap;"><i style="width:9px;height:9px;border-radius:2px;background:' + l[1] + ';"></i>' + esc(l[0]) + '</span>'; }).join('') + '</span>' : '') +
      '<span style="display:block;overflow-x:auto;scrollbar-width:none;"><svg width="' + TW.toFixed(0) + '" height="' + hh + '" viewBox="0 0 ' + TW.toFixed(0) + ' ' + hh + '" style="display:block;"><line x1="0" x2="' + TW + '" y1="' + Y(0).toFixed(1) + '" y2="' + Y(0).toFixed(1) + '" stroke="#CBD5E1"/>' + g + '</svg></span>');
  }
  function pie(t, sw, parts, center, unit, extra) {   // parts = [[이름, 값, 색]] — 원형 가운데 · 범례 아래(mock pie_block below)
    var tot = sum(parts, function (p) { return p[1]; }) || 1, R = 44, C = 2 * Math.PI * R, at = 0, g = '';
    parts.forEach(function (p) { var l = p[1] / tot * C; if (l > 0) g += '<circle cx="62" cy="62" r="' + R + '" fill="none" stroke="' + p[2] + '" stroke-width="18" stroke-dasharray="' + Math.max(0, l - (parts.length > 1 ? 1.5 : 0)).toFixed(2) + ' ' + C.toFixed(2) + '" stroke-dashoffset="' + (-at).toFixed(2) + '" transform="rotate(-90 62 62)"/>'; at += l; });
    return box(t, sw, '<span style="display:flex;justify-content:center;padding:14px 0;"><svg width="124" height="124" viewBox="0 0 124 124" aria-hidden="true">' + g + '<text x="62" y="68" text-anchor="middle" font-size="16" font-weight="700" fill="#111">' + esc(center) + '</text></svg></span>' +
      parts.map(function (p) { return '<span style="display:block;padding:10px 0;border-top:1px solid #ECF0F5;"><span style="display:flex;align-items:flex-start;gap:6px;font-size:15px;line-height:22px;color:#111;white-space:normal;"><i style="flex:none;width:10px;height:10px;margin-top:6px;border-radius:5px;background:' + p[2] + ';"></i><span style="flex:1;min-width:0;">' + esc(p[0]) + '</span><span style="white-space:nowrap;">' + (unit === '원' ? won(p[1]) : p[1] + unit) + '<span style="color:#9CA3AF;"> · </span><b>' + pc(p[1], tot) + '%</b></span></span>' + (extra && extra[p[0]] ? '<span style="display:block;padding-left:16px;font-size:13px;line-height:19px;color:' + NOTE + ';">' + extra[p[0]] + '</span>' : '') + '</span>'; }).join(''));
  }
  function rings(t, sw, items) {
    return box(t, sw, '<span style="display:flex;gap:10px;padding:14px 0 12px;">' + items.map(function (x) { var R = 36, C = 2 * Math.PI * R, p = x[2] ? x[1] / x[2] : 0; return '<span style="flex:1 1 0;min-width:0;text-align:center;"><svg width="97" height="97" viewBox="0 0 97 97" aria-hidden="true" style="display:block;margin:0 auto;"><circle cx="48.5" cy="48.5" r="36" fill="none" stroke="#E2E8F0" stroke-width="12"/><circle cx="48.5" cy="48.5" r="36" fill="none" stroke="' + K.main + '" stroke-width="12" stroke-dasharray="' + (p * C).toFixed(1) + ' ' + C.toFixed(1) + '" transform="rotate(-90 48.5 48.5)"/><text x="48.5" y="54" text-anchor="middle" font-size="16" font-weight="700" fill="#111">' + Math.round(p * 100) + '%</text></svg><span style="display:block;margin-top:6px;font-size:14px;line-height:20px;color:#111;white-space:normal;word-break:keep-all;">' + esc(x[0]) + '</span><span style="display:block;font-size:13px;line-height:19px;color:' + NOTE + ';">' + x[2] + '건 중 ' + x[1] + '건</span></span>'; }).join('') + '</span>');
  }
  function row(n, v, s) { return '<li style="list-style:none;margin:0;padding:10px 0;font-size:16px;line-height:24px;"><span style="display:flex;justify-content:space-between;align-items:center;gap:12px;"><span style="min-width:0;color:#111;">' + n + (s ? '<span style="display:block;margin-top:2px;font-size:14px;line-height:20px;color:' + NOTE + ';">' + s + '</span>' : '') + '</span><span style="flex:none;text-align:right;">' + v + '</span></span></li>'; }
  function note(t) { return '<li style="list-style:none;margin:0 0 12px;font-size:14px;line-height:20px;color:' + NOTE + ';word-break:keep-all;">' + t + '</li>'; }
  function g(h) { return '<li style="list-style:none;margin:20px 0 12px;">' + h + '</li>'; }

  /* ───────── 기록 → 매수 · 매도 묶음 ───────── */
  function bars_(x) { return (N.F[x.m + x.t] || {}).bars || []; }
  function at(bs, d) { var lo = -1; for (var i = 0; i < bs.length && bs[i][0] <= d; i++) lo = i; return lo; }   // 그날 이전 마지막 거래일 자리
  function data() {
    var H = N.H(), pos = {}, lots = [], sells = [], buys = [], rate = N.K.fx || 0;
    H.log.forEach(function (l) {
      var k = l.m + l.t, p = pos[k] || (pos[k] = { m: l.m, t: l.t, q: 0, a: 0, lots: [], d0: l.d }), bs = bars_(l), i;
      if (l.k === 'new' || l.k === 'buy') {
        i = at(bs, l.d); var st = l.k === 'buy' ? l.p : i >= 0 ? bs[i][4] : l.ra, q = l.k === 'buy' ? l.q : l.rq;
        if (p.q <= 0) p.d0 = l.d;
        var lot = { m: l.m, t: l.t, d: l.d, k: l.k, q0: q, q: q, p: st, c: l.k === 'buy' ? l.p : l.ra, fx: l.fx, out: [], w: l.w, pa: l.pa, add: l.k === 'buy' && l.rq - l.q > 1e-9 };
        p.lots.push(lot); lots.push(lot); if (l.k === 'buy') buys.push(lot);
      } else if (l.k === 'sell' || l.k === 'del') {
        var had = p.q, f = l.k === 'del' ? 1 : had > 0 ? Math.min(1, l.q / had) : 1, px = l.k === 'sell' ? l.p : (i = at(bs, l.d)) >= 0 ? bs[i][4] : p.a;
        if (l.k === 'sell') {
          var on = Object.keys(pos).map(function (z) { var o = pos[z], bb = bars_(o), j = at(bb, l.d); return o.q > 0 && (j >= 0 || z === k) ? { g: (z === k ? l.p : bb[j][4]) - (z === k ? l.pa : o.a) } : null; }).filter(Boolean);
          sells.push({ m: l.m, t: l.t, d: l.d, q: l.q, p: l.p, pa: l.pa, w: l.w, r: (l.p / l.pa - 1) * 100, held: days(p.d0, l.d), win: on.filter(function (o) { return o.g > 0; }).length, lose: on.filter(function (o) { return o.g <= 0; }).length, fx: l.fx || N.fxAt(l.d) });
        }
        p.lots.forEach(function (z) { if (z.q > 0) { z.out.push([z.q * f, px, l.d]); z.q -= z.q * f; } });
      } else if (l.k === 'set' && p.q > 0) { var r = l.rq / p.q; p.lots.forEach(function (z) { z.q *= r; }); }
      p.q = l.rq; p.a = l.ra;
    });
    return { pos: pos, lots: lots, buys: buys, sells: sells };
  }
  function now(x) { var bs = bars_(x); return bs.length ? bs[bs.length - 1][4] : N.price ? N.price(x) : 0; }
  function ix(m, d) { var B = N.B[m], v = 0; if (!B) return 0; for (var i = 0; i < B.length && B[i][0] <= d; i++) v = B[i][1]; return v || B[0][1]; }
  function lotR(L) {   // [넣은 금액, 내 값, 같은 날 지수에 넣은 값] — 그 나라 돈
    var q = L.q + sum(L.out, function (o) { return o[0]; }), i0 = ix(L.m, L.d), last = '9999', p = now(L); if (!q || !L.p || !p || !i0) return null;
    return [q * L.p, L.q * p + sum(L.out, function (o) { return o[0] * o[1]; }), L.p * (L.q * ix(L.m, last) + sum(L.out, function (o) { return o[0] * ix(L.m, o[2]); })) / i0];
  }
  function say_(t) { (N.words || []).forEach(function (w) { t = t.split(w[0]).join(w[1]); }); return t; }
  function pick(a, m) { return m === 'all' ? a : a.filter(function (x) { return x.m === m; }); }

  /* ───────── 카드 — f(D) → {a 답, t 방향, s 한마디, g [[칸 이름, function (나라) → HTML]]} 또는 null ───────── */
  var CARDS = { '손익': [
    ['지수에 넣었다면 어땠나?', function (D) {
      var r = {}; ['us', 'kr'].forEach(function (m) { var a = pick(D.lots, m).filter(function (l) { var bs = bars_(l); return l.d < N.today() && bs.length && bs[bs.length - 1][0] > l.d; }).map(lotR).filter(Boolean), s = sum(a, function (x) { return x[0]; }); if (s) r[m] = [(sum(a, function (x) { return x[1]; }) / s - 1) * 100, (sum(a, function (x) { return x[2]; }) / s - 1) * 100, a.length]; });
      var ms = N.order().filter(function (m) { return r[m]; }); if (!ms.length) return null;
      var hi = ms.filter(function (m) { return r[m][0] >= r[m][1]; }).length, I = { us: 'S&P 500', kr: '코스피' };
      return { a: ms.length > 1 ? ms.map(function (m) { return NM[m] + ' ' + (r[m][0] >= r[m][1] ? '높음' : '낮음'); }).join(' · ') : Math.abs(r[ms[0]][0] - r[ms[0]][1]).toFixed(1) + '%p ' + (hi ? '높음' : '낮음'), t: hi === ms.length ? 'up' : hi ? '' : 'down',
        s: '보유 종목의 수익률은 ' + ms.map(function (m) { return NM[m] + ' 종목 ' + b(sgn(r[m][0])); }).join(', ') + '예요. 같은 날 같은 금액을 지수에 넣었다면 ' + ms.map(function (m) { return I[m] + ' ' + b(sgn(r[m][1])); }).join(', ') + '였어요.', ms: ms,
        g: [function (m, sw) { return g(bars('적은 뒤 수익률 (단위 : %)', sw, [['보유 종목\n(' + r[m][2] + '건)', [r[m][0]], [K.main]], [I[m] + '에\n넣었다면', [r[m][1]], [K.cmp]]], f1, true)) + note('처음 적은 종목은 적은 날 종가부터, 추가 매수는 매수 가격부터 셉니다. 매도한 종목은 매도일까지입니다.'); }] };
    }],
    ['수익은 몇 종목에서 나왔나?', function (D) {
      var G = gains(D); if (!G.length) return null; var plus = G.filter(function (x) { return x[1] > 0; }).length, tot = sum(G, function (x) { return x[1]; }), top = G[G.length - 1];
      return { a: '수익 종목 ' + plus + '개', t: '', s: top[1] > 0 && G.length > 1 ? '수익금이 가장 큰 종목은 ' + b(esc(N.name(top[0]))) + '(' + swon(top[1]) + ')이에요. 그 종목을 빼면 손익은 ' + b(swon(tot - top[1])) + '이에요.' : G.length + '종목의 손익을 모두 더하면 ' + b(swon(tot)) + '이에요.', ms: both(G.map(function (x) { return x[0]; })),
        g: [function (m, sw) { var a = G.filter(function (x) { return m === 'all' || x[0].m === m; }); return g(bars('종목마다 손익 금액 (단위 : 만원)', sw, a.map(function (x) { return [lab(N.name(x[0])), [Math.round(x[1] / 1e4)]]; }), function (v) { return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toLocaleString('en-US'); }, true)); }] };
    }],
    ['수익 난 거래와 손실 난 거래,¶횟수와 크기는?', function (D) {
      var S = D.sells; if (!S.length) return null; var w = S.filter(function (x) { return x.r > 0; }), l = S.filter(function (x) { return x.r <= 0; });
      return { a: pc(w.length, S.length) + '%가 수익', t: '', ms: both(S), s: '매도 ' + S.length + '건 중 ' + b(w.length + '건') + '이 수익이었어요.' + (w.length ? ' 수익을 낸 거래는 평균 ' + b(sgn(avg(w.map(R)))) : '') + (w.length && l.length ? ',' : '') + (l.length ? ' 손실을 본 거래는 평균 ' + b(sgn(avg(l.map(R)))) : '') + '였어요.',
        g: [function (m, sw) { var a = pick(w, m), c = pick(l, m), n = a.length + c.length; return g(rings('매도한 종목 가운데 수익을 낸 비율', sw, [['수익을 내고 매도', a.length, n], ['손실을 보고 매도', c.length, n]])); },
          function (m, sw) { var a = pick(w, m), c = pick(l, m); return g(bars('매도한 종목의 평균 수익률 (단위 : %)', sw, [].concat(a.length ? [['수익 내고 매도\n' + a.length + '건', [avg(a.map(R))]]] : [], c.length ? [['손실 보고 매도\n' + c.length + '건', [avg(c.map(R))]]] : []), f1, true)); }] };
    }],
    ['미국과 한국, 어느 쪽에서¶더 벌었나?', function (D) {
      var G = gains(D), u = G.filter(function (x) { return x[0].m === 'us'; }), k = G.filter(function (x) { return x[0].m === 'kr'; }); if (!u.length || !k.length) return null; var a = sum(u, V1), c = sum(k, V1);
      return { a: a > c ? '미국 종목' : c > a ? '한국 종목' : '비슷함', t: '', s: '손익은 미국 종목 ' + b(swon(a)) + ', 한국 종목 ' + b(swon(c)) + '이에요.', g: [function () { return g(bars('손익 금액 (단위 : 만원)', '', [['미국 종목\n(' + u.length + '종목)', [Math.round(a / 1e4)]], ['한국 종목\n(' + k.length + '종목)', [Math.round(c / 1e4)]]], function (v) { return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toLocaleString('en-US'); }, true)); }] };
    }],
    ['미국 종목 수익 중¶환율의 수익은 얼마인가?', function (D) {
      var a = pick(D.lots, 'us').filter(function (l) { return l.fx > 0 && l.d < N.today() && now(l); }), inn = 0, usd = 0, kw = 0, base = 0, fx = N.fxAt('9999'); if (!a.length || !fx) return null;
      a.forEach(function (l) { var q = l.q + sum(l.out, function (o) { return o[0]; }), v = l.q * now(l), z = v * fx; l.out.forEach(function (o) { v += o[0] * o[1]; z += o[0] * o[1] * N.fxAt(o[2]); }); inn += q * l.p; usd += v; base += q * l.p * l.fx; kw += z; });
      var ur = (usd / inn - 1) * 100, kr = (kw / base - 1) * 100, fr = kr - ur;
      return { a: '환율 수익 ' + f1(fr) + 'p', t: fr > 0.05 ? 'up' : fr < -0.05 ? 'down' : '', s: '미국 종목 수익률 ' + b(sgn(kr)) + ' 가운데 주가 수익은 ' + b(sgn(ur)) + ', 환율 수익은 ' + b(sgn(fr) + 'p') + '예요.', g: [function () { return g(bars('적은 뒤 미국 종목 수익률 (단위 : %)', '', [['주가 수익\n(달러)', [ur]], ['환율 수익', [fr]], ['원화로 본\n수익률', [kr], [K.main]]], f1, true)) + row('적은 날 환율 평균', N.wonH(base / inn, 16), '오늘 ' + Math.round(fx).toLocaleString('en-US') + '원'); }] };
    }]],
  '매수': [
    ['주로 어떤 이유로 매수했나?', function (D) {
      var W = K.why.buy, a = D.buys.filter(function (x) { return W.indexOf(x.w) >= 0; }); if (!a.length) return null; var c = W.map(function (w) { return a.filter(function (x) { return x.w === w; }); }), i = 0; c.forEach(function (x, j) { if (x.length > c[i].length) i = j; });
      return { a: W[i], t: '', ms: both(a), s: '가장 자주 고른 이유는 ' + b(W[i]) + '(' + c[i].length + '건)이에요.', g: [function (m, sw) { return g(bars('이유 유형 (단위 : 건)', sw, W.map(function (w, j) { return [w.replace(' ', '\n'), [pick(c[j], m).length], [K.main]]; }), function (v) { return v + '건'; })); },
        function (m, sw) { return g(bars('이유 유형별 수익 난 비율 (단위 : %)', sw, W.map(function (w, j) { var z = pick(c[j], m); return [w.replace(' ', '\n'), [pc(z.filter(function (l) { var r = lotR(l); return r && r[1] > r[0]; }).length, z.length)], [K.main]]; }).filter(function (x, j) { return pick(c[j], m).length; }), function (v) { return v + '%'; })); }] };
    }],
    ['상승한 뒤에 매수하나,¶하락한 뒤에 매수하나?', function (D) {
      var a = D.buys.map(function (l) { var bs = bars_(l), i = at(bs, l.d); return i >= 20 ? { m: l.m, v: (l.p / bs[i - 20][4] - 1) * 100 } : null; }).filter(Boolean); if (!a.length) return null; var u = a.filter(function (x) { return x.v > 0; }).length, d = a.length - u;
      return { a: u > d ? '상승한 뒤' : d > u ? '하락한 뒤' : '비슷함', t: '', ms: both(a), s: '매수 ' + a.length + '건 중 ' + b(u + '건') + '은 20거래일 동안 상승한 종목, ' + b(d + '건') + '은 하락한 종목이었어요.', g: [function (m, sw) { var z = pick(a, m), p = z.filter(function (x) { return x.v > 0; }).length; return g(pie('매수 전 20거래일 동안의 주가 방향', sw, [['상승한 뒤에 매수한 종목', p, K.main], ['하락한 뒤에 매수한 종목', z.length - p, TEAL]], z.length + '건', '건')) + row('매수 전 20거래일 등락', sgn(avg(z.map(function (x) { return x.v; }))), '매수 ' + z.length + '건 평균'); }] };
    }],
    ['하락한 종목을 추가 매수하나,¶상승한 종목을 추가 매수하나?', function (D) {
      var a = D.buys.filter(function (x) { return x.add; }); if (!a.length) return null; var lo = a.filter(function (x) { return x.p < x.pa; }).length, hi = a.length - lo;
      return { a: lo > hi ? '하락한 종목' : hi > lo ? '상승한 종목' : '비슷함', t: '', ms: both(a), s: '추가 매수 ' + a.length + '건 중 ' + b(lo + '건') + '은 평균 매수가보다 낮은 가격에, ' + b(hi + '건') + '은 높은 가격에 추가 매수했어요.', g: [function (m, sw) { var z = pick(a, m), p = z.filter(function (x) { return x.p < x.pa; }).length; return g(pie('추가 매수 가격이 내 평균 매수가보다 낮았나, 높았나', sw, [['하락한 종목을 추가 매수', p, TEAL], ['상승한 종목을 추가 매수', z.length - p, K.main]], z.length + '건', '건', { '하락한 종목을 추가 매수': '평균 매수가보다 낮은 가격', '상승한 종목을 추가 매수': '평균 매수가보다 높은 가격' })); }] };
    }]],
  '매도': [
    ['수익 난 종목과 손실 난 종목,¶어느 쪽을 먼저 매도했나?', function (D) {
      var S = D.sells; if (!S.length) return null; var f = function (a) { var w = a.filter(function (x) { return x.r > 0; }), l = a.filter(function (x) { return x.r <= 0; }); return [w.length, sum(a, function (x) { return x.win; }), l.length, sum(a, function (x) { return x.lose; }), Math.round(avg(w.map(HD))), Math.round(avg(l.map(HD)))]; }, z = f(S), p = pc(z[0], z[1]), q = pc(z[2], z[3]);
      return { a: p > q ? '수익 난 종목' : q > p ? '손실 난 종목' : '비슷함', t: '', ms: both(S), s: '수익 중이던 종목은 ' + b(p + '%') + ', 손실 중이던 종목은 ' + b(q + '%') + ' 매도했어요.', g: [function (m, sw) { var y = f(pick(S, m)); return g(rings('매도일에 가지고 있던 종목 가운데 매도한 비율', sw, [['수익 중이던 종목', y[0], y[1]], ['손실 중이던 종목', y[2], y[3]]])); },
        function (m, sw) { var y = f(pick(S, m)); return g(bars('매도한 종목의 평균 보유 기간 (단위 : 일)', sw, [].concat(y[0] ? [['수익을 내고\n매도한 종목', [y[4]], [K.barUp]]] : [], y[2] ? [['손실을 보고\n매도한 종목', [y[5]], [K.barDn]]] : []), function (v) { return v + '일'; })) + note('보유 기간은 이 페이지에 적은 날부터 셉니다.'); }] };
    }],
    ['매도한 종목은¶뒤에 어떻게 됐나?', function (D) {
      var P = function (a) { return a.map(function (x) { var bs = bars_(x), i = at(bs, x.d); return i >= 0 && i + 20 < bs.length ? { m: x.m, v: bs.slice(i, i + AF + 1).map(function (z) { return (z[4] / x.p - 1) * 100; }) } : null; }).filter(Boolean); }, s = P(D.sells), y = P(D.buys); if (!s.length) return null;
      var mean = function (a) { var n = Math.min.apply(0, a.map(function (x) { return x.v.length; })), o = []; for (var k = 0; k < n; k++) o.push(N.r1(avg(a.map(function (x) { return x.v[k]; })))); return o; }, e = mean(s), z = y.length ? mean(y) : null, n = z ? Math.min(e.length, z.length) : e.length, a = e[n - 1], c = z ? z[n - 1] : 0;
      return { a: z ? a > c ? '매도한 종목이 더 상승' : '매수한 종목이 더 상승' : '평균 ' + f1(a), t: z ? a > c ? 'down' : 'up' : '', ms: both(s), s: '매도한 종목은 ' + b((n - 1) + '거래일 뒤') + ' 평균 ' + b(sgn(a)) + (z ? ', 매수한 종목은 평균 ' + b(sgn(c)) : '') + '였어요.', g: [function (m, sw) { var q = pick(s, m), w = pick(y, m), l1 = mean(q), l2 = w.length ? mean(w) : null, nn = l2 ? Math.min(l1.length, l2.length) : l1.length, ix_ = []; for (var i = 0; i < nn; i += 5) ix_.push(i); if (ix_[ix_.length - 1] !== nn - 1) ix_.push(nn - 1); var tk = function (l) { return ix_.map(function (i) { return l[i]; }); };
        return g(T('매도 후 · 매수 후 수익률 (단위 : %)') + (sw ? '<div style="display:flex;justify-content:flex-end;gap:6px;margin:0 0 8px;">' + sw + '</div>' : '') + N.line(ix_.map(function (i) { return i % 20 === 0 ? i ? i / 20 + '개월' : '0' : ''; }), [['매도한 종목', tk(l1), K.main]].concat(l2 ? [['매수한 종목', tk(l2), C2, 1]] : []), f1, {})) + note('매도 가격 · 매수 가격 = 0%, 20거래일 = 1개월입니다.'); }] };
    }],
    ['매도한 종목을 재매수하나?¶더 비싸게 재매수하나?', function (D) {
      var a = []; D.sells.forEach(function (s) { var x = D.lots.filter(function (l) { return l.m === s.m && l.t === s.t && l.d > s.d; })[0]; if (x) a.push({ m: s.m, v: (x.c / s.p - 1) * 100, n: days(s.d, x.d) }); }); if (!a.length) return null; var d = a.filter(function (x) { return x.v > 0; }).length;
      return { a: a.length + '번 재매수', t: '', ms: both(a), s: '매도한 종목 가운데 ' + b(a.length + '건') + '을 재매수했어요. 그중 ' + b(d + '건') + '은 매도가보다 비싸게 재매수했어요.', g: [function (m, sw) { var z = pick(a, m), n = function (lo, hi) { return z.filter(function (x) { return x.v >= lo && x.v < hi; }).length; }; return g(bars('재매수 가격, 매도가 대비 (단위 : 건)', sw, [['10% 넘게\n싸게', [n(-1e9, -10)], [K.barDn]], ['0 ~ 10%\n싸게', [n(-10, 0)], [K.barDn]], ['0 ~ 10%\n비싸게', [n(0, 10)], [K.barUp]], ['10% 넘게\n비싸게', [n(10, 1e9)], [K.barUp]]], function (v) { return v + '건'; })) + row('재매수까지', '평균 ' + Math.round(avg(z.map(function (x) { return x.n; }))) + '일', ''); }] };
    }],
    ['손실 난 종목을¶얼마나 오래 들고 있나?', function (D) {
      var a = N.H().h.map(function (x) { var bs = bars_(x), i = bs.length - 1, p = D.pos[x.m + x.t]; if (i < 1 || !p || bs[i][0] <= p.d0) return null; var un = bs[i][4] < x.a, k = i; if (un) while (k > 0 && bs[k - 1][0] >= p.d0 && bs[k - 1][4] < x.a) k--;   // 적은 날부터만 센다 · 적은 뒤 새 종가가 없으면 뺀다
        return { m: x.m, un: un, n: un ? days(bs[k][0], bs[i][0]) : 0, held: days(p.d0, N.today()), r: (bs[i][4] / x.a - 1) * 100, max: un && k === 0 }; }).filter(Boolean); if (!a.length) return null;
      var u = a.filter(function (x) { return x.un; }), n = Math.round(avg(u.map(function (x) { return x.n; })));
      return { a: u.length ? '평균 ' + n + '일째 손실' : '손실 종목 없음', t: u.length ? 'down' : '', ms: u.length ? both(u) : ['all'], s: u.length ? '지금 가진 ' + a.length + '종목 중 ' + b(u.length + '개') + '가 손실 중이에요. 손실 중인 종목은 평균 ' + b(n + '일') + '째 종가가 평균 매수가 아래에 있어요.' : '지금 가진 ' + a.length + '종목은 모두 평균 매수가 위에 있어요.',
        g: u.length ? [function (m, sw) { var z = pick(u, m), all = pick(a, m); return g(bars('종가가 평균 매수가 아래인 날 수 (단위 : 일)', sw, [['가장 짧은\n종목', [Math.min.apply(0, z.map(function (x) { return x.n; }))], [K.cmp]], ['평균', [Math.round(avg(z.map(function (x) { return x.n; })))], [K.barDn]], ['가장 긴\n종목', [Math.max.apply(0, z.map(function (x) { return x.n; }))], [K.cmp]]], function (v) { return v + '일'; })) + row('지금 손실 중인 종목', z.length + '개', '평균 수익률 ' + sgn(avg(z.map(R)))) + row('지금 수익 중인 종목', (all.length - z.length) + '개', '') + note('종가가 지금 평균 매수가 아래로 내려간 뒤 이어진 날입니다. 이 페이지에 적기 전의 날도 들어갑니다.'); }] : [] };
    }]],
  '거래 방식': [
    ['얼마나 자주 매수 · 매도했나?', function (D) {
      var a = D.buys.concat(D.sells); if (!a.length) return null; var ms = [], d = a.reduce(function (x, y) { return y.d < x ? y.d : x; }, '9999').slice(0, 7), e = N.today().slice(0, 7); while (d <= e && ms.length < 120) { ms.push(d); d = +d.slice(5) === 12 ? (+d.slice(0, 4) + 1) + '-01' : d.slice(0, 5) + ('0' + (+d.slice(5) + 1)).slice(-2); } ms = ms.slice(-12); var c = function (z, m) { return z.filter(function (x) { return x.d.slice(0, 7) === m; }).length; };
      var am = sum(a, function (x) { return N.krw(x.m, (x.q0 || x.q) * x.p, x.fx || N.fxAt(x.d)); });
      return { a: '한 달 ' + Math.round(avg(ms.map(function (m) { return c(a, m); }))) + '번', t: '', ms: both(a), s: '지금까지 매수 ' + b(D.buys.length + '번') + ', 매도 ' + b(D.sells.length + '번') + ' 했어요.', g: [function (m, sw) { var z = pick(a, m); return g(bars('달마다 거래 횟수 (단위 : 번)', sw, ms.map(function (x) { return [+x.slice(5) + '월', [c(z, x)], [K.main]]; }), function (v) { return v; })); }, function () { return row('매수 · 매도 금액', won(am), '적은 매수 · 매도를 모두 더한 금액'); }] };
    }],
    ['한 종목 · 한 업종에¶얼마나 몰려 있나?', function () {
      var a = N.H().h.map(function (x) { var p = now(x); return p ? { m: x.m, x: x, v: N.krw(x.m, x.q * p), s: N.sector(x) } : null; }).filter(function (x) { return x && x.v > 0; }); if (a.length < 2) return null;
      var by = function (z) { var o = {}; z.forEach(function (x) { o[x.s] = (o[x.s] || 0) + x.v; }); return Object.keys(o).map(function (k) { return [k, o[k]]; }).sort(function (p, q) { return q[1] - p[1]; }); }, t = sum(a, function (x) { return x.v; }), s = by(a), one = a.slice().sort(function (p, q) { return q.v - p.v; });
      return { a: s[0][0] + ' ' + pc(s[0][1], t) + '%', t: '', ms: both(a), s: '지금 가진 ' + a.length + '종목 가운데 ' + b(esc(s[0][0])) + ' 업종이 ' + b(pc(s[0][1], t) + '%') + ', 가장 큰 한 종목(' + esc(N.name(one[0].x)) + ')이 ' + b(pc(one[0].v, t) + '%') + '예요.', g: [function (m, sw) { var z = by(pick(a, m)), k = z.slice(0, 5); if (z.length > 5) k.push(['그 밖', sum(z.slice(5), function (x) { return x[1]; })]); return g(pie('지금 가진 종목의 업종 비중 (평가 금액)', sw, k.map(function (x, i) { return [x[0], x[1], K.series[i]]; }), pick(a, m).length + '종목', '원')); },
        function (m, sw) { var z = pick(one, m), tt = sum(z, function (x) { return x.v; }), mx = z[0].v; return g(T('종목마다 비중 (평가 금액)') + (sw ? '<div style="display:flex;justify-content:flex-end;gap:6px;margin:0 0 8px;">' + sw + '</div>' : '') + z.map(function (x) { return '<span style="display:block;padding:10px 0;border-top:1px solid rgba(148,163,184,.25);"><span style="display:flex;align-items:center;gap:8px;font-size:15px;line-height:22px;color:#111;"><span style="flex:0 0 40%;min-width:0;display:flex;align-items:center;">' + N.logo(x.x, 20, 6) + '<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(N.name(x.x)) + '</span></span><span style="flex:1;height:9px;border-radius:3px;overflow:hidden;background:#fff;"><i style="display:block;height:9px;width:' + (x.v / mx * 100).toFixed(1) + '%;background:' + K.main + ';border-radius:3px;"></i></span><b style="flex:none;min-width:38px;text-align:right;">' + pc(x.v, tt) + '%</b></span></span>'; }).join('')); }] };
    }],
    ['지수가 크게 하락한 날,¶내 종목은 얼마나 하락했나?', function () {
      var r = {}; ['us', 'kr'].forEach(function (m) { var f = N.dayMove(m); if (!f || f.length < 20) return; r[m] = f.slice().sort(function (p, q) { return p[2] - q[2]; }).slice(0, 5).sort(function (p, q) { return p[0] < q[0] ? -1 : 1; }); }); var ms = N.order().filter(function (m) { return r[m]; }); if (!ms.length) return null; var w = function (m) { return r[m].filter(function (x) { return x[1] < x[2]; }).length; }, n = sum(ms, w), I = { us: 'S&P 500', kr: '코스피' };
      return { a: ms.length > 1 ? ms.map(function (m) { return NM[m] + ' ' + w(m) + '일'; }).join(' · ') : '5일 중 ' + n + '일 더 하락', t: n > ms.length * 2.5 ? 'down' : 'up', ms: ms, s: '적은 뒤 지수가 가장 많이 하락한 5일 가운데 내 종목이 지수보다 더 하락한 날은 ' + ms.map(function (m) { return NM[m] + ' 종목 ' + b(w(m) + '일'); }).join(', ') + '이에요.', g: [function (m, sw) { return g(bars('지수가 가장 많이 하락한 5일 (단위 : %)', sw, r[m].map(function (x) { return [+x[0].slice(5, 7) + '.' + x[0].slice(8), [x[1], x[2]], [K.main, K.cmp]]; }), f1, true, [['내 종목', K.main], [I[m], K.cmp]])); }] };
    }]] };
  function R(x) { return x.r; } function HD(x) { return x.held; } function V1(x) { return x[1]; }
  function both(a) { var o = N.order().filter(function (m) { return a.some(function (x) { return x.m === m; }); }); return o.length > 1 ? ['all'].concat(o) : o; }
  function gains(D) {   // 종목마다 수익금(판 것 + 가진 것, 원) 작은 것부터
    var o = {}; D.sells.forEach(function (s) { var k = s.m + s.t; o[k] = o[k] || [s, 0]; o[k][1] += N.krw(s.m, (s.p - s.pa) * s.q, s.fx); });
    N.H().h.forEach(function (x) { var p = now(x), k = x.m + x.t; if (!p) return; o[k] = o[k] || [x, 0]; o[k][1] += N.krw(x.m, (p - x.a) * x.q); });
    return Object.keys(o).map(function (k) { return o[k]; }).sort(function (a, c) { return a[1] - c[1]; });
  }
  function btns(key, ms, on) { return ms.length < 2 ? '' : ms.map(function (m) { return '<button type="button" data-rk="' + esc(key) + '" data-m="' + m + '" aria-pressed="' + (m === on) + '" style="' + K.mkBtn + (m === on ? K.mkOn : K.mkOff) + '">' + NM[m] + '</button>'; }).join(''); }
  function say(t, tone) { return '<li style="list-style:none;margin:6px 0 12px;">' + K.say.replace('%I%', K.sayImg.replace('%D%', tone === 'down' ? 'down' : 'up').replace('%K%', tone === 'down' && TAB === '거래 방식' ? 'look' : SAY[TAB])).replace('%T%', function () { return t; }) + '</li>'; }
  function draw() {
    if (!ROOT) return; var H = N.H(); if (!H.h.length && !H.log.length) { ROOT.innerHTML = K.noReport; return; }
    var D = data(), n = 0, MIN = 3, cnt = { '매수': D.buys.length, '매도': D.sells.length }, low = cnt[TAB] != null && cnt[TAB] < MIN, body = low ? '' : CARDS[TAB].map(function (c) {   // 매수 · 매도 탭 = 그 거래를 3번 이상 적은 뒤에만 카드(한두 번으로는 분석이 안 됨)
      var o = null; try { o = c[1](D); } catch (e) { console.error('[MY 분석]', c[0], e); } if (!o) return ''; n++;
      var id = TAB + c[0], op = OPEN[id] === undefined ? n === 1 : OPEN[id], ms = o.ms || ['all'];
      var li = say(o.s, o.t) + o.g.map(function (f, i) { var key = c[0] + '|' + i, on = ms.indexOf(MK[key]) >= 0 ? MK[key] : ms[0]; try { return f(on, btns(key, ms, on)); } catch (e) { console.error('[MY 분석 그림]', c[0], e); return ''; } }).join('');   // 그림 하나가 틀려도 탭 전체가 멈추지 않게
      return K.q[o.t || 'flat'].replace('%T%', say_(c[0]).replace(/,?¶/g, '\n').split('\n').map(function (l) { return l.split(' ').map(function (w) { return '<span style="white-space:nowrap;">' + w + '</span>'; }).join(' '); }).join('<br>')).replace('%A%', esc(o.a)).replace('%G%', K.qi[c[0]]).replace('<details', '<details data-rq="' + esc(id) + '"').replace('%L%', function () { return li; }).replace(/<details([^>]*?) open/, '<details$1').replace('<details', op ? '<details open' : '<details');
    }).join('');
    ROOT.innerHTML = say_('<div class="seg-row sl-joined" role="tablist" aria-label="투자 분석" style="margin:16px 0 12px;">' + TABS.map(function (t) { return '<button class="seg" type="button" role="tab" data-rt="' + t + '" aria-selected="' + (t === TAB) + '">' + t + '</button>'; }).join('') + '</div>' +   // 목업(mock_invest_report)과 같은 이어 붙은 탭
      (body || K.blank.rep.replace('%T%', '아직 ' + TAB + ' 분석이 없습니다').replace('%S%', low ? (TAB === '매수' ? '추가 매수를 3번 이상 적으면 나옵니다' : '매도를 3번 이상 적으면 나옵니다') + ' (지금 ' + cnt[TAB] + '번)' : { '손익': '적은 다음 거래일부터 나옵니다', '매수': '추가 매수를 적으면 나옵니다', '매도': '매도를 적으면 나옵니다', '거래 방식': '추가 매수 · 매도를 적으면 나옵니다' }[TAB])));
    N.toEnd(ROOT);
  }
  document.addEventListener('click', function (e) {
    var t; if (!e.target.closest || !ROOT) return;
    if ((t = e.target.closest('[data-rt]'))) { TAB = t.getAttribute('data-rt'); OPEN = {}; draw(); return; }
    if ((t = e.target.closest('[data-rk]'))) { e.preventDefault(); MK[t.getAttribute('data-rk')] = t.getAttribute('data-m'); draw(); }
  });
  document.addEventListener('toggle', function (e) { var d = e.target; if (d.getAttribute && d.getAttribute('data-rq') && d.isConnected) OPEN[d.getAttribute('data-rq')] = d.open; }, true);
  window.nfMyReport = function (el, n) { N = n || window.NFMy; K = N && N.K; if (!el || !N) return; ROOT = el; TEAL = K.series[1]; draw(); };
  window.nfMyReport.parts = function (k, root) { K = k; ROOT = root; return { T: T, bars: bars, pie: pie, row: row, g: g }; };   // 그리는 부품만 — 모의투자 순위 분석(invest_rank_why.js)이 같은 막대 · 원형 · 줄을 쓴다
})();
