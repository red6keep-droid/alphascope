"""미래 일기 1편 산타 랠리 — 같은 구간의 미국 업종 ETF 9개 · 러셀 2000 · 코스닥(1999 ~), 기준 지수 대비.
사용: python -X utf8 santa_sectors.py
"""
import yfinance as yf, pandas as pd, numpy as np
syms = {"S&P 500": "^GSPC", "러셀 2000(소형주)": "IWM", "기술": "XLK", "금융": "XLF", "에너지": "XLE", "헬스케어": "XLV", "산업재": "XLI",
        "경기소비재": "XLY", "필수소비재": "XLP", "유틸리티": "XLU", "소재": "XLB", "코스피": "^KS11", "코스닥": "^KQ11"}
px = yf.download(list(syms.values()), start="1998-01-01", interval="1d", auto_adjust=True, progress=False, threads=False)["Close"]
px.index = pd.to_datetime(px.index)

def santa(c, y):
    c = c.dropna()
    dec = c[(c.index.year == y) & (c.index.month == 12)]
    jan = c[(c.index.year == y + 1) & (c.index.month == 1)]
    if len(dec) < 6 or len(jan) < 2: return None
    return float(jan.iloc[1] / dec.iloc[-6] - 1) * 100

rows = []
for name, sym in syms.items():
    c = px[sym]
    base = px["^GSPC"] if sym not in ("^KS11", "^KQ11") else px["^KS11"]
    vals = []; rel = []
    for y in range(1999, 2026):
        r = santa(c, y); b = santa(base, y)
        if r is None or b is None: continue
        vals.append(r); rel.append(r - b)
    vals = np.array(vals); rel = np.array(rel)
    rows.append((name, len(vals), int((vals > 0).sum()), round(float(np.median(vals)), 2), int((rel > 0).sum()), round(float(np.median(rel)), 2)))
df = pd.DataFrame(rows, columns=["이름", "해 수", "오른 해", "중앙값%", "기준 지수보다 나은 해", "기준 대비 중앙값%p"])
print(df.to_string(index=False))
