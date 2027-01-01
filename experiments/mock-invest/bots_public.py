"""캐릭터 모의투자 공개 파일 — 상태 폴더(bots_run.py 가 쓴 것) → 화면이 읽는 JSON.

    python experiments/mock-invest/bots_public.py --state DIR --data DIR --out DIR [--rules FILE] [--hold DIR]

  <out>/bots.json        순위 줄(기간마다 수익률 · 가장 크게 잃은 폭 · 가장 큰 종목 비중 · 빌린 돈 비율 · 체결 수 n · 수익률이 가장 높은 보유 종목 best) + 같은 기간 지수 + 날마다 지수 종가(idx)
  bots.json 에는 독자 모의투자(브라우저 정산)의 재료도 있다 — fx = {날짜: {시장: 그 정산에 쓴 원/달러}} · div = 한국 배당 [열쇠, 코드, 배당락일, 1주당](배당결정 공시, --divs 폴더가 있을 때)
  <out>/bots/<id>.json   그 지갑의 보유 종목 · 체결된 거래(종목 이름 n · 로고 파일 lg 를 함께) · 날마다 내 돈 · 세금 · 대출
  <out>/hold/<id>.json   그 사람의 보유 종목 지갑(--hold = hold_run.py 의 상태 폴더) — 같은 꼴 + put 넣은 금액 · unit 날마다 수익률(입금은 수익으로 세지 않음). bots.json 의 hold = 이 파일이 있다는 표시
  <out>/home.json        홈 `모의투자 순위` 카드 — 순위 화면이 처음 보이는 기간(1m)의 상위 3명 {id, n 이름, a 얼굴, m 투자법, ret}. 이름표 = texts/people.json
  <out>/how/<투자법>.html · intro/<사람>.html  투자법 · 투자자 소개 글 조각 — texts/ 폴더 그대로(만드는 곳 = my-stocks/publish_invest_page.py --texts)
  두 지갑 파일의 orders = 다음 거래일 종가에 체결될 예정 주문 [{day 주문일, mkt, code, side buy | sell, qty, why, ref 주문일 종가, n, lg, det}] — 화면의 `매수예정` · `매도예정`. 환전 주문은 넣지 않는다.
  <out>/why/<bots | hold>/<id>/<연>-<월>.json  체결된 매수의 자세한 이유 {"체결한 날|시장|코드": 묶음들} — 화면이 거래 이유 창을 열 때만 읽는다(bots_why.py). 지갑 파일의 why = 그 파일이 있는 달들, 예정 주문의 det = 같은 묶음
화면은 이 파일만 읽는다(열쇠 = 지갑 id · 종목 코드).
"""
import argparse
import collections
import datetime as dt
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bots_run  # noqa: E402
import bots_why  # noqa: E402
import hold_run  # noqa: E402
import settle as S  # noqa: E402
import strategy as T  # noqa: E402

SEED = 1_000_000_000
PERIODS = (("1m", 30), ("3m", 91), ("ytd", None), ("all", 0))
TRADES = ("매수", "매도", "강제 매도") + S.GONE
EVENTS = ("빌림", "갚음", "이자", "담보 부족", "만기 상환", "파산", "양도세", "미납 세금", "분할 고침", "배당", "입금", "출금", "재료 없음")
BENCH = (("kr", "KOSPI"), ("us", "US"))


def _lines(folder):
    out = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            out += [json.loads(x) for x in f if x.strip()]
    return out


def _since(day, days):
    """기간의 첫날 — days None = 그해 1월 1일, 0 = 처음부터."""
    if days is None:
        return day[:4] + "-01-01"
    return "" if days == 0 else (dt.date.fromisoformat(day) - dt.timedelta(days=days)).isoformat()


def _bench_px(board, key):
    """지수 종가 줄 [(날짜, 종가)] — 재료가 없으면 빈 목록."""
    b = board.bench.get(key) or {}
    d0 = b.get("d0") and dt.date.fromisoformat(b["d0"])
    return [((d0 + dt.timedelta(days=d)).isoformat(), p) for d, p in zip(b["dd"], b["px"])] if d0 else []


def _bench_ret(board, key, start, end):
    """지수의 start 뒤 첫 값 → end 까지 수익률. 재료가 없으면 None."""
    win = [p for d, p in _bench_px(board, key) if (start or "") <= d <= end]
    return round(win[-1] / win[0] - 1, 6) if len(win) > 1 else None


def _stocks(data):
    """{(시장, 코드): {n 이름, lg 로고 파일}} — 간단 종목 목록 파일(_lists.json)에서."""
    out = {}
    for m in ("kr", "us"):
        d = T._load(os.path.join(data, m, "_lists.json")) or {}
        for r in (d.get("rows") or []) + (d.get("etf") or []):
            out[(m, r["t"])] = {k: r[k] for k in ("n", "lg") if r.get(k)}
    return out


