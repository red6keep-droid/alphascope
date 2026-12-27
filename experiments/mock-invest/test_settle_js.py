"""settle.js(브라우저) = settle.py(서버) 대조 — 같은 입력이면 기록 줄 · 지갑이 하나도 다르지 않아야 한다.

    python3 experiments/mock-invest/test_settle_js.py [--state DIR --data DIR] [--n 300]

① 만든 지갑 n 개: 3년치 날마다 무작위 매수 · 매도 · 환전, 액면분할 · 배당 · 상장폐지 · 거래정지 · 양도세 · 미납 세금까지.
② --state(정산 상태 폴더: records · fx.json) --data(kr · us 종목 파일)를 주면 실제로 쌓인 30명의 주문을 그날 종가로 다시 돌린다. 네트워크 0.
"""
import argparse
import collections
import datetime as dt
import functools
import json
import multiprocessing
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import market_calendar as mc  # noqa: E402
import settle as S  # noqa: E402

mc.is_session = functools.lru_cache(maxsize=None)(mc.is_session)     # 같은 날을 수십만 번 묻는다 — 답은 그대로, 한 번만 셈
mc.add_sessions = functools.lru_cache(maxsize=None)(mc.add_sessions)

NODE = """
require(process.argv[1]); const c = JSON.parse(require('fs').readFileSync(0, 'utf8')), E = NFSettle(c.cal);
process.stdout.write(JSON.stringify(c.cases.map(k => { let w = E.newWallet(k.id, k.start), all = [];
  k.steps.forEach(s => { const mine = all.filter(x => x.mkt === s.market);
    const r = E.settle(w, s.market, s.day, {...s, divs: s.divs.map(d => ({...d, qty: E.heldOn(mine, d.code, d.ex)}))}); w = r.w; all = all.concat(r.lines); });
  return {w, lines: all}; })));
"""


def span(a, b):
    d, end = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    while d <= end:
        yield d.isoformat()
        d += dt.timedelta(days=1)


def random_case(k, days):
    r = random.Random(k)
    px = {f"K{i}": r.choice([900, 5230, 71800, 1254000]) for i in range(4)} | {f"U{i}": round(r.uniform(3, 900), 2) for i in range(4)}
    mk = lambda c: "kr" if c[0] == "K" else "us"   # noqa: E731
    fx, steps, hist, gone_at, divs = 1380.0, [], {}, {}, {"kr": [], "us": []}
    prev, big = {}, r.random() < 0.3
    for day, m in days:
        fx = round(fx * (1 + r.gauss(0, 0.005)), 2)
        hist[day] = fx
        same, closes = {}, {}
        for c in [c for c in px if mk(c) == m]:
            old = px[c]
            if c in gone_at:
                continue
            if r.random() < 0.0008:
                gone_at[c] = day
                continue
            if old and r.random() < 0.002:                # 액면분할 · 병합 — 지난 종가까지 새 기준으로 바뀐다
                old = old / r.choice([2, 5, 10, 0.1])
                old = max(1, round(old)) if m == "kr" else round(old, 2) or 0.01
            if c in prev:
                same[c] = old
            new = old * (1 + r.gauss(0.0006, 0.02))
            px[c] = max(1, round(new)) if m == "kr" else max(0.01, round(new, 2))
            if r.random() > 0.01:                         # 가끔 거래정지
                closes[c] = px[c]
                prev[c] = day
            if r.random() < 0.01:
                divs[m].append({"key": f"{c}|{day}", "code": c, "ex": day, "per": round(px[c] * 0.01) if m == "kr" else round(px[c] * 0.007, 4)})
        orders = []
        if r.random() < 0.25:
            c = r.choice(list(px))
            amt = r.choice([3e6, 5e7, 9e8, 3e9]) if not big else 2e9
            q = max(1, int(amt / (px[c] * (fx if mk(c) == "us" else 1))))
            orders.append({"side": r.choice(["buy", "buy", "sell"]), "mkt": mk(c), "code": c, "qty": q, "why": "시험", **({"etf": True} if c == "K3" else {})})
        if r.random() < 0.03:
            f = r.choice(["krw", "usd"])
            orders.append({"side": "fx", "from": f, "amt": r.randint(1, 10**9) if f == "krw" else round(r.uniform(1, 2e5), 2)})
        gone = {c: S.GONE[0] for c, d in gone_at.items() if mk(c) == m and mc.add_sessions(m, d, S.GONE_SESSIONS) <= day}
        steps.append({"market": m, "day": day, "closes": closes, "fx": fx, "orders": orders, "sameDay": same, "fxHist": dict(list(hist.items())[-12:]),
                      "divs": divs[m][-30:], "gone": gone})
    return {"id": f"r{k}", "start": days[0][0], "steps": steps}


