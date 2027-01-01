/* 관심 투자자 — window.NFFav(C). Newfact 가상 투자자를 관심 투자자로 담아 두면 MY 에서 목록과 거래 내역(최근 30일 — 체결된 매수 · 매도 + 체결을 기다리는 매수예정 · 매도예정)을 보고, 그 사람의 그날 거래와 예정 주문을 MY 보유 종목 · 내 모의투자의 종목 줄 위에 글 줄로 본다.
   쓰는 곳 = 모의투자 페이지(한 사람 화면 제목 줄의 별) · 가상 투자자 소개 페이지(한 사람 화면 제목 줄 = 얼굴 + 이름 + 별) · MY · 내 모의투자(`관심투자자` 탭 = 아래 탭 `관심 투자자 목록` · `거래 내역` · 보유 종목 위 그날 거래 글 줄 · 거래 이유 팝업).
   C = fav_kit.py 가 넣는 값(window.NF_FAV_K). 별 · 제목 줄은 이 파일만으로 돈다(소개 페이지에는 page_kit.js 가 없다). 거래 줄 · 팝업의 라벨은 page_kit.js 의 rtag.
   저장 = 이 브라우저 as-inv-fav {v, l: [{id, on 알림, at 담은 날}]} — 서버로 보내는 것 없음. 별 = 종목 제목 옆 관심 종목 별과 같은 그림 · 같은 모양(테마 .as-star · .as-toast).
   자료 = 공개 파일 bots.json(마지막 정산일) · bots/<id>.json 의 체결된 거래(why = 규칙이 그날 본 값) + 투자법 여덟 칸(C.spec). 팝업 = 테마의 뉴스 팝업([data-news-pop]), 그래프 = 봉차트(NFCandle)에 체결 가격 선.
   매수 이유 자세히 = 공개 파일 why/<bots | hold>/<id>/<연>-<월>.json 의 묶음(bots_why.py 가 글 · 단위까지 만든 줄)을 팝업이 열릴 때 받아 그린다. 예정 주문은 지갑 파일의 det 에 같은 묶음이 들어 있다.
   그 달 파일이 없는 옛 거래는 앞의 꼴(규칙이 본 값 · 고른 순서) 그대로. api.pop(id, 거래, {w, why, sid}) = 다른 화면(가상 투자자의 거래 탭)이 같은 팝업을 여는 열쇠. */