def _idx(boards, days):
    """평가한 날마다 지수 종가 {"d": 날짜들, 지수: 종가들} — 그 지수가 쉰 날은 앞 종가 그대로."""
    out = {"d": days}
    for m, name in BENCH:
        px = _bench_px(boards[m], name)
        if not px:
            continue
        out[name] = [next((p for d, p in reversed(px) if d <= day), None) for day in days]
    return out


def _order(o, boards, stocks):
    """예정 주문 한 줄 — 안에서만 쓰는 표시(tax · etf · mark · no …)는 뺀다. 매수 주문의 자세한 이유(det)는 화면 묶음으로 바꿔 싣는다."""
    ref = boards[o["mkt"]].close_on(o["code"], o["day"])
    det = {"det": bots_why.blocks(o["det"], o["mkt"], {c: v.get("n") or c for (m, c), v in stocks.items() if m == o["mkt"]}, o)} if o.get("det") and o["side"] == "buy" else {}
    return {k: o[k] for k in ("day", "mkt", "code", "side", "qty", "why") if o.get(k)} | ({"ref": ref} if ref else {}) | stocks.get((o["mkt"], o["code"]), {}) | det


def _kr_divs(folder, board, last):
    """최근 400일 한국 배당 — 정산이 같은 배당을 기억하는 날수(S.DIV_KEEP_DAYS)까지."""
    if not folder or not last:
        return []
    old = (dt.date.fromisoformat(last) - dt.timedelta(days=S.DIV_KEEP_DAYS)).isoformat()
    return [[d["key"], d["code"], d["ex"], d["per"]] for d in bots_run.dividends("kr", board, last, set(board.rows), folder, bots_run.market_calendar) if d["ex"] >= old]


def build(state, data, rules, divs="", hold=False):
    """→ (순위 파일, 지갑 파일들, 자세한 매수 이유 {지갑: {달: {열쇠: 묶음들}}}). hold = 보유 종목 지갑 — 시작 금액이 규칙마다 다르고(start) 입금이 있다."""
    wallets = T._load(os.path.join(state, "wallets.json")) or {}
    records = _lines(os.path.join(state, "records"))
    daily = _lines(os.path.join(state, "daily"))
    boards = {m: T.Board(data, m) for m in ("kr", "us")}
    names = {r["id"]: r.get("name", "") for r in rules}
    seeds = {r["id"]: r["start"] for r in rules} if hold else {}
    stocks = _stocks(data)
    last = max((x["day"] for x in daily), default=None)
    rows, files, whys, by_id = [], {}, {}, {r["id"]: r for r in rules}
    for wid, w in wallets.items():
        mine = [x for x in daily if x["id"] == wid]
        if not mine:
            continue
        fx, seed, rec = mine[-1]["fx"], seeds.get(wid, SEED), [x for x in records if x["id"] == wid]
        moved, per = rec if hold else (), {}
        for key, days in PERIODS:
            start = max(_since(last, days), w["start"])
            win = [x for x in mine if x["day"] >= start]
            before = [x for x in mine if x["day"] < start]
            base = before[-1]["equity"] if before else seed
            st = S.stats(win, base, moved)
            per[key] = {"from": start, "ret": round(st["ret"], 6), "worst": round(st["worst"], 4),
                        "top_w": round(st["top_w"], 4), "lev": round(st["lev"], 4)}
        row = {"id": wid, "name": names.get(wid, ""), "start": w["start"], "end": w["end"],
                     "equity": mine[-1]["equity"],
                     "n": sum(1 for x in rec if x["kind"] in TRADES), **per}
        rows.append(row)
        pos = [{"t": c, "m": p["mkt"], **stocks.get((p["mkt"], c), {}), "qty": p["qty"], "avg": round(p["avg"], 2), "last": p["last"], "day": p["last_day"],
                "since": p.get("day0"), "ret": round(p["last"] / p["avg"] - 1, 6),
                "krw": round(p["qty"] * p["last"] * (fx if p["mkt"] == "us" else 1))} for c, p in w["pos"].items()]
        if pos:   # 순위 줄에 보이는 종목 하나 = 지금 보유 종목 가운데 수익률(평균 매수가 대비)이 가장 높은 것
            top = max(pos, key=lambda p: p["ret"])
            row["best"] = {"n": top.get("n") or top["t"], "ret": top["ret"]}
        days_eq = {}
        for x in mine:
            days_eq[x["day"]] = x["equity"]
        files[wid] = {
            "id": wid, "name": names.get(wid, ""), "start": w["start"], "end": w["end"], "seed": seed, "fx": fx,
            "now": {k: mine[-1][k] for k in ("equity", "krw", "usd", "kr", "us", "loan")},
            "periods": per,
            "pos": sorted(pos, key=lambda p: -p["krw"]),
            "trades": [{k: v for k, v in x.items() if k not in ("id", "memo", "part") and v not in ("", None)} | stocks.get((x["mkt"], x["code"]), {})
                       for x in rec if x["kind"] in TRADES],
            "orders": [] if w["end"] else [_order(o, boards, stocks) for o in w["orders"] if o.get("code") and o["side"] in ("buy", "sell")],
            "events": [{k: v for k, v in x.items() if k != "id"} for x in rec if x["kind"] in EVENTS],
            "equity": [[d, e] for d, e in sorted(days_eq.items())],
            "tax": {"gain": w["tax"]["gain"], "paid": w["tax"]["paid"], "unpaid": w["tax"]["unpaid"]},
            "cost": {"fee": round(sum(x.get("fee", 0) * (fx if x["mkt"] == "us" else 1) for x in rec if x["kind"] in TRADES)),
                     "tax": sum(x.get("tax", 0) for x in rec if x["kind"] in TRADES),
                     "fx": sum(x.get("cost", 0) for x in rec if x["kind"] == "환전"),
                     "interest": sum(x.get("amt", 0) for x in rec if x["kind"] == "이자")},
        }
        why = bots_why.by_trade(rec, mine, by_id.get(wid) or {}, stocks, bots_run.market_calendar)
        for t in files[wid]["trades"]:          # 매도 줄에 바로 적는 매도 이유 문장
            if t["kind"] in bots_why.SELLS:
                text = bots_why.say_sell(t.get("why"), t["mkt"], t["kind"], by_id.get(wid))
                if text:
                    t["say"] = text
        if why:
            whys[wid] = collections.defaultdict(dict)
            for k, v in why.items():
                whys[wid][k[:7]][k] = v
            files[wid]["why"] = sorted(whys[wid])
            for t in files[wid]["trades"]:      # 거래 줄에 바로 적는 매수 이유 문장
                b = why.get(f"{t['day']}|{t['mkt']}|{t['code']}") if t["kind"] == "매수" else None
                if b and b[0].get("text"):
                    t["say"] = b[0]["text"]
        if hold:
            unit = {x["day"]: round(S.stats(mine[:i], seed, rec)["ret"], 6) for i, x in enumerate(mine, 1)}
            files[wid] |= {"put": w["in"], "unit": sorted(unit.items())}
    bench = {}
    for key, days in PERIODS:
        start = _since(last, days) if last else ""
        first = min((r["start"] for r in rows), default="")
        bench[key] = {name: _bench_ret(boards[m], name, max(start, first), last) for m, name in BENCH} if last else {}
    rows.sort(key=lambda r: -r["all"]["ret"])
    fx = collections.defaultdict(dict)
    for x in daily:
        fx[x["day"]][x["mkt"]] = x["fx"]
    return {"day": {m: boards[m].day for m in boards}, "last": last, "seed": SEED, "bench": bench, "fx": fx, "div": _kr_divs(divs, boards["kr"], last),
            "idx": _idx(boards, sorted({x["day"] for x in daily})), "rows": rows}, files, whys


