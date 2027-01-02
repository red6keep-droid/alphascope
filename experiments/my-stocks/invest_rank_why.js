/* 모의투자 순위 분석 (/p/invest.html?v=why) — 카드 자료(공개 브랜치 quick-bots 의 rank-why.json)를 그리기만 한다. 셈은 하지 않는다.
   카드 자료 = mock-invest/rank_why_data.py 가 공개 파일을 올릴 때 함께 만든다(꼴은 그 파일 맨 위 설명). 화면 확정본 = 목업 mock_rank_why.py — 같은 카드 목록을 같은 틀로 그린다.
   그리는 부품: 세로 막대 · 원형 · 줄 = my_report.js(투자분석과 같은 것) · 선 그래프 = hold_kit.js line · 질문 카드 · 말풍선 틀 = K.q · K.say(투자분석과 같은 값)
   · 줄 막대 · 보조 줄 · 더 보기 · 빈 자리 틀 = K.rw(publish_invest_page.rw_kit — 목업이 쓰는 HTML 에서 뽑은 것). window.NFRankWhy(K, X, R, line).draw(자료, 회원 공개 파일)
   회원 줄(보조 줄 m)은 카드 자료에 회원 번호와 함께 실려 오고, 여기서 지금 공개 중인 회원만 남긴다(카드 자료는 하루 한 번 · 공개는 언제든 끌 수 있음) */
