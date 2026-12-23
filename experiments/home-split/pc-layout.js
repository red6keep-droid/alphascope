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
     구획 제목(h2 — 맨 위 기사 제목 h2[data-headline] 제외 · 카드 제목 `한눈에 보기` 포함)과 아이콘 소제목([data-sub]) = 위에서 두 단계 더 · 그 앞 아이콘 20% 크게(12-23).
     행간은 같은 비율로. 글 속 글자 크기가 인라인 · 테마 규칙에 흩어져 있어 CSS 대신 잰 값으로 바꾸고, 본문이 바뀌면(탭 · 목록 불러오기) 되돌린 뒤 다시 잰다.
     카드 안쪽 여백 = 강조 카드 기준(위 · 아래 18 · 왼쪽 24 · 오른쪽 18, 12-23): 테두리나 색 바탕 + 둥근 모서리가 있고 본문 폭 절반 이상인 맨 바깥 카드(안쪽 여백이 있는 것). 버튼 · 기준 안내 줄 · 여백 0 인 줄 목록 카드는 그대로 */
  var FS = [], fsT = 0, fsOn = false, QSEL = '.post-body div[style*="border-radius:10px;padding:18px 14px"] > details > summary > span > span:first-child';
  function put(e, k, v) { var st = e.style; FS.push([e, k, st.getPropertyValue(k), st.getPropertyPriority(k)]); st.setProperty(k, v, 'important'); }
  function fsUndo() { for (var i = FS.length - 1; i >= 0; i--) FS[i][0].style.setProperty(FS[i][1], FS[i][2], FS[i][3]); FS = []; fsOn = false; }
  function blockOf(e) { while (e && e.parentElement && /^inline/.test(getComputedStyle(e).display)) e = e.parentElement; return e; }
  function isCard(e, cs, bw) {
    if (/^(BUTTON|A|SUMMARY|IMG|FIGURE|TABLE|TR|TD|TH|LI|UL)$/.test(e.tagName) || e.closest('svg, button, [data-report-stamp], .rt-tabs-wrap')) return false;
    if (parseFloat(cs.borderTopLeftRadius) < 6 || e.getBoundingClientRect().width < bw / 2) return false;
    var bd = parseFloat(cs.borderTopWidth) >= 1 && cs.borderTopStyle !== 'none' && !/rgba\(.*, 0\)$/.test(cs.borderTopColor);
    var bg = cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && !/^rgb\(255, 255, 255\)$/.test(cs.backgroundColor);
    return (bd || bg) && parseFloat(cs.paddingLeft) > 0;
  }
  function fsDo() {
    fsUndo();
    if (!pc.matches) return;
    var todo = [], cards = [], pb = document.querySelector('.post-body'), bw = pb ? pb.getBoundingClientRect().width : 0;
    [].forEach.call(document.querySelectorAll('.post-body *'), function (e) {
      if (e.closest('svg') || /^(SCRIPT|STYLE)$/.test(e.tagName)) return;
      var cs = getComputedStyle(e);
      if (isCard(e, cs, bw)) cards.push(e);
      var t = ''; for (var n = e.firstChild; n; n = n.nextSibling) if (n.nodeType === 3) t += n.textContent;
      t = t.trim(); if (!t) return;
      var q = e.closest(QSEL);   /* 강조 카드 질문 글자(질문 크기 그대로인 것) = CSS 가 정한다(닫힘 18 · 열림 20) */
      if (q && (e === q || getComputedStyle(e).fontSize === getComputedStyle(q).fontSize)) return;
      var s = parseFloat(cs.fontSize), w = parseInt(cs.fontWeight, 10) || 400, lh = parseFloat(cs.lineHeight);
      if (!s || s >= 20) return;
      var to = s + 1, bold = false;
      if (s === 16 && w >= 500 && t.length <= 40 && /[가-힣A-Za-z]/.test(t) && !e.closest('button, a, [role="tab"], .rt-tabs')) { var b = blockOf(e); if (b && b.textContent.trim() === e.textContent.trim()) { to = 18; bold = true; } }
      if (e.closest('h2:not([data-headline]), [data-sub]')) to += 2;   /* 구획 · 카드 제목 · 아이콘 소제목 = 두 단계 더 */
      todo.push([e, s, to, lh, bold]);
    });
    cards = cards.filter(function (c) { return !cards.some(function (o) { return o !== c && o.contains(c); }); });   /* 맨 바깥 카드만 */
    todo.forEach(function (x) {
      put(x[0], 'font-size', x[2] + 'px');
      if (x[3]) put(x[0], 'line-height', Math.round(x[3] * x[2] / x[1] * 2) / 2 + 'px');
      if (x[4]) put(x[0], 'font-weight', '700');
    });
    /* 아이콘 + 제목(구획 · 카드 제목 · 아이콘 소제목) = 제목을 두 단계 키운 만큼 아이콘도 20% 크게 — 글자 없는 맨 바깥 아이콘 틀(svg · img 를 품은 것)에 zoom, 안의 그림까지 같은 비율 */
    [].forEach.call(document.querySelectorAll('.post-body h2:not([data-headline]), .post-body [data-sub]'), function (t) {
      var ic = [].filter.call(t.querySelectorAll('*'), function (e) { return !e.closest('[data-tip]') && !e.textContent.trim() && (/^(svg|IMG)$/.test(e.tagName) || e.querySelector('svg, img')) && !(e.parentElement && e.parentElement.closest('svg')); });
      ic.filter(function (e) { return !ic.some(function (o) { return o !== e && o.contains(e); }); }).forEach(function (e) { put(e, 'zoom', '1.2'); });
    });
    cards.forEach(function (c) { put(c, 'padding-top', '18px'); put(c, 'padding-bottom', '18px'); put(c, 'padding-left', '24px'); put(c, 'padding-right', '18px'); });
    fsOn = true;
  }
  function fsLater() { clearTimeout(fsT); fsT = setTimeout(fsDo, 80); }
  var pbody = document.querySelector('.post-body');
  if (pbody) {
    fsDo(); window.addEventListener('load', fsLater);
    (pc.addEventListener ? pc.addEventListener('change', fsDo) : pc.addListener(fsDo));
    if (window.MutationObserver) new MutationObserver(function (ms) { if (fsOn || pc.matches) for (var i = 0; i < ms.length; i++) if (ms[i].addedNodes.length || ms[i].removedNodes.length) { fsLater(); return; } }).observe(pbody, { childList: true, subtree: true });
  }
  if (!menu || !document.body.classList.contains('has-bar')) return;
  var me = menu.querySelector('.menu-me'), right = document.querySelector('.navbar .nav-right'), mark = document.createComment('menu-me');
  if (me) me.parentNode.insertBefore(mark, me);
  /* 홈 시황 배너 + 뉴스 띠 = PC 격자에서 한 칸 — 감싸기(.pc-hero), 900 이하로 돌아오면 풀어 원래 자리(폰 · 태블릿 규칙이 `.home-cards > .cm-wide` 를 쓴다) */
  var hc = document.querySelector('.home-cards'), cw = document.getElementById('cm-banner'), eb = document.getElementById('event-banner'), hero = null;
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
    /* 로그인 = PC 는 머리 줄 맨 오른쪽, 폰 · 태블릿은 서랍 맨 위(원래 자리) */
    if (me && right) { if (pc.matches) right.appendChild(me); else if (mark.parentNode) mark.parentNode.insertBefore(me, mark.nextSibling); }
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