def home(top, people):
    """홈 카드 자료 — 체결이 있는 사람만, 순위 화면과 같은 순서."""
    on = sorted((r for r in top["rows"] if r["n"]), key=lambda r: -r["1m"]["ret"])[:3]
    return {"last": top["last"], "rows": [{"id": r["id"], **people[r["id"]], "ret": r["1m"]["ret"]} for r in on]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rules", default=os.path.join(HERE, "rules_sample.json"))
    ap.add_argument("--divs", default="")
    ap.add_argument("--hold", default="", help="보유 종목 지갑의 상태 폴더")
    a = ap.parse_args()
    top, files, whys = build(a.state, a.data, (T._load(a.rules) or {}).get("rules") or [], a.divs)
    _, mine, hwhys = build(a.hold, a.data, hold_run.rules(), hold=True) if a.hold else ({}, {}, {})
    if mine:
        top["hold"] = 1
    for d in ("bots", "hold"):
        os.makedirs(os.path.join(a.out, d), exist_ok=True)
    deep = [(f"why/{d}/{wid}/{month}.json", v) for d, ws in (("bots", whys), ("hold", hwhys)) for wid, months in ws.items() for month, v in months.items()]
    for name, obj in [("bots.json", top), ("home.json", home(top, T._load(os.path.join(HERE, "texts", "people.json"))))] + [(f"bots/{k}.json", v) for k, v in files.items()] + [(f"hold/{k}.json", v) for k, v in mine.items()] + deep:
        os.makedirs(os.path.dirname(os.path.join(a.out, name)), exist_ok=True)
        with open(os.path.join(a.out, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    shutil.copytree(os.path.join(HERE, "texts"), a.out, dirs_exist_ok=True)
    print(f"[bots] 공개 파일 {2 + len(files) + len(mine)}개 · 기준 {top['last']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
