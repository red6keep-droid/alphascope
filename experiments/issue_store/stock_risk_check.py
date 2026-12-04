"""종목 위험 인자 검증 — 인자가 켜진 뒤 20거래일 안 그 종목이 −10% 넘게 빠진 비율이, 그 종목의 인자 꺼진 날보다 높았나. AI 없음.

설계는 결과 보기 전 고정. 재료 = fetch_stock_risk_inputs.py.
꼴은 fragility_check.py(11-06)와 같다 — 사건 단위(20거래일 넘게 끊긴 뒤 첫 날) · 아무 날 2,000번 · 앞뒤 절반 · 1.25배.

    python experiments/issue_store/stock_risk_check.py      # → results/stock_risk_check.md · stock_risk_events.csv
"""

import math
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "data" / "store"
RISK = STORE / "stock_risk"
RES = Path(__file__).resolve().parent / "results"
sys.path.insert(0, str(ROOT / "experiments" / "stock-radar"))
sys.path.insert(0, str(ROOT / "experiments" / "kr-stocks"))
import universe as U  # noqa: E402
import universe_kr as UK  # noqa: E402

H, H2 = 20, 60          # 창(거래일)
GAP = 20                # 사건 사이 최소 간격
BURN = 120              # 상장 뒤 뺄 거래일
DROP, DROP2, UP = -0.10, -0.05, 0.10
LAM, Z_OUT = 0.94, 2.0
SPLIT = pd.Timestamp("2016-01-01")
N_PLACEBO = 2000
RNG = np.random.default_rng(20261204)


def load_bars():
    us = pd.read_pickle(STORE / "character" / "bars_us.pkl")
    kr = pd.read_pickle(STORE / "character" / "bars_kr.pkl")
    ex = pickle.load(open(RISK / "bars_extra.pkl", "rb"))
    out = {"us": {}, "kr": {}}
    for s, *_ in U.CANDIDATES:
        df = us.get(s) if s in us else ex.get(s)
        if df is not None and len(df) > BURN + H + 260:
            out["us"][s] = df.dropna(subset=["close"])
    for s, *_ in UK.CANDIDATES:
        df = kr.get(s) if s in kr else ex.get(s)
        if df is not None and len(df) > BURN + H + 260:
            out["kr"][s] = df.dropna(subset=["close"])
    return out


def fwd(c):
    """날마다 뒤 창 결과 — (20일 −10%, 20일 −5%, 60일 −10%, 20일 +10%, 20일 뒤 플러스, 20일 최대 낙폭). 창이 덜 찬 날은 NaN."""
    v = c.values
    n = len(v)
    res = np.full((n, 6), np.nan)
    for i in range(n - H):
        w = v[i + 1:i + 1 + H]
        lo = w.min() / v[i] - 1
        res[i, 0] = lo <= DROP
        res[i, 1] = lo <= DROP2
        res[i, 3] = w.max() / v[i] - 1 >= UP
        res[i, 4] = w[-1] > v[i]
        res[i, 5] = lo
        if i + H2 < n:
            res[i, 2] = v[i + 1:i + 1 + H2].min() / v[i] - 1 <= DROP
    return res


def episodes(on):
    """켜진 날 → 사건 첫 날(직전 GAP 거래일 안에 켜진 적이 없는 날)."""
    idx = np.flatnonzero(on)
    keep, last = [], -10**9
    for i in idx:
        if i - last > GAP:
            keep.append(i)
        last = i
    return np.array(keep, dtype=int)


# ---------- 인자 ----------
def f1(df):
    r = np.log(df["close"] / df["close"].shift(1)).values
    var, z = None, np.full(len(r), np.nan)
    for i in range(1, len(r)):
        if np.isnan(r[i]):
            continue
        if var:
            z[i] = r[i] / math.sqrt(var)
        var = r[i] ** 2 if var is None else LAM * var + (1 - LAM) * r[i] ** 2
    return z <= -Z_OUT


