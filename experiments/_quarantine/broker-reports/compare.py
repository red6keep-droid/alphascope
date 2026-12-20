"""종목 견줌 표(③) — 리포트 표(①) 줄들을 종목별로 묶는다. 저장하지 않고 그때 계산한다(작업 결과).

    from compare import by_stock
    table = by_stock(rows, since="2026-11-25")

rows 한 줄 = {"broker", "broker_name", "date", "facts": extract_facts.extract() 결과, "claims": analyze_claims 결과의 claims (없어도 됨)}

사람이 쓴 리포트와 AI 리포트를 따로 센다.
  human  증권사가 낸 의견 · 목표가 — 증권사마다 가장 최근 한 건으로 센다(같은 증권사가 두 번 내면 앞의 것은 `history` 로)
  ai     AI 리포트(키움증권 AI 실적 리뷰 등) — 증권사 자신의 의견이 아니라 시장 컨센서스를 옮겨 적은 것이라 human 에 넣지 않는다.
         건수 · 가장 최근 컨센서스 목표가 · 의견 분포만 따로.
같은 쟁점에서 방향이 갈린 쌍(split)은 사람이 쓴 리포트끼리만 찾는다.
"""
from __future__ import annotations

import statistics
from collections import defaultdict


def _median(xs):
    return statistics.median(xs) if xs else None


def by_stock(rows: list[dict], since: str = "") -> dict:
    groups: dict = defaultdict(list)
    for r in rows:
        f = r.get("facts") or {}
        code = f.get("stock_code")
        if not code or (since and r.get("date", "") < since):
            continue
        groups[code].append(r)

    out = {}
    for code, rs in groups.items():
        rs.sort(key=lambda r: r.get("date", ""))
        human = [r for r in rs if not (r.get("facts") or {}).get("ai")]
        ai = [r for r in rs if (r.get("facts") or {}).get("ai")]

        latest: dict = {}
        history = []
        for r in human:
            if r["broker"] in latest:
                history.append(latest[r["broker"]])
            latest[r["broker"]] = r
        targets = [r["facts"]["target"] for r in latest.values() if r["facts"].get("target")]

        # 같은 쟁점(tag)에서 한 증권사는 상승 쪽 · 다른 증권사는 하락 쪽 — 사람이 쓴 리포트끼리만
        sides: dict = defaultdict(lambda: defaultdict(set))
        for r in latest.values():
            for c in r.get("claims") or []:
                if c.get("dir") in ("상승 쪽", "하락 쪽"):
                    sides[c["tag"]][c["dir"]].add(r["broker_name"])
        split = [{"tag": t, "상승 쪽": sorted(d["상승 쪽"]), "하락 쪽": sorted(d["하락 쪽"])}
                 for t, d in sides.items() if d["상승 쪽"] and d["하락 쪽"] and d["상승 쪽"] != d["하락 쪽"]]

        last_ai = ai[-1]["facts"] if ai else {}
        out[code] = {
            "name": next((r["facts"].get("stock_name") for r in [*reversed(human), *reversed(ai)] if r["facts"].get("stock_name")), code),
            "human": {
                "brokers": len(latest),
                "reports": len(human),
                "ratings": {r["broker_name"]: r["facts"].get("rating") for r in latest.values()},
                "target_low": min(targets) if targets else None,
                "target_mid": _median(targets),
                "target_high": max(targets) if targets else None,
                "target_dirs": {r["broker_name"]: r["facts"].get("target_dir") for r in latest.values() if r["facts"].get("target_dir")},
                "history": [{"broker": h["broker_name"], "date": h.get("date"), "target": h["facts"].get("target")} for h in history],
                "split": split,
            },
            "ai": {
                "reports": len(ai),
                "consensus_target": last_ai.get("consensus_target"),
                "consensus_rating": last_ai.get("consensus_rating"),
                "date": ai[-1].get("date") if ai else None,
            },
        }
    return out
