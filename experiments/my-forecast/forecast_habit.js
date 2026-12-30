/* 내 전망 분석 탭 — window.NFHabit(all, K, X, name) → HTML. 쓴 전망의 방향 · 기간 · 폭 · 대상 · 이유와 판정 결과를 이 브라우저에서 세기만 한다(새 요청 0 · AI 0).
   all = 회원 기록 파일(v1/fc/m)의 전망 줄, name(f) = 대상 이름. 맞음 · 틀림은 판정 실행이 붙인 값(res) 그대로. `과거 기록대로였다면` = 전망마다 붙은 10번 중 n번을 더한 값. */
window.NFHabit = function (all, K, X, name) {
  'use strict';
  var UP = '#ED8E87', DN = '#82B1F0', MAIN = '#F59E0B', SER = ['#F59E0B', '#14B8A6', '#A78BFA', '#94A3B8'], GRAY = '#6B7280', esc = X.esc, N = all.length;
  var xs = all.slice().sort(function (a, b) { return a.at - b.at; }), done = xs.filter(function (f) { return f.res && f.res.state !== 'none'; });
  function cnt(l, t) { return l.filter(t).length; }
  function hit(f) { return f.res && f.res.state === 'hit'; }
  function up(f) { return f.way === 'up'; }
  function pc(a, b) { return b ? Math.round(a / b * 100) : 0; }
  function base(l) { return Math.round(l.reduce(function (s, f) { return s + (f.n || 0); }, 0) / 10); }
  function B(t) { return '<b>' + t + '</b>'; }
  function josa(w, a, b) { var c = w.charCodeAt(w.length - 1); return c >= 0xAC00 && c <= 0xD7A3 ? ((c - 0xAC00) % 28 ? a : b) : b; }
  function fill(h, o) { Object.keys(o).forEach(function (k) { h = h.split('%' + k + '%').join(o[k]); }); return h; }
  function card(q, a, h) { return '<div style="margin:0 0 10px;">' + fill(K.habit.card, { Q: q, A: a, H: h }) + '</div>'; }
  function say(t) { return fill(K.habit.say, { S: t }); }
  function title(t) { return fill(K.habit.title, { T: t }); }
  function box(h) { return '<div class="fh-box">' + h + '</div>'; }
  function top(rows) { return rows.slice().sort(function (a, b) { return b[1] - a[1]; })[0]; }

  /* 비율 막대 한 줄 — rows = [이름, 수, 색] */
  function ratio(t, rows) {
    rows = rows.filter(function (r) { return r[1]; });
    return '<div class="fh-ra"><div class="fh-ra-t">' + t + '</div><div class="fh-ra-b">' + rows.map(function (r) { return '<i style="flex:' + r[1] + ' 1 0;background:' + r[2] + ';"></i>'; }).join('') + '</div><div class="fh-ra-l">'
      + rows.map(function (r) { return '<span><i style="background:' + r[2] + ';"></i>' + r[0] + ' <b>' + r[1] + '건</b></span>'; }).join('') + '</div></div>';
  }
  /* 내 결과 ↔ 과거 기록대로였다면 — 얇은 막대 두 줄 */
  function pair(t, l) {
    if (!l.length) return ''; var h = cnt(l, hit), b = base(l), n = l.length;
    function bar(v, c) { return '<span class="fh-tr"><i style="width:' + pc(v, n) + '%;background:' + c + ';"></i></span>'; }
    return '<div class="fh-pr"><div class="fh-pr-t"><span>' + t + '</span><small>결과 ' + n + '건</small></div><div class="fh-pr-r"><em>맞힌 전망</em>' + bar(h, MAIN) + '<b>' + h + '건</b></div><div class="fh-pr-r is-cmp"><em>과거 기록대로면</em>' + bar(b, '#CBD5E1') + '<b>' + b + '건</b></div></div>';
  }

  var ups = cnt(xs, up), dns = N - ups, KD = { stock: '개별 종목', sector: '업종', index: '지수' }, MON = { 20: '1개월', 40: '2개월', 60: '3개월' };
  var kinds = ['stock', 'sector', 'index'].map(function (k, i) { return [KD[k], cnt(xs, function (f) { return f.kind === k; }), SER[i]]; });
  var days = [20, 40, 60].map(function (d, i) { return [MON[d], cnt(xs, function (f) { return f.days === d; }), SER[i]]; });
  var pcts = [['5% 이하', 0, 5], ['7 ~ 10%', 6, 10], ['15% 이상', 11, 999]].map(function (p, i) { return [p[0], cnt(xs, function (f) { return f.pct >= p[1] && f.pct <= p[2]; }), SER[i]]; });
  var out = '', dir = ups >= dns ? '상승' : '하락', dn1 = Math.max(ups, dns);

  /* 대상마다 묶기 — 두 번 이상 전망한 것만 되풀이를 볼 수 있다 */
  var by = {}; xs.forEach(function (f) { var k = f.mkt + f.code; (by[k] = by[k] || []).push(f); });
  var rep = Object.keys(by).map(function (k) { return by[k]; }).filter(function (l) { return l.length > 1; }).sort(function (a, b) { return b.length - a.length; });
  function oneWay(l) { return cnt(l, up) === l.length || !cnt(l, up); }
  var stuck = rep.filter(oneWay);

  out += K.habit.top.replace('%1%', N + '건 중 ' + dn1 + '건이 ' + dir + ' 전망이에요.').replace('%2%', stuck.length ? esc(name(stuck[0][0])) + josa(name(stuck[0][0]), '은', '는') + ' ' + stuck[0].length + '번 모두 ' + (up(stuck[0][0]) ? '상승' : '하락') + '으로 봤어요.' : '같은 대상도 그때그때 다르게 봤어요.');

  /* 1. 어떻게 */
  out += card('주로 어떻게 전망할까?', dir + ' · ' + top(days)[0], box(ratio('방향', [['상승', ups, UP], ['하락', dns, DN]]) + ratio('기간', days) + ratio('예상한 폭', pcts) + ratio('대상', kinds)));

  /* 2. 왜 — 이유 분류마다 전망 수(한 전망이 같은 분류를 여럿 골라도 한 번) */
  var why = {}; xs.forEach(function (f) { var s = {}; (f.why || []).forEach(function (w) { if (w.c && !s[w.c]) { s[w.c] = 1; (why[w.c] = why[w.c] || []).push(f); } }); });
  var ws = Object.keys(why).map(function (c) { return [c, why[c].length, why[c]]; }).sort(function (a, b) { return b[1] - a[1]; });
  if (ws.length) {
    var big = ws[0][1], none = cnt(xs, function (f) { return !(f.why || []).length; });
    out += card('왜 그렇게 전망했을까?', ws[0][0], title('전망할 때 고른 이유 (단위 : 건)') + box(ws.map(function (w) {
      var u = cnt(w[2], up), d = w[1] - u, r = w[2].filter(function (f) { return done.indexOf(f) >= 0; });
      return '<div class="fh-w"><div class="fh-w-t"><span>' + esc(w[0]) + '</span><b>' + w[1] + '건</b></div><div class="fh-w-b"><i style="width:' + u / big * 100 + '%;background:' + UP + ';"></i><i style="width:' + d / big * 100 + '%;background:' + DN + ';"></i></div>'
        + (r.length ? '<small>결과 ' + r.length + '건 중 ' + cnt(r, hit) + '건 맞음 · 과거 기록대로면 ' + base(r) + '건</small>' : '') + '</div>';
    }).join('') + '<div class="fh-lg"><span><i style="background:' + UP + ';"></i>상승 전망</span><span><i style="background:' + DN + ';"></i>하락 전망</span></div>')
      + say('가장 자주 고른 이유는 ' + B(esc(ws[0][0])) + josa(ws[0][0], '이에요', '예요') + '. ' + N + '건 중 ' + ws[0][1] + '건에서 골랐어요.' + (none ? ' 이유를 고르지 않고 쓴 전망은 ' + none + '건이에요.' : '')));
  }

  /* 3. 고정관념 — 대상마다 쓴 순서대로 방향 */
  if (rep.length) {
    var line = function (l) {
      return '<div class="fh-s"><div class="fh-s-t"><b>' + esc(name(l[0])) + '</b><span>' + (oneWay(l) ? l.length + '번 모두 ' + (up(l[0]) ? '상승' : '하락') : '상승 ' + cnt(l, up) + '번 · 하락 ' + (l.length - cnt(l, up)) + '번') + '</span></div><div class="fh-s-d">'
        + l.map(function (f) { return '<span><i style="background:' + (up(f) ? UP : DN) + ';">' + (up(f) ? '▲' : '▼') + '</i><small>' + (!f.res ? '대기' : hit(f) ? '<b>맞음</b>' : f.res.state === 'none' ? '–' : '틀림') + '</small></span>'; }).join('') + '</div></div>';
    };
    out += card('내 고정관념은?', stuck.length ? '늘 같은 방향 ' + stuck.length + '개' : '한쪽만 본 대상 없음', title('두 번 이상 전망한 대상 (왼쪽부터 쓴 순서)') + box(rep.slice(0, 5).map(line).join('')
      + (rep.length > 5 ? '<details class="fh-more"><summary>' + (rep.length - 5) + '개 더 보기</summary>' + rep.slice(5).map(line).join('') + '</details>' : ''))
      + say(stuck.length ? stuck.slice(0, 2).map(function (l) { return B(esc(name(l[0]))) + josa(name(l[0]), '은', '는') + ' ' + l.length + '번 모두 ' + (up(l[0]) ? '상승' : '하락') + ' 전망이고, 결과가 나온 ' + cnt(l, function (f) { return done.indexOf(f) >= 0; }) + '건 중 ' + cnt(l, hit) + '건이 맞았어요.'; }).join(' ') : '두 번 이상 전망한 ' + rep.length + '개 모두 상승 · 하락을 한 번씩은 봤어요.'));
  }

  /* 4. 되풀이 — 결과를 본 뒤 같은 대상을 다시 쓴 전망의 방향 */
  var af = { miss: [0, 0], hit: [0, 0] };
  rep.forEach(function (l) { l.forEach(function (f, i) {
    if (!i) return; var t = new Date(f.at + 324e5).toISOString().slice(0, 10), p = l.slice(0, i).filter(function (x) { return x.res && af[x.res.state] && x.res.day < t; }).sort(function (a, b) { return a.res.day < b.res.day ? 1 : -1; })[0];
    if (p) af[p.res.state][p.way === f.way ? 0 : 1]++;
  }); });
  var m = af.miss, mt = m[0] + m[1], ht = af.hit[0] + af.hit[1];
  if (mt) {
    out += card('틀린 뒤 생각을 바꿨을까?', mt + '번 중 ' + m[1] + '번', title('결과를 본 뒤 같은 대상을 다시 전망했을 때') + box(ratio('틀린 뒤 (' + mt + '번)', [['같은 방향', m[0], MAIN], ['반대 방향', m[1], '#CBD5E1']]) + (ht ? ratio('맞은 뒤 (' + ht + '번)', [['같은 방향', af.hit[0], MAIN], ['반대 방향', af.hit[1], '#CBD5E1']]) : '')).replace(/(\d)건<\/b>/g, '$1번</b>')
      + say('틀린 뒤에 다시 쓴 ' + mt + '번 중 ' + B(m[0] + '번') + '은 같은 방향이었어요.' + (ht ? ' 맞은 뒤에는 ' + ht + '번 중 ' + af.hit[0] + '번이 같은 방향이었어요.' : '')));
  }

  /* 5. 달마다 */
  var mo = {}, mk; xs.forEach(function (f) { var d = new Date(f.at + 324e5).toISOString().slice(0, 7); (mo[d] = mo[d] || [0, 0])[up(f) ? 0 : 1]++; }); mk = Object.keys(mo).sort();
  if (mk.length > 1) {
    var mx = Math.max.apply(null, mk.map(function (k) { return mo[k][0] + mo[k][1]; })), H = 104, sh = function (k) { return pc(mo[k][0], mo[k][0] + mo[k][1]); };
    out += card('달라지고 있을까?', '상승 ' + sh(mk[0]) + '% → ' + sh(mk[mk.length - 1]) + '%', title('달마다 쓴 전망 (단위 : 건)') + box('<div class="fh-m">' + mk.map(function (k) {
      return '<div><b>' + (mo[k][0] + mo[k][1]) + '</b><i style="height:' + Math.round(mo[k][1] / mx * H) + 'px;background:' + DN + ';border-radius:3px 3px 0 0;"></i><i style="height:' + Math.round(mo[k][0] / mx * H) + 'px;background:' + UP + ';' + (mo[k][1] ? '' : 'border-radius:3px 3px 0 0;') + '"></i><span>' + +k.slice(5) + '월</span></div>';
    }).join('') + '</div><div class="fh-lg"><span><i style="background:' + UP + ';"></i>상승 전망</span><span><i style="background:' + DN + ';"></i>하락 전망</span></div>'));
  }

  /* 6. 결과 */
  var dh = cnt(done, hit), db = base(done);
  out += card('실제로 맞았을까?', done.length + '건 중 ' + dh + '건', title('방향마다') + box(pair('상승 전망', done.filter(up)) + pair('하락 전망', done.filter(function (f) { return !up(f); })))
    + '<div style="height:10px;"></div>' + title('자신감마다') + box([1, 2, 3].map(function (c) { return pair(K.confName[c], done.filter(function (f) { return f.conf === c; })); }).join(''))
    + say('과거 기록대로였다면 ' + db + '건인데 ' + B(dh + '건') + '을 맞혔어요.'));
  return '<div class="fh">' + out + '</div>';
};
