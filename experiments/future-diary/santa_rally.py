"""미래 일기 1편 산타 랠리 — 30년 분포(S&P 500 · 코스피, 12월 마지막 5거래일 + 1월 첫 2거래일).
사용: python -X utf8 santa_rally.py out.json  (야후 일봉, 결과 표는 stdout)
기획 = 비공개 doc/기획/미래-일기-기획.md 5절 · 초안 = 미래-일기/산타-랠리-2026-초안.md
"""
import yfinance as yf, pandas as pd, numpy as np, json, sys
out = {}
for name, sym in [("S&P 500", "^GSPC"), ("코스피", "^KS11"), ("VIX", "^VIX")]:
    c = yf.download(sym, start="1994-01-01", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
    c.index = pd.to_datetime(c.index)
    out[name] = c
    print(name, c.index[0].date(), c.index[-1].date(), round(float(c.iloc[-1]), 2))

def santa(c, y):
    dec = c[(c.index.year == y) & (c.index.month == 12)]
    jan = c[(c.index.year == y + 1) & (c.index.month == 1)]
    if len(dec) < 5 or len(jan) < 2:
        return None
    start = dec.iloc[-6] if len(dec) >= 6 else dec.iloc[0]  # 마지막 5거래일 전날 종가
    end = jan.iloc[1]
    return float(end / start - 1) * 100

rows = {}
for name in ("S&P 500", "코스피"):
    c = out[name]
    res = []
    for y in range(1996, 2026):
        r = santa(c, y)
        if r is None: continue
        if not len(c[c.index.year == y - 1]) or not len(c[(c.index.year == y) & (c.index.month <= 11)]): continue
        # 그해 1~11월 수익률(11월 말 종가 / 전해 말 종가)
        prev = c[c.index.year == y - 1]
        nov = c[(c.index.year == y) & (c.index.month <= 11)]
        ytd = float(nov.iloc[-1] / prev.iloc[-1] - 1) * 100 if len(prev) and len(nov) else None
        # 12월 전체
        dec = c[(c.index.year == y) & (c.index.month == 12)]
        decr = float(dec.iloc[-1] / nov.iloc[-1] - 1) * 100
        # 다음 해 연간
        ny = c[c.index.year == y + 1]
        nyr = float(ny.iloc[-1] / dec.iloc[-1] - 1) * 100 if len(ny) > 200 else None
        # 1월 전체
        jan = c[(c.index.year == y + 1) & (c.index.month == 1)]
        janr = float(jan.iloc[-1] / dec.iloc[-1] - 1) * 100
        res.append(dict(y=y, santa=r, ytd=ytd, dec=decr, jan=janr, next=nyr))
    df = pd.DataFrame(res)
    rows[name] = df
    s = df.santa
    print("\n==", name, "n=", len(df))
    print(" 산타 구간 오른 해:", int((s > 0).sum()), "/", len(df), " 중앙값 %.2f%%  평균 %.2f%%  최저 %.2f (%d)  최고 %.2f (%d)" % (s.median(), s.mean(), s.min(), df.y[s.idxmin()], s.max(), df.y[s.idxmax()]))
    # 비교 대상: 아무 7거래일 구간
    c = out[name]; c = c[(c.index.year >= 1996) & (c.index.year <= 2025)]
    r7 = (c.shift(-7) / c - 1).dropna() * 100
    print(" 비교: 아무 7거래일 오른 비율 %.0f%%  중앙값 %.2f%%" % ((r7 > 0).mean() * 100, r7.median()))
    # 조건: 11월까지 +15% 넘게 오른 해
    hot = df[df.ytd > 15]
    print(" 11월까지 +15%% 넘은 해 %d개: 산타 오른 해 %d, 중앙값 %.2f%%  해: %s" % (len(hot), int((hot.santa > 0).sum()), hot.santa.median(), list(hot.y)))
    cold = df[df.ytd <= 0]
    print(" 11월까지 내린 해 %d개: 산타 오른 해 %d, 중앙값 %.2f%%" % (len(cold), int((cold.santa > 0).sum()), cold.santa.median() if len(cold) else float('nan')))
    # 속담: 산타 실패 → 다음 해
    f = df[(df.santa <= 0) & df.next.notna()]; g = df[(df.santa > 0) & df.next.notna()]
    print(" 속담 — 산타 실패 %d해: 다음 해 오른 해 %d, 중앙값 %.1f%% | 산타 성공 %d해: 다음 해 오른 해 %d, 중앙값 %.1f%%" % (len(f), int((f.next > 0).sum()), f.next.median(), len(g), int((g.next > 0).sum()), g.next.median()))
    print(" 산타 실패 해:", [(int(a), round(b, 1)) for a, b in zip(f.y, f.next)])
    print(" 12월 전체 오른 해 %d/%d 중앙값 %.2f%%" % (int((df.dec > 0).sum()), len(df), df.dec.median()))
    print(df.round(2).to_string(index=False))

# 지금 자리
for name in ("S&P 500", "코스피"):
    c = out[name]
    prev = c[c.index.year == 2025].iloc[-1]; nov = c[(c.index.year == 2026) & (c.index.month <= 11)].iloc[-1]; last = c.iloc[-1]
    print("\n%s 2026 11월까지 %+.1f%%, 12월 들어 %+.2f%% (%s)" % (name, (nov / prev - 1) * 100, (last / nov - 1) * 100, c.index[-1].date()))
v = out["VIX"]; print("VIX", round(float(v.iloc[-1]), 1), v.index[-1].date(), " 지난 30년 12월 첫 주 VIX 중앙값", round(float(v[(v.index.month == 12) & (v.index.day <= 7) & (v.index.year < 2026)].median()), 1))
json.dump({k: v.round(2).to_dict("records") for k, v in rows.items()}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