window.NFRankWhy = function (K, X, R, line) {
  'use strict';
  var W = K.rw, esc = X.esc, P = window.nfMyReport.parts(K, R), TAB = 0, OPEN = {}, DATA = null, LIVE = {};   // LIVE = 지금 성적표를 공개 중인 회원 {회원 번호: {why 이유도 공개}}
  var COLOR = { main: K.main, cmp: K.cmp, s1: K.series[1], s2: K.series[2], up: K.up, down: K.down, pu: K.barUp, pd: K.barDn };
  function sgn(v, d) { return (v < 0 ? '−' : '+') + Math.abs(v).toFixed(d) + '%'; }
  function num(v, d) { return v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }); }
  var FMT = { spct1: function (v) { return sgn(v, 1); }, spct2: function (v) { return sgn(v, 2); }, pct0: function (v) { return v.toFixed(0) + '%'; },
    pct1: function (v) { return v.toFixed(1).replace('-', '−') + '%'; }, n0: function (v) { return num(v, 0); }, n1: function (v) { return num(v, 1); } };
  /* 표시가 든 글 → HTML: ⟦u|글⟧ 상승 색 · ⟦d|글⟧ 하락 색 · ⟦z|글⟧ 검정 · ⟦tu|글⟧ ⟦td|글⟧ 삼각형 + 색 */
  function marks(t) { return t.replace(/⟦(tu|td|u|d|z)\|(.*?)⟧/g, function (_, k, s) { return '<span style="color:' + (k === 'z' ? '#111' : k.slice(-1) === 'u' ? K.up : K.down) + ';">' + (k.length > 1 ? W.tri[k === 'tu' ? 1 : 0] : '') + s + '</span>'; }); }
  function put(h, map) { Object.keys(map).forEach(function (k) { h = h.replace('%' + k + '%', function () { return map[k]; }); }); return h; }
  function sub(ls) {   // 보조 줄 [[종류, 글]] — t · b · n · s 는 틀로, p 는 줄바꿈으로 이어 붙임. m = 회원 줄 [m, 이유 갈래, [[회원 번호, 별명]], 앞 글] — 지금 공개 중인 회원만(갈래 줄은 이유 공개도 켠 회원만)
    return ls.filter(function (l) { return l[0] !== 'p'; }).map(function (l) {
      if (l[0] !== 'm') return put(W.sub[l[0]], { T: esc(l[1]) });
      var ns = l[2].filter(function (p) { return LIVE[p[0]] && (!l[1] || LIVE[p[0]].why); }).map(function (p) { return p[1]; });
      return !ns.length ? '' : l[1] ? put(W.sub.b, { T: esc(l[1]) }) + put(W.sub.n, { T: esc(ns.join(' · ')) }) : put(W.sub.s, { T: esc(l[3] + ns.join(', ')) });
    }).join('') + ls.filter(function (l) { return l[0] === 'p'; }).map(function (l) { return esc(l[1]); }).join('<br>');
  }
  function hbars(title, rows, o, tone) {   // 줄 막대 — 전부 싣고 first 개만 펼침, 나머지는 step 개씩 더 보기
    var top = Math.max.apply(0, rows.map(function (r) { return Math.abs(r[1]); })) || 1, plain = function (t) { return t.replace(/⟦\w+\||⟧|<[^>]+>/g, ''); };
    var tw = function (t) { return t.split('').reduce(function (a, c) { return a + (c.charCodeAt(0) > 0x2E80 ? 15 : c === ' ' ? 4.5 : 9); }, 0); };   // 굵은 15px 글자 폭 어림(한글 15 · 그 밖 9)
    var wd = o.wide || [Math.min(160, Math.ceil(Math.max.apply(0, rows.map(function (r) { return tw(r[0]); })) + 2)), Math.ceil(Math.max.apply(0, rows.map(function (r) { return tw(plain(r[2])); })) + 2)];
    var hs = rows.map(function (r) {
      var s = sub(r[3] || []);
      return put(W.barRow, { LN: wd[0], LV: wd[1], W: (Math.min(1, Math.abs(r[1]) / top) * 100).toFixed(1), C: o.signed ? (r[1] > 0 ? K.barUp : K.barDn) : K.main, N: esc(r[0]), V: marks(r[2]), SUB: s ? put(W.barSub, { S: s }) : '' });
    });
    var head = P.T(title) + (o.head && o.head.length ? '<span style="display:block;margin:0 0 10px;">' + sub(o.head) + '</span>' : ''), ch = [hs.slice(0, o.first)], i;
    for (i = o.first; i < hs.length; i += o.step) ch.push(hs.slice(i, i + o.step));
    return head + '<span style="display:block;">' + ch[0].join('') + ch.slice(1).map(function (c) { return '<div data-rw-chunk hidden>' + c.join('') + '</div>'; }).join('') +
      (ch.length > 1 ? put(W.more[tone], { U: esc(o.unit), N: ch[1].length + esc(o.unit) + ' 더 보기' }) : '') + '</span>';
  }
  function say(t, img, down) { return '<li style="list-style:none;margin:6px 0 12px;">' + put(K.say, { I: K.sayImg.replace('%D%', down ? 'down' : 'up').replace('%K%', img), T: marks(t) }).replace('alt="상승이"', down ? 'alt="하락이"' : 'alt="상승이"') + '</li>'; }
  function part(p, tone) {
    var k = p[0], o;
    if (k === 'say') return say(p[1], p[2], p[3]);
    if (k === 'bars') return P.g(hbars(p[1], p[2], p[3], tone));
    if (k === 'vbars') return P.g(P.bars(p[1], '', p[2].map(function (x) { return [x[0], [x[1]], [COLOR[x[2]]]]; }), FMT[p[3]], p[4]));
    if (k === 'gbars') return P.g(P.bars(p[1], '', p[2].map(function (x) { return [x[0], x[1], p[3].map(function (s) { return COLOR[s[1]]; })]; }), FMT[p[4]], p[5], p[3].map(function (s) { return [s[0], COLOR[s[1]]]; })));
    if (k === 'pie') return P.g(P.pie(p[1], '', p[2].map(function (x) { return [x[0], x[1], COLOR[x[2]]]; }), p[3], p[5]));
    if (k === 'line') { o = p[5] || {}; var mk = {}; Object.keys(o.marks || {}).forEach(function (i) { mk[i] = COLOR[o.marks[i]]; });
      return P.g(P.T(p[1]) + line(p[2], p[3].map(function (s) { return [s[0], s[1], COLOR[s[2]], s[3] === 'dash' ? 1 : 0]; }), FMT[p[4]], { step: 1, ends: !!o.ends, marks: o.marks ? mk : null, sign: p[4].indexOf('spct') === 0 })); }
    if (k === 'row') return P.row(esc(p[1]), marks(p[2]), esc(p[3] || ''));
    if (k === 'empty') return '<li style="list-style:none;margin:14px 0 4px;">' + put(W.empty, { T: esc(p[1]), S: p[2], I: p[3] }) + '</li>';
    if (k === 'link') return '<li style="list-style:none;margin:0;"><a href="' + W.links[p[2]] + '" style="' + W.linkBtn + '">' + esc(p[1]) + '</a></li>';
    return '';
  }
  function card(c, i) {
    var tone = c.tone === 'up' ? 'up' : c.tone === 'down' ? 'down' : 'flat', id = TAB + ':' + i, op = OPEN[id] === undefined ? c.open : OPEN[id];
    var li = c.parts.filter(function (p) { return p[0] === 'say'; }).concat(c.parts.filter(function (p) { return p[0] !== 'say'; })).map(function (p) { try { return part(p, tone); } catch (e) { console.error('[순위 분석 그림]', c.q, p[0], e); return ''; } }).join('');   // 말풍선 맨 앞 · 조각 하나가 틀려도 카드는 그린다
    var q = c.q.split('¶').map(function (l) { return l.split(' ').map(function (w) { return '<span style="white-space:nowrap;">' + esc(w) + '</span>'; }).join(' '); }).join('<br>');
    return put(K.q[tone], { T: q, A: esc(c.a), G: W.icons[c.icon] || '', L: li }).replace('<details', '<details data-rwq="' + id + '"').replace(/<details([^>]*?) open/, '<details$1').replace('<details', op ? '<details open' : '<details');
  }
  function draw(d, open) {   // open = 회원 공개 파일(v1/invest/open.json) — 못 읽었으면 회원 별명은 모두 뺀다
    if (d) { DATA = d; LIVE = {}; ((open && open.rows) || []).forEach(function (r) { LIVE[r.pid] = { why: (r.trades || []).some(function (t) { return t.why; }) }; }); }
    if (!DATA) return;
    R.innerHTML = W.head + '<div class="seg-row sl-joined" role="tablist" aria-label="모의투자 순위 분석" style="margin:4px 0 12px;">' + DATA.tabs.map(function (t, i) { return '<button class="seg" type="button" role="tab" data-rwt="' + i + '" aria-selected="' + (i === TAB) + '">' + esc(t.name) + '</button>'; }).join('') + '</div>' +
      DATA.tabs[TAB].cards.map(card).join('');
    [].forEach.call(R.querySelectorAll('[data-lscroll]'), function (s) { s.scrollLeft = s.scrollWidth; });
  }
  document.addEventListener('click', function (e) {
    var t, b; if (!e.target.closest || !DATA) return;
    if ((t = e.target.closest('[data-rwt]'))) { TAB = +t.getAttribute('data-rwt'); OPEN = {}; draw(); return; }
    if (!(b = e.target.closest('[data-rw-next]'))) return;   // 더 보기 — 한 묶음씩 펴고, 다 펴면 접기
    var p = b.parentElement, u = b.getAttribute('data-rw-next'), all = [].filter.call(p.children, function (c) { return c.hasAttribute('data-rw-chunk'); }), lab = b.querySelector('[data-rw-label]'), cs, top;
    if (b.hasAttribute('data-open')) { all.forEach(function (c) { c.hidden = true; }); b.removeAttribute('data-open'); lab.textContent = all[0].children.length + u + ' 더 보기'; top = p.getBoundingClientRect().top; if (top < 0) window.scrollBy(0, top - 80); return; }
    cs = all.filter(function (c) { return c.hidden; }); if (!cs.length) return; cs[0].hidden = false;
    if (cs.length < 2) { b.setAttribute('data-open', ''); lab.textContent = '접기'; return; } lab.textContent = cs[1].children.length + u + ' 더 보기';
  });
  document.addEventListener('toggle', function (e) { var d = e.target; if (d.getAttribute && d.getAttribute('data-rwq') && d.isConnected) OPEN[d.getAttribute('data-rwq')] = d.open; }, true);
  return { draw: draw };
};
