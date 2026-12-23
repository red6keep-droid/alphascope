"""책 속 주장 검증 — 주식 공부 3과정 여섯 권. 기준은 결과 보기 전에 비공개 doc/검증/책-주장-검증-계획.md 에 고정했다.

    python experiments/issue_store/book_claims_check.py pattern              # 15종목
    python experiments/issue_store/book_claims_check.py pattern --members    # S&P 500 에 들어 있던 종목 전체(그날 소속인 날만)
    FC_SMOKE=1 python experiments/issue_store/book_claims_check.py pattern --out 임시폴더   # 점검: 수익률 순서를 섞은 자료(결과 아님)

    NF_STORE=한국 일봉 폴더 python experiments/issue_store/book_claims_check.py pullback --all   # 저장소 폴더의 모든 종목(4번 책은 한국 종목)

책: pattern 차트 패턴(쌍바닥 · 머리어깨) · volume 거래량이 몰린 날 · stop 손절 −7 · −10% · pullback 바닥의 기준봉 뒤 눌림(한국) · newhigh 52주 신고가
    · longavg 200일 평균을 넘어선 날 · 그 위에서 눌린 날 · addmore 산 뒤 −10% 에 더 산 날 · +10% 에 더 산 날
    · bottom 시장 바닥 신호(S&P 500 · VIX) · rebound 폭락 → 양봉 → 20 · 60일 평균 방향 전환(코스피 지수) — 둘 다 --members · FC_SMOKE 와 상관없음

잣대는 1과정과 같다(indicator_check.day_table · placebo_verdicts): 신호 = 조건에 처음 들어간 날(20거래일 뒤부터 새로), 산 값 = 신호 날 종가(주) · 다음 날 시가(참고),
그 뒤 N거래일 로그 수익률 · 더 내려간 폭, 비교 = 같은 종목 × 시기 아무 날, 원형 이동 2,000번, 2010년대 · 2020년 이후 둘 다 같은 쪽일 때만.
결과: results/book_<책>[_members · _all].md · .csv · _pooled.csv (stop 은 _sizes.csv, pullback 은 _trades.csv, bottom 은 _events.csv 도)
"""
import argparse
import os

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from bollinger_by_stock import STOCKS
from failure_cost import BARS, N_DRAW, bar_frame, final, md, membership, screen, verdict_of
from indicator_check import JUDGE_P, day_table, first_entries, placebo_verdicts
from normal_range import PERIODS, START, load_close, period_of
from sampling import spaced_random

ALL_P = [p for p, _, _ in PERIODS]
PIV = 5                                   # 꺾인 자리: 앞뒤 5거래일 가운데 가장 낮은(높은) 종가
DB_GAP, DB_NEAR, DB_RISE, DB_LOOK, BREAK = (15, 65), 0.04, 0.10, 120, 40
HS_GAP, HS_HEAD, HS_NEAR, HS_LOOK = (10, 65), 0.03, 0.05, 250
VOL_K, VOL_WIN, VOL_MIN = 3.0, 50, 40
STOPS = {"stop7": 0.07, "stop10": 0.10}
BUY_GAP, TRACK, COST = 20, 250, 0.001
YEAR = 252
VIX_IN, VIX_OUT, B_GAP, B_HS = 35, 25, 60, (60, 120)
KR_WIDE = pd.Timestamp("2015-06-15")      # 한국 가격 제한폭이 ±30% 가 된 날 — 그 전에는 종가 +18% 가 있을 수 없다
KR_LIMIT = 0.305
BASE_UP, BASE_VOL, BASE_VWIN, BASE_VMIN, BASE_WICK = 0.18, 3.0, 20, 15, 0.25
LONG3 = (60, 120, 220)
PB_WAIT, PB_NEAR = (2, 40), 0.03
RR, RR_TRACK = 2.0, 120
LA, LA_SLOPE, LA_NEAR, LA_FAR, LA_LOOK = 200, 20, 0.03, 0.10, 60
ADD = 0.10
SEED = 20261223


# ---------- 신호 ----------

def pivots(c):
    """종가 배열 → (저점, 고점) 참/거짓. 그날 종가가 앞뒤 PIV 거래일 가운데 가장 낮은(높은) 첫날. 뒤 PIV 일이 지나야 알 수 있다."""
    n = len(c)
    lo, hi = np.zeros(n, bool), np.zeros(n, bool)
    if n > 2 * PIV:
        w = sliding_window_view(c, 2 * PIV + 1)
        lo[PIV:n - PIV] = w.argmin(axis=1) == PIV
        hi[PIV:n - PIV] = w.argmax(axis=1) == PIV
    return lo, hi


