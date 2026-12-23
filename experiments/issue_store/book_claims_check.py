"""책 속 주장 검증 — 주식 공부 3과정 여섯 권. 기준은 결과 보기 전에 비공개 doc/검증/책-주장-검증-계획.md 에 고정했다.

    python experiments/issue_store/book_claims_check.py pattern              # 15종목
    python experiments/issue_store/book_claims_check.py pattern --members    # S&P 500 에 들어 있던 종목 전체(그날 소속인 날만)
    FC_SMOKE=1 python experiments/issue_store/book_claims_check.py pattern --out 임시폴더   # 점검: 수익률 순서를 섞은 자료(결과 아님)

책: pattern 차트 패턴(쌍바닥 · 머리어깨) · volume 거래량이 몰린 날 · stop 손절 −7 · −10% · pullback 눌림 · newhigh 52주 신고가
    · bottom 시장 바닥 신호(지수 — --members · FC_SMOKE 와 상관없음)

잣대는 1과정과 같다(indicator_check.day_table · placebo_verdicts): 신호 = 조건에 처음 들어간 날(20거래일 뒤부터 새로), 산 값 = 신호 날 종가(주) · 다음 날 시가(참고),
그 뒤 N거래일 로그 수익률 · 더 내려간 폭, 비교 = 같은 종목 × 시기 아무 날, 원형 이동 2,000번, 2010년대 · 2020년 이후 둘 다 같은 쪽일 때만.
결과: results/book_<책>[_members].md · .csv · _pooled.csv (stop 은 _sizes.csv, bottom 은 _events.csv 도)
"""
import argparse
import os

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from bollinger_by_stock import STOCKS
from failure_cost import N_DRAW, bar_frame, final, md, membership, screen, verdict_of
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


def uptrend(c):
    """오르는 중 = 50일 평균 > 200일 평균이고 지난 20거래일 안에 252거래일 최고 종가를 새로 쓴 적이 있다."""
    cs = pd.Series(c)
    fresh = (cs >= cs.rolling(YEAR).max()).rolling(20).max().fillna(0).values > 0
    return (cs.rolling(50).mean().values > cs.rolling(200).mean().values) & fresh


def pullback(c):
    """눌린 날 = 오르는 중에 종가가 20일 평균 아래(200일 평균 아래면 아님). 처음 들어간 날은 first_entries 가 고른다."""
    cs = pd.Series(c)
    return uptrend(c) & (c < cs.rolling(20).mean().values) & (c >= cs.rolling(200).mean().values)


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
    """한 종목의 day_table(신호 칸 포함). 일봉이 없거나 300일보다 짧으면 None. stop 은 산 건 크기 줄을 sizes 에 덧붙인다."""
    b = bar_frame(sym)
    if b is None or len(b) < 300:
        return None
    idx, c = b.index, b.close.values.astype(float)
    valid = np.ones(len(idx), bool)
    if spans is not None:
        valid[:] = False
        for a, e in spans:
            valid |= np.asarray((idx >= a) & (idx <= e))
    ns, extra = [20, 60], None
    if book == "pattern":
        sigs = {"double_bottom": double_bottom(c), "head_shoulders": head_shoulders(c)}
    elif book == "volume":
        sigs = {"volume_surge": volume_surge(b)}
    elif book == "pullback":
        sigs, extra = {"pullback": pullback(c)}, {"ref_up": uptrend(c)}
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
    return day_table(b, {k: first_entries(v & valid) for k, v in sigs.items()}, ns, valid, extra)


def ref_rows(sym, d):
    """참고 칸(ref_ 로 시작) — 그 조건인 모든 날의 그 뒤 수익률 가운데 값 (판정 없음)."""
    out = []
    for col in [c for c in d.columns if c.startswith("ref_")]:
        for (per, ex, N), g in d[d[col]].groupby(["period", "exec", "N"]):
            out.append({"symbol": sym, "ref": col[4:], "period": per, "exec": ex, "N": N, "n": len(g), "ret": g.ret.values})
    return out