window.NFFav = function (C) {
  'use strict';
  var D = document, KEY = 'as-inv-fav', DAYS = 30, HN = 10, PN = {}, TAB = 'list', BY = 'day', DAY = {}, NC = window.NFCandle, HOLD = null, KIT = null, DRAW = null, LAST = '', WS = {}, BASES = null;
  var WHY = {}, CDN = 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@', STAR = 'M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z';
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function n0(v) { return Math.round(v).toLocaleString('en-US'); }
  function money(m, v) { return m === 'us' ? '$' + (+v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : n0(v) + '원'; }
  function md(d) { return d.slice(5).replace('-', '.'); }
  function today() { return new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 10); }
  function back(d, n) { return new Date(Date.parse(d + 'T00:00:00Z') - n * 864e5).toISOString().slice(0, 10); }
  function getJ(us) { return us.reduce(function (p, u) { return p.catch(function () { return fetch(u, { cache: 'default' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }); }, Promise.reject()); }
  function bases() {   // 공개 파일 자리 — 새 판 주소를 먼저, 안 되면 가지 주소
    return BASES || (BASES = C.local ? Promise.resolve([C.local]) : getJ(['https://raw.githubusercontent.com/red6keep-droid/alphascope/quick-bots/version.json', CDN + 'quick-bots/version.json']).then(function (v) { return [CDN + v.commit + '/', CDN + 'quick-bots/']; }, function () { return [CDN + 'quick-bots/']; }));
  }
  function file(f) { return bases().then(function (bs) { return getJ(bs.map(function (b) { return b + f; })); }); }
  function load() {
    try { var o = JSON.parse(localStorage.getItem(KEY)); if (o && o.v === 1 && Array.isArray(o.l)) { o.l = o.l.filter(function (f) { return f && Object.prototype.hasOwnProperty.call(C.who, f.id); }); return o; } } catch (e) {}
    return { v: 1, l: [] };
  }
  function save(o) { try { localStorage.setItem(KEY, JSON.stringify({ v: 1, l: o.l })); return true; } catch (e) { return false; } }
  function has(id) { return load().l.some(function (f) { return f.id === id; }); }
  function face(p, z) { return '<img src="' + C.face + p.a + '.webp" alt="" width="' + z + '" height="' + z + '" style="flex:none;display:block;width:' + z + 'px;height:' + z + 'px;border-radius:50%;">'; }

  /* ───────── 별 — 담기 · 빼기 ───────── */
  function svg(on) { return '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="' + STAR + '" fill="' + (on ? 'currentColor' : 'none') + '" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>'; }
  function paint(id) {
    var on = has(id);
    [].forEach.call(D.querySelectorAll('[data-fav-star="' + id + '"]'), function (b) { b.setAttribute('aria-pressed', String(on)); b.setAttribute('aria-label', on ? '관심 투자자에서 빼기' : '관심 투자자에 담기'); b.innerHTML = svg(on); });
  }
  function toast(msg, link) {
    var o = D.querySelector('.as-toast'); if (o) o.remove(); var d = D.createElement('div'); d.className = 'as-toast';
    d.innerHTML = '<span>' + msg + '</span>' + (link ? '<a href="' + C.my + '#tab-' + encodeURIComponent('관심투자자') + '">관심 투자자 보기</a>' : ''); D.body.appendChild(d);
    setTimeout(function () { d.classList.add('is-out'); setTimeout(function () { d.remove(); }, 200); }, 2500);
  }
  function toggle(id, quiet) {
    var o = load(), on = has(id); o.l = o.l.filter(function (f) { return f.id !== id; });
    if (!on) o.l.push({ id: id, on: 1, at: today() });
    if (!save(o)) { toast('이 브라우저에서는 저장할 수 없습니다'); return; }
    if (!on) { try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) {} }
    paint(id); if (!quiet) toast(on ? '관심 투자자에서 뺐습니다' : '관심 투자자에 담았습니다', !on);
  }
  function star(id) { var b = D.createElement('button'); b.type = 'button'; b.className = 'as-star'; b.setAttribute('data-fav-star', id); b.innerHTML = svg(has(id)); setTimeout(function () { paint(id); }, 0); return b; }
  /* 제목 줄 — id 가 있으면 얼굴 + 이름 + 별, 없으면 처음 제목으로. 이미 얼굴 + 이름 칸([data-my-who])이 있으면 별만 붙인다 */
  function title(id) {
    var h = D.querySelector('.pr-sticky') || D, l = h.querySelector('.post-title-label') || h.querySelector('.post-title'); if (!l) return;
    var old = l.querySelector('[data-fav-title]'), s = l.querySelector('.as-star[data-fav-star]'), w = l.querySelector('[data-my-who]'); if (old) old.remove(); if (s) s.remove();
    [].forEach.call(l.childNodes, function (n) { if (n.nodeType !== 3) return; if (n.__fav == null) n.__fav = n.nodeValue; n.nodeValue = id && !w ? '' : n.__fav; });
    if (!id) return;
    if (!w) {
      w = D.createElement('span'); w.setAttribute('data-fav-title', ''); w.style.cssText = 'display:inline-flex;align-items:center;gap:10px;min-width:0;max-width:calc(100% - 32px);vertical-align:middle;';
      w.innerHTML = face(C.who[id], 32) + '<span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(C.who[id].n) + '</span>'; l.insertBefore(w, l.firstChild);
    } else w.style.maxWidth = 'calc(100% - 32px)';
    w.parentNode.insertBefore(star(id), w.nextSibling);
  }

  /* ───────── 거래 이유 ───────── */
  /* 기록의 숫자에 단위를 붙인다. `순위 합` 은 고르는 계산 값이라 빼고, `후보 n종목 중 …번째` 는 팝업의 `고른 순서` 에만 싣는다 */
  function why(t) {
    return String(t || '').split(' · ').filter(function (p) { return p.indexOf('순위 합') !== 0 && p.indexOf('후보 ') !== 0; }).map(function (p) {
      var m = /^(.*?) (-?[\d,.]+)$/.exec(p), u = m && C.unit.filter(function (x) { return m[1].slice(-x[0].length) === x[0]; })[0];
      var s = u ? m[1] + ' ' + m[2].replace(/\.0$/, '') + u[1] : p; return m ? s.replace(/-/g, C.minus) : s;   // 이유가 비면 빈 글 그대로
    }).join(' · ');
  }
  /* 팝업 글 — 거래 사실 → 그날 규칙이 본 값 → 고른 순서 → 투자법의 기준(매수 = 종목 고르기 · 매수 시점 · 한 종목 비중, 매도 = 매도 기준 · 손절 기준) → 가격 그래프 자리 → 그 사람 화면으로 */
  function logo(x, z) { return x.lg && C.logo ? '<img src="' + C.logo + esc(x.lg) + '?v=' + C.logoVer + '" alt="" width="' + z + '" height="' + z + '" style="flex:none;display:block;width:' + z + 'px;height:' + z + 'px;border-radius:50%;background:#fff;object-fit:cover;outline:1px solid #E2E8F0;outline-offset:-1px;">' : ''; }
  /* 팝업 글 — 제목 줄(종목 로고 + 이름 + 등락 · 가격) → 누구 → 라벨 + 날짜 | 수량 한 줄 → 가격 그래프 → 그날 규칙이 본 값 → 고른 순서 → 투자법의 기준(오른쪽에 자세히 보기) */
  /* 매수 이유 묶음 → 글. 줄 = [이름, 값, 작은 글, 강조] — 강조가 있는 묶음은 그 줄만 굵게(함께 견준 종목 가운데 매수한 종목). 접는 묶음은 `더 보기` 하나에 모은다 */
  var LN = 'margin:14px 0 0;padding:14px 0 0;border-top:1px solid #E2E8F0;';
  function bhead(ic, t, more) { return '<span style="display:flex;align-items:center;justify-content:space-between;gap:10px;' + LN + 'margin-bottom:8px;"><span style="display:inline-flex;align-items:center;gap:6px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + (C.ico[ic] || '') + t + '</span>' + (more || '') + '</span>'; }
  function brow(r, soft) {
    var on = r[3], w = on || !soft ? 700 : 400;
    return '<span style="display:block;padding:5px 0;"><span style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;font-size:16px;line-height:24px;"><span style="min-width:0;flex:0 0 auto;max-width:62%;color:' + (on ? '#111' : '#333') + ';font-weight:' + (on ? 700 : 400) + ';word-break:keep-all;">' + esc(r[0]) +
      '</span><span style="min-width:0;flex:1 1 0;color:#111;font-weight:' + w + ';text-align:right;word-break:keep-all;">' + esc(r[1]) + '</span></span>' + (r[2] ? '<span style="display:block;word-break:keep-all;' + C.small + '">' + esc(r[2]) + '</span>' : '') + '</span>';
  }
  function detHtml(bs, sp) {
    var one = function (b) {
      var rows = b.rows.slice(), soft = rows.some(function (r) { return r[3]; });
      if (b.id === 'out') rows = [3, 4].filter(function (i) { return sp[i]; }).map(function (i) { return [sp[i], '', C.specHeads[i]]; }).concat(rows);   // 매도 기준 = 투자법의 기준 두 칸 + 가격 · 날짜로 적을 수 있는 것
      return rows.length ? bhead(b.id, esc(b.h)) + rows.map(function (r) { return b.id === 'out' && !r[1] ? '<span style="display:block;padding:5px 0;font-size:16px;line-height:24px;color:#111;word-break:keep-all;"><span style="display:block;' + C.small + '">' + esc(r[2]) + '</span>' + esc(r[0]) + '</span>' : brow(r, soft); }).join('') : '';
    };
    var say = bs.filter(function (b) { return b.text; }).map(function (b) { return bhead(b.id, esc(b.h)) + '<p style="margin:0;font-size:16px;line-height:26px;color:#111;word-break:keep-all;">' + esc(b.text) + '</p>'; }).join('');   // 매수 이유 문장 = 그래프 위
    var open = bs.filter(function (b) { return !b.fold && !b.text; }).map(one).join(''), more = bs.filter(function (b) { return b.fold; }).map(one).join('');
    return [open, more ? '<div data-fav-folded hidden>' + more + '</div><button type="button" data-fav-fold aria-expanded="false" style="' + C.foldBtn + 'width:100%;margin:16px 0 0;font-family:inherit;"><span>더 보기</span> ' + C.foldChev + '</button>' : '', say];   // 펼친 묶음은 버튼 위에 — 버튼이 늘 맨 아래
  }
  function popBody(id, x, src) {
    src = src || { w: 'bots', why: (WS[id] || {}).why };
    var ym = x.day.slice(0, 7), lazy = !x.od && x.kind === '매수' && (src.why || []).indexOf(ym) >= 0 ? [src.w, id, ym, [x.day, x.mkt, x.code].join('|'), src.sid || id].join('~') : '', now = x.det ? detHtml(x.det, C.spec[src.sid || id] || []) : null;
    var p = C.who[id], buy = x.kind.indexOf('매수') === 0, od = !!x.od, m = x.mkt;
    var row = function (k, v) { return '<span style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:5px 0;font-size:16px;line-height:24px;"><span style="flex:none;color:#333;">' + k + '</span><span style="min-width:0;color:#111;font-weight:700;text-align:right;word-break:keep-all;">' + v + '</span></span>'; };
    var head = bhead;
    var ws = why(x.why).split(' · ').filter(Boolean), sp = C.spec[src.sid || id] || [], ix = buy ? [0, 1, 2] : [3, 4], px = od ? x.ref : x.px;
    var cd = /(?:^| · )후보 (\d+)종목 중 (?:통과 (\d+)종목, )?(\d+)번째$/.exec(x.why || '');   // 몇 종목 가운데 몇 번째로 골랐나(strategy.pick)
    var gain = x.gain == null ? '' : '<span style="color:' + (x.gain > 0 ? C.up : x.gain < 0 ? C.down : '#9CA3AF') + ';">' + (x.gain < 0 ? C.minus : '') + money(m, Math.abs(x.gain)) + '</span>';
    var more = '<a href="' + C.invest + '?n=' + id + '#tab-' + encodeURIComponent('투자법') + '" style="flex:none;display:inline-flex;align-items:center;gap:2px;font-size:14px;line-height:20px;color:#6B7280;text-decoration:none;">자세히 보기' + C.chev + '</a>';
    /* 제목 줄에 넣을 것(팝업이 열린 뒤 옮김, 왼쪽으로 10 = 본문 왼쪽 끝 선에 맞춤) = 종목 로고 + 종목 이름 + 그날 등락 · 가격(체결된 것 = 체결 가격 · 예정 = 주문일 종가). 등락은 봉 자료가 온 뒤 채움 */
    return '<span data-fav-head hidden><span style="display:inline-flex;align-items:center;gap:8px;min-width:0;max-width:100%;vertical-align:middle;margin-left:-10px;">' + logo(x, 28) + '<span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(x.n || x.code) + '</span><span data-fav-px style="flex:none;display:inline-flex;align-items:center;gap:6px;font-family:var(--num);font-size:16px;line-height:24px;font-weight:400;color:#111;">' + (px ? money(m, px) : '') + '</span></span></span>' +
      '<span style="display:flex;align-items:center;gap:8px;' + LN + 'margin-top:0;font-size:15px;line-height:22px;color:#333;">' + face(p, 24) + '<span>' + esc(p.n) + ' · ' + esc(p.m) + '</span></span>' +
      '<span style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin:12px 0 0;font-size:16px;line-height:24px;color:#111;"><span style="display:inline-flex;align-items:center;gap:8px;">' + kind(x) + '<span style="font-family:var(--num);">' + x.day.replace(/-/g, '.') + '</span></span><span><span style="color:#333;">수량</span> <b>' + n0(x.qty) + '주</b></span></span>' +
      (od ? '' : '<span style="display:block;margin:6px 0 0;">' + row('금액', money(m, x.px * x.qty)) + (buy || !gain ? '' : row('손익', gain)) + '</span>') +
      '<div data-fav-say>' + (now ? now[2] : '') + '</div>' +
      '<div data-fav-chart="' + esc([m, x.code, od ? '' : x.px, (buy ? '매수 ' : '매도 ') + md(x.day), x.n || x.code, x.day].join('|')) + '" style="' + LN + '"></div>' +
      '<div data-fav-det="' + esc(lazy) + '">' + (now ? now[0] :   // 자세한 이유가 있으면 이 칸을 묶음으로 바꾼다(없거나 못 받으면 앞의 꼴 그대로)
      (ws.length ? head('seen', od ? '주문한 날 규칙이 본 값' : buy ? '매수한 날 규칙이 본 값' : '매도한 날 규칙이 본 값') + '<ul style="margin:0;padding:0;list-style:none;">' + ws.map(function (t) { return C.dot.replace('%T%', function () { return esc(t); }); }).join('') + '</ul>' : '') +
      (cd ? head('pick', '고른 순서') + row('후보 종목', n0(cd[1]) + '종목') + (cd[2] ? row('조건을 통과한 종목', n0(cd[2]) + '종목') : '') + row('그 가운데', cd[3] + '번째') : '')) + '</div>' +
      (sp.length ? head('rule', '투자법의 기준', more) + ix.map(function (i) { return i ? row(esc(C.specHeads[i]), '<span style="font-weight:400;">' + esc(sp[i]) + '</span>') : '<span style="display:block;margin:0 0 4px;font-size:16px;line-height:24px;color:#111;word-break:keep-all;">' + esc(sp[i]) + '</span>'; }).join('') : '') +
      '<div data-fav-more>' + (now ? now[1] : '') + '</div>';
  }
  /* 팝업이 열린 뒤 그래프 자리에 봉차트 — 체결 가격에 점선(봉차트의 평균가 선 자리). 봉차트 · 보유 화면 한 벌이 있는 페이지에서만(api.hold = 그 페이지가 넣어 주는 디자인 값) */
  function detail() {   // 팝업이 열린 뒤 그 달의 매수 이유 파일을 받아 묶음으로 바꾼다 — 받은 달은 다시 안 받는다
    var s = D.querySelector('.news-pop:not([hidden]) [data-fav-det]'), a = s && s.getAttribute('data-fav-det').split('~'); if (!s || a.length < 5) return;
    s.setAttribute('data-fav-det', ''); var f = 'why/' + a[0] + '/' + a[1] + '/' + a[2] + '.json';
    (WHY[f] || (WHY[f] = file(f))).then(function (j) {
      var bs = j[a[3]], h = bs && detHtml(bs, C.spec[a[4]] || []), m = s.parentNode.querySelector('[data-fav-more]'); if (!h || !s.isConnected) return;
      var old = bs.every(function (b) { return b.text; });   // 옛 매수 = 이유 문장만 있다 → 아래는 앞의 꼴 그대로
      if (!old) { s.innerHTML = h[0]; if (m) m.innerHTML = h[1]; } m = s.parentNode.querySelector('[data-fav-say]'); if (m) m.innerHTML = h[2];
    }).catch(function () { WHY[f] = null; });
  }
  function chart() {
    detail();
    var hd = D.querySelector('.news-pop:not([hidden]) [data-fav-head]'), tt = hd && hd.closest('.news-pop').querySelector('.rt-pop-title'); if (tt && hd.innerHTML) { tt.innerHTML = hd.innerHTML; hd.innerHTML = ''; }   // 제목 줄 = 종목 로고 + 이름 + 가격
    graph(D.querySelector('.news-pop:not([hidden]) [data-fav-chart]'));
  }
  function graph(s) {   // 그래프 자리(data-fav-chart)에 봉차트를 붙인다 — 팝업 · 거래 줄을 펼친 자리
    if (!s || s.firstChild || !NC || !window.NFHold || !window.NFKit || !api.hold) return;
    var a = s.getAttribute('data-fav-chart').split('|'), m = a[0], t = a[1], H = HOLD || (HOLD = window.NFHold(api.hold, window.NFKit(api.hold), NC, Object.assign(D.createElement('div'), { id: 'nf-fav-hold' }), { gk: 'as-inv-fav-g', redraw: function () {}, basis: function () { return ''; } }));
    H.list(m).catch(function () {}).then(function () { return H.stock(m, t); }).then(function (f) {
      if (!f || !f.bars || !s.isConnected) return;
      var b = f.bars, pop0 = s.closest('.news-pop'), pxEl = pop0 && pop0.querySelector('.rt-pop-title [data-fav-px]'), X = window.NFKit(api.hold), di = -1; b.forEach(function (z, i) { if (z[0] <= a[5]) di = i; });
      if (pxEl && di > 0) { var cl = +a[2] || b[di][4], ch = (cl / b[di - 1][4] - 1) * 100, sg = Math.abs(ch) < 0.05 ? 0 : ch; pxEl.innerHTML = X.ud(sg, Math.abs(ch).toFixed(1) + '%', 16) + X.ud(sg, money(m, cl), 16, true); }   // 등락 = 그날 가격이 앞 거래일 종가보다
      var r = NC.mount('data-favc', a.join('|'), a[4], m === 'us' ? 2 : 0, f.bars, ''); if (!r || !r.__c) return;
      if (a[6] === 'buy' || a[6] === 'sell') { r.__c.d.buy = { day: a[5], price: +a[2], text: a[3], side: a[6] }; try { r.__c.d.marks = JSON.parse(s.getAttribute('data-fav-marks') || '[]'); } catch (e) {} } else if (a[2]) r.__c.d.avg = { price: +a[2], label: a[3] };
      s.appendChild(r); NC.show(r, 'D');
    }).catch(function () {});
  }

  /* ───────── 자료 — 담아 둔 사람의 지갑 ───────── */
  function prime() {   // 마지막 정산일 + 담아 둔 사람 지갑을 받아 둔다(받은 것은 다시 안 받음)
    var o = load(); if (!o.l.length) return Promise.resolve();
    return Promise.all([LAST ? null : file('bots.json').then(function (b) { LAST = b.last; DAY = b.day || {}; }).catch(function () {})].concat(o.l.map(function (f) {
      return WS[f.id] ? null : file('bots/' + f.id + '.json').then(function (w) { WS[f.id] = w; }).catch(function () {});
    })));
  }
  function trades(m, all, from) {   // 체결된 거래 + 아직 체결되지 않은 예정 주문(지갑 파일의 orders — 다음 거래일 종가에 체결) — m = 시장('kr' · ['kr', 'us'] · 없으면 모두), 알림을 켠 사람만(all = 꺼 둔 사람도), from = 그날부터(없으면 최근 30일), 새것부터 · 같은 날은 예정 먼저
    var f0 = from || back(LAST || today(), DAYS), its = [], ok = function (x) { return x.day >= f0 && (!m || m.indexOf(x.mkt) >= 0); };
    load().l.forEach(function (f) {
      var w = WS[f.id]; if (!w || (!f.on && !all)) return;
      (w.trades || []).forEach(function (x, i) { if (ok(x)) its.push({ id: f.id, x: x, i: i, k: [f.id, x.day, x.mkt, x.code, i].join('|') }); });
      (w.orders || []).forEach(function (o, i) { if (!o.code || !ok(o)) return; its.push({ id: f.id, i: 1e6 + i, k: [f.id, o.day, o.mkt, o.code, 'o' + i].join('|'), x: { od: 1, day: o.day, mkt: o.mkt, code: o.code, kind: o.side === 'sell' ? '매도예정' : '매수예정', qty: o.qty, why: o.why, n: o.n, lg: o.lg, ref: o.ref, det: o.det } }); });
    });
    return its.sort(function (a, b) { return a.x.day < b.x.day ? 1 : a.x.day > b.x.day ? -1 : b.i - a.i; });
  }
  function todays(m) { return trades(m).filter(function (t) { return t.x.od; }); }   // 보유 종목 알림 = 체결을 기다리는 예정 주문만(12-28 사용자 — 체결된 매수 · 매도는 거래 내역에서)
  function pops(its) {   // 거래 이유 팝업 글 — 화면 밖 한 칸에 모아 둔다
    var box = D.getElementById('nf-fav-pops'); if (!box) { box = D.createElement('div'); box.id = 'nf-fav-pops'; box.hidden = true; D.body.appendChild(box); }
    its.forEach(function (t) { if (box.querySelector('[data-news-pop-body="' + t.k + '"]')) return; var d = D.createElement('div'); d.setAttribute('data-news-pop-body', t.k); d.setAttribute('data-news-pop-title', (t.x.n || t.x.code) + ' ' + t.x.kind); d.hidden = true; d.innerHTML = popBody(t.id, t.x, t.src); box.appendChild(d); });
  }
  function box(x, all) {   // all = 그 지갑의 거래 전부 — 같은 종목의 다른 매수 · 매도를 같은 그래프에 함께 표시한다   // 가상 투자자의 거래 탭 매수 · 매도 줄을 펼쳤을 때의 그래프 자리 + 접기 화살표 — 펼치는 순간 그래프를 붙인다(graph)
    var m = x.mkt; return { chev: C.foldBox, body: '<div data-fav-chart="' + esc([m, x.code, x.px, md(x.day) + (x.kind === '매수' ? ' 매수 ' : ' 매도 ') + n0(x.qty) + '주 × ' + money(m, x.px), x.n || x.code, x.day, x.kind === '매수' ? 'buy' : 'sell'].join('|')) + '" data-fav-marks="' + esc(JSON.stringify((all || []).filter(function (t) { return t !== x && t.mkt === m && t.code === x.code && t.px; }).map(function (t) { return { day: t.day, price: t.px, side: t.kind === '매수' ? 'buy' : 'sell' }; }))) + '"></div>' };
  }
  function kind(x) { return (KIT || (KIT = window.NFKit(C))).rtag(esc(x.kind), true); }   // 라벨 — 매수예정 · 매도예정 · 매수 · 매도

  /* ───────── 글 줄 — 날짜 · 사람 · 매수/매도 · 종목 · 수량. 누르면 거래 이유 팝업 ───────── */
  function line(t, solo) {   // solo = 투자자별 묶음 안(이름은 묶음 제목에 있어 뺀다).   // 왼쪽 끝 = 라벨 + 날짜 · 사람, 오른쪽 끝 = 종목 · 수량. 줄 사이 선 없음
    return '<a role="button" tabindex="0" data-news-pop="' + esc(t.k) + '" data-fav-open style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding:6px 0;font-size:15px;line-height:22px;color:#111;text-decoration:none;cursor:pointer;">' +
      '<span style="flex:none;display:inline-flex;align-items:center;gap:8px;white-space:nowrap;">' + kind(t.x) + '<span><span style="color:#6B7280;">' + md(t.x.day) + '</span>' + (solo ? '' : ' ' + esc(C.who[t.id].n)) + '</span></span>' +
      '<span style="min-width:0;text-align:right;word-break:keep-all;white-space:normal;">' + esc(t.x.n || t.x.code) + ' <span style="white-space:nowrap;">' + n0(t.x.qty) + '주</span></span></a>';
  }
  /* MY 보유 종목의 알림 칸 — 매수예정 · 매도예정만, 종목 줄 위에 글 줄로 */
  function keys(m) { return todays(m).map(function (t) { return t.k; }); }
  function alerts(m) {
    var its = todays(m); if (!its.length) return ''; pops(its);
    return its.map(function (t) { return line(t); }).join('');   // 카드는 my_page.js 가 일정 줄과 함께 하나로 씌운다
  }

  /* ───────── MY `관심투자자` 탭 — 담아 둔 사람 줄(알림 스위치 · 삭제) + 추가 ───────── */
  function pickRow(id, j) {
    var p = C.who[id], on = has(id);
    return '<span role="button" tabindex="0" data-fav-pick="' + id + '" aria-pressed="' + on + '" style="display:flex;align-items:center;gap:10px;padding:10px 0;' + (j ? 'border-top:1px solid #E2E8F0;' : '') + 'cursor:pointer;">' + face(p, 32) +
      '<span style="min-width:0;flex:1 1 auto;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(p.n) + '</span><span style="display:block;' + C.small + 'overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(p.m) + '</span></span>' +
      '<span data-fav-pick-star style="flex:none;display:inline-flex;color:' + (on ? '#F5B400' : '#9CA3AF') + ';">' + svg(on) + '</span></span>';
  }
  function list(el) {
    DRAW = function () { list(el); };
    var o = load(), pick = '<div data-news-pop-body="fav-add" data-news-pop-title="관심 투자자 추가" hidden>' + Object.keys(C.who).map(pickRow).join('') + '</div>', add = '<div style="display:flex;justify-content:flex-end;padding:6px 6px 4px;">' + C.addLink + '</div>' + pick;
    if (!o.l.length) { el.innerHTML = C.none + pick; return; }
    var draw = function () {
      var its = trades(''), X = window.NFKit && api.hold ? window.NFKit(api.hold) : null; pops(BY === 'who' ? its : its.slice(0, HN));
      var who = '<div data-cards="1" style="margin:0;"><span style="' + C.multi + '">' + load().l.map(function (f, j) {
        var p = C.who[f.id];
        return '<span style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding:14px 12px;' + (j ? C.sep : '') + '"><span style="display:flex;align-items:center;gap:10px;min-width:0;flex:1 1 auto;">' +
          '<a href="' + C.invest + '?n=' + f.id + '" aria-label="' + esc(p.n) + ' 자산 보기" style="flex:none;display:block;">' + face(p, 40) + '</a><span style="min-width:0;">' +
          '<a href="' + C.invest + '?n=' + f.id + '" style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;text-decoration:none;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(p.n) + '</a>' +
          '<span style="display:block;' + C.small + 'overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(p.m) + '</span></span></span>' +
          '<span style="flex:none;display:inline-flex;align-items:center;gap:8px;"><span style="' + C.small + '">알림</span>' + C.sw[f.on ? 'on' : 'off'].split('%ID%').join(f.id) + '<button type="button" data-fav-del="' + f.id + '" aria-label="' + esc(p.n) + ' 삭제" title="삭제" style="' + C.iconBtn + 'padding:0;">' + C.trash + '</button></span></span>';
      }).join('') + '</span></div>' + add;
      /* 거래 내역 — 알림을 켜 둔 사람의 최근 30일, 카드 없이 선으로 가른 목록. 날짜별 = 새것부터 10건씩, 투자자별 = 목록에 담긴 차례로 묶고 한 사람 5건씩 */
      var rows = function (xs, solo) { return xs.map(function (t, j) { return '<div style="padding:5px 6px;' + (j ? 'border-top:1px solid #E2E8F0;' : '') + '">' + line(t, solo) + '</div>'; }).join(''); };
      var more = function (left, n, id, open) { return (KIT || (KIT = window.NFKit(C))).more('data-fav-more="' + id + '"' + (left > 0 ? '' : ' data-fav-shut'), '', left, n, open); };
      var log = '<div data-fav-log>' + (its.length ? (X ? '<div style="margin:0 0 10px;">' + X.sw('data-fav-by', [['day', '날짜별'], ['who', '투자자별']], BY, '정렬') + '</div>' : '') +
        (BY === 'who' ? load().l.map(function (f) {
          var xs = its.filter(function (t) { return t.id === f.id; }), n = PN[f.id] || 5, p = C.who[f.id]; if (!xs.length) return '';
          return '<section data-fav-group style="margin:0 0 28px;"><div role="heading" aria-level="3" style="display:flex;align-items:center;gap:8px;padding:6px 6px 8px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + face(p, 28) + '<span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(p.n) + '</span><span style="flex:none;font-weight:400;' + C.small + '">' + xs.length + '건</span></div>' +
            rows(xs.slice(0, n), 1) + more(xs.length - n, 5, f.id, Math.min(n, xs.length) > 5) + '</section>';
        }).join('') : rows(its.slice(0, HN)) + more(its.length - HN, 10, '', Math.min(HN, its.length) > 10))
        : '<div' + (X ? ' data-blank style="display:flex;flex-direction:column;justify-content:center;text-align:center;' : ' style="padding:12px 6px;') + C.small + '"><span>최근 ' + DAYS + '일 동안 거래가 없습니다</span></div>') + (its.length ? '<span style="display:block;padding:6px 6px 4px;' + C.small + '">최근 ' + DAYS + '일</span>' : '') + '</div>';
      el.innerHTML = (X ? X.tabs('data-fav-tab', [['list', '관심 투자자 목록'], ['log', '거래 내역']], TAB, true) : '') + (TAB === 'log' && X ? log : who + (X ? '' : log));
    };
    draw(); prime().then(function () { if (el.isConnected) draw(); });
  }

  D.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-fav-star],[data-fav-sw],[data-fav-del],[data-fav-pick],[data-fav-open],[data-fav-more],[data-fav-tab],[data-fav-by],[data-fav-fold],[data-fav-row]'), o, id; if (!t) return;
    if (t.hasAttribute('data-fav-row')) { o = t.nextElementSibling; o.hidden = !o.hidden; t.setAttribute('aria-expanded', String(!o.hidden)); id = t.querySelector('[data-fav-chev] svg'); if (id) id.style.transform = o.hidden ? '' : 'rotate(180deg)'; if (!o.hidden) graph(o.querySelector('[data-fav-chart]')); return; }   // 거래 탭 매수 줄 펼치기 — 이유 문장 + 그래프
    if (t.hasAttribute('data-fav-fold')) { o = t.previousElementSibling; o.hidden = !o.hidden; t.setAttribute('aria-expanded', String(!o.hidden)); t.querySelector('span').textContent = o.hidden ? '더 보기' : '접기'; id = t.querySelector('svg'); if (id) id.style.transform = o.hidden ? '' : 'rotate(180deg)'; return; }   // 매수 이유 팝업의 접어 둔 묶음
    if (t.hasAttribute('data-fav-tab')) { TAB = t.getAttribute('data-fav-tab'); if (DRAW) DRAW(); return; }
    if (t.hasAttribute('data-fav-by')) { BY = t.getAttribute('data-fav-by'); if (DRAW) DRAW(); return; }
    if (t.hasAttribute('data-fav-more')) { id = t.getAttribute('data-fav-more'); var sh = t.hasAttribute('data-fav-shut'); if (id) PN[id] = sh ? 5 : (PN[id] || 5) + 5; else HN = sh ? 10 : HN + 10; if (DRAW) DRAW(); if (sh && (o = D.querySelector('[data-fav-more="' + id + '"]'))) o.scrollIntoView({ block: 'center' }); return; }   // 접으면 줄어든 목록의 버튼 자리로
    if (t.hasAttribute('data-fav-open')) { setTimeout(chart, 0); return; }   // 팝업은 테마가 연다 — 그 뒤 그래프를 넣는다
    if ((id = t.getAttribute('data-fav-star'))) { e.preventDefault(); e.stopPropagation(); toggle(id); return; }
    if ((id = t.getAttribute('data-fav-pick'))) {   // 추가 창의 줄 = 누르면 담기 ↔ 빼기
      toggle(id, 1); var on = has(id), s = t.querySelector('[data-fav-pick-star]'); t.setAttribute('aria-pressed', String(on)); s.style.color = on ? '#F5B400' : '#9CA3AF'; s.innerHTML = svg(on);
      if (DRAW) DRAW(); prime().then(function () { if (api.changed) api.changed(); }); return;
    }
    o = load();
    if ((id = t.getAttribute('data-fav-sw'))) o.l.forEach(function (f) { if (f.id === id) f.on = f.on ? 0 : 1; });
    if ((id = t.getAttribute('data-fav-del'))) o.l = o.l.filter(function (f) { return f.id !== id; });
    save(o); if (DRAW) DRAW(); if (api.changed) api.changed();
  }, true);

  var api = { has: has, why: why, box: box, bases: bases, title: title, prime: prime, keys: keys, alerts: alerts, list: list, changed: null, hold: null };
  return api;
};
