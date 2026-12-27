/* 모의투자 정산 엔진(브라우저) — settle.py 와 같은 계산. 규칙 설명 · 근거는 settle.py 맨 위에 있고, 둘 중 하나를 고치면 다른 쪽도 고친 뒤
   `python3 experiments/mock-invest/test_settle_js.py` 로 대조한다(같은 입력 → 기록 줄 · 지갑이 모두 같아야 한다).
   여기 없는 것 = 대출(신용융자) · 입금 · 출금 — 독자 모의투자는 쓰지 않는다.
   window.NFSettle(cal, clock) → {newWallet, value, heldOn, settle, …}. cal = {kr: [쉬는 날], us: [쉬는 날]}(토 · 일은 적지 않는다) · clock = {half: 미국 단축일, exam: 한국 수능일}
   맨 아래 tag · canCancel · replay · stats = 독자 모의투자(브라우저 my-stocks/invest_me.js)와 독자 순위 정산(readers.js)이 같이 쓰는 것 — 주문 시각 → 체결 날, 밀린 날 차례로 정산, 성적 */
(function (W) {
  'use strict';
  var FEE = { kr: 0.00015, us: 0.0025 }, KR_SELL_TAX = 0.0020, FX_COST = 0.01, US_TAX_FREE = 2500000, US_TAX_RATE = 0.22, US_SETTLE_SESSIONS = 2,
    TAX_LATE_PER_DAY = 0.00022, SPLIT_GAP = 0.2, DIV_TAX = { kr: 0.154, us: 0.15 }, DIV_PAY_DAYS = 30, DIV_KEEP_DAYS = 400, GONE_SESSIONS = 10, GONE = ['상장폐지', '명단에서 빠짐'];
  function rd(x, n) {   // 파이썬 round — 딱 반이면 짝수 쪽
    n = n || 0; var p = Math.pow(10, n), two = x * Math.pow(2, n + 1);
    if (two === Math.floor(two)) { var y = Math.abs(x) * p, f = Math.floor(y); if (y - f === 0.5) return (x < 0 ? -1 : 1) * (f % 2 ? f + 1 : f) / p; }
    return +x.toFixed(n) || 0;
  }
  function fdiv(a, b) { var m = a % b, d = (a - m) / b, f = Math.floor(d); return d - f > 0.5 ? f + 1 : f; }   // 파이썬 // (둘 다 양수)
  function cent(x) { return Math.ceil(x * 100 - 1e-9) / 100; }
  function won(x) { return Math.ceil(x - 1e-9) || 0; }
  function ms(d) { return Date.parse(d + 'T00:00:00Z'); }
  function plus(d, n) { return new Date(ms(d) + n * 864e5).toISOString().slice(0, 10); }
  function days(a, b) { return Math.round((ms(b) - ms(a)) / 864e5); }
  function vals(o) { return Object.keys(o).map(function (k) { return o[k]; }); }

  W.NFSettle = function (cal, clock) {
    function open(m, d) { var w = new Date(ms(d)).getUTCDay(); return w > 0 && w < 6 && cal[m].indexOf(d) < 0; }
    function addSessions(m, d, n) { var s = n < 0 ? -1 : 1; n = Math.abs(n); while (n) { d = plus(d, s); if (open(m, d)) n--; } return d; }
    function onOrAfter(m, d) { while (!open(m, d)) d = plus(d, 1); return d; }

    function newWallet(id, day, krw) {
      return { id: id, start: day, 'in': krw || 1e9, out: 0, krw: krw || 1e9, usd: 0, pos: {}, orders: [], loans: [], tax: { wait: [], gain: {}, paid: {}, unpaid: 0, unpaid_day: null },
        divs: [], call: null, end: null, done: {}, seq: 0, credit: false };
    }
    function value(w, fx) {
      var kr = 0, us = 0, lost = 0, top = 0;   // lost = 더하며 버려진 끝자리 — 서버(파이썬 3.12 sum)와 같은 덧셈이라야 반올림이 1원도 다르지 않다
      vals(w.pos).forEach(function (p) { var v = p.qty * p.last, s; if (p.mkt === 'kr') kr += v; else { s = us + v; lost += Math.abs(us) >= Math.abs(v) ? us - s + v : v - s + us; us = s; } top = Math.max(top, v * (p.mkt === 'us' ? fx : 1)); });
      us += lost; var gross = kr + us * fx + w.krw + w.usd * fx, eq = gross - w.tax.unpaid;
      return { equity: rd(eq), kr: rd(kr), us: rd(us, 2), krw: rd(w.krw), usd: rd(w.usd, 2), loan: 0, fx: fx, top_w: top && gross > 0 ? rd(top / gross, 4) : 0, lev: eq > 0 ? 0 : null };
    }
    function heldOn(records, code, ex) {   // 배당락일 전날 마감 뒤 갖고 있던 수량
      var q = 0; records.forEach(function (x) {
        if (x.code !== code || x.day >= ex) return;
        if (x.kind === '매수') q += x.qty; else if (x.kind === '매도' || GONE.indexOf(x.kind) >= 0) q -= x.qty; else if (x.kind === '분할 고침') q = x.qty;
      }); return q;
    }

    /* 한 시장의 하루 — o = {closes, fx, orders, sameDay, fxHist, divs, gone}, 돌려주는 값 = {w 새 지갑, lines 기록 줄} */
    function settle(wallet, market, day, o) {
      var w = JSON.parse(JSON.stringify(wallet)), lines = [], closes = o.closes, fx = o.fx, hist = {}, t = w.tax;
      if (w.end || (w.done[market] || '') >= day) return { w: w, lines: lines };
      Object.keys(o.fxHist || {}).forEach(function (k) { hist[k] = o.fxHist[k]; }); hist[day] = fx;
      function log(kind, kw) { var x = { day: day, mkt: market, id: w.id, kind: kind }; Object.keys(kw).forEach(function (k) { x[k] = kw[k]; }); lines.push(x); }
      function fxAt(d) { if (d in hist) return hist[d]; var b = Object.keys(hist).filter(function (k) { return k <= d; }).sort(); return b.length ? hist[b[b.length - 1]] : fx; }

      function sell(code, qty, px, why, memo, gone) {
        var p = w.pos[code], gross, fee, tax, net; qty = Math.min(qty, p.qty); if (qty <= 0) return; gross = qty * px;
        if (p.mkt === 'kr') {
          fee = gone ? 0 : won(gross * FEE.kr); tax = gone || p.etf ? 0 : won(gross * KR_SELL_TAX); net = gross - fee - tax; w.krw += net;
          log(gone || '매도', { code: code, qty: qty, px: px, fee: fee, tax: tax, net: net, gain: rd(net - qty * p.avg), why: why, memo: memo });
        } else {
          fee = gone ? 0 : cent(gross * FEE.us); net = rd(gross - fee, 2); w.usd = rd(w.usd + net, 2);
          var cost = [], need = qty, stl = addSessions('us', day, US_SETTLE_SESSIONS);
          p.lots.forEach(function (l) {
            if (need <= 0) return; var take = Math.min(l.qty, need);
            cost.push({ usd: rd(take * l.px + l.fee * take / l.qty0, 4), fx: l.fx, settle: l.settle }); l.qty -= take; need -= take;
          });
          p.lots = p.lots.filter(function (l) { return l.qty > 0; });
          t.wait.push({ day: day, settle: stl, code: code, qty: qty, usd: net, cost: cost });
          log(gone || '매도', { code: code, qty: qty, px: px, fee: fee, net: net, settle: stl, gain: rd(net - qty * p.avg, 2), why: why, memo: memo });
        }
        p.qty -= qty; if (p.qty === 0) delete w.pos[code];
      }
      function buy(x, px) {
        var m = x.mkt, code = x.code, want = x.qty, f = FEE[m], q, fee, lot = null, need, short, swap;
        if (m === 'kr') {
          q = Math.min(want, fdiv(w.krw, px * (1 + f)));
          if (q > 0) { fee = won(q * px * f); w.krw -= q * px + fee; }
        } else {
          for (q = want; q > 0;) {
            fee = cent(q * px * f); need = rd(q * px + fee, 2); short = Math.max(0, rd(need - w.usd, 2)); swap = won(short * fx * (1 + FX_COST));
            if (swap <= w.krw) break;
            q = Math.min(q - 1, fdiv(w.usd + w.krw / (fx * (1 + FX_COST)), px * (1 + f)));
          }
          if (q > 0) {
            if (short > 0) { w.krw -= swap; w.usd = rd(w.usd + short, 2); log('환전', { frm: 'krw', krw: swap, usd: short, fx: fx, cost: rd(swap - short * fx) }); }
            w.usd = rd(w.usd - need, 2);
            lot = { qty: q, qty0: q, px: px, fee: fee, day: day, settle: addSessions('us', day, US_SETTLE_SESSIONS), fx: null };
          }
        }
        if (!(q > 0)) { log('취소', { code: code, qty: want, why: '금액이 모자라 매수하지 못함' }); return; }
        var p = w.pos[code] = w.pos[code] || { mkt: m, qty: 0, avg: 0, lots: [], last: px, last_day: day, day0: day };
        p.avg = (p.avg * p.qty + q * px) / (p.qty + q); p.qty += q; if (lot) p.lots.push(lot); if (x.etf) p.etf = true;
        log('매수', { code: code, qty: q, px: px, fee: fee, loan: 0, why: x.why || '', memo: x.memo || '', part: q < want });
      }

      // 1. 분할
      Object.keys(o.sameDay || {}).forEach(function (code) {
        var p = w.pos[code], old = o.sameDay[code], r, exact, q, odd; if (!p || p.mkt !== market || !old) return;
        r = p.last / old; if (Math.abs(r - 1) <= SPLIT_GAP) return;
        exact = p.qty * r; q = Math.trunc(exact + 1e-9); odd = (exact - q) * old; p.avg /= r;
        p.lots.forEach(function (l) { l.px /= r; l.qty = rd(l.qty * r, 6); l.qty0 = rd(l.qty0 * r, 6); });
        if (market === 'kr') w.krw += rd(odd); else w.usd = rd(w.usd + odd, 2);
        log('분할 고침', { code: code, ratio: rd(r, 4), qty_from: p.qty, qty: q, odd: rd(odd, 2) }); p.qty = q; p.last = old;
      });
      // 1-1. 배당
      (o.divs || []).forEach(function (d) {
        if (days(d.ex, day) > DIV_KEEP_DAYS) return;   // 받은 기록을 지운 뒤 같은 배당을 다시 받지 않게
        var old = w.divs.filter(function (b) { return b.key === d.key; })[0];
        if (!old && d.ex <= day && d.qty > 0) {
          var pay = plus(d.ex, DIV_PAY_DAYS); w.divs.push({ key: d.key, code: d.code, ex: d.ex, per: d.per, qty: d.qty, mkt: market, pay: pay, paid: null });
          log('배당 예정', { code: d.code, ex: d.ex, qty: d.qty, per: d.per, pay: pay });
        } else if (old && !old.paid && old.per !== d.per) { log('배당 고침', { code: d.code, ex: d.ex, per_from: old.per, per: d.per }); old.per = d.per; }
      });
      w.divs.forEach(function (b) {
        if (b.mkt !== market || b.paid || b.pay > day) return; var gross = b.qty * b.per, tax, net;
        if (market === 'kr') { gross = Math.trunc(gross + 1e-9); tax = won(gross * DIV_TAX.kr); net = gross - tax; w.krw += net; }
        else { gross = Math.trunc(gross * 100 + 1e-6) / 100; tax = cent(gross * DIV_TAX.us); net = rd(gross - tax, 2); w.usd = rd(w.usd + net, 2); }
        b.paid = day; log('배당', { code: b.code, ex: b.ex, qty: b.qty, per: b.per, gross: gross, tax: tax, net: net });
      });
      w.divs = w.divs.filter(function (b) { return !b.paid || days(b.ex, day) <= DIV_KEEP_DAYS; });
      // 2. 결제 환율
      vals(w.pos).forEach(function (p) { p.lots.forEach(function (l) { if (l.fx === null && l.settle <= day) l.fx = fxAt(l.settle); }); });
      t.wait = t.wait.filter(function (s) {
        if (s.settle > day) return true;
        var sfx = fxAt(s.settle), cost = 0, y = s.settle.slice(0, 4), gain; s.cost.forEach(function (c) { cost += c.usd * (c.fx || fxAt(c.settle)); });
        gain = rd(s.usd * sfx - cost); t.gain[y] = (t.gain[y] || 0) + gain;
        log('양도 손익 확정', { code: s.code, qty: s.qty, gain: gain, year: y, fx: sfx, sold: s.day }); return false;
      });
      if (market === 'kr') {
        // 3. 못 낸 세금
        if (t.unpaid > 0) {
          var add = won(t.unpaid * TAX_LATE_PER_DAY * days(t.unpaid_day, day)), pd; t.unpaid += add; t.unpaid_day = day;
          pd = Math.min(t.unpaid, Math.max(0, w.krw)); w.krw -= pd; t.unpaid -= pd; log('미납 세금', { added: add, paid: pd, left: t.unpaid });
        }
        // 4. 양도세 납부
        var y = String(+day.slice(0, 4) - 1);
        if (!(y in t.paid) && y >= w.start.slice(0, 4) && day >= onOrAfter('kr', day.slice(0, 4) + '-05-31') && !t.wait.some(function (s) { return s.settle.slice(0, 4) === y; })) {
          var gain = t.gain[y] || 0, due = Math.trunc(Math.max(0, gain - US_TAX_FREE) * US_TAX_RATE), pay = Math.min(due, Math.max(0, w.krw)); w.krw -= pay;
          if (pay < due && w.usd > 0) {
            var usd = Math.min(w.usd, cent((due - pay) / (fx * (1 - FX_COST)))), got = Math.min(due - pay, Math.trunc(usd * fx * (1 - FX_COST)));
            w.usd = rd(w.usd - usd, 2); pay += got; log('환전', { frm: 'usd', usd: usd, krw: got, fx: fx, cost: rd(usd * fx - got) });
          }
          if (pay < due) { t.unpaid += due - pay; t.unpaid_day = day; }
          t.paid[y] = { day: day, gain: gain, tax: due, paid: pay }; log('양도세', { year: y, gain: gain, tax: due, paid: pay });
        }
      }
      // 5-1. 상장폐지 · 명단에서 빠짐
      Object.keys(o.gone || {}).forEach(function (code) {
        var kind = o.gone[code], p = w.pos[code];
        w.orders = w.orders.filter(function (x) { if (x.code !== code) return true; log('취소', { code: code, qty: x.qty, why: kind }); return false; });
        if (p && p.mkt === market) sell(code, p.qty, p.last, '새 종가가 ' + GONE_SESSIONS + '거래일 이어서 없음 · 마지막 종가 ' + p.last_day, '', kind);
      });
      // 6. 체결 — 매도 → 환전 → 금액이 큰 매수부터
      var wait = [], todo = [];
      w.orders.forEach(function (x) {
        if (x.day >= day || (x.side !== 'fx' && x.mkt !== market)) wait.push(x);
        else if (x.side !== 'fx' && !(x.code in closes)) { wait.push(x); log('체결 늦어짐', { code: x.code, side: x.side }); } else todo.push(x);
      });
      todo.forEach(function (x) {
        if (x.side !== 'sell') return;
        if (w.pos[x.code]) sell(x.code, x.qty, closes[x.code], x.why || '', x.memo || ''); else log('취소', { code: x.code, qty: x.qty, why: '가진 수량이 없음' });
      });
      todo.forEach(function (x) {
        if (x.side !== 'fx') return; var krw, usd;
        if (x.from === 'krw') { krw = Math.min(x.amt, Math.max(0, Math.trunc(w.krw))); usd = Math.trunc(krw / (fx * (1 + FX_COST)) * 100) / 100; w.krw -= krw; w.usd = rd(w.usd + usd, 2); }
        else { usd = Math.min(x.amt, w.usd); krw = Math.trunc(usd * fx * (1 - FX_COST)); w.usd = rd(w.usd - usd, 2); w.krw += krw; }
        log('환전', { frm: x.from, usd: usd, krw: krw, fx: fx, cost: rd(Math.abs(usd * fx - krw)) });
      });
      todo.filter(function (x) { return x.side === 'buy'; }).map(function (x, i) { return [x, i, x.qty * closes[x.code]]; }).sort(function (a, b) { return b[2] - a[2] || a[1] - b[1]; })
        .forEach(function (x) { buy(x[0], closes[x[0].code]); });
      w.orders = wait;
      // 7. 오늘 종가로 평가 · 11. 오늘 새로 내는 주문
      Object.keys(w.pos).forEach(function (c) { var p = w.pos[c]; if (p.mkt === market && c in closes) { p.last = closes[c]; p.last_day = day; } });
      (o.orders || []).forEach(function (x) { var k = JSON.parse(JSON.stringify(x)), l; w.seq++; l = JSON.parse(JSON.stringify(x)); l.no = w.seq; log('주문', l); k.day = day; k.no = w.seq; w.orders.push(k); });
      w.done[market] = day; log('평가', value(w, fx));
      return { w: w, lines: lines };
    }

    /* ───────── 장 시각 ───────── */
    var TZ = { kr: 'Asia/Seoul', us: 'America/New_York' }, FMT = {};
    function local(m, t) {   // 그 시장의 지금 {d 날짜, t 시각}
      var o = {}, f = FMT[m] = FMT[m] || new Intl.DateTimeFormat('en-CA', { timeZone: TZ[m], hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
      f.formatToParts(t).forEach(function (p) { o[p.type] = p.value; }); return { d: o.year + '-' + o.month + '-' + o.day, t: o.hour + ':' + o.minute };
    }
    function closeAt(m, d) { return m === 'us' ? (clock.half.indexOf(d) >= 0 ? '13:00' : '16:00') : clock.exam.indexOf(d) >= 0 ? '16:30' : '15:30'; }
    function tag(m, at) {   // 주문에 적는 날 = 이미 마감한 마지막 날 → settle 은 그 뒤 첫 거래일 종가에 체결한다
      var n = local(m, at || new Date()); return open(m, n.d) && n.t < closeAt(m, n.d) ? plus(n.d, -1) : n.d;
    }
    function canCancel(o, at) {   // 체결할 종가가 정해지기 전까지만. 환전은 두 시장 가운데 먼저 마감하는 쪽
      return (o.side === 'fx' ? ['kr', 'us'] : [o.mkt]).every(function (m) { return tag(m, at) < addSessions(m, o.day, 1); });
    }
    function orderOf(r) {   // 서버의 주문 줄(infra/board invest_orders) → 지갑의 주문. 체결 날은 서버 시각으로, memo 자리 = 주문 번호(이유 · 메모는 서버에 없음)
      var o = { side: r.side, mkt: r.mkt, day: tag(r.side === 'fx' ? 'kr' : r.mkt, new Date(r.at)), no: r.id, at: r.at };
      if (r.side === 'fx') { o.from = r.frm; o.amt = r.amt; } else { o.code = r.code; o.qty = r.qty; o.why = ''; o.memo = '#' + r.id; if (r.lk) o.lk = r.lk; } return o;
    }
    function bars(d) {   // 간단 종목 파일 → {px: {날: 종가}, dv}. px 는 정산과 같은 값(차트 봉은 반올림된 값)
      var px = {}; d.dd.forEach(function (n, i) { px[plus(d.d0, n)] = d.px[i]; }); return { px: px, dv: d.dv || [] };
    }

    /* 밀린 날을 차례로 정산 — s = {w, rec, eq}, top = bots.json(fx 날마다 원/달러 · div 한국 배당), load(시장, 코드) → bars 또는 null(파일이 아예 없는 종목).
       → {w, rec, eq, fresh 새 기록 줄, daily 새 평가 줄} */
    function replay(s, top, load) {
      var fx = top.fx || {}, all = Object.keys(fx).sort(), w = s.w, rec = s.rec.slice(), eq = s.eq.slice(), fresh = [], daily = [], codes = {}, todo = [];
      all.forEach(function (d) { ['kr', 'us'].forEach(function (m) { if (fx[d][m] && d >= w.start && d > (w.done[m] || '')) todo.push([d, m]); }); });
      if (!todo.length) return Promise.resolve({ w: w, rec: rec, eq: eq, fresh: fresh, daily: daily });
      Object.keys(w.pos).forEach(function (c) { codes[w.pos[c].mkt + c] = [w.pos[c].mkt, c]; }); w.orders.forEach(function (o) { if (o.code) codes[o.mkt + o.code] = [o.mkt, o.code]; });
      rec.forEach(function (x) { if (x.kind === '매수') codes[x.mkt + x.code] = [x.mkt, x.code]; });   // 매도한 뒤에도 배당락 전에 갖고 있던 몫은 받는다
      var ks = Object.keys(codes), got = {};
      return Promise.all(ks.map(function (k) { return Promise.resolve(load(codes[k][0], codes[k][1])).then(function (f) { got[k] = f; }); })).then(function () {
        todo.forEach(function (x) {
          var d = x[0], m = x[1], closes = {}, same = {}, gone = {}, divs = [], mine = rec.filter(function (r) { return r.mkt === m; }), h = {}; if (!open(m, d)) return;
          all.forEach(function (k) { if (k < d) h[k] = fx[k].us || fx[k].kr; });
          ks.forEach(function (k) {
            var c = codes[k][1], f = got[k], p = w.pos[c], since; if (codes[k][0] !== m) return;
            if (f && f.px[d] > 0) closes[c] = f.px[d]; if (p && p.last_day < d && f) same[c] = f.px[p.last_day];
            since = p ? p.last_day : (w.orders.filter(function (o) { return o.code === c; })[0] || {}).day;
            if (!(c in closes) && since && addSessions(m, since, GONE_SESSIONS) <= d) gone[c] = f ? GONE[0] : GONE[1];
            if (m === 'us' && f) f.dv.forEach(function (v) { if (v[0] <= d && v[0] > w.start) divs.push({ key: c + '|' + v[0], code: c, ex: v[0], per: v[1] }); });
          });
          if (m === 'kr') (top.div || []).forEach(function (v) { if (codes['kr' + v[1]] && v[2] <= d && v[2] > w.start) divs.push({ key: v[0], code: v[1], ex: v[2], per: v[3] }); });
          var r = settle(w, m, d, { closes: closes, fx: fx[d][m], sameDay: same, fxHist: h, gone: gone, divs: divs.map(function (v) { v.qty = heldOn(mine, v.code, v.ex); return v; }) });
          w = r.w; r.lines.forEach(function (l) { if (l.kind === '평가') { daily.push(l); if (eq.length && eq[eq.length - 1][0] === d) eq.pop(); eq.push([d, l.equity]); } else { rec.push(l); fresh.push(l); } });
        });
        return { w: w, rec: rec, eq: eq, fresh: fresh, daily: daily };
      });
    }
    /* 기간마다 성적 — bots_public.py build · settle.py stats 와 같은 셈. daily = [[날, 내 돈, 가장 큰 종목 비중]](날짜 순) */
    function stats(daily, seed, start, last) {
      var out = {};
      [['1m', plus(last, -30)], ['3m', plus(last, -91)], ['ytd', last.slice(0, 4) + '-01-01'], ['all', '']].forEach(function (p) {
        var from = p[1] > start ? p[1] : start, base = seed, end, peak = null, worst = 0, top = 0;
        daily.forEach(function (x) { if (x[0] < from) base = x[1]; }); end = base;
        daily.forEach(function (x) { if (x[0] < from) return; end = x[1]; peak = peak === null ? end : Math.max(peak, end); if (peak > 0) worst = Math.min(worst, end / peak - 1); top = Math.max(top, x[2] || 0); });
        out[p[0]] = { from: from, ret: rd(end / base - 1, 6), worst: rd(worst, 4), top_w: rd(top, 4) };
      });
      return out;
    }
    return { newWallet: newWallet, value: value, heldOn: heldOn, settle: settle, addSessions: addSessions, isOpen: open, GONE_SESSIONS: GONE_SESSIONS, TRADES: ['매수', '매도'].concat(GONE),
      local: local, closeAt: closeAt, tag: tag, canCancel: canCancel, orderOf: orderOf, bars: bars, replay: replay, stats: stats, days: days, plus: plus };
  };
})(typeof window === 'undefined' ? globalThis : window);
