"""`오늘의 특별한 변화` — 영역이 한 달에 몇 번 보이나(변화가 없는 날은 영역을 숨긴다). 한국 · 미국 전 종목.

    python experiments/stock-today/mock_stock_today.py fetch     → 판정 기록 받기(먼저)
    python experiments/stock-today/count_special.py               → 시장별 한 달 평균

특별한 줄 = mock_stock_today.talk 와 같은 기준 — 주가 쪽(평소 하루 움직임의 2배 · 거래량 2배 · 5거래일 연속 · 1년 최고가 구간이 바뀐 날 · 최고가를 새로 쓴 날)
+ 카드 답이 어제와 달라진 것(판정 기록). 실적 일정 줄은 페이지 글에서만 나와 세지 않는다.
주가 쪽 = 최근 6개월(125거래일) 일봉으로, 카드 답 = 기록이 있는 달(2026-11)만. 금요일 주 결산 · 달 결산은 따로 센다.
"""
import collections
import json
import os
import sys

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mock_stock_today as M  # noqa: E402

HALF, MONTH = 125, "2026-11"


def bar_flags(c, hi, v, zs, i):
    f = []
    if abs(zs[i]) >= 2:
        f.append("평소 범위 밖")
    av = sum(v[i - 20:i]) / 20
    if av and v[i] >= M.VOL_X * av:
        f.append("거래량")
    run, up = 1, c[i] > c[i - 1]
    while c[i - run] != c[i - run - 1] and (c[i - run] > c[i - run - 1]) == up:
        run += 1
    if run >= M.RUN_N and c[i] != c[i - 1]:
        f.append("연속")
    p0 = max(hi[i - 252:i])
    if M.zone_of(c[i] / max(hi[i - 251:i + 1]) - 1) != M.zone_of(c[i - 1] / p0 - 1):
        f.append("최고가 구간")
    if hi[i] >= p0:
        f.append("최고가")
    return f


def market(mk):
    by = collections.defaultdict(lambda: collections.defaultdict(dict))
    for line in open(os.path.join(M.RISK, f"verdicts_{mk}.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r.get("sym") and r.get("label") and r.get("state"):
            by[r["sym"]][r["as_of"]][r["label"]] = (r["state"], r.get("direction") or 0)
    syms = sorted(s for s in by if len(by[s]) >= 15)
    print(f"[{mk}] {len(syms)}종목 일봉 받는 중…", flush=True)
    d = yf.download(syms, start="2025-04-01", end="2026-12-05", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    bar_m, nov_bar, nov_card, nov_any, nov_days, label_n, label_days = [], [], [], [], [], collections.Counter(), 0
    for s in syms:
        if s not in d.columns.get_level_values(0):
            continue
        b = d[s].dropna(subset=["Close"])
        if len(b) < 300:
            continue
        days = [x.strftime("%Y-%m-%d") for x in pd.to_datetime(b.index)]
        c, hi, v = list(b["Close"]), list(b["High"]), [float(x) for x in b["Volume"]]
        zs = M.zscores(c)
        n = len(c)
        bar_m.append(sum(1 for i in range(n - HALF, n) if bar_flags(c, hi, v, zs, i)) / HALF * 21)   # 한 달 = 21거래일로 환산
        rec, rk = by[s], sorted(by[s])
        nb = nc = na = nd = 0
        for i in range(n - HALF, n):
            if days[i][:7] != MONTH:
                continue
            nd += 1
            bf = bool(bar_flags(c, hi, v, zs, i))
            j = rk.index(days[i]) if days[i] in rec else -1
            ch = M.moved(rec[rk[j - 1]], rec[days[i]]) if j > 0 else []
            for k, _, _ in ch:
                label_n[k] += 1
            label_days += j > 0
            nb += bf
            nc += bool(ch)
            na += bf or bool(ch)
        nov_bar.append(nb), nov_card.append(nc), nov_any.append(na), nov_days.append(nd)
    avg = lambda x: sum(x) / len(x)  # noqa: E731
    print(f"\n== {'한국' if mk == 'kr' else '미국'} {len(bar_m)}종목")
    print(f"  주가 쪽만, 6개월 평균        : 한 달 {avg(bar_m):.1f}번 (21거래일 중)")
    print(f"  {MONTH} 거래일              : {avg(nov_days):.0f}일")
    print(f"  {MONTH} 주가 쪽만            : {avg(nov_bar):.1f}번")
    print(f"  {MONTH} 카드 답 달라진 날     : {avg(nov_card):.1f}번")
    print(f"  {MONTH} 둘 중 하나라도 = 영역 보임 : {avg(nov_any):.1f}번  (종목별 최소 {min(nov_any)} · 최대 {max(nov_any)})")
    print("  카드별 달라진 비율(기록 있는 종목 · 날 기준):")
    for k, x in label_n.most_common(15):
        print(f"    {k:<22} {x / label_days * 100:5.1f}%")


if __name__ == "__main__":
    for mk in sys.argv[1:] or ("kr", "us"):
        market(mk)
