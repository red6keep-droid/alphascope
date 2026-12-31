/* 브라우저가 그리는 고정 페이지의 공용 조각 — window.NFKit(K). 쓰는 곳 = MY(my_page.js · my_report.js) · 모의투자 순위(invest_open.js) · 보유 종목 화면 한 벌(hold_kit.js).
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
  var CDN = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@', PAGES = K.pages || 'https://alpha-scope.pages.dev/';
  X.bases = function (br, local) {   /* 공개 브랜치 파일의 주소 앞부분 목록 → Promise. 자료 번호는 원본(GitHub, 5분 캐시)에서 먼저 — 배달망은 비운 뒤에도 옛 번호를 다시 붙잡는 일이 있다. 큰 파일은 번호가 붙은 배달망 주소로 */
    return local ? Promise.resolve([local]) : X.getJ(['https://raw.githubusercontent.com/red6keep-droid/alphascope/' + br + '/version.json', CDN + br + '/version.json']).then(function (v) { return [CDN + v.commit + '/', CDN + br + '/']; }, function () { return [CDN + br + '/']; });
  };
  X.quotes = function () {   /* 종목 목록 · 종목 파일 받기 — {L {us, kr} 받은 목록, once 한 번만 받기, forget 받은 것 잊기, file 파일 하나, list 시장 목록, closeDay 종가 날짜 글} */
    var L = { us: null, kr: null }, busy = {};
    function once(k, f) { return busy[k] || (busy[k] = f().catch(function (e) { delete busy[k]; throw e; })); }
    function file(m, f) { return X.getJ([PAGES + m + '/' + f].concat(K.pages ? [] : [CDN + 'quick-' + m + '/' + m + '/' + f])); }
    function list(m) {
      return once('L' + m, function () { return file(m, '_lists.json').then(function (d) { var by = {}, etf = {}; (d.etf || []).forEach(function (r) { etf[r.t] = 1; }); (d.rows || []).concat(d.etf || []).forEach(function (r) { by[r.t] = r; }); L[m] = { d: d.d, by: by, etf: etf }; return L[m]; }); });
    }
    function closeDay(m, at) { var d = at || (L[m] || {}).d; if (!d) return ''; var t = new Date(d + 'T00:00:00Z'); if (m === 'us') t.setUTCDate(t.getUTCDate() + 1); return X.md(t.toISOString().slice(0, 10)) + ' 종가'; }   // 한국 날짜 — 미국 장은 다음 날 새벽에 끝남(design_kit.kst_close_day)
    return { L: L, once: once, forget: function (k) { delete busy[k]; }, file: file, list: list, closeDay: closeDay };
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
  X.until = function (f, n) {   /* f() 가 값을 줄 때까지 0.2초마다 n 번(기본 10초) — 테마 · 댓글 코드가 늦게 뜨는 것을 기다릴 때 */
    return new Promise(function (ok, no) { (function go(i) { var v = f(); if (v) return ok(v); if (i <= 0) return no(new Error('late')); setTimeout(function () { go(i - 1); }, 200); })(n || 50); });
  };
  X.today = function () {   /* 한국 날짜 */ return new Date(Date.now() + 324e5).toISOString().slice(0, 10); };
  X.qty = function (q) {   /* 수량 — 소수 여섯 자리까지 */ return (+q).toLocaleString('en-US', { maximumFractionDigits: 6 }); };
  X.r1 = function (v) {   /* 소수 한 자리로 */ return Math.round(v * 10) / 10; };
  X.flag = function (k) {   /* 이 브라우저에 켜 둔 표시인가 */ try { return localStorage.getItem(k) === '1'; } catch (e) { return false; } };
  X.tip = function (t) {   /* ? 안내 */ return K.tip.split('%T%').join(X.esc(t)); };
  X.small = function (t, st) {   /* 작은 회색 안내 줄 */ return '<p style="font-size:14px;line-height:22px;color:' + NOTE + ';margin:0 0 6px;padding-left:6px;word-break:keep-all;' + (st || '') + '">' + t + '</p>'; };
  /* 빈 화면([data-blank]) = 화면 한가운데 — 위에 놓인 탭 줄 · 카드 높이가 화면마다 달라 자리를 재서 맞춘다. 위 카드가 화면 가운데를 넘게 차지하면 카드와 하단 메뉴 사이의 가운데, 그 자리도 모자라면 위아래 44. 바로 뒤에 [data-blank-foot] 칸이 있으면 그 칸까지 한 화면에 들어오게 그만큼 줄인다 */
  function midBlank() {
    var D = document, H = window.innerHeight, bar = D.querySelector('.as-tabbar'), nav = bar && getComputedStyle(bar).position === 'fixed' ? bar.offsetHeight : 0;
    [].forEach.call(D.querySelectorAll('[data-blank]'), function (b) {
      if (!b.offsetParent || !b.firstElementChild) return;   // 닫힌 탭 = 열릴 때 다시 잰다
      var top = b.getBoundingClientRect().top + window.pageYOffset, n = b.lastElementChild.getBoundingClientRect().bottom - b.firstElementChild.getBoundingClientRect().top;
      var ft = b.nextElementSibling, foot = ft && ft.hasAttribute('data-blank-foot') ? ft.offsetHeight : 0;
      var h = foot ? 0 : H - 2 * top; if (h < n + 40) h = H - nav - top - foot; if (h < n + 40) h = n + 88;
      h = Math.round(h) + 'px'; if (b.style.minHeight !== h) b.style.minHeight = h;
    });
  }
  if (!window.NFMidBlank) {
    window.NFMidBlank = midBlank;
    var midAt = 0, midSoon = function () { if (!midAt) midAt = requestAnimationFrame(function () { midAt = 0; midBlank(); }); };
    window.addEventListener('resize', midSoon); window.addEventListener('load', midSoon);
    new MutationObserver(midSoon).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'class', 'aria-selected'] });
  }
  X.retry = function (t) {   /* 불러오지 못한 화면 — 빈 화면과 다르게 캐릭터 없이 한 줄 + 다시 불러오기(가이드라인 2절 12번). 문단 안에도 들어가게 span */ return '<span data-blank style="display:flex;flex-direction:column;justify-content:center;align-items:center;min-height:calc(100svh - 280px);padding:0 6px;text-align:center;word-break:keep-all;"><span style="display:block;font-size:16px;line-height:24px;color:#111;">' + t + '</span><button type="button" onclick="location.reload()" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;margin:12px 0 0;padding:11px 18px;border:1px solid #B5BAC0;border-radius:8px;background:#fff;color:#111;font:inherit;font-size:16px;line-height:24px;font-weight:700;white-space:nowrap;cursor:pointer;">다시 불러오기</button></span>'; };
  X.more = function (at, noun, left, step, open) {   /* 카드 밖 목록의 더 보기 버튼 — 남은 것이 있으면 `n건 더 보기 ⌄`, 다 펼쳤으면(open) `접기 ⌃`, 처음부터 다 보이면 없음. K.foldBtn · K.foldChev = design_kit FOLD_BTN · ACC_CHEV */
    var end = left <= 0; if (end && !open) return '';
    return '<button type="button" ' + at + ' aria-expanded="' + end + '" style="' + K.foldBtn + 'width:100%;margin:8px 0 0;font-family:inherit;"><span>' + (end ? '접기' : (noun ? noun + ' ' : '') + Math.min(step, left) + '건 더 보기') + '</span>' + (end ? K.foldChev.replace('style="', 'style="transform:rotate(180deg);') : K.foldChev) + '</button>';
  };
  X.sw = function (at, xs, on, lab) {   /* 알약 스위치 — xs = [[값, 이름]], at = 누르기에 쓰는 속성 */ return '<div class="mkt-tabs seg-row" role="tablist" aria-label="' + lab + '">' + xs.map(function (x) { return '<button class="seg" type="button" ' + at + '="' + x[0] + '" aria-selected="' + (String(on) === String(x[0])) + '">' + x[1] + '</button>'; }).join('') + '</div>'; };
  X.tabs = function (at, xs, on, content) {   /* 붙은 알약 탭 줄 — content = 위에 카드가 낀 콘텐츠 탭(크게) */
    return '<div class="seg-row sl-joined' + (content ? ' sl-content' : '') + '" role="tablist" style="margin:12px 0 12px;">' + xs.map(function (x) { return '<button class="seg" type="button" role="tab" ' + at + '="' + x[0] + '" aria-selected="' + (String(x[0]) === String(on)) + '">' + x[1] + '</button>'; }).join('') + '</div>';
  };
  X.stick = function (wrap) {   /* 스크립트가 그린 1단 탭 줄(.rt-tabs-wrap)을 테마 탭과 같게 — 제목 줄 바로 밑에 고정, 붙으면(data-stuck) 선을 화면 끝까지. 돌려준 함수 = 탭을 바꾼 뒤 부르면, 붙어 있을 때 새 내용 맨 위로 */
    function top() { var h = document.querySelector('.pr-sticky'), t = h ? Math.round(h.getBoundingClientRect().height) : 0; wrap.style.top = t + 'px'; return t; }
    function stuck() { wrap.toggleAttribute('data-stuck', window.scrollY > 0 && wrap.getBoundingClientRect().top <= (parseFloat(wrap.style.top) || 0) + 0.5); }
    setTimeout(top, 0); window.addEventListener('load', top); window.addEventListener('resize', function () { top(); stuck(); }); window.addEventListener('scroll', stuck, { passive: true });
    return function () { var t = top(), n = wrap.nextElementSibling; if (n && wrap.hasAttribute('data-stuck')) window.scrollTo(0, Math.max(0, n.getBoundingClientRect().top + window.pageYOffset - t - wrap.offsetHeight - 14)); };
  };
  X.titleWho = function (tag, face, name) {   /* 고정 제목 줄 글자 자리 = 얼굴 그림(32) + 이름. 처음 부를 때 칸을 만들고 그 칸을 돌려준다(제목 줄이 없으면 null) */
    var D = document, h = D.querySelector('.pr-sticky'), l = h && (h.querySelector('.post-title-label') || h.querySelector('.post-title')); if (!l) return null;
    var w = h.querySelector('[data-my-who]');
    if (!w) {
      [].slice.call(l.childNodes).forEach(function (n) { if (n.nodeType === 3) n.nodeValue = ''; }); w = D.createElement(tag); if (tag === 'button') w.type = 'button'; w.setAttribute('data-my-who', '');
      w.style.cssText = 'display:inline-flex;align-items:center;gap:10px;min-width:0;max-width:100%;vertical-align:middle;border:0;background:none;padding:0;font:inherit;color:inherit;' + (tag === 'button' ? 'cursor:pointer;' : ''); l.insertBefore(w, l.firstChild);
    }
    w.innerHTML = face + '<span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + X.esc(name) + '</span>'; return w;
  };
  X.titleBtn = function (el) {   /* 고정 제목 줄 오른쪽, 전체 메뉴 버튼 바로 앞에 버튼을 넣고 돌려준다(제목 줄이 없으면 null) */
    var h = document.querySelector('.pr-sticky'), g = h && h.querySelector('.nav-toggle'); if (!h) return null;
    if (g && g.parentNode) g.parentNode.insertBefore(el, g); else (h.querySelector('.post-title-meta') || h).appendChild(el); return el;
  };
  X.share = function (on) {   /* 제목 줄 공유 버튼 켜고 끄기 — 본문의 숨김 표시(data-no-share)와 이미 그린 버튼을 함께 바꾼다. 댓글은 같은 칸의 data-nf-board-off 가 따로 끈다 */
    var m = document.querySelector('.post-body [data-nf-board-off]'), b = document.querySelector('.title-share');
    if (m) { if (on) m.removeAttribute('data-no-share'); else m.setAttribute('data-no-share', '1'); } if (b) b.style.display = on ? '' : 'none';
  };
  X.shareUrl = function (q, name) {   /* 공유 주소에 화면 나눔(?v=me)을 붙이고(빈칸 = 그대로), name = 공유 제목 — 테마가 글 끝에서 대표 주소 · 문서 제목을 읽어 가므로 그때까지만 바꾸고 되돌린다(검색용 대표 주소 · 탭 이름은 그대로) */
    var c = document.querySelector('link[rel="canonical"]'), u = c && c.href; if (!c) return;
    var to = u.split('?')[0] + (q ? '?' + q : ''), old = document.title; c.href = to; if (name) document.title = name;
    window.addEventListener('load', function () {
      c.href = u; if (name) document.title = old;
      [].forEach.call(document.querySelectorAll('.sharing-platform-button[data-url]'), function (b) {   // 링크 복사 · X · 페이스북 = 블로거 위젯에 적힌 주소를 쓴다
        b.setAttribute('data-url', to); var e = encodeURIComponent(to);
        if (/element-twitter/.test(b.className)) b.setAttribute('data-href', 'https://twitter.com/intent/tweet?url=' + e + '&text=' + encodeURIComponent(name || document.title));
        if (/element-facebook/.test(b.className)) b.setAttribute('data-href', 'https://www.facebook.com/sharer/sharer.php?u=' + e);
      });
    });
  };
  X.textBtn = function (t) {   /* 제목 줄 글자 버튼 — 메뉴 버튼과 같은 테두리 · 높이 */
    var o = document.createElement('button'); o.type = 'button'; o.className = 'pr-back'; o.textContent = t;
    o.style.cssText = 'width:auto;padding:0 12px;font:inherit;font-size:14px;line-height:20px;font-weight:700;letter-spacing:0;white-space:nowrap;'; return o;
  };
  X.rtag = function (k, bare) {   /* 거래 꼬리표(테두리 라벨) — 매수 · 매수예정 빨강, 매도 · 매도예정 파랑, 그 밖 회색. bare = 오른쪽 여백 없음 */ var c = k.indexOf('매수') >= 0 ? K.up : k.indexOf('매도') >= 0 ? K.down : NOTE; return '<span style="display:inline-block;flex:none;white-space:nowrap;' + (bare ? '' : 'margin-right:6px;') + 'padding:0 6px;border:1px solid ' + c + ';border-radius:4px;color:' + c + ';font-size:13px;line-height:20px;font-weight:700;">' + k + '</span>'; };
  /* 선 그래프 셈 — 세로축 눈금 · 글자 폭 · 축 숫자 */
  X.ticks = function (lo, hi) {   /* 세로축 눈금 */
    if (hi <= lo) { lo -= 1; hi += 1; } var raw = (hi - lo) / 4, mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), st = [1, 2, 2.5, 5, 10].map(function (x) { return x * mag; }).filter(function (x) { return raw <= x * 1.0000001; })[0], o = [];
    for (var t = Math.floor(lo / st) * st; t <= hi + st * .999; t += st) o.push(Math.round(t * 1e6) / 1e6); return o;
  };
  X.tw = function (t, px) {   /* 글자 폭 어림 */ return String(t).length * px * .62; };
  X.axisT = function (t) {   /* 세로축 숫자 */ return (t < 0 ? '−' : '') + String(Math.abs(t)); };
  return X;
};
