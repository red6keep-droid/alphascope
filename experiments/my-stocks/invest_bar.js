/* 종목 페이지 아래 `모의투자` 줄 — 매수 · 매도 → 주문 창. 이 파일은 가볍게 줄만 그리고, 주문 창(invest-order.js = publish_invest_order.py 가 묶음)은 누를 때 불러온다.
   종목 = window.NF_STOCK {m, t}. 지갑 = 이 브라우저 as-invest(invest_me.js). 아직 시작하지 않은 독자가 누르면 시작 화면 → 시작하면 이 종목의 매수 창으로 돌아온다.
   접기 = nf-mi-fold(모든 종목 페이지 같이) · 끄기 = 모의투자 설정(as-invest-off 1). ETF 는 종가 이력 파일이 없어 줄을 내지 않는다. */
(function () {
  'use strict';
  var D = document, W = window, B = D.body, T = W.NF_STOCK, PAGE = W.NF_IV_PAGE || '/p/invest.html', SRC = W.NF_ORDER_SRC || 'https://board.newfact.app/ui/invest-order.js', UP = '#d93025', DN = '#1a73e8', busy = null;
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  if (!T || !W.fetch || get('as-invest-off') === '1') return;
  function wallet() { try { var o = JSON.parse(get('as-invest') || 'null'); return o && o.v === 1 && o.w && o.w.pos ? o.w : null; } catch (e) { return null; } }
  function n0(v) { return Math.round(v).toLocaleString('en-US'); }
  function waits(w, side) { return (w.orders || []).reduce(function (a, o) { return o.code === T.t && o.side === side ? a + o.qty : a; }, 0); }
  function chev(d, z) { return '<svg viewBox="0 0 16 16" width="' + z + '" height="' + z + '" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + d + '"/></svg>'; }

  var css = D.createElement('style');
  /* 모양 = 확정 목업 mock_invest-nvda.html(mock_invest.py BAR_CSS) 그대로. 버튼은 84 — 오른쪽 글이 들어갈 자리가 모자랄 때만 줄어든다 */
  css.textContent = '.nv-bar{position:fixed;left:0;right:0;bottom:0;z-index:43;display:flex;justify-content:center;}' +
    '.nv-bar>div{width:100%;max-width:980px;box-sizing:border-box;display:flex;align-items:center;gap:8px;padding:10px 14px;background:#fff;border-top:1px solid #E2E8F0;box-shadow:0 -4px 16px rgba(15,23,42,.08);}' +
    '.nv-btn{flex:0 1 84px;min-width:52px;height:44px;padding:0;border:0;border-radius:8px;color:#fff;font:inherit;font-size:16px;line-height:24px;font-weight:700;cursor:pointer;}.nv-btn[aria-busy=true]{opacity:.5;}' +
    '.nv-txt{flex:none;margin-left:auto;text-align:right;text-decoration:none!important;color:#111;}.nv-txt b,.nv-txt span.l{display:block;white-space:nowrap;}.nv-txt b{font-size:14px;line-height:20px;color:#6B7280;font-weight:700;}.nv-txt span.l{font-size:15px;line-height:22px;}' +
    '.nv-fold{flex:none;display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;width:36px;height:36px;padding:0;border:1px solid #E2E8F0;border-radius:8px;background:#fff;color:#111;cursor:pointer;}@media(min-width:400px){.nv-fold{margin-left:7px;}}' +
    '.nv-mini{position:fixed;right:14px;bottom:14px;z-index:43;display:none;align-items:center;gap:4px;height:40px;padding:0 14px;border:1px solid #E2E8F0;border-radius:20px;background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.12);font:inherit;font-size:15px;line-height:22px;font-weight:700;color:#111;cursor:pointer;}' +
    '.nv-pad{height:72px;}.nv-off .nv-bar,.nv-off .nv-pad{display:none;}.nv-off .nv-mini{display:inline-flex;}' +
    '@media(max-width:900px){.nv-bar{bottom:calc(71px + env(safe-area-inset-bottom));}.nv-mini{bottom:calc(85px + env(safe-area-inset-bottom));}}' +
    '@media(max-width:339px){.nv-bar>div{gap:6px;}.nv-txt span.l{font-size:13px;}}@media print{.nv-bar,.nv-mini,.nv-pad{display:none!important;}}';
  D.head.appendChild(css);
  var pad = D.createElement('div'), bar = D.createElement('div'), mini = D.createElement('button');
  pad.className = 'nv-pad'; bar.className = 'nv-bar'; bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', '모의투자');
  mini.type = 'button'; mini.className = 'nv-mini'; mini.setAttribute('data-nv-fold', '0'); mini.setAttribute('aria-label', '모의투자 줄 펼치기'); mini.innerHTML = '모의투자' + chev('M4 10l4-4 4 4', 16);
  B.appendChild(pad); B.appendChild(bar); B.appendChild(mini); if (get('nf-mi-fold') === '1') B.classList.add('nv-off');

  function btn(side) { return '<button type="button" class="nv-btn" data-nv="' + side + '" style="background:' + (side === 'buy' ? UP : DN) + ';">' + (side === 'buy' ? '매수' : '매도') + '</button>'; }
  function draw() {
    var w = wallet(), p = w && w.pos[T.t], b = w ? waits(w, 'buy') : 0, s = w ? waits(w, 'sell') : 0, g = p ? (p.last / p.avg - 1) * 100 : 0, r = Math.round(g * 10) / 10, t;
    if (!w) t = '10억원으로 시작';
    else if (b || s) t = (b ? '매수예정 ' : '매도예정 ') + n0(b || s) + '주';
    else if (p) t = '보유 ' + n0(p.qty) + '주 · <span style="color:' + (r > 0 ? UP : r < 0 ? DN : '#6B7280') + ';">' + (r ? '<span style="font-size:11px;vertical-align:1px;margin-right:2px;">' + (r > 0 ? '▲' : '▼') + '</span>' : '') + Math.abs(r).toFixed(1) + '%</span>';
    else t = '보유 없음';
    bar.innerHTML = '<div>' + btn('buy') + btn('sell') + '<a class="nv-txt" href="' + (w ? PAGE + '?v=me' : start()) + '"><b>모의투자</b><span class="l">' + t + '</span></a>' +
      '<button type="button" class="nv-fold" data-nv-fold="1" aria-label="모의투자 줄 접기">' + chev('M4 6l4 4 4-4', 18) + '</button></div>';
  }
  function start() { return PAGE + '?v=me&from=' + encodeURIComponent(location.pathname); }
  function order() {   // 주문 창 코드 — 한 번만
    return busy = busy || new Promise(function (ok, no) { var s = D.createElement('script'); s.src = SRC; s.onload = function () { ok(W.NFOrder(draw, function () { location.href = PAGE + '?v=me'; })); }; s.onerror = function () { busy = null; s.remove(); no(new Error('order')); }; D.head.appendChild(s); });
  }
  function fail() { W.alert('연결하지 못했습니다. 잠시 뒤 다시 눌러 주세요.'); }
  function open(side) {
    if (!wallet()) { location.href = start(); return; }
    var b = bar.querySelector('[data-nv=' + side + ']') || bar.querySelector('[data-nv]'); if (b.getAttribute('aria-busy') === 'true') return; b.setAttribute('aria-busy', 'true');
    order().then(function (o) { return o.open(T.m, T.t, side); }).then(function () { b.removeAttribute('aria-busy'); }, function (e) { b.removeAttribute('aria-busy'); if (W.console) console.error('[모의투자]', e); fail(); });
  }
  bar.addEventListener('click', function (e) { var b = e.target.closest('[data-nv]'); if (b) open(b.getAttribute('data-nv')); });
  D.addEventListener('click', function (e) { var b = e.target.closest && e.target.closest('[data-nv-fold]'); if (!b) return; var on = b.getAttribute('data-nv-fold'); B.classList.toggle('nv-off', on === '1'); try { localStorage.setItem('nf-mi-fold', on); } catch (x) {} });
  W.addEventListener('storage', function (e) { if (e.key === 'as-invest') draw(); });   // 다른 창에서 주문 · 취소
  W.addEventListener('pageshow', function (e) { if (e.persisted) draw(); });
  function place() {   // PC = 본문 칸 너비에만 — 오른쪽 메뉴를 덮지 않게
    var c = D.querySelector('.post-outer-container') || D.querySelector('.post-body'), r = c && W.innerWidth > 900 && c.getBoundingClientRect();
    bar.style.left = r && r.width ? r.left + 'px' : ''; bar.style.right = r && r.width ? 'auto' : ''; bar.style.width = r && r.width ? r.width + 'px' : '';
    mini.style.right = r && r.width ? Math.max(14, D.documentElement.clientWidth - r.right) + 'px' : '';
  }
  W.addEventListener('resize', place); W.addEventListener('load', place); place();
  draw();
  var w = wallet(), back = ''; try { back = sessionStorage.getItem('nf-iv-open'); sessionStorage.removeItem('nf-iv-open'); } catch (e) {}
  if (back && w) open('buy');
  else if (w && (w.pos[T.t] || waits(w, 'buy') || waits(w, 'sell'))) setTimeout(function () { order().then(function (o) { return o.prep(); }).catch(function () {}); }, 1500);   // 이 종목을 가졌거나 주문이 걸린 독자만 — 밀린 정산을 끝내 수량 · 수익률을 맞춘다
})();
