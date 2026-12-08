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
그래프 = 일 단위 최근 60거래일 · 주 단위 최근 60주(주마다 마지막 거래일), 첫 점 = 0% 누적 등락률,
  공용 dk.trend_card(가이드라인 9절 선 그래프) 넘겨 보기 · 점 사이 12px · 점마다 세로 기준선(point_ticks).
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
    """받은 2년 일봉 전부 — 일 단위 60거래일 · 주 단위 60주를 그린다(고르기는 최근 1년 기준 그대로)."""
    return {"d": df.index[-1].strftime("%Y-%m-%d"),
            "dates": [t.strftime("%Y-%m-%d") for t in df.index],
            "names": ETF,
            "close": {s: [round(float(v), 2) for v in df[s]] for s in ETF},
            "pick": abc}

def weekly(dates):
    """주마다 마지막 거래일의 자리(첫날 · 마지막 날은 늘 넣음) — 주 단위 선."""
    import datetime as dt
    ds = [dt.date.fromisoformat(d) for d in dates]
    return [i for i in range(len(ds)) if i in (0, len(ds) - 1) or ds[i].isocalendar()[:2] != ds[i + 1].isocalendar()[:2]]


SHOW, STEP_PX = 60, 12   # 일 단위 = 최근 60거래일 · 주 단위 = 최근 60주, 점 사이 12px · 점마다 세로 기준선 · 넘겨 보기


def pick_shown(chg):
    """화면에 그리는 값 그대로 고른다 — chg = {ETF: 보이는 60점의 전일(전주) 대비 등락}.
    쌍마다 벌어짐 = 점마다 (A − B) 의 제곱 평균의 제곱근. 1등 쌍 = A · B, 양 끝에서 각자 그다음으로 벌어진 업종 중
    더 벌어진 쪽 끝 = A, 그 업종 = C. 같이 움직인 쌍만 작게 나온다."""
    def gap(a, b):
        return float(np.sqrt(np.mean([(x - y) ** 2 for x, y in zip(chg[a], chg[b])])))
    sc = {k: gap(*k) for k in itertools.combinations(chg, 2)}
    a, b = max(sc, key=sc.get)

    def nxt(x, skip):
        return max((v, [y for y in k if y != x][0]) for k, v in sc.items() if x in k and skip not in k)

    ca, cb = nxt(a, b), nxt(b, a)
    return [a, b, ca[1]] if ca[0] >= cb[0] else [b, a, cb[1]]


def card(data, unit):
    """선 그래프 = 공용 dk.trend_card(가이드라인 9절 `촘촘한 선` — 끝 값만 · 세로축 오른쪽 · 범례 위 오른쪽 · 가로축 `25.11`).
    색 = dk.CHART_SERIES(주황 · 청록 · 연보라, 여러 계열 — 회색 · 빨강 · 파랑과 헷갈리지 않게). 셋 다 실선 2.
    점마다 = 히트맵 숫자와 같은 뜻 — 일 단위 = 전일 종가 대비 등락, 주 단위 = 전주 마지막 종가 대비 등락(소수 둘째 자리)."""
    import design_kit as dk
    full = list(range(len(data["dates"]))) if unit == "D" else weekly(data["dates"])
    idx, prev = full[-SHOW:], full[-SHOW - 1:-1]
    days = [data["dates"][i] for i in idx]
    chg = {t: [(c[i] / c[j] - 1) * 100 for i, j in zip(idx, prev)] for t, c in data["close"].items()}
    series = [(data["names"][t], chg[t], dk.CHART_SERIES[k], "solid") for k, t in enumerate(pick_shown(chg))]
    pct = lambda v: f"{v:+.2f}%".replace("-", "−")  # noqa: E731
    labels = date_labels(days)   # 점마다 날짜 60개 전부
    step = max(STEP_PX, max(dk.text_px(lb, 14) for lb in labels[1:]) + 10)   # 날짜 글자(14px) + 사이 10 — 글자가 겹치지 않는 간격(첫 점 `25.9.9` 는 왼쪽 끝에 붙어 셈에서 뺌)
    end_w = 10 + max(dk.text_px(pct(s[1][-1]), 13) for s in series) + 13   # 끝 값 칸(trend_card 의 padding-right)
    title = "전일 대비 등락 (%)" if unit == "D" else "전주 대비 등락 (%)"
    return dk.trend_card(title, labels, series, pct, scroll_px=int(step * (len(idx) - 1) + end_w), point_ticks=True)


