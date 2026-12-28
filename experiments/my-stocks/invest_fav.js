/* 관심 투자법 — window.NFFav(K, X, why). 가상 투자자의 투자법을 등록해 두면 그 사람의 체결된 매수 · 매도를 알림 줄로 보여 주고, 줄을 누르면 거래 이유 팝업을 연다.
   쓰는 곳 = 모의투자 페이지(invest_open.js): 한 사람 화면의 등록 버튼 · 순위 화면과 내 모의투자 `관심 투자법` 탭의 목록.
   저장 = 이 브라우저 as-inv-fav {v, l: [{id, on 알림, seen 그날까지 읽음, at 등록한 날}], r: [읽은 거래 열쇠]} — 서버로 보내는 것 없음.
   자료 = 공개 파일 bots/<id>.json 의 체결된 거래(why = 규칙이 그날 본 값) + 투자법 여덟 칸(K.spec, methods.json). 팝업 = 테마의 뉴스 팝업([data-news-pop]), 그래프 = 봉차트(NFCandle)에 체결 가격 선.
   why = 거래 이유 줄에 단위를 붙이는 함수(invest_open.js). */
window.NFFav = function (K, X, why) {
  'use strict';
  var D = document, KEY = 'as-inv-fav', DAYS = 30, esc = X.esc, md = X.md, n0 = X.n0, money = X.money, NC = window.NFCandle, HOLD = null, DRAW = null, LAST = '', WS = {};
  function load() {
    try { var o = JSON.parse(localStorage.getItem(KEY)); if (o && o.v === 1 && Array.isArray(o.l)) { o.l = o.l.filter(function (f) { return Object.prototype.hasOwnProperty.call(K.who, f.id); }); o.r = o.r || []; return o; } } catch (e) {}
    return { v: 1, l: [], r: [] };
  }
  function save(o) { try { localStorage.setItem(KEY, JSON.stringify(o)); return true; } catch (e) { return false; } }
  function has(id) { return load().l.some(function (f) { return f.id === id; }); }
  function face(p, z) { return '<img src="' + K.face + p.a + '.webp" alt="" width="' + z + '" height="' + z + '" style="flex:none;display:block;width:' + z + 'px;height:' + z + 'px;border-radius:50%;">'; }
  function back(d, n) { return new Date(Date.parse(d + 'T00:00:00Z') - n * 864e5).toISOString().slice(0, 10); }
  function key(id, x, i) { return [id, x.day, x.mkt, x.code, i].join('|'); }

  /* 등록 버튼 — 한 사람 화면. last = 지금 공개된 마지막 정산일(등록한 날까지의 거래는 읽은 것으로) */
  function btn(id, last) {
    return '<button type="button" data-fav-tog="' + id + '" data-fav-last="' + last + '" aria-pressed="' + has(id) + '" style="' + K.whiteBtn + 'display:flex;width:100%;margin:0 0 8px;font-family:inherit;">' + (has(id) ? '관심 투자법 삭제' : '관심 투자법 등록') + '</button>';
  }
  function toggle(id, last) {
    var o = load(), n = o.l.length; o.l = o.l.filter(function (f) { return f.id !== id; });
    if (o.l.length === n) o.l.push({ id: id, on: 1, seen: last || X.today(), at: X.today() });
    save(o);
    [].forEach.call(D.querySelectorAll('[data-fav-tog="' + id + '"]'), function (b) { var on = has(id); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? '관심 투자법 삭제' : '관심 투자법 등록'; });
  }

  /* 거래 이유 팝업 글 — 거래 사실 → 그날 규칙이 본 값 → 투자법의 기준(매수 = 종목 고르기 · 매수 시점 · 한 종목 비중, 매도 = 매도 기준 · 손절 기준) → 가격 그래프 자리 → 그 사람 화면으로 */
  function popBody(id, x) {
    var p = K.who[id], buy = x.kind === '매수', m = x.mkt, row = function (k, v) { return '<span style="display:flex;justify-content:space-between;gap:12px;padding:5px 0;font-size:16px;line-height:24px;"><span style="color:#333;">' + k + '</span><span style="color:#111;font-weight:700;text-align:right;">' + v + '</span></span>'; };
    var head = function (t) { return '<span style="display:block;margin:22px 0 6px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + t + '</span>'; };
    var ws = why(x.why).split(' · ').filter(Boolean), sp = (K.spec[(p.how[0] || [])[1]] || []), ix = buy ? [0, 1, 2] : [3, 4];
    var cd = /(?:^| · )후보 (\d+)종목 중 (?:통과 (\d+)종목, )?(\d+)번째$/.exec(x.why || '');   // 몇 종목 가운데 몇 번째로 골랐나(strategy.pick)
    var facts = row('체결일', x.day.replace(/-/g, '.')) + row('체결 가격', money(m, x.px)) + row('수량', n0(x.qty) + '주') + row('금액', money(m, x.px * x.qty)) +
      (buy || x.gain == null ? '' : row('손익', X.ud(x.gain, money(m, Math.abs(x.gain)), 16, 1)));
    return '<span style="display:flex;align-items:center;gap:8px;margin:0 0 12px;font-size:15px;line-height:22px;color:#333;">' + face(p, 24) + '<span>' + esc(p.n) + ' · ' + esc(p.m) + '</span></span>' + facts +
      (ws.length ? head(buy ? '매수한 날 규칙이 본 값' : '매도한 날 규칙이 본 값') + '<ul style="margin:0;padding:0;list-style:none;">' + ws.map(function (t) { return K.dot.replace('%T%', function () { return esc(t); }); }).join('') + '</ul>' : '') +
      (cd ? head('고른 순서') + row('후보 종목', n0(cd[1]) + '종목') + (cd[2] ? row('조건을 통과한 종목', n0(cd[2]) + '종목') : '') + row('그 가운데', cd[3] + '번째') : '') +
      (sp.length ? head('투자법의 기준') + ix.map(function (i) { return '<span style="display:block;margin:0 0 8px;font-size:16px;line-height:24px;color:#111;word-break:keep-all;"><span style="display:block;font-size:14px;line-height:20px;color:#6B7280;">' + esc(K.specHeads[i]) + '</span>' + esc(sp[i]) + '</span>'; }).join('') : '') +
      '<div data-fav-chart="' + esc([m, x.code, x.px, (buy ? '매수 ' : '매도 ') + md(x.day), x.n || x.code].join('|')) + '" style="margin:18px 0 0;"></div>' +
      '<span style="display:flex;gap:8px;margin:18px 0 4px;"><a href="' + K.here + '?n=' + id + '#tab-' + encodeURIComponent('투자법') + '" style="' + K.whiteBtn + 'flex:1 1 0;text-decoration:none;">투자법 보기</a><a href="' + K.here + '?n=' + id + '#tab-' + encodeURIComponent('거래') + '" style="' + K.whiteBtn + 'flex:1 1 0;text-decoration:none;">거래 모두 보기</a></span>';
  }
  /* 팝업이 열린 뒤 그래프 자리에 봉차트 — 체결 가격에 점선(봉차트의 평균가 선 자리) */
  function hold() { return HOLD || (HOLD = window.NFHold(K, X, NC, D.createElement('div'), { gk: 'as-inv-fav-g', redraw: function () {}, basis: function () { return ''; } })); }
  function chart() {
    var s = D.querySelector('.news-pop:not([hidden]) [data-fav-chart]'); if (!s || s.firstChild || !NC) return;
    var a = s.getAttribute('data-fav-chart').split('|'), m = a[0], t = a[1], H = hold();
    H.list(m).catch(function () {}).then(function () { return H.stock(m, t); }).then(function (f) {
      if (!f || !f.bars || !s.isConnected) return;
      var r = NC.mount('data-favc', a.join('|'), a[4], m === 'us' ? 2 : 0, f.bars, ''); if (!r || !r.__c) return;
      r.__c.d.avg = { price: +a[2], label: a[3] }; s.appendChild(r); NC.show(r, 'D');
    }).catch(function () {});
  }

  /* 목록 — 새 거래 줄(최근 30일 · 5줄 + 접기) + 등록한 투자법 줄(알림 스위치 · 삭제). brief = 순위 화면 위 짧은 칸(읽지 않은 거래 3줄까지 + `전체 보기`) */
  function view(el, bases, last, brief) {
    var title = brief; LAST = last; DRAW = function () { view(el, bases, last, brief); };
    var o = load(); if (!o.l.length) { el.innerHTML = title ? '' : K.favNone + '<a href="' + K.here + '" style="' + K.whiteBtn + 'display:flex;margin:12px 0 8px;text-decoration:none;">가상 투자자 순위 보기</a>'; return; }
    Promise.all(o.l.map(function (f) { return WS[f.id] || (WS[f.id] = X.getJ(bases.map(function (b) { return b + 'bots/' + f.id + '.json'; })).catch(function () { delete WS[f.id]; return null; })); })).then(function (ws) {
      var from = back(last, DAYS), its = [], read = {}; o.r.forEach(function (k) { read[k] = 1; });
      o.l.forEach(function (f, j) { if (!f.on || !ws[j]) return; ws[j].trades.forEach(function (x, i) { var k = key(f.id, x, i); if (x.day >= from) its.push({ f: f, x: x, i: i, k: k, un: x.day > f.seen && !read[k] }); }); });
      its.sort(function (a, b) { return a.x.day < b.x.day ? 1 : a.x.day > b.x.day ? -1 : b.i - a.i; });
      var un = its.filter(function (t) { return t.un; }).length;
      var rows = its.map(function (t, n) {
        var p = K.who[t.f.id], x = t.x, w = why(x.why);
        return '<a role="button" tabindex="0" data-news-pop="fav-' + n + '" data-fav-read="' + esc(t.k) + '" style="display:flex;gap:10px;padding:14px 12px;%S%color:inherit;text-decoration:none;cursor:pointer;' + (t.un ? 'background:#FFFBF5;' : '') + '">' + face(p, 32) +
          '<span style="min-width:0;flex:1 1 auto;"><span style="display:flex;justify-content:space-between;align-items:center;gap:10px;"><span style="display:inline-flex;align-items:center;gap:6px;min-width:0;font-size:15px;line-height:22px;color:#333;">' + (t.un ? K.newMark : '') + '<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + esc(p.n) + '</span></span><span style="flex:none;' + K.small + 'white-space:nowrap;">' + md(x.day) + '</span></span>' +
          '<span style="display:block;margin:4px 0 0;font-size:16px;line-height:24px;font-weight:' + (t.un ? 700 : 400) + ';color:#111;word-break:keep-all;white-space:normal;">' + X.rtag(x.kind) + esc(x.n || x.code) + ' ' + n0(x.qty) + '주</span>' +
          (w ? '<span style="display:block;' + K.small + 'word-break:keep-all;white-space:normal;">' + esc(w) + '</span>' : '') + '</span></a>';
      });
      var join = function (rs) { return rs.map(function (r, i) { return r.replace('%S%', i ? K.sep : ''); }).join(''); };   // 줄 사이 선은 보이는 차례로
      var pops = its.map(function (t, n) { return '<div data-news-pop-body="fav-' + n + '" data-news-pop-title="' + esc((t.x.n || t.x.code) + ' ' + t.x.kind) + '" hidden>' + popBody(t.f.id, t.x) + '</div>'; }).join('');
      var list = !rows.length ? K.favQuiet : rows.length > 5 ? K.foldCard.replace('%A%', function () { return join(rows.slice(0, 5)); }).replace('%B%', function () { return join(rows.slice(5)); }).split('%L%').join('거래 ' + (rows.length - 5) + '건 더 보기') : X.cards(join(rows));
      var favs = o.l.map(function (f, j) {
        var p = K.who[f.id];
        return '<span style="' + K.row + (j ? K.sep : '') + '"><a href="' + K.here + '?n=' + f.id + '" style="display:flex;align-items:center;gap:10px;min-width:0;color:inherit;text-decoration:none;">' + face(p, 32) + '<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;overflow:hidden;text-overflow:ellipsis;">' + esc(p.m) + '</span><span style="display:block;' + K.small + 'overflow:hidden;text-overflow:ellipsis;">' + esc(p.n) + '</span></span></a>' +
          '<span style="flex:none;display:inline-flex;align-items:center;gap:10px;"><span style="' + K.small + '">알림</span>' + K.favSw[f.on ? 'on' : 'off'].split('%ID%').join(f.id) + '<button type="button" data-fav-del="' + f.id + '" style="' + K.back + 'font-family:inherit;padding:6px 10px;font-size:14px;line-height:20px;">삭제</button></span></span>';
      }).join('');
      if (brief) {
        var news = rows.filter(function (r, n) { return its[n].un; });
        el.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:center;margin:20px 0 8px;padding:0 0 0 6px;">' + K.h + '관심 투자법</span><a href="' + K.here + '?v=fav" style="' + K.whiteBtn + 'font-size:14px;padding:6px 12px;text-decoration:none;">전체 보기</a></div>' +
          (news.length ? X.cards(join(news.slice(0, 3))) + (news.length > 3 ? '<p style="margin:0 0 8px;padding:0 6px;' + K.small + '">새 거래 ' + (news.length - 3) + '건 더 있습니다</p>' : '') : '<p style="margin:0 0 8px;padding:0 6px;font-size:15px;line-height:22px;color:#333;">새 거래가 없습니다</p>') + pops;
        return;
      }
      el.innerHTML =
        '<div style="display:flex;justify-content:space-between;align-items:center;min-height:34px;margin:0 0 10px;padding-left:6px;"><span style="display:inline-flex;align-items:center;gap:6px;font-size:15px;line-height:22px;color:#333;">' + (un ? K.newMark + '새 거래 ' + un + '건' : '새 거래가 없습니다') + '</span>' +
        (un ? '<button type="button" data-fav-all style="' + K.whiteBtn + 'font-family:inherit;font-size:14px;padding:6px 12px;">모두 읽음</button>' : '') + '</div>' + list + pops +
        '<div style="margin:24px 0 8px;padding:0 6px;">' + K.h + '등록한 투자법 ' + o.l.length + '개</span></div>' + X.cards(favs);
    });
  }

  D.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-fav-tog],[data-fav-sw],[data-fav-del],[data-fav-all],[data-fav-read]'), o, id; if (!t) return;
    if (t.hasAttribute('data-fav-tog')) return toggle(t.getAttribute('data-fav-tog'), t.getAttribute('data-fav-last'));
    o = load();
    if (t.hasAttribute('data-fav-read')) {   // 줄을 누르면 그 거래는 읽은 것 — 팝업은 테마가 연다, 그 뒤 그래프를 넣는다
      id = t.getAttribute('data-fav-read'); if (o.r.indexOf(id) < 0) { o.r.push(id); o.r = o.r.filter(function (k) { return k.split('|')[1] >= back(LAST || X.today(), DAYS); }); save(o); }
      setTimeout(chart, 0); if (DRAW) DRAW(); return;
    }
    if (t.hasAttribute('data-fav-all')) o.l.forEach(function (f) { if (LAST > f.seen) f.seen = LAST; });
    if ((id = t.getAttribute('data-fav-sw'))) o.l.forEach(function (f) { if (f.id === id) { f.on = f.on ? 0 : 1; if (f.on) f.seen = LAST || f.seen; } });   // 다시 켜면 꺼 둔 동안의 거래는 읽은 것으로
    if ((id = t.getAttribute('data-fav-del'))) o.l = o.l.filter(function (f) { return f.id !== id; });
    save(o); if (DRAW) DRAW();
  }, true);

  return { has: has, btn: btn, view: view, count: function () { return load().l.length; } };
};
