"""전망 시나리오 — 과거 기록(`지난 10년 10번 중 n번`)을 폭 단계 여덟 칸으로 계산해 rates_wide.json 에 쓴다.

    .venv/bin/python experiments/my-forecast/build_rates.py

정의(기획 3절 27 · 31번 그대로): 일봉 종가(분할 · 배당 반영) 최근 10년, 날마다 그날 종가를 기준으로 뒤 n거래일(20 · 40 · 60) 안에
종가가 한 번이라도 그 폭에 닿은 날의 비율 → 10번 중 n번(반올림).
폭 단계 = 3 · 5 · 7 · 10 · 15 · 20 · 30 · 50%. 대상마다 흔한 폭은 선택지에서 빼고(PICK_MAX 번 이하만) 그 위 단계를 보여 주려고 넓혔다.
묶음(ETF 없는 한국 분야)은 구성 종목 일봉이 따로 필요해 여기서 계산하지 않는다 — industries.json 의 네 칸(3 · 5 · 10 · 20) 그대로 쓴다.
"""
import json
import os

import numpy as np
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = (3, 5, 7, 10, 15, 20, 30, 50)
DAYS = (20, 40, 60)
YEARS_BARS = 2520
SYMS = {"S&P 500": "^GSPC", "나스닥": "^IXIC", "코스피": "^KS11", "코스닥": "^KQ11",
        "삼성전자": "005930.KS", "SK하이닉스": "000660.KS", "엔비디아": "NVDA", "테슬라": "TSLA", "애플": "AAPL",
        "네패스": "033640.KQ", "태웅": "044490.KQ"}
KR_ETF = {"KODEX 반도체": "091160.KS", "KODEX 은행": "091170.KS", "KODEX 자동차": "091180.KS", "KODEX 에너지화학": "117460.KS", "KODEX 2차전지산업": "305720.KS"}


def rates(sym):
    d = yf.download(sym, period="11y", auto_adjust=True, progress=False)
    a = np.asarray(d["Close"]).reshape(-1)
    a = a[~np.isnan(a)][-(YEARS_BARS + max(DAYS)):]
    out = {}
    for days in DAYS:
        n = len(a) - days
        if n < 250:
            return None
        base = a[:n]
        win = np.lib.stride_tricks.sliding_window_view(a[1:], days)[:n]
        up, dn = win.max(1) / base - 1, win.min(1) / base - 1
        for p in STEPS:
            out[f"u{p}_{days}"] = int(round(float((up >= p / 100).mean()) * 10))
            out[f"d{p}_{days}"] = int(round(float((dn <= -p / 100).mean()) * 10))
    return out


def main():
    res = {}
    for name, sym in SYMS.items():
        res[name] = rates(sym)
    for x in json.load(open(os.path.join(HERE, "industries.json"), encoding="utf-8")):
        alt = x.get("alt") or ""
        sym = KR_ETF.get(alt) or (alt if x["m"] == "us" and alt else None)
        if sym:
            res[("미국 " if x["m"] == "us" else "한국 ") + x["name"]] = rates(sym)
    res = {k: v for k, v in res.items() if v}
    json.dump({"steps": STEPS, "r": res}, open(os.path.join(HERE, "rates_wide.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"[rates] {len(res)}개 대상 · 폭 {len(STEPS)}칸")


if __name__ == "__main__":
    main()
