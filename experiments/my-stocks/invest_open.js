/* 모의투자 순위 /p/invest.html — Newfact 가상 투자자 30명. 게시 = publish_invest_page.py(인물 · 투자법 · 디자인 값을 window.NF_INV_K 로 넣어 줌).
   한 페이지가 주소 끝으로 두 화면: (없음) 순위 · ?n=char-01 그 사람의 자산 · 거래 · 투자법.
   자료 = 공개 브랜치 quick-bots 의 bots.json · bots/<id>.json 만(mock-invest/bots_public.py). 서버 · 로그인 · 저장 없음. */
(function () {
  'use strict';
  var D = document, R = D.getElementById('nf-inv'), K = window.NF_INV_K; if (!R || !K) return;
  var CDN = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@', LABEL = { '1m': '1개월', '3m': '3개월', ytd: '올해', all: '처음부터' }, BENCH = [['KOSPI', '코스피'], ['US', 'S&P 500']];
  var id = (/[?&]n=([\w-]+)/.exec(location.search) || [])[1]; if (!Object.prototype.hasOwnProperty.call(K.who, id || '')) id = '';

  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function n0(v) { return Math.round(Math.abs(v)).toLocaleString('en-US'); }
  function wonH(v, px, s) { return n0(v) + '<span style="font-weight:400;font-size:' + (px - (s || 2)) + 'px;"> 원</span>'; }
  function money(m, v) { return m === 'us' ? '$' + (+v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : n0(v) + '원'; }
  function ud(v, html, px, notri) {
    var t = notri ? '' : v > 0 ? '▲' : v < 0 ? '▼' : '';
    return '<span style="color:' + (v > 0 ? K.up : v < 0 ? K.down : K.muted) + ';white-space:nowrap;">' + (t ? '<span data-tri="1" style="font-size:' + K.tri[px] + 'px;vertical-align:1px;margin-right:2px;">' + t + '</span>' : '') + html + '</span>';
  }
  function pct(v, px) { return ud(Math.round(v * 1000), Math.abs(v * 100).toFixed(1) + '%', px || 16); }
  function md(d) { return +d.slice(5, 7) + '.' + d.slice(8, 10); }
  function face(p, z) { return '<img src="' + K.face + p.a + '.webp" alt="" width="' + z + '" height="' + z + '" style="flex:none;display:block;width:' + z + 'px;height:' + z + 'px;border-radius:50%;">'; }
  function title(t) { return '<div style="margin:24px 0 8px;padding:0 6px;">' + K.h + t + '</span></div>'; }
  function box(h) { return '<div data-cards="1" style="margin:0 0 8px;"><span style="' + K.multi + '">' + h + '</span></div>'; }
  function logo(x) {
    var st = 'flex:none;width:35px;height:35px;border-radius:50%;margin-right:11px;';
    return x.lg ? '<img src="' + K.logo + esc(x.lg) + '?v=' + K.logoVer + '" alt="" width="35" height="35" loading="lazy" style="' + st + 'background:#fff;object-fit:cover;outline:1px solid #E2E8F0;outline-offset:-1px;">'
      : '<span aria-hidden="true" style="' + st + 'background:#F1F5F9;color:#475569;font-size:14px;line-height:35px;font-weight:700;text-align:center;">' + esc((x.n || x.t).slice(0, x.m === 'us' ? 2 : 1)) + '</span>';
  }

  /* 순위 — 체결이 1건이라도 있는 사람만 등수, 지수 줄은 수익률 자리에, 첫 거래 전인 사람은 끝에 */
  function group(k) { return k <= K.first ? 0 : Math.floor((k - K.first - 1) / K.step) + 1; }
  function rankList(top, key) {
    var on = top.rows.filter(function (r) { return r.n; }), rank = 0, out = [];
    var line = on.map(function (r) { return [r[key].ret, r]; });
    BENCH.forEach(function (b) { var v = top.bench[key][b[0]]; if (v != null) line.push([v, null, b[1]]); });
    line.sort(function (a, b) { return b[0] - a[0]; });
    function attr(g, bg) { return ' data-rk-g="' + g + '"' + (g ? ' hidden' : '') + ' style="' + K.row + (out.length ? K.sep : '') + (bg || '') + '"'; }
    function person(r, num, right, sub) {
      var p = K.who[r.id];
      out.push('<span' + attr(group(rank)) + '><a href="' + K.here + '?n=' + r.id + '" style="display:flex;align-items:flex-start;gap:10px;min-width:0;text-decoration:none;color:inherit;">' + num + face(p, 32) +
        '<span style="min-width:0;"><span style="display:flex;align-items:center;gap:4px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + esc(p.n) + K.crown + '</span>' +
        '<span style="display:block;font-size:15px;line-height:22px;color:#333;white-space:normal;">' + esc(p.m) + '</span>' + sub + '</span></a><span style="flex:none;font-size:16px;line-height:24px;font-weight:700;">' + right + '</span></span>');
    }
    line.forEach(function (x) {
      var r = x[1], s;
      if (!r) {
        out.push('<span data-rk-mk' + attr(group(Math.max(rank, 1)), 'background:#F8FAFC;') + '><span style="padding-left:80px;font-size:15px;line-height:22px;font-weight:700;color:' + K.note + ';">시장 · ' + esc(x[2]) + '</span><span style="font-size:15px;line-height:22px;">' + pct(x[0], 15) + '</span></span>');
        return;
      }
      rank++; s = r[key];
      person(r, '<span style="flex:none;width:28px;' + (rank === 1 ? 'font-size:24px;color:' + K.up + ';' : 'font-size:17px;color:#111;') + 'line-height:24px;font-weight:800;text-align:center;padding-top:4px;">' + rank + '</span>', pct(s.ret),
        '<span style="display:block;' + K.small + 'white-space:normal;">최대 손실 ' + Math.abs(s.worst * 100).toFixed(1) + '% · <span style="' + (s.top_w >= 0.8 ? 'color:' + K.up + ';font-weight:700;' : '') + '">한 종목 ' + (s.top_w * 100).toFixed(0) + '%</span>' + (s.lev ? ' · 빌린 금액 ' + (s.lev * 100).toFixed(0) + '%' : '') + '</span>');
    });
    top.rows.forEach(function (r) { if (!r.n) { rank++; person(r, '<span style="flex:none;width:28px;"></span>', '<span style="font-size:15px;font-weight:400;color:' + K.note + ';">첫 거래 전</span>', ''); } });
    return '<div data-cards="1" style="margin:0 0 8px;"><span data-rk-list style="' + K.multi + '"><span data-grid="2" style="display:block;">' + out.join('') + '</span>' + K.more + '</span></div>';
  }
  function rankView(top) {
    var by = {}, ks = [], start = top.rows.reduce(function (a, r) { return !a || r.start < a ? r.start : a; }, '');
    ['1m', '3m', 'ytd', 'all'].forEach(function (k) { by[top.rows.map(function (r) { return r[k].from; }).join()] = k; });   // 시작일이 같아 값이 같은 기간은 하나로(긴 쪽 이름)
    ['1m', '3m', 'ytd', 'all'].forEach(function (k) { for (var x in by) if (by[x] === k) ks.push(k); });
    var same = top.last.slice(0, 4) === start.slice(0, 4), span = same ? start.slice(0, 4) + '.' + md(start) + ' ~ ' + md(top.last) : start.slice(2, 4) + '.' + md(start) + ' ~ ' + top.last.slice(2, 4) + '.' + md(top.last);   // 해가 다르면 두 자리 해로 — 한 줄에 들어가게
    R.innerHTML = '<div style="display:flex;align-items:center;justify-content:space-between;margin:20px 0 8px;padding:0 6px;">' + K.h + 'Newfact 가상 투자자 순위</span><span style="' + K.small + '">' + span + '</span></div>' +
      (ks.length < 2 ? '' : '<div class="wg-sw" style="margin-bottom:8px;"><div class="mkt-tabs seg-row" role="tablist">' + ks.map(function (k, i) { return '<button class="seg" type="button" role="tab" data-inv-k="' + k + '" aria-selected="' + !i + '">' + LABEL[k] + '</button>'; }).join('') + '</div></div>') +
      '<div data-inv-list>' + rankList(top, ks[0]) + '</div>' + K.rankTip;
    R.addEventListener('click', function (e) {
      var b = e.target.closest('[data-inv-k]'); if (!b) return;
      [].forEach.call(R.querySelectorAll('[data-inv-k]'), function (x) { x.setAttribute('aria-selected', String(x === b)); });
      R.querySelector('[data-inv-list]').innerHTML = rankList(top, b.getAttribute('data-inv-k'));
    });
  }

  /* 수익률 선 그래프 — design_kit.trend_card(ends_only) 와 같은 그림. 주인공 선만 굵게, 끝 값은 점 오른쪽에 겹치지 않게 */
  function ticks(lo, hi) {
    if (hi <= lo) { lo--; hi++; }
    var raw = (hi - lo) / 4, mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10 + 1e-9)), step = [1, 2, 2.5, 5, 10].map(function (m) { return m * mag; }).filter(function (m) { return raw <= m * (1 + 1e-9); })[0], t = Math.floor(lo / step) * step, out = [];
    while (t <= hi + step * 0.999) { out.push(+t.toFixed(6)); t += step; }
    return out;
  }
  function sign(v) { return (v < 0 ? '−' : '+') + Math.abs(v).toFixed(1) + '%'; }
  function chart(days, series) {
    var H = 150, n = days.length, all = [], ends = [], used = [], paths = '', dots = '', labs = '', grid = '', axis = '', xl = '', chips = '';
    series.forEach(function (s) { all = all.concat(s.v); });
    var tk = ticks(Math.min.apply(0, all), Math.max.apply(0, all)), t0 = tk[0], t1 = tk[tk.length - 1], aw = Math.max.apply(0, tk.map(function (t) { return String(t).length * 7; })) + 10, ew = 58;
    function y(v) { return 14 + (t1 - v) / (t1 - t0) * (H - 20); }
    function P(i) { return (i / (n - 1) * 100).toFixed(2); }
    tk.forEach(function (t) {
      grid += '<span aria-hidden="true" style="position:absolute;left:0;right:' + (aw - 4) + 'px;top:' + (y(t) - 0.5).toFixed(1) + 'px;height:1px;background:' + K.grid + ';"></span>';
      axis += '<span style="position:absolute;right:0;top:' + (y(t) - 9).toFixed(0) + 'px;white-space:nowrap;font-size:12px;line-height:18px;color:' + K.note + ';">' + String(t).replace('-', K.minus) + '</span>';
    });
    series.slice().reverse().forEach(function (s) {
      paths += '<path d="' + s.v.map(function (v, i) { return (i ? 'L' : 'M') + (i / (n - 1) * 1000).toFixed(1) + ',' + y(v).toFixed(1); }).join('') + '" fill="none" stroke="' + s.c + '" stroke-width="' + (s.main ? 2 : 1) + '" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/>';
      if (s.main && n <= 60) s.v.slice(0, -1).forEach(function (v, i) { dots += '<span style="position:absolute;left:calc(' + P(i) + '% - 3px);top:' + (y(v) - 3).toFixed(1) + 'px;width:6px;height:6px;box-sizing:border-box;border-radius:50%;background:#fff;border:2px solid ' + s.c + ';"></span>'; });
    });
    series.map(function (s) { return [y(s.v[n - 1]), s]; }).sort(function (a, b) { return a[0] - b[0]; }).forEach(function (e) {
      var ly = e[0] - 8.5; while (used.some(function (u) { return Math.abs(ly - u) < 17; })) ly += 17; used.push(ly);
      dots += '<span style="position:absolute;left:calc(100% - 7px);top:' + (e[0] - 7).toFixed(1) + 'px;width:14px;height:14px;box-sizing:border-box;border-radius:50%;background:#fff;border:4px solid ' + e[1].c + ';"></span>';
      labs += '<span style="position:absolute;left:calc(100% + 13px);top:' + ly.toFixed(1) + 'px;font-size:13px;line-height:17px;font-weight:700;white-space:nowrap;color:#111;">' + sign(e[1].v[n - 1]) + '</span>';
    });
    [0, Math.floor(n / 2), n - 1].forEach(function (i, j) { if (n < 3 && j === 1) return; xl += '<span style="position:absolute;left:' + P(i) + '%;top:0;transform:translateX(' + [0, -50, -100][j] + '%);white-space:nowrap;' + K.small + 'line-height:20px;">' + md(days[i]).replace('.0', '.') + '</span>'; });
    series.forEach(function (s) { chips += '<span style="display:inline-flex;align-items:center;gap:5px;white-space:nowrap;"><svg width="18" height="10" aria-hidden="true"><line x1="1" x2="17" y1="5" y2="5" stroke="' + s.c + '" stroke-width="' + (s.main ? 2 : 1) + '" stroke-linecap="round"/></svg><span>' + (s.main ? '' : '비교 대상 : ') + esc(s.n) + '</span></span>'; });
    return '<span style="' + K.multi + 'margin:0 ' + K.cardX + 'px;"><span style="display:block;padding:' + K.cardPad + 'px 12px 0;"><span data-chart-top="1" style="display:flex;flex-wrap:wrap;justify-content:flex-end;column-gap:12px;' + K.legend + '">' + chips + '</span>' +
      '<span style="display:block;position:relative;padding-right:' + (aw + 10 + ew) + 'px;">' + grid + '<span style="display:block;position:relative;height:' + H + 'px;"><svg viewBox="0 0 1000 ' + H + '" preserveAspectRatio="none" width="100%" height="' + H + '" aria-hidden="true" style="display:block;overflow:visible;">' + paths + '</svg>' + dots + labs + '</span>' + axis +
      '<span style="display:block;position:relative;height:26px;margin-top:2px;">' + xl + '</span></span></span></span>';
  }

  /* 거래 이유 — 기록의 숫자에 단위를 붙인다. `순위 합` 은 고르는 계산 값이라 뺀다 */
  function why(t) {
    return String(t || '').split(' · ').filter(function (p) { return p.indexOf('순위 합') !== 0; }).map(function (p) {
      var m = /^(.*?) (-?[\d,.]+)$/.exec(p), u = m && K.unit.filter(function (x) { return m[1].slice(-x[0].length) === x[0]; })[0];
      return (u ? m[1] + ' ' + m[2].replace(/\.0$/, '') + u[1] : p).replace(m ? /-/g : /$^/, K.minus);
    }).join(' · ');
  }
  function whoView(top, w) {
    var p = K.who[id], s = w.periods.all, gain = w.now.equity - w.seed, cash = w.now.krw + w.now.usd * w.fx, h, li = [];
    function row(k, v) { return '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;font-size:16px;line-height:28px;color:#333;"><span>' + k + '</span><span>' + v + '</span></div>'; }
    h = '<div data-cards="1" style="margin:0 0 14px;"><div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:16px 14px;"><div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">모의투자 금액</span>' +
      '<span style="font-size:23px;line-height:32px;font-weight:800;color:#111;white-space:nowrap;">' + wonH(w.now.equity, 23, 7) + '</span></div><span aria-hidden="true" style="display:block;height:1px;background:#E2E8F0;margin:12px 0 8px;"></span>' +
      row('수익률', '<b>' + pct(s.ret) + '</b>') + row('수익금', ud(gain, wonH(gain, 16), 16, true)) + (w.now.loan ? row('빌린 금액', wonH(w.now.loan, 16)) : '') +
      BENCH.map(function (b) { var v = top.bench.all[b[0]]; return v == null ? '' : row('같은 기간 ' + esc(b[1]), pct(v)); }).join('') + '</div></div>';
    w.pos.forEach(function (x) {
      var g = (x.last - x.avg) * x.qty * (x.m === 'us' ? w.fx : 1);
      li.push('<span style="' + K.row + (li.length ? K.sep : '') + '"><span style="display:flex;align-items:center;min-width:0;flex:1 1 auto;">' + logo(x) + '<span style="min-width:0;padding-right:8px;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + esc(x.n || x.t) + '</span>' +
        '<span style="display:block;margin-top:3px;' + K.small + 'white-space:nowrap;">' + n0(x.qty) + '주 · ' + money(x.m, x.avg) + '</span></span></span><span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;"><span style="font-size:15px;line-height:22px;">' + pct(x.ret, 15) + '</span><span style="font-size:16px;line-height:24px;">' + ud(g, wonH(g, 16), 16, true) + '</span></span></span>');
    });
    li.push('<span style="' + K.row + (li.length ? K.sep : '') + '"><span style="font-size:16px;line-height:24px;font-weight:700;color:#111;">현금</span><span style="font-size:16px;line-height:24px;">' + wonH(cash, 16) + '</span></span>');
    h += title('보유 종목') + box(li.join(''));
    var days = w.equity.map(function (e) { return e[0]; });
    if (w.trades.length && days.length > 1) h += title('처음 10억원 대비 수익률 (%)') + chart(days, [{ n: p.n, c: K.main, main: 1, v: w.equity.map(function (e) { return (e[1] / w.seed - 1) * 100; }) }].concat(BENCH.map(function (b, i) {
      var xs = top.idx[b[0]], a = xs && xs[top.idx.d.indexOf(days[0])], v = a && days.map(function (d) { return (xs[top.idx.d.indexOf(d)] / a - 1) * 100; });
      return v && v.every(isFinite) ? { n: b[1], c: K.cmp[i], v: v } : null;
    }).filter(Boolean)));
    R.querySelector('[data-inv="0"]').innerHTML = h + K.whoTip;
    R.querySelector('[data-inv="1"]').innerHTML = !w.trades.length ? K.none : tradeBox(w.trades.slice().reverse().map(function (x) {
      var kind = x.kind === '매수' ? '매수' : '매도', gone = ['매수', '매도', '강제 매도'].indexOf(x.kind) < 0;
      return '<span style="display:block;padding:' + K.tradePad + 'px 12px;%SEP%"><span style="display:flex;justify-content:space-between;gap:12px;"><span style="display:flex;align-items:center;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + K.tag[kind] + esc(x.n || x.code) + '</span><span style="' + K.small + 'white-space:nowrap;">' + md(x.day) + '</span></span>' +
        '<span style="display:block;font-size:15px;line-height:22px;color:#333;margin-top:6px;">' + n0(x.qty) + '주 × ' + money(x.mkt, x.px) + '</span><span style="display:block;margin-top:4px;' + K.small + 'white-space:normal;word-break:keep-all;">' + esc(gone ? '거래가 멈춰 마지막 종가로 정리' : (x.kind === '강제 매도' ? '강제 매도 · ' : '') + why(x.why)) + '</span></span>';
    }));
  }
  function tradeBox(xs) {
    xs = xs.map(function (x, i) { return x.replace('%SEP%', i ? K.sep : ''); });
    return xs.length <= 20 ? box(xs.join('')) : K.fold.split('%L%').join('거래 ' + (xs.length - 20) + '건 더 보기').replace('%A%', function () { return xs.slice(0, 20).join(''); }).replace('%B%', function () { return xs.slice(20).join(''); });
  }

  /* 뼈대는 바로 — 테마의 탭 · 제목 장치(글 끝)보다 먼저 돈다 */
  R.innerHTML = id ? K.shell.replace('%BACK%', K.here).replace('%NAME%', esc(K.who[id].n)).replace(/%HEAD%/g, function () {
    var p = K.who[id];
    return '<div style="display:flex;align-items:center;gap:12px;padding:0 6px;margin:16px 0 14px;">' + face(p, 48) + '<span style="min-width:0;"><span style="display:flex;align-items:center;gap:4px;font-size:17px;line-height:24px;font-weight:700;color:#111;">' + esc(p.n) + K.crown + '</span><span style="display:block;font-size:15px;line-height:22px;color:#333;">Newfact 가상 투자자 · ' + esc(p.m) + '</span></span></div>';
  }).replace('%HOW%', function () {
    var p = K.who[id];
    return '<p style="margin:20px 0 12px;padding:0 6px;font-size:17px;line-height:28px;color:#111;word-break:keep-all;">' + esc(p.one) + '</p>' + box(p.spec.map(function (v, j) { return '<span style="display:block;padding:12px;' + (j ? K.sep : '') + '"><span style="display:block;' + K.small + '">' + esc(K.heads[j]) + '</span><span style="display:block;font-size:16px;line-height:24px;color:#111;white-space:normal;word-break:keep-all;">' + esc(v) + '</span></span>'; }).join(''));
  }) : '<div style="min-height:60vh;"></div>';
  if (id) D.title = K.who[id].n + ' 모의투자 - Newfact';

  function get(u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  function load(base) { return Promise.all([get(base + 'bots.json'), id ? get(base + 'bots/' + id + '.json') : null]); }
  (K.local ? load(K.local) : get(CDN + 'quick-bots/version.json').then(function (v) { return load(CDN + v.commit + '/'); }).catch(function () { return load(CDN + 'quick-bots/'); }))
    .then(function (x) { if (id) whoView(x[0], x[1]); else rankView(x[0]); })
    .catch(function () { (R.querySelector('[data-inv="0"]') || R).innerHTML = K.fail; });
})();
