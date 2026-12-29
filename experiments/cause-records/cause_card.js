/* `왜 이런 움직임일까?` 카드 — 상승 · 하락 탭, 목록 팝업 라벨 탭, 지난 거래일 버튼, 팝업 머리. 카드 html = experiments/cause_market.py.
   테마(build_theme.py)와 목업(cause-records/mock_cause_card.py)이 같은 파일을 쓴다. */
(function () {
  if (window.__nfCause) return;   /* 목업은 테마가 이미 든 페이지에 한 번 더 싣는다 */
  window.__nfCause = 1;
  var BASE = window.NF_CAUSE_BASE || 'https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/cause/';
  var list = function (x) { return [].slice.call(x); };
  /* 요인 목록 팝업은 제목 아래 가로선 없음 — 스크롤 때 테마가 다시 긋는 선도 */
  var css = document.createElement('style');
  css.textContent = '.rt-pop-head.cause-nohr::after,.news-pop.is-scrolled .rt-pop-head.cause-nohr::after{display:none !important;}';
  document.head.appendChild(css);

  function on(attr, fn, stop) {
    document.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[' + attr + ']');
      if (!b) return;
      if (stop) { e.preventDefault(); e.stopPropagation(); }
      fn(b);
    }, true);
  }

  /* 팝업 머리 — 내용 상자에 data-pop-head(제목 html) · data-pop-date(날짜)가 있으면 제목을 그 꼴로, 날짜는 닫기 버튼 앞 작은 글씨로. 없는 팝업은 앞 팝업의 날짜만 지운다 */
  on('data-news-pop', function (a) {
    var src = document.querySelector('[data-news-pop-body="' + a.getAttribute('data-news-pop') + '"]');
    if (!src) return;
    setTimeout(function () {
      var open = list(document.querySelectorAll('.news-pop')).filter(function (p) { return !p.hidden; }), p = open[open.length - 1];
      if (!p) return;
      var h = p.querySelector('.rt-pop-head'), old = h.querySelector('[data-pop-date-el]'), head = src.getAttribute('data-pop-head'), day = src.getAttribute('data-pop-date');
      if (old) { old.remove(); h.style.paddingRight = ''; }
      h.classList.toggle('cause-nohr', !!head);
      if (head) p.querySelector('.rt-pop-title').innerHTML = head;
      if (day) {
        var s = document.createElement('span');
        s.setAttribute('data-pop-date-el', '1');
        s.textContent = day;
        s.style.cssText = 'position:absolute;top:12px;right:52px;height:32px;line-height:32px;font-size:14px;color:#6B7280;white-space:nowrap;';
        h.appendChild(s);
        h.style.paddingRight = '104px';
      }
    }, 0);
  });

  /* 목록 팝업의 라벨 탭 — 그 라벨이 붙은 줄만 */
  on('data-cause-tab', function (b) {
    var bar = b.parentNode, box = bar.parentNode, x = b.getAttribute('data-cause-tab');
    list(bar.children).forEach(function (c) {
      var y = c === b;
      c.setAttribute('aria-pressed', y ? 'true' : 'false');
      c.style.color = y ? '#111' : '#333'; c.style.fontWeight = y ? '700' : '400'; c.style.boxShadow = y ? 'inset 0 0 0 1px #111' : 'none';
    });
    list(box.querySelectorAll('[data-labs]')).forEach(function (r) { r.hidden = r.getAttribute('data-labs').indexOf('|' + x + '|') < 0; });
    box.scrollTop = 0;
  }, true);

  /* 상승팩트 · 하락팩트 탭 */
  on('data-cause-side', function (b) {
    var box = b.closest('[data-cause-sides]'), x = b.getAttribute('data-cause-side');
    list(b.parentNode.children).forEach(function (c) {
      var y = c === b;
      c.setAttribute('aria-pressed', y ? 'true' : 'false');
      c.style.borderColor = y ? c.getAttribute('data-col') : '#E2E8F0'; c.style.color = y ? c.getAttribute('data-col') : '#333'; c.style.fontWeight = y ? '700' : '400';
    });
    list(box.querySelectorAll('[data-side]')).forEach(function (p) { p.hidden = p.getAttribute('data-side') !== x; });
  }, true);

  /* 지난 거래일 한 주 — 날마다 파일 하나({s: 스타일, h: html}, cause_market.day_file)를 받아 날짜 차례로 채운다. 못 받은 날은 빼고, 다 못 받으면 한 줄로 알린다 */
  /* ver = `발행 시각-내용 지문`(cause_market.file_ver). 주소에 붙여 다시 발행된 파일을 새로 받는다. 발행 뒤 두 시간은 배달망에 옛 사본이 남아 있을 수 있어 브라우저에 담아 두지 않는다 */
  function fill(w, src, ver) {
    var days = (w.getAttribute('data-days') || '').split(',').filter(Boolean);
    if (!days.length) return;
    w.removeAttribute('data-days');
    var t = ver.replace(/^(\d{4})(\d\d)(\d\d)(\d\d)(\d\d).*$/, '$1-$2-$3T$4:$5:00+09:00');
    var opt = { cache: Date.now() - Date.parse(t) < 72e5 ? 'no-store' : 'default' };
    Promise.all(days.map(function (d) {
      return fetch(BASE + src + d + '.json' + (ver ? '?v=' + ver : ''), opt).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    })).then(function (got) {
      var ok = got.filter(Boolean), box = document.createElement('div');
      box.innerHTML = ok.map(function (j) { return j.h.replace(/¤(\d+)¤/g, function (_, i) { return 'style="' + j.s[i] + '"'; }); }).join('');
      if (!ok.length) {
        box.textContent = '지난 거래일을 불러오지 못했습니다';
        box.style.cssText = 'padding:12px 0;font-size:15px;line-height:22px;color:#6B7280;';
        w.setAttribute('data-days', days.join(','));   /* 다시 열면 한 번 더 받는다 */
        list(w.querySelectorAll('[data-past-fail]')).forEach(function (x) { x.remove(); });
        box.setAttribute('data-past-fail', '1');
      } else {
        list(w.querySelectorAll('[data-past-fail]')).forEach(function (x) { x.remove(); });
      }
      w.appendChild(box);
    });
  }
  on('data-cause-past', function (b) {
    var box = b.closest('[data-cause-weeks]'), max = +box.getAttribute('data-cause-weeks'), n = +b.getAttribute('data-cause-past');
    n = n >= max ? 0 : n + 1;
    b.setAttribute('data-cause-past', n);
    list(box.querySelectorAll('[data-past]')).forEach(function (w) {
      w.hidden = +w.getAttribute('data-past') > n;
      if (!w.hidden) fill(w, box.getAttribute('data-cause-src') || '', box.getAttribute('data-cause-ver') || '');
    });
    b.querySelector('[data-past-label]').textContent = n >= max ? '접기' : '지난 ' + (n + 1) + '주일 전 거래일 보기';
    b.querySelector('[data-past-chev]').style.transform = n >= max ? 'rotate(180deg)' : '';
  }, true);
})();