def _break(c, start, level, up, cancel):
    """start 뒤 BREAK 거래일 안에 종가가 level 을 처음 넘은(up) · 처음 밑돈 날. 그 전에 cancel 을 반대쪽으로 넘으면 없던 일(-1).
    넘은 날이 꺾인 자리를 알 수 있기 전(start + PIV 앞)이어도 -1."""
    for d in range(start + 1, min(start + BREAK, len(c) - 1) + 1):
        if (c[d] < cancel) if up else (c[d] > cancel):
            return -1
        if (c[d] > level) if up else (c[d] < level):
            return d if d >= start + PIV else -1
    return -1


def double_bottom(c):
    """쌍바닥 확정 날. 첫 저점 = 지난 120거래일 최저 종가, 둘째 저점은 15 ~ 65거래일 뒤 · 종가 차이 4% 안, 사이 고점이 낮은 저점보다 10% 넘게 위,
    둘째 저점 뒤 40거래일 안에 종가가 사이 고점을 처음 넘은 날."""
    sig = np.zeros(len(c), bool)
    L = np.flatnonzero(pivots(c)[0])
    floor = pd.Series(c).rolling(DB_LOOK).min().values
    for j in L:
        for i in L[(L >= j - DB_GAP[1]) & (L <= j - DB_GAP[0])][::-1]:
            peak = c[i:j + 1].max()
            if c[i] <= floor[i] and abs(c[j] / c[i] - 1) <= DB_NEAR and peak > min(c[i], c[j]) * (1 + DB_RISE):
                d = _break(c, j, peak, True, c[j])
                if d >= 0:
                    sig[d] = True
                break
    return sig


def head_shoulders(c):
    """머리어깨(천장) 확정 날. 고점 셋(이웃 사이 10 ~ 65거래일), 머리 = 지난 250거래일 최고 종가 · 두 어깨보다 3% 넘게 높음, 두 어깨 차이 5% 안,
    목선 = 고점 사이 두 저점 중 낮은 종가, 오른쪽 어깨 뒤 40거래일 안에 종가가 목선 아래로 처음 내려간 날."""
    sig = np.zeros(len(c), bool)
    H = np.flatnonzero(pivots(c)[1])
    top = pd.Series(c).rolling(HS_LOOK).max().values
    for e in H:
        found = False
        for b in H[(H >= e - HS_GAP[1]) & (H <= e - HS_GAP[0])][::-1]:
            if not (c[b] >= top[b] and c[b] > c[e] * (1 + HS_HEAD)):
                continue
            for a in H[(H >= b - HS_GAP[1]) & (H <= b - HS_GAP[0])][::-1]:
                if c[b] > c[a] * (1 + HS_HEAD) and abs(c[e] / c[a] - 1) <= HS_NEAR:
                    d = _break(c, e, min(c[a:b + 1].min(), c[b:e + 1].min()), False, c[b])
                    if d >= 0:
                        sig[d] = True
                    found = True
                    break
            if found:
                break
    return sig


def volume_surge(b):
    """거래량이 직전 50거래일 평균의 3배 이상이고 종가가 전날보다 높은 날. 직전 50일 중 거래량이 있는 날이 40일 미만이면 세지 않는다."""
    v = pd.Series(b.volume.values.astype(float)).where(lambda x: x > 0)
    prev = v.shift(1).rolling(VOL_WIN, min_periods=VOL_MIN).mean().values
    c = b.close.values.astype(float)
    return (v.values >= VOL_K * prev) & (c > np.concatenate([[np.nan], c[:-1]]))


def base_candles(b):
    """기준봉 날 = 종가가 전날보다 18% 이상(제한폭 30% 안) · 거래량이 직전 20거래일 평균의 3배 이상 · 전날 종가는 220일 평균 아래였고 그날 종가는 위 ·
    전날 60일 < 120일 < 220일 평균(오래 내린 자리) · 윗꼬리가 봉 길이(고가 − 저가)의 4분의 1 이하."""
    c, o = b.close.astype(float).reset_index(drop=True), b.open.values.astype(float)
    h, lo = b.high.values.astype(float), b.low.values.astype(float)
    v = pd.Series(b.volume.values.astype(float)).where(lambda x: x > 0)
    up = (c / c.shift(1) - 1).values
    m = {k: c.rolling(k).mean() for k in LONG3}
    m1 = {k: x.shift(1).values for k, x in m.items()}
    with np.errstate(invalid="ignore"):
        return ((up >= BASE_UP) & (up <= KR_LIMIT)
                & (v.values >= BASE_VOL * v.shift(1).rolling(BASE_VWIN, min_periods=BASE_VMIN).mean().values)
                & (c.values > m[LONG3[2]].values) & (c.shift(1).values <= m1[LONG3[2]])
                & (m1[LONG3[0]] < m1[LONG3[1]]) & (m1[LONG3[1]] < m1[LONG3[2]])
                & (h - np.maximum(o, c.values) <= BASE_WICK * (h - lo)))


