/* 내가 생각한 전망 시나리오 페이지(/p/scenario.html) — 주소 끝으로 화면을 나눈다:
     (없음) 모아 보기 · ?id=전망번호 전망을 연 화면 · ?write=1 전망 글쓰기 대화 · ?me=1 내 시나리오 기록 · ?m=회원번호 그 회원의 기록 · ?label=1 라벨 설명
   디자인 조각 · 글 = window.NF_FC_K(publish_forecast_page.py 가 확정 목업의 함수로 그려 넣음). 공용 = page_kit.js(NFKit) · candle_chart.js(NFCandle) · settle.js(거래일 셈).
   읽기 = board.newfact.app/v1/fc/…(서버 등록 · 하루 한 번 판정이 만드는 파일) · 종목 목록 · `10번 중 n번` 표 · 이유 파일(why_rows.py) = 공개 브랜치 quick-kr · quick-us. 쓰기 = 댓글 코드(NFBoard)의 로그인 · API.
   맞음 · 틀림 · 점수 · 라벨 단계는 여기서 정하지 않는다 — 판정 실행(readers_fc.py)이 붙인 값을 그대로 그린다. */
(function () {
  'use strict';
  var W = window, D = document, K = W.NF_FC_K, R = D.getElementById('nf-fc'); if (!R || !K) return;
  var X = W.NFKit(K), esc = X.esc, NC = W.NFCandle, Q = X.quotes(), E = W.NFSettle(K.cal.off, K.cal), SP = new URLSearchParams(location.search);
  var NAT = { kr: '한국', us: '미국' }, MON = { 20: 1, 40: 2, 60: 3 }, LV = {}, BIG = {}, PER = 10;
  function $(s, r) { return (r || D).querySelector(s); }
  function $$(s, r) { return [].slice.call((r || D).querySelectorAll(s)); }
  function url(q) { return K.here + (q ? '?' + q : ''); }
  function fill(h, o) { Object.keys(o).forEach(function (k) { h = h.split('%' + k + '%').join(o[k]); }); return h; }
  function josa(w, a, b) { var l = w.charAt(w.length - 1), c = w.charCodeAt(w.length - 1); if (l >= '0' && l <= '9') return '013678'.indexOf(l) >= 0 ? a : b; if (/[a-z]/i.test(l)) return /[lmnr]/i.test(l) ? a : b; return c >= 0xAC00 && c <= 0xD7A3 && (c - 0xAC00) % 28 ? a : b; }

  // ---------------------------------------------------------------- 자료
  function data(p) {   /* 읽기 파일 하나 — 아직 없는 파일(404) = null, 그 밖의 실패 = 오류 */
    return fetch(K.data + 'v1/fc/' + p, { credentials: 'omit' }).then(function (r) { if (r.status === 404) return null; if (!r.ok) throw new Error(r.status); return r.json(); });
  }
  function mark() { return Q.once('mark', function () { return data('mark.json').then(function (m) { if (m) { LV = m.lv || {}; BIG = m.big || {}; } }, function () {}); }); }
  function lists(ms) { return Promise.all(ms.map(function (m) { return Q.list(m).catch(function () { return null; }); })); }   // 종목 이름 · 현재가. 못 받아도 전망은 보인다(이름 자리에 코드)
  function tpath(m, c) { return 't/' + m + '/' + c.replace('^', '_') + '.json'; }
  /* 방금 올린 전망 — 읽기 파일의 1분 캐시 동안 내 화면에서 빠져 보이지 않게 이 탭에 잠시 둔다 */
  function fresh() { try { return JSON.parse(sessionStorage.getItem('nf-fc-new') || '[]').filter(function (x) { return Date.now() - x.at < 6e5; }); } catch (e) { return []; } }
  function keep(it) { try { sessionStorage.setItem('nf-fc-new', JSON.stringify([it].concat(fresh()))); } catch (e) {} }
  function merge(list, ok) { var have = {}; (list || []).forEach(function (x) { have[x.id] = 1; }); return fresh().filter(function (x) { return !have[x.id] && ok(x); }).concat(list || []); }
  function info(f) {   /* 전망 대상 → {name, row 종목 목록의 줄} */
    if (f.kind === 'index') return { name: K.index[f.code] || f.code };
    if (f.kind === 'sector') return { name: K.sector[f.mkt][f.code] ? NAT[f.mkt] + ' ' + K.sector[f.mkt][f.code] + ' 업종' : f.code };
    var r = Q.L[f.mkt] && Q.L[f.mkt].by[f.code]; return { name: r ? r.n : f.code, row: r };
  }
  function n10(tb, code, way, pct, days) {   /* `10번 중 n번` 표(n10_table.py) 한 칸 — 없으면 null */
    var s = tb && tb.rows[code]; if (!s) return null; var k = tb.steps.length, ch = s.charAt(tb.days.indexOf(days) * k * 2 + (way === 'up' ? 0 : k) + tb.steps.indexOf(pct)); return ch === 'x' ? 10 : +ch;
  }
  function kst(m, d) { var t = new Date(d + 'T00:00:00Z'); if (m === 'us') t.setUTCDate(t.getUTCDate() + 1); return t.toISOString().slice(0, 10); }   // 장이 끝나는 한국 날짜
  function until(f) { return X.md(kst(f.mkt, f.until || E.addSessions(f.mkt, E.tag(f.mkt, new Date(f.at)), f.days + 1))); }   // 판정일 — 기준이 붙기 전에는 같은 규칙으로 셈(tag = 이미 마감한 마지막 날 → 기준일은 그 다음 거래일)
  function wrote(f) { return new Date(f.at + 324e5).toISOString().slice(0, 10); }

  // ---------------------------------------------------------------- 전망 줄
  function up(f) { return f.way === 'up'; }
  function word(f) { return up(f) ? '상승' : '하락'; }
  function signed(f) { return (up(f) ? '+' : '−') + f.pct + '%'; }
  function st(f) { return f.res ? f.res.state : 'run'; }
  function face(f) { return '<span class="cm-avatar"><img src="' + esc(f.ava ? K.face + f.ava + '.webp' : W.NFBoard ? W.NFBoard.avatar(f) : K.face + 'a01.webp') + '"' + (f.ava ? '' : ' data-fc-ava="' + esc(f.nick) + '"') + ' alt="" width="24" height="24"></span>'; }
  function lvIcon(pid) { var g = LV[pid] || 0; return K.lvIcon[g]; }
  function who(f) {
    if (f.char) return face(f) + '<a class="mf-nm" href="' + K.people + '#' + encodeURIComponent(f.nick) + '">' + esc(f.nick) + K.crown + '</a>';
    return face(f) + '<a class="mf-nm" href="' + url('m=' + f.pid) + '">' + esc(f.nick) + '</a>' + lvIcon(f.pid);
  }
  function verdict(f) { return { hit: K.pill.hit, miss: K.pill.miss, none: K.pill.none }[st(f)] || ''; }
  function conf(f) { return f.conf ? '<span class="mf-conf">' + K.conf[f.conf] + '</span>' : ''; }
  function price(f, i) {
    var r = i.row; if (!r || r.p == null) return ''; var c = r.r > 0 ? 'mf-up' : r.r < 0 ? 'mf-dn' : '';
    return '<span class="mf-px ' + c + '">' + X.money(f.mkt, r.p) + '</span>' + (r.r == null ? '' : '<span class="mf-pc ' + c + '"><i>' + (r.r > 0 ? '▲' : r.r < 0 ? '▼' : '') + '</i>' + Math.abs(r.r).toFixed(2) + '%</span>');
  }
  function past(f, name) {   /* `과거 기록 10번 중 n번` 풀이 */
    return X.tip(name + ' 지난 10년 기록으로 보면, ' + MON[f.days] + '개월 안에 ' + signed(f) + ' 이상 ' + word(f) + '한 일은 10번 중 ' + f.n + '번 있었습니다.' + (f.small ? '\n' + K.small + '.' : ''));
  }
  function title(f, i, fold) {
    var run = st(f) === 'run';
    return '<div class="mf-t"><b>' + (i.row ? X.logo(f.code, i.row.lg, fold ? 22 : 35, fold ? 6 : 11) : '') + '<span class="mf-tn">' + esc(i.name) + '</span></b>' + price(f, i)
      + (fold ? '<button type="button" class="mf-tog" data-fc-tog aria-expanded="false" aria-label="' + esc(i.name) + ' 전망 펼치기">' + K.fold + '</button>'
        : '<span class="mf-st mf-st-t">' + (st(f) === 'hit' ? '' : verdict(f)) + '<span class="mf-d">' + X.md(wrote(f)) + '</span></span>') + '</div>'
      + '<div class="mf-big"><span><span class="mf-dir ' + (up(f) ? 'mf-up' : 'mf-dn') + '">' + fill(K.tri, { A: up(f) ? '▲' : '▼' }) + f.pct + '%</span><span class="mf-exp"> 이상 ' + word(f) + (run ? '이 예상됩니다' : '을 예상했습니다') + '</span></span>'
      + '<span class="mf-when">' + MON[f.days] + '개월 (' + until(f) + ')</span></div>';
  }
  function win(f) {
    if (st(f) !== 'hit') return ''; var rare = f.res.rare;
    return '<div class="mf-win' + (rare ? ' is-rare' : '') + '"><span><b class="mf-win-h">' + (rare ? K.star + '드문 일을 맞힘' : '맞음') + '</b><span class="mf-win-s">' + (f.n ? '과거 기록 10번 중 ' + f.n + '번' + (rare ? '만' : '') + ' 있던 일' : '지난 10년에 한 번도 없던 일') + '</span></span>'
      + (f.res.pts ? '<b class="mf-win-pt">+' + f.res.pts + '<span>점</span></b>' : '') + '</div>';
  }
  function story(f, cls) {
    if (f.hidden) return '<div class="mf-why ' + cls + '">신고가 쌓여 가려진 이야기입니다</div>';
    return (f.title ? '<div class="mf-ttl">' + esc(f.title) + '</div>' : '') + '<div class="mf-why ' + cls + '">' + esc(f.text) + '</div>';
  }
  function chartBox(f) { return /^g-/.test(f.code) ? '' : '<div data-fc-chart="' + f.mkt + '|' + esc(f.code) + '|' + f.kind + '|' + esc(info(f).name) + '"></div>'; }   // 펼칠 때 그린다. 우리 업종 묶음(g-…)은 종가 평균뿐이라 봉차트가 없다
  function pills(k) { return k ? ' ' + fill(K.pillRow, { P: k.split(' · ').map(function (x) { return fill(K.srcPill, { T: esc(x) }); }).join('') }) : ''; }
  function fact(d, t, k) { return '<li>' + (d ? '<small>' + X.md(d) + '</small>' : '') + '<span>' + esc(t) + pills(k) + '</span></li>'; }
  function same(t, y) {   /* 풀이가 줄 글자를 되풀이할 뿐인지 — `12.18부터 여러 날 다뤄진 소식입니다` 를 뺀 글이 줄과 같고 값 줄도 없으면 팝업을 두지 않는다 */
    var bare = function (s) { return String(s || '').replace(/[\s.]/g, ''); };
    return !(y.rows || []).length && bare(String(y.lead || '').replace(/\S+부터 여러 날 다뤄진 소식입니다\.?\s*$/, '')) === bare(t);
  }
  function popBody(y) {   /* 팝업 안 — 테마 팝업 꼴(문단 · 점 줄 · 소제목 · 맨 아래 작은 글자). 이름이 같은 값 줄이 잇달으면 이름은 소제목으로 한 번만 */
    var rs = y.rows || [], one = rs.length > 1 && rs.every(function (r) { return r[0] === rs[0][0]; });
    var li = function (h) { return '<div class="rt-pop-li"><span class="rt-pop-dot"></span><span>' + h + '</span></div>'; };
    var m = /^(.*?): (.+? \/ .+?)\.?$/.exec(y.lead || '');   // `… 안: 가 / 나 / 다.` = 앞말 + 점 줄
    return (m ? '<div class="rt-pop-p">' + esc(m[1]) + '</div>' + m[2].split(' / ').map(function (x) { return li(esc(x)); }).join('') : y.lead ? '<div class="rt-pop-p">' + esc(y.lead) + '</div>' : '') + (one ? '<div class="fc-y-h">' + K.popHead + esc(rs[0][0]) + '</div>' : '')
      + rs.map(function (r) { return li((one ? '' : '<b>' + esc(r[0]) + '</b> : ') + esc(r[1])); }).join('')
      + (y.src ? '<div class="fc-y-src">' + esc(y.src) + '</div>' : '');
  }
  function evid(e, id) {   /* 가상 투자자 전망의 근거 — 전망과 같은 쪽만: 계기 · 글이 댄 재료 → 지난 기록(같은 신호를 따로 센 기록이 있을 때만). 줄에 풀이(y)가 있으면 누를 때 테마 팝업 */
    var k = 0, pops = '';
    function line(d, t, lab, y) {
      if (y && same(t, y)) y = null;
      var inner = (d ? '<span class="mfx-c-n">' + X.md(d) + '</span>' : '') + '<span class="mfx-c-t">' + esc(t) + (lab ? ' <span style="display:inline-block;white-space:nowrap;">' + pills(lab).slice(1) + (y ? K.popi : '') + '</span>' : y ? K.popi : '') + '</span>';
      if (!y) return '<div class="mfx-c">' + inner + '</div>';
      var key = 'fc-ev-' + id + '-' + (k++);
      pops += '<div data-news-pop-body="' + key + '" data-news-pop-title="' + esc(t) + '" hidden><div class="fc-y">' + popBody(y) + '</div></div>';
      return '<button type="button" class="mfx-c has-go" data-news-pop="' + key + '">' + inner + '</button>';
    }
    var rows = (e.trig ? line(e.trig.d, e.trig.t, '', e.trig.y) : '') + (e.same || []).map(function (x) { return line(x.d, x.t, x.k, x.y); }).join('');
    var rec = e.rec ? '<div class="mf-ev-h">' + K.evHead.clock + '</div><div class="mf-ev-box">' + line('', e.rec, '', e.rec_y) + '</div>' : '';
    var more = (e.more || []).filter(function (g) { return (g.rows || []).length; }), cnt = more.reduce(function (a, g) { return a + g.rows.length; }, 0);   // 글이 쓰지 않은 줄 — 접어 둔다
    var rest = cnt ? '<details class="mf-fold mf-more" data-acc="1"><summary><span>글에 담지 않은 소식 <b>' + cnt + '</b></span>' + K.fold + '</summary>' + more.map(function (g) {
      return '<div class="mf-ev-h">' + esc(g.h) + ' <b>' + g.rows.length + '</b></div><div class="mf-ev-box">' + g.rows.map(function (x) { return line(x.d, x.t, x.k, x.y); }).join('') + '</div>';
    }).join('') + '</details>' : '';
    return rows || rec || rest ? '<div class="mfx mf-evx">' + (rows ? '<div class="mf-ev-box">' + rows + '</div>' : '') + rec + rest + pops + '</div>' : '';
  }
  function basis(f, name) {   /* 시나리오 근거(연 화면에만) — 회원 = 고른 이유(우리 기록의 글) + 맨 아래 과거 기록 · 가상 투자자 = 근거 파일(e/전망번호.json, 펼칠 때 받음) */
    var li = (f.why || []).map(function (w) { return fact(w.d, w.t, ''); }).join('')
      + (f.n == null || f.char ? '' : '<li class="mf-past-li"><span>과거 기록 <b>10번 중 ' + f.n + '번</b>' + past(f, name) + '</span></li>');
    var box = f.char ? '<div data-fc-ev="' + esc(f.id) + '"></div>' : li && '<ul class="mf-facts">' + li + '</ul>';
    return box && '<details class="mf-fold' + (f.char ? ' is-ev' : '') + '" data-acc="1" open' + (f.char ? ' hidden' : '') + '><summary>' + K.evHead[up(f) ? 'up' : 'dn'] + K.fold + '</summary>' + box + '</details>';
  }
  function parts(ps) {   /* 가상 투자자 글의 조각 — 문단(p) · 묶음 제목(h: 호재 소식 · 악재 소식 · 시장 상황) · 그래프(g: 올릴 때 공용 함수가 그린 HTML 그대로) */
    return ps.map(function (p) {
      return p.k === 'p' ? '<div class="mf-why is-full">' + esc(p.t) + '</div>' : p.k === 'h' ? '<div class="mf-part-h">' + fill(K.partHead[p.i] || K.partHead.mkt, { T: esc(p.t) }) + '</div>' : p.k === 'g' ? p.h : '';
    }).join('');
  }
  function evids(root) {   /* 가상 투자자 전망의 근거 파일 — 없으면(옛 전망 · 못 올린 날) 근거 칸을 두지 않는다. 조각(parts)이 있으면 글 자리를 조각으로 바꿔 그린다 */
    $$('[data-fc-ev]', root).forEach(function (box) {
      var id = box.getAttribute('data-fc-ev'); box.removeAttribute('data-fc-ev');
      Q.once('E' + id, function () { return data('e/' + id + '.json'); }).then(function (e) { var h = e && evid(e, id); if (h) { box.innerHTML = h; box.parentNode.hidden = false; }
        var body = box.closest ? box.closest('.mf-body') : null, why = body && body.querySelector('.mf-why.is-full');
        if (e && (e.parts || []).length && why) {
          var host = document.createElement('div'); host.className = 'mf-parts'; host.innerHTML = parts(e.parts);
          why.parentNode.replaceChild(host, why);
          if (W.nfGraphMotion) W.nfGraphMotion(host);
        }
      }, function () {});
    });
  }
  function thumbs(f) {   /* 생각 버튼 둘 — 아이콘 + `상승 17` · `하락 1`, 늘 상승이 왼쪽. 수와 내가 누른 것은 펼칠 때 채운다(counts) */
    function side(d) { var w = d === up(f) ? '저도' : '저는', n = d ? '상승' : '하락'; return '<button class="mf-side-b" type="button" data-side="' + (d ? 'up' : 'down') + '" data-say="' + w + ' ' + n + '이라고 생각해요" aria-pressed="false" aria-label="' + w + ' ' + n + '이라고 생각해요">' + K.sideIcon[d ? 'up' : 'down'] + '<span class="t"><span class="w">' + n + '</span><span class="n"></span></span></button>'; }
    return '<div class="mf-react comments" data-fc-react="' + esc(f.id) + '"><div class="mf-sides">' + side(true) + side(false) + '</div></div>';
  }
  function row(f, link) {
    if (link) SEEN[f.id] = f;
    var i = info(f);
    var hit = st(f) === 'hit', card = link && hit, rare = card && f.res.rare;   // 목록 = 맞힌 전망은 이름 줄에 녹색 점수 · 맞음 라벨(결과 상자 없음), 틀린 전망은 글자를 모두 회색으로
    var tag = !card ? '' : (f.res.pts ? '<b class="mf-pt">+' + f.res.pts + '점</b>' : '') + '<span class="fc-hit">' + (rare ? K.pill.hit.replace('맞음', K.star + '맞음') : K.pill.hit) + '</span>';
    return '<li class="mf-row' + (link ? ' is-fold' : '') + (card ? rare ? ' is-hit is-rare' : ' is-hit' : link && st(f) === 'miss' ? ' is-miss' : '') + '"' + (link ? ' data-href="' + url('id=' + f.id) + '"' : '') + '>'
      + (link ? '<div class="mf-who">' + who(f) + conf(f) + '<span class="mf-st">' + (hit ? tag : verdict(f)) + '<span class="mf-d">' + X.md(wrote(f)) + '</span></span></div>' : '')
      + title(f, i, link) + (card ? '' : win(f))
      + '<div class="mf-body">' + chartBox(f) + story(f, link ? 'is-story' : 'is-full')
      + (link ? '' : basis(f, i.name)) + thumbs(f)
      + '</div></li>';
  }
  function avatars() { X.until(function () { return W.NFBoard; }).then(function (b) { $$('[data-fc-ava]').forEach(function (i) { i.src = b.avatar({ nick: i.getAttribute('data-fc-ava') }); }); }, function () {}); }   // 그림을 고르지 않은 회원 = 댓글과 같은 그림

  /* 모두의 목록 = `투자자 전망`, 내 화면 = `내 전망`(탭 둘 = 내 시나리오 기록 · 내 전망 분석) */
  var ALL = '투자자 전망', FAB = '<a class="mf-fab" href="' + url('write=1') + '" aria-label="전망 적기">' + K.pen + '전망</a>';
  function go(q, t) { return '<a class="fc-go" href="' + url(q) + '">' + t + '<i aria-hidden="true"></i></a>'; }

  /* 봉차트 — 종목 페이지의 봉차트 카드 그대로(candle_chart.js: 가격 축 · 일 · 주 · 월 · 이동평균 · 전체 화면). 종목은 종목 파일, 지수 · 업종 ETF 는 _bars/ 파일(collect_quick.side_bars) */
  function charts(root) {
    $$('[data-fc-chart]', root).forEach(function (box) {
      if (box.__on || !box.offsetWidth) return; box.__on = 1;
      var a = box.getAttribute('data-fc-chart').split('|'), m = a[0], c = a[1], r = Q.L[m] && Q.L[m].by[c];
      Q.once('F' + m + c, function () { return Q.file(m, a[2] === 'stock' ? encodeURIComponent(c) + '.json' : '_bars/' + c.replace('^', '_') + '.json'); }).then(function (d) {
        var bs = NC.unpack(d); if (!bs || bs.length < 20) return;
        box.innerHTML = '<div class="mf-candle">' + K.candle + '</div>'; var e = $('[data-fc-candle]', box);
        e.setAttribute('data-candle', JSON.stringify({ name: a[3], dec: m === 'us' || a[2] === 'index' ? 2 : 0, bars: bs, logo: r ? X.logo(c, r.lg, 24, 0) : '' })); W.__asCandleInit();
      }).catch(function () {});   // 그래프를 못 받으면 그 칸만 비운다
    });
  }

  // ---------------------------------------------------------------- 누르기 · 창
  R.addEventListener('click', function (e) {
    var t = e.target, g = t.closest('[data-fc-tog]'), rp = t.closest('[data-fc-report]'), h;
    if (g) { var li = g.closest('.mf-row'), shut = li.classList.toggle('is-fold'); g.setAttribute('aria-expanded', !shut); g.setAttribute('aria-label', g.getAttribute('aria-label').replace(shut ? '접기' : '펼치기', shut ? '펼치기' : '접기')); if (!shut) { charts(li); counts(li); } return; }
    if (t.closest('.mf-react button')) { press(t.closest('.mf-react button')); return; }
    if (rp) { report(rp.getAttribute('data-fc-report')); return; }
    if (t.closest('a,button,[data-tip],.mf-candle,.mf-fold')) return;
    h = t.closest('[data-href]'); if (h) { hand(h.getAttribute('data-href')); if (W.asStartNav) W.asStartNav(); location.href = h.getAttribute('data-href'); }
  });
  function pop(k, ok) {
    var d = D.createElement('div'); d.innerHTML = K.pops[k]; var p = d.firstElementChild; D.body.appendChild(p); p.hidden = false; D.documentElement.style.overflow = 'hidden';
    p.addEventListener('click', function (e) { var b = e.target.closest('[data-mi-close]'); if (e.target !== p && !b) return; p.remove(); D.documentElement.style.overflow = ''; if (b && b.classList.contains('cv-tyes')) ok(); });
  }
  function board() { return X.until(function () { return W.NFBoard && W.NFBoard.api && W.NFBoard; }); }
  function member(go) { board().then(function (b) { b.need(function () { go(b); }); }).catch(function () {}); }
  function said(b, e) { b.say((e && e.status && e.message) || '잠시 뒤 다시 시도해 주세요.'); }
  function report(id) { member(function (b) { pop('report', function () { b.api('POST', '/v1/forecast/report', { id: id }).then(function () { b.say('신고를 받았습니다.', 'ok'); }, function (e) { said(b, e); }); }); }); }
  /* 생각 버튼 · 좋아요 · 싫어요 — NUM 전망마다 [상승 · 하락이라고 생각, 좋아요, 싫어요](글쓴이마다 파일 하나, 펼칠 때 받음) · MY 내가 누른 것(로그인한 때만, 화면에 있는 전망을 한 번에 물음) */
  var NUM = {}, MY = {}, ASK = {}, MYPID = null, LINE = Promise.resolve();
  function roll(e, was, now) {   /* 숫자 넘어감 — 늘면 새 수가 아래에서 올라오고, 줄면 위에서 내려온다 */
    e.innerHTML = '<span class="mf-roll' + (+now < +was ? ' is-less' : '') + '"><i>' + was + '</i><i>' + now + '</i></span>';
    var r = e.firstChild; setTimeout(function () { if (r.parentNode === e) e.textContent = now; }, 600);
  }
  function paint(id, move) {
    var n = NUM[id] || [], my = MY[id] || {};
    $$('[data-fc-react="' + id + '"]', R).forEach(function (box) {
      $$('button', box).forEach(function (b) {
        var s = b.getAttribute('data-side'), d = s || b.getAttribute('data-react'), k = n[(s ? 0 : 2) + (d === 'up' ? 0 : 1)], nb = $('.n', b) || $('span', b), was = nb.getAttribute('data-k'), now = k == null ? '' : String(k);
        if (was !== now) { nb.setAttribute('data-k', now); if (move && s && was && now) roll(nb, was, now); else nb.textContent = now; }   // 같은 수면 그대로 — 서버 답이 와도 넘어가는 중인 숫자를 끊지 않는다
        if (s) { b.setAttribute('aria-pressed', my.side === d); b.setAttribute('aria-label', b.getAttribute('data-say') + (k == null ? '' : ' ' + k)); } else { b.classList.toggle('is-on', my.v === d); b.setAttribute('aria-pressed', my.v === d); b.setAttribute('aria-label', (d === 'up' ? '좋아요' : '싫어요') + (k == null ? '' : ' ' + k)); }
      });
    });
  }
  function counts(root) {
    var ids = $$('[data-fc-react]', root).map(function (b) { return b.getAttribute('data-fc-react'); });
    ids.forEach(function (id) {
      var p = id.split('-')[0]; paint(id);
      Q.once('N' + p, function () { return data('r/' + p + '.json'); }).then(function (f) { if (!NUM[id]) NUM[id] = (f && f.n[id]) || [0, 0, 0, 0]; paint(id); }, function () {});   // 수를 못 받으면 수 자리만 비운다
    });
    X.until(function () { return W.NFAuth && W.NFBoard && W.NFBoard.api; }).then(function () { return W.NFAuth.ready ? W.NFAuth.ready() : null; }).then(function () { return W.NFAuth.user() ? asked() : null; }).catch(function () {});
  }
  function asked() {   /* 아직 안 물어본 전망에 내가 누른 것을 받아 온다 */
    var ids = $$('[data-fc-react]', R).map(function (b) { return b.getAttribute('data-fc-react'); }), a = ids.filter(function (id) { return !ASK[id]; }).slice(0, 200);
    if (a.length) {
      var p = W.NFBoard.api('GET', '/v1/forecast/react?ids=' + a.join(',')).then(function (r) { MYPID = r.pid; a.forEach(function (id) { var m = r.reacts[id]; MY[id] = m || {}; if (m && m.n) NUM[id] = m.n; paint(id); }); });
      a.forEach(function (id) { ASK[id] = p; }); p.catch(function () { a.forEach(function (id) { delete ASK[id]; }); });
    }
    return Promise.all(ids.map(function (id) { return ASK[id]; }));
  }
  function press(b) {
    var id = b.closest('[data-fc-react]').getAttribute('data-fc-react'), s = b.getAttribute('data-side'), k = s ? 'side' : 'v', d = s || b.getAttribute('data-react');
    member(function (bd) {
      LINE = LINE.then(asked).then(function () {   // 잇달아 눌러도 한 번에 하나씩
        if (id.split('-')[0] === MYPID) { bd.say('내 전망에는 누를 수 없습니다.', 'no'); return; }
        var was = MY[id][k] || null, to = was === d ? null : d, my = MY[id], num = NUM[id], o = { id: id }; o[k] = to;
        var n = num && num.slice(), at = function (x) { return (s ? 0 : 2) + (x === 'up' ? 0 : 1); };
        if (n) { if (was) n[at(was)] = Math.max(0, n[at(was)] - 1); if (to) n[at(to)]++; NUM[id] = n; }
        MY[id] = { side: my.side, v: my.v }; MY[id][k] = to; paint(id, true);
        if (to) { var sv = $('svg', b); b.style.setProperty('--cx', (sv.getBoundingClientRect().left - b.getBoundingClientRect().left + sv.clientWidth / 2 - b.clientLeft) + 'px'); b.classList.remove('is-pop'); void b.offsetWidth; b.classList.add('is-pop'); setTimeout(function () { b.classList.remove('is-pop'); }, 600); }
        return bd.api('POST', '/v1/forecast/react', o).then(function (r) { if (r.n) NUM[id] = r.n; paint(id); }, function (e) {
          MY[id] = my; NUM[id] = num; if (e && e.code === 'same') delete ASK[id];   // 다른 기기에서 이미 누름 → 다음에 누를 때 다시 물어본다
          paint(id); said(bd, e);
        });
      }).catch(function (e) { said(bd, e); });
    });
  }
  function mine() {   /* 내 전망 번호 · 오늘 남은 수 — 로그인 전이면 null */
    return X.until(function () { return W.NFAuth && W.NFBoard && W.NFBoard.api; }).then(function () { return W.NFAuth.ready ? W.NFAuth.ready() : null; }).then(function () { return W.NFAuth.user() ? W.NFBoard.api('GET', '/v1/forecast') : null; });
  }
  function failed(t) { return function () { R.innerHTML = X.retry(t); }; }
  function head(title, back, label) { return '<span data-title-back="' + back + '" data-title-back-label="' + label + '"' + (title ? ' data-head-title="' + title + '"' : '') + ' hidden></span>'; }
  function wait() { return '<div data-fc-body>' + K.wait + '</div>'; }
  function put(h) { $('[data-fc-body]', R).innerHTML = h; avatars(); }

  // ---------------------------------------------------------------- 모아 보기
  function listView() {
    var KD = [['stock', '개별 종목'], ['sector', '업종'], ['index', '지수']], kd = 'stock', rs = 'run', all = [], RS = [['run', '예상 전망'], ['done', '전망 결과']], toTop = null;
    var bar = '<div class="rt-tabs" role="tablist">' + KD.map(function (k) { return '<button class="rt-tab mf-tab" type="button" role="tab" data-k="' + k[0] + '">' + k[1] + '</button>'; }).join('') + '</div>';
    R.innerHTML = '<span data-nf-board-off data-head-title="' + ALL + '" hidden></span><div class="rt-tabs-wrap fc-top">' + bar + go('me=1', '내 전망') + '</div>' + X.tabs('data-r', RS, rs) + wait() + FAB;
    toTop = X.stick($('.fc-top', R));
    function draw() {
      $$('.mf-tab', R).forEach(function (b) { b.setAttribute('aria-selected', b.dataset.k === kd); }); $$('[data-r]', R).forEach(function (b) { b.setAttribute('aria-selected', b.dataset.r === rs); });
      if (!all.ok) return;
      var xs = all.filter(function (f) { return f.kind === kd && (st(f) === 'run') === (rs === 'run'); });
      put(xs.length ? '<ul class="mf-list is-cards">' + xs.map(function (f) { return row(f, true); }).join('') + '</ul>' : K.none[rs]);
    }
    $$('.mf-tab', R).forEach(function (b) { b.addEventListener('click', function () { kd = b.dataset.k; draw(); if (toTop) toTop(); }); }); $$('[data-r]', R).forEach(function (b) { b.addEventListener('click', function () { rs = b.dataset.r; draw(); }); }); draw();
    Promise.all([data('new.json'), mark()]).then(function (a) {
      all = merge(a[0] && a[0].items, function () { return true; }); all.ok = 1;
      return lists(['kr', 'us'].filter(function (m) { return all.some(function (f) { return f.mkt === m && f.kind === 'stock'; }); }));
    }).then(draw).catch(function () { put(X.retry('전망을 불러오지 못했습니다')); });
  }

  // ---------------------------------------------------------------- 전망을 연 화면
  var SEEN = {};   /* 화면에 그린 전망 — 줄을 누르면 연 화면이 파일을 기다리지 않고 바로 그리게 넘긴다(sessionStorage, 2분) */
  function hand(href) { var m = /[?&]id=([^&]+)/.exec(href || ''), f = m && SEEN[m[1]]; if (f) try { sessionStorage.setItem('nf-fc-open', JSON.stringify({ at: Date.now(), f: f })); } catch (e) {} }
  function handed(id) { try { var o = JSON.parse(sessionStorage.getItem('nf-fc-open') || 'null'); return o && o.f && o.f.id === id && Date.now() - o.at < 12e4 ? o.f : null; } catch (e) { return null; } }
  function openView(id) {
    var pid = id.split('-')[0], drawn = '';
    R.innerHTML = head('', url(), ALL) + '<span data-nf-board-key="p-fc-' + id + '" hidden></span>' + wait();
    function draw(f, others) {   /* 전망 한 건 + 같은 대상의 다른 전망 — 넘겨받은 줄로 먼저 그리고, 파일이 오면 달라진 때만 다시 그린다 */
      var i = info(f), xs = (others || []).slice().sort(function (x, y) { return (x.way === 'up' ? 0 : 1) - (y.way === 'up' ? 0 : 1); });   // 상승 쪽 먼저
      var cnt = [['상승', 'mf-up', 'up'], ['하락', 'mf-dn', 'down']].map(function (s) { var k = xs.filter(function (x) { return x.way === s[2]; }).length; return k ? '<span class="' + s[1] + '">' + s[0] + ' ' + k + '건</span>' : ''; }).join('');
      var sec = xs.length ? '<div class="mf-sec"><div class="mf-oc-h"><h2>' + (i.row ? X.logo(f.code, i.row.lg, 35, 11) : '') + esc(i.name) + '의 다른 전망</h2><span class="mf-oc-n">' + cnt + '</span></div><ul class="mf-ors">'
        + xs.map(function (x) { SEEN[x.id] = x; return '<li class="mf-or" data-href="' + url('id=' + x.id) + '"><span class="mf-who">' + who(x) + '</span><span class="mf-or-b"><b class="' + (up(x) ? 'mf-up' : 'mf-dn') + '">' + fill(K.triSmall, { A: up(x) ? '▲' : '▼' }) + x.pct + '%</b> 이상 ' + word(x) + '</span></li>'; }).join('') + '</ul></div>' : '';
      var key = JSON.stringify([f, xs.map(function (x) { return x.id; }), !!i.row]); if (key === drawn) return; drawn = key;
      put('<ul class="mf-list is-open">' + row(f, false) + '</ul>' + sec); charts(R); counts($('.mf-row', R)); evids(R);
      X.until(function () { return $('.post-title-label') || $('h3.post-title'); }).then(function (t) { t.innerHTML = '<span class="mf-hd">' + who(f) + conf(f) + '</span>'; avatars(); });   // 제목 줄 = 투자자(그림 · 별명 · 라벨 · 자신감)
    }
    function rest(f) {   /* 종목 이름 · 가격(목록) → 같은 대상의 다른 전망 */
      var others = null;
      lists(f.kind === 'stock' ? [f.mkt] : []).then(function () { draw(f, others); });
      data(tpath(f.mkt, f.code)).catch(function () { return null; }).then(function (t) {
        others = merge(t && t.items, function (x) { return x.mkt === f.mkt && x.code === f.code; }).filter(function (x) { return x.id !== id && st(x) === 'run'; });
        return lists(f.kind === 'stock' ? [f.mkt] : []).then(function () { draw(f, others); });
      });
    }
    var early = handed(id); if (early) rest(early);
    Promise.all([data('m/' + pid + '.json'), mark()]).then(function (a) {
      var m = a[0] || {}, f = merge((m.open || []).concat(m.done || []), function (x) { return x.pid === pid; }).filter(function (x) { return x.id === id; })[0];
      if (!f) { if (early) return; D.documentElement.classList.add('fc-gone'); put('<p class="fc-none">없거나 지워진 전망입니다.</p>'); return; }
      if (!early || !f.char || JSON.stringify(f) !== JSON.stringify(early)) { drawn = ''; rest(f); }   // 회원 전망은 라벨 단계(mark)가 온 뒤 한 번 더
    }).catch(function () { if (!early) put(X.retry('전망을 불러오지 못했습니다')); });
  }

  // ---------------------------------------------------------------- 내 시나리오 기록 · 다른 회원의 기록
  function gauge(g, s, top) { var r = [[0, 10], [10, 30]][g]; return r ? '<div style="margin:' + (top || 0) + 'px 0 ' + (top ? 0 : 8) + 'px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;padding:10px 29px 18px;">' + fill(K.gauge[g], { P: ((s - r[0]) / (r[1] - r[0]) * 100).toFixed(1), S: s }) + '</div>' : ''; }   // 점수로 오르는 두 단계까지만
  function score(done) { return done.reduce(function (a, f) { return a + (f.res.pts || 0); }, 0); }
  function recordView(pid, me) {
    if (me) X.shareUrl('me=1');
    R.innerHTML = '<span data-no-share="1" data-nf-board-off hidden></span>' + head(me ? '내 전망' : '시나리오 기록', url(), ALL) + wait();
    var empty = function () { put(me ? K.intro : K.none.who); if (me) X.share(true); };   // 내 기록 = 처음 온 사람 소개 화면
    (me ? mine().then(function (r) { return r && (r.pid || (fresh()[0] || {}).pid); }) : Promise.resolve(pid)).then(function (p) {
      if (!p) return empty();
      return Promise.all([data('m/' + p + '.json'), mark()]).then(function (a) {
        var m = a[0] || {}, done = m.done || [], all = merge((m.open || []).concat(done), function (x) { return x.pid === p; }).sort(function (x, y) { return y.at - x.at; });
        if (!all.length) return empty();
        return lists(['kr', 'us'].filter(function (k) { return all.some(function (f) { return f.mkt === k && f.kind === 'stock'; }); })).then(function () { record(p, all, done.filter(function (f) { return f.res.state !== 'none'; }), all[0], me); });
      });
    }).catch(function () { put(X.retry('기록을 불러오지 못했습니다')); });
  }
  function record(pid, all, done, who, me) {
    var g = LV[pid] || 0, s = score(done), hit = done.filter(function (f) { return f.res.state === 'hit'; }).length, P = 1, N = Math.ceil(all.length / PER), gh = gauge(g, s, 12);
    var card = '<div style="margin:16px 0 0;">' + fill(K.card, { N: done.length, H: hit, S: s, G: who.char || !gh ? '' : gh }) + '</div>';
    if (!done.length) card = '';   // 결과가 나온 전망이 없으면 맞힌 수 · 점수 카드를 두지 않는다
    var prof = face(who).replace(/^<span[^>]*>|<\/span>$/g, '') + '<b>' + esc(who.nick) + '</b>' + (who.char ? '' : '<a class="mf-gr is-big" href="' + url('label=1') + '">' + K.lvName[g] + '</a>');
    if (me) { var tw = X.titleWho('span', face(who).replace(/^<span[^>]*>|<\/span>$/g, ''), who.nick); if (tw) { tw.classList.add('fc-ttl'); if (!who.char) tw.insertAdjacentHTML('beforeend', '<a class="mf-gr is-big" href="' + url('label=1') + '">' + K.lvName[g] + '</a>'); } }   // 내 전망 = 제목 글자 자리에 얼굴 · 별명 · 라벨만
    put((me ? '' : '<div class="mf-me">' + prof + '</div>')
      + (me ? '<div class="rt-tabs-wrap fc-top fc-me"><div class="rt-tabs" role="tablist">' + [['rec', '내 시나리오 기록'], ['habit', '내 전망 분석']].map(function (t) { return '<button class="rt-tab" type="button" role="tab" data-me-tab="' + t[0] + '">' + t[1] + '</button>'; }).join('') + '</div>' + go('', ALL) + '</div>' : '')
      + '<div data-me-pane="rec">' + (me ? '' : card) + '<div class="mf-rec-top"></div><div data-fc-page></div></div>' + (me ? '<div data-me-pane="habit" hidden></div>' + FAB : ''));
    function tab(k) {
      $$('[data-me-tab]', R).forEach(function (b) { b.setAttribute('aria-selected', b.dataset.meTab === k); }); $$('[data-me-pane]', R).forEach(function (p) { p.hidden = p.dataset.mePane !== k; });
      var p = $('[data-me-pane="habit"]', R); if (k === 'habit' && !p.firstChild) p.innerHTML = done.length ? card + W.NFHabit(all, K, X, function (f) { return info(f).name; }) : K.none.habit;   // 맞힌 수 · 점수 카드는 분석 탭 맨 위
      if (W.NFMidBlank) W.NFMidBlank();
    }
    if (me) { var toTop = X.stick($('.fc-me', R)); $$('[data-me-tab]', R).forEach(function (b) { b.addEventListener('click', function () { tab(b.dataset.meTab); toTop(); history.replaceState(null, '', location.pathname + location.search + (b.dataset.meTab === 'habit' ? '#habit' : '')); }); }); tab(location.hash === '#habit' ? 'habit' : 'rec'); }
    function li(f) {
      var i = info(f), run = st(f) === 'run';
      return '<li><a class="mf-ri" href="' + url('id=' + f.id) + '"><span class="mf-rd">' + X.md(wrote(f)) + '</span><span class="mf-rm"><span class="mf-r1"><b>' + esc(i.name) + '</b><span class="mf-dir ' + (up(f) ? 'mf-up' : 'mf-dn') + '">' + signed(f) + ' 이상 ' + word(f) + '</span></span>'
        + '<span class="mf-r2" style="display:block;">' + until(f) + '까지 (' + MON[f.days] + '개월)' + (f.n == null ? '' : '<span style="display:block;">과거 기록 10번 중 ' + f.n + '번</span>') + '</span></span>'
        + '<span class="mf-rs">' + (run ? '<span class="mf-rw">' + until(f) + ' 판정</span>' : (f.res.pts ? '<b class="mf-pt">+' + f.res.pts + '점</b>' : '') + verdict(f)) + '</span></a></li>';
    }
    function draw(k) {
      P = Math.max(1, Math.min(N, k)); var mon = '', h = '';
      all.slice((P - 1) * PER, P * PER).forEach(function (f) { var d = wrote(f), t = d.slice(0, 4) + '년 ' + +d.slice(5, 7) + '월'; if (t !== mon) { h += (mon ? '</ul>' : '') + '<div class="mf-mon">' + t + '</div><ul class="mf-rec">'; mon = t; } h += li(f); }); h += '</ul>';
      if (N > 1) { h += '<nav class="mf-pg" aria-label="쪽 번호"><button type="button" class="mf-pa" data-pg="' + (P - 1) + '" aria-label="이전 쪽"' + (P === 1 ? ' disabled' : '') + '>' + K.arrow[0] + '</button>'; for (var i = Math.max(1, Math.min(P - 2, N - 4)), z = Math.min(N, i + 4); i <= z; i++) h += '<button type="button" class="mf-pn" data-pg="' + i + '" aria-current="' + (i === P ? 'page' : 'false') + '">' + i + '</button>'; h += '<button type="button" class="mf-pa" data-pg="' + (P + 1) + '" aria-label="다음 쪽"' + (P === N ? ' disabled' : '') + '>' + K.arrow[1] + '</button></nav>'; }
      var b = $('[data-fc-page]', R); b.innerHTML = h; $$('[data-pg]', b).forEach(function (x) { x.addEventListener('click', function () { draw(+x.dataset.pg); var t = $('.mf-rec-top', R); if (t.getBoundingClientRect().top < 0) t.scrollIntoView({ block: 'start' }); }); });
    }
    draw(1);
  }

  // ---------------------------------------------------------------- 라벨 설명 — 글 · 그림은 그대로 두고 내 상태만 채운다
  function labelView() {
    R.innerHTML = head('라벨 설명', url('me=1'), '내 전망') + '<span data-nf-board-off hidden></span>' + K.label;
    var slot = $('[data-fc-me]', R); function first() { slot.innerHTML = K.first; }
    mine().then(function (r) {
      if (!r || !r.pid) return first();
      return Promise.all([data('m/' + r.pid + '.json'), mark()]).then(function (a) {
        var m = a[0]; if (!m || !(m.open.length + m.done.length)) return first();
        var g = LV[r.pid] || 0, s = score(m.done), to = [10, 30][g], n = $('[data-fc-now="' + g + '"]', R); if (n) n.hidden = false;
        if (to) slot.innerHTML = fill(K.cheer[g], { L: to - s }) + gauge(g, s);
      });
    }).catch(first);
  }

  // ---------------------------------------------------------------- 전망 글쓰기 — 상승이가 묻고 내 프로필 캐릭터가 답하는 대화
  function writeView() {
    R.innerHTML = '<span data-no-share="1" data-nf-board-off hidden></span>' + head('내가 생각한 전망 글쓰기', url(), ALL) + '<div class="mf-w mfx"><div class="mfx-chat"></div></div>';
    var CH = $('.mfx-chat', R), S, EDIT = '', busy = false, TB = {}, WH = {}, MINE = [], LEFT = null, FACE = '', DONE = 0, SIG = [], RUN = 0, STILL = W.matchMedia && W.matchMedia('(prefers-reduced-motion:reduce)').matches, TA = D.createElement('textarea');
    TA.placeholder = '왜 그렇게 될 것 같은지 이야기를 적어 주세요'; TA.maxLength = 2000; TA.addEventListener('input', function () { S.txt = TA.value; grow(); });
    function grow() { TA.style.height = 'auto'; TA.style.height = Math.min(TA.scrollHeight + 2, 260) + 'px'; }
    function reset(all) { var o = S || {}; S = { kind: all ? '' : o.kind, nat: all ? '' : o.nat, t: all ? null : o.t, find: '', ch: [], dir: '', days: 0, pct: 0, txt: '', txtOk: false, conf: 0, done: null }; TA.value = ''; }
    reset(true);
    mine().then(function (r) {   // 오늘 남은 수 · 아직 기다리는 내 전망
      if (!r) return; LEFT = r.left; if (!r.pid) return;
      return Promise.all([data('m/' + r.pid + '.json'), mark()]).then(function (a) { MINE = merge(a[0] && a[0].open, function (x) { return x.pid === r.pid; }); });
    }).catch(function () {}).then(function () { if (LEFT === 0) board().then(function (b) { b.say('전망은 하루 3건까지 올릴 수 있습니다.'); }); });
    mark();
    function faces() { $$('.mfx-row.me img.av', CH).forEach(function (i) { if (FACE) { i.src = FACE; i.style.visibility = ''; } }); }
    function profile() {   // 내 쪽 얼굴 = 내 프로필 그림. 로그인이 되살아난 뒤에 물어야 한다(그 전에는 로그인 안 한 것으로 답함). 로그인 전 = 댓글의 기본 그림
      return board().then(function (b) { return Promise.resolve(W.NFAuth && W.NFAuth.ready ? W.NFAuth.ready() : null).then(function () { return b.me(); }).catch(function () { return null; }).then(function (m) { FACE = b.avatar(m || {}); }); }).catch(function () { FACE = K.face + 'a01.webp'; }).then(faces);
    }
    profile();

    function el(t, c, h) { var e = D.createElement(t); if (c) e.className = c; if (h != null) e.innerHTML = h; return e; }
    function btn(c, h, f) { var b = el('button', c, h); b.type = 'button'; b.addEventListener('click', f); return b; }
    function line(me, cls) { var r = el('div', 'mfx-row' + (me ? ' me' + (cls ? ' ' + cls : '') : '')), im = el('img', 'av'); if (!me) im.src = K.asker[cls] || K.asker.base; else if (FACE) im.src = FACE; else im.style.visibility = 'hidden'; im.alt = me ? '나' : '상승이'; var c = el('div', 'col'); r.appendChild(im); r.appendChild(c); CH.appendChild(r); return c; }
    function ask(h, mood) { var c = line(false, mood); c.appendChild(el('div', 'mfx-bub', h)); return c; }
    function me(h, key) { var c = line(true), b = key ? btn('mfx-bub', h, function () { EDIT = key; draw(); }) : el('div', 'mfx-bub', h); if (!key) b.style.cursor = 'default'; c.appendChild(b); return b; }
    function inbox(ed, his) { var d = el('div', 'mfx-in ' + (his ? 'mfx-left' : 'mfx-right') + (ed ? ' mfx-re' : '')); CH.appendChild(d); return d; }
    /* 대화 모션 — 새로 생긴 줄만 차례로: 상승이 = 점 세 개 → 말풍선, 나 = 오른쪽에서, 고르는 답 = 하나씩. 이미 나온 줄 · 답을 고쳐 고르는 중에는 움직이지 않는다.
       DONE = 다 나온 줄 수, SIG = 그 줄들의 글(다시 그릴 때 어디부터 새 줄인지 견줌), RUN = 도는 차례의 번호(다시 그리면 앞의 것은 멈춤) */
    function sig(r) { return r.className + r.textContent; }
    function draw() {
      var y = W.scrollY, run = ++RUN, rows, from, d = 0; CH.textContent = ''; talk(); rows = [].slice.call(CH.children); W.scrollTo(0, y);
      while (d < DONE && d < rows.length && SIG[d] === sig(rows[d])) d++;
      from = EDIT || STILL ? rows.length : rows.length < DONE ? d : DONE && SIG[DONE - 1] !== sig(rows[DONE - 1]) ? DONE - 1 : DONE;
      SIG = rows.slice(0, from).map(sig); DONE = from; rows.slice(from).forEach(function (r) { r.hidden = true; });
      if (STILL) { if (rows.length) follow(rows[rows.length - 1]); return; }
      play(rows, from, run);
    }
    function play(rows, i, run) {
      if (run !== RUN || i >= rows.length || !CH.isConnected) return;
      var r = rows[i], mine = r.classList.contains('me'), bub = $('.mfx-bub', r), s = sig(r), next = function (ms) { SIG[i] = s; DONE = i + 1; follow(r); setTimeout(function () { play(rows, i + 1, run); }, ms); };
      r.hidden = false; if (r.contains(TA)) grow();
      if (mine || !bub || r.classList.contains('mfx-opts')) {
        var opts = $$('.col>.mfx-bub', r); if (r.classList.contains('mfx-in') || opts.length !== 1) { r.classList.add('mfx-st'); (opts.length > 1 ? opts : $$('.mf-chip,.mfx-att-btn,.mf-find,textarea,.mf-send', r)).forEach(function (x, k) { x.style.animationDelay = k * 90 + 'ms'; }); }
        else r.classList.add('mfx-mine');
        return next(520);
      }
      r.classList.add('mfx-wait'); bub.insertAdjacentHTML('beforebegin', '<span class="mfx-dots" role="status" aria-label="입력 중"><i></i><i></i><i></i></span>'); follow(r);
      setTimeout(function () { if (run !== RUN) return; $('.mfx-dots', r).remove(); r.classList.remove('mfx-wait'); r.classList.add('mfx-said'); next(380); }, Math.min(1100, 520 + bub.textContent.length * 9));
    }
    function follow(r) { var bar = D.querySelector('.as-tabbar'), low = W.innerHeight - (bar ? bar.offsetHeight : 0) - 24, b = r.getBoundingClientRect().bottom; if (b > low) W.scrollBy({ top: b - low, behavior: STILL ? 'auto' : 'smooth' }); }
    function tap(b, f) {   /* 누른 답 — 눌린 답은 톡 튀고 나머지는 사라진 뒤 다음으로 */
      var box = b.parentNode; if (box.classList.contains('mfx-tap')) return; if (STILL) return f();
      box.classList.add('mfx-tap'); b.classList.add('mfx-hit'); setTimeout(f, 300);
    }
    /* 자리 — 상승이가 내놓는 보기(전망 거리 · 나라 · 시장 · 분야 · 종목 · 기간 · 폭)는 왼쪽, 내 말로 하는 답(이유 찾기 · 방향 · 자신감 · 글)은 오른쪽. 고른 뒤에는 모두 내 말로 오른쪽 */
    /* 고르는 답 — 아직 안 골랐거나 다시 고르는 중(EDIT)이면 답 말풍선들, 아니면 고른 답 하나(누르면 다시 고름). true = 아직 답이 없어 여기서 멈춤 */
    function choice(key, has, cur, opts, pick, his) {   // his = 상승이가 내놓는 보기(왼쪽, 얼굴 없이) — 고르면 그때 내 캐릭터가 나와 답한다
      if (has && EDIT !== key) { me(cur, S.done ? '' : key); return false; }
      var c = line(!his, his ? '' : has ? 'mfx-re' : ''); if (his) { c.parentNode.className += ' mfx-opts' + (has ? ' mfx-re' : ''); c.previousSibling.alt = ''; } if (opts.every(function (o) { return o[1].replace(/<small>.*?<\/small>|<[^>]+>/g, '').length < 10; })) c.className += ' mfx-two' + (opts.length === 3 ? ' mfx-three' : '');   // 짧은 답(모두 9자까지)만 2열, 셋이면 3열. 하나라도 길면 아래로
      opts.forEach(function (o) { var b = btn('mfx-bub' + (o[2] ? ' mfx-opt' : '') + (has && o[3] ? ' is-on' : ''), o[1], function () { if (c.classList.contains('mfx-tap') || pick(o[0], 1) === false) return; tap(b, function () { pick(o[0]); EDIT = ''; draw(); }); }); c.appendChild(b); });
      if (has) c.appendChild(btn('mfx-bub mfx-keep', '그대로 둘게요', function () { EDIT = ''; draw(); }));
      return !has;
    }
    function target(t) { var same = S.t && S.t.code === t.code && S.t.mkt === t.mkt; EDIT = ''; if (!same) { S.t = t; reset(false); table(t.mkt); reasons(t); draw(); } else draw(); }
    function table(m) {   /* 그 시장의 `10번 중 n번` 표 */
      if (TB[m]) return; Q.once('N' + m, function () { return K.n10 ? Q.file(m, '_n10.json').catch(function () { return X.getJ([K.n10 + m + '_n10.json']); }) : Q.file(m, '_n10.json'); }).then(function (d) { TB[m] = d; draw(); }, function () { TB[m] = 'x'; draw(); });
    }
    function reasons(t) {   /* 그 대상의 오를 만한 · 내릴 만한 이유 — 파일이 없거나 못 받으면 이유 찾기 걸음 없이 */
      var k = t.mkt + t.code, f = '_why/' + encodeURIComponent(t.code.replace('^', '_')) + '.json'; if (WH[k]) return;
      Q.once('W' + k, function () { return K.why ? X.getJ([K.why + t.mkt + '/' + f]) : Q.file(t.mkt, f); }).then(function (d) { return d.r || []; }, function () { return []; }).then(function (r) { WH[k] = r; draw(); });
    }
    function openWhy() {   /* 이유 고르는 창 — 고른 쪽의 줄만, 분류 = 탭. 닫으면 고른 것이 내 말이 된다 */
      var all = WH[S.t.mkt + S.t.code].filter(function (x) { return x.s === S.find; }), cats = all.map(function (x) { return x.c; }).filter(function (c, i, a) { return a.indexOf(c) === i; }), cat = 0;
      var d = el('div', '', K.pops.why), p = d.firstElementChild, host = $('.mfx-pop-host', p), tt = $('.rt-pop-title', p), im = el('img', 'mfx-hc');
      im.alt = ''; im.width = im.height = 48; im.src = K.whyFace[S.find]; tt.textContent = S.t.name + ' ' + WW[S.find]; tt.parentNode.insertBefore(im, tt); $('.rt-pop-box', p).setAttribute('aria-label', tt.textContent);
      function list(y) {
        host.textContent = ''; var tabs = el('div', 'mfx-segs'), box = el('div', 'mfx-cards'); tabs.setAttribute('role', 'tablist');
        cats.forEach(function (c, i) { var b = btn('seg', esc(c), function () { cat = i; var x = tabs.scrollLeft; list(0); $('.mfx-segs', host).scrollLeft = x; }); b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', i === cat); tabs.appendChild(b); });
        all.filter(function (x) { return x.c === cats[cat]; }).forEach(function (x) {
          var c = btn('mfx-c is-' + x.s, (x.a ? '<span class="mfx-c-n">' + esc(x.a) + '</span>' : '') + '<span class="mfx-c-t">' + esc(x.t) + '</span>' + (x.b ? '<span class="mfx-c-s">' + esc(x.b) + '</span>' : ''), function () {
            var i = S.ch.indexOf(x); if (i >= 0) S.ch.splice(i, 1); else if (S.ch.length < 10) S.ch.push(x); else { board().then(function (b) { b.say('이유는 10개까지 고를 수 있습니다.'); }); return; }
            c.setAttribute('aria-pressed', i < 0);
          });
          c.setAttribute('aria-pressed', S.ch.indexOf(x) >= 0); box.appendChild(c);
        });
        host.appendChild(tabs); host.appendChild(box); box.scrollTop = y;
      }
      list(0); D.body.appendChild(p); p.hidden = false; D.documentElement.style.overflow = 'hidden';
      p.addEventListener('click', function (e) { if (e.target !== p && !e.target.closest('[data-win-close]')) return; p.remove(); D.documentElement.style.overflow = ''; draw(); });
    }
    function chip(t, lab, lg) { var b = btn('mf-chip', (lg || '') + esc(lab), function () { tap(b, function () { target(t); }); }); return b; }
    function stock(m, r) { return { kind: 'stock', mkt: m, code: r.t, name: r.n, lg: r.lg }; }
    function pick(h) {
      var w = el('div', 'mf-chips mfx-pickc');
      if (S.kind === 'index') { K.indexOrder.forEach(function (x) { w.appendChild(chip({ kind: 'index', mkt: x[0], code: x[1], name: K.index[x[1]] }, K.index[x[1]])); }); h.appendChild(w); }
      if (S.kind === 'sector') {
        K.hot[S.nat].forEach(function (c) { w.appendChild(chip({ kind: 'sector', mkt: S.nat, code: c, name: NAT[S.nat] + ' ' + K.sector[S.nat][c] + ' 업종' }, K.sector[S.nat][c])); });
        w.appendChild(btn('mf-chip mfx-none', '찾는 분야가 없어요', function () { S.kind = 'stock'; S.nat = ''; S.t = null; EDIT = ''; reset(false); draw(); })); h.appendChild(w);
      }
      if (S.kind === 'stock') {
        var f = el('div', 'mf-find'), inp = el('input'), ul = el('ul', 'mf-sugg'); inp.type = 'text'; inp.placeholder = '종목 이름 입력 (예: 삼성)'; inp.autocomplete = 'off'; f.appendChild(inp); f.appendChild(ul); h.appendChild(f);
        var find = function () {
          var q = inp.value.trim().toLowerCase(), hit = []; ul.textContent = ''; if (!q) return;
          ['kr', 'us'].forEach(function (m) { var L = Q.L[m]; if (L) Object.keys(L.by).forEach(function (c) { var r = L.by[c], n = r.n.toLowerCase(), k = c.toLowerCase(); if (!L.etf[c] && (n.indexOf(q) >= 0 || k.indexOf(q) >= 0)) hit.push([k === q || n === q ? 0 : / ADR$/.test(r.n) ? 3 : n.indexOf(q) === 0 || k.indexOf(q) === 0 ? 1 : 2, -(r.c || 0) * (m === 'us' ? 1400 : 1), m, r]); }); });
          hit.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; }).slice(0, 6).forEach(function (x) { var li = el('li', '', '<span class="mfx-sg">' + X.logo(x[3].t, x[3].lg, 24, 6) + esc(x[3].n) + '</span><small>' + esc(x[3].t) + '</small>'); li.addEventListener('click', function () { target(stock(x[2], x[3])); }); ul.appendChild(li); });
          if (!hit.length && Q.L.kr && Q.L.us) ul.appendChild(el('li', '', '<small>찾는 종목이 없습니다</small>'));
        };
        inp.addEventListener('input', find); w.className += ' mfx-quick'; h.appendChild(w);
        lists(['kr', 'us']).then(function () { K.quick.forEach(function (x) { var r = Q.L[x[0]] && Q.L[x[0]].by[x[1]]; if (r) w.appendChild(chip(stock(x[0], r), r.n, X.logo(r.t, r.lg, 20, 6))); }); if (Q.L.kr || Q.L.us) find(); else h.insertBefore(el('p', 'mf-small', '종목 목록을 불러오지 못했습니다.'), w); });
      }
    }
    function rate(p) { return n10(TB[S.t.mkt], S.t.code, S.dir, p, S.days); }
    function offer() { var a = TB[S.t.mkt].steps, i = 0; while (i < a.length - 1 && rate(a[i]) > K.pickMax) i++; return a.slice(i, i + 4); }   // 너무 흔한 폭은 내놓지 않는다 — 10번 중 6번 이하인 폭 가운데 낮은 것부터 네 칸
    function fit() { if (S.pct && offer().indexOf(S.pct) < 0) S.pct = 0; }
    function waiting(d) { return MINE.some(function (x) { return x.mkt === S.t.mkt && x.code === S.t.code && x.days === d; }); }
    function end() { return until({ mkt: S.t.mkt, at: Date.now(), days: S.days }); }

    var KO = { index: ['요즘 시장을 전망', '코스피 · 코스닥 · S&amp;P 500 · 나스닥', '어느 시장이요?'], sector: ['핫한 분야를 전망', '반도체 · 2차전지 · 바이오 …', '어떤 분야요?'], stock: ['내가 관심을 둔 종목을 전망', '삼성전자 · 엔비디아 …', '어떤 종목이요?'] }, NATS = { kr: '한국에서요', us: '미국에서요' }, WW = { up: '오를 만한 이유', dn: '내릴 만한 이유' };
    function talk() {
      ask('안녕하세요, 작가님!<br><b>오늘의 시나리오 작성을 도와드릴까요?</b>', 'hi'); me('네, 도와주세요');
      ask('좋아요.<br><b>먼저 무엇을 전망할지 골라 주세요.</b>');
      if (choice('kind', !!S.kind, S.kind && KO[S.kind][0], ['index', 'sector', 'stock'].map(function (k) { return [k, KO[k][0] + '<small>' + KO[k][1] + '</small>', 1, k === S.kind]; }), function (k, test) { if (!test && k !== S.kind) { S.kind = k; S.nat = ''; S.t = null; reset(false); } }, true)) return;
      if (S.kind === 'sector') {
        ask('<b>어느 나라에서 뜨는 분야요?</b>');
        if (choice('nat', !!S.nat, NATS[S.nat], ['kr', 'us'].map(function (k) { return [k, NAT[k], 0, k === S.nat]; }), function (k, test) { if (!test && k !== S.nat) { S.nat = k; S.t = null; reset(false); } }, true)) return;
      }
      ask('<b>' + KO[S.kind][2] + '</b>'); var h;
      if (!S.t || EDIT === 't') { h = inbox(!!S.t, true); pick(h); if (!S.t) return; h.appendChild(btn('mf-chip mfx-none mfx-keepc', '그대로 둘게요', function () { EDIT = ''; draw(); })); }
      else me((S.t.lg ? '<span class="mfx-logo">' + X.logo(S.t.code, S.t.lg, 28, 6) + '</span>' : '') + '<b>' + esc(S.t.name) + '</b>' + josa(S.t.name, '을', '를') + ' 전망할게요.', S.done ? '' : 't');
      var nm = esc(S.t.name), tb = TB[S.t.mkt];
      var wy = WH[S.t.mkt + S.t.code]; if (!tb || !wy) { ask('과거 기록을 찾아보고 있어요.', 'find'); return; }
      if (tb === 'x') { ask('과거 기록을 불러오지 못했어요.<br>잠시 뒤에 다시 와 주세요.'); return; }
      if (!tb.rows[S.t.code]) { ask(nm + josa(S.t.name, '은', '는') + ' 아직 과거 기록이 부족해요.<br><b>다른 대상을 골라 주세요.</b>'); return; }
      if (wy.length) {   /* 이유 찾기 */
        var FL = { up: '<span class="mfx-up">▲</span> 오를 만한 이유를 찾아 주세요', dn: '<span class="mfx-dn">▼</span> 내릴 만한 이유를 찾아 주세요', n: '괜찮아요, 바로 정할게요' };
        ask(nm + '에 관심이 많으셨군요!<br><b>제가 관련 자료를 찾아볼까요?</b>', 'find');
        if (choice('find', !!S.find, FL[S.find], ['up', 'dn', 'n'].filter(function (k) { return k === 'n' || wy.some(function (x) { return x.s === k; }); }).map(function (k) { return [k, FL[k], 0, k === S.find]; }), function (k, test) { if (!test && k !== S.find) { S.find = k; S.ch = []; } })) return;
        if (S.find !== 'n') {
          ask(WW[S.find] + '를 찾아볼게요.<br><b>눈에 띄는 걸 골라 보세요.</b>', 'find');
          if (!S.ch.length) { inbox().appendChild(btn('mfx-att-btn', K.clip + '<span>' + WW[S.find] + ' 찾기</span>', openWhy)); return; }
          var pb = me('이게 눈에 띄네요.<ul class="mfx-atts">' + S.ch.map(function (x) { return '<li class="is-' + x.s + '"><span>' + esc(x.t) + '</span></li>'; }).join('') + '</ul>'); if (!S.done) pb.appendChild(btn('mfx-att-btn mfx-again', K.clip + '<span>다시 찾기</span>', openWhy));
        }
      }
      var gs = { up: 'up', dn: 'down' }[S.find] || '', ot = gs === 'up' ? 'down' : 'up';
      ask(gs ? WW[S.find] + '를 고르셨네요.<br><b>' + nm + josa(S.t.name, '이', '가') + ' ' + (gs === 'up' ? '상승' : '하락') + '할 것 같으신 거죠?</b>' : (wy.length ? '좋아요.' : nm + josa(S.t.name, '이군요', '군요') + '!') + '<br><b>' + nm + josa(S.t.name, '은', '는') + ' 어떻게 될 것 같으세요?</b>');
      var DL = { up: '<span class="mfx-up">▲ 상승</span>할 것 같아요', down: '<span class="mfx-dn">▼ 하락</span>할 것 같아요' };
      if (gs) { DL[gs] = '네, ' + DL[gs]; DL[ot] = '아니요, ' + DL[ot]; }
      if (choice('dir', !!S.dir, DL[S.dir], (gs ? [gs, ot] : ['up', 'down']).map(function (k) { return [k, DL[k], 0, k === S.dir]; }), function (k, test) { if (test) return; S.dir = k; if (S.days) fit(); })) return;
      var u = S.dir === 'up', dw = u ? '상승' : '하락', dc = u ? 'mfx-up' : 'mfx-dn';
      ask('<b>' + dw + '이 언제까지 이어질 것 같으세요?</b>');
      if (choice('days', !!S.days, S.days && '<b>' + MON[S.days] + '개월 후(' + end() + ')</b>까지요.', [20, 40, 60].map(function (d) { return [d, MON[d] + '개월 후까지', 0, d === S.days]; }), function (d, test) { if (waiting(d)) { board().then(function (b) { b.say('같은 대상 · 같은 기간의 전망이 아직 결과를 기다리고 있습니다.'); }); return false; } if (test) return; S.days = d; fit(); }, true)) return;
      ask(MON[S.days] + '개월 후까지군요.<br><b>그때까지 얼마나 ' + dw + '할 것 같으세요?</b>');
      if (choice('pct', !!S.pct, '<b class="' + dc + '">' + S.pct + '% 이상</b>이요.', offer().map(function (p) { return [p, '<b class="' + dc + '">' + (u ? '+' : '−') + p + '% 이상</b><small>지난 10년 10번 중 ' + rate(p) + '번</small>', 1, p === S.pct]; }), function (p, test) { if (!test) S.pct = p; }, true)) return;
      /* 과거 기록은 사실로만 말한다(앞날의 보장처럼 말하지 않는다) */
      var n = rate(S.pct), rec = '지난 10년 동안 <b>10번 중 ' + n + '번</b>', tier = n >= 9 ? 5 : n >= 7 ? 4 : n >= 4 ? 3 : n >= 2 ? 2 : 1, go = '<br><b>그럼 앞으로 어떤 이야기가 펼쳐질까요?</b>';
      ask(tier === 5 ? rec + ' 있던 일이에요.<br>지난 10년엔 자주 있던 일이지만, 이번에도 그럴지는 지나 봐야 알죠.' + go
        : tier === 4 ? rec + ' 있던 일이에요.<br>과거에는 그런 편이었는데, 이번에는 어떨까요?' + go
        : tier === 3 ? rec + ' 있던 일이에요.<br>과거 기록만 보면 동전 던지기네요. 앞면일까요, 뒷면일까요?' + go
        : tier === 2 ? '오, ' + rec + '뿐이었어요.<br>과거에는 드물었던 쪽을 고르셨네요. 과감한데요?<br><b>어떤 이야기가 숨어 있는지 들려주세요.</b>'
        : n === 0 ? '와우, 정말요? 지난 10년 동안 <b>한 번도 없던 일</b>이에요.<br>처음 있는 일을 내다보시는 거네요.<br><b>어떤 이야기가 숨어 있는지 꼭 들려주세요.</b>'
        : '와우, 정말요? ' + rec + ' 있을까 말까 한 일이에요.<br>이게 맞으면 정말 대단한 건데요.<br><b>어떤 이야기가 숨어 있는지 꼭 들려주세요.</b>', tier <= 2 ? 'wow' : '');
      if (!S.txtOk || EDIT === 'txt') {
        var ed = S.txtOk; h = inbox(ed); h.className = 'mfx-in' + (ed ? ' mfx-re' : ''); h.appendChild(TA); setTimeout(grow, 0);
        h.appendChild(btn('mf-send', K.sendIcon + (ed ? '고쳐서 보내기' : '보내기'), function () { if (!TA.value.trim()) { TA.focus(); board().then(function (b) { b.say('왜 그렇게 생각하시는지 이야기를 적어 주세요.'); }); return; } S.txt = TA.value; S.txtOk = true; EDIT = ''; draw(); }));
        if (!ed) return; h.appendChild(btn('mf-chip mfx-none mfx-keepc', '그대로 둘게요', function () { EDIT = ''; draw(); }));
      } else { me('', S.done ? '' : 'txt').textContent = S.txt.trim(); CH.lastChild.querySelector('.mfx-bub').style.whiteSpace = 'pre-line'; }
      ask(tier <= 2 ? '흥미로운 이야기네요.<br><b>그런데 정말 자신 있으세요?</b>' : '잘 들었어요.<br><b>이 시나리오, 얼마나 자신 있으세요?</b>');
      if (choice('conf', !!S.conf, K.confName[S.conf], [1, 2, 3].map(function (k) { return [k, K.confName[k], 0, k === S.conf]; }), function (k, test) { if (!test) S.conf = k; })) return;
      var RC = [['그래도 과감하게 적어 본 게 멋져요.', '과거에 드물던 시나리오에 꽤 자신 있으시군요. 기대할게요.', '확신까지! 결과가 정말 궁금해지네요.'], ['솔직해서 좋아요. 동전은 던져 봐야 아니까요.', '좋아요, 지켜볼게요.', '동전 던지기에서 확신이라, 뭔가 보신 게 있군요.'], ['신중하시네요. 과거는 과거일 뿐이니까요.', '좋아요, 지켜볼게요.', '좋아요. 이번에도 과거와 같을지 같이 지켜봐요.']];
      var c = ask(RC[tier <= 2 ? 0 : tier === 3 ? 1 : 2][S.conf - 1] + '<br><b>이 시나리오로 등록할까요?</b>'), dots = ''; for (var i = 1; i <= 3; i++) dots += '<i class="' + (i <= S.conf ? 'on' : '') + '"></i>';
      var small = S.t.kind === 'stock' && BIG[S.t.mkt] && BIG[S.t.mkt].indexOf(S.t.code) < 0;
      c.className += ' mfx-full'; c.appendChild(el('div', 'mfx-card is-' + (u ? 'up' : 'dn'), '<p class="mfx-line">' + nm + josa(S.t.name, '은', '는') + ' ' + end() + '까지 ' + S.pct + '% 이상 <span class="' + (u ? 'u' : 'd') + '">' + dw + '</span>할 것 같습니다.</p><p class="mfx-past">과거 기록 <b>10번 중 ' + n + '번</b> — 지난 10년 동안 ' + MON[S.days] + '개월 안에 그렇게 된 횟수입니다</p>'
        + '<p class="mfx-conf">' + K.confIcon[u ? 0 : 1] + '<span>자신감</span><span class="mfx-cd">' + dots + '</span><b>' + K.confName[S.conf] + '</b></p><ul class="mfx-why">' + S.ch.map(function (x) { return '<li>' + esc(x.t) + '</li>'; }).join('') + '<li style="white-space:pre-line;">' + esc(S.txt.trim()) + '</li></ul>' + (small ? '<p class="mf-small" style="margin-top:8px;">' + K.smallWrite + '</p>' : '')));
      if (!S.done) { h = line(false); h.parentNode.className += ' mfx-opts mfx-reg'; h.previousSibling.alt = ''; h.className += ' mfx-full'; var sb = btn('mf-send', K.regIcon + '등록', function () { member(function () { profile(); if (!$('[data-mi-pop]', D.body)) pop('send', send); }); }); sb.disabled = busy; h.appendChild(sb); return; }
      me('네, 등록할게요');
      ask('등록했어요! <b>' + until(S.done) + '</b>에 결과를 알려 드릴게요.<br>그날까지 저도 같이 지켜볼게요.', 'joy');
      var ce = line(true); ce.appendChild(btn('mfx-bub', '내 기록 보러 갈게요', function () { location.href = url('me=1'); })); ce.appendChild(btn('mfx-bub', '하나 더 써 볼게요', function () { EDIT = ''; reset(true); DONE = 0; SIG = []; draw(); W.scrollTo(0, 0); }));
    }
    function send() {
      if (busy) return; busy = true; draw();
      board().then(function (b) {
        return b.api('POST', '/v1/forecast', { kind: S.t.kind, mkt: S.t.mkt, code: S.t.code, way: S.dir, pct: S.pct, days: S.days, conf: S.conf, why: S.ch.map(function (x) { return x.k; }), text: S.txt.trim() }).then(function (r) { S.done = r.item; keep(r.item); MINE.unshift(r.item); busy = false; draw(); }, function (e) {
          busy = false; if (e && e.code === 'why') { var k = S.t.mkt + S.t.code; S.ch = []; delete WH[k]; Q.forget('W' + k); reasons(S.t); }   // 고르는 사이에 이유 파일이 바뀜 — 새 파일로 다시 고른다
          draw(); said(b, e);
        });
      });
    }
    draw();
  }

  var id = SP.get('id') || '', m = SP.get('m') || '';
  if (/^[a-z0-9]{12}-[a-z0-9]{8,9}$/.test(id)) openView(id);
  else if (SP.get('write')) writeView();
  else if (SP.get('me')) recordView('', true);
  else if (/^[a-z0-9]{12}$/.test(m)) recordView(m, false);
  else if (SP.get('label')) labelView();
  else listView();
})();
