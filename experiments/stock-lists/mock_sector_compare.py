"""종목 페이지 `업종` 탭 하위 탭 목업 — `히트맵 보기` · `업종별 그래프 비교` (미국).

    python experiments/stock-lists/mock_sector_compare.py            # 야후 2년 일봉 1번 받기 → 고르기 → 목업
    python experiments/stock-lists/mock_sector_compare.py --cache    # 받은 일봉(output/sector_closes.csv) 다시 쓰기

결과:
  output/sector_compare.json        화면이 읽을 파일 꼴(업종 ETF 11개 × 최근 1년 종가 + 뽑힌 셋)
  output/mock_sector_compare.html   실제 종목 페이지(stock_lists.js · 로컬 목록 파일) + 업종 탭 하위 탭 덧입힘

고르기(내부 기준 — 화면에는 안 나온다):
  기간 n = 1 · 3 · 6개월 · 1년(21 · 63 · 126 · 252일)마다, 최근 1년 날마다 `지난 n일 A 수익률 − B 수익률`(로그)의
  제곱 평균의 제곱근 ÷ √n = 그 기간의 벌어짐. 55쌍을 기간마다 줄 세운 네 순위의 평균 1등 = A · B.
  A · B 양 끝에서 각자 그다음으로 벌어진 업종을 찾아, 더 벌어진 쪽 끝 = A, 그 업종 = C.
  같이 움직인 쌍만 낮게 나오고, 번갈아 앞선 쌍 · 한쪽이 계속 앞선 쌍은 둘 다 높게 나온다.
그래프 = 늘 1년, 1년 전 종가 = 0% 누적 등락률. 주 단위 = 화면이 일 단위에서 주마다 마지막 종가만 골라 그린다.
"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "output")
CACHE = os.path.join(OUT, "sector_closes.csv")

ETF = {"XLK": "기술", "XLF": "금융", "XLE": "에너지", "XLV": "헬스케어", "XLP": "필수 소비재", "XLY": "경기 소비재",
       "XLU": "유틸리티", "XLI": "산업재", "XLB": "소재", "XLRE": "부동산", "XLC": "커뮤니케이션"}   # 히트맵 sec_etf 와 같은 이름
WIN = (21, 63, 126, 252)
YEAR = 252


def closes(use_cache):
    if use_cache and os.path.isfile(CACHE):
        return pd.read_csv(CACHE, index_col=0, parse_dates=True)
    import yfinance as yf
    df = yf.download(list(ETF), period="2y", interval="1d", auto_adjust=True, progress=False)["Close"].dropna()
    df.to_csv(CACHE)
    return df


def pick(df):
    lg = np.log(df)
    days = lg.index[-YEAR:]
    score = {}
    for n in WIN:
        r = (lg - lg.shift(n)).loc[days]
        for a, b in itertools.combinations(ETF, 2):
            d = (r[a] - r[b]).dropna()
            score.setdefault((a, b), {})[n] = float(np.sqrt((d ** 2).mean())) / np.sqrt(n)
    tab = pd.DataFrame(score).T
    avg = tab.rank(ascending=False).mean(axis=1).sort_values()
    a, b = avg.index[0]

    def nxt(x, skip):
        return min((avg[k], [y for y in k if y != x][0]) for k in avg.index if x in k and skip not in k)

    ca, cb = nxt(a, b), nxt(b, a)
    A, B, C = (a, b, ca[1]) if ca[0] <= cb[0] else (b, a, cb[1])
    return [A, B, C], avg


def data_file(df, abc):
    y = df.iloc[-YEAR - 1:]   # 첫날 = 1년 전 종가(0%) + 252 거래일
    return {"d": y.index[-1].strftime("%Y-%m-%d"),
            "dates": [t.strftime("%Y-%m-%d") for t in y.index],
            "names": ETF,
            "close": {s: [round(float(v), 2) for v in y[s]] for s in ETF},
            "pick": abc}


JS = r"""
(function () {
  'use strict';
  var D = __DATA__;
  var COL = ['#6a4ce2', '#00a888', '#d28e05'];   // 상승 빨강 · 하락 파랑과 겹치지 않는 세 색 (dataviz 검사 통과)
  var UNIT = 'D';
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function sgn(v) { return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + '%'; }
  function series() {   // [{t, name, pts:[{i, v}]}] — 주 단위 = 주마다 마지막 거래일
    var idx = D.dates.map(function (_, i) { return i; });
    if (UNIT === 'W') idx = idx.filter(function (i) {
      if (i === 0 || i === D.dates.length - 1) return true;
      var a = new Date(D.dates[i] + 'T00:00:00Z'), b = new Date(D.dates[i + 1] + 'T00:00:00Z');
      return b.getUTCDay() <= a.getUTCDay() || (b - a) > 3 * 864e5;
    });
    return D.pick.map(function (t) {
      var c = D.close[t], base = c[0];
      return { t: t, name: D.names[t], pts: idx.map(function (i) { return { i: i, v: (c[i] / base - 1) * 100 }; }) };
    });
  }
  var W = 360, H = 260, L = 38, R = 80, T = 12, B = 26;
  function chart() {
    var S = series(), all = [];
    S.forEach(function (s) { s.pts.forEach(function (p) { all.push(p.v); }); });
    var lo = Math.min.apply(null, all.concat([0])), hi = Math.max.apply(null, all.concat([0]));
    var step = (hi - lo) > 60 ? 20 : (hi - lo) > 24 ? 10 : 5;
    lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step;
    var N = D.dates.length - 1;
    function X(i) { return L + (W - L - R) * i / N; }
    function Y(v) { return T + (H - T - B) * (hi - v) / (hi - lo); }
    var g = '';
    for (var v = lo; v <= hi + 1e-9; v += step) {
      g += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="' + (v === 0 ? '#9CA3AF' : '#EEF0F3') + '" stroke-width="1"/>' +
        '<text x="' + (L - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end" font-size="11" fill="#6B7280">' + (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) + '%</text>';
    }
    var lastM = -1;   // 달 눈금 = 석 달마다 그 달 첫 거래일
    D.dates.forEach(function (d, i) {
      var mo = +d.slice(5, 7);
      if (mo !== lastM) {
        if (lastM !== -1 && (mo - 1) % 3 === 0) {
          var lab = mo === 1 ? d.slice(2, 4) + '년 1월' : mo + '월';
          g += '<line x1="' + X(i) + '" x2="' + X(i) + '" y1="' + (H - B) + '" y2="' + (H - B + 4) + '" stroke="#9CA3AF"/>' +
            '<text x="' + X(i) + '" y="' + (H - 8) + '" text-anchor="middle" font-size="11" fill="#6B7280">' + lab + '</text>';
        }
        lastM = mo;
      }
    });
    var lines = S.map(function (s, k) {
      return '<path d="' + s.pts.map(function (p, j) { return (j ? 'L' : 'M') + X(p.i).toFixed(1) + ' ' + Y(p.v).toFixed(1); }).join('') +
        '" fill="none" stroke="' + COL[k] + '" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>';
    }).join('');
    var ends = S.map(function (s, k) { return { k: k, y: Y(s.pts[s.pts.length - 1].v) }; }).sort(function (a, b) { return a.y - b.y; });
    for (var i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 36) ends[i].y = ends[i - 1].y + 36;   // 끝 이름표 겹침 피하기
    var over = ends[ends.length - 1].y - (H - B - 6); if (over > 0) ends.forEach(function (e) { e.y -= over; });
    var labs = ends.map(function (e) {
      var s = S[e.k], last = s.pts[s.pts.length - 1].v;
      return '<circle cx="' + X(N) + '" cy="' + Y(last) + '" r="3.5" fill="' + COL[e.k] + '" stroke="#fff" stroke-width="2"/>' +
        '<text x="' + (W - R + 8) + '" y="' + (e.y - 2) + '" font-size="12" font-weight="700" fill="#111">' + esc(s.name) + '</text>' +
        '<text x="' + (W - R + 8) + '" y="' + (e.y + 13) + '" font-size="12" fill="#333">' + sgn(last) + '</text>';
    }).join('');
    return '<svg data-sc-svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" style="display:block;overflow:visible;touch-action:pan-y;" role="img" aria-label="' +
      esc(S.map(function (s) { return s.name + ' ' + sgn(s.pts[s.pts.length - 1].v); }).join(', ')) + '">' + g + lines +
      '<line data-sc-x x1="0" x2="0" y1="' + T + '" y2="' + (H - B) + '" stroke="#111" stroke-width="1" visibility="hidden"/>' +
      S.map(function (_, k) { return '<circle data-sc-dot="' + k + '" r="4" fill="' + COL[k] + '" stroke="#fff" stroke-width="2" visibility="hidden"/>'; }).join('') +
      labs + '<rect data-sc-hit x="' + L + '" y="0" width="' + (W - L - R) + '" height="' + H + '" fill="transparent"/></svg>';
  }
  function legend() {   // 선 이름 = 글자는 검정, 색은 옆 짧은 선
    return '<div style="display:flex;flex-wrap:wrap;gap:4px 16px;margin:0 0 8px;padding-left:6px;">' + D.pick.map(function (t, k) {
      return '<span style="display:inline-flex;align-items:center;gap:6px;font-size:14px;line-height:20px;color:#111;font-weight:700;">' +
        '<span aria-hidden="true" style="width:14px;height:3px;border-radius:2px;background:' + COL[k] + ';"></span>' + esc(D.names[t]) + '</span>';
    }).join('') + '</div>';
  }
  function graphPanel() {
    return '<div class="wg-sw" style="justify-content:flex-end;"><div class="mkt-tabs seg-row" role="tablist" aria-label="그래프 단위">' +
      [['D', '일 단위'], ['W', '주 단위']].map(function (x) { return '<button class="seg" type="button" data-sc-unit="' + x[0] + '" aria-selected="' + (UNIT === x[0]) + '">' + x[1] + '</button>'; }).join('') +
      '</div></div>' + legend() +
      '<div data-sc-box style="position:relative;margin:0 0 4px;">' + chart() +
      '<div data-sc-tip hidden style="position:absolute;top:0;pointer-events:none;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:6px 9px;box-shadow:0 2px 8px rgba(0,0,0,.08);font-size:13px;line-height:19px;color:#111;white-space:nowrap;"></div></div>' +
      '<p style="font-size:13px;line-height:19px;color:#6B7280;margin:4px 0 12px;padding-left:6px;">1년 전 종가 = 0% · 업종 ETF 종가 · ' + (+D.d.slice(5, 7)) + '월 ' + (+D.d.slice(8, 10)) + '일까지</p>';
  }
  function hover(box) {
    var svg = box.querySelector('[data-sc-svg]'), tip = box.querySelector('[data-sc-tip]'), S = series();
    var N = D.dates.length - 1;
    function at(ev) {
      var r = svg.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width * W;
      var i = Math.round((x - L) / (W - L - R) * N);
      var p = S[0].pts.reduce(function (b, q, j) { return Math.abs(q.i - i) < Math.abs(S[0].pts[b].i - i) ? j : b; }, 0);
      var di = S[0].pts[p].i, xs = svg.querySelector('[data-sc-x]'), px = L + (W - L - R) * di / N;
      xs.setAttribute('x1', px); xs.setAttribute('x2', px); xs.setAttribute('visibility', 'visible');
      var dots = svg.querySelectorAll('[data-sc-dot]'), paths = svg.querySelectorAll('path');
      var ys = S.map(function (s) { return s.pts[p].v; });
      S.forEach(function (s, k) {   // 점 자리 = 그린 선의 p 번째 꼭짓점
        var seg = paths[k].getAttribute('d').split(/[ML]/).filter(Boolean)[p].split(' ');
        dots[k].setAttribute('cx', seg[0]); dots[k].setAttribute('cy', seg[1]); dots[k].setAttribute('visibility', 'visible');
      });
      var d = D.dates[di];
      tip.innerHTML = '<b>' + d.slice(0, 4) + '년 ' + (+d.slice(5, 7)) + '월 ' + (+d.slice(8, 10)) + '일' + (UNIT === 'W' ? ' 주' : '') + '</b>' +
        S.map(function (s, k) { return '<div style="display:flex;align-items:center;gap:6px;"><span style="width:10px;height:3px;border-radius:2px;background:' + COL[k] + ';"></span>' + esc(s.name) + ' <b style="margin-left:auto;padding-left:10px;">' + sgn(ys[k]) + '</b></div>'; }).join('');
      tip.hidden = false;
      var bx = box.getBoundingClientRect(), left = px / W * bx.width;
      tip.style.left = (left > bx.width / 2 ? left - tip.offsetWidth - 10 : left + 10) + 'px';
    }
    function off() { tip.hidden = true; [].forEach.call(svg.querySelectorAll('[data-sc-x],[data-sc-dot]'), function (e) { e.setAttribute('visibility', 'hidden'); }); }
    var hit = svg.querySelector('[data-sc-hit]');
    hit.addEventListener('pointermove', at); hit.addEventListener('pointerdown', at); hit.addEventListener('pointerleave', off);
  }
  function wrap(sec) {
    if (sec.getAttribute('data-sc') || !sec.querySelector('.hm')) return;
    sec.setAttribute('data-sc', '1');
    var heat = document.createElement('div'); heat.setAttribute('data-sc-panel', '0');
    while (sec.firstChild) heat.appendChild(sec.firstChild);
    var gp = document.createElement('div'); gp.setAttribute('data-sc-panel', '1'); gp.hidden = true; gp.innerHTML = graphPanel();
    var bar = document.createElement('div'); bar.className = 'seg-row sl-joined'; bar.setAttribute('role', 'tablist');
    bar.innerHTML = ['히트맵 보기', '업종별 그래프 비교'].map(function (n, i) { return '<button class="seg" type="button" role="tab" data-sc-pill="' + i + '" aria-selected="' + (i === 0) + '">' + n + '</button>'; }).join('');
    sec.appendChild(bar); sec.appendChild(heat); sec.appendChild(gp);
    bar.addEventListener('click', function (e) {
      var b = e.target.closest('[data-sc-pill]'); if (!b) return;
      [].forEach.call(bar.children, function (x) { x.setAttribute('aria-selected', String(x === b)); });
      heat.hidden = b.getAttribute('data-sc-pill') !== '0'; gp.hidden = !heat.hidden;
    });
    gp.addEventListener('click', function (e) {
      var b = e.target.closest('[data-sc-unit]'); if (!b || b.getAttribute('data-sc-unit') === UNIT) return;
      UNIT = b.getAttribute('data-sc-unit'); gp.innerHTML = graphPanel(); hover(gp.querySelector('[data-sc-box]'));
    });
    hover(gp.querySelector('[data-sc-box]'));
    if (/[?&]sc=1/.test(location.search)) bar.children[1].click();   // 목업 주소 ?sc=1 = 그래프 하위 탭으로 열기
  }
  var sec = document.getElementById('sl-sector');
  if (!sec) return;
  wrap(sec);
  new MutationObserver(function () { wrap(sec); }).observe(sec, { childList: true });
})();
"""


def mock(data):
    import design_kit as dk
    import publish_stock_lists_page as P
    b = P.body(local="lists/").replace("location.pathname+location.search+", "location.pathname+'?m=us'+")
    b = b.replace("#tab-'+(k?0:1)", "#tab-'+3")   # 목업은 업종 탭으로 열기
    b += "\n<script>\n" + JS.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":"))) + "\n</script>\n"
    return dk.write_mock(b, os.path.join(OUT, "mock_sector_compare.html"), P.TITLE)


def main():
    os.makedirs(OUT, exist_ok=True)
    df = closes("--cache" in sys.argv)
    abc, avg = pick(df)
    data = data_file(df, abc)
    p = os.path.join(OUT, "sector_compare.json")
    json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    y = df.iloc[-YEAR - 1:]
    print("기준일", data["d"], "· 파일", os.path.getsize(p), "바이트")
    print("A · B · C =", " · ".join(f"{ETF[s]} {(y[s].iloc[-1] / y[s].iloc[0] - 1) * 100:+.1f}%" for s in abc))
    print("위 3쌍:", ", ".join(f"{ETF[a]}-{ETF[b]}" for a, b in avg.index[:3]), "| 아래 3쌍:", ", ".join(f"{ETF[a]}-{ETF[b]}" for a, b in avg.index[-3:]))
    print("목업", mock(data))


if __name__ == "__main__":
    main()
