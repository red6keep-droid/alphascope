/* PC 머리 줄 · 메뉴 — 901 이상에서만 움직이고, 900 이하로 돌아오면 원래 자리로 되돌린다.
   메뉴 스크립트(body.has-bar 를 붙임)가 먼저 돌도록 페이지를 다 읽은 뒤에 시작 */
(function () {
  function start() {
  var menu = document.getElementById('primary-menu'), pc = window.matchMedia('(min-width: 901px)');
  /* 가로로 넘치는 탭 줄(뉴스 묶음 · 서브탭 등) — 누른 탭을 줄 가운데로 옮겨, 오른쪽에 가려진 탭도 마우스로 고를 수 있게. 폰은 손가락으로 밀어 그대로 */
  document.addEventListener('click', function (e) {
    if (!pc.matches || !e.target.closest) return;
    var b = e.target.closest('button, a, [role="tab"]'), row = b && b.parentElement;
    for (var i = 0; row && i < 3; i++, row = row.parentElement) {
      var ox = getComputedStyle(row).overflowX;
      if ((ox === 'auto' || ox === 'scroll') && row.scrollWidth > row.clientWidth + 1) break;
    }
    if (!b || !row || i === 3) return;
    var br = b.getBoundingClientRect(), rr = row.getBoundingClientRect();
    row.scrollBy({ left: (br.left + br.width / 2) - (rr.left + rr.width / 2), behavior: 'smooth' });
  });
  /* 그래프 `‹ 넘겨 보기` 안내 앞에 ‹ › 버튼 — 안내 안에 넣어 안내가 숨을 때(안 넘치는 그래프) 같이 숨는다. PC 에서는 앞 글자 `‹ ` 를 버튼이 대신한다(폰 · 태블릿은 그대로).
     안내 ↔ 그래프 짝 = 테마 안내 스크립트와 같은 규칙: 막대 [data-scroll-x] 는 바로 앞 형제(안이나 자신), 선 [data-lscroll] 은 그래프 틀 바로 앞 형제, 없으면 같은 그래프 상자 첫 안내 */
  var SVG = function (d) { return '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + d + '"/></svg>'; };
  function hintOf(b) {
    var t, h;
    if (b.hasAttribute('data-scroll-x')) { t = b.previousElementSibling; h = t && (t.hasAttribute('data-scroll-hint') ? t : t.querySelector('[data-scroll-hint]')); }
    else { t = b.parentNode && b.parentNode.previousElementSibling; h = t && (t.hasAttribute('data-lhint') ? t : t.querySelector('[data-lhint]'));
      if (!h) { var c = b.closest('span[style*="border-radius:8px"]'); h = c && c.querySelector('[data-lhint]'); } }
    return h;
  }
  function ends(b, bt) {
    var max = b.scrollWidth - b.clientWidth, x = Math.abs(b.scrollLeft), rtl = b.hasAttribute('data-lscroll');   /* 선 그래프 = rtl, 오른쪽 끝 0 */
    var fromL = rtl ? max - x : x;
    bt[0].disabled = fromL <= 1; bt[1].disabled = max - fromL <= 1;
  }
  function arrows() {   /* 폭과 관계없이 붙이고 보이기는 CSS(901 이상)가 정한다 — 창 폭을 바꿔도 맞게 */
    var bs = document.querySelectorAll('[data-scroll-x], [data-lscroll]');
    for (var i = 0; i < bs.length; i++) {
      var b = bs[i], h = hintOf(b);
      if (!h || h.querySelector('.pc-sb')) continue;
      var g = document.createElement('span'); g.className = 'pc-sb';
      g.innerHTML = '<button type="button" aria-label="왼쪽으로 넘기기">' + SVG('M10 3.5 5.5 8l4.5 4.5') + '</button><button type="button" aria-label="오른쪽으로 넘기기">' + SVG('M6 3.5 10.5 8 6 12.5') + '</button>';
      var tn = h.firstChild, m = tn && tn.nodeType === 3 && /^\s*‹\s*/.exec(tn.nodeValue);   /* 앞 `‹ ` 는 지우지 않고 감싸 PC 에서만 숨긴다 */
      if (m) { var lt = document.createElement('span'); lt.className = 'pc-lt'; lt.textContent = m[0]; tn.nodeValue = tn.nodeValue.slice(m[0].length); h.insertBefore(lt, tn); }
      h.insertBefore(g, h.firstChild);
      (function (box, bt) {
        bt[0].addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); box.scrollBy({ left: -box.clientWidth * 0.7, behavior: 'smooth' }); });
        bt[1].addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); box.scrollBy({ left: box.clientWidth * 0.7, behavior: 'smooth' }); });
        box.addEventListener('scroll', function () { ends(box, bt); }, { passive: true });
        ends(box, bt);
      })(b, g.querySelectorAll('button'));
    }
    /* 펼친 카드 · 탭 전환 뒤 폭이 생기면 끝 상태 다시 */
    for (var j = 0; j < bs.length; j++) { var hh = hintOf(bs[j]), s = hh && hh.querySelector('.pc-sb'); if (s) ends(bs[j], s.querySelectorAll('button')); }
  }
  /* 아이콘 있는 홈 카드 제목(미국 증시 · 주요 인물 발언 · 시총 TOP 10 …) — 제목 글자를 한 조각(.pc-tt)으로 감싼다. 보이는 모양은 PC CSS 가 정한다(폰 · 태블릿 그대로) */
  var ics = document.querySelectorAll('.home-cards .report-title > .report-icon, .home-cards .section-title > .report-icon');
  for (var k = 0; k < ics.length; k++) {
    for (var n = ics[k].nextSibling; n; n = n.nextSibling) {
      if (n.nodeType !== 3) break;
      if (!/\S/.test(n.nodeValue)) continue;
      var tt = document.createElement('span'); tt.className = 'pc-tt'; tt.textContent = n.nodeValue.trim();
      n.parentNode.replaceChild(tt, n); break;
    }
  }
  var at = 0; function later() { clearTimeout(at); at = setTimeout(arrows, 60); }
  arrows(); window.addEventListener('load', later); window.addEventListener('resize', later);
  document.addEventListener('toggle', later, true); document.addEventListener('click', later, true);
  if (window.MutationObserver) new MutationObserver(later).observe(document.body, { childList: true, subtree: true });
  /* 본문 글자 = PC 에서 한 단계(1px) 크게(12-23). 본문 안(.post-body)만 · 그래프 안 글자(svg) 제외.
     본문 크기(16)와 같은 작은 제목(굵기 500 이상 · 그 줄에 제목 글자만 · 탭 · 버튼 · 링크 제외) = 두 단계(18) · 굵게, 나머지 글자 = 한 단계, 20 이상(가장 큰 기사 제목 22) = 그대로.
     제목(h2 — 맨 위 기사 제목 · 구획 · 카드 제목 `한눈에 보기`)과 아이콘 소제목([data-sub]) = 위에서 두 단계 더 · 그 앞 아이콘 20% 크게(12-23).
     행간은 같은 비율로. 글 속 글자 크기가 인라인 · 테마 규칙에 흩어져 있어 CSS 대신 잰 값으로 바꾸고, 본문이 바뀌면(탭 · 목록 불러오기) 되돌린 뒤 다시 잰다.
     카드 안쪽 여백 = 강조 카드 기준(위 · 아래 18 · 왼쪽 24 · 오른쪽 18, 12-23): 테두리나 색 바탕 + 둥근 모서리가 있고 본문 폭 절반 이상인 맨 바깥 카드(안쪽 여백이 있는 것). 버튼 · 기준 안내 줄 · 여백 0 인 줄 목록 카드는 그대로 */
  var FS = [], fsT = 0, fsOn = false, QSEL = '.post-body div[style*="border-radius:10px;padding:18px 14px"] > details > summary > span > span:first-child';
  /* 값은 인라인 스타일이 아니라 표시 속성(data-pc*) + 아래 스타일 줄로 — 인라인 스타일을 고치면 style 글자가 다시 쓰여 글자로 고르는 CSS 규칙([style*=…])이 빠진다(12-23) */
  var RULES = {}, sty = document.createElement('style'); sty.id = 'pc-fs'; document.head.appendChild(sty);
  function rule(sel, decl) { if (!RULES[sel]) { RULES[sel] = 1; sty.appendChild(document.createTextNode('@media (min-width: 901px) { html body :is(.post-body, .pr-sticky) ' + sel + ' { ' + decl + ' } }\n')); } }
  function pcMark(e, k, v, decl) { FS.push([e, k]); e.setAttribute(k, v); rule('[' + k + '="' + v + '"]', decl); }
  function pcAttr(e, k, v) { FS.push([e, k, e.getAttribute(k)]); e.setAttribute(k, v); }   /* 그래프 좌표 등 원래 값이 있는 속성 — 되돌릴 때 원래 값으로 */
  function fsUndo() { for (var i = FS.length - 1; i >= 0; i--) { var x = FS[i]; if (x.length === 3 && x[2] !== null) x[0].setAttribute(x[1], x[2]); else x[0].removeAttribute(x[1]); } FS = []; fsOn = false; }
  function blockOf(e) { while (e && e.parentElement && /^inline/.test(getComputedStyle(e).display)) e = e.parentElement; return e; }
  function isCard(e, cs, bw) {
    if (/^(BUTTON|A|SUMMARY|IMG|FIGURE|TABLE|TR|TD|TH|LI|UL)$/.test(e.tagName) || e.closest('svg, button, [data-report-stamp], .rt-tabs-wrap')) return false;
    if (parseFloat(cs.borderTopLeftRadius) < 6 || e.getBoundingClientRect().width < bw / 2) return false;
    var bd = parseFloat(cs.borderTopWidth) >= 1 && cs.borderTopStyle !== 'none' && !/rgba\(.*, 0\)$/.test(cs.borderTopColor);
    var bg = cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && !/^rgb\(255, 255, 255\)$/.test(cs.backgroundColor);
    return bd || bg;
  }
  /* 접힌 카드(details)의 숨은 내용인지 — 크롬은 접혀서 안 보이는 글자도 펼친 자리의 위치를 돌려준다 */
  function shut(e) { for (var d = e.closest('details:not([open])'); d; d = d.parentElement.closest('details:not([open])')) { var s = d.querySelector(':scope > summary'); if (d !== e && !(s && s.contains(e))) return true; } return false; }
  /* 카드 안 글자 · 버튼이 카드 가장자리에서 떨어진 거리(왼 · 오 · 위 · 아래) — 여백 0 인 줄 목록 카드(줄마다 여백)를 강조 카드와 같은 거리로 맞출 때 */
  function inset(c) {
    var r = c.getBoundingClientRect(), v = [1e9, 1e9, 1e9, 1e9], w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT), n;
    function add(q) { if (!q.width) return; v[0] = Math.min(v[0], q.left - r.left); v[1] = Math.min(v[1], r.right - q.right); v[2] = Math.min(v[2], q.top - r.top); v[3] = Math.min(v[3], r.bottom - q.bottom); }
    while ((n = w.nextNode())) { if (!n.textContent.trim() || n.parentElement.closest('svg') || shut(n.parentElement)) continue; var g = document.createRange(); g.selectNodeContents(n); [].forEach.call(g.getClientRects(), add); }
    [].forEach.call(c.querySelectorAll('button, img, [style*="width:31px"], [aria-hidden="true"]:not(svg *)'), function (e) { if (!shut(e)) add(e.getBoundingClientRect()); });   /* 아이콘 동그라미(aria-hidden)도 글자처럼 */
    return v[0] < 1e9 ? v : null;
  }
  /* 글 제목 — 강좌 · 칼럼(맨 위 h1) · Newfact 뉴스(맨 위 기사 제목) · 증시 전망 글 · Hot Issue(맨 위 질문 제목) */
  var BUBBLE = '[style*="padding:16px 18px;border-radius:16px;background:"]';   /* 캐릭터 말풍선(칼럼 등) */
  var ART = '[data-course-title] h1, h2[data-headline]:not([data-edition]), [data-head-title="증시 전망 보기"] > h2:first-child, [data-head-title="Hot Issue"] > h2:first-child';
  /* 주요 인물 발언 목록 · 인물 상세 = 보이는 첫 강조 카드를 펼쳐 둔다(PC, 12-23). 한 번 펼친 카드는 독자가 닫으면 그대로 */
  function openFirst() {
    if (!pc.matches || !document.querySelector('.post-body [data-people-list]')) return;
    var ds = document.querySelectorAll(QSEL.replace(/ > summary.*$/, ''));
    for (var i = 0; i < ds.length; i++) { var d = ds[i]; if (!d.getClientRects().length) continue; if (!d.hasAttribute('data-pcopen')) { d.setAttribute('data-pcopen', '1'); d.open = true; } return; }
  }
  /* 세로 가운데 = 글자 획의 가운데(12-23). 줄 상자 가운데는 글꼴(나눔바른고딕 · Noto · Inter)마다 획보다 1 ~ 4px 위 · 아래라
     앞 요소(버튼 · 아이콘 · 라벨 · 번호 원)와 나란히 두면 어긋나 보인다 — 캔버스로 그 글꼴의 획 위 · 아래 길이를 재서 맞춘다 */
  var CV = document.createElement('canvas').getContext('2d');
  function firstText(root, skip) {
    var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) { if (!n.textContent.trim() || (skip && skip.contains(n)) || n.parentElement.closest('[data-tip], svg, style, script')) continue; return n; }
    return null;
  }
  function glyphMid(n) {   /* 글자 덩어리 첫 줄의 획 가운데(화면 y) — 글자 상자 위 + 맨 앞 글꼴 위 길이 = 기준선 */
    var g = document.createRange(); g.selectNodeContents(n); var r = g.getClientRects()[0]; if (!r || !r.height) return null;
    var cs = getComputedStyle(n.parentElement); CV.font = cs.fontStyle + ' ' + cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
    var m = CV.measureText(n.textContent.trim().slice(0, 12));
    if (!m.actualBoundingBoxAscent) return (r.top + r.bottom) / 2;
    return r.top + m.fontBoundingBoxAscent - (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2;
  }
  function alignTo(e, mid, z) {   /* 요소 e 의 가운데를 mid 에 — 위아래로만 옮김(zoom 안의 길이로) */
    var r = e.getBoundingClientRect(), cs = getComputedStyle(e); if (!r.height || cs.position === 'absolute' || cs.position === 'fixed' || cs.position === 'sticky') return;
    var cur = cs.position === 'relative' ? (parseFloat(cs.top) || 0) : 0;
    var dy = Math.round((cur + (mid - (r.top + r.bottom) / 2) / (z || 1)) * 2) / 2;
    if (Math.abs(dy - cur) >= 0.5) pcMark(e, 'data-pcdy', dy, 'position: relative; top: ' + dy + 'px !important;');
  }
  /* 라벨 · 번호 원 안 글자 = 상자 가운데에 — 위아래 안쪽 여백을 옮겨 나눠(높이 그대로) */
  function chipFix(c) {
    var n = firstText(c); if (!n) return;
    var r = c.getBoundingClientRect(), cs = getComputedStyle(c), mid = glyphMid(n); if (mid == null) return;
    var bt = parseFloat(cs.borderTopWidth) || 0, bb = parseFloat(cs.borderBottomWidth) || 0;
    var d = Math.round((mid - (r.top + bt + r.bottom - bb) / 2) * 2) / 2; if (Math.abs(d) < 1) return;
    var pt = parseFloat(cs.paddingTop) || 0, pb = parseFloat(cs.paddingBottom) || 0, fixed = /(^|;)\s*height\s*:/.test(c.getAttribute('style') || ''), decl;
    if (!fixed && pt - d >= 0 && pb + d >= 0) decl = 'padding-top: ' + (pt - d) + 'px !important; padding-bottom: ' + (pb + d) + 'px !important;';
    else if (fixed) decl = 'box-sizing: border-box !important; height: ' + r.height + 'px !important; padding-top: ' + (pt + Math.max(0, -2 * d)) + 'px !important; padding-bottom: ' + (pb + Math.max(0, 2 * d)) + 'px !important;';
    else return;
    pcMark(c, 'data-pcin', String(d) + (fixed ? 'f' + r.height : 'p' + pt + '-' + pb), decl);
  }
  function chipLike(e, cs) {   /* 라벨 · 알약 · 번호 원 = 짧은 글자 + 바탕색이나 테두리 + 둥근 모서리, 작은 상자 */
    if (!/^(inline-block|inline-flex|flex|block)$/.test(cs.display) || parseFloat(cs.borderTopLeftRadius) < 3) return false;
    var t = e.textContent.trim(); if (!t || t.length > 8 || e.querySelector('div, p, li')) return false;
    var r = e.getBoundingClientRect(); if (!r.width || r.height > 48 || r.width > 140) return false;
    var bg = cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && !/^rgb\(255, 255, 255\)$/.test(cs.backgroundColor);
    var bd = parseFloat(cs.borderTopWidth) >= 1 && cs.borderTopStyle !== 'none';
    return bg || bd;
  }
  function leadLike(e, cs) {   /* 글자 앞 요소 = 버튼 · 아이콘(글자 없는 svg · 그림 틀) · 라벨 */
    var r = e.getBoundingClientRect(); if (!r.width || r.height > 48 || r.width > 140) return false;
    if (/^(BUTTON)$/.test(e.tagName) || e.classList.contains('pr-back')) return true;
    if (!e.textContent.trim() && (/^(svg|IMG)$/i.test(e.tagName) || e.querySelector('svg, img'))) return true;
    return chipLike(e, cs);
  }
  /* 앞 요소 → 바로 뒤 글자(같은 줄) 짝을 모두 찾아 앞 요소를 글자 획 가운데에 */
  function alignLeads() {
    var pairs = [];
    [].forEach.call(document.querySelectorAll('.pr-sticky *, .post-body *'), function (e) {
      if (e.closest('svg, [data-scroll-x], [data-lscroll], [data-chart-top], .rt-tabs-wrap') && !/^svg$/i.test(e.tagName) || e.parentElement.closest('svg')) return;
      if (e.hasAttribute('data-pcz') || e.closest('[data-pcz]') !== null && e.closest('[data-pcz]') !== e) return;   /* 제목 아이콘 = 위에서 맞춤 */
      var cs = getComputedStyle(e); if (!leadLike(e, cs)) return;
      var f = e.nextSibling; while (f && (f.nodeType === 8 || (f.nodeType === 3 && !f.textContent.trim()) || (f.nodeType === 1 && !f.textContent.trim()))) f = f.nextSibling;
      if (!f) return;
      var n = f.nodeType === 3 ? f : firstText(f); if (!n) return;
      if (f.nodeType === 1 && leadLike(f, getComputedStyle(f)) && !chipLike(e, cs)) return;   /* 버튼 · 아이콘 뒤가 또 라벨이면 라벨 쪽에서 */
      var g = document.createRange(); g.selectNodeContents(n); var lr = g.getClientRects()[0], r = e.getBoundingClientRect();
      if (!lr || lr.left < r.right - 2 || lr.left - r.right > 48 || lr.bottom < r.top || lr.top > r.bottom) return;   /* 같은 줄 오른쪽 */
      var mid = glyphMid(n); if (mid != null) pairs.push([e, mid]);
    });
    pairs.forEach(function (p) { alignTo(p[0], p[1], 1); });
  }
  function fsDo() {
    openFirst();
    fsUndo();
    if (!pc.matches) return;
    var todo = [], cards = [], pb = document.querySelector('.post-body'), bw = pb ? pb.getBoundingClientRect().width : 0;
    /* 그래프 제목 = 앞에 ※ 표시(design_kit CHART_MARK)가 붙은 줄 — 18 굵게, ※ 는 16(12-23) */
    var gtitles = [], secH2 = [];
    [].forEach.call(document.querySelectorAll('.post-body span'), function (m) { if (!m.children.length && m.textContent.trim() === '※' && m.parentElement) gtitles.push(m.parentElement); });
    [].forEach.call(document.querySelectorAll('.post-body *'), function (e) {
      if (e.closest('svg') || /^(SCRIPT|STYLE)$/.test(e.tagName)) return;
      var cs = getComputedStyle(e);
      if (isCard(e, cs, bw)) cards.push([e, cs]);
      var t = ''; for (var n = e.firstChild; n; n = n.nextSibling) if (n.nodeType === 3) t += n.textContent;
      t = t.trim(); if (!t) return;
      var q = e.closest(QSEL);   /* 강조 카드 질문 글자(질문 크기 그대로인 것) = CSS 가 정한다(닫힘 18 · 열림 20) */
      if (q && (e === q || getComputedStyle(e).fontSize === getComputedStyle(q).fontSize)) return;
      var s = parseFloat(cs.fontSize), w = parseInt(cs.fontWeight, 10) || 400, lh = parseFloat(cs.lineHeight);
      if (s >= 18 && e.closest(ART)) { todo.push([e, s, 32, lh, false, true]); return; }
      if (e.closest(BUBBLE)) { todo.push([e, s, 21, lh, false]); return; }   /* 캐릭터 말풍선 글 = 21 */
      if (gtitles.some(function (g) { return g.contains(e); })) { todo.push([e, s, t === '※' ? 16 : 18, lh, t !== '※']); return; }   /* 글 제목(강좌 · 뉴스 · 칼럼 · 증시 전망 · Hot Issue) = 32 · Noto Sans KR 900(나눔바른고딕은 700까지), 행간은 같은 비율 */
      if (!s || s >= 20) return;
      var to = s === 16 ? 18 : s + 1, bold = false;   /* 본문 글자(16) = 18(12-23), 그 밖 = 한 단계 */
      if (s === 16 && w >= 500 && t.length <= 40 && /[가-힣A-Za-z]/.test(t) && !e.closest('button, a, [role="tab"], .rt-tabs')) { var b = blockOf(e); if (b && b.textContent.trim() === e.textContent.trim()) { to = 18; bold = true; } }
      var h2 = e.closest('h2');
      if (h2 && s >= 18) { to = 26; if (secH2.indexOf(h2) < 0) secH2.push(h2); }   /* 본문 소제목(구획 제목 · 시황 머리글 · 아이콘 + 제목, 22 꼴) = 26(12-23) */
      else if (e.closest('h2, [data-sub], [data-tl-title]')) to += 2;   /* 맨 위 기사 제목 · 구획 · 카드 제목 · 아이콘 소제목 = 두 단계 더 */
      todo.push([e, s, to, lh, bold]);
    });
    cards = cards.filter(function (c) { return !cards.some(function (o) { return o[0] !== c[0] && o[0].contains(c[0]); }); });   /* 맨 바깥 카드만 */
    todo.forEach(function (x) {
      pcMark(x[0], 'data-pcfs', x[2], 'font-size: ' + x[2] + 'px !important;');
      if (x[3]) { var l = Math.round(x[3] * x[2] / x[1] * 2) / 2; pcMark(x[0], 'data-pclh', l, 'line-height: ' + l + 'px !important;'); }
      if (x[4]) pcMark(x[0], 'data-pcb', '1', 'font-weight: 700 !important;');
      if (x[5]) pcMark(x[0], 'data-pcw', '900', 'font-weight: 900 !important; letter-spacing: -0.5px !important;');
    });
    /* 증감 삼각형(data-tri) = 옆 숫자 글자의 71.4%(design_kit TRI_RATIO, 12-23) — 숫자 · 삼각형을 키운 단계가 달라 비율이 깨지지 않게, 숫자 크기를 정한 뒤 다시 맞춘다 */
    [].forEach.call(document.querySelectorAll('.post-body [data-tri]'), function (e) {
      if (e.closest('svg') || !e.parentElement) return;
      var ps = parseFloat(getComputedStyle(e.parentElement).fontSize); if (!ps) return;
      var px = Math.round(ps * 0.714 * 2) / 2;
      pcMark(e, 'data-pcfs', px, 'font-size: ' + px + 'px !important;');
      pcMark(e, 'data-pclh', '1', 'line-height: 1 !important;');
    });
    /* 아이콘 + 제목(맨 위 기사 제목 · 구획 · 카드 제목 · 아이콘 소제목) = 제목을 두 단계 키운 만큼 아이콘도 20% 크게 — 글자 없는 맨 바깥 아이콘 틀(svg · img 를 품은 것)에 zoom, 안의 그림까지 같은 비율 */
    var icons = [];
    [].forEach.call(document.querySelectorAll('.post-body h2, .post-body [data-sub], .post-body [data-tl-title]'), function (t) {
      if (t.hasAttribute('data-tl-title')) {   /* 타임라인 제목(News Timeline 등) = 아이콘이 왼쪽 세로줄에 따로 — 줄 안 아이콘만 */
        var rail = t.parentElement && t.parentElement.previousElementSibling, rs = rail && rail.querySelector('svg');
        if (rs && !rail.textContent.trim()) { pcMark(rs.parentElement, 'data-pcz', '1', 'zoom: 1.2; margin-top: 0 !important; margin-bottom: 0 !important; top: 0 !important; vertical-align: middle !important;'); icons.push([rs.parentElement, t]); }
        return;
      }
      var ic = [].filter.call(t.querySelectorAll('*'), function (e) { return !e.closest('[data-tip]') && !e.textContent.trim() && (/^(svg|IMG)$/.test(e.tagName) || e.querySelector('svg, img')) && !(e.parentElement && e.parentElement.closest('svg')); });
      var z = t.matches('[data-head-title="Hot Issue"] > h2:first-child, [data-head-title="증시 전망 보기"] > h2:first-child') ? 1.584 : t.matches(ART) || secH2.indexOf(t) >= 0 || (t.tagName === 'H2' && parseFloat(getComputedStyle(t).fontSize) >= 24) ? 1.44 : 1.2;   /* Hot Issue · 증시 전망 맨 위 제목 아이콘 = 10% 더(12-23) */   /* 글 제목 · 26 소제목 = 아이콘 20% 더 */   /* 증시 전망 글 제목 = 글자를 24 로 키운 만큼 아이콘 · 티커 로고 20% 더 */
      ic.filter(function (e) { return !ic.some(function (o) { return o !== e && o.contains(e); }); }).forEach(function (e) {
        pcMark(e, 'data-pcz', z === 1.2 ? '1' : z === 1.44 ? '2' : '3', 'zoom: ' + z + '; margin-top: 0 !important; margin-bottom: 0 !important; top: 0 !important; vertical-align: middle !important;');
        icons.push([e, t, z]);
      });
    });
    /* 작은 제목(본문 크기 제목 → 18 굵게, data-pcb) 앞 아이콘도 같은 유형 — 제목 안 맨 앞 아이콘 또는 제목 바로 앞 아이콘(증시 전망 목록 질문 등) */
    function iconish(e) { if (!e || e.textContent.trim() || e.hasAttribute('data-pcz')) return false; if (!(/^(svg|IMG)$/i.test(e.tagName) || e.querySelector('svg, img'))) return false; var r = e.getBoundingClientRect(); return r.width > 0 && r.width <= 40 && r.height <= 40; }
    [].forEach.call(document.querySelectorAll('.post-body [data-pcb], .post-body [data-pcfs]'), function (t) {
      if (t.closest('h2, [data-sub], [data-tl-title]') || t.closest('[data-row-link]') === t) return;
      if (!t.hasAttribute('data-pcb') && +getComputedStyle(t).fontWeight < 600) return;
      var e = null, f = t.firstElementChild;
      if (f && iconish(f) && !(f.previousSibling && f.previousSibling.nodeType === 3 && f.previousSibling.textContent.trim())) e = f;
      for (var a = t, i = 0; !e && a && i < 2; a = a.parentElement, i++) if (iconish(a.previousElementSibling)) e = a.previousElementSibling;
      if (!e) return;
      pcMark(e, 'data-pcz', '1', 'zoom: 1.2; margin-top: 0 !important; margin-bottom: 0 !important; top: 0 !important; vertical-align: middle !important;');
      icons.push([e, t]);
    });
    /* 제목 = 아이콘 기준 세로 가운데(12-23) — 제목 첫 줄의 가운데에 아이콘 가운데를 맞춘다(아래에 날짜 줄이 붙은 제목 · 두 줄 제목도 첫 줄 기준). 아이콘을 위아래로만 옮긴다 */
    icons.forEach(function (x) {
      var e = x[0], n = firstText(x[1], e), mid = n && glyphMid(n);
      if (mid != null) alignTo(e, mid, x[2] || 1.2);
    });
    /* 카드 안쪽 여백 = 강조 카드 기준(위 · 아래 18 · 왼쪽 24 · 오른쪽 18). 여백 0 인 줄 목록 카드(줄마다 여백 — 기록으로 본 한 주 등)는
       글자가 카드 가장자리에서 강조 카드와 같은 거리(왼 25 · 오 19 · 위아래 21)에 오도록 모자란 만큼만 더한다 */
    var TV = 21, BV = 21;   /* 강조 카드(닫힘)에서 잰 글자 위 · 아래 거리 */
    cards.forEach(function (c) {
      var e = c[0], cs = c[1];
      if (parseFloat(cs.paddingLeft) > 0) { pcMark(e, 'data-pccard', '1', 'padding: 18px 18px 18px 24px !important;'); return; }
      if ([].some.call(e.querySelectorAll('svg'), function (g) { var vb = g.viewBox && g.viewBox.baseVal; return (vb && vb.width > 40) || g.getBoundingClientRect().width > 40; }) || e.querySelector('canvas, [data-chart-top], [data-range-gauge], [data-lscroll], [data-scroll-x]') || e.closest('[data-in-card]') || /max-content/.test(e.getAttribute('style') || '')) return;   /* 그래프 상자 · 카드 안 흰 상자 · 가로 넘김 표 = 그대로 */
      var v = inset(e); if (!v) return;
      var pl = Math.max(0, Math.round(25 - v[0])), pr = Math.max(0, Math.round(19 - v[1])), pt = Math.max(0, Math.round(TV - v[2])), pbm = Math.max(0, Math.round(BV - v[3]));
      pcMark(e, 'data-pcpad', [pt, pr, pbm, pl].join('-'), 'padding: ' + pt + 'px ' + pr + 'px ' + pbm + 'px ' + pl + 'px !important;');
    });
    /* 그래프 안쪽 여백 = 카드 기준(위 · 아래 18 · 왼쪽 24 · 오른쪽 18, 12-23) — 그래프(넓은 svg · 막대 · 선 그래프)를 품은 가장 안쪽 테두리 상자.
       상자 안에 안쪽 여백을 가진 감싸개 하나만 있으면(dk 그래프 `padding:10px 12px 0`) 둘을 더해 기준이 되게 */
    var charts = [].filter.call(document.querySelectorAll('.post-body svg, .post-body [data-scroll-x], .post-body [data-lscroll], .post-body [data-chart-top]'), function (g) {
      if (g.tagName.toLowerCase() !== 'svg') return true; var vb = g.viewBox && g.viewBox.baseVal; return !g.parentElement.closest('svg') && ((vb && vb.width > 60) || (+g.getAttribute('width') || 0) > 60);
    });
    var boxes = [];
    charts.forEach(function (g) {
      for (var b = g.parentElement; b && b !== pb; b = b.parentElement) { var cs = getComputedStyle(b); if (parseFloat(cs.borderTopWidth) >= 1 && cs.borderTopStyle !== 'none' && parseFloat(cs.borderTopLeftRadius) >= 6) { if (boxes.indexOf(b) < 0) boxes.push(b); return; } }
    });
    boxes.forEach(function (b) {
      if (b.hasAttribute('data-pccard') || b.hasAttribute('data-pcpad')) return;
      var kids = [].filter.call(b.children, function (k) { return !/^(STYLE|SCRIPT)$/.test(k.tagName); }), w = [0, 0, 0, 0];
      if (kids.length === 1) { var ks = getComputedStyle(kids[0]); w = [parseFloat(ks.paddingTop), parseFloat(ks.paddingRight), parseFloat(ks.paddingBottom), parseFloat(ks.paddingLeft)]; }
      var v = [18, 18, 18, 24].map(function (t, i) { return Math.max(0, Math.round(t - w[i])); });
      pcMark(b, 'data-pcpad', v.join('-'), 'padding: ' + v.join('px ') + 'px !important;');
    });
    /* 폰 폭으로 그린 선 그래프(가로 넘김 안 svg, 폭 고정)가 PC 칸보다 좁으면 가로로만 늘려 칸을 채운다 — 가로 좌표만 비율로 곱해 점 · 글자 모양은 그대로 */
    [].forEach.call(document.querySelectorAll('.post-body [data-lscroll] svg[viewBox], .post-body [data-scroll-x] svg[viewBox]'), function (g) {
      var sc = g.closest('[data-lscroll], [data-scroll-x]'), W = +g.getAttribute('width'), C = sc.clientWidth;
      if (!W || !C || C <= W + 1 || g.parentElement.closest('svg') || g.querySelector('[transform]')) return;
      var f = C / W, vb = g.getAttribute('viewBox').split(/[\s,]+/).map(Number);
      function X(v) { return String(Math.round(parseFloat(v) * f * 10) / 10); }
      pcAttr(g, 'width', String(Math.round(C))); vb[2] = vb[2] * f; vb[0] = vb[0] * f; pcAttr(g, 'viewBox', vb.join(' '));
      [].forEach.call(g.querySelectorAll('*'), function (e) {
        ['x', 'x1', 'x2', 'cx', 'width'].forEach(function (k) { if (e.hasAttribute(k) && !/%/.test(e.getAttribute(k)) && !(k === 'width' && e.tagName.toLowerCase() !== 'rect')) pcAttr(e, k, e.getAttribute(k).split(/[\s,]+/).map(X).join(' ')); });
        if (e.hasAttribute('points')) pcAttr(e, 'points', e.getAttribute('points').trim().split(/[\s,]+/).map(function (v, i) { return i % 2 ? v : X(v); }).join(' '));
        if (e.tagName.toLowerCase() === 'path' && e.hasAttribute('d')) {
          var out = '', cmd = '', idx = 0;
          e.getAttribute('d').replace(/([MmLlHhVvCcSsQqTtAaZz])|(-?\d*\.?\d+(?:e-?\d+)?)/g, function (m, c, n) {
            if (c) { cmd = c; idx = 0; out += c; return; }
            var u = cmd.toUpperCase(), isX;
            if (u === 'H') isX = true; else if (u === 'V') isX = false;
            else if (u === 'A') { var k = idx % 7; isX = k === 0 || k === 5; } else isX = idx % 2 === 0;
            idx++; out += (out && !/[A-Za-z]$/.test(out) ? ',' : '') + (isX ? X(n) : n);
          });
          pcAttr(e, 'd', out);
          if (e.style.getPropertyValue('--len')) { var L = Math.ceil(e.getTotalLength()); FS.push([e, 'style', e.getAttribute('style')]); e.style.setProperty('--len', L); e.style.setProperty('--off', L); }
        }
      });
    });
    /* 라벨 안 글자 가운데 → 앞 요소 · 뒤 글자 가운데(12-23) */
    [].forEach.call(document.querySelectorAll('.pr-sticky *, .post-body *'), function (e) { if (e.closest('svg')) return; var cs = getComputedStyle(e); if (chipLike(e, cs) && !e.hasAttribute('data-pcz')) chipFix(e); });
    alignLeads();
    fsOn = true;
  }
  function fsLater() { clearTimeout(fsT); fsT = setTimeout(fsDo, 80); }
  var pbody = document.querySelector('.post-body');
  if (pbody) {
    fsDo(); window.addEventListener('load', fsLater);
    if (document.fonts) { document.fonts.ready.then(fsLater); document.fonts.addEventListener('loadingdone', fsLater); }   /* 웹 글꼴(Noto 등)이 늦게 오면 글자 획 위치가 바뀌어 다시 잰다 */
    document.addEventListener('click', function () { setTimeout(openFirst, 150); });   /* 인물을 고르면(인물 상세) 그 화면의 첫 강조 카드 */
    window.addEventListener('hashchange', function () { setTimeout(openFirst, 150); });
    document.addEventListener('click', function (e) { if (pc.matches && e.target.closest && e.target.closest('.rt-tab, [role="tab"], summary')) fsLater(); });   /* 탭 · 펼침 = 숨었던 카드도 잰다 */
    (pc.addEventListener ? pc.addEventListener('change', fsDo) : pc.addListener(fsDo));
    if (window.MutationObserver) new MutationObserver(function (ms) { if (fsOn || pc.matches) for (var i = 0; i < ms.length; i++) if (ms[i].addedNodes.length || ms[i].removedNodes.length) { fsLater(); return; } }).observe(pbody, { childList: true, subtree: true });
  }
  if (!menu || !document.body.classList.contains('has-bar')) return;
  var me = menu.querySelector('.menu-me'), right = document.querySelector('.navbar .nav-right'), mark = document.createComment('menu-me');
  var meIcons = ['.menu-alert', '.menu-set', '.menu-out'].map(function (s) { return menu.querySelector(s); }).filter(Boolean);   /* 알림 · 설정 · 로그아웃 */
  if (me) me.parentNode.insertBefore(mark, me);
  var menuMark = document.createComment('menu');
  menu.parentNode.insertBefore(menuMark, menu);
  /* 홈 시황 배너 + 뉴스 띠 = PC 격자에서 한 칸 — 감싸기(.pc-hero), 900 이하로 돌아오면 풀어 원래 자리(폰 · 태블릿 규칙이 `.home-cards > .cm-wide` 를 쓴다) */
  var hc = document.querySelector('.home-cards'), cw = document.getElementById('cm-banner'), eb = document.getElementById('event-banner'), hero = cw && cw.closest('.pc-hero');   /* PC 로 열면 배너 바로 뒤 스크립트(alphaflow-home.html)가 먼저 감싸 둔다 */
  function heroPlace() {
    if (!hc || !cw || cw.parentNode !== hc && !hero) return;
    if (pc.matches) {
      if (!hero) { hero = document.createElement('div'); hero.className = 'pc-hero'; }
      if (hero.parentNode !== hc) { hc.insertBefore(hero, cw); hero.appendChild(cw); if (eb && eb.parentNode === hc) hero.appendChild(eb); }
    } else if (hero && hero.parentNode === hc) { hc.insertBefore(cw, hero); if (eb && eb.parentNode === hero) hc.insertBefore(eb, hero); hc.removeChild(hero); }
  }
  /* 공유 버튼 = PC 상세 화면은 모두 제목 줄 오른쪽(12-23 결정). 종목 페이지는 테마가 회색 기준 상자 끝으로 옮겨 두므로 PC 에서만 제목 줄로 되돌리고,
     900 이하로 돌아오면 다시 상자 끝(폰 · 태블릿 그대로). 적용 때: 테마 `종목 페이지 공유 버튼 = 제목 아래 회색 기준 상자 오른쪽` 블록에 PC 조건 */
  var stamp = document.querySelector('.post-body [data-report-stamp].has-share'), tmeta = document.querySelector('.post-title .post-title-meta');
  var tshare = stamp && stamp.querySelector('.title-share');
  function sharePlace() {
    if (!tshare || !tmeta) return;
    if (pc.matches) { if (tshare.parentNode !== tmeta) { tmeta.appendChild(tshare); stamp.classList.remove('has-share'); } }
    else if (tshare.parentNode !== stamp) { stamp.appendChild(tshare); stamp.classList.add('has-share'); }
  }
  function place() {
    heroPlace();
    sharePlace();
    /* 메뉴 = PC 는 고정 머리 줄 밖(body)으로 꺼내 페이지와 함께 스크롤, 폰 · 태블릿은 원래 자리 */
    if (pc.matches) { if (menu.parentNode !== document.body) document.body.appendChild(menu); }
    else if (menuMark.parentNode && menuMark.parentNode !== document.body && !document.body.classList.contains('detail-nav')) menuMark.parentNode.insertBefore(menu, menuMark.nextSibling);
    /* 로그인 · 알림 · 설정 · 로그아웃 = PC 는 머리 줄 맨 오른쪽, 폰 · 태블릿은 서랍 맨 위(원래 자리) */
    if (me && right) [me].concat(meIcons).reduce(function (prev, el) { if (pc.matches) right.appendChild(el); else if (mark.parentNode) mark.parentNode.insertBefore(el, prev.nextSibling); return el; }, mark);
    /* 폰 · 태블릿에서 연 서랍을 연 채로 PC 폭으로 넓히면 닫는다(화면 잠금이 남지 않게) */
    if (pc.matches && menu.classList.contains('is-open')) { var c = menu.querySelector('.nav-close'); if (c) c.click(); }
  }
  (pc.addEventListener ? pc.addEventListener('change', place) : pc.addListener(place));
  place();
  /* 세로 스크롤바 폭(--sbw) — 100vw 에 스크롤바가 들어가 메뉴 · 본문 덩어리가 반 칸 밀리지 않게 */
  function sbw() { document.documentElement.style.setProperty('--sbw', (window.innerWidth - document.documentElement.clientWidth) + 'px'); }
  sbw(); window.addEventListener('resize', sbw); window.addEventListener('load', sbw);
  /* 고정 제목 줄 높이(--pc-pr-h) — 탭 줄이 붙는 자리 = 제목 줄 밑 + 20(CSS) */
  function prh() { var p = document.querySelector('.pr-sticky'); if (p) document.documentElement.style.setProperty('--pc-pr-h', Math.round(p.getBoundingClientRect().height) + 'px'); }
  prh(); window.addEventListener('resize', prh); window.addEventListener('load', prh);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { setTimeout(start, 0); });
  else setTimeout(start, 0);
})();