def _changes(data, unit):
    """보이는 60점 — (날짜들, {ETF: 전일(전주) 대비 등락})."""
    full = list(range(len(data["dates"]))) if unit == "D" else weekly(data["dates"])
    idx, prev = full[-SHOW:], full[-SHOW - 1:-1]
    return [data["dates"][i] for i in idx], {t: [(c[i] / c[j] - 1) * 100 for i, j in zip(idx, prev)] for t, c in data["close"].items()}


def _md(d):
    return f"{int(d[5:7])}.{int(d[8:10])}"


def spread_card(data, unit):
    """시안 A — 점마다 `가장 상승한 업종 등락 − 가장 하락한 업종 등락`(%p) 세로 막대 + 아래 날짜별 두 업종 줄(최신부터, 5줄 뒤 접기).
    공용 세로 막대(daily-report cards.chart_card, 가이드라인 9절) · 부호 없는 크기 = 주황."""
    import design_kit as dk
    sys.path.insert(0, os.path.join(EXP, "daily-report"))
    import cards as C
    days, chg = _changes(data, unit)
    rows, groups = [], []
    for k, d in enumerate(days):
        top = max(chg, key=lambda t: chg[t][k])
        bot = min(chg, key=lambda t: chg[t][k])
        gap = chg[top][k] - chg[bot][k]
        groups.append((_md(d), [gap]))
        rows.append((_md(d), f'{gap:.2f}%p', f'{data["names"][top]} {dk.arrow(chg[top][k])} · {data["names"][bot]} {dk.arrow(chg[bot][k])}', None, False, True))
    title = "가장 상승한 업종과 가장 하락한 업종의 차이 (%p)"
    chart = C.chart_card(title, groups, [C.amber], [lambda v: "#111"], [], fmt=lambda v: f"{v:.2f}")
    return chart + dk.ccard(rows[::-1], fold_at=5, noun="날짜" if unit == "D" else "주")


def pair_card(data, unit):
    """시안 B — 가장 벌어진 두 업종(pick_shown 1등 쌍)의 점마다 `A 등락 − B 등락`(%p) 세로 막대. 위 = A 가 더 상승(주황) · 아래 = B 가 더 상승(청록)."""
    import design_kit as dk
    sys.path.insert(0, os.path.join(EXP, "daily-report"))
    import cards as C
    days, chg = _changes(data, unit)
    a, b = pick_shown(chg)[:2]
    na, nb = data["names"][a], data["names"][b]
    groups = [(_md(d), [chg[a][k] - chg[b][k]]) for k, d in enumerate(days)]
    col = lambda v: dk.CHART_SERIES[0] if v >= 0 else dk.CHART_SERIES[1]  # noqa: E731
    legend = [(f"{na} 더 상승", dk.CHART_SERIES[0]), (f"{nb} 더 상승", dk.CHART_SERIES[1])]
    return C.chart_card(f"{na}와 {nb}의 등락 차이 (%p)" if not dk._jong(na[-1]) else f"{na}과 {nb}의 등락 차이 (%p)", groups, [col], [lambda v: "#111"], legend,
                        fmt=lambda v: f"{abs(v):.2f}", keep_legend=True)


def tag(t):
    """시안 이름표 — 목업에서만."""
    return f'<p style="font-size:13px;line-height:19px;font-weight:700;color:#7C3AED;margin:18px 0 6px;padding-left:6px;">{t}</p>'


