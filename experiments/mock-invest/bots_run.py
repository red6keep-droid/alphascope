"""캐릭터 모의투자 하루 실행 — 한 시장의 오늘 재료로 체결 · 새 주문 · 기록.

    python experiments/mock-invest/bots_run.py --data DIR --state DIR --market kr|us [--rules FILE] [--fx 1400]

--data  = 간단 종목 실행 결과 폴더(<DIR>/kr · <DIR>/us — _lists.json · bench.json · <코드>.json)
--state = 상태 폴더: wallets.json(지갑 · 대기 주문 — 고쳐 씀) · universe.json(거래 대상 — 달마다) · fx.json(날짜별 원/달러)
          records/<연>-<월>.jsonl(주문 · 체결 · 환전 · 세금 · 이자 … 덧붙임) · daily/<연>.jsonl(날마다 평가 줄, 덧붙임)
새 수집 · AI 호출이 없다. 재료의 기준일이 그 시장 거래일이 아니거나 이미 정산한 날이면 아무것도 쓰지 않는다.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "site-search")]
import market_calendar  # noqa: E402
import settle as S  # noqa: E402
import strategy as T  # noqa: E402


def _read(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def _append(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        for line in lines:
            f.write(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n")


def run(data, state, market, rules, fx, cal=market_calendar, board_of=T.Board):
    """돌려주는 값 = 요약 {"day", "skip" 또는 "wallets": n, "lines": n, …}."""
    board = board_of(data, market)
    day = board.day
    if not day or not cal.is_session(market, day):
        return {"day": day, "skip": "재료의 기준일이 거래일이 아님"}
    wallets = _read(os.path.join(state, "wallets.json"), {})
    hist = _read(os.path.join(state, "fx.json"), {})
    hist[day] = fx

    uni = _read(os.path.join(state, "universe.json"), {})
    if uni.get("month") != day[:7]:
        uni = {"month": day[:7]}
    if market not in uni:
        new = T.universe({market: board, "kr": board if market == "kr" else board_of(data, "kr")}, fx)
        if new:
            uni.update({"line": new["line"], market: new[market]})
            _write(os.path.join(state, "universe.json"), uni)
    codes = uni.get(market) or []

    records, daily, summary = [], [], {"day": day, "market": market, "wallets": 0, "orders": 0, "fills": 0, "no_material": []}
    for rule in rules:
        w = wallets.get(rule["id"]) or S.new_wallet(rule["id"], day, credit=bool(rule.get("credit")))
        if w["done"].get(market, "") >= day or w.get("end"):
            continue
        if not codes:
            orders = []
            records.append({"day": day, "mkt": market, "id": w["id"], "kind": "재료 없음", "why": "거래 대상 목록을 만들지 못함"})
            summary["no_material"].append(w["id"])
        else:
            orders = T.make_orders(rule, w, board, day, fx, codes, cal)
        need = {c for c, p in w["pos"].items() if p["mkt"] == market} | {o["code"] for o in w["orders"] if o.get("mkt") == market}
        same = {c: board.close_on(c, p["last_day"]) for c, p in w["pos"].items() if p["mkt"] == market and p["last_day"] < day}
        w, lines = S.settle(w, market, day, board.closes(need), fx, orders=orders, same_day=same, fx_hist=hist, cal=cal)
        wallets[w["id"]] = w
        daily += [x for x in lines if x["kind"] == "평가"]
        records += [x for x in lines if x["kind"] != "평가"]
        summary["wallets"] += 1
        summary["orders"] += sum(x["kind"] == "주문" for x in lines)
        summary["fills"] += sum(x["kind"] in ("매수", "매도", "강제 매도") for x in lines)
    if summary["wallets"]:
        _append(os.path.join(state, "records", f"{day[:7]}.jsonl"), records)
        _append(os.path.join(state, "daily", f"{day[:4]}.jsonl"), daily)
        _write(os.path.join(state, "wallets.json"), wallets)
        _write(os.path.join(state, "fx.json"), hist)
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--market", required=True, choices=["kr", "us"])
    ap.add_argument("--rules", default=os.path.join(HERE, "rules_sample.json"))
    ap.add_argument("--fx", type=float)
    a = ap.parse_args()
    fx = a.fx
    if not fx:
        import build_names
        fx = build_names.usd_krw(a.state)
    if not fx:
        print("::error::[bots] 원/달러를 읽지 못해 오늘은 정산하지 않음")
        return 0
    out = run(a.data, a.state, a.market, _read(a.rules, {}).get("rules") or [], fx)
    print("[bots]", json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
