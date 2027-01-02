/* 모의투자 순위 /p/invest.html — Newfact 가상 투자자 31명. 게시 = publish_invest_page.py(인물 · 투자법 · 디자인 값을 window.NF_INV_K 로 넣어 줌).
   한 페이지가 주소 끝으로 다섯 화면: (없음) 순위 · ?v=why 순위 분석(invest_rank_why.js) · ?v=me 이 브라우저의 독자 모의투자(저장 · 정산 · 주문 = invest_me.js) · ?v=fav 관심 투자법(등록한 가상 투자자의 새 거래 = invest_fav.js) · ?n=char-01 그 사람의 자산 · 거래 · 수익 · 투자자 소개 · 투자법(앞의 셋 = MY 와 같은 hold_kit.js) — 뒤에 &w=hold 가 붙으면 10억원 모의투자 대신 그 사람의 보유 종목 지갑(시작 금액 · 투자법이 다르고 입금이 있다).
   자료 = 공개 브랜치 quick-bots 의 bots.json · bots/<id>.json · hold/<id>.json · how/<투자법>.html · intro/<사람>.html(mock-invest/bots_public.py) + 종목 파일 quick-kr · quick-us(추세 · 등락 · 차트). 독자 순위(K.pub) = board.newfact.app/v1/invest/rank.json(참가를 켠 회원의 별명 · 성적, infra/board writeRank) — 같은 줄에 섞는다. */
