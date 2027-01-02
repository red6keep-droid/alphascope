"""캐릭터 모의투자 하루 실행 — 한 시장의 오늘 재료로 체결 · 새 주문 · 기록.

    python experiments/mock-invest/bots_run.py --data DIR --state DIR --market kr|us [--rules FILE] [--fx 1400] [--divs DIR] [--facts DIR]

--data  = 간단 종목 실행 결과 폴더(<DIR>/kr · <DIR>/us — _lists.json · bench.json · <코드>.json)
--state = 상태 폴더: wallets.json(지갑 · 대기 주문 — 고쳐 씀) · universe.json(거래 대상 — 달마다) · fx.json(날짜별 원/달러)
          records/<연>-<월>.jsonl(주문 · 체결 · 환전 · 세금 · 이자 … 덧붙임) · daily/<연>.jsonl(날마다 평가 줄, 덧붙임)
--divs  = 한국 배당결정 공시 기록 폴더(quick-records 의 records/disclosure_docs/kr — dart_docs 가 쓴 <연>-<월>.jsonl). 미국 배당은 종목 파일의 dv 칸
--facts = 재무 · 이익 전망 · 소식 · 업종 자금 저장값 폴더(bot_facts.py). 그 값을 쓰는 규칙이 있을 때만 읽는다
          급락을 지켜보는 규칙(pick 의 dip)은 기록에 `급락`(하락 폭 · 목표 · near 그 앞 5거래일의 실적 발표 · 공시 · 나쁜 소식) · `급락 끝`(매수 주문 · 매수하지 못함 · 반등 없음) 줄을 남긴다
          상태 폴더의 seen.json = 종목마다 마지막으로 본 실적 분기와 처음 본 날(새 실적을 알아보는 데 씀)
새 수집 · AI 호출이 없다. 재료의 기준일이 그 시장 거래일이 아니거나 이미 정산한 날이면 아무것도 쓰지 않는다.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "site-search")]
import bot_facts  # noqa: E402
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


def _lines(folder):
    out = []
    for name in sorted(os.listdir(folder)) if folder and os.path.isdir(folder) else []:
        if name.endswith(".jsonl"):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                out += [json.loads(x) for x in f if x.strip()]
    return out


def dividends(market, board, day, codes, folder, cal):
    """오늘까지 배당락이 지난 배당 [{key, code, ex, per}] — codes 종목만.
    미국 = 종목 파일의 dv 칸. 한국 = 배당결정 공시 기록: 배당기준일(쉬는 날이면 그 전 거래일)의 1거래일 앞이 배당락일,
    정정 공시는 접수 번호가 가장 늦은 것, 제목이 `자회사의 주요경영사항`인 것은 그 회사 주주가 받는 배당이 아니라 뺀다."""
    if market == "us":
        return [{"key": f"{c}|{ex}", "code": c, "ex": ex, "per": per} for c in sorted(codes)
                for ex, per in (board.file(c) or {}).get("dv") or [] if ex <= day]
    last = {}
    for r in sorted(_lines(folder), key=lambda r: r["id"]):
        if r.get("code") not in codes or not r.get("base_day") or r.get("dps") is None or r["date"] > day:
            continue
        if r.get("sub") or "자회사" in r["title"] or "배당결정" not in r["title"]:
            continue
        ex = cal.prev_session("kr", cal.on_or_before("kr", r["base_day"]))
        if ex <= day:
            key = f"{r['code']}|{r['base_day']}|{r.get('div_kind') or ''}"
            last[key] = {"key": key, "code": r["code"], "ex": ex, "per": r["dps"]}
    return list(last.values())


def gone_codes(w, market, board, day, cal):
    """새 종가가 GONE_SESSIONS 거래일 이어서 없는 종목 {코드: 까닭} — 가진 종목은 마지막 평가일부터, 기다리는 주문은 낸 날부터 센다."""
    since = {o["code"]: o["day"] for o in w["orders"] if o.get("mkt") == market and o.get("code")}
    since.update({c: p["last_day"] for c, p in w["pos"].items() if p["mkt"] == market})
    return {c: S.GONE[0] if c in board.rows else S.GONE[1] for c, d in since.items()
            if not board.fresh(c) and cal.add_sessions(market, d, S.GONE_SESSIONS) <= day}


def run(data, state, market, rules, fx, cal=market_calendar, board_of=T.Board, divs="", facts="", facts_of=bot_facts.Facts, etf_of=bot_facts.etf_files, hold=None):
    """돌려주는 값 = 요약 {"day", "skip" 또는 "wallets": n, "lines": n, …}.
    hold = 보유 종목 지갑(hold_run.Hold) — 지갑마다 시작 금액이 다르고 그날 입금이 있다. 없으면 모의투자(모두 10억 원)."""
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
    etfs = {c for r in rules for c in (r["pick"].get("etf") or {}).get(market) or []}
    if facts and etfs:
        board.etf = etf_of(facts, market, day, etfs)
    seen = _read(os.path.join(state, "seen.json"), {})
    if facts and any(T.needs_facts(r) for r in rules):
        board.facts = facts_of(facts, board)
        seen[market] = board.facts.track(seen.get(market) or {})
    other, other_codes = None, []       # 이 시장을 보고 다른 시장 종목을 주문하는 규칙(lead)이 있을 때만
    if any(r.get("lead") == market for r in rules):
        other = board_of(data, "kr")
        other_codes = uni.get("kr") or (T.universe({"kr": other}, fx) or {}).get("kr") or []

    if any(r["pick"].get("best") for r in rules):       # 두 나라 지수를 견주는 규칙이 있을 때만
        board.others = {m: board_of(data, m) for m in ("kr", "us") if m != market}

    past = _lines(os.path.join(state, "records"))
    traded = {x["code"] for x in past if x["kind"] == "매수" and x["mkt"] == market}
    paid = dividends(market, board, day, traded, divs, cal)
    records, daily, summary = [], [], {"day": day, "market": market, "wallets": 0, "orders": 0, "fills": 0, "divs": 0, "gone": 0, "no_material": []}
    for rule in rules:
        w = wallets.get(rule["id"]) or S.new_wallet(rule["id"], day, credit=bool(rule.get("credit")), **({"krw": hold.start(rule)} if hold else {}))
        if w["done"].get(market, "") >= day or w.get("end"):
            continue
        if not codes:
            orders = []
            records.append({"day": day, "mkt": market, "id": w["id"], "kind": "재료 없음", "why": "거래 대상 목록을 만들지 못함"})
            summary["no_material"].append(w["id"])
        else:
            led = rule.get("lead") == market
            b, cs, lead = (other, other_codes, board) if led else (board, codes, None)
            dip = "dip" in rule["pick"] and market in rule["markets"]
            notes = T.watch_dips(rule, w, board, day, cs, cal) if dip else []
            orders = T.make_orders(rule, w, b, day, fx, cs, cal, lead)
            notes += T.dips_done(rule, w, board, orders, T.lacks(rule, board, cs)) if dip else []
            records += [{"day": day, "mkt": market, "id": w["id"], **x} for x in notes]
            why = T.lacks(rule, b, cs, lead) if led or (market in rule["markets"] and not rule.get("lead")) else None
            if why and (led or T.due(rule, market, day, w["start"], cal, first=market not in w["done"])):
                records.append({"day": day, "mkt": market, "id": w["id"], "kind": "재료 없음", "why": why})
                summary["no_material"].append(w["id"])
        need = {c for c, p in w["pos"].items() if p["mkt"] == market} | {o["code"] for o in w["orders"] if o.get("mkt") == market}
        same = {c: board.close_on(c, p["last_day"]) for c, p in w["pos"].items() if p["mkt"] == market and p["last_day"] < day}
        mine = [x for x in past if x["id"] == w["id"] and x["mkt"] == market]
        got = [{**d, "qty": S.held_on(mine, d["code"], d["ex"])} for d in paid]
        w, lines = S.settle(w, market, day, board.closes(need), fx, orders=orders, same_day=same, fx_hist=hist, cal=cal,
                            divs=got, gone=gone_codes(w, market, board, day, cal), flows=hold.flows(w, rule, market, day, fx) if hold else ())
        wallets[w["id"]] = w
        daily += [x for x in lines if x["kind"] == "평가"]
        records += [x for x in lines if x["kind"] != "평가"]
        summary["wallets"] += 1
        summary["orders"] += sum(x["kind"] == "주문" for x in lines)
        summary["divs"] += sum(x["kind"] == "배당" for x in lines)
        summary["gone"] += sum(x["kind"] in S.GONE for x in lines)
        summary["fills"] += sum(x["kind"] in ("매수", "매도", "강제 매도") for x in lines)
    if summary["wallets"]:
        _append(os.path.join(state, "records", f"{day[:7]}.jsonl"), records)
        _append(os.path.join(state, "daily", f"{day[:4]}.jsonl"), daily)
        _write(os.path.join(state, "wallets.json"), wallets)
        _write(os.path.join(state, "fx.json"), hist)
        if board.facts:
            _write(os.path.join(state, "seen.json"), seen)
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--market", required=True, choices=["kr", "us"])
    ap.add_argument("--rules", default=os.path.join(HERE, "rules_sample.json"))
    ap.add_argument("--fx", type=float)
    ap.add_argument("--divs", default="")
    ap.add_argument("--facts", default="")
    a = ap.parse_args()
    fx = a.fx
    if not fx:
        import build_names
        fx = build_names.usd_krw(a.state)
    if not fx:
        print("::error::[bots] 원/달러를 읽지 못해 오늘은 정산하지 않음")
        return 0
    out = run(a.data, a.state, a.market, _read(a.rules, {}).get("rules") or [], fx, divs=a.divs, facts=a.facts)
    print("[bots]", json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