def real_cases(state, data):
    rec = []
    for n in sorted(os.listdir(os.path.join(state, "records"))):
        rec += [json.loads(x) for x in open(os.path.join(state, "records", n), encoding="utf-8") if x.strip()]
    fx = json.load(open(os.path.join(state, "fx.json"), encoding="utf-8"))
    files = {}

    def close(m, c, day):
        if (m, c) not in files:
            try:
                j = json.load(open(os.path.join(data, m, c + ".json"), encoding="utf-8"))
                d0 = dt.date.fromisoformat(j["d0"])
                files[m, c] = dict(zip([(d0 + dt.timedelta(days=n)).isoformat() for n in j["dd"]], j["px"]))
            except (OSError, KeyError):
                files[m, c] = {}
        return files[m, c].get(day)
    seen = [json.loads(x) for n in sorted(os.listdir(os.path.join(state, "daily"))) for x in open(os.path.join(state, "daily", n), encoding="utf-8")]
    out, days = [], list(dict.fromkeys((x["day"], x["mkt"]) for x in seen))      # 실제로 정산한 차례 그대로
    for i in sorted({x["id"] for x in rec}):
        mine, steps = [x for x in rec if x["id"] == i], []
        codes = {(x["mkt"], x["code"]) for x in mine if x["kind"] == "주문" and x.get("code")}
        for day, m in days:
            orders = [{k: v for k, v in x.items() if k not in ("day", "id", "kind", "no", "credit")} for x in mine if x["kind"] == "주문" and x["day"] == day and x["mkt"] == m]
            steps.append({"market": m, "day": day, "closes": {c: v for mm, c in codes if mm == m and (v := close(m, c, day))}, "fx": fx[day], "orders": orders,
                          "sameDay": {}, "fxHist": fx, "divs": [], "gone": {}})
        out.append({"id": i, "start": days[0][0], "steps": steps})
    return out


def python_run(case):
    w, rows = S.new_wallet(case["id"], case["start"]), []
    for s in case["steps"]:
        mine = [x for x in rows if x["mkt"] == s["market"]]
        w, lines = S.settle(w, s["market"], s["day"], s["closes"], s["fx"], orders=s["orders"], same_day=s["sameDay"], fx_hist=s["fxHist"], cal=mc,
                            divs=[{**d, "qty": S.held_on(mine, d["code"], d["ex"])} for d in s["divs"]], gone=s["gone"])
        rows += lines
    return {"w": w, "lines": rows}


def diff(a, b, at=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{at}.{k} 한쪽에만"
            if (d := diff(a[k], b[k], f"{at}.{k}")):
                return d
        return None
    if isinstance(a, list) and isinstance(b, list):
        for i, (x, y) in enumerate(zip(a, b)):
            if (d := diff(x, y, f"{at}[{i}]")):
                return d
        return None if len(a) == len(b) else f"{at} 길이 {len(a)} · {len(b)}"
    return None if a == b else f"{at} {a!r} · {b!r}"


def run_batch(job):
    """한 묶음 — (같은 입력을 두 엔진에) 돌려주는 값 = (겪은 일 세기, 다른 지갑, 지갑 수)."""
    seeds, days, cal, real = job
    cases = [random_case(k, days) for k in seeds] + (real_cases(*real) if real else [])
    js = json.loads(subprocess.run(["node", "-e", NODE, os.path.join(HERE, "settle.js")], input=json.dumps({"cal": cal, "cases": cases}), capture_output=True, text=True, check=True).stdout)
    bad, kinds = [], collections.Counter()
    for c, j in zip(cases, js):
        p = json.loads(json.dumps(python_run(c)))
        kinds.update(x["kind"] for x in p["lines"])
        if (d := diff(p, j)):
            bad.append(f"{c['id']}: {d}")
        paid = [(x["code"], x["ex"]) for x in p["lines"] if x["kind"] == "배당 예정"]
        if len(paid) != len(set(paid)):
            bad.append(f"{c['id']}: 같은 배당을 두 번 받음")
    if real:                                            # 실제로 쌓인 날마다 평가 금액과도 견준다(대출을 쓴 지갑 빼고)
        was = collections.defaultdict(dict)
        for n in os.listdir(os.path.join(real[0], "daily")):
            for x in open(os.path.join(real[0], "daily", n), encoding="utf-8"):
                x = json.loads(x)
                was[x["id"]][x["day"], x["mkt"]] = x
        for c, j in zip(cases, js):
            if any(x["loan"] for x in was[c["id"]].values()):
                print(f"  실제 계좌 {c['id']}: 대출을 써서 견주지 않음")
                continue
            if any(s["market"] == x["mkt"] and x["code"] not in s["closes"] for s in c["steps"] for x in j["lines"] if x["kind"] == "체결 늦어짐" and x["day"] == s["day"]):
                print(f"  실제 계좌 {c['id']}: 종가 자료가 없는 종목이 있어 견주지 않음")
                continue
            off = [(k, x["equity"], was[c["id"]][k]["equity"]) for x in j["lines"] if x["kind"] == "평가" and (k := (x["day"], x["mkt"])) in was[c["id"]] and x["equity"] != was[c["id"]][k]["equity"]]
            kinds["실제 계좌와 견준 날"] += sum(x["kind"] == "평가" for x in j["lines"])
            if off:
                bad.append(f"{c['id']} 실제 계좌와 다름 {len(off)}일, 처음 {off[0]}")
    return kinds, bad, len(cases)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state")
    ap.add_argument("--data")
    ap.add_argument("--n", type=int, default=200)
    a = ap.parse_args()
    days = [(d, m) for d in span("2026-06-01", "2029-07-31") for m in ("kr", "us") if mc.is_session(m, d)]
    cal = {m: [d for d in span("2026-01-01", "2029-12-31") if dt.date.fromisoformat(d).weekday() < 5 and not mc.is_session(m, d)] for m in ("kr", "us")}
    jobs = [(range(i, a.n, 4), days, cal, None) for i in range(4)] + ([((), days, cal, (a.state, a.data))] if a.state else [])
    with multiprocessing.Pool(4) as pool:
        got = pool.map(run_batch, jobs, chunksize=1)
    kinds, bad = sum((g[0] for g in got), collections.Counter()), [b for g in got for b in g[1]]
    print(f"[대조] 지갑 {sum(g[2] for g in got)} · 기록 줄 {sum(kinds.values()):,} · 다른 지갑 {len(bad)}")
    print("  겪은 일:", dict(kinds))
    print("\n".join("  " + b for b in bad[:12]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