# ---------- 결과 글 ----------

KO = {"double_bottom": "쌍바닥 확정", "head_shoulders": "머리어깨 확정", "volume_surge": "거래량 3배 + 상승", "pullback": "오르는 중 20일 평균 아래",
      "new_high": "52주 신고가", "stop7": "손절 −7%", "stop10": "손절 −10%", "vix_in": "공포 극단(VIX 35 이상)",
      "vix_out": "공포가 풀림(VIX 25 아래)"}


def pct(x):
    return "" if x is None or not np.isfinite(x) else f"{np.expm1(x) * 100:+.1f}%"


def smoke_line(S, P):
    out = []
    for name, d in (("종목 칸", S), ("묶음 칸", P)):
        v = d[d.verdict.isin(["특히 좋음", "특히 나쁨", "구분 안 됨"])].verdict if len(d) and "verdict" in d else pd.Series(dtype=object)
        out.append(f"{name} 판정 {len(v)}개 중 특히 좋음 {100 * (v == '특히 좋음').mean() if len(v) else 0:.1f}% · "
                   f"특히 나쁨 {100 * (v == '특히 나쁨').mean() if len(v) else 0:.1f}%")
    return " / ".join(out)


def write_book_md(path, book, tag, S, P, refs, sizes, n_stocks):
    L = [f"# 책 속 주장 검증 — {book}{' · S&P 500 소속 전체' if tag else ' · 15종목'}", "",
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
            L += ["", "최종(두 시기):", "", md(f[f.cond == cond][["exec", "N", "metric", "P3", "P4", "final"]], False), ""]
    if len(S):
        cnt = S[S.period.isin(JUDGE_P) & S.verdict.notna()].groupby(["cond", "period", "N", "metric"]).verdict.value_counts().unstack(fill_value=0)
        L += ["## 종목 칸 판정 수 (실행 둘 합침)", "", md(cnt), ""]
    if refs:
        R = pd.DataFrame(refs)
        L += ["## 참고 — 오르는 중인 모든 날의 그 뒤 수익률 (판정 없음)", "", "| 실행 | N | 시기 | 날 수 | 가운데 값 |", "|---|---|---|---|---|"]
        for (ex, N, per), g in R.groupby(["exec", "N", "period"]):
            L.append(f"| {ex} | {N} | {per} | {int(g.n.sum())} | {pct(np.median(np.concatenate(list(g.ret))))} |")
        L.append("")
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


# ---------- 실행 ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book", choices=["pattern", "volume", "stop", "pullback", "newhigh", "bottom"])
    ap.add_argument("--members", action="store_true", help="S&P 500 에 들어 있던 종목 전체")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "results"))
    a = ap.parse_args()
    if a.book == "bottom":
        return market_bottom(a.out)
    uni = members() if a.members else [(s, None) for s in STOCKS]
    sizes, refs, used = [], [], []

    def tables():
        for sym, spans in uni:
            d = signal_table(sym, spans, a.book, sizes)
            if d is not None and len(d):
                used.append(sym)
                refs.extend(ref_rows(sym, d))
                yield sym, d

    S, P = placebo_verdicts(tables(), np.random.default_rng(SEED), periods=ALL_P)
    tag = "_members" if a.members else ""
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(a.out, f"book_{a.book}{tag}")
    S.to_csv(base + ".csv", index=False)
    P.to_csv(base + "_pooled.csv", index=False)
    if sizes:
        pd.DataFrame(sizes).to_csv(base + "_sizes.csv", index=False)
    write_book_md(base + ".md", a.book, tag, S, P, refs, sizes, len(used))
    print(f"저장: {base}.md · 종목 {len(used)} · 종목 칸 {len(S)} · 묶음 칸 {len(P)}\n{smoke_line(S, P)}")


if __name__ == "__main__":
    main()
