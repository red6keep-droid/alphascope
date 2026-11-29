"""증시 전망 판정 뒤 기록의 비교 대상 — 지수 자체 전망(S&P 500 · 코스피)용 평소 분포표 (개선 6-24, 비공개 기획/사이트-개선-방안.md 7-2).

지수의 1990년부터(상장이 늦으면 그때부터) 전체 거래일에서 n거래일(1 ~ 20) 움직임의 가운데 절반(아래 4분의 1 · 위 4분의 1)과 셈한 번 수.
종목 · 업종 전망은 같은 기간 시장 지수 실제 움직임과 견주므로 이 표를 쓰지 않는다(헌법 제1조 6항).
분포는 거의 바뀌지 않아 손으로 가끔(석 달에 한 번) 다시 만든다 — 정기 실행의 새 수집이 아니다. AI 0.
    python experiments/issue_store/after_verdict_ref.py      # → ref/after_verdict_ref.json
"""
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ref", "after_verdict_ref.json")
SYMS = {"^GSPC": "S&P 500", "^KS11": "코스피"}
MAX_N = 20


def build():
    import yfinance as yf
    out = {"made": dt.date.today().isoformat(), "max_n": MAX_N, "syms": {}}
    for sym, name in SYMS.items():
        c = yf.download(sym, start="1990-01-01", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
        c = c[c > 0]
        rows = {}
        for n in range(1, MAX_N + 1):
            r = sorted(float((c.iloc[i + n] / c.iloc[i] - 1) * 100) for i in range(len(c) - n))
            q = lambda p: round(r[int(p * (len(r) - 1))], 2)  # noqa: E731
            rows[str(n)] = [q(0.25), q(0.75), len(r)]
        out["syms"][sym] = {"name": name, "from": str(c.index[0].date()), "to": str(c.index[-1].date()), "n": rows}
        print(f"[after-ref] {name} {c.index[0].date()} ~ {c.index[-1].date()} · 1거래일 {rows['1']} · 20거래일 {rows['20']}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return OUT


if __name__ == "__main__":
    print(build())