def pullback(b):
    """눌림에서 사는 날 → (참/거짓, {사는 날: 손절선}). 기준봉 뒤 2 ~ 40거래일 안에 종가가 20일 평균의 +3% 안(평균 위)으로 처음 들어온 날.
    그 전에 종가가 기준봉 저가 아래로 내려가거나, 처음 들어온 날 종가가 20일 평균 아래면 없던 일. 손절선 = 기준봉 저가."""
    c, lo = b.close.values.astype(float), b.low.values.astype(float)
    ma = pd.Series(c).rolling(20).mean().values
    sig, stops = np.zeros(len(c), bool), {}
    for k in np.flatnonzero(base_candles(b)):
        for d in range(k + PB_WAIT[0], min(k + PB_WAIT[1], len(c) - 1) + 1):
            if c[d] < lo[k]:
                break
            if c[d] <= ma[d] * (1 + PB_NEAR):
                if c[d] >= ma[d] and c[d] > lo[k] and not sig[d]:
                    sig[d], stops[d] = True, lo[k]
                break
    return sig, stops


def first_touch(b, r):
    """날마다 그날 종가에 사서 손절 −r · 목표 +RR×r 를 걸었을 때 RR_TRACK 거래일 안에 먼저 닿은 쪽: 1 목표 · -1 손절(같은 날 둘 다면 손절) · 0 어느 쪽도 아님.
    뒤 RR_TRACK 일이 없는 날은 nan. 둘째 값 = 어느 쪽도 아닌 날의 끝 수익을 손절 폭으로 나눈 값."""
    c, h, lo = b.close.values.astype(float), b.high.values.astype(float), b.low.values.astype(float)
    n = len(c)
    out, end = np.full(n, np.nan), np.full(n, np.nan)
    if n <= RR_TRACK:
        return out, end
    m = n - RR_TRACK
    dn = sliding_window_view(lo[1:], RR_TRACK)[:m] <= (c[:m] * (1 - r))[:, None]
    up = sliding_window_view(h[1:], RR_TRACK)[:m] >= (c[:m] * (1 + RR * r))[:, None]
    fd = np.where(dn.any(axis=1), dn.argmax(axis=1), RR_TRACK)
    fu = np.where(up.any(axis=1), up.argmax(axis=1), RR_TRACK)
    out[:m] = np.where(fd <= fu, np.where(fd < RR_TRACK, -1, 0), 1)
    end[:m] = (c[RR_TRACK:] / c[:m] - 1) / r
    return out, end


def pullback_trades(sym, b, days, stops, per, ok):
    """산 건마다 한 줄: 손절 폭 · 먼저 닿은 쪽 · 같은 종목 × 시기 아무 날에 같은 폭을 걸었을 때 먼저 닿은 쪽들(any)."""
    c, rows = b.close.values.astype(float), []
    for j in np.flatnonzero(days):
        r = 1 - stops[j] / c[j]
        res, end = first_touch(b, r)
        pool = res[ok & (per == per[j]) & np.isfinite(res)]
        rows.append({"symbol": sym, "period": per[j], "t": b.index[j], "risk": r, "ended": bool(np.isfinite(res[j])), "res": res[j],
                     "mult": {1: RR, -1: -1.0}.get(res[j], end[j]), "any": pool})
    return rows


def long_avg_signals(b):
    """200일 평균 신호 둘. 넘어선 날 = 전날 종가는 평균 아래 · 그날 종가는 위 · 평균이 20거래일 전보다 낮지 않음.
    눌린 날 = 평균이 20거래일 전보다 높고, 지난 60거래일 안에 종가가 평균보다 10% 넘게 위였던 적이 있으며, 그날 저가가 평균의 +3% 안 · 종가는 평균 위."""
    c, lo = b.close.astype(float).reset_index(drop=True), b.low.values.astype(float)
    m = c.rolling(LA).mean()
    mv, prev = m.values, m.shift(LA_SLOPE).values
    far = (c > m * (1 + LA_FAR)).rolling(LA_LOOK).max().shift(1).fillna(0).values > 0
    with np.errstate(invalid="ignore"):
        return {"avg_break": (c.shift(1).values <= m.shift(1).values) & (c.values > mv) & (mv >= prev),
                "avg_dip": (mv > prev) & far & (lo <= mv * (1 + LA_NEAR)) & (c.values > mv)}


def add_days(c, ok, per, pct):
    """시기마다 20거래일에 한 번 종가에 산 사람이 더 산 날 → (산 값 −pct 이하로 처음 내려간 날, +pct 이상으로 처음 올라간 날). 산 뒤 250거래일 안."""
    dn, up = np.zeros(len(c), bool), np.zeros(len(c), bool)
    for p in ALL_P:
        for t in np.flatnonzero(ok & (per == p))[::BUY_GAP]:
            w = c[t + 1:t + TRACK + 1]
            for hit, k in ((dn, np.flatnonzero(w <= c[t] * (1 - pct))), (up, np.flatnonzero(w >= c[t] * (1 + pct)))):
                if len(k):
                    hit[t + 1 + int(k[0])] = True
    return dn, up