def date_labels(days):
    """점마다 `12.4` — 첫 점만 `25.10.17` 처럼 해를 붙인다."""
    return [f"{d[2:4]}.{int(d[5:7])}.{int(d[8:10])}" if i == 0 else f"{int(d[5:7])}.{int(d[8:10])}" for i, d in enumerate(days)]

# 하위 탭 · 단위 스위치만 화면에서 — 그래프 HTML 은 위 card() 가 미리 그린 두 장(일 · 주)을 바꿔 보인다.
JS = r"""
(function () {
  'use strict';
  var G = __GRAPHS__;
  function wrap(sec) {
    if (sec.getAttribute('data-sc') || !sec.querySelector('.hm')) return;
    sec.setAttribute('data-sc', '1');
    var heat = document.createElement('div');
    while (sec.firstChild) heat.appendChild(sec.firstChild);
    var gp = document.createElement('div'); gp.hidden = true;
    gp.innerHTML = '<div class="wg-sw" style="justify-content:flex-end;"><div class="mkt-tabs seg-row" role="tablist" aria-label="그래프 단위">' +
      '<button class="seg" type="button" data-sc-unit="D" aria-selected="true">일 단위</button><button class="seg" type="button" data-sc-unit="W" aria-selected="false">주 단위</button></div></div>' +
      '<div data-sc-g="D">' + G.D + '</div><div data-sc-g="W" hidden>' + G.W + '</div>' +
      '<p style="font-size:13px;line-height:19px;color:#6B7280;margin:4px 0 12px;padding-left:6px;">업종 ETF 종가 기준</p>';
    var bar = document.createElement('div'); bar.className = 'seg-row sl-joined'; bar.setAttribute('role', 'tablist');
    bar.innerHTML = ['히트맵 보기', '업종별 그래프 비교'].map(function (n, i) { return '<button class="seg" type="button" role="tab" data-sc-pill="' + i + '" aria-selected="' + (i === 0) + '">' + n + '</button>'; }).join('');
    sec.appendChild(bar); sec.appendChild(heat); sec.appendChild(gp);
    bar.addEventListener('click', function (e) {
      var b = e.target.closest('[data-sc-pill]'); if (!b) return;
      [].forEach.call(bar.children, function (x) { x.setAttribute('aria-selected', String(x === b)); });
      heat.hidden = b.getAttribute('data-sc-pill') !== '0'; gp.hidden = !heat.hidden;
    });
    gp.addEventListener('click', function (e) {
      var b = e.target.closest('[data-sc-unit]'); if (!b) return;
      var u = b.getAttribute('data-sc-unit');
      [].forEach.call(gp.querySelectorAll('[data-sc-unit]'), function (x) { x.setAttribute('aria-selected', String(x === b)); });
      [].forEach.call(gp.querySelectorAll('[data-sc-g]'), function (x) { x.hidden = x.getAttribute('data-sc-g') !== u; });
    });
    var q = (location.search.match(/[?&]sc=(\d)/) || [])[1];   // 목업 주소 ?sc=1 = 그래프 하위 탭(일 단위) · ?sc=2 = 주 단위로 열기
    if (q) { bar.children[1].click(); if (q === '2') gp.querySelector('[data-sc-unit="W"]').click(); }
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
    graphs = {u: tag("A안 (추천)") + spread_card(data, u) + tag("B안") + pair_card(data, u) + tag("지금") + card(data, u) for u in "DW"}
    b = P.body(local="lists/").replace("location.pathname+location.search+", "location.pathname+'?m=us'+")
    b = b.replace("#tab-'+(k?0:1)", "#tab-'+3")   # 목업은 업종 탭으로 열기
    b += "\n<script>\n" + JS.replace("__GRAPHS__", json.dumps(graphs, ensure_ascii=False).replace("</", "<\\/")) + "\n</script>\n"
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
