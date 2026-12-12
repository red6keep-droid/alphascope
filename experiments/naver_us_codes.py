"""미국 종목 · ETF → 네이버 증권 해외 종목 코드 표 (experiments/naver_us_codes.json).

    python experiments/naver_us_codes.py      # 종목 · ETF 명단이 바뀌면 다시 돌린다

네이버 해외 종목 주소 = m.stock.naver.com/worldstock/stock/{코드}/total. 코드 = 로이터 꼴 —
나스닥 `AAPL.O` · 뉴욕 · 아멕스 `KO` · `SPY` · 일부 뉴욕 · 아카 `ORCL.K` · `SCHD.K` · B주 `BRKb`. 거래소를 우리 자료에서 가르지 않고 네이버 기본 정보(api.stock.naver.com/stock/{코드}/basic)에
후보를 차례로 물어 처음 맞는 것을 적는다. 페이지를 만들 때는 이 표만 읽는다(새 호출 0). 표에 없으면 링크를 달지 않는다.
"""
import io
import json
import os
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "naver_us_codes.json")
sys.path.insert(0, os.path.join(HERE, "stock-radar"))
sys.path.insert(0, HERE)


def tries(sym):
    s = sym.replace(".", "-")
    if "-" in s:   # BRK-B → BRKb
        a, b = s.split("-", 1)
        return [a + b.lower(), a + b.lower() + ".O"]
    return [s + ".O", s, s + ".K"]


def ask(code):
    try:
        r = requests.get(f"https://api.stock.naver.com/stock/{code}/basic", headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        return r.ok and r.json().get("reutersCode") == code
    except Exception:  # noqa: BLE001
        return False


def main():
    import universe
    import etf_universe
    syms = list(dict.fromkeys([c[0] for c in universe.CANDIDATES] + list(etf_universe.US_SYMS)))
    table, miss = {}, []
    for s in syms:
        for c in tries(s):
            if ask(c):
                table[s] = c
                break
            time.sleep(0.2)
        else:
            miss.append(s)
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(json.dumps(table, ensure_ascii=False, indent=0, sort_keys=True) + "\n")
    print(f"{OUT} — {len(table)}/{len(syms)}개", "· 못 찾음 " + " ".join(miss) if miss else "")


if __name__ == "__main__":
    main()