def new_high(c):
    """종가가 지난 252거래일의 가장 높은 종가를 넘은 날(일봉이 252일보다 짧은 날은 아님)."""
    return c > pd.Series(c).shift(1).rolling(YEAR).max().values


def stop_days(c, ok, per, pct):
    """시기마다 첫 유효한 날부터 20거래일에 한 번 종가에 산 사람 → (손절한 날 참/거짓, 산 건 [(산 날, 손절한 날 또는 -1, 250거래일 뒤 또는 -1)]).
    손절한 날 = 산 뒤 250거래일 안에 종가가 산 값의 −pct 이하로 처음 내려간 날."""
    n = len(c)
    hit, buys = np.zeros(n, bool), []
    for p in ALL_P:
        for t in np.flatnonzero(ok & (per == p))[::BUY_GAP]:
            k = np.flatnonzero(c[t + 1:t + TRACK + 1] <= c[t] * (1 - pct))
            j = t + 1 + int(k[0]) if len(k) else -1
            if j >= 0:
                hit[j] = True
            buys.append((t, j, t + TRACK if t + TRACK < n else -1))
    return hit, buys


def stop_sizes(sym, b, buys, per, cash, name):
    """산 건마다 250거래일 뒤 손절한 쪽 − 들고 간 쪽(로그). 손절한 쪽 = 손절한 날 종가에 팔고(비용 COST) 남은 날은 3개월 국채 이자."""
    lc = np.log(b.close.values.astype(float))
    cum = np.concatenate([[0.0], np.cumsum(cash)])
    rows = []
    for t, j, e in buys:
        if e < 0:
            rows.append({"symbol": sym, "cond": name, "period": per[t], "t": b.index[t], "ended": False})
            continue
        hold = lc[e] - lc[t]
        stop = lc[j] - lc[t] + np.log(1 - COST) + cum[e + 1] - cum[j + 1] if j >= 0 else hold
        rows.append({"symbol": sym, "cond": name, "period": per[t], "t": b.index[t], "ended": True, "stopped": j >= 0,
                     "hold": hold, "stop": stop})
    return rows


# ---------- 종목 표 ----------

def members():
    """S&P 500 에 들어 있던 종목 가운데 일봉이 같은 회사로 보이는 것 → [(티커, 소속 기간들)] (failure_cost F1 과 같은 거르기)."""
    scr = screen(*membership())
    scr = scr[scr.ok]
    return list(zip(scr.ticker, scr.spans))


def signal_table(sym, spans, book, sizes):
    """한 종목의 day_table(신호 칸 포함). 일봉이 없거나 300일보다 짧으면 None. stop · pullback 은 산 건 줄을 sizes 에 덧붙인다."""
    b = bar_frame(sym)
    if b is None or len(b) < 300:
        return None
    idx, c = b.index, b.close.values.astype(float)
    valid = np.ones(len(idx), bool)
    if spans is not None:
        valid[:] = False
        for a, e in spans:
            valid |= np.asarray((idx >= a) & (idx <= e))
    ns = [20, 60]
    if os.environ.get("FC_SMOKE"):          # 섞은 종가에 맞춰 고가 · 저가도 다시 (점검용)
        b = b.assign(high=np.maximum(b.open, b.close), low=np.minimum(b.open, b.close))
    if book == "pattern":
        sigs = {"double_bottom": double_bottom(c), "head_shoulders": head_shoulders(c)}
    elif book == "volume":
        sigs = {"volume_surge": volume_surge(b)}
    elif book == "pullback":
        valid &= np.asarray(idx >= KR_WIDE)
        sig, stops = pullback(b)
        days = first_entries(sig & valid)
        per = np.array([period_of(d) for d in idx], dtype=object)
        sizes += pullback_trades(sym, b, days, stops, per, valid)
        return day_table(b, {"pullback": days}, ns, valid)
    elif book == "longavg":
        sigs = long_avg_signals(b)
    elif book == "addmore":
        per = np.array([period_of(d) for d in idx], dtype=object)
        dn, up = add_days(c, valid & np.asarray(idx >= START), per, ADD)
        sigs = {"add_down": dn, "add_up": up}
    elif book == "newhigh":
        sigs, ns = {"new_high": new_high(c)}, [20, 60, 250]
    else:
        per = np.array([period_of(d) for d in idx], dtype=object)
        ok = valid & np.asarray(idx >= START)
        rate = load_close("DTB3")
        cash = np.zeros(len(idx)) if rate is None else (
            np.log1p(rate.reindex(rate.index.union(idx)).ffill().reindex(idx) / 100) / YEAR).fillna(0).values
        sigs = {}
        for name, pct in STOPS.items():
            sigs[name], buys = stop_days(c, ok, per, pct)
            sizes += stop_sizes(sym, b, buys, per, cash, name)
    return day_table(b, {k: first_entries(v & valid) for k, v in sigs.items()}, ns, valid)


# ---------- 결과 글 ----------

