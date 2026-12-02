"""업종 묶음을 움직임으로 다섯 역할에 나누고, 역할이 이어지는지 · 하락 때 순서가 되풀이됐는지 센다.

    python experiments/war-map/roles_check.py us
    python experiments/war-map/roles_check.py kr

자료: data/store/character/bars_{us,kr}.pkl (experiments/stock-character/check_stage1.py 가 받은 일봉, 새 수집 없음)
묶음: experiments/ref/{us,kr}_industry_fix.json 의 card
"""
import io
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
WIN = 120          # 재는 창(거래일)
MIN_DAYS = 100     # 창 안에 값이 이만큼 있어야 잰다
ROLES = ["후방 보급", "연구소 · 신무기", "돌격대", "격전지", "주력 부대"]
CUT, REBOUND = -0.10, 0.20


def load(mkt):
    bars = pickle.load(open(os.path.join(ROOT, "data", "store", "character", f"bars_{mkt}.pkl"), "rb"))
    close = pd.DataFrame({k: d["close"] for k, d in bars.items()}).sort_index()
    close = close.where(close > 0)
    ret = close.pct_change(fill_method=None)
    ret = ret.where(ret.abs() < 0.5)
    idx = "^GSPC" if mkt == "us" else "^KS11"
    fix = json.load(open(os.path.join(ROOT, "experiments", "ref", f"{mkt}_industry_fix.json"), encoding="utf-8"))
    groups = {}
    for sym, v in fix["card"].items():
        g = v.get("group")
        if not g:
            continue
        if mkt == "us":
            key = sym.replace(".", "-")
        else:
            key = next((sym + s for s in (".KS", ".KQ") if sym + s in ret.columns), None)
        if key not in ret.columns:
            continue
        for name in (g if isinstance(g, list) else [g]):
            groups.setdefault(name, []).append(key)
    gret = pd.DataFrame({g: ret[m].mean(axis=1) for g, m in groups.items()})
    return close[idx].dropna(), ret[idx], gret, {g: len(m) for g, m in groups.items()}


def measure(g, ix):
    """창 하나의 값 넷. g · ix = 같은 날짜의 하루 수익률."""
    ok = g.notna() & ix.notna()
    g, ix = g[ok], ix[ok]
    if len(g) < MIN_DAYS:
        return None
    big = ix.abs() >= ix.abs().quantile(0.9)
    mult = (g[big] * ix[big]).sum() / (ix[big] ** 2).sum()
    path = g.abs().sum()
    return {"폭": g.abs().median(), "배율": mult, "상관": g.corr(ix),
            "왔다갔다": abs((1 + g).prod() - 1) / path if path else np.nan}


def assign(tab):
    """tab = 묶음 × 값 넷. 순위 3등분으로 역할."""
    r = tab.rank(pct=True)
    lo, hi = 1 / 3, 2 / 3
    out = {}
    for g in tab.index:
        if r.at[g, "폭"] <= lo and r.at[g, "배율"] <= lo:
            out[g] = ROLES[0]
        elif r.at[g, "폭"] > hi and r.at[g, "상관"] <= lo:
            out[g] = ROLES[1]
        elif r.at[g, "폭"] > hi and r.at[g, "배율"] > hi:
            out[g] = ROLES[2]
        elif r.at[g, "왔다갔다"] <= lo:
            out[g] = ROLES[3]
        else:
            out[g] = ROLES[4]
    return pd.Series(out)


def roles_at(gret, iret, pos):
    """pos = 날짜 자리(그날까지의 지난 WIN 일)."""
    w = slice(pos - WIN + 1, pos + 1)
    rows = {}
    for g in gret.columns:
        m = measure(gret[g].iloc[w], iret.iloc[w])
        if m:
            rows[g] = m
    tab = pd.DataFrame(rows).T
    return tab, assign(tab)


def drawdowns(c):
    v, n = c.values, len(c)
    rows, peak_i, i = [], 0, 0
    while i < n:
        if v[i] > v[peak_i]:
            peak_i = i
        if v[i] > v[peak_i] * (1 + CUT):
            i += 1
            continue
        t, j, end = i, i + 1, "진행 중"
        while j < n:
            if v[j] < v[t]:
                t = j
            if v[j] >= v[peak_i]:
                end = "회복"
                break
            if v[j] >= v[t] * (1 + REBOUND):
                end = "반등 +20%"
                break
            j += 1
        rows.append({"peak": peak_i, "trough": t, "end": end, "depth": v[t] / v[peak_i] - 1})
        if j >= n:
            break
        peak_i = i = j
    return rows


