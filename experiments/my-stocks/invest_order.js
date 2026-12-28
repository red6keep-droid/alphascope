/* 종목 페이지에서 여는 주문 창 — window.NFOrder(redraw, done 주문을 접수한 뒤) → {prep 밀린 정산, open(시장, 코드, buy|sell)}. 창 · 저장 · 정산은 모의투자 페이지와 같은 invest_me.js 하나다.
   묶음 = publish_invest_order.py(page_kit.js · settle.js · invest_me.js · 디자인 값 window.NF_ORDER_K). 부르는 곳 = invest_bar.js. */
window.NFOrder = function (redraw, done) {
  'use strict';
  var K = window.NF_ORDER_K, X = window.NFKit(K), IV = window.NFInvest(K, X), Q = X.quotes(), run = null, css = document.createElement('style');
  css.textContent = K.css; document.head.appendChild(css); IV.use(Q, redraw, done);
  function prep() {   // 밀린 날 정산 — 체결 안내는 모의투자 화면을 열 때(later)
    return run = run || X.bases('quick-bots', K.local).then(function (bs) { return X.getJ(bs.map(function (b) { return b + 'bots.json'; })); }).then(function (top) {
      IV.load(); return IV.sync().then(function (a) { return IV.settle(top).then(function (b) { IV.later(a.concat(b)); redraw(); }); });
    }).catch(function (e) { run = null; throw e; });
  }
  return { prep: prep, open: function (m, t, side) {
    return Promise.all([prep(), Q.list(m)]).then(function () {
      IV.load(); if (!Q.L[m].by[t] || Q.L[m].etf[t]) throw new Error('종가가 없는 종목 ' + t);
      IV.order(m, t, side);
    });
  } };
};