KO = {"double_bottom": "쌍바닥 확정", "head_shoulders": "머리어깨 확정", "volume_surge": "거래량 3배 + 상승", "pullback": "바닥의 기준봉 뒤 눌림",
      "new_high": "52주 신고가", "avg_break": "200일 평균을 넘어선 날", "avg_dip": "200일 평균 위에서 눌린 날",
      "add_down": "산 값 −10% 에 더 산 날", "add_up": "산 값 +10% 에 더 산 날", "stop7": "손절 −7%", "stop10": "손절 −10%", "vix_in": "공포 극단(VIX 35 이상)",
      "vix_out": "공포가 풀림(VIX 25 아래)"}
UNI_KO = {"": "15종목", "_members": "S&P 500 소속 전체", "_all": "저장소 폴더의 모든 종목"}


def pct(x):
    return "" if x is None or not np.isfinite(x) else f"{np.expm1(x) * 100:+.1f}%"


def smoke_line(S, P):
    out = []
    for name, d in (("종목 칸", S), ("묶음 칸", P)):
        v = d[d.verdict.isin(["특히 좋음", "특히 나쁨", "구분 안 됨"])].verdict if len(d) and "verdict" in d else pd.Series(dtype=object)
        out.append(f"{name} 판정 {len(v)}개 중 특히 좋음 {100 * (v == '특히 좋음').mean() if len(v) else 0:.1f}% · "
                   f"특히 나쁨 {100 * (v == '특히 나쁨').mean() if len(v) else 0:.1f}%")
    return " / ".join(out)