def main(mkt):
    close, iret_all, gret_all, size = load(mkt)
    days = close.index
    gret, iret = gret_all.reindex(days), iret_all.reindex(days)
    n = len(days)
    print(f"== {mkt} · 묶음 {gret.shape[1]}개 · {days[0].date()} ~ {days[-1].date()} · 종목 3개 미만 묶음 {sum(v < 3 for v in size.values())}개")

    # Q1 역할이 이어지나
    marks = list(range(n - 1, WIN, -WIN))[::-1]
    hist = {p: roles_at(gret, iret, p)[1] for p in marks}
    for label, keep in (("모든 묶음", None), ("종목 3개 이상 묶음만", [g for g, v in size.items() if v >= 3])):
        same = tot = 0
        chance = []
        per = {r: [0, 0] for r in ROLES}
        for a, b in zip(marks, marks[1:]):
            ra, rb = hist[a], hist[b]
            common = ra.index.intersection(rb.index)
            if keep is not None:
                common = common.intersection(keep)
            ra, rb = ra[common], rb[common]
            same += (ra == rb).sum()
            tot += len(common)
            pa, pb = ra.value_counts(normalize=True), rb.value_counts(normalize=True)
            chance.append(sum(pa.get(r, 0) * pb.get(r, 0) for r in ROLES))
            for r in ROLES:
                per[r][0] += ((ra == r) & (rb == r)).sum()
                per[r][1] += (ra == r).sum()
        print(f"\n[Q1 · {label}] 창 {len(marks)}개 · 다음 창에서도 같은 역할 {same}/{tot} = {same / tot:.1%} · 우연이면 {np.mean(chance):.1%}")
        for r in ROLES:
            a, b = per[r]
            print(f"   {r}: {a}/{b} = {a / b:.1%}" if b else f"   {r}: 0")

    # Q2 하락 때 순서
    lvl = (1 + gret.fillna(0)).cumprod().where(gret.notna())
    ev_rows = []
    print("\n[Q2] 하락 사건마다 역할별 중앙값 — 앞섬(거래일, 음수 = 지수 고점보다 먼저 고점) · 고점→바닥 · 바닥 뒤 20일 · 60일")
    for e in drawdowns(close):
        p, t = e["peak"], e["trough"]
        if p < WIN + 60:
            continue
        _, role = roles_at(gret, iret, p)
        seg = lvl.iloc[p - 60:min(p + 61, n)]
        lead = seg.apply(lambda s: s.values.argmax() - 60 if s.notna().sum() > 60 else np.nan)
        fall = lvl.iloc[t] / lvl.iloc[p] - 1
        r20 = lvl.iloc[min(t + 20, n - 1)] / lvl.iloc[t] - 1 if t + 20 < n else pd.Series(np.nan, index=lvl.columns)
        r60 = lvl.iloc[min(t + 60, n - 1)] / lvl.iloc[t] - 1 if t + 60 < n else pd.Series(np.nan, index=lvl.columns)
        df = pd.DataFrame({"role": role, "lead": lead, "fall": fall, "r20": r20, "r60": r60}).dropna(subset=["role"])
        med = df.groupby("role")[["lead", "fall", "r20", "r60"]].median().reindex(ROLES)
        cnt = df["role"].value_counts().reindex(ROLES).fillna(0).astype(int)
        print(f"\n  고점 {days[p].date()} → 바닥 {days[t].date()} · 지수 {e['depth']:+.1%} · {e['end']}")
        for r in ROLES:
            m = med.loc[r]
            print(f"   {r:9s} n={cnt[r]:2d}  앞섬 {m['lead']:+5.0f}  하락 {m['fall']:+7.1%}  +20일 {m['r20']:+7.1%}  +60일 {m['r60']:+7.1%}")
        med["event"] = str(days[p].date())
        ev_rows.append(med)

    def tally(col, a, b, less):
        """역할 a 가 b 보다 (less 면 작다 · 아니면 크다) 인 사건 수."""
        hit = tot = 0
        for m in ev_rows:
            x, y = m.at[a, col], m.at[b, col]
            if pd.isna(x) or pd.isna(y):
                continue
            tot += 1
            hit += (x < y) if less else (x > y)
        return f"{tot}번 중 {hit}번"

    print("\n[Q2 요약]")
    print("  돌격대가 주력 부대보다 깊게 빠짐:", tally("fall", "돌격대", "주력 부대", True))
    print("  돌격대가 후방 보급보다 깊게 빠짐:", tally("fall", "돌격대", "후방 보급", True))
    print("  후방 보급이 주력 부대보다 덜 빠짐:", tally("fall", "후방 보급", "주력 부대", False))
    print("  연구소가 주력 부대보다 깊게 빠짐:", tally("fall", "연구소 · 신무기", "주력 부대", True))
    print("  격전지가 주력 부대보다 깊게 빠짐:", tally("fall", "격전지", "주력 부대", True))
    print("  돌격대가 주력 부대보다 먼저 고점:", tally("lead", "돌격대", "주력 부대", True))
    print("  돌격대가 후방 보급보다 먼저 고점:", tally("lead", "돌격대", "후방 보급", True))
    print("  후방 보급이 주력 부대보다 늦게 고점:", tally("lead", "후방 보급", "주력 부대", False))
    print("  바닥 뒤 20일 돌격대가 주력 부대보다 더 상승:", tally("r20", "돌격대", "주력 부대", False))
    print("  바닥 뒤 60일 돌격대가 주력 부대보다 더 상승:", tally("r60", "돌격대", "주력 부대", False))
    print("  바닥 뒤 60일 돌격대가 후방 보급보다 더 상승:", tally("r60", "돌격대", "후방 보급", False))
    print("  바닥 뒤 60일 후방 보급이 주력 부대보다 덜 상승:", tally("r60", "후방 보급", "주력 부대", True))

    # 지금 자리
    tab, role = roles_at(gret, iret, n - 1)
    print(f"\n[지금 · {days[-1].date()} 까지 {WIN}일] 역할별 묶음(종목 수)")
    for r in ROLES:
        gs = sorted(role[role == r].index, key=lambda g: -size[g])
        print(f"  {r} {len(gs)}: " + " · ".join(f"{g}({size[g]})" for g in gs))

    if mkt == "us":
        extra(gret, iret, days)


