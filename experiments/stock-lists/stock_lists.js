/* 하단 메뉴 `종목` 페이지 /p/stock-lists.html — 기획 비공개 기획/종목-탭-그룹-목록-기획.md, 목업 mock_stock_lists.py.
   본문(publish_stock_lists_page.py)에 탭 뼈대(h2 data-tab 여섯 개 + 빈 칸)가 있고, 테마가 페이지를 열 때 그 h2 로 탭을 만든다. 이 스크립트는 목록 파일을 받아 빈 칸을 채운다.
   - 나라 = 주소 ?m=us|kr(하단 메뉴가 붙임) → 고른 홈(as-home-mkt, 헤더 국기 스위치가 적음) → 미국. 페이지 안 나라 버튼 없음.
   - 목록 파일 = 간단 종목 실행이 매일 올리는 <시장>/_lists.json (build_lists.py). 읽는 순서 Cloudflare Pages → jsDelivr(quick-<시장> 브랜치) → GitHub 원본. 방문자 1명 = 요청 1번 · 압축 약 18KB.
   - 목록은 탭 · 묶음마다 10개 펼침 + 나머지 전부 `n개 더 보기` 접기 (: 하락 12위 SK텔레콤 −13%가 시황엔 있고 여기선 잘려 안 보임.
     옛 11-17 `10개까지, 접기 없음`은 CLAUDE.md `상위 n개만으로 버리지 않는다`와 어긋나 바꿈). 나머지 줄은 버튼을 누를 때 그린다(줄 수천 개를 처음부터 만들지 않게). 줄 전체 = 종목 페이지(테마의 [data-row-link] 장치).
   - 관심 탭 = 이 브라우저에 담은 종목(as-watch, 종목 페이지 제목 옆 ☆ · 검색해서 담기), 없으면 최근 본 종목(as-recent). 로그인 · 서버 없음.
     그룹(업종 이름으로 저절로 · 이름 바꾸기 · 내가 만든 그룹) · 차트 보기(작은 봉차트 네 칸씩 / 종목 페이지 봉차트 두 칸씩) · 종목 편집 화면 — 아래 `관심 탭` 머리말.
   - 기준일 = 제목 줄 오른쪽(공유 버튼 앞).
   - 2026-11-18 목업 확정분(mock_stock_lists.py)을 옮김: 로고 ~ 이름 11 · 증감 17(삼각형 14) · 가격 = 증감 색 · 한국 보조 줄에 종목 코드 숫자 없음
     · 오늘 움직임 오른쪽 말 = 보조 줄 크기 회색 + 숫자 굵게 · 테마 · 업종 묶음 고르기 = 히트맵(칸 크기 = 시가총액 합의 제곱근, 색 = 묶음 평균 등락 4단계).
   목업(로컬): <div id="as-lists" data-local="lists/"> — 같은 폴더의 lists/<시장>/_lists.json 을 읽는다. */