def trade_lines(Z, rng):
    """4번 책 크기 표 — 손절선(기준봉 저가)과 목표(손절 폭의 RR 배) 가운데 먼저 닿은 쪽. 아무 날 = 산 건마다 같은 종목 × 시기 아무 날을 N_DRAW 번."""
    L = [f"## 크기 — 손절선과 목표(손절 폭의 {RR:g}배) 가운데 먼저 닿은 쪽, {RR_TRACK}거래일 안 (판정 없음)", "",
         f"| 시기 | 산 건 | {RR_TRACK}일 뒤가 없는 건 | 목표 먼저 | 손절 먼저 | 어느 쪽도 아님 | 목표 먼저 비율 | 아무 날 같은 폭 | 분위 | 손절 폭 가운데 값 | "
         "한 건 평균(손절 폭의 몇 배) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for per, g in Z.groupby("period"):
        e = g[g.ended & g["any"].map(len).gt(0)]
        if not len(e):
            L.append(f"| {per} | {len(g)} | {len(g) - len(e)} | | | | | | | | |")
            continue
        draws = np.mean([rng.choice(a, N_DRAW) == 1 for a in e["any"]], axis=0)
        win = (e.res == 1).mean()
        L.append(f"| {per} | {len(g)} | {len(g) - len(e)} | {int((e.res == 1).sum())} | {int((e.res == -1).sum())} | {int((e.res == 0).sum())} | "
                 f"{100 * win:.0f}% | {100 * np.mean([np.mean(a == 1) for a in e['any']]):.0f}% | {np.mean(draws < win):.3f} | "
                 f"{100 * e.risk.median():.0f}% | {e.mult.mean():+.2f} |")
    return L + [""]


def write_book_md(path, book, tag, S, P, sizes, n_stocks, rng):
    L = [f"# 책 속 주장 검증 — {book} · {UNI_KO[tag]}", "",
         f"기준: 비공개 doc/검증/책-주장-검증-계획.md. 종목 {n_stocks}. 수익률 = 가운데 값(로그를 %로 바꿔 적음), 비교 = 같은 종목 × 시기 아무 날, "
         f"원형 이동 {N_DRAW:,}번. 최종 = 2010년대(P3) · 2020년 이후(P4) 둘 다 같은 쪽일 때만. P1 · P2 는 참고.", "",
         "장치 점검용 한 줄: " + smoke_line(S, P), ""]
    if os.environ.get("FC_SMOKE"):
        L[2:2] = ["**점검 실행 — 수익률 순서를 섞은 자료. 결과가 아니다.**", ""]
    if len(P):
        P = P.copy()
        P["verdict"] = np.where(P.verdict.isin(["특히 나쁨", "특히 좋음"]) & (P.get("even") != True), "구분 안 됨 (몇 종목)", P.verdict)  # noqa: E712
        f = final(P, ["cond", "exec", "N", "metric"])
        for cond in P.cond.unique():
            L += [f"## {KO.get(cond, cond)}", "",
                  "| 실행 | N | 재는 값 | 시기 | 사건 | 종목 | 신호 뒤 | 아무 날 | 분위 | 판정 | 같은 쪽 종목 % |", "|---|---|---|---|---|---|---|---|---|---|---|"]
            for _, r in P[P.cond == cond].sort_values(["exec", "N", "metric", "period"]).iterrows():
                val = (lambda x: pct(x)) if r.metric == "ret" else (lambda x: "" if not np.isfinite(x) else f"{x:.2f}")
                L.append(f"| {r['exec']} | {r.N} | {r.metric} | {r.period} | {r.n} | {r.stocks} | {val(r.get('median', np.nan))} | "
                         f"{val(r.get('anyday', np.nan))} | {'' if not np.isfinite(r.get('q', np.nan)) else round(r.q, 3)} | {r.verdict} | "
                         f"{'' if not np.isfinite(r.get('agree_pct', np.nan)) else round(r.agree_pct)} |")
            L += ["", "최종(두 시기):", "", md(f[f.cond == cond].reindex(columns=["exec", "N", "metric", "P3", "P4", "final"]), False), ""]
    if len(S):
        cnt = S[S.period.isin(JUDGE_P) & S.verdict.notna()].groupby(["cond", "period", "N", "metric"]).verdict.value_counts().unstack(fill_value=0)
        L += ["## 종목 칸 판정 수 (실행 둘 합침)", "", md(cnt), ""]
    if sizes and book == "pullback":
        L += trade_lines(pd.DataFrame(sizes), rng)
        sizes = None
    if sizes:
        Z = pd.DataFrame(sizes)
        L += ["## 크기 — 산 건마다 250거래일 뒤 손절한 쪽 − 들고 간 쪽 (판정 없음)", "",
              "| 손절선 | 시기(산 날) | 산 건 | 250일 뒤가 없는 건 | 손절선에 걸린 비율 | 걸린 건 중 손절이 나았던 비율 | 걸린 건 차이 가운데 값 | "
              "끝 수익률 아래 10% 들고 감 | 손절 |", "|---|---|---|---|---|---|---|---|---|"]
        for (cond, per), g in Z.groupby(["cond", "period"]):
            e = g[g.ended]
            s = e[e.stopped == True]  # noqa: E712
            diff = (s["stop"] - s["hold"]).values
            L.append(f"| {KO[cond]} | {per} | {len(g)} | {len(g) - len(e)} | {100 * len(s) / max(len(e), 1):.0f}% | "
                     f"{100 * (diff > 0).mean() if len(s) else 0:.0f}% | {pct(np.median(diff)) if len(s) else ''} | "
                     f"{pct(e['hold'].quantile(0.1)) if len(e) else ''} | {pct(e['stop'].quantile(0.1)) if len(e) else ''} |")
        L.append("")
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


# ---------- 5번 책: 지수 ----------

def market_bottom(out):
    """시장 바닥 신호 — S&P 500 · VIX 1990 ~. 신호 둘(각각, 60거래일 뒤부터 새로): VIX 종가가 35 이상에 처음 들어간 날 · 35 이상을 찍은 뒤 25 아래로 처음 내려온 날.
    뒤 60 · 120거래일 수익률 · 창 안 최대 낙폭을 같은 기간 아무 날(서로 60거래일 넘게 떨어진 날을 사건 수만큼 2,000번)과 견준다."""
    rng = np.random.default_rng(SEED)
    vix = load_close("^VIX")
    c = load_close("^GSPC")
    c = c[c.index >= vix.index[0]]
    v = vix.reindex(c.index).ffill().values
    x, n = c.values, len(c)
    hot = v >= VIX_IN
    armed, calm = False, np.zeros(n, bool)
    for i in range(n):
        if hot[i]:
            armed = True
        elif armed and v[i] < VIX_OUT:
            calm[i], armed = True, False
    sigs = {}
    for name, m in (("vix_in", hot & ~np.concatenate([[False], hot[:-1]])), ("vix_out", calm)):
        keep, last = [], -10 ** 9
        for i in np.flatnonzero(m):
            if i - last > B_GAP:
                keep.append(i)
                last = i
        sigs[name] = np.array(keep, int)
    half = c.index[0] + (c.index[-1] - c.index[0]) / 2
    rows, events = [], []
    for h in B_HS:
        ret = np.full(n, np.nan)
        dd = np.full(n, np.nan)
        ret[:n - h] = x[h:] / x[:n - h] - 1
        dd[:n - h] = sliding_window_view(x[1:], h).min(axis=1)[:n - h] / x[:n - h] - 1
        valid = np.flatnonzero(np.isfinite(ret))
        for name, ev in sigs.items():
            ev = ev[ev < n - h]
            for i in ev:
                events.append({"cond": name, "h": h, "date": c.index[i].date(), "vix": round(float(v[i]), 1),
                               "ret_pct": round(ret[i] * 100, 1), "dd_pct": round(dd[i] * 100, 1)})
            if not len(ev):
                continue
            draws = np.array([np.median(ret[spaced_random(rng, B_GAP, len(ev), valid)]) for _ in range(N_DRAW)])
            q, vd = verdict_of(np.median(ret[ev]), draws)
            a = c.index[ev] < half
            rows.append({"cond": name, "h": h, "n": len(ev), "up": int((ret[ev] > 0).sum()), "median_pct": np.median(ret[ev]) * 100,
                         "anyday_median_pct": np.median(ret[valid]) * 100, "anyday_up_pct": (ret[valid] > 0).mean() * 100, "q": q,
                         "verdict": vd, "dd_median_pct": np.median(dd[ev]) * 100, "dd_worst_pct": dd[ev].min() * 100,
                         "anyday_dd_median_pct": np.median(dd[valid]) * 100, "n_a": int(a.sum()), "up_a": int((ret[ev][a] > 0).sum()),
                         "n_b": int((~a).sum()), "up_b": int((ret[ev][~a] > 0).sum())})
    R, E = pd.DataFrame(rows), pd.DataFrame(events)
    os.makedirs(out, exist_ok=True)
    R.to_csv(os.path.join(out, "book_bottom.csv"), index=False)
    E.to_csv(os.path.join(out, "book_bottom_events.csv"), index=False)
    L = ["# 책 속 주장 검증 — bottom · S&P 500 지수", "",
         f"기준: 비공개 doc/검증/책-주장-검증-계획.md 5번. {c.index[0].date()} ~ {c.index[-1].date()} · 앞뒤 절반 경계 {half.date()}. "
         f"아무 날 = 서로 {B_GAP}거래일 넘게 떨어진 날을 사건 수만큼 {N_DRAW:,}번.", ""]
    if len(R):
        R2 = R.round(1).assign(cond=R.cond.map(KO))
        L += [md(R2, False), "", "## 사건마다", "", md(E.assign(cond=E.cond.map(KO)), False), ""]
    open(os.path.join(out, "book_bottom.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"저장: {out}/book_bottom.md · 사건 {len(E)}")


RB_DROP, RB_HIGH, RB_WIN, RB_UP, RB_TURN, RB_WAIT, RB_GAP = 0.15, 60, 10, 0.02, 5, 60, 60


def rebound_events(b):
    """코스피 일봉 → [(양봉 날, 사는 날)] 번호. ① 폭락 자리 = 전날 120 > 60 > 20일 평균 · 종가가 지난 60거래일 가장 높은 종가보다 15% 이상 아래
    ② 의미 있는 양봉 = 폭락 자리였던 날(그날 포함)로부터 10거래일 안 · 종가 > 시가 · 전날 종가보다 +2% 이상, 첫날 하나(다음은 이 양봉 뒤 60거래일이 지나야)
    ③ 사는 날 = 양봉 뒤 60거래일 안 처음으로 20일 · 60일 평균이 둘 다 5거래일 전보다 높아진 날. 그 전(그날 포함)에 종가가 양봉 몸통 중간값 아래면 없던 일."""
    c, o = b.close, b.open
    m20, m60, m120 = (c.rolling(w).mean().values for w in (20, 60, 120))
    x, op, n = c.values, o.values, len(c)
    hi = c.rolling(RB_HIGH).max().values
    crash = np.zeros(n, bool)
    crash[1:] = (m120[:-1] > m60[:-1]) & (m60[:-1] > m20[:-1]) & (x[1:] <= hi[1:] * (1 - RB_DROP))
    turn = np.zeros(n, bool)
    turn[RB_TURN:] = (m20[RB_TURN:] > m20[:-RB_TURN]) & (m60[RB_TURN:] > m60[:-RB_TURN])
    out, block = [], -1
    for j in range(1, n):
        if j <= block or not (x[j] > op[j] and x[j] / x[j - 1] - 1 >= RB_UP and crash[max(0, j - RB_WIN):j + 1].any()):
            continue
        block = j + RB_GAP
        mid = (op[j] + x[j]) / 2
        buy = None
        for k in range(j + 1, min(n, j + RB_WAIT + 1)):
            if x[k] < mid:
                break
            if turn[k]:
                buy = k
                break
        out.append((j, buy))
    return out, m120


def market_rebound(out):
    """5번 — 코스피 지수: 폭락 → 의미 있는 양봉 → 20 · 60일 평균 방향 전환에 산 날. 뒤 60 · 120거래일 수익률 · 창 안 최대 낙폭을
    같은 기간(120일 평균이 선 날 ~) 아무 날(서로 60거래일 넘게 떨어진 날을 사건 수만큼 2,000번)과 견준다. 양봉 날에 바로 산 줄은 판정 없이 같이."""
    rng = np.random.default_rng(SEED)
    b = pd.read_parquet(os.path.join(BARS, "_KS11.parquet")).sort_index()
    b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
    b = b[~b.index.duplicated()].dropna(subset=["open", "close"])
    b = b[b.open > 0]
    ev, m120 = rebound_events(b)
    c = b.close
    x, n = c.values, len(c)
    first = int(np.flatnonzero(np.isfinite(m120))[0])
    half = c.index[first] + (c.index[-1] - c.index[first]) / 2
    buys = np.array([k for _, k in ev if k is not None], int)
    cands = np.array([j for j, _ in ev], int)
    rows, events = [], []
    for h in B_HS:
        ret = np.full(n, np.nan)
        dd = np.full(n, np.nan)
        ret[:n - h] = x[h:] / x[:n - h] - 1
        dd[:n - h] = sliding_window_view(x[1:], h).min(axis=1)[:n - h] / x[:n - h] - 1
        valid = np.flatnonzero(np.isfinite(ret))
        valid = valid[valid >= first]
        for j, k in ev:
            events.append({"h": h, "candle": c.index[j].date(), "buy": c.index[k].date() if k is not None else "없던 일",
                           "candle_to_buy_pct": round((x[k] / x[j] - 1) * 100, 1) if k is not None else None,
                           "ret_pct": round(ret[k] * 100, 1) if k is not None and np.isfinite(ret[k]) else None,
                           "dd_pct": round(dd[k] * 100, 1) if k is not None and np.isfinite(dd[k]) else None,
                           "candle_ret_pct": round(ret[j] * 100, 1) if np.isfinite(ret[j]) else None})
        for name, e in (("rebound_buy", buys), ("rebound_candle", cands)):
            e = e[e < n - h]
            if not len(e):
                continue
            draws = np.array([np.median(ret[spaced_random(rng, B_GAP, len(e), valid)]) for _ in range(N_DRAW)])
            q, vd = verdict_of(np.median(ret[e]), draws)
            if name == "rebound_candle":
                vd = "판정 없음(참고)"
            a = c.index[e] < half
            rows.append({"cond": name, "h": h, "n": len(e), "up": int((ret[e] > 0).sum()), "median_pct": np.median(ret[e]) * 100,
                         "anyday_median_pct": np.median(ret[valid]) * 100, "anyday_up_pct": (ret[valid] > 0).mean() * 100, "q": q,
                         "verdict": vd, "dd_median_pct": np.median(dd[e]) * 100, "dd_worst_pct": dd[e].min() * 100,
                         "anyday_dd_median_pct": np.median(dd[valid]) * 100, "n_a": int(a.sum()), "up_a": int((ret[e][a] > 0).sum()),
                         "n_b": int((~a).sum()), "up_b": int((ret[e][~a] > 0).sum())})
    R, E = pd.DataFrame(rows), pd.DataFrame(events)
    os.makedirs(out, exist_ok=True)
    R.to_csv(os.path.join(out, "book_rebound.csv"), index=False)
    E.to_csv(os.path.join(out, "book_rebound_events.csv"), index=False)
    L = ["# 책 속 주장 검증 — rebound · 코스피 지수", "",
         f"기준: 비공개 doc/검증/책-주장-검증-계획.md 5번. 셈 {c.index[first].date()} ~ {c.index[-1].date()} · 앞뒤 절반 경계 {half.date()}. "
         f"양봉 {len(cands)}번 · 사는 날 {len(buys)}번. 아무 날 = 서로 {B_GAP}거래일 넘게 떨어진 날을 사건 수만큼 {N_DRAW:,}번.", ""]
    if len(R):
        L += [md(R.round(3), False), "", "## 사건마다", "", md(E, False), ""]
    open(os.path.join(out, "book_rebound.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"저장: {out}/book_rebound.md · 양봉 {len(cands)} · 사는 날 {len(buys)}")


# ---------- 실행 ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book", choices=["pattern", "volume", "stop", "pullback", "newhigh", "longavg", "addmore", "bottom", "rebound"])
    ap.add_argument("--members", action="store_true", help="S&P 500 에 들어 있던 종목 전체")
    ap.add_argument("--all", action="store_true", help="일봉 저장소 폴더(NF_STORE)의 모든 종목")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "results"))
    a = ap.parse_args()
    if a.book == "bottom":
        return market_bottom(a.out)
    if a.book == "rebound":
        return market_rebound(a.out)
    uni = members() if a.members else [(s, None) for s in (
        sorted(f[:-8] for f in os.listdir(BARS) if f.endswith(".parquet")) if a.all else STOCKS)]
    sizes, used = [], []

    def tables():
        for sym, spans in uni:
            d = signal_table(sym, spans, a.book, sizes)
            if d is not None and len(d):
                used.append(sym)
                yield sym, d

    rng = np.random.default_rng(SEED)
    S, P = placebo_verdicts(tables(), rng, periods=ALL_P)
    tag = "_members" if a.members else "_all" if a.all else ""
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(a.out, f"book_{a.book}{tag}")
    S.to_csv(base + ".csv", index=False)
    P.to_csv(base + "_pooled.csv", index=False)
    if sizes:
        pd.DataFrame(sizes).drop(columns="any", errors="ignore").to_csv(base + ("_trades.csv" if a.book == "pullback" else "_sizes.csv"), index=False)
    write_book_md(base + ".md", a.book, tag, S, P, sizes, len(used), rng)
    print(f"저장: {base}.md · 종목 {len(used)} · 종목 칸 {len(S)} · 묶음 칸 {len(P)}\n{smoke_line(S, P)}")


if __name__ == "__main__":
    main()