def f2(df):
    v = df["volume"]
    avg = v.shift(1).rolling(20).mean()
    return ((v >= 2 * avg) & (df["close"] < df["close"].shift(1)) & (avg > 0)).values


def regime_series(c, vix=None):
    """화면 규칙(analyze.market_regime) 날마다 — 조정장 쪽(조정장 · 불안 국면) True."""
    ph = (c / c.rolling(252, min_periods=200).max() - 1) * 100
    ma = c.rolling(200).mean()
    bad = (ph.round(1) <= -10.0) | (c < ma)
    if vix is not None:
        bad = bad | (vix.reindex(c.index).ffill(limit=5) >= 30.0)
    bad[ma.isna()] = False
    return bad


def shock_series(vix):
    """VIX 35 넘은 날부터 25 아래로 내려오기 전까지 = 충격 국면."""
    on, state = [], False
    for x in vix.values:
        if not state and x > 35:
            state = True
        elif state and x < 25:
            state = False
        on.append(state)
    return pd.Series(on, vix.index)


def to_days(index, dates):
    """날짜 목록 → 그날 또는 다음 거래일 위치에 True."""
    on = np.zeros(len(index), bool)
    if len(dates) == 0:
        return on
    pos = index.searchsorted(pd.DatetimeIndex(sorted(set(dates))))
    on[pos[pos < len(index)]] = True
    return on


def _naive(x):
    x = pd.to_datetime(x)
    return x.dt.tz_localize(None) if getattr(x.dt, "tz", None) is not None else x


def broker_days(ud):
    if ud is None or len(ud) == 0:
        return []
    d = ud.reset_index()
    col = "GradeDate" if "GradeDate" in d else d.columns[0]
    down = (d.get("priceTargetAction", pd.Series("", index=d.index)).astype(str).str.lower().str.startswith("lower")) | \
           (d.get("Action", pd.Series("", index=d.index)).astype(str).str.lower() == "down")
    return list(_naive(d.loc[down, col]).dt.normalize())


def sec_rev_days(units_by_concept):
    """SEC companyfacts → 1년 전 같은 분기보다 매출이 줄어든 분기의 첫 제출일."""
    best = {}
    for rows in units_by_concept.values():
        q = {}
        ann = {}
        for x in rows:
            if x.get("form") not in ("10-Q", "10-K", "10-Q/A", "10-K/A") or not x.get("start"):
                continue
            s, e = pd.Timestamp(x["start"]), pd.Timestamp(x["end"])
            dur = (e - s).days
            key = (s, e)
            if 80 <= dur <= 100:
                if key not in q or x["filed"] < q[key][1]:
                    q[key] = (x["val"], x["filed"])
            elif 350 <= dur <= 380:
                if key not in ann or x["filed"] < ann[key][1]:
                    ann[key] = (x["val"], x["filed"])
        for (s, e), (val, filed) in ann.items():   # 4분기 = 1년 − 안의 세 분기
            inner = [v for (qs, qe), v in q.items() if qs >= s - pd.Timedelta(days=5) and qe <= e + pd.Timedelta(days=5)]
            if len(inner) == 3:
                qs = max(qe for (qs_, qe), _ in q.items() if qs_ >= s - pd.Timedelta(days=5) and qe <= e + pd.Timedelta(days=5)) + pd.Timedelta(days=1)
                q.setdefault((qs, e), (val - sum(v for v, _ in inner), filed))
        if len(q) > len(best):
            best = q
    rows = sorted(((e, v, f) for (s, e), (v, f) in best.items()), key=lambda r: r[0])
    days = []
    for e, v, f in rows:
        prev = [pv for pe, pv, _ in rows if abs((e - pe).days - 364) <= 20]
        if prev and prev[0] and v < prev[0]:
            days.append(pd.Timestamp(f))
    return days


