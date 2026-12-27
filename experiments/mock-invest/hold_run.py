"""가상 투자자 보유 종목 지갑 하루 실행 — 모의투자(bots_run)와 같은 정산 · 같은 투자법 틀, 다른 것은 시작 금액과 입금.

    python experiments/mock-invest/hold_run.py --data DIR --state DIR --market kr|us [--fx 1400] [--divs DIR] [--facts DIR]

규칙 = rules_members.json(모의투자 투자법)에 rules_hold.json 의 같은 id 줄을 덮어쓴 것 — 시작 금액(start) · 종목 수 · 금액 나누는 법을
형편에 맞춘다. "from": "char-29" 이 있으면 자기 줄 대신 그 줄의 투자법을 바탕으로 쓴다(모의투자와 투자법이 다른 인물). 입금 = hold_flows.json(hold_calendar.py 가 미리 만든 달력 — 실행 때 뽑지 않는다).
--state 는 모의투자와 다른 폴더를 준다. 지갑에 더 적는 칸: flow_i(달력에서 처리한 줄 수).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bots_run  # noqa: E402
import settle as S  # noqa: E402

MERGE = ("pick", "size")        # 이 칸은 통째로 바꾸지 않고 적은 값만 덮어쓴다


def rules(members=os.path.join(HERE, "rules_members.json"), hold=os.path.join(HERE, "rules_hold.json")):
    """모의투자 규칙에 보유 종목 지갑의 줄을 덮어쓴 규칙 목록. 값이 null 인 칸은 지운다."""
    over = {r["id"]: r for r in bots_run._read(hold, {}).get("rules") or []}
    rows = {r["id"]: r for r in bots_run._read(members, {}).get("rules") or []}
    out = []
    for wid in rows:
        mine = {k: v for k, v in (over.get(wid) or {}).items() if k != "from"}
        base = rows[(over.get(wid) or {}).get("from", wid)]
        r = {**base, "id": wid}
        for k, v in mine.items():
            if v is None:
                r.pop(k, None)
            else:
                r[k] = {a: b for a, b in {**base.get(k, {}), **v}.items() if b is not None} if k in MERGE and isinstance(v, dict) else v
        if "start" in r:
            out.append(r)
    return out


def froms(hold=os.path.join(HERE, "rules_hold.json")):
    """{id: 보유 종목 지갑이 따르는 투자법의 id} — 화면의 투자법 소개 글을 고를 때."""
    return {r["id"]: r.get("from", r["id"]) for r in bots_run._read(hold, {}).get("rules") or []}


class Hold:
    """bots_run.run 의 hold — 지갑마다 시작 금액, 그날 넣는 금액. 보유 종목 지갑에서는 금액을 빼지 않는다."""

    def __init__(self, plan):
        self.plan = plan        # {id: [{"day", "kind": "입금", "amt", "memo"}]} 날짜 순

    def start(self, rule):
        return rule["start"]

    def flows(self, w, rule, market, day, fx):
        """오늘 정산에 넘길 입금. 달력 줄은 한국 정산 날에(날짜가 쉬는 날이면 다음 거래일)."""
        out, plan = [], self.plan.get(w["id"]) or []
        i = w.get("flow_i")
        if i is None:
            i = sum(f["day"] <= w["start"] for f in plan)       # 시작한 날까지의 줄은 시작 금액에 들어 있다
        while market == "kr" and i < len(plan) and plan[i]["day"] <= day:
            f, i = plan[i], i + 1
            if f["amt"] > 0:
                out.append({"kind": f["kind"], "amt": f["amt"], "memo": f["memo"]})
        w["flow_i"] = i
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--market", required=True, choices=["kr", "us"])
    ap.add_argument("--flows", default=os.path.join(HERE, "hold_flows.json"))
    ap.add_argument("--fx", type=float)
    ap.add_argument("--divs", default="")
    ap.add_argument("--facts", default="")
    a = ap.parse_args()
    fx = a.fx
    if not fx:
        sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "site-search")]
        import build_names
        fx = build_names.usd_krw(a.state)
    if not fx:
        print("::error::[hold] 원/달러를 읽지 못해 오늘은 정산하지 않음")
        return 0
    plan = bots_run._read(a.flows, {}).get("flows") or {}
    out = bots_run.run(a.data, a.state, a.market, rules(), fx, divs=a.divs, facts=a.facts, hold=Hold(plan))
    print("[hold]", json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
