"""`10번 중 n번` 표 — 대상마다 지난 10년에 그 폭 · 기간 · 방향이 10번 중 몇 번이었나 (전망을 적는 화면이 읽는다 · AI 0).

    python experiments/my-forecast/n10_table.py --data DIR --prev DIR --market kr|us|all [--bars DIR] [--force]

--data = 간단 종목 파일 폴더(<DIR>/kr · <DIR>/us — 표를 <DIR>/<시장>/_n10.json 에 쓴다) · --prev = 지난번 올린 폴더 · --bars = 시험용 10년 일봉 폴더(없으면 야후)
달에 한 번만 다시 센다 — 지난 표의 달이 이번 달이면 그대로 옮긴다(야후 0). 10년 기록이라 한 달 사이에 값이 거의 바뀌지 않는다.
대상 = 그 시장 목록(_lists.json)의 종목 + 지수 둘 + 업종(sectors.py — ETF 는 그 종가 · 묶음은 구성 종목의 같은 비중 평균). 업종 이름과 묶음 구성은 `sectors` 칸에 같이 싣는다
(판정 실행이 전망을 받을 때 이 구성을 그 전망에 고정한다).
표 한 줄 = 48글자: 기간 20 · 40 · 60거래일마다 [상승 폭 8단계, 하락 폭 8단계] 순서로 0 ~ 9 · x(= 10).
세는 법은 판정 실행이 전망에 붙이는 값(readers_fc.n10)과 같다 — 날마다 그 뒤 n거래일 안에 종가가 한 번이라도 그 폭에 닿은 날의 비율.
일봉이 1년(252거래일)에 못 미치는 대상은 싣지 않는다. 이번에 못 받은 대상은 지난 표의 줄을 둔다.
받은 대상이 열에 아홉에 못 미치면 달을 올리지 않아 다음 실행이 다시 센다.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forecast_run as R  # noqa: E402
import sectors as S  # noqa: E402

T = R.T
DAYS = (20, 40, 60)
INDEX = {"kr": ("^KS11", "^KQ11"), "us": ("^GSPC", "^IXIC")}
MIN_BARS = 252
ENOUGH = 0.9
NAME = "_n10.json"
V = 2                   # 표의 꼴 · 대상이 바뀌면 올린다 — 이번 달 표라도 다시 센다


def line(closes):
    """종가 줄 → 48글자. 너무 짧으면 None."""
    c = list(closes)[-R.BARS:]
    if len(c) < MIN_BARS + max(DAYS):
        return None
    out = []
    for days in DAYS:
        hi, lo = R.reach(c, days)
        for p in R.STEPS:
            out.append(int(round(float((hi >= p / 100).mean()) * 10)))
        for p in R.STEPS:
            out.append(int(round(float((lo <= -p / 100).mean()) * 10)))
    return "".join("x" if n == 10 else str(n) for n in out)


def look(table, code, way, pct, days):
    """표에서 한 칸 → 10번 중 n번. 없으면 None."""
    s = ((table or {}).get("rows") or {}).get(code)
    if not s or pct not in table["steps"] or days not in table["days"]:
        return None
    k = len(table["steps"])
    ch = s[table["days"].index(days) * k * 2 + (0 if way == "up" else k) + table["steps"].index(pct)]
    return 10 if ch == "x" else int(ch)


def group_closes(board, hist, mem):
    """묶음 구성 종목의 10년 일봉 → 같은 비중 평균 줄. 절반도 못 받았으면 None."""
    got = [d["close"] for d in (hist.get(R.symbol(board, c)) for c in mem) if d is not None]
    if len(got) < max(S.MIN_MEMBERS, len(mem) / 2):
        return None
    return [p for _, p in S.average([list(c.items()) for c in got])]


def build(board, hist, old, sec, pause=0.0):
    """→ (표, 이번에 센 수, 대상 수). 못 받은 대상은 지난 줄. sec = 업종(sectors.sector_table)."""
    codes = list(dict.fromkeys(list(board.rows) + list(INDEX[board.m]) + [c for c, x in sec.items() if "mem" not in x]))
    rows, got = {}, 0
    for code in codes:
        d = hist.get(R.symbol(board, code))
        if pause and not hist.local:
            time.sleep(pause)
        s = None if d is None else line(d["close"].to_numpy())
        if d is not None:
            got += 1
        if s is None and d is None:
            s = (old.get("rows") or {}).get(code)
        if s:
            rows[code] = s
    for code, x in sec.items():          # 묶음 — 위에서 받은 일봉을 다시 쓴다(야후 0)
        if "mem" in x:
            c = group_closes(board, hist, x["mem"])
            s = (old.get("rows") or {}).get(code) if c is None else line(c)
            if s:
                rows[code] = s
    return rows, got, len(codes)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def run(data, prev, market, bars="", force=False, pause=0.0):
    board = T.Board(data, market)
    out = os.path.join(data, market, NAME)
    old = load(os.path.join(prev, market, NAME)) if prev else {}
    if not board.day:
        return {"market": market, "한 일": "목록 없음"}
    month = board.day[:7]
    if old.get("v") == V and old.get("month") == month and old.get("steps") == list(R.STEPS) and not force:
        if not os.path.exists(out):
            _save(out, old)
        return {"market": market, "한 일": "이번 달 표 그대로", "대상": len(old.get("rows") or {})}
    sec = S.sector_table(market, board.rows)
    rows, got, n = build(board, R.History(board.day, bars), old, sec, pause)
    ok = got >= n * ENOUGH
    if not rows:
        return {"market": market, "한 일": "못 셈", "받음": got, "대상": n}
    _save(out, {"v": V, "d": board.day, "month": month if ok else old.get("month", ""), "steps": list(R.STEPS), "days": list(DAYS),
                "order": "기간마다 [상승 8, 하락 8] · x = 10", "sectors": {c: x for c, x in sec.items() if c in rows}, "rows": rows})
    return {"market": market, "한 일": "다시 셈" if ok else "다시 셈(모자람 — 다음 실행이 다시)", "받음": got, "대상": n, "실은 줄": len(rows), "업종": sum(c in rows for c in sec), "업종 대상": len(sec)}


def _save(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--prev", default="")
    ap.add_argument("--market", default="all", choices=["kr", "us", "all"])
    ap.add_argument("--bars", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    for m in ("kr", "us") if a.market == "all" else (a.market,):
        print("[forecast-n10] " + json.dumps(run(a.data, a.prev, m, a.bars, a.force, pause=0.2), ensure_ascii=False))


if __name__ == "__main__":
    main()