def dart_rev_days(mine):
    rows = []
    for k, x in (mine or {}).items():
        if not x or "rev" not in x:
            continue
        y, rc = k.split("-")
        rows.append((int(y), rc, x))
    by = {(y, rc): x for y, rc, x in rows}
    order = ["11013", "11012", "11014", "11011"]
    q = {}
    for y, rc, x in rows:
        rev = x["rev"]
        if rc == "11011":
            q3 = (by.get((y, "11014")) or {}).get("add")
            rev = rev - q3 if rev is not None and q3 is not None else None
        if rev is not None and x.get("rcept"):
            q[(y, order.index(rc))] = (rev, pd.Timestamp(x["rcept"]))
    days = []
    for (y, i), (rev, d) in q.items():
        p = q.get((y - 1, i))
        if p and p[0] and rev < p[0]:
            days.append(d)
    return days


# ---------- 검증 ----------
def placebo_rates(pools, ks, hits):
    """종목마다 k개를 서로 GAP 넘게 떨어진 아무 날로 N번 → 모은 비율 N개. pools[s] = 쓸 수 있는 날 위치, hits[s] = 결과 0/1."""
    tot = sum(ks.values())
    acc = np.zeros(N_PLACEBO)
    for s, k in ks.items():
        if k == 0:
            continue
        pool = pools[s]
        n = len(pool)
        span = n - (k - 1) * (GAP + 1)
        if span < k:
            span = max(k, n // 2)
            g = 0
        else:
            g = GAP + 1
        for t in range(N_PLACEBO):
            pick = np.sort(RNG.choice(span, k, replace=False)) + np.arange(k) * g
            pick = pick[pick < n]
            acc[t] += hits[s][pool[pick]].sum() * (k / max(len(pick), 1))
    return acc / tot


def verdict(n, rate, exp, p, a, b):
    if n < 30:
        return "표본 부족"
    ratio = rate / exp if exp else float("nan")
    same = (a is not None and b is not None) and ((a > 1 and b > 1) or (a < 1 and b < 1))
    if p < .05 and ratio >= 1.25 and same and a > 1:
        return "**두껍다**"
    if p < .05 and ratio <= 0.8 and same and a < 1:
        return "**얇다**"
    return "차이 없음"


def run_factor(name, market, stocks, on_by_stock, res_by_stock, since=None):
    """since = {종목: 기록이 시작된 날} — 그 전 날은 켜짐 · 꺼짐 모두 세지 않는다(기록이 없어 꺼진 날로 볼 수 없음)."""
    ev_rows = []
    ks, pools, hits = {}, {}, {}
    rates_off = {}
    half_off = {}
    for s, on in on_by_stock.items():
        res = res_by_stock[s]
        idx = stocks[s].index
        ok = np.zeros(len(idx), bool)
        ok[BURN:] = True
        ok &= ~np.isnan(res[:, 0])
        if since is not None:
            if s not in since or since[s] is None:
                continue
            ok &= idx >= since[s]
        on = on & ok
        ev = episodes(on)
        off = ok & ~on
        if off.sum() == 0:
            continue
        rates_off[s] = res[off, 0].mean()
        early = idx < SPLIT
        half_off[s] = (res[off & early, 0].mean() if (off & early).any() else np.nan,
                       res[off & ~early, 0].mean() if (off & ~early).any() else np.nan)
        ks[s] = len(ev)
        pools[s] = np.flatnonzero(ok)
        hits[s] = res[:, 0]
        for i in ev:
            ev_rows.append({"factor": name, "market": market, "sym": s, "day": idx[i].date(), "hit10": res[i, 0], "hit5": res[i, 1],
                            "hit10_60": res[i, 2], "up10": res[i, 3], "pos20": res[i, 4], "mdd20": res[i, 5],
                            "exp": rates_off[s], "exp_half": half_off[s][0] if idx[i] < SPLIT else half_off[s][1], "early": idx[i] < SPLIT})
    if not ev_rows:
        return None, []
    e = pd.DataFrame(ev_rows)
    n = len(e)
    rate, exp = e["hit10"].mean(), e["exp"].mean()
    pr = placebo_rates(pools, ks, hits)
    p = min(1.0, 2 * min((pr >= rate).mean(), (pr <= rate).mean()))
    halves = []
    for m in (e["early"], ~e["early"]):
        x = e[m]
        halves.append(x["hit10"].mean() / x["exp_half"].mean() if len(x) and x["exp_half"].mean() else None)
    row = dict(factor=name, market=market, stocks=e["sym"].nunique(), n=n, rate=rate, exp=exp, ratio=rate / exp if exp else float("nan"), p=p,
               a=halves[0], b=halves[1], n_a=int(e["early"].sum()), n_b=int((~e["early"]).sum()),
               hit5=e["hit5"].mean(), hit60=e["hit10_60"].mean(), up10=e["up10"].mean(), pos20=e["pos20"].mean(), mdd=e["mdd20"].median(),
               first=str(e["day"].min()))
    row["verdict"] = verdict(n, rate, exp, p, halves[0], halves[1])
    return row, ev_rows


def main():
    import yfinance as yf
    bars = load_bars()
    idx = {}
    for t in ("SPY", "^VIX", "^KS11"):
        d = yf.download(t, start="2003-01-01", auto_adjust=False, progress=False, multi_level_index=False)
        idx[t] = d["Close"].dropna()
    reg_us = regime_series(idx["SPY"], idx["^VIX"])
    reg_kr = regime_series(idx["^KS11"])
    shock = shock_series(idx["^VIX"])
    broker = pickle.load(open(RISK / "broker_us.pkl", "rb")) if (RISK / "broker_us.pkl").exists() else {}
    sec = pickle.load(open(RISK / "sec_rev.pkl", "rb")) if (RISK / "sec_rev.pkl").exists() else {}
    dart = pickle.load(open(RISK / "dart_rev.pkl", "rb")) if (RISK / "dart_rev.pkl").exists() else {}

    def turn_on(series, index):
        s = series.reindex(index).ffill().fillna(False).astype(bool).values
        prev = np.r_[False, s[:-1]]
        return s & ~prev

    def first_day(days):
        return pd.Timestamp(min(days)) if days else None

    since_by = {("us", "F4"): {s: first_day(list(_naive(broker[s].reset_index().iloc[:, 0]))) for s in broker if broker[s] is not None and len(broker[s])},
                ("us", "F5"): {s: first_day([pd.Timestamp(x["filed"]) for rows_ in sec[s].values() for x in rows_]) + pd.Timedelta(days=400) for s in sec if sec[s]},
                ("kr", "F5"): {s: first_day([pd.Timestamp(x["rcept"]) for x in (dart[s] or {}).values() if x and x.get("rcept")]) + pd.Timedelta(days=400)
                               for s in dart if any(x and x.get("rcept") for x in (dart[s] or {}).values())}}
    rows, evs, missing = [], [], []
    for mk in ("us", "kr"):
        st = bars[mk]
        res = {s: fwd(df["close"]) for s, df in st.items()}
        facs = {"F1 평소 범위 밖 하락": {s: f1(df) for s, df in st.items()},
                "F2 거래량 2배 + 하락": {s: f2(df) for s, df in st.items()},
                "F3 증시 분위기 조정장으로 바뀜": {s: turn_on(reg_us if mk == "us" else reg_kr, df.index) for s, df in st.items()}}
        if mk == "us":
            facs["F3' 시장 충격 국면"] = {s: turn_on(shock, df.index) for s, df in st.items()}
            if broker:
                facs["F4 증권사 목표가 · 등급 하향"] = {s: to_days(df.index, broker_days(broker.get(s))) for s, df in st.items() if s in broker}
            else:
                missing.append("F4 미국(목표가 이력 없음)")
            if sec:
                facs["F5 매출 1년 전보다 줄어든 실적 제출"] = {s: to_days(df.index, sec_rev_days(sec[s])) for s, df in st.items() if s in sec and sec[s]}
            else:
                missing.append("F5 미국(SEC 매출 이력 없음)")
        else:
            if dart:
                facs["F5 매출 1년 전보다 줄어든 실적 제출"] = {s: to_days(df.index, dart_rev_days(dart.get(s))) for s, df in st.items() if s in dart}
            else:
                missing.append("F5 한국(DART 매출 이력 없음)")
        for name, on in facs.items():
            row, ev = run_factor(name, "미국" if mk == "us" else "한국", st, on, res, since_by.get((mk, name[:2])))
            if row:
                rows.append(row)
                evs += ev
                print(f"{row['market']} {name}: 사건 {row['n']} · {row['rate']:.1%} vs {row['exp']:.1%} · p {row['p']:.3f} · {row['verdict']}")
        # 시장 줄 — 지수 자신
        c = idx["SPY" if mk == "us" else "^KS11"]
        r = fwd(c)
        for name, ser in [("F3 지수 자신", reg_us if mk == "us" else reg_kr)] + ([("F3' 지수 자신", shock)] if mk == "us" else []):
            on = turn_on(ser, c.index)
            ok = ~np.isnan(r[:, 0])
            ok[:260] = False
            ev = episodes(on & ok)
            rows.append(dict(factor=name, market="미국 S&P 500(SPY)" if mk == "us" else "한국 코스피", stocks=1, n=len(ev), rate=np.nanmean(r[ev, 0]) if len(ev) else float("nan"),
                             exp=np.nanmean(r[ok & ~on, 0]), ratio=float("nan"), p=float("nan"), a=None, b=None, n_a=0, n_b=0,
                             hit5=np.nanmean(r[ev, 1]) if len(ev) else float("nan"), hit60=np.nanmean(r[ev, 2]) if len(ev) else float("nan"),
                             up10=np.nanmean(r[ev, 3]) if len(ev) else float("nan"), pos20=np.nanmean(r[ev, 4]) if len(ev) else float("nan"),
                             mdd=np.nanmedian(r[ev, 5]) if len(ev) else float("nan"), first="", verdict="n번 중 m번만"))
            rows[-1]["ratio"] = rows[-1]["rate"] / rows[-1]["exp"] if rows[-1]["exp"] else float("nan")

    RES.mkdir(exist_ok=True)
    pd.DataFrame(evs).to_csv(RES / "stock_risk_events.csv", index=False, encoding="utf-8-sig")
    f = lambda x: "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.1%}"  # noqa: E731
    g = lambda x: "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.2f}"  # noqa: E731
    lines = ["# 종목 위험 인자 검증 결과", "",
             f"종목 수 = 미국 {len(bars['us'])} · 한국 {len(bars['kr'])}(상장 뒤 {BURN + H + 260}거래일 미만은 뺌). 아무 날 {N_PLACEBO}번.", "",
             "| 인자 | 시장 | 종목 | 사건(앞 · 뒤) | 20일 안 −10% | 꺼진 날 | 배 | p | 앞 · 뒤 배 | 판정 | −5% | 60일 −10% | 반대: +10% | 20일 뒤 플러스 | 낙폭 중앙값 | 첫 사건 |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['factor']} | {r['market']} | {r['stocks']} | {r['n']} ({r['n_a']} · {r['n_b']}) | {f(r['rate'])} | {f(r['exp'])} | {g(r['ratio'])} | "
                     f"{'-' if math.isnan(r['p']) else f'{r['p']:.3f}'} | {g(r['a'])} · {g(r['b'])} | {r['verdict']} | {f(r['hit5'])} | {f(r['hit60'])} | "
                     f"{f(r['up10'])} | {f(r['pos20'])} | {f(r['mdd'])} | {r['first']} |")
    if missing:
        lines += ["", "안 셈: " + " · ".join(missing)]
    (RES / "stock_risk_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
