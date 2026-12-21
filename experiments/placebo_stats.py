"""플라시보 검정 공용 계산 — 신호 4분위 차이 · 신호를 통째로 밀어 본 p 값 · 앞으로 h 기간 합 · 여러 번 시험 보정(BH q 값) · 바구니 초과수익.

부르는 곳: kr-stocks/validate_daily · validate_indicators · validate_bsi · validate_gap, stock-radar/validate_industry_us, stock-quick/kr_us_links.
같은 씨앗(random.Random)과 같은 입력이면 옛 다섯 벌과 같은 값을 낸다(12-21 대조).
"""
import numpy as np
import pandas as pd


def fwd_sum(s, h):
    """t 이후 h 기간 누적(단순 합). t 값은 넣지 않는다 — 다음 칸부터 h 칸."""
    return s[::-1].rolling(h).sum()[::-1].shift(-1)


def quart_spread(sig, f, min_n=0):
    """신호 위 4분위(≥ 75%) 날의 f 평균 − 아래 4분위(≤ 25%) 날의 f 평균 → (값, 표본 수). 표본이 min_n 보다 적으면 (None, 표본 수)."""
    d = pd.concat([sig, f], axis=1, keys=["s", "f"]).dropna()
    if len(d) < min_n:
        return None, len(d)
    q1, q3 = d["s"].quantile(0.25), d["s"].quantile(0.75)
    return float(d.loc[d["s"] >= q3, "f"].mean() - d.loc[d["s"] <= q1, "f"].mean()), len(d)


def placebo_p(sig, f, actual, rng, n_draw, margin, small_n=0, min_n=0):
    """신호를 통째로 k 칸 밀어(순환) 4분위 차이를 n_draw 번 다시 잰다 — |밀어 본 값| ≥ |actual| 인 비율(+1 보정).
    k = margin ~ 길이−margin. 신호 길이가 small_n 이하면 k = 1 ~ 길이−1. rng = random.Random."""
    v = sig.dropna()
    n, hits = len(v), 0
    for _ in range(n_draw):
        k = rng.randint(margin, n - margin) if n > small_n else rng.randint(1, n - 1)
        sp, _ = quart_spread(pd.Series(np.roll(v.values, k), index=v.index), f, min_n)
        if sp is not None and abs(sp) >= abs(actual):
            hits += 1
    return (hits + 1) / (n_draw + 1)


def bh_q(pvals):
    """Benjamini–Hochberg q 값 — pvals 와 같은 순서로."""
    n = len(pvals)
    order = sorted(range(n), key=lambda i: pvals[i])
    q = [0.0] * n
    prev = 1.0
    for rank, i in reversed(list(enumerate(order, 1))):
        prev = min(prev, pvals[i] * n / rank)
        q[i] = prev
    return q


def basket_excess(px, members, bench):
    """종가 표 px 에서 members 동일가중 수익 − bench 수익(%). 그 칸에 이력이 있는 종목만 평균, px 에 없는 종목은 뺀다."""
    r = px.pct_change(fill_method=None)
    basket = r[[m for m in members if m in r]].mean(axis=1, skipna=True)
    return ((basket - r[bench]) * 100).dropna()
