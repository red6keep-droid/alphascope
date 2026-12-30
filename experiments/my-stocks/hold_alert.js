/* 보유 종목의 알림 · 종 한 벌 — window.NFHoldAlert(K, X, HD, S). MY(my_page.js)와 모의투자(invest_open.js)가 같이 쓴다.
     HD = hold_kit.js · S = { H 지금 기록, seen 본 것을 적는 저장 이름 앞부분, news 뉴스 화면이 받아 둔 것(MY), fav 관심 투자자(MY · 내 모의투자) }
     K 에서 쓰는 것 = pill plus box bell popFix note sched(목업) */
window.NFHoldAlert = function (K, X, HD, S) {
  'use strict';
  var NOTE = '#6B7280', esc = X.esc, md = X.md, money = X.money, today = X.today, row = HD.row, order = HD.order;
  function pill(k, t) { return K.pill[k].replace('%T%', esc(t)); }
  function popBody(i, id) { return i.pb ? '<div data-news-pop-body="' + id + '" data-news-pop-title="' + esc(i.pt) + '" hidden>' + (K.popFix || []).reduce(function (h, f) { return h.split(f[0]).join(f[1]); }, i.pb) + '</div>' : ''; }   // 뉴스 팝업 글 — 뉴스 화면 · 하락팩트 줄이 같이 씀
  function schedule() { var G = 'red6keep-droid/alphascope'; return K.sched ? Promise.resolve(K.sched) : X.getJ(['https://raw.githubusercontent.com/' + G + '/gh-pages/schedule.json', 'https://cdn.jsdelivr.net/gh/' + G + '@gh-pages/schedule.json']); }
  function dday(d) { return Math.round((Date.parse(d) - Date.parse(today())) / 864e5); }
  function earn(x) { var e = (HD.F[x.m + x.t] || {}).earn; return e && dday(e) >= 0 ? e : ''; }
  var SOON = 3;   // 일정 알림 = 사흘 전부터 그날까지(D-3 · D-2 · D-1 · D-DAY)
  function dn(d) { var n = dday(d); return n ? 'D-' + n : 'D-DAY'; }
  function mdw(d) { return md(d) + ' (' + '일월화수목금토'.charAt(new Date(d + 'T00:00:00Z').getUTCDay()) + ')'; }
  function alerts(x) {
    var r = row(x), o = [], e = earn(x), n = S.news ? S.news(x) : null, T = 'font-size:14px;line-height:20px;color:#333;white-space:normal;word-break:keep-all;min-width:0;', RW = 'display:flex;align-items:center;gap:8px;min-height:31px;';
    function lv(k, kind, nm, v) { o.push([k + v, '<span style="display:block;">' + pill(kind, nm) + '<span style="display:block;margin-top:4px;' + T + '">종가 ' + money(x.m, r.p) + ' · 적어 둔 ' + nm.slice(0, 3) + ' ' + money(x.m, v) + '</span></span>']); }
    if (r && x.s > 0 && r.p < x.s) lv('s', 'negative', '손절가 아래', x.s);
    if (r && x.g > 0 && r.p > x.g) lv('g', 'positive', '목표가 위', x.g);
    /* 상승팩트 · 하락팩트(목업 · 홈과 같은 말) = 종목 파일의 `good` · `bad`(최근 7일 그 방향 뉴스 건수 + 많아야 5건, stock-quick/down_news.py). 파일에 없거나 7일 넘게 묵었으면 그날 뉴스 화면에서 받아 둔 것 */
    [['good', 'positive', '상승팩트', 'p'], ['bad', 'negative', '하락팩트', 'n']].forEach(function (g) {
      var f = (HD.F[x.m + x.t] || {})[g[0]];
      if (f && !(Date.parse(today()) - Date.parse(f.d) < 7 * 864e5)) f = null;
      var its = f ? f.i.map(function (i) { return { t: i.t, tm: i.tm, w: i.w, pt: i.t, pb: i.p }; }) : n ? n.items.filter(function (i) { return i.k === g[1]; }) : [];
      var num = Math.max(its.length, f ? f.n : (n && n.wk && n.wk[g[1]]) || 0), bp = pill(g[1], g[2] + ' ' + num + '건');   // 건수 = 최근 7일 전체, 펼치면 그 가운데 주요 기사
      if (num && !its.length) o.push([g[3] + '7', '<span style="' + RW + '">' + bp + '<span style="' + T + '">최근 7일 뉴스</span></span>']);
      if (its.length) o.push([g[3] + its[0].tm, '<details data-acc="1"><summary style="' + RW + 'list-style:none;cursor:pointer;"><span style="display:flex;align-items:center;gap:8px;min-width:0;">' + bp + '<span style="' + T + '">최근 7일' + (num > its.length ? ' · 주요 ' + its.length + '건' : ' 뉴스') + '</span></span>' + K.plus + '</summary><span style="display:block;margin:2px 0 0;">' +
        its.map(function (i, j) { var id = 'myal-' + g[3] + x.m + esc(x.t) + '-' + j, ln = !i.pb && i.u && !('pb' in i);   // 누르면 뉴스 화면과 같은 팝업, 팝업 글이 없는 기사만 원문 링크
          return '<span' + (i.pb ? ' data-news-pop="' + id + '" role="button" tabindex="0" aria-haspopup="dialog"' : '') + ' style="display:block;padding:8px 0;' + (i.pb ? 'cursor:pointer;' : '') + (j ? 'border-top:1px solid #E2E8F0;' : '') + '"><' + (ln ? 'a href="' + esc(i.u) + '" target="_blank" rel="noopener"' : 'span') + ' style="display:block;font-size:15px;line-height:22px;color:#111;text-decoration:none;white-space:normal;word-break:keep-all;">' + esc(i.t) + (ln ? '</a>' : '</span>') + '<span style="display:block;margin-top:2px;font-size:13px;line-height:19px;color:' + NOTE + ';">' + esc(i.w) + '</span></span>' + popBody(i, id); }).join('') + '</span></details>']);
    });
    if (e && dday(e) <= SOON) o.push(['e' + e, '<span style="' + RW + '">' + pill('area', dn(e)) + '<span style="' + T + '">실적 발표 ' + mdw(e) + '</span></span>', 1]);   // 셋째 칸 1 = 종을 누르지 않아도 펼쳐 둔다
    return o;
  }

  /* ───────── 가격 | 차트 ───────── */
  var BELL = {}, SCH = null;
  /* 시장 전체 일정(FOMC · 휴장 …) — 사흘 앞까지, 그 시장 탭의 종목 줄 위 한 칸에(관심 투자자 예정 줄도 같은 카드). 일본 · 홍콩만의 일정은 알림 화면에만 있다 */
  function events(m) {
    var o = []; (SCH ? SCH.weeks : []).forEach(function (w) { w.days.forEach(function (d) { var n = dday(d.day); if (n < 0 || n > SOON) return; d.items.forEach(function (i) { if ((i.m || []).indexOf(m) >= 0) o.push({ d: d.day, w: i.w, t: /^\d/.test(i.t) ? i.t : '' }); }); }); });
    return o;
  }
  function eventKeys(m) { return events(m).map(function (i) { return 'c' + i.d + i.w; }); }
  function topBox(m) {
    var h = events(m).map(function (i) {
      return '<span style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding:6px 0;font-size:15px;line-height:22px;color:#111;"><span style="display:flex;align-items:center;gap:8px;min-width:0;">' + pill('area', dn(i.d)) + '<span style="min-width:0;white-space:normal;word-break:keep-all!important;">' + esc(i.w) + '</span></span><span style="flex:none;color:' + NOTE + ';white-space:nowrap;">' + mdw(i.d) + (i.t ? ' ' + i.t : '') + '</span></span>';
    }).join('') + (S.fav ? S.fav.alerts(favMs(m)) : '');
    return h ? '<div data-top-alerts style="margin:0 0 10px;' + K.box + 'padding-top:6px;padding-bottom:6px;">' + h + '</div>' : '';
  }
  function favMs(m) { var ms = order().filter(function (o) { return S.H().h.some(function (x) { return x.m === o; }); }); return [m].concat(m === ms[0] ? ['kr', 'us'].filter(function (o) { return ms.indexOf(o) < 0; }) : []); }   // 관심 투자자 거래를 싣는 탭 = 그 시장 탭, 보유 종목이 없는 시장의 거래는 첫 탭에
  /* 본 것 = 알림 하나마다 따로 이 브라우저에 적는다(뉴스가 새로 붙어도 이미 본 일정은 본 것으로 남게).
     종을 누르면 그 탭의 알림 전부, 저절로 펼쳐진 일정은 화면에 나온 것만으로 본 것 — 다음에 열 때는 닫혀 있고 숫자에도 안 든다. 지금 화면의 열림 · 숫자는 처음 읽은 기록(SEEN)으로 정해 보는 도중에 닫히지 않는다 */
  var SEEN = {};
  function groups(m) { return S.H().h.filter(function (x) { return x.m === m; }).map(function (x) { return alerts(x).map(function (a) { return { k: x.t + a[0], soon: !!a[2] }; }); }).concat(eventKeys(m).concat(S.fav ? S.fav.keys(favMs(m)) : []).map(function (k) { return [{ k: k, soon: true }]; })).filter(function (g) { return g.length; }); }   // 묶음 하나 = 종 숫자 1(종목 하나 · 일정 하나)
  function stored(m) { var v = ''; try { v = localStorage.getItem(S.seen + m) || ''; } catch (e) {} try { var j = JSON.parse(v); return Array.isArray(j) ? j : []; } catch (e) { return v.split(/[,+]/).filter(Boolean); } }   // 목록이 아니면 쉼표로 이어 적던 앞 꼴
  function save(m, ks) { try { localStorage.setItem(S.seen + m, JSON.stringify(ks)); } catch (e) {} }
  function fresh(m) { var o = SEEN[m] || (SEEN[m] = stored(m)); return function (a) { return o.indexOf(a.k) < 0; }; }
  function flat(m) { return [].concat.apply([], groups(m)); }
  /* 사흘 앞 일정이나 관심 투자자의 예정 주문 가운데 아직 안 본 것이 있으면 종을 누르지 않아도 그 글 줄만 펼쳐 둔다 */
  function favOpen(m) { return BELL[m] == null ? flat(m).filter(fresh(m)).some(function (a) { return a.soon; }) : BELL[m]; }
  function shown(x) { var a = alerts(x); return BELL[x.m] == null && favOpen(x.m) ? a.filter(function (i) { return i[2]; }) : a; }
  function bell(m) {
    var g = groups(m); if (!g.length) return '';
    var n = g.filter(function (i) { return i.some(fresh(m)); }).length, on = favOpen(m);
    if (on && BELL[m] == null) { var o = stored(m), add = flat(m).filter(function (a) { return a.soon && o.indexOf(a.k) < 0; }).map(function (a) { return a.k; }); if (add.length) save(m, o.concat(add)); }
    var h = K.bell.replace(/__N__/g, n || g.length).replace('__ON__', on);
    return n ? h : h.replace(/<b>.*?<\/b>/, '');
  }
  function toggle(m) { BELL[m] = !favOpen(m); SEEN[m] = flat(m).map(function (a) { return a.k; }); save(m, SEEN[m]); }
  function load() { return schedule().then(function (s) { SCH = s; }); }
  return { dday: dday, earn: earn, SOON: SOON, dn: dn, mdw: mdw, popBody: popBody, schedule: schedule, load: load, shown: shown, open: favOpen, bell: bell, top: topBox, toggle: toggle };
};