def extra(gret, iret, days):
    """양자 · 우주 — 정식 종목 2년치에만 있어 참고로 따로 잰다."""
    path = os.path.join(ROOT, "experiments", "stock-radar", "data", "snapshot.json")
    if not os.path.exists(path):
        return
    bars = json.load(open(path, encoding="utf-8"))["bars"]
    packs = {"양자 컴퓨터": ["IONQ", "RGTI", "QBTS", "QUBT"], "우주": ["RKLB", "ASTS"]}
    rets = {}
    for name, syms in packs.items():
        cols = {}
        for s in syms:
            if s in bars:
                d = pd.DataFrame(bars[s])
                c = pd.Series(d["adj"].fillna(d["close"]).values, index=pd.to_datetime(d["day"]))
                cols[s] = c.pct_change()
        rets[name] = pd.DataFrame(cols).mean(axis=1)
    end = min(max(r.index.max() for r in rets.values()), days[-1])
    pos = days.get_indexer([end], method="ffill")[0]
    w = slice(pos - WIN + 1, pos + 1)
    g2 = gret.iloc[w].copy()
    for name, r in rets.items():
        g2[name] = r.reindex(g2.index)
    rows = {g: m for g in g2.columns if (m := measure(g2[g], iret.iloc[w]))}
    tab = pd.DataFrame(rows).T
    role, rk = assign(tab), tab.rank(pct=True)
    print(f"\n[양자 · 우주 참고 · {days[pos].date()} 까지 {WIN}일, 미국 묶음들 사이의 자리]")
    for name in packs:
        if name in tab.index:
            v, k = tab.loc[name], rk.loc[name]
            print(f"  {name}: 역할 {role[name]} · 폭 {v['폭']:.2%}(순위 {k['폭']:.0%}) · 배율 {v['배율']:.2f}({k['배율']:.0%}) · 상관 {v['상관']:.2f}({k['상관']:.0%}) · 왔다갔다 {v['왔다갔다']:.3f}({k['왔다갔다']:.0%})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "us")