(function () {
  'use strict';
  var root = document.getElementById('as-lists');
  if (!root) return;
  var PAGES = 'https://alpha-scope.pages.dev/';
  var CDN = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@';
  var RAW = 'https://raw.githubusercontent.com/red6keep-droid/alphascope/';
  var LOGO = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/images/logos/', LOGO_VER = '2';   // design_kit.LOGO_BASE · LOGO_VER
  var TOP = 10;                                  // 10개까지
  var UP = 3, DOWN = -3, VOL = 2, NEAR = -2;     // 오늘 움직임 기준 (기획 2-3)
  var C_UP = '#d93025', C_DOWN = '#1a73e8', C_MUTED = '#9CA3AF', NOTE = '#6B7280';
  var LIST = 'display:block;margin:0 0 8px;border-bottom:1px solid #E2E8F0;';   // 카드 없이 구분선 목록 — 맨 위 선 없음 · 줄 사이 · 맨 끝
  var ROW = 'display:flex;justify-content:space-between;gap:12px;padding:16px 6px;white-space:nowrap;line-height:24px;align-items:flex-start;';   // 구분선 위아래 16(24 − 5 − 3), 첫 줄 위만 21(24 − 3), 좌우 = 왼쪽 기준선 6
  var SEP = 'border-top:1px solid #E2E8F0;';
  var GAP = 11, CHG = 17;                        // 로고 ~ 이름 6 → 11 · 증감 15 → 16 → 17
  var NOTE_PX = 14;                              // 보조 줄 글자(dk.TINY)
  var BADGE = [['#2F6F68', '#FFFFFF'], ['#5B6B3A', '#FFFFFF'], ['#86683A', '#FFFFFF']];   // design_kit.BADGE_COLORS

  var m = '';
  try { m = (new URLSearchParams(location.search).get('m') || '').toLowerCase(); } catch (e) { m = ''; }
  if (m !== 'us' && m !== 'kr') { try { m = localStorage.getItem('as-home-mkt') || ''; } catch (e) { m = ''; } }
  if (m !== 'us' && m !== 'kr') m = 'us';
  root.setAttribute('data-m', m);

  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function box(id) { return document.getElementById('sl-' + id); }
  function put(id, html) { var b = box(id); if (b) b.innerHTML = html; }
  function note(t) { return '<p style="font-size:13px;line-height:19px;color:' + NOTE + ';margin:4px 0 12px;padding-left:6px;word-break:keep-all;">' + esc(t) + '</p>'; }
  function line(html) { return '<p style="font-size:15px;line-height:24px;color:#333;margin:0 0 10px;padding-left:6px;word-break:keep-all;">' + html + '</p>'; }

  function price(r) {
    if (m === 'us') return '$' + Number(r.p).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return Math.round(r.p).toLocaleString('ko-KR') + '원';
  }
  function pct(v, bold) {
    if (v == null) return '<span style="color:' + C_MUTED + ';">—</span>';
    var col = v > 0 ? C_UP : v < 0 ? C_DOWN : C_MUTED, tri = v > 0 ? '▲' : v < 0 ? '▼' : '';
    return '<span style="color:' + col + ';white-space:nowrap;' + (bold === false ? '' : 'font-weight:700;') + '">' +
      (tri ? '<span style="font-size:' + Math.round(CHG * 0.8) + 'px;vertical-align:1px;margin-right:2px;">' + tri + '</span>' : '') + Math.abs(v).toFixed(2) + '%</span>';
  }
  function dirCol(v) { return v > 0 ? C_UP : v < 0 ? C_DOWN : '#111'; }   // 가격 = 증감과 같은 색
  function subOf(r, tail) { return m === 'kr' ? esc(tail || '') : (tail ? esc(r.t) + ' · ' + esc(tail) : esc(r.t)); }   // 한국 = 종목 코드 숫자 넣지 않음
  function capText(c) {
    if (!c) return '';
    if (m === 'us') return c >= 1e12 ? (c / 1e12).toFixed(2) + '조 달러' : Math.round(c / 1e8).toLocaleString('ko-KR') + '억 달러';
    if (c >= 1e12) return c >= 1e13 ? Math.round(c / 1e12).toLocaleString('ko-KR') + '조 원' : (c / 1e12).toFixed(1) + '조 원';
    return Math.round(c / 1e8).toLocaleString('ko-KR') + '억 원';
  }
  function logo(r) {
    var Z = 35;   // 로고 22 → 44 → 20% 작게 35, 이름 · 보조 줄 두 줄의 세로 가운데
    var st = 'display:inline-block;width:' + Z + 'px;height:' + Z + 'px;border-radius:50%;vertical-align:0;margin-right:' + GAP + 'px;';
    if (r.lg) return '<img src="' + LOGO + esc(r.lg) + '?v=' + LOGO_VER + '" alt="" width="' + Z + '" height="' + Z + '" loading="lazy" style="' + st + 'background:#fff;object-fit:cover;outline:1px solid #E2E8F0;outline-offset:-1px;">';
    var k = String(r.t), n = 0; for (var i = 0; i < k.length; i++) n += k.charCodeAt(i);
    var c = BADGE[n % BADGE.length];
    return '<span aria-hidden="true" style="' + st + 'line-height:' + Z + 'px;background:' + c[0] + ';color:' + c[1] + ';font-size:15px;font-weight:700;text-align:center;letter-spacing:0;overflow:hidden;">' +
      esc(k.replace(/[-.]/g, '').slice(0, 2)) + '</span>';
  }
  function href(r) { return r.u || ('/p/stock.html?s=' + encodeURIComponent(r.t)); }
  function row(r, i, o) {
    o = o || {};
    var rank = o.rank ? '<span style="flex:none;width:26px;color:' + NOTE + ';font-weight:700;font-size:15px;line-height:24px;">' + o.rank + '</span>' : '';
    var sub = o.sub != null ? o.sub : subOf(r, r.s);
    var left = '<span style="display:flex;align-items:center;min-width:0;flex:1 1 auto;">' + rank +
      '<span style="flex:none;display:flex;align-items:center;">' + logo(r) + '</span>' +
      '<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + esc(r.n) + '</span>' +
      '<span style="display:block;font-size:' + NOTE_PX + 'px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + sub + '</span></span></span>';
    var right = '<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;white-space:nowrap;">' +
      '<span style="font-size:' + CHG + 'px;line-height:24px;">' + (o.right != null ? o.right : pct(r.r)) + '</span>' +
      '<span style="font-size:15px;line-height:20px;color:' + dirCol(r.r) + ';">' + esc(price(r)) + '</span></span>';   // 증감 위 · 가격 아래
    return '<span data-row-link="1" data-href="' + esc(href(r)) + '" style="' + ROW + (i ? SEP : 'padding-top:21px;') + '">' + left + right + '</span>';   // 테마 줄 장치가 data-href 로 이동
  }
  var MORE = [], STEP = 10;   // 더 보기 = 누를 때마다 10개씩   // 접힌 나머지 줄 [items, render] — 버튼을 누를 때 그린다
  var MORE_BTN = 'cursor:pointer;display:flex;width:100%;justify-content:center;align-items:center;gap:6px;padding:12px;margin:0;border:0;' + SEP +
    'background:none;color:#111;font:inherit;font-size:14px;line-height:20px;font-weight:700;';   // = design_kit.FOLD_IN_CARD (카드 안 `n개 더 보기 ⌄`)
  var CHEV = '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex:none;transition:transform .15s;"><path d="M4 6l4 4 4-4"/></svg>';
  function card(items, render) {
    if (!items.length) return '';
    var more = '';
    if (items.length > TOP) {
      MORE.push([items, render]);
      more = '<span data-sl-rest="' + (MORE.length - 1) + '" style="display:none;"></span>' +
        '<button type="button" data-sl-more="' + (MORE.length - 1) + '" style="' + MORE_BTN + '"><span>' +
        Math.min(STEP, items.length - TOP) + '개 더 보기</span>' + CHEV + '</button>';   // 숫자 = 다음에 펼칠 수(10개씩)
    }
    return '<div data-cards="1" style="margin:0 0 8px;"><span data-list="1" style="' + LIST + '">' +
      items.slice(0, TOP).map(render).join('') + more + '</span></div>';
  }
  document.addEventListener('click', function (e) {   // 목록 칸(#sl-…)은 #as-lists 밖이라 문서에서 받는다 · n개 더 보기 ⌄ ↔ 접기 ⌃ — 펼친 줄은 버튼 위, 버튼은 늘 맨 아래
    var b = e.target.closest && e.target.closest('[data-sl-more]');
    if (!b) return;
    var k = b.getAttribute('data-sl-more'), rest = b.parentNode.querySelector('[data-sl-rest="' + k + '"]');
    if (!rest) return;
    // 누를 때마다 10개씩 그려 붙이고, 끝까지 펴면 `접기` → 처음 TOP 개로
    var x = MORE[+k], total = x[0].length - TOP, n = +(rest.getAttribute('data-n') || 0);
    if (n >= total) {
      rest.innerHTML = ''; rest.setAttribute('data-n', '0'); rest.style.display = 'none';
      b.firstChild.textContent = Math.min(STEP, total) + '개 더 보기'; b.lastChild.style.transform = '';
      var top = b.closest('[data-cards]'); if (top && top.getBoundingClientRect().top < 0) top.scrollIntoView({ block: 'start' });
      return;
    }
    rest.insertAdjacentHTML('beforeend', x[0].slice(TOP + n, TOP + n + STEP).map(function (r, i) { return x[1](r, TOP + n + i); }).join(''));
    n = Math.min(total, n + STEP); rest.setAttribute('data-n', String(n)); rest.style.display = 'block';
    b.firstChild.textContent = n < total ? Math.min(STEP, total - n) + '개 더 보기' : '접기';
    b.lastChild.style.transform = n < total ? '' : 'rotate(180deg)';
  });
  /* 묶음 줄 = 홈 `테마 종목` 아래 줄(#watch-tabs) 모양 — CSS 는 본문 <style> 의 .sl-joined */
  function pills(key, names) {
    return '<div class="seg-row sl-joined" role="tablist" data-sl-pills="' + key + '">' + names.map(function (n, i) {
      return '<button class="seg" type="button" role="tab" data-sl-pill="' + i + '" aria-selected="' + (i ? 'false' : 'true') + '">' + esc(n) + '</button>';
    }).join('') + '</div>';
  }
  function panels(key, bodies) {
    return bodies.map(function (b, i) { return '<div data-sl-panel="' + key + ':' + i + '"' + (i ? ' hidden' : '') + '>' + b + '</div>'; }).join('');
  }
  function bind() {
    [].forEach.call(document.querySelectorAll('[data-sl-pills]'), function (bar) {
      if (bar.getAttribute('data-bound')) return; bar.setAttribute('data-bound', '1');
      var k = bar.getAttribute('data-sl-pills');
      [].forEach.call(bar.querySelectorAll('[data-sl-pill]'), function (b) {
        b.addEventListener('click', function () {
          var i = b.getAttribute('data-sl-pill');
          [].forEach.call(bar.querySelectorAll('[data-sl-pill]'), function (x) { x.setAttribute('aria-selected', x === b ? 'true' : 'false'); });
          [].forEach.call(document.querySelectorAll('[data-sl-panel^="' + k + ':"]'), function (p) { p.hidden = p.getAttribute('data-sl-panel') !== k + ':' + i; });
        });
      });
    });
  }

  /* 히트맵 — 테마 · 업종 묶음 고르기. 칸 = 알약과 같은 data-sl-pill(같은 탭 전환).
     칸 크기 = 묶음 시가총액 합의 제곱근(시총 값이 절반 넘게 없으면 종목 수, 한 판 안에서 잣대를 섞지 않음) · 최소 판의 4% · 큰 순.
     색 = 묶음 전 종목 하루 등락 단순 평균, 0.1% 미만 보합 · 1 · 2 · 3% 경계 4단계, 글자 = 같은 방향 색. 칸은 하나도 버리지 않는다. */
  var HEAT_W = 360;
  var HEAT_UP = ['#FFF7EE', '#FFECE0', '#FDDDD0', '#F9CBBD'], HEAT_DN = ['#EFF6FF', '#E2EEFE', '#D0E3FD', '#BCD6FB'], HEAT_FLAT = '#F8FAFC';
  var HEAT_FG_UP = [C_UP, C_UP, C_UP, '#B3261E'], HEAT_FG_DN = [C_DOWN, C_DOWN, C_DOWN, '#1558B0'];
  function heatColor(v) {
    if (v == null || Math.abs(v) < 0.1) return [HEAT_FLAT, '#333'];
    var a = Math.abs(v), k = a < 1 ? 0 : a < 2 ? 1 : a < 3 ? 2 : 3;
    return v > 0 ? [HEAT_UP[k], HEAT_FG_UP[k]] : [HEAT_DN[k], HEAT_FG_DN[k]];
  }
  function squarify(vals, x, y, w, h) {   // squarified treemap — vals 는 큰 순, 합 = w*h
    var out = [], i = 0;
    while (i < vals.length) {
      var shortSide = Math.min(w, h), row = [vals[i]];
      var worst = function (r) { var sm = 0, mx = 0; r.forEach(function (v) { sm += v; }); r.forEach(function (v) { mx = Math.max(mx, shortSide * shortSide * v / (sm * sm), (sm * sm) / (shortSide * shortSide * v)); }); return mx; };
      var best = worst(row), j = i + 1;
      while (j < vals.length) { var cand = row.concat([vals[j]]), wc = worst(cand); if (wc > best) break; row = cand; best = wc; j++; }
      var sm = row.reduce(function (t, v) { return t + v; }, 0);
      if (w >= h) { var cw = sm / h, yy = y; row.forEach(function (v) { out.push([x, yy, cw, v / cw]); yy += v / cw; }); x += cw; w -= cw; }
      else { var rh = sm / w, xx = x; row.forEach(function (v) { out.push([xx, y, v / rh, rh]); xx += v / rh; }); y += rh; h -= rh; }
      i = j;
    }
    return out;
  }
  function heatmap(key, groups, fix) {   // groups = [[이름, 종목 줄들]] → {board, groups(큰 순), basis}. fix = {묶음 이름: 등락} — 있으면 평균 대신 그 값(미국 업종 = 섹터 ETF)
    var sized = groups.map(function (g) {
      var caps = g[1].filter(function (r) { return r.c; }).map(function (r) { return r.c; });
      var rs = g[1].filter(function (r) { return r.r != null; }).map(function (r) { return r.r; });
      var byCap = caps.length * 2 >= g[1].length;
      return { sz: byCap ? Math.sqrt(caps.reduce(function (t, v) { return t + v; }, 0)) : g[1].length, how: byCap ? 'cap' : 'n',
        n: g[0], xs: g[1], avg: fix && fix[g[0]] != null ? fix[g[0]] : rs.length ? rs.reduce(function (t, v) { return t + v; }, 0) / rs.length : null };
    });
    if (sized.some(function (t) { return t.how !== sized[0].how; })) sized.forEach(function (t) { t.sz = t.xs.length; t.how = 'n'; });
    var tot0 = sized.reduce(function (t, x) { return t + x.sz; }, 0), floor = 0.04 * tot0;   // 칸 최소 = 판의 4% (2026-11-18)
    sized.forEach(function (t) { t.sz = Math.max(t.sz, floor); });
    sized.sort(function (a, b) { return b.sz - a.sz; });
    var H = sized.length <= 8 ? 240 : 300, tot = sized.reduce(function (t, x) { return t + x.sz; }, 0);
    var rects = squarify(sized.map(function (t) { return t.sz * HEAT_W * H / tot; }), 0, 0, HEAT_W, H);
    var cells = sized.map(function (t, i) {
      var q = rects[i], w = q[2], h = q[3], c = heatColor(t.avg);
      var p = t.avg == null ? '' : (t.avg > 0 ? '▲' : t.avg < 0 ? '▼' : '') + Math.abs(t.avg).toFixed(2) + '%';
      var big = w >= 90 && h >= 64, px = big ? 15 : 13;
      var inner = '<span class="hm-n" style="font-size:' + px + 'px;line-height:' + (px + 5) + 'px;">' + esc(t.n) + '</span>' +
        (h >= 40 && w >= 40 ? '<span class="hm-p" style="font-size:' + (px - 1) + 'px;line-height:' + (px + 3) + 'px;">' + p + '</span>' : '');
      var pos = 'left:' + (q[0] / HEAT_W * 100).toFixed(3) + '%;top:' + (q[1] / H * 100).toFixed(3) + '%;width:' + (w / HEAT_W * 100).toFixed(3) + '%;height:' + (h / H * 100).toFixed(3) + '%;';
      return '<button type="button" class="hm-c" data-sl-pill="' + i + '" aria-selected="' + (i ? 'false' : 'true') + '" aria-label="' + esc(t.n + ' ' + p) + '" style="' +
        pos + 'background:' + c[0] + ';color:' + c[1] + ';--hm-fg:' + c[1] + ';">' + inner + '</button>';
    });
    return { board: '<div class="hm" data-sl-pills="' + key + '" data-sl-heat style="height:' + H + 'px;">' + cells.join('') + '</div>',
      groups: sized.map(function (t) { return [t.n, t.xs]; }),
      basis: (sized.length && sized[0].how === 'cap' ? '칸 크기 = 시가총액' : '칸 크기 = 종목 수') +
        (fix ? ' · 색 = 업종 ETF 등락률(마지막 종가)' : ' · 색 = 묶음 평균 등락률(마지막 종가)') };
  }

  function byDesc(f) { return function (a, b) { return (f(b) == null ? -1e18 : f(b)) - (f(a) == null ? -1e18 : f(a)); }; }

  function move(rows) {
    var xs = rows.filter(function (r) { return r.r != null; });
    var G = [
      ['상승 종목', function (r) { return r.r >= UP; }, function (r) { return r.r; }, UP + '% 넘게 오른 종목이 없어 많이 오른 순입니다.', null],
      ['하락 종목', function (r) { return r.r <= DOWN; }, function (r) { return -r.r; }, (-DOWN) + '% 넘게 내린 종목이 없어 많이 내린 순입니다.', null],
      ['거래 급증', function (r) { return (r.v || 0) >= VOL; }, function (r) { return r.v; }, '평소의 2배를 넘은 종목이 없어 많이 늘어난 순입니다.',
        function (r) { return '<span style="color:' + NOTE + ';font-size:' + NOTE_PX + 'px;">평소의 ' + r.v.toFixed(1) + '배 · </span>' + pct(r.r); }],   // 말 = 보조 줄 크기 · 색, 증감 = 굵게
      ['52주 최고가 근처', function (r) { return r.h != null && r.h >= NEAR; }, function (r) { return r.h; }, '최고가 2% 안 종목이 없어 가까운 순입니다.',
        function (r) { return r.h >= 0 ? '<span style="color:' + C_UP + ';font-weight:700;">최고가</span>'
          : '<span style="color:' + NOTE + ';font-size:' + NOTE_PX + 'px;">최고가까지 </span><b style="color:' + C_DOWN + ';">' + Math.abs(r.h).toFixed(1) + '%</b>'; }]   // 최고가 = 빨강 굵게, 남은 % = 파랑 굵게
    ];
    var bodies = G.map(function (g) {
      var pool = xs.filter(function (r) { return g[2](r) != null; }).sort(byDesc(g[2]));
      var hit = pool.filter(g[1]);
      var render = function (r, i) { return row(r, i, { right: g[4] ? g[4](r) : null }); };
      return hit.length ? card(hit, render) : card(pool, render) + note(g[3]);   // 탭 · 묶음 줄 바로 아래엔 정보 없음 — 안내는 목록 아래
    });
    return pills('move', G.map(function (g) { return g[0]; })) + panels('move', bodies) +
      note('마지막 종가 기준 · 거래 급증 = 20일 평균의 2배 이상');   // 짧게
  }
  function theme(doc, by) {
    var gs = (doc.themes || []).map(function (g) { return [g[0], g[1].map(function (t) { return by[t]; }).filter(Boolean)]; }).filter(function (g) { return g[1].length; });
    if (!gs.length) return note('묶음을 불러오지 못했습니다.');
    var hm = heatmap('theme', gs);
    gs = hm.groups;
    var bodies = gs.map(function (g) {
      var xs = g[1].slice().sort(byDesc(function (r) { return r.r; }));
      var link = (m === 'us' && ['AI 칩', '메모리', '칩 생산', '반도체 장비', '데이터 센터'].indexOf(g[0]) >= 0)   // 반도체를 넷으로 나눔 (2026-11-19)
        ? '<a href="/p/theme-ai-capex.html" style="display:block;margin:4px 0 12px;padding-left:6px;font-size:15px;line-height:24px;color:#111;font-weight:700;text-decoration:none;">AI 투자 자금 흐름 보기 →</a>' : '';
      return card(xs, function (r, i) { return row(r, i); }) + link;
    });
    return hm.board + panels('theme', bodies) + note(hm.basis);   // 히트맵이 묶음 줄 자리
  }
  function sector(rows, etfs) {   // etfs = 목록 파일 sec_etf(미국만, 업종 11개 ETF 등락) — 증시 시황 업종 줄과 같은 숫자
    var by = {};
    rows.forEach(function (r) { (by[r.s] = by[r.s] || []).push(r); });
    var hm = heatmap('sec', Object.keys(by).map(function (k) { return [k, by[k]]; }), etfs && Object.keys(etfs).length ? etfs : null);
    var bodies = hm.groups.map(function (g) {
      return card(g[1].slice().sort(byDesc(function (r) { return r.c; })), function (r, i) { return row(r, i, { sub: subOf(r, r.c ? capText(r.c) : '') }); });
    });
    return hm.board + panels('sec', bodies) + note(hm.basis);
  }
  function caps(rows) {
    var xs = rows.filter(function (r) { return r.c; }).sort(byDesc(function (r) { return r.c; }));
    return card(xs, function (r, i) { return row(r, i, { rank: i + 1, sub: subOf(r, capText(r.c)) }); });   // `시가총액 상위 10 종목 페이지 →` 줄 삭제 — 여기서 다 본다
  }
  function etf(doc) {
    return card(doc.etf || [], function (r, i) { return row(r, i, { sub: esc(r.s) }); }) + note('지수 · 업종을 따라가는 상품');
  }
  /* ===== 관심 탭 — 로그인 없이 이 브라우저에만 저장. 목업 mock_watch_groups.py 확정분(2026-12-01).
     as-watch   = [{m:'us'|'kr', t:티커}] 담은 순서 그대로, 미국 · 한국 합쳐 100개. 종목 페이지 제목 옆 ☆(테마 JS)도 같은 칸을 쓴다.
     as-watch-g = {us:{g:[{id,n,sec?}], of:{티커:[그룹 id]}}, kr:{…}, view:'chart'|'price', cols:2|1, unit:'D'|'W'} — 그룹 · 보기 설정.
       그룹: 종목을 담으면 그 업종 이름의 그룹(sec)이 저절로 생기고 그리로 들어간다. 이름을 바꿔도 같은 업종 종목은 계속 그리로.
             저절로 생긴 그룹은 비면 사라지고, 내가 만든 그룹은 남는다. 한 종목을 여러 그룹에 넣을 수 있다.
       보기: 차트(기본) | 가격, 차트일 때 네 칸씩 | 두 칸씩 · 일봉 | 주봉. 한 쪽 = 네 칸씩 10개 · 두 칸씩 5개, 넘으면 아래 화살표.
     차트 자료 = 간단 종목 파일 <시장>/<코드>.json 의 px · ob · hb · lb · vs(1년 일봉) — 화면에 그릴 종목만 받는다. 파일이 없는 정식 종목은 그 종목 페이지의 봉차트 자료.
     네 칸씩 = 여기서 그리는 작은 봉차트(봉 · 이동평균 둘 · 격자 · 날짜), 두 칸씩 · 전체 화면 = 종목 페이지 봉차트(candle_chart.js, 본문에 같이 실림).
     이 화면 = 들어온 나라(m) 종목만. 담은 것이 없으면 빈 화면 + 이 기기에서 최근 본 종목(as-recent). 서버 · 로그인 · AI 0. */
  var WKEY = 'as-watch', GKEY = 'as-watch-g', WMAX = 100, GMAX = 20, NMAX = 12;
  var INAPP = /KAKAOTALK|NAVER\(inapp|Instagram|FBAN|FBAV|Line\/|DaumApps|everytimeApp|; wv\)/i.test(navigator.userAgent);
  function wLoad() {
    try { var a = JSON.parse(localStorage.getItem(WKEY) || '[]'); return Array.isArray(a) ? a.filter(function (x) { return x && x.t && (x.m === 'us' || x.m === 'kr'); }) : []; }
    catch (e) { return []; }
  }
  function wSave(a) { try { localStorage.setItem(WKEY, JSON.stringify(a)); } catch (e) {} }
  function wKeep() { try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) {} }   // 저장 공간이 모자랄 때 지우지 말아 달라는 요청
  function gLoad() {
    var o; try { o = JSON.parse(localStorage.getItem(GKEY) || '{}'); } catch (e) { o = null; }
    if (!o || typeof o !== 'object' || Array.isArray(o)) o = {};
    var s = o[m]; if (!s || typeof s !== 'object') s = o[m] = {};
    if (!Array.isArray(s.g)) s.g = [];
    s.g = s.g.filter(function (g) { return g && g.id && g.n; });
    if (!s.of || typeof s.of !== 'object' || Array.isArray(s.of)) s.of = {};
    return o;
  }
  function gSave(o) { try { localStorage.setItem(GKEY, JSON.stringify(o)); } catch (e) {} }
  var PLUS = '<span aria-hidden="true" style="flex:none;display:inline-flex;width:22px;height:22px;border-radius:50%;background:#E5E7EB;align-items:center;justify-content:center;"><svg viewBox="0 0 12 12" width="12" height="12"><path d="M6 1.5v9M1.5 6h9" stroke="#4B5563" stroke-width="1.6" stroke-linecap="round"/></svg></span>';
  var LOUPE = '<svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" style="flex:none;display:block;"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>';
  var STAR_PATH = 'M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z';
  var CKB = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 5" fill="none" stroke="#111" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';   // 체크 = 흰 바탕 · 1px #111 · 굵은 체크(검은 바탕 X, 가이드라인 10절)
  var CK = '<span class="wg-ck">' + CKB + '</span>';
  /* 전체 화면 = 봉차트(candle_chart.js)의 전체 화면 버튼과 같은 그림(네 방향 화살표) — 같은 기능 = 같은 아이콘 */
  var FSI = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>';
  var ICO4 = '<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="네 칸씩 보기"><path d="M2.5 2.5h4.5v4.5h-4.5zM9 2.5h4.5v4.5H9zM2.5 9h4.5v4.5h-4.5zM9 9h4.5v4.5H9z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  var ICO2 = '<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="두 칸씩 보기"><path d="M2.5 2.5h11v4.5h-11zM2.5 9h11v4.5h-11z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  function ic(d) { return '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="' + d + '" fill="none" stroke="#333" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'; }
  function wRow(r) {   // 다른 탭 줄과 같은 모양
    var h = row(r, 1).replace('<span data-row-link="1"', '<span data-row-link="1" data-sym="' + esc(r.t) + '"');
    return h.replace('<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;white-space:nowrap;">', '<span data-sl-price style="flex:none;display:flex;flex-direction:column;align-items:flex-end;white-space:nowrap;">');
  }
  function recentHtml(by) {
    var seen = [];
    try { seen = JSON.parse(localStorage.getItem('as-recent') || '[]') || []; } catch (e) { seen = []; }
    var xs = seen.filter(function (x) { return x && x.m === m && by[x.t]; }).map(function (x) { return by[x.t]; });
    if (!xs.length) return '';
    /* 제목 = 기본형 아이콘(시계, 회색 원 22) + 15/22 굵게, 글자와 6 (가이드라인 8절) · 제목 아래 구분선 · 첫 줄 위아래 16 */
    return '<h3 style="display:flex;align-items:center;gap:6px;font-size:15px;line-height:22px;font-weight:700;color:#111;margin:8px 0 0;padding:0 0 12px 6px;border-bottom:1px solid #E2E8F0;">' +
      '<span aria-hidden="true" style="flex:none;display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:50%;background:#E5E7EB;color:#4B5563;">' +
      '<svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="display:block;"><circle cx="8" cy="8" r="6"/><path d="M8 4.8V8l2.2 1.4"/></svg></span>' +
      '이 기기에서 최근 본 종목</h3>' + card(xs, function (r, i) { return row(r, i); }).replace('padding-top:21px;', '');
  }
  function a2hsDone() {   // 홈 화면에 추가한 사람 = 홈 화면 앱으로 열었거나(standalone), 설치 창에서 설치함(테마가 as-a2hs-until 을 10년 뒤로 적음). 브라우저 데이터를 지우면 표시도 지워져 안내가 다시 나온다
    try { if ((window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true) return true; } catch (e) {}
    try { return Number(localStorage.getItem('as-a2hs-until') || 0) > Date.now() + 365 * 864e5; } catch (e) { return false; }
  }
  function saveNote() {   // 저장 안내 = 목록 아래 작은 회색 + 아주 작은 `홈 화면에 추가`(테마 window.asA2hs 가 있을 때만). 앱 안 브라우저는 다른 말
    if (a2hsDone()) return '';
    var t = INAPP ? '관심 종목은 이 앱 안에서만 저장됩니다. 브라우저에서 열면 더 오래 남습니다.' : '관심 종목은 이 브라우저에만 저장됩니다. 홈 화면에 추가해 두면 더 오래 남습니다.';
    return '<p data-sl-save style="font-size:13px;line-height:19px;color:' + NOTE + ';margin:4px 0 12px;padding-left:6px;word-break:keep-all;">' + esc(t) +
      '<button type="button" data-sl-a2hs hidden style="display:inline-block;margin:0 0 0 6px;padding:0 7px;border:1px solid #CBD5E1;border-radius:6px;background:#fff;font:inherit;font-size:12px;line-height:18px;font-weight:700;color:#111;vertical-align:baseline;cursor:pointer;">홈 화면에 추가</button></p>';
  }
  function watch(by) {
    var mine = wLoad().filter(function (x) { return x.m === m && by[x.t]; }).map(function (x) { return by[x.t]; });
    var empty = '<div style="text-align:center;padding:32px 6px 24px;"><div style="font-size:17px;line-height:26px;font-weight:400;color:' + NOTE + ';">담은 종목이 없습니다</div>' +
      '<div style="font-size:15px;line-height:24px;color:' + NOTE + ';margin:4px 0 0;word-break:keep-all;">종목을 검색해서 바로 담거나, 종목 페이지 제목 옆 <span style="color:#F5B400;">★</span> 를 누르면 여기에 모입니다.</div>' +
      '<button type="button" data-sl-add style="cursor:pointer;display:flex;justify-content:center;align-items:center;gap:6px;padding:8px 12px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;color:#111;width:100%;box-sizing:border-box;margin:16px 0 0;font:inherit;font-size:15px;line-height:22px;font-weight:700;">' + LOUPE + '종목 검색해서 담기</button></div>';
    var foot = '<div data-sl-foot style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:6px 6px 12px;">' +
      '<button type="button" data-sl-add style="display:inline-flex;align-items:center;gap:8px;padding:8px 0;border:0;background:none;font:inherit;font-size:16px;line-height:24px;font-weight:700;color:#111;cursor:pointer;">' + PLUS + '종목 추가</button>' +
      '<button type="button" data-sl-edit class="wg-ren">종목 편집</button></div>';   // 작은 실행 버튼(가이드라인 10절)
    return '<div data-sl-watch="1"><div data-sl-comp></div>' +
      '<div data-sl-has' + (mine.length ? '' : ' hidden') + '><div data-wg-grid hidden></div><div data-cards="1" style="margin:0 0 8px;"><span data-list="1" data-sl-list style="' + LIST + '">' + mine.map(wRow).join('') + '</span></div>' + foot + '</div>' +
      '<div data-sl-empty' + (mine.length ? ' hidden' : '') + '>' + empty + recentHtml(by) + '</div>' + saveNote() + '</div>';
  }
  function watchBind(by) {
    var W = document.querySelector('[data-sl-watch]');
    if (!W || W.getAttribute('data-bound')) return;
    W.setAttribute('data-bound', '1');
    var L = W.querySelector('[data-sl-list]'), body = document.body, cur = '', ED = null;
    var ST = gLoad(), S = ST[m], G = S.g, GM = S.of;
    var VIEW = ST.view === 'price' ? 'price' : 'chart', COLS = ST.cols === 1 ? 1 : 2, UNIT = ST.unit === 'W' ? 'W' : 'D';
    var CANDLE = typeof window.__asCandleInit === 'function';   // 종목 페이지 봉차트 스크립트가 같이 실렸나 — 없으면 두 칸씩 · 전체 화면 없이
    if (!CANDLE) COLS = 2;
    function rowsEl() { return [].slice.call(L.children); }
    function symOf(x) { return x.getAttribute('data-sym'); }
    function save() {   // 이 나라 줄 순서대로 + 다른 나라 것은 그대로 뒤에
      var here = rowsEl().map(function (x) { return { m: m, t: symOf(x) }; });
      wSave(here.concat(wLoad().filter(function (x) { return x.m !== m; })));
    }
    function keep() { S.g = G; S.of = GM; ST.view = VIEW; ST.cols = COLS; ST.unit = UNIT; gSave(ST); }
    function toast(msg) { var o = document.querySelector('.sl-toast'); if (o) o.remove(); var d = document.createElement('div'); d.className = 'sl-toast'; d.innerHTML = '<span>' + msg + '</span>'; body.appendChild(d); setTimeout(function () { d.remove(); }, 2600); }
    function held(t) { return wLoad().some(function (x) { return x.m === m && x.t === t; }); }

    /* ── 그룹 ── */
    function gname(id) { for (var i = 0; i < G.length; i++) if (G[i].id === id) return G[i].n; return ''; }
    function gidx(id) { for (var i = 0; i < G.length; i++) if (G[i].id === id) return i; return 99; }
    function gs(t) { return (GM[t] || []).filter(gname).sort(function (a, b) { return gidx(a) - gidx(b); }); }
    function inG(t, id) { return gs(t).indexOf(id) >= 0; }
    function gcount(id) { return rowsEl().filter(function (x) { return inG(symOf(x), id); }).length; }
    function secOf(t) { var r = by[t]; return (r && r.s) || '기타'; }
    function newId(p) {   // 같은 순간에 여럿 만들어도 겹치지 않게 — 이미 있는 id 와 같으면 다시 뽑는다
      for (;;) { var id = p + Date.now().toString(36) + Math.floor(Math.random() * 46656).toString(36); if (!G.some(function (g) { return g.id === id; })) return id; }
    }
    function secGroup(sec) {   // 업종 그룹 = 업종을 기억(sec). 이름을 바꿔도 같은 업종 종목은 이리로. 없으면 업종 이름으로 새로 만든다(내가 만든 그룹 앞에)
      for (var i = 0; i < G.length; i++) if (G[i].sec === sec) return G[i];
      var n = sec, k = 1; while (G.some(function (g) { return g.n === n; })) n = sec + ' ' + (++k);
      var g = { id: newId('s'), n: n, sec: sec }, u = 0; while (u < G.length && G[u].sec) u++; G.splice(u, 0, g); return g;
    }
    function autoAdd(t) {   // 처음 담는 종목 = 그 업종 그룹으로(+ 보고 있는 그룹)
      var a = gs(t), g = secGroup(secOf(t)); if (a.indexOf(g.id) < 0) a.push(g.id);
      if (cur && gname(cur) && a.indexOf(cur) < 0) a.push(cur); GM[t] = a;
    }
    function prune() { G = G.filter(function (g) { return !g.sec || gcount(g.id) > 0; }); }
    function mkGroup(name) {
      name = String(name || '').trim().slice(0, NMAX); if (!name) return null;
      if (G.some(function (g) { return g.n === name; })) { toast('같은 이름의 그룹이 있습니다'); return null; }
      if (G.length >= GMAX) { toast('그룹은 ' + GMAX + '개까지 만들 수 있습니다'); return null; }
      var g = { id: newId('g'), n: name }; G.push(g); keep(); return g;
    }
    /* 처음 보는 종목(종목 페이지 ☆ 로 담은 것 포함) = 업종 그룹으로, 빠진 종목의 그룹 기록은 지운다 */
    (function sync() {
      var here = {}; rowsEl().forEach(function (x) { var t = symOf(x); here[t] = 1; if (!(t in GM)) autoAdd(t); });
      Object.keys(GM).forEach(function (t) { if (!here[t]) delete GM[t]; });
      prune(); keep();
    })();

    /* ── 묶음 줄 · 스위치 ── */
    function pill(k, t, at, on) { return '<button class="seg" type="button" ' + at + '="' + esc(k) + '" aria-selected="' + (on === k) + '">' + esc(t) + '</button>'; }
    function sw2(at, xs, on, lab) { return '<div class="mkt-tabs seg-row" role="tablist" aria-label="' + lab + '">' + xs.map(function (x) { return '<button class="seg" type="button" ' + at + '="' + x[0] + '" aria-selected="' + (on === x[0]) + '">' + x[1] + '</button>'; }).join('') + '</div>'; }
    function comp() {
      var bx = W.querySelector('[data-sl-comp]'); prune();
      if (cur && !gname(cur)) cur = '';
      if (!rowsEl().length) { bx.innerHTML = ''; return; }
      bx.innerHTML = '<div class="seg-row sl-joined">' + pill('', '전체', 'data-comp', cur) + G.map(function (g) { return pill(g.id, g.n, 'data-comp', cur); }).join('') + '</div>' +
        '<div class="wg-sw">' + sw2('data-view', [['chart', '차트'], ['price', '가격']], VIEW, '종목 표시') +
        (VIEW === 'chart' ? '<span class="wg-swr">' + (CANDLE ? sw2('data-cols', [[2, ICO4], [1, ICO2]], COLS, '한 화면에 보이는 수') : '') + sw2('data-unit', [['D', '일봉'], ['W', '주봉']], UNIT, '차트 봉') + '</span>' : '') + '</div>';
    }
    function shown(x) { return !cur || inG(symOf(x), cur); }

    /* ── 차트 자료: 종목 파일(cb = 2년 정확한 값, 옛 파일 = 1년 ob · hb · lb) → [[날짜, 시, 고, 저, 종, 거래량]]. 한 번 받은 것은 다시 받지 않는다 ── */
    var BAR = {}, WAIT = {}, WK = {};
    function fileBars(d) {
      if (d && d.cb && d.cb.dd && d.cb.dd.length >= 5) {   // 새 파일(2026-12-02) = 2년 정확한 값 한 칸 — candle_pack.py · quick_page.js unpackCb 와 같은 규칙
        var cb = d.cb, k = Math.pow(10, cb.u), t1 = Date.parse(cb.d0 + 'T00:00:00Z'), vm = Math.pow(10, cb.vk || 0), cc = 0, rows = [];
        for (var j = 0; j < cb.dd.length; j++) {
          cc += cb.c[j]; var oo = cc + cb.o[j];
          rows.push([new Date(t1 + cb.dd[j] * 864e5).toISOString().slice(0, 10), oo / k, (Math.max(oo, cc) + cb.h[j]) / k, (Math.min(oo, cc) - cb.l[j]) / k, cc / k, cb.v[j] * vm]);
        }
        return rows;
      }
      var px = d && d.px, dd = d && d.dd; if (!px || !dd || px.length < 5 || !d.d0) return null;
      /* ob · hb · lb = 그날 종가 대비 십만분율(collect_quick.candle_fields) — 유효 숫자 5자리로 되읽는다. vs = 거래량 0 ~ 999 × vu */
      var t0 = Date.parse(d.d0 + 'T00:00:00Z'), ob = d.ob || [], hb = d.hb || [], lb = d.lb || [], vs = d.vs || [], vu = d.vu || 0;
      function at(c, b) { return Number((c * (1 + b / 1e5)).toPrecision(5)); }
      return px.map(function (c, i) {
        var o = ob[i] != null ? at(c, ob[i]) : (i ? px[i - 1] : c);   // 옛 파일(종가만) = 시가를 전날 종가로
        return [new Date(t0 + dd[i] * 864e5).toISOString().slice(0, 10), o, Math.max(o, c, hb[i] != null ? at(c, hb[i]) : c), Math.min(o, c, lb[i] != null ? at(c, lb[i]) : c), c, Math.round((vs[i] || 0) * vu)];
      });
    }
    function pageBars(html) {   // 종목 페이지 본문의 봉차트 자료(data-candle) — 간단 종목 파일이 없는 정식 종목 · ETF
      var x = /data-candle="([^"]+)"/.exec(html); if (!x) return null;
      var ta = document.createElement('textarea'); ta.innerHTML = x[1];
      try { var d = JSON.parse(ta.value); return d && d.bars && d.bars.length >= 5 ? d.bars : null; } catch (e) { return null; }
    }
    function loadBars(t, cb) {
      if (t in BAR) { cb(BAR[t]); return; }
      if (WAIT[t]) { WAIT[t].push(cb); return; }
      WAIT[t] = [cb];
      function done(b) { BAR[t] = b || null; var q = WAIT[t]; delete WAIT[t]; q.forEach(function (f) { f(BAR[t]); }); }
      var f = encodeURIComponent(t) + '.json', r = by[t];
      var us = local ? [local + m + '/' + f] : [PAGES + m + '/' + f, CDN + 'quick-' + m + '/' + m + '/' + f];
      (function next(i) {
        if (i >= us.length) {
          if (!r || !r.u || local) return done(null);
          fetch(r.u, { cache: 'default' }).then(function (x) { if (!x.ok) throw 0; return x.text(); }).then(function (h) { done(pageBars(h)); }).catch(function () { done(null); });
          return;
        }
        fetch(us[i], { cache: 'default' }).then(function (x) { if (!x.ok) throw 0; return x.json(); }).then(function (d) { var b = fileBars(d); if (!b) throw 0; done(b); }).catch(function () { next(i + 1); });
      })(0);
    }
    function weekly(b) {
      var out = [], k0 = '';
      b.forEach(function (x) {
        var d = new Date(x[0] + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() - (d.getUTCDay() + 6) % 7); var k = d.toISOString().slice(0, 10);
        if (k !== k0) { k0 = k; out.push(x.slice()); } else { var c = out[out.length - 1]; c[0] = x[0]; c[2] = Math.max(c[2], x[2]); c[3] = Math.min(c[3], x[3]); c[4] = x[4]; c[5] += x[5]; }
      });
      return out;
    }
    function srcOf(t) { var b = BAR[t]; if (!b) return []; if (UNIT !== 'W') return b; if (!WK[t]) WK[t] = weekly(b); return WK[t]; }
    /* 작은 봉차트 = 봉(몸통 3 + 사이 1, 칸 4px — 한 칸에 약 40봉) + 이동평균 둘 + 뒤 격자(가로 셋 · 세로 = 봉 13개마다, 자료 자리에 붙어 밀면 같이 움직임) + 아래 날짜 줄(해가 바뀐 자리만 연도) */
    var PAN = {};   // 종목마다 옆으로 민 봉 수(0 = 최신)
    function thumb(t, w, H) {
      var src = srcOf(t); if (src.length < 5) return '';
      var SLOT = 4, BW = 3, AX = 16, h = H - AX, n = Math.min(Math.floor(w / SLOT), src.length), mx = src.length - n, pan = Math.max(0, Math.min(PAN[t] || 0, mx)); PAN[t] = pan;
      var off = src.length - n - pan, v = src.slice(off, off + n), ma = UNIT === 'W' ? [13, 26] : [20, 60], MC = ['#E5534B', '#F08C2E'];
      var lo = Infinity, hi = -Infinity; v.forEach(function (b) { if (b[3] < lo) lo = b[3]; if (b[2] > hi) hi = b[2]; }); var rg = hi - lo || 1;
      function Y(p) { return Math.round((5 + (h - 10) * (1 - (p - lo) / rg)) * 10) / 10; }
      function X(i) { return i * SLOT + (SLOT - 1) / 2 + .5; }
      var o = '', g = '', tx = '', STEP = 13;
      for (var q = 1; q <= 3; q++) { var gy = Math.round(h * q / 4) + .5; g += 'M0 ' + gy + 'H' + w; }
      v.forEach(function (b, i) {
        if ((off + i) % STEP) return; var x = Math.round(X(i)) + .5; g += 'M' + x + ' 0V' + h;
        var pv = src[off + i - STEP], ny = pv && pv[0].slice(0, 4) !== b[0].slice(0, 4), lab = (ny ? b[0].slice(2, 4) + '/' : '') + b[0].slice(5, 7) + '/' + b[0].slice(8, 10), ed = ny ? 26 : 16;
        if (x > ed && x < w - ed) tx += '<text x="' + x + '" y="' + (h + 13) + '" text-anchor="middle" font-size="12" fill="#6B7280"' + (ny ? ' font-weight="700"' : '') + '>' + lab + '</text>';
      });
      g += 'M0 ' + (h + .5) + 'H' + w;
      o += '<path d="' + g + '" stroke="#ECF0F5" stroke-width="1" fill="none"/>' + tx;
      ma.forEach(function (pn, mi) {
        var d = ''; for (var i = 0; i < n; i++) { var j = off + i; if (j < pn - 1) continue; var sum = 0; for (var k = j - pn + 1; k <= j; k++) sum += src[k][4];
          var y = Y(sum / pn); if (y < 0 || y > h) continue; d += (d ? 'L' : 'M') + X(i) + ' ' + y; }
        if (d) o += '<path d="' + d + '" fill="none" stroke="' + MC[mi] + '" stroke-width="1" opacity=".8"/>';
      });
      var wu = '', wd = '', wf = '', bu = '', bd = '';
      v.forEach(function (b, i) {
        var x = Math.round(X(i)) + .5, t1 = 'M' + x + ' ' + Y(b[2]) + 'V' + Y(b[3]);
        var y1 = Y(Math.max(b[1], b[4])), y2 = Y(Math.min(b[1], b[4])); if (y2 - y1 < 1) y2 = y1 + 1; var r = 'M' + (x - BW / 2) + ' ' + y1 + 'h' + BW + 'V' + y2 + 'h-' + BW + 'z';
        if (b[4] > b[1]) { wu += t1; bu += r; } else if (b[4] < b[1]) { wd += t1; bd += r; } else wf += t1 + 'M' + (x - BW / 2) + ' ' + (y1 + .5) + 'h' + BW;
      });
      o += '<path d="' + wu + '" stroke="' + C_UP + '" stroke-width="1"/><path d="' + wd + '" stroke="' + C_DOWN + '" stroke-width="1"/><path d="' + wf + '" stroke="#9CA3AF" stroke-width="1"/>' +
        '<path d="' + bu + '" fill="' + C_UP + '"/><path d="' + bd + '" fill="' + C_DOWN + '"/>';
      return '<svg viewBox="0 0 ' + w + ' ' + H + '" width="' + w + '" height="' + H + '" aria-hidden="true">' + o + '</svg>';
    }
    /* 종목 페이지 봉차트 한 벌(전체 화면 · 두 칸씩) — 화면 밖 보관 칸에 만들어 두고 필요한 자리로 옮긴다 */
    var HOLD = null, ROOT = {};
    function chartRoot(t) {
      if (ROOT[t]) return ROOT[t];
      var b = BAR[t], r = by[t]; if (!CANDLE || !b || b.length < 20) return null;
      if (!HOLD) { HOLD = document.createElement('div'); HOLD.className = 'wg-hold'; HOLD.setAttribute('aria-hidden', 'true'); body.appendChild(HOLD); }
      var el = document.createElement('div'); el.setAttribute('data-wg-c', t); el.style.minHeight = '300px';
      el.setAttribute('data-candle', JSON.stringify({ name: (r && r.n) || t, dec: m === 'us' ? 2 : 0, bars: b }));
      HOLD.appendChild(el); window.__asCandleInit(); ROOT[t] = el; return el;
    }
    function home() { if (HOLD) [].forEach.call(W.querySelectorAll('[data-wg-c]'), function (r) { HOLD.appendChild(r); }); }   // 다시 그리기 전에 봉차트 칸을 제자리로
    function full(t) { loadBars(t, function () { var r = chartRoot(t); if (r && r.__c) r.__c.toggleFull(); }); }
    function lgOf(x, z) {   // 줄의 로고를 크기만 바꿔 다시 쓴다
      var r = by[symOf(x)]; if (!r) return '';
      return logo(r).replace(/width="35" height="35"/, 'width="' + z + '" height="' + z + '"').replace(/width:35px;height:35px/g, 'width:' + z + 'px;height:' + z + 'px').replace(/line-height:35px/, 'line-height:' + z + 'px')
        .replace(/margin-right:\d+px;/, 'margin-right:0;').replace(/font-size:15px;/, 'font-size:' + (z < 28 ? 9 : 12) + 'px;');
    }
    var PG = 0;
    function grid() {
      var box = W.querySelector('[data-wg-grid]'); home();
      if (VIEW !== 'chart' || !rowsEl().length) { box.hidden = true; L.parentNode.hidden = false; return; }
      box.hidden = false; L.parentNode.hidden = true;
      var PER = COLS === 1 ? 5 : 10, v = rowsEl().filter(shown), pages = Math.max(1, Math.ceil(v.length / PER)); if (PG >= pages) PG = pages - 1;   // 한 쪽 = 네 칸씩 10개 · 두 칸씩 5개
      var bw = box.clientWidth || 358, cw = ((COLS === 1 ? bw : Math.floor((bw - 8) / 2)) - 14) & ~1, ch = 230, sh = ch - 66;
      function arrow(k, d, off) { return '<button type="button" class="wg-ib" data-pg="' + k + '" aria-label="' + (k < 0 ? '이전 종목' : '다음 종목') + '"' + (off ? ' disabled' : '') + '>' + ic(d) + '</button>'; }
      var now = v.slice(PG * PER, PG * PER + PER);
      box.innerHTML = '<div class="wg-grid"' + (COLS === 1 ? ' style="grid-template-columns:1fr;"' : '') + '>' + now.map(function (x) {
        var t = symOf(x), r = by[t] || {}, fs = CANDLE ? '<button type="button" class="wg-fs" data-full="' + esc(t) + '" aria-label="' + esc(r.n || t) + ' 전체 화면">' + FSI + '</button>' : '';
        if (COLS === 1) {   // 두 칸씩 = 종목 페이지 봉차트의 그림만. 머리 = 로고 · 이름 · 오늘 등락률 · 현재가 / 거래량 평소의 n배 · 1년 고점보다 n%
          var l2 = [r.v ? '<i>거래량 평소의 ' + Number(r.v).toFixed(1) + '배</i>' : '', r.h != null ? '<i>1년 고점보다 ' + (r.h >= 0 ? '+' : '−') + Math.abs(r.h).toFixed(1) + '%</i>' : ''].filter(Boolean).join('<i class="wg-dot">·</i>');
          return '<div class="wg-cell wg-big" data-cell="' + esc(t) + '"><span class="wg-ch"><span class="wg-lg">' + lgOf(x, 32) + '</span><span class="wg-nm"><span class="wg-l1"><b>' + esc(r.n || t) + '</b><span class="wg-pc">' + pct(r.r) + '</span><span class="wg-x1">' + esc(price(r)) + '</span></span>' +
            '<span class="wg-l2">' + l2 + '</span></span>' + fs + '</span><div data-slot="' + esc(t) + '"></div></div>';
        }
        /* 네 칸씩 = 로고 · 이름 / 오늘 등락률 · 현재가(자리가 모자라면 현재가만 통째로 빠짐 — 숫자를 자르지 않는다) */
        return '<div class="wg-cell" data-cell="' + esc(t) + '" data-w="' + cw + '" data-h="' + sh + '" style="height:' + ch + 'px;"><span class="wg-ch wg-ch4"><span class="wg-nm"><span class="wg-l1"><span class="wg-lg wg-lg4">' + lgOf(x, 20) + '</span><b>' + esc(r.n || t) + '</b></span>' +
          '<span class="wg-l2">' + pct(r.r) + '<span class="wg-x1">' + esc(price(r)) + '</span></span></span>' + fs + '</span><span data-th>' + (thumb(t, cw, sh) || '') + '</span></div>';
      }).join('') + '</div>' +
        (pages > 1 ? '<div class="wg-pg">' + arrow(-1, 'M10 3 5 8l5 5', PG <= 0) + '<span>' + (PG + 1) + ' / ' + pages + '</span>' + arrow(1, 'M6 3l5 5-5 5', PG >= pages - 1) + '</div>' : '');
      now.forEach(function (x) {   // 이 쪽에 보이는 종목만 자료를 받는다
        var t = symOf(x);
        loadBars(t, function () {
          var c = box.querySelector('[data-cell="' + t + '"]'); if (!c) return;
          if (COLS === 1) { var sl = c.querySelector('[data-slot]'), r = chartRoot(t); if (!sl || !r || r.parentNode === sl) return; sl.appendChild(r);
            if (r.__c) { if (r.__c.unit !== UNIT) { r.__c.unit = UNIT; r.__c.build(); } r.__c.topBar(); r.__c.draw(); } }
          else { var th = c.querySelector('[data-th]'); if (th && !th.firstChild) th.innerHTML = thumb(t, +c.getAttribute('data-w'), +c.getAttribute('data-h')); }
        });
      });
    }
    window.addEventListener('resize', function () { if (VIEW === 'chart' && !ED) grid(); });
    /* 작은 차트 = 옆으로 밀면 지난 구간(오른쪽으로 밀기 = 과거) · 날짜 줄도 같이. 손을 떼면 그 속도로 미끄러지다 멈춘다. 세로로 움직이면 화면이 넘어간다(touch-action:pan-y) */
    var DRAG = null, GLIDE = 0;
    function panTo(c, t, v) { PAN[t] = v; c.querySelector('[data-th]').innerHTML = thumb(t, +c.getAttribute('data-w'), +c.getAttribute('data-h')); return PAN[t]; }   // thumb 가 끝에서 멈춘 값으로 고쳐 준다
    W.addEventListener('pointerdown', function (e) {
      var c = e.target.closest('[data-wg-grid] [data-cell]'); if (!c || COLS === 1 || e.target.closest('[data-full]')) return; var t = c.getAttribute('data-cell');
      cancelAnimationFrame(GLIDE); DRAG = { c: c, t: t, x: e.clientX, p: PAN[t] || 0, mv: false, lx: e.clientX, lt: e.timeStamp, vx: 0 }; try { c.setPointerCapture(e.pointerId); } catch (_) {}
    });
    W.addEventListener('pointermove', function (e) {
      if (!DRAG) return; var dx = e.clientX - DRAG.x; if (!DRAG.mv && Math.abs(dx) < 6) return; DRAG.mv = true;
      var dt = e.timeStamp - DRAG.lt; if (dt > 0) { DRAG.vx = .6 * DRAG.vx + .4 * (e.clientX - DRAG.lx) / dt; DRAG.lx = e.clientX; DRAG.lt = e.timeStamp; }
      panTo(DRAG.c, DRAG.t, DRAG.p + Math.round(dx / 4));
    });
    function dragEnd(e) {
      var d = DRAG; DRAG = null; if (!d || !d.mv || e.type === 'pointercancel' || e.timeStamp - d.lt > 80) return;
      var vx = d.vx, pos = (PAN[d.t] || 0) * 4, t0 = 0; if (Math.abs(vx) < .15) return;
      (function step(t) {
        if (!t0) { t0 = t; GLIDE = requestAnimationFrame(step); return; } var dt = Math.min(40, t - t0); t0 = t; pos += vx * dt; vx *= Math.pow(.996, dt);
        var want = Math.round(pos / 4), got = panTo(d.c, d.t, want); if (got !== want || Math.abs(vx) < .02) return; GLIDE = requestAnimationFrame(step);
      })(0);
    }
    W.addEventListener('pointerup', dragEnd); W.addEventListener('pointercancel', dragEnd);

    function seps() {
      comp();
      var vis = rowsEl().filter(function (x) { var on = shown(x); x.style.display = on ? 'flex' : 'none'; return on; });
      vis.forEach(function (x, i) { x.style.borderTop = i ? '1px solid #E2E8F0' : '0'; x.style.paddingTop = (i ? 16 : 21) + 'px'; });
      var n = rowsEl().length;
      W.querySelector('[data-sl-has]').hidden = !n; W.querySelector('[data-sl-empty]').hidden = !!n;
      grid(); if (ED) drawEd();
    }
    W.addEventListener('click', function (e) {
      var b = e.target.closest('[data-comp]'); if (b) { cur = b.getAttribute('data-comp'); PG = 0; seps(); return; }
      if ((b = e.target.closest('[data-view]'))) { VIEW = b.getAttribute('data-view'); keep(); seps(); return; }
      if ((b = e.target.closest('[data-cols]'))) { COLS = +b.getAttribute('data-cols') === 1 ? 1 : 2; PG = 0; keep(); seps(); return; }
      if ((b = e.target.closest('[data-unit]'))) { UNIT = b.getAttribute('data-unit') === 'W' ? 'W' : 'D'; PAN = {}; keep(); seps(); return; }
      if ((b = e.target.closest('[data-pg]')) && !b.disabled) { PG += +b.getAttribute('data-pg'); grid(); var gb = W.querySelector('[data-wg-grid]'); if (gb.getBoundingClientRect().top < 0) { gb.scrollIntoView({ block: 'start' }); window.scrollBy(0, -120); } return; }
      if ((b = e.target.closest('[data-full]'))) { full(b.getAttribute('data-full')); return; }   // 큰 차트 = 이 버튼으로만(차트를 눌러서는 안 열림)
      if (e.target.closest('[data-sl-edit]')) openEd();
    });
    function add(t) {
      var r = by[t]; if (!r || held(t)) return;
      if (wLoad().length >= WMAX) { toast('관심 종목은 ' + WMAX + '개까지 담을 수 있습니다'); return; }
      autoAdd(t); L.insertAdjacentHTML('beforeend', wRow(r)); save(); keep(); wKeep(); seps(); toast('관심 종목에 담았습니다');
    }
    function drop(t) { var x = L.querySelector('[data-sym="' + t + '"]'); if (x) x.remove(); delete GM[t]; save(); prune(); keep(); seps(); }
    seps();
    /* 가격 목록에서 길게 누르기(0.5초) = 종목 편집 */
    var T = 0, sx = 0, sy = 0, eat = false;
    W.addEventListener('pointerdown', function (e) {
      var r = e.target.closest('[data-sl-list] [data-row-link]'); if (!r) return;
      sx = e.clientX; sy = e.clientY; clearTimeout(T);
      T = setTimeout(function () { T = 0; eat = true; r.classList.remove('is-pressed'); openEd(); if (navigator.vibrate) navigator.vibrate(12); }, 500);
    });
    W.addEventListener('pointermove', function (e) { if (T && (Math.abs(e.clientX - sx) > 8 || Math.abs(e.clientY - sy) > 8)) { clearTimeout(T); T = 0; } });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (k) { W.addEventListener(k, function () { if (T) { clearTimeout(T); T = 0; } }); });
    W.addEventListener('contextmenu', function (e) { if (e.target.closest('[data-sl-list]')) e.preventDefault(); });
    document.addEventListener('click', function (e) { if (eat && e.target.closest && e.target.closest('[data-sl-list]')) { eat = false; e.preventDefault(); e.stopPropagation(); return; } eat = false; }, true);

    /* 팝업 틀 (가이드라인 팝업: 흰 상자 12 · 가림막 · 닫기 네모 32 · 바깥 · Esc) */
    var X = '<svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><path d="M2 2l10 10M12 2 2 12" stroke="#111" stroke-width="2" stroke-linecap="round"/></svg>';
    function pop(title, inner, cls) {
      var o = document.createElement('div'); o.className = 'sl-pop ' + (cls || '');
      o.innerHTML = '<div role="dialog" aria-modal="true"><div class="sl-pop-head"><span>' + title + '</span><button type="button" class="sl-x" aria-label="닫기">' + X + '</button></div><div class="sl-pop-body">' + inner + '</div></div>';
      function close() { o.remove(); document.removeEventListener('keydown', k); } function k(e) { if (e.key === 'Escape') close(); }
      o.addEventListener('click', function (e) { if (e.target === o || e.target.closest('.sl-x')) close(); }); document.addEventListener('keydown', k); body.appendChild(o); o.close = close; return o;
    }
    function ask(title, text, ok, fn) {   // 확인 창 = 물러서는 버튼(취소) + 실행 버튼
      var c = pop(title, '<p style="margin:0 0 18px;font-size:16px;line-height:26px;color:#333;word-break:keep-all;">' + text + '</p>' +
        '<div style="display:flex;gap:10px;"><button type="button" class="sl-bar-btn" data-c>취소</button><button type="button" class="sl-bar-btn sl-bar-main" data-ok>' + ok + '</button></div>', 'sl-short');
      c.querySelector('[data-c]').onclick = c.close; c.querySelector('[data-ok]').onclick = function () { c.close(); fn(); };
    }
    function newBox(ph) { return '<div class="wg-new"><input type="text" maxlength="' + NMAX + '" placeholder="' + ph + '" autocomplete="off" enterkeyhint="done"><button type="button" data-mk>추가</button></div>'; }
    /* 고른 종목 → 그룹 이동 = 그룹 선택(여러 개 체크, 누를 때마다 고른 종목 모두에 반영) */
    function move(syms) {
      if (!syms.length) return; var r = by[syms[0]], o = pop('그룹 선택', '', 'sl-short'), bd = o.querySelector('.sl-pop-body');
      var who = esc(r ? r.n : syms[0]) + (syms.length > 1 ? ' 외 ' + (syms.length - 1) + '종목' : '');
      function allIn(id) { return syms.every(function (t) { return inG(t, id); }); }
      function draw() {
        bd.innerHTML = '<p style="margin:0 0 12px;font-size:15px;line-height:22px;color:' + NOTE + ';">' + who + '</p><div role="group">' +
          G.map(function (g) { var on = allIn(g.id); return '<button type="button" class="wg-opt" role="checkbox" data-g="' + g.id + '" aria-checked="' + on + '"><span class="wg-box">' + (on ? CKB : '') + '</span><b>' + esc(g.n) + '</b><i>' + gcount(g.id) + '</i></button>'; }).join('') +
          '</div><div style="margin:14px 0 0;">' + newBox('새 그룹 이름') + '</div><button type="button" class="sl-bar-btn sl-bar-main wg-done" data-ok>완료</button>';
      }
      function putIn(id, on) { syms.forEach(function (t) { var a = gs(t).filter(function (x) { return x !== id; }); if (on) a.push(id); GM[t] = a; }); keep(); }   // 빈 배열로 남겨 둔다 — 업종 그룹에 다시 넣지 않게
      draw();
      bd.addEventListener('click', function (e) {
        var b = e.target.closest('[data-g]');
        if (b) { var k = b.getAttribute('data-g'); putIn(k, !allIn(k)); draw(); return; }
        if (e.target.closest('[data-mk]')) { var g = mkGroup(bd.querySelector('.wg-new input').value); if (g) { putIn(g.id, true); draw(); } return; }
        if (e.target.closest('[data-ok]')) { o.close(); seps(); }
      });
      bd.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.matches('.wg-new input')) bd.querySelector('[data-mk]').click(); });
    }
    /* 종목 추가 = 검색 팝업(이 나라 목록 파일 안에서), 줄 누르면 ☆ ↔ ★ */
    function star(on) { return '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="' + STAR_PATH + '" fill="' + (on ? 'currentColor' : 'none') + '" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>'; }
    function res(r) { var on = held(r.t);
      return '<div class="sl-res" data-s="' + esc(r.t) + '"><span style="flex:none;display:flex;align-items:center;">' + logo(r).replace(/width="35" height="35"/, 'width="28" height="28"').replace(/width:35px;height:35px/g, 'width:28px;height:28px').replace(/line-height:35px/, 'line-height:28px') + '</span>' +
        '<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + esc(r.n) + '</span>' +
        '<span style="display:block;font-size:14px;line-height:20px;color:' + NOTE + ';white-space:nowrap;">' + subOf(r, r.s) + '</span></span>' +
        '<span class="sl-res-star" role="button" aria-pressed="' + on + '" aria-label="' + (on ? '관심 종목에서 빼기' : '관심 종목에 담기') + '">' + star(on) + '</span></div>'; }
    var pool = Object.keys(by).map(function (k) { return by[k]; });
    function find(q) { q = q.trim().toLowerCase(); if (!q) return null; var a = [], b = [];
      pool.forEach(function (r) { var n = String(r.n).toLowerCase(), c = String(r.t).toLowerCase(); if (n.indexOf(q) === 0 || c.indexOf(q) === 0) a.push(r); else if (n.indexOf(q) > 0 || c.indexOf(q) > 0) b.push(r); });
      var k = function (x, y) { return (y.c || 0) - (x.c || 0); }; return a.sort(k).concat(b.sort(k)).slice(0, 30); }
    function addPop() {
      var o = pop('관심 종목 추가', '<input class="sl-q" type="search" placeholder="종목 이름 · 코드" autocomplete="off" enterkeyhint="search"><div data-out></div>', 'sl-top-pop'), q = o.querySelector('.sl-q'), out = o.querySelector('[data-out]');
      function draw() { var xs = find(q.value);
        if (xs === null) { var rc = []; try { rc = (JSON.parse(localStorage.getItem('as-recent') || '[]') || []).filter(function (x) { return x && x.m === m && by[x.t]; }).map(function (x) { return by[x.t]; }); } catch (_) {}
          out.innerHTML = rc.length ? '<div class="sl-res-h">최근 본 종목</div>' + rc.map(res).join('') : ''; return; }
        out.innerHTML = xs.length ? '<div style="height:6px;"></div>' + xs.map(res).join('') : '<p style="margin:18px 0 0;font-size:15px;line-height:22px;color:' + NOTE + ';">찾는 종목이 없습니다.</p>'; }
      q.addEventListener('input', draw); draw(); setTimeout(function () { q.focus(); }, 30);
      out.addEventListener('click', function (ev) { var r = ev.target.closest('.sl-res'); if (!r) return; var t = r.getAttribute('data-s');
        if (held(t)) { drop(t); toast('관심 종목에서 뺐습니다'); } else add(t);
        var now = held(t), st = r.querySelector('.sl-res-star'); st.setAttribute('aria-pressed', now); st.innerHTML = star(now); });
    }
    W.addEventListener('click', function (e) { if (e.target.closest('[data-sl-add]')) addPop(); });

    /* ── 종목 편집 화면(전체 화면): 탭 둘 `종목 · 그룹`. 고친 것은 바로 반영, `완료` = 닫기 ──
       종목: 그룹 알약 · 전체 선택 · 종목 추가 · 줄 체크 → 아래 한 줄 = 맨 위 · 맨 아래 · 위로 · 아래로(아이콘) · 그룹 이동 · 삭제
       그룹: 전체 선택 · 그룹 추가 · 줄 체크 · 연필 = 이름 바꾸기 → 아래 한 줄 = 옮기기 아이콘 넷 · 삭제(그룹만 지움, 종목은 남음) */
    var TAB = 's', EG = '', PICK = {}, GPICK = {}, REN = '';
    var MV = [['top', '맨 위로', 'M3 2.5h10M4 10l4-4 4 4'], ['end', '맨 아래로', 'M3 13.5h10M4 6l4 4 4-4'], ['up', '위로', 'M4 10l4-4 4 4'], ['down', '아래로', 'M4 6l4 4 4-4']];
    function mvBtns(off) { return MV.map(function (x) { return '<button type="button" class="wg-ib" data-mv="' + x[0] + '" aria-label="' + x[1] + '"' + (off ? ' disabled' : '') + '>' + ic(x[2]) + '</button>'; }).join(''); }
    function edRows() { return rowsEl().filter(function (x) { return !EG || inG(symOf(x), EG); }); }
    function picked() { return edRows().filter(function (x) { return PICK[symOf(x)]; }); }
    function gpicked() { return G.filter(function (g) { return GPICK[g.id]; }); }
    function openEd() {
      if (ED) return; ED = document.createElement('div'); ED.className = 'wg-ed'; ED.setAttribute('role', 'dialog'); ED.setAttribute('aria-label', '관심 종목 편집');
      TAB = 's'; EG = cur; PICK = {}; GPICK = {}; REN = ''; body.appendChild(ED); body.style.overflow = 'hidden'; drawEd();
    }
    function closeEd() { var e = ED; ED = null; e.remove(); body.style.overflow = ''; cur = EG && gname(EG) ? EG : ''; PG = 0; seps(); }
    function tabBtn(k, t) { return '<button type="button" role="tab" data-ed-tab="' + k + '" aria-selected="' + (TAB === k) + '">' + t + '</button>'; }
    function drawEd() {
      if (!ED) return; var sc = ED.querySelector('.wg-eb'), top = sc ? sc.scrollTop : 0, h = '', bar = '';
      if (EG && !gname(EG)) EG = '';
      if (TAB === 's') {
        var rs = edRows(), n = picked().length;
        h = '<div class="seg-row sl-joined">' + pill('', '전체', 'data-ed-g', EG) + G.map(function (g) { return pill(g.id, g.n, 'data-ed-g', EG); }).join('') + '</div>' +
          '<div class="wg-top"><button type="button" class="wg-all" role="checkbox" data-ed-all aria-checked="' + (!!n && n === rs.length) + '">' + CK + '<span>전체 선택 (' + n + ')</span></button>' +
          '<button type="button" class="wg-plus" data-ed-add>' + PLUS + '종목 추가</button></div>' +
          (rs.length ? rs.map(function (x) { var t = symOf(x), left = x.firstElementChild;
            return '<div class="wg-er" data-s="' + esc(t) + '"' + (PICK[t] ? ' data-sel' : '') + '>' + CK + (left ? left.outerHTML : esc(t)) + '</div>'; }).join('') : '<p class="wg-none">이 그룹에 담긴 종목이 없습니다.</p>');
        bar = mvBtns(!n) + '<span class="wg-sp"></span><button type="button" class="wg-tb" data-ed-group' + (n ? '' : ' disabled') + '>그룹 이동</button><button type="button" class="wg-tb" data-ed-del' + (n ? '' : ' disabled') + '>삭제</button>';
      } else {
        var gm = gpicked().length;
        h = '<div class="wg-top"><button type="button" class="wg-all" role="checkbox" data-ed-all aria-checked="' + (!!gm && gm === G.length) + '">' + CK + '<span>전체 선택 (' + gm + ')</span></button>' +
          '<button type="button" class="wg-plus" data-ed-newg>' + PLUS + '그룹 추가</button></div>' +
          (G.length ? G.map(function (g) { return '<div class="wg-er" data-g="' + g.id + '"' + (GPICK[g.id] ? ' data-sel' : '') + '>' + CK +
            (REN === g.id ? '<input type="text" maxlength="' + NMAX + '" value="' + esc(g.n) + '" autocomplete="off" enterkeyhint="done"><button type="button" class="wg-ren" data-ren-ok>확인</button>'
              : '<span class="wg-gn">' + esc(g.n) + '<i>' + gcount(g.id) + '</i></span><button type="button" class="wg-pen" data-ren aria-label="' + esc(g.n) + ' 이름 바꾸기">' + ic('M10.5 3 13 5.5 5.5 13H3v-2.5zM9 4.5 11.5 7') + '</button>') + '</div>'; }).join('') : '<p class="wg-none">그룹이 없습니다.</p>');
        bar = mvBtns(!gm) + '<span class="wg-sp"></span><button type="button" class="wg-tb" data-ed-gdel' + (gm ? '' : ' disabled') + '>삭제</button>';
      }
      ED.innerHTML = '<div class="wg-eh"><b>관심 종목 편집</b><button type="button" class="wg-ok" data-ed-close>완료</button></div>' +
        '<div class="wg-et" role="tablist">' + tabBtn('s', '종목') + tabBtn('g', '그룹') + '</div><div class="wg-eb">' + h + '</div><div class="wg-bar">' + bar + '</div>';
      ED.querySelector('.wg-eb').scrollTop = top;
      var inp = ED.querySelector('.wg-er input'); if (inp) { inp.focus(); inp.select(); }
    }
    function reorder(list, isSel, k) {
      var s = list.filter(isSel), o = list.filter(function (x) { return !isSel(x); }), v = list.slice(), i, t;
      if (k === 'top') return s.concat(o); if (k === 'end') return o.concat(s);
      if (k === 'up') { for (i = 1; i < v.length; i++) if (isSel(v[i]) && !isSel(v[i - 1])) { t = v[i - 1]; v[i - 1] = v[i]; v[i] = t; } }
      else { for (i = v.length - 2; i >= 0; i--) if (isSel(v[i]) && !isSel(v[i + 1])) { t = v[i + 1]; v[i + 1] = v[i]; v[i] = t; } }
      return v;
    }
    function mvStocks(k) {   // 보고 있는 그룹 안에서만 자리를 바꾼다 — 다른 종목의 자리는 그대로
      var v = edRows(), nv = reorder(v, function (x) { return !!PICK[symOf(x)]; }, k), all = rowsEl(), slots = [];
      all.forEach(function (x, i) { if (v.indexOf(x) >= 0) slots.push(i); }); slots.forEach(function (p, i) { all[p] = nv[i]; }); all.forEach(function (x) { L.appendChild(x); });
      save(); seps(); if (k === 'top' || k === 'end') ED.querySelector('.wg-eb').scrollTop = k === 'top' ? 0 : 99999;
    }
    function renSave() {
      var g = G.filter(function (x) { return x.id === REN; })[0], inp = ED.querySelector('.wg-er input'); if (!g || !inp) { REN = ''; return; }
      var v = inp.value.trim().slice(0, NMAX); if (v && v !== g.n) { if (G.some(function (x) { return x.n === v; })) { toast('같은 이름의 그룹이 있습니다'); return; } g.n = v; }
      REN = ''; keep(); seps();
    }
    document.addEventListener('click', function (e) {
      if (!ED || !ED.contains(e.target)) return; var t = e.target, b;
      if (t.closest('[data-ed-close]')) { closeEd(); return; }
      if ((b = t.closest('[data-ed-tab]'))) { TAB = b.getAttribute('data-ed-tab'); REN = ''; drawEd(); ED.querySelector('.wg-eb').scrollTop = 0; return; }
      if ((b = t.closest('[data-ed-g]'))) { EG = b.getAttribute('data-ed-g'); PICK = {}; drawEd(); return; }
      if (t.closest('[data-ed-all]')) {
        if (TAB === 's') { var rs = edRows(), all = picked().length === rs.length; rs.forEach(function (x) { PICK[symOf(x)] = !all; }); }
        else { var ga = gpicked().length === G.length; G.forEach(function (g) { GPICK[g.id] = !ga; }); }
        drawEd(); return;
      }
      if (t.closest('[data-ed-add]')) { addPop(); return; }
      if (t.closest('[data-ed-newg]')) {
        var o = pop('그룹 추가', newBox('새 그룹 이름'), 'sl-short'), ni = o.querySelector('input'); setTimeout(function () { ni.focus(); }, 30);
        var mk = function () { if (mkGroup(ni.value)) { o.close(); seps(); } };
        o.querySelector('[data-mk]').onclick = mk; ni.addEventListener('keydown', function (ev) { if (ev.key === 'Enter') mk(); }); return;
      }
      if ((b = t.closest('[data-mv]')) && !b.disabled) { var k = b.getAttribute('data-mv'); if (TAB === 's') mvStocks(k); else { G = reorder(G, function (g) { return !!GPICK[g.id]; }, k); keep(); seps(); } return; }
      if ((b = t.closest('[data-ed-group]')) && !b.disabled) { move(picked().map(symOf)); return; }
      if ((b = t.closest('[data-ed-del]')) && !b.disabled) {
        var ps = picked().map(symOf);
        var go = function () { ps.forEach(function (s) { delete PICK[s]; drop(s); }); toast(ps.length > 1 ? ps.length + '종목을 관심 종목에서 뺐습니다' : '관심 종목에서 뺐습니다'); if (!rowsEl().length) closeEd(); };
        if (ps.length > 1) ask('관심 종목 ' + ps.length + '개를 뺄까요?', '고른 종목이 관심 종목과 모든 그룹에서 빠집니다.', '빼기', go); else go(); return;
      }
      if ((b = t.closest('[data-ed-gdel]')) && !b.disabled) {
        var gp = gpicked();
        ask(gp.length > 1 ? '그룹 ' + gp.length + '개를 지울까요?' : '‘' + esc(gp[0].n) + '’ 그룹을 지울까요?', '그룹만 지워집니다. 담긴 종목은 관심 종목과 다른 그룹에 그대로 남습니다.', '지우기', function () {
          var ids = gp.map(function (g) { return g.id; }); G = G.filter(function (g) { return ids.indexOf(g.id) < 0; });
          Object.keys(GM).forEach(function (s) { GM[s] = GM[s].filter(function (x) { return ids.indexOf(x) < 0; }); }); GPICK = {}; keep(); seps(); toast('그룹을 지웠습니다');
        }); return;
      }
      if (t.closest('[data-ren-ok]')) { renSave(); return; }
      if ((b = t.closest('[data-ren]'))) { REN = b.closest('[data-g]').getAttribute('data-g'); drawEd(); return; }
      if ((b = t.closest('.wg-er')) && !t.closest('input')) {
        if (b.hasAttribute('data-s')) { var s = b.getAttribute('data-s'); PICK[s] = !PICK[s]; } else { var gi = b.getAttribute('data-g'); GPICK[gi] = !GPICK[gi]; }
        drawEd();
      }
    });
    document.addEventListener('keydown', function (e) { if (ED && e.key === 'Enter' && e.target.matches && e.target.matches('.wg-er input')) renSave(); });

    /* `홈 화면에 추가` — 테마 홈 화면 추가 안내가 있을 때만(폰 · 홈 화면 앱 아님) */
    function a2hs() { var b = W.querySelector('[data-sl-a2hs]'); if (!b || !window.asA2hs || INAPP) return; b.hidden = false; b.onclick = function () { window.asA2hs(); }; }
    if (document.readyState === 'complete') a2hs(); else window.addEventListener('load', a2hs);
    window.addEventListener('appinstalled', function () { var n = W.querySelector('[data-sl-save]'); if (n) n.remove(); });   // 이 화면에서 설치하면 바로 안내를 거둔다
  }
  function dayText(d) {   // 날짜 = 증시 시황 기준 줄과 같은 꼴 `11.19 한국 종가` · `11.18 미국 종가`(미국 = 미국 장 날짜)
    var x = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(d || ''));
    if (!x) return '';
    return Number(x[2]) + '.' + x[3] + (m === 'us' ? ' 미국 종가' : ' 한국 종가');
  }
  function stamp(d) {
    var t = dayText(d);
    if (!t) return;
    function go() {
      if (document.querySelector('.sl-title-day')) return;
      var meta = document.querySelector('.post-title .post-title-meta');
      var sp = document.createElement('span'); sp.className = 'sl-title-day'; sp.textContent = t;
      if (meta) meta.insertBefore(sp, meta.firstChild);
      else { var b = box('day'); if (b) { b.appendChild(sp); b.hidden = false; } }   // 제목 줄을 못 찾으면 본문 맨 위
    }
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  }

  /* 관심 탭 이름 앞 별 — 탭은 테마가 h2 글자로 만들므로(글자만) 만들어진 뒤 버튼 앞에 그림을 꽂는다.
     글자(textContent)는 그대로라 #tab-관심 이름 찾기에 영향 없음. 별 모양 · 색 = 종목 제목 옆 담긴 별(mock_stock_lists STAR · STAR_PATH) */
  (function tabStar() {
    var tries = 0;
    function go() {
      var hit = [].filter.call(document.querySelectorAll('.post-body .rt-tab'), function (b) { return b.textContent === '관심'; })[0];
      if (!hit) { if (++tries < 20) setTimeout(go, 150); return; }
      if (hit.querySelector('.sl-tab-star')) return;
      hit.insertAdjacentHTML('afterbegin', '<svg class="sl-tab-star" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">' +
        '<path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z" fill="#F5B400" stroke="#F5B400" stroke-width="1.8" stroke-linejoin="round"/></svg>');
    }
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  })();

  function render(doc) {
    var rows = doc.rows || [], by = {};
    rows.concat(doc.etf || []).forEach(function (r) { by[r.t] = r; });
    put('watch', watch(by));
    put('move', move(rows));
    put('theme', theme(doc, by));
    put('sector', sector(rows, doc.sec_etf));
    put('cap', caps(rows));
    put('etf', etf(doc));
    bind();
    watchBind(by);
    stamp(doc.d);
  }
  function fail() {
    var t = '<p style="font-size:17px;line-height:30px;color:#333;margin:12px 0;padding-left:6px;word-break:keep-all;">잠시 목록을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>';   // 옛 안내 = 시총 상위 10 페이지로 — 그 페이지를 없애며 뺌
    ['watch', 'move', 'theme', 'sector', 'cap', 'etf'].forEach(function (k) { put(k, t); });
  }

  var local = root.getAttribute('data-local');
  var urls = local ? [local + m + '/_lists.json']
    : [PAGES + m + '/_lists.json', CDN + 'quick-' + m + '/' + m + '/_lists.json', RAW + 'quick-' + m + '/' + m + '/_lists.json'];
  (function next(i) {
    if (i >= urls.length) return fail();
    fetch(urls[i], { cache: 'default' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (doc) { if (!doc || !doc.rows || !doc.rows.length) throw new Error('empty'); render(doc); })
      .catch(function () { next(i + 1); });
  })(0);
})();