(function () {
  'use strict';
  var D = document, ME = /[?&]v=me\b/.test(location.search), R = D.getElementById('nf-inv'), K = window.NF_INV_K; if (!R || !K) return;
  var REP_MIN = 3;
  var LABEL = { '1m': '1개월', '3m': '3개월', ytd: '올해', all: '처음부터' };
  var id = (/[?&]n=([\w-]+)/.exec(location.search) || [])[1]; if (!Object.prototype.hasOwnProperty.call(K.who, id || '')) id = ''; if (id) ME = false;
  var HOLD = !!id && /[?&]w=hold\b/.test(location.search);
  var WHY = !id && /[?&]v=why\b/.test(location.search);   // 순위 분석 — 카드 자료(rank-why.json)를 invest_rank_why.js 가 그린다

  var X = window.NFKit(K), esc = X.esc, n0 = X.n0, wonH = X.wonH, money = X.money, ud = X.ud, md = X.md;   // 공용 = page_kit.js
  var IV = window.NFInvest(K, X), MINE = IV.load(), FAV = window.NFFav(window.NF_FAV_K);   // FAV = 관심 투자자(invest_fav.js) — 한 사람 화면 제목 줄의 별 · 내 모의투자 알림의 예정 주문 줄
  function pct(v, px) { return ud(Math.round(v * 1000), Math.abs(v * 100).toFixed(1) + '%', px || 16); }
  function face(p, z) { return '<img src="' + (p.src || K.face + p.a + '.webp') + '" alt="" width="' + z + '" height="' + z + '" style="flex:none;display:block;width:' + z + 'px;height:' + z + 'px;border-radius:50%;">'; }

  /* 보유 종목 가운데 수익률(평균 매수가 대비)이 가장 높은 하나 — 가상 투자자 줄에만(회원은 별명과 성적만 공개에 동의함). 한 줄을 지키려고 종목 이름은 붙여 쓰고(이 줄만) 넘치면 … 로 줄인다 */
  function best(b) {
    if (!b) return '';
    var v = b.ret * 100, t = Math.abs(v).toFixed(Math.abs(v) < 9.95 ? 1 : 0);
    return '<span style="flex:none;"> · </span><span style="min-width:0;overflow:hidden;text-overflow:ellipsis;">' + esc(b.n.replace(/\s+/g, '')) + '</span><span style="flex:none;"> ' + (+t ? v > 0 ? '+' : '−' : '') + t + '%</span>';
  }

  /* 순위 — 체결이 1건이라도 있는 사람만 등수, 첫 거래 전인 사람은 끝에 */
  function rankList(top, key) {   // 독자 줄 = nick 이 있는 줄. 50위(K.max)까지 처음부터 모두 보인다(접지 않음)
    var on = top.rows.concat(top.people).filter(function (r) { return r.n; }), rank = 0, out = [], pub = IV.pub();
    var line = on.map(function (r) { return [r[key].ret, r]; });
    line.sort(function (a, b) { return b[0] - a[0]; });
    function attr(bg) { return ' data-rk-row style="' + K.row + (out.length ? K.sep : '') + (bg || '') + '"'; }
    function person(r, num, right, sub) {
      var p = r.nick ? { n: r.nick, src: r.ava ? K.ava + r.ava + '.webp' : window.NFBoard ? window.NFBoard.avatar(r) : K.ava + 'a01.webp' } : K.who[r.id], mine = pub && r.pid === pub.pid, box = 'style="flex:1;display:flex;align-items:flex-start;gap:10px;min-width:0;text-decoration:none;color:inherit;">';
      out.push('<span' + attr(mine ? 'background:#FFF7ED;' : '') + '>' + (r.nick ? '<span ' + box : '<a href="' + (mine ? K.here + '?v=me' : K.here + '?n=' + r.id) + '" ' + box) + num + face(p, 32) +
        '<span style="flex:1;min-width:0;"><span style="display:flex;align-items:center;gap:4px;font-size:16px;line-height:24px;font-weight:700;color:#111;">' + esc(p.n) + (r.nick ? r.run > 1 ? '<span style="font-size:14px;font-weight:400;color:' + K.note + ';">' + r.run + '회차</span>' : '' : K.crown) + '<span style="flex:none;margin-left:auto;padding-left:8px;">' + right + '</span></span>' +   // 수익률 = 이름 줄 오른쪽 끝(아랫줄이 카드 끝까지 쓰게)
        (p.m ? '<span style="display:block;font-size:15px;line-height:22px;color:#333;white-space:normal;">' + esc(p.m) + '</span>' : '') + sub + '</span>' + (r.nick ? '</span>' : '</a>') + '</span>');
    }
    line.forEach(function (x) {
      var r = x[1], s;
      rank++; if (rank > K.max) return; s = r[key];
      person(r, '<span style="flex:none;width:28px;' + (rank === 1 ? 'font-size:24px;color:' + K.up + ';' : 'font-size:17px;color:#111;') + 'line-height:24px;font-weight:800;text-align:center;padding-top:4px;">' + rank + '</span>', '<span style="font-family:var(--num);font-size:17px;">' + pct(s.ret, 17) + '</span>',   // 홈 `모의투자 순위` 카드(.iv-pct)와 같은 크기 — 숫자 17 · 삼각형 12
       
        '<span style="display:flex;' + K.small + 'white-space:pre;"><span style="flex:none;">최대하락 ' + (s.worst <= -0.0005 ? '−' : '') + Math.abs(s.worst * 100).toFixed(1) + '%</span>' + (r.nick ? '<span style="flex:none;"> · <span style="' + (s.top_w >= 0.8 ? 'color:' + K.up + ';font-weight:700;' : '') + '">한 종목 ' + (s.top_w * 100).toFixed(0) + '%</span></span>' : best(r.best)) + (s.lev ? ' · 빌린 금액 ' + (s.lev * 100).toFixed(0) + '%' : '') + '</span>');
    });
    top.rows.forEach(function (r) { if (!r.n && rank < K.max) { rank++; person(r, '<span style="flex:none;width:28px;"></span>', '<span style="font-size:15px;font-weight:400;color:' + K.note + ';">첫 거래 전</span>', ''); } });
    return '<div data-cards="1" style="margin:0 0 8px;"><span data-rk-list style="' + K.multi + '"><span data-grid="2" style="display:block;">' + out.join('') + '</span></span></div>';
  }
  /* 내 순위 카드 — 참가를 켠 브라우저만. 50위 밖이어도 참가자 모두의 수익률(rets)로 센다 */
  function mineCard(top, key) {
    var pub = IV.pub(); if (!pub) return '';
    var me = top.people.filter(function (r) { return r.pid === pub.pid; })[0] || (pub.stat && pub.stat.ok ? pub.stat : null), all = top.rows.filter(function (r) { return r.n; }).map(function (r) { return r[key].ret; }).concat(top.rets[key] || []);
    if (!me) return K.rankWait.replace('%T%', pub.stat && pub.stat.n ? md(IV.waitDay()) + '부터 순위에 오릅니다.' : '첫 체결이 되면 순위에 오릅니다.');
    var v = me[key].ret, pos = all.filter(function (x) { return x > v; }).length + 1, n = Math.max(all.length, pos);
    return K.rankCard.replace('%P%', n0(pos)).replace('%N%', n0(n)).replace('%Q%', Math.max(1, Math.round(pos / n * 100))).replace('%V%', pct(v, 19));
  }
  function rankView(top) {
    var by = {}, ks = [], start = top.rows.reduce(function (a, r) { return !a || r.start < a ? r.start : a; }, '');
    ['1m', '3m', 'ytd', 'all'].forEach(function (k) { by[top.rows.concat(top.people).map(function (r) { return r[k].from; }).join()] = k; });   // 시작일이 같아 값이 같은 기간은 하나로(긴 쪽 이름)
    ['1m', '3m', 'ytd', 'all'].forEach(function (k) { for (var x in by) if (by[x] === k) ks.push(k); });
    var same = top.last.slice(0, 4) === start.slice(0, 4), span = same ? start.slice(0, 4) + '.' + md(start) + ' ~ ' + md(top.last) : start.slice(2, 4) + '.' + md(start) + ' ~ ' + top.last.slice(2, 4) + '.' + md(top.last);   // 해가 다르면 두 자리 해로 — 한 줄에 들어가게
    R.innerHTML = '<div data-inv-mine style="margin-top:10px;">' + mineCard(top, ks[0]) + '</div><div style="display:flex;align-items:center;justify-content:space-between;margin:20px 0 8px;padding:0 6px;"><span style="' + K.small + '">' + span + '</span><a href="' + K.rankWhy + '" style="' + K.go + 'display:inline-flex;align-items:center;height:36px;padding:0 12px;font-size:14px;line-height:20px;text-decoration:none;">모의투자 순위 분석</a></div>' +   // 기간 = 왼쪽 · 오른쪽 = 순위 분석으로 가는 버튼

      (ks.length < 2 ? '' : '<div class="wg-sw" style="margin-bottom:8px;"><div class="mkt-tabs seg-row" role="tablist">' + ks.map(function (k, i) { return '<button class="seg" type="button" role="tab" data-inv-k="' + k + '" aria-selected="' + !i + '">' + LABEL[k] + '</button>'; }).join('') + '</div></div>') +
      '<div data-inv-list>' + rankList(top, ks[0]) + '</div>' + K.rankSay;
    R.addEventListener('click', function (e) {
      var b = e.target.closest('[data-inv-k]'); if (!b) return;
      [].forEach.call(R.querySelectorAll('[data-inv-k]'), function (x) { x.setAttribute('aria-selected', String(x === b)); });
      draw(b.getAttribute('data-inv-k'));
    });
    function draw(k) { R.querySelector('[data-inv-list]').innerHTML = rankList(top, k); R.querySelector('[data-inv-mine]').innerHTML = mineCard(top, k); }
    if (top.people.some(function (r) { return !r.ava; })) X.until(function () { return window.NFBoard; }).then(function () { var b = R.querySelector('[data-inv-k][aria-selected="true"]'); draw(b ? b.getAttribute('data-inv-k') : ks[0]); }, function () {});   // 그림을 고르지 않은 회원 = 댓글과 같은 그림(별명으로 정함)
  }

  /* 거래 이유 — 기록의 숫자에 단위를 붙인다(invest_fav.js 와 같은 함수) */
  function why(t) { return FAV.why(t); }
  /* 한 사람의 자산 · 거래 · 수익 = MY 와 같은 화면 한 벌(hold_kit.js). 공개 기록을 MY 의 저장 꼴({h, log, fx})로 바꿔 넘긴다 */
  function book(w) {
    var at = {}, log = [], GONE = '거래가 멈춰 마지막 종가로 정리';
    w.trades.map(function (x, i) { return { d: x.day, i: i + 1, x: x }; }).concat(w.events.filter(function (e) { return e.kind === '분할 고침'; }).map(function (e) { return { d: e.day, i: 0, e: e }; }))
      .sort(function (a, b) { return a.d < b.d ? -1 : a.d > b.d ? 1 : a.i - b.i; }).forEach(function (r) {
        if (r.e) {   // 주식 분할 — 봉 자료는 지난날까지 고쳐져 오므로 앞 기록의 보유 수량 · 평균도 같은 비율로
          var k = r.e.qty / r.e.qty_from; log.forEach(function (l) { if (l.t === r.e.code) { l.rq *= k; l.ra /= k; l.sk = (l.sk || 1) * k; } }); ['kr', 'us'].forEach(function (m) { var c = at[m + r.e.code]; if (c) { c.q *= k; c.a /= k; } }); return;
        }
        var x = r.x, c = at[x.mkt + x.code] || (at[x.mkt + x.code] = { q: 0, a: 0 }), pa = c.a, buy = x.kind === '매수', gone = !buy && x.kind !== '매도' && x.kind !== '강제 매도';
        if (buy) { c.a = (c.q * c.a + x.qty * x.px) / (c.q + x.qty); c.q += x.qty; } else c.q = Math.max(0, c.q - x.qty);
        log.push({ d: x.day, k: buy ? 'buy' : 'sell', m: x.mkt, t: x.code, q: x.qty, p: x.px, pa: pa, rq: c.q, ra: c.a, fe: x.fee || 0, tx: x.tax || 0, w: x.why || '', x: gone ? null : x, n: gone ? GONE : x.say ? x.say : (x.kind === '강제 매도' ? '강제 매도 · ' : '') + why(x.why) });
      });
    var fx = {}; fx[w.equity.length ? w.equity[w.equity.length - 1][0] : w.start] = w.fx;
    return { h: w.pos.map(function (x) { return { m: x.m, t: x.t, q: x.qty, a: x.avg }; }), log: log, cash: null, fx: fx };
  }
  /* me = 독자 모의투자(IV) — 주문 단추 · 미체결 · 환전 · 설정이 더 있다. 없으면 가상 투자자 */
  function whoView(top, w, me) {
    var info = {}, IT = '', n = w.now, days = w.equity.map(function (e) { return e[0]; }), box = function (i) { return R.querySelector('[data-inv="' + i + '"]'); }, H = book(w);
    w.trades.forEach(function (x) { info[x.mkt + x.code] = { n: x.n, lg: x.lg }; });
    w.pos.forEach(function (x) { info[x.m + x.t] = { n: x.n, lg: x.lg, p: x.last, day: x.day }; });
    function AL_ON(f) { return me ? f : null; }   // 알림 · 종 = 내 모의투자만(가상 투자자 화면에는 없음)
    var HD = window.NFHold(K, X, window.NFCandle, R, {
      gk: 'as-inv-grand', tradeTop: true, redraw: function () { draw(); }, until: top.day, per: days.length < 63 ? '일별' : '월별',
      row: function (x, r, f) {   // 종가 = 이 기록이 평가한 값 그대로, 오늘 등락 = 같은 날의 종목 목록 값(MY 와 같은 값), 없으면 같은 날 봉
        var o = info[x.m + x.t] || {}, b = f && f.bars, z = b && b.length > 1 && b[b.length - 1];
        return { n: o.n || (r && r.n) || x.t, lg: o.lg || (r && r.lg), u: r && r.u, p: o.p, r: r && r.r != null && (HD.L[x.m] || {}).d === o.day ? r.r : z && z[0] === o.day ? (z[4] / b[b.length - 2][4] - 1) * 100 : null };
      },
      basis: function (fx) { return X.tip((me ? '' : K.whoSay[HOLD ? 1 : 0] + '\n') + K.basisTip) + '<span style="white-space:nowrap;">종가 기준 · 1달러 ' + n0(fx) + '원 ·</span> <span style="white-space:nowrap;">추세 200일 평균선</span>'; },
      flowAll: w.trades.length ? { days: days, me: w.unit ? w.unit.map(function (e) { return X.r1(e[1] * 100); }) : w.equity.map(function (e) { return X.r1((e[1] / w.seed - 1) * 100); }), mk: null } : null,
      flowNames: { all: '자산', us: '미국 종목', kr: '한국 종목' }, flowAllName: HOLD ? '수익률(%)' : '처음 10억원 대비 수익률(%)', flowAllTip: '전체에는 현금이 들어갑니다.' + (HOLD ? ' 새로 넣은 금액은 수익으로 세지 않습니다.' : ''), flowFrom: HOLD ? '투자를 시작한 날' : '모의투자를 시작한 날', flowNone: w.trades.length ? X.retry('종가를 불러오지 못했습니다') : K.blank.flow.replace('%N%', ''),
      why: me ? null : function (l) {   // 가상 투자자의 매수 · 매도 줄 — 펼치면 이유 글과 그래프
        return l.x ? FAV.box(l.x, w.trades) : null;
      },
      divTip: K.divTip, alerts: AL_ON(function (x) { return AL.shown(x); }), bell: AL_ON(function (m) { return AL.bell(m); }), bellOn: AL_ON(function (m) { return AL.open(m); }), top: AL_ON(function (m) { return AL.open(m) ? AL.top(m) : ''; }),
      divs: function (f, t) { return w.events.filter(function (e) { return e.kind === '배당' && e.day >= f && e.day <= t; }).map(function (e) { return { x: { m: e.mkt || (/^\d/.test(e.code) ? 'kr' : 'us'), t: e.code }, d: e.day, q: e.qty, v: e.per, net: e.net }; }).reverse(); },
      paid: function (card, open) {
        var y = top.last.slice(0, 4), rs = [['매매 수수료', w.cost.fee], ['환전 비용', w.cost.fx], ['증권거래세', w.cost.tax], ['미국 주식 양도세 (예상)', Math.max(0, (w.tax.gain[y] || 0) - 25e5) * .22]].concat(w.cost.interest ? [['빌린 금액의 이자', w.cost.interest]] : []);
        return w.trades.length ? card('낸 수수료 · 세금', K.paidTip, rs, open) : '';
      } });
    HD.use(H); HD.setFx(w.fx);
    var AL = window.NFHoldAlert(K, X, HD, { H: function () { return H; }, seen: 'as-alert-seen-iv-', fav: me ? FAV : null });
    function cashTab() {
      var r = function (k, v, sub) { return '<span style="' + K.row + '%S%"><span><span style="display:block;font-size:16px;line-height:24px;color:#111;">' + k + '</span>' + (sub ? '<span style="display:block;' + K.small + '">' + sub + '</span>' : '') + '</span><span style="font-size:16px;line-height:24px;">' + v + '</span></span>'; };
      return X.cards([r('원화', wonH(n.krw, 16)), r('달러', money('us', n.usd), n.usd ? '원화로 약 ' + wonH(n.usd * w.fx, 14, 1) : '')].concat(n.loan ? [r('빌린 금액', wonH(n.loan, 16))] : []).map(function (h, i) { return h.replace('%S%', i ? K.sep : ''); }).join('') + (me ? (n.usd ? K.fxBtns : K.fxKrw) : '')) + (HOLD ? puts() : '');
    }
    function held(m) { return H.h.some(function (x) { return x.m === m; }); }
    function pane() { HD.home(); var p = box(0).querySelector('[data-inv-p]'); p.innerHTML = IT === 'cash' ? (me ? me.pending('fx') : '') + cashTab() : (me && IT !== 'flow' ? me.pending(IT) : '') + (IT === 'flow' || held(IT) ? HD.view(IT) : ''); HD.after(p); }
    function puts() {   // 넣은 금액 — 시작 금액과 입금(최근 것부터 12건)
      var xs = w.events.filter(function (e) { return e.kind === '입금'; }).slice(-12).reverse().map(function (e) { return [e.day, e.memo || '입금', e.amt]; }).concat([[w.start, '시작 금액', w.seed]]);
      return '<div style="margin:24px 0 8px;padding:0 6px;">' + K.h + '넣은 금액 ' + wonH(w.put, 15) + '</span></div>' + X.cards(xs.map(function (x, i) {
        return '<span style="' + K.row + (i ? K.sep : '') + '"><span><span style="display:block;font-size:16px;line-height:24px;color:#111;">' + esc(x[1]) + '</span><span style="display:block;' + K.small + '">' + x[0].replace(/-/g, '.') + '</span></span><span style="font-size:16px;line-height:24px;">' + wonH(x[2], 16) + '</span></span>';
      }).join(''));
    }
    var CARD = { total: n.equity, base: HOLD ? w.put : w.seed, cash: n.krw + n.usd * w.fx, loan: n.loan, spent: HOLD ? 0 : w.cost.fee + w.cost.fx + w.cost.tax + (w.cost.interest || 0), taxed: w.cost.tax > 0 };
    if (!HOLD) { CARD.name = '모의투자 자산'; CARD.icon = K.icon.inv; }   // 모의투자 지갑(가상 투자자 · 내 모의투자)은 카드 이름과 과녁 그림으로 알린다 — 가상 투자자의 개인 자산 지갑 · MY 는 총 자산
    function draw() {
      report();
      if (me) { box(3).innerHTML = me.setting(); }
      CARD.fresh = me && !H.h.length && !w.trades.length && !me.pending();
      if (CARD.fresh) {   // 아직 주문 전 — 확정 목업(mock_my_page.invest_new)의 차례
        HD.home(); box(0).innerHTML = HD.grand(CARD) + K.first + K.firstCash.replace('%W%', wonH(n.krw, 16)).replace('%D%', money('us', n.usd)).replace('%B%', n.usd ? K.fxBtns : K.fxKrw);
        box(1).innerHTML = K.none.trade; box(2).innerHTML = K.none.profit; return;
      }
      var wait = me && !H.h.length;   // 보유 종목이 없는데 주문 · 거래는 있을 때. 미체결은 보유 종목이 있든 없든 그 시장 탭(환전은 현금 탭) 안
      var T = HD.order().filter(function (m) { return held(m) || (me && me.pending(m)); }).map(function (m) { return [m, m === 'us' ? '미국' : '한국']; }).concat([['flow', '자산'], ['cash', '현금']]);
      if (!T.some(function (t) { return t[0] === IT; })) IT = wait && T.length === 2 ? 'cash' : T[0][0];
      HD.home();
      box(0).innerHTML = HD.grand(CARD) + X.tabs('data-inv-t', T, IT, true) + '<div data-inv-p></div>';
      pane();
      box(1).innerHTML = (me ? me.pending() : '') + (w.trades.length ? HD.view('trade') : wait && me.pending() ? '' : K.none.trade); box(2).innerHTML = (w.trades.length ? HD.view('profit') : K.none.profit);
    }
    /* 투자분석 탭 = MY `투자분석`과 같은 카드(my_report.js) — 분할 앞 기록은 봉 자료에 맞춰 수량 · 가격을 고치고, 환율은 매수 · 매도한 날 것 */
    var FD = Object.keys(top.fx || {}).sort(), fxDay = function (d) { var v = 0; FD.forEach(function (x) { if (x <= d || !v) v = top.fx[x].us; }); return v || w.fx; };
    var RB = { h: H.h, log: H.log.map(function (l) { var k = l.sk || 1, o = {}; Object.keys(l).forEach(function (z) { o[z] = l[z]; }); o.q *= k; o.p /= k; o.pa /= k; if (l.m === 'us') o.fx = fxDay(l.d); return o; }) };
    var RN = { K: K, price: function (x) { return (info[x.m + x.t] || {}).p || 0; }, H: function () { return RB; }, F: HD.F, B: HD.B, fxAt: fxDay, name: HD.name, line: HD.line, krw: HD.krw, order: HD.order, dayMove: HD.dayMove, toEnd: HD.toEnd, ud: X.ud, r1: X.r1, pctS: X.pctS, wonH: wonH,
      today: function () { return me ? X.today() : top.last; }, sector: function (x) { var l = HD.L[x.m] || { by: {}, etf: {} }, r = l.by[x.t]; return (r && r.s) || (l.etf[x.t] ? 'ETF' : '기타'); }, words: K.repWords.concat(me ? [] : K.repWordsWho) };
    function report() {   // 내 모의투자 = 매수 · 매도가 REP_MIN 번씩 쌓이면 네 탭이 한꺼번에 열린다. 가상 투자자는 거래가 있으면 연다
      var b = box('r'), cn = function (k) { return w.trades.filter(function (x) { return (x.kind === '매수') === k; }).length; }, on = me ? cn(true) >= REP_MIN && cn(false) >= REP_MIN : w.trades.length;
      b.innerHTML = on ? '<div data-inv-rep></div>' : me ? K.none.repWait.replace('%B%', cn(true)).replace('%S%', cn(false)) : K.none.report; if (on) window.nfMyReport(b.querySelector('[data-inv-rep]'), RN);
    }
    if (me) me.use(HD, draw);
    R.addEventListener('click', function (e) {
      if (e.target.closest('[data-hbell]')) { AL.toggle(IT); pane(); return; }
      var b = e.target.closest('[data-inv-t]'); if (!b) return; IT = b.getAttribute('data-inv-t');
      [].forEach.call(R.querySelectorAll('[data-inv-t]'), function (x) { x.setAttribute('aria-selected', String(x === b)); }); pane();
    });
    draw();
    var ms = me ? ['us', 'kr'] : HD.mkts(), quiet = function (p) { return p.catch(function () {}); };   // 종목 주소 · 추세 · 등락 · 차트는 뒤에 — 못 받아도 성적은 그대로 보인다
    Promise.all(ms.map(HD.list).map(quiet)).then(function () { return Promise.all(HD.allStocks().map(function (x) { return HD.stock(x.m, x.t); }).concat(ms.map(HD.bench)).map(quiet)); }).then(draw);
    if (me && H.h.length) AL.load().then(function () { draw(); }).catch(function () {});   // 사흘 앞 주요 일정 — 못 받으면 그 줄만 없다
    if (!me) FAV.hold = K;   // 매수 이유 팝업의 가격 그래프가 이 화면의 디자인 값을 쓴다
    if (me) { FAV.hold = K; FAV.changed = function () { if (H.h.length) draw(); }; FAV.list(R.querySelector('[data-inv-fav]')); }   // `관심투자자` 탭 — 담기 · 알림 스위치를 바꾸면 자산 탭의 알림 줄도 다시 그린다
    if (me && H.h.length) FAV.prime().then(function () { draw(); });   // 관심 투자자의 매수예정 · 매도예정 — MY 보유 종목과 같은 줄 · 같은 팝업
    return HD;
  }

  /* 투자자 · 투자법 탭 = 자기소개 페이지 · 투자법 소개 글 그대로 — 글은 intro/<사람>.html · how/<투자법>.html 에서. 한국 · 미국 투자법이 다르면 투자법 아래 하위 탭 둘 */
  function piece(bases, el, f) {
    el.setAttribute('data-f', f);
    fetchT(bases.map(function (x) { return x + f + '.html'; })).then(function (h) { if (el.getAttribute('data-f') === f) { el.innerHTML = h; window.dispatchEvent(new Event('resize')); } }, function () { el.innerHTML = X.retry('지금은 불러오지 못했습니다'); });
  }
  function textView(bases) {
    var p = K.who[id], how = HOLD ? p.hold : p.how, el = R.querySelector('[data-inv="4"]'), put = function (k) { piece(bases, el.querySelector('[data-inv-how]'), 'how/' + how[k][1]); };
    R.querySelector('[data-inv="3"]').innerHTML = '<div class="pc-wrap" data-inv-intro></div>'; piece(bases, R.querySelector('[data-inv-intro]'), 'intro/' + id);
    el.innerHTML = (how.length > 1 ? X.tabs('data-inv-m', how.map(function (x, i) { return [i, x[0]]; }), 0) : '') + '<div class="pc-wrap" data-inv-how></div>' + K.ways; put(0);
    el.addEventListener('click', function (e) { var b = e.target.closest('[data-inv-m]'); if (!b) return; [].forEach.call(el.querySelectorAll('[data-inv-m]'), function (x) { x.setAttribute('aria-selected', String(x === b)); }); put(+b.getAttribute('data-inv-m')); });
  }
  function fetchT(us) { return us.reduce(function (p, u) { return p.catch(function () { return fetch(u).then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }); }); }, Promise.reject()); }

  function ready(f) { if (D.readyState === 'complete') f(); else window.addEventListener('load', function () { setTimeout(f, 0); }); }   // 테마가 제목 줄을 만든 뒤
  window.addEventListener('load', function () { D.documentElement.classList.add('inv-ready'); });   // 탭이 만들어지지 않아도 숨긴 칸(WHO_CSS)을 푼다
  /* 뼈대는 바로 — 테마의 탭 · 제목 장치(글 끝)보다 먼저 돈다 */
  R.innerHTML = WHY ? K.rw.head + '<div style="min-height:100vh;margin-top:10px;"></div>' : ME ? (MINE ? K.shellMe : K.start) : id ? K.shell.replace('%BACK%', K.here).replace('%NAME%', esc(K.who[id].n)) : '<div style="min-height:100vh;margin-top:10px;"></div>';
  if (!(ME && MINE)) X.share(true);   // 순위 · 가상 투자자 한 사람 · 시작 전 소개 = 누가 열어도 같은 화면이라 공유 버튼을 둔다
  if (ME || id || WHY) X.shareUrl(WHY ? 'v=why' : ME ? 'v=me' : 'n=' + id + (HOLD ? '&w=hold' : ''));
  if (ME && MINE && IV.from()) return;   // 종목 페이지에서 온 독자 — 시작한 뒤 그 종목으로 돌아간다
  if (ME) {
    D.title = '모의투자 - Newfact';
    D.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('[data-mi-go]') && !IV.load()) { IV.begin(); IV.from(true); } }, true);   // 시작 단추 — 움직임이 끝나면 이 주소를 다시 연다
  }
  if (id) {
    D.documentElement.classList.add('inv-who');   // 한 사람 화면만의 제목 줄 · 탭 줄 모양(publish_invest_page.WHO_CSS)
    D.title = K.who[id].n + ' 모의투자 - Newfact';
    ready(function () { X.titleWho('span', face(K.who[id], 32), K.who[id].n); FAV.title(id);
      var t = D.querySelector('.title-share'); if (!t) return;
      t.addEventListener('click', function () { var g = D.querySelector('img[data-share-img]'); if (g) g.src = g.src.replace(/share_[^/]*$/, 'share_investor_' + id + '.jpg'); });   // 카카오톡 그림 = 그 사람 장면 그림(누를 때 받는다)
    });   // 제목 줄 = MY 와 같은 꼴(얼굴 + 이름)
  }

  var AT = X.bases('quick-bots', K.local);
  if (id) AT.then(textView);
  if (WHY) {
    D.title = '모의투자 순위 분석 - Newfact';
    var OP = K.pub ? X.getJ([K.pub.replace('rank.json', 'open.json')]).catch(function () { return null; }) : null;   // 지금 성적표를 공개 중인 회원 — 카드 자료의 회원 별명을 이 목록으로 거른다
    AT.then(function (bases) { return Promise.all([X.getJ(bases.map(function (b) { return b + 'rank-why.json'; })), OP]); }).then(function (x) {
      var d = x[0];
      var HD = window.NFHold(K, X, window.NFCandle, R, { redraw: function () {}, basis: function () { return ''; }, gk: 'as-rw-' });   // 선 그래프 부품만 빌린다
      D.documentElement.classList.add('inv-ready'); window.NFRankWhy(K, X, R, HD.line).draw(d, x[1]);
    }).catch(function (e) { if (window.console) console.error('[순위 분석]', e); R.innerHTML = X.retry('지금은 불러오지 못했습니다'); });
  }
  else if (!ME || MINE) AT.then(function (bases) { return Promise.all(['bots.json'].concat(id ? (HOLD ? 'hold/' : 'bots/') + id + '.json' : []).map(function (f) { return X.getJ(bases.map(function (b) { return b + f; })); })); })
    .then(function (x) {
      if (!ME) {
        if (id && x[0].hold) ready(function () {   // 두 지갑 — 제목 줄 전체 메뉴 앞 버튼이 다른 지갑을 연다(보던 탭 그대로)
          var b = X.titleBtn(X.textBtn(HOLD ? '모의투자' : '개인자산')); if (b) b.onclick = function () { var t = R.querySelector('.rt-tab[aria-selected="true"]') || D.querySelector('.rt-tab[aria-selected="true"]'); location.replace(K.here + '?n=' + id + (HOLD ? '' : '&w=hold') + (t ? '#tab-' + encodeURIComponent(t.textContent.trim()) : '')); };
        });
        if (id) return void whoView(x[0], x[1]);
        var none = { rows: [], rets: {} }, mine = IV.pub();   // 독자 순위를 못 받아도 가상 투자자 순위는 그대로
        return Promise.all([K.pub ? X.getJ([K.pub]).catch(function () { return none; }) : none, mine ? IV.sync() : null]).then(function (y) { x[0].people = y[0].rows; x[0].rets = y[0].rets; IV.rate(x[0]); rankView(x[0]); });
      }
      return IV.sync().then(function (a) { return IV.settle(x[0]).then(function (b) { return IV.told().concat(a, b); }); }).then(function (ls) {
        var HD = whoView(x[0], IV.file(), IV); IV.said(); if (ls.length) Promise.all(['us', 'kr'].map(function (m) { return HD.list(m).catch(function () {}); })).then(function () { IV.filled(ls); });
      });
    })
    .catch(function (e) { if (window.console) console.error('[모의투자]', e); var bs = R.querySelectorAll(ME ? '[data-inv]' : '[data-inv="0"]'); [].forEach.call(bs.length ? bs : [R], function (b) { b.innerHTML = X.retry('지금은 불러오지 못했습니다'); }); });
})();
