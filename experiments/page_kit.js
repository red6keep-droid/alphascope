/* 브라우저가 그리는 고정 페이지의 공용 조각 — window.NFKit(K). 쓰는 곳 = MY(my_page.js · my_report.js) · 모의투자 순위(invest_open.js).
   K = 게시 스크립트가 넣는 디자인 값(up · down · multi · logo · logoVer · badge). 새 페이지는 여기 것을 부르고, 없는 것만 여기에 더한다. */
window.NFKit = function (K) {
  'use strict';
  var NOTE = '#6B7280', X = {};
  X.esc = function (t) {   /* 글자를 HTML 에 안전하게 */ return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  X.md = function (d) {   /* 날짜 → 12.24 꼴 */ return +d.slice(5, 7) + '.' + d.slice(8, 10); };
  X.n0 = function (v) {   /* 정수 + 쉼표(부호 없음) */ return Math.round(Math.abs(v)).toLocaleString('en-US'); };
  X.n2 = function (v) {   /* 소수 두 자리 + 쉼표(부호 없음) */ return Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  X.money = function (m, v) {   /* 값 → 원 · 달러 */ return m === 'us' ? '$' + X.n2(v) : X.n0(v) + '원'; };
  X.wonU = function (px, s) {   /* 작은 `원` 글자 */ return '<span style="font-weight:400;font-size:' + (px - (s || 2)) + 'px;"> 원</span>'; };
  X.wonH = function (v, px, s) {   /* 금액 + 작은 `원` */ return X.n0(v) + X.wonU(px, s); };
  X.tri = function (px) {   /* 세모 크기 */ return Math.round(px * 0.714); };
  X.ud = function (v, html, px, notri) {   // 증감 = ▲ 빨강 · ▼ 파랑 · 0 회색. notri = 금액(색만)
    var c = v > 0 ? K.up : v < 0 ? K.down : '#9CA3AF', t = notri ? '' : v > 0 ? '▲' : v < 0 ? '▼' : '';
    return '<span style="color:' + c + ';white-space:nowrap;">' + (t ? '<span data-tri="1" style="font-size:' + X.tri(px) + 'px;vertical-align:1px;margin-right:2px;">' + t + '</span>' : '') + html + '</span>';
  };
  X.pctS = function (v) {   /* 등락률 +1.2% */ return Math.abs(v) < 0.05 ? '0.0%' : (v > 0 ? '+' : '−') + Math.abs(v).toFixed(1) + '%'; };
  X.cards = function (h, attr) {   /* 줄 카드 묶음(PC 배치 표시 포함) */ return '<div data-cards="1"' + (attr || '') + ' style="margin:0 0 8px;"><span data-grid="2" style="' + K.multi + '">' + h + '</span></div>'; };
  X.getJ = function (us) {   // 주소를 차례로 — 앞이 안 되면 다음 것
    return us.reduce(function (p, u) { return p.catch(function () { return fetch(u, { cache: 'default' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }); }, Promise.reject());
  };
  X.logo = function (t, lg, z, gap) {   // t 코드 · lg 로고 파일(없으면 두 글자 배지)
    var st = 'display:inline-block;flex:none;width:' + z + 'px;height:' + z + 'px;border-radius:50%;vertical-align:0;margin-right:' + gap + 'px;';
    if (lg) return '<img src="' + K.logo + X.esc(lg) + '?v=' + K.logoVer + '" alt="" width="' + z + '" height="' + z + '" loading="lazy" style="' + st + 'background:#fff;object-fit:cover;outline:1px solid #E2E8F0;outline-offset:-1px;">';
    var n = 0; String(t).split('').forEach(function (c) { n += c.charCodeAt(0); }); var c = K.badge[n % K.badge.length];
    return '<span aria-hidden="true" style="' + st + 'line-height:' + z + 'px;background:' + c[0] + ';color:' + c[1] + ';font-size:' + Math.max(8, Math.round(z * .42)) + 'px;font-weight:700;text-align:center;overflow:hidden;">' + X.esc(t.replace(/[-.]/g, '').slice(0, 2)) + '</span>';
  };
  X.left = function (logo, name, sub, attr) {   // 종목 줄 왼쪽 — 로고 · 이름 · 보조 줄
    return '<span' + (attr || '') + ' style="display:flex;align-items:center;min-width:0;flex:1 1 auto;"><span style="flex:none;display:flex;align-items:center;">' + logo + '</span><span style="min-width:0;padding-right:8px;">' +
      '<span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + X.esc(name) + '</span>' +
      '<span style="display:block;margin-top:3px;font-size:14px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + sub + '</span></span></span>';
  };
  /* 선 그래프 셈 — 세로축 눈금 · 글자 폭 · 축 숫자 */
  X.ticks = function (lo, hi) {   /* 세로축 눈금 */
    if (hi <= lo) { lo -= 1; hi += 1; } var raw = (hi - lo) / 4, mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), st = [1, 2, 2.5, 5, 10].map(function (x) { return x * mag; }).filter(function (x) { return raw <= x * 1.0000001; })[0], o = [];
    for (var t = Math.floor(lo / st) * st; t <= hi + st * .999; t += st) o.push(Math.round(t * 1e6) / 1e6); return o;
  };
  X.tw = function (t, px) {   /* 글자 폭 어림 */ return String(t).length * px * .62; };
  X.axisT = function (t) {   /* 세로축 숫자 */ return (t < 0 ? '−' : '') + String(Math.abs(t)); };
  /* 카드 폭에 다 넣는 선 그래프 = design_kit.trend_card(ends_only) 와 같은 그림. days = 날짜들, series = [{n 이름, c 색, v 값들, main 주인공}] — 숫자는 끝 값만, 60점까지는 날마다 점 */
  X.trendEnds = function (days, series, fmt) {
    var H = 150, n = days.length, all = [], ends = [], used = [], paths = '', dots = '', labs = '', grid = '', axis = '', xl = '', chips = '';
    series.forEach(function (s) { all = all.concat(s.v); });
    var tk = X.ticks(Math.min.apply(0, all), Math.max.apply(0, all)), t0 = tk[0], t1 = tk[tk.length - 1], aw = Math.ceil(Math.max.apply(0, tk.map(function (t) { return X.tw(X.axisT(t), 12); })) + 10), ew = Math.ceil(Math.max.apply(0, series.map(function (s) { return X.tw(fmt(s.v[n - 1]), 13); })) + 13);
    function y(v) { return 14 + (t1 - v) / (t1 - t0) * (H - 20); }
    function P(i) { return (i / (n - 1) * 100).toFixed(2); }
    tk.forEach(function (t) {
      grid += '<span aria-hidden="true" style="position:absolute;left:0;right:' + (aw - 4) + 'px;top:' + (y(t) - 0.5).toFixed(1) + 'px;height:1px;background:' + '#ECF0F5' + ';"></span>';
      axis += '<span style="position:absolute;right:0;top:' + (y(t) - 9).toFixed(0) + 'px;white-space:nowrap;font-size:12px;line-height:18px;color:' + NOTE + ';">' + X.axisT(t) + '</span>';
    });
    series.slice().reverse().forEach(function (s) {
      paths += '<path d="' + s.v.map(function (v, i) { return (i ? 'L' : 'M') + (i / (n - 1) * 1000).toFixed(1) + ',' + y(v).toFixed(1); }).join('') + '" fill="none" stroke="' + s.c + '" stroke-width="' + (s.main ? 2 : 1) + '" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/>';
      if (s.main && n <= 60) s.v.slice(0, -1).forEach(function (v, i) { dots += '<span style="position:absolute;left:calc(' + P(i) + '% - 3px);top:' + (y(v) - 3).toFixed(1) + 'px;width:6px;height:6px;box-sizing:border-box;border-radius:50%;background:#fff;border:2px solid ' + s.c + ';"></span>'; });
    });
    series.map(function (s) { return [y(s.v[n - 1]), s]; }).sort(function (a, b) { return a[0] - b[0]; }).forEach(function (e) {
      var ly = e[0] - 8.5; while (used.some(function (u) { return Math.abs(ly - u) < 17; })) ly += 17; used.push(ly);
      dots += '<span style="position:absolute;left:calc(100% - 7px);top:' + (e[0] - 7).toFixed(1) + 'px;width:14px;height:14px;box-sizing:border-box;border-radius:50%;background:#fff;border:4px solid ' + e[1].c + ';"></span>';
      labs += '<span style="position:absolute;left:calc(100% + 13px);top:' + ly.toFixed(1) + 'px;font-size:13px;line-height:17px;font-weight:700;white-space:nowrap;color:#111;">' + fmt(e[1].v[n - 1]) + '</span>';
    });
    [0, Math.floor(n / 2), n - 1].forEach(function (i, j) { if (n < 3 && j === 1) return; xl += '<span style="position:absolute;left:' + P(i) + '%;top:0;transform:translateX(' + [0, -50, -100][j] + '%);white-space:nowrap;font-size:14px;line-height:20px;color:' + NOTE + ';">' + X.md(days[i]).replace('.0', '.') + '</span>'; });
    series.forEach(function (s) { chips += '<span style="display:inline-flex;align-items:center;gap:5px;white-space:nowrap;"><svg width="18" height="10" aria-hidden="true"><line x1="1" x2="17" y1="5" y2="5" stroke="' + s.c + '" stroke-width="' + (s.main ? 2 : 1) + '" stroke-linecap="round"/></svg><span>' + (s.main ? '' : '비교 대상 : ') + X.esc(s.n) + '</span></span>'; });
    return '<span style="' + K.multi + 'margin:0 -5px;"><span style="display:block;padding:10px 12px 0;"><span data-chart-top="1" style="display:flex;flex-wrap:wrap;justify-content:flex-end;column-gap:12px;font-size:13px;line-height:24px;color:' + NOTE + ';margin:5px 0 4px;">' + chips + '</span>' +
      '<span style="display:block;position:relative;padding-right:' + (aw + 10 + ew) + 'px;">' + grid + '<span style="display:block;position:relative;height:' + H + 'px;"><svg viewBox="0 0 1000 ' + H + '" preserveAspectRatio="none" width="100%" height="' + H + '" aria-hidden="true" style="display:block;overflow:visible;">' + paths + '</svg>' + dots + labs + '</span>' + axis +
      '<span style="display:block;position:relative;height:26px;margin-top:2px;">' + xl + '</span></span></span></span>';
  };
  return X;
};
