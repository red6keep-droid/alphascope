"""판정 기록부의 지난 종목 줄에 재료 방향 · 어긋남 칸(mat · agree · gap_why · against)을 채운다 — 기준 0-3 의 15 (12-19).

    python experiments/cause-records/cause_mat_fill.py --store /tmp/cause-store [--limit 80] [--dry]

판정(verdict · cause · main)은 고치지 않는다(제4조 2항). 비어 있던 새 칸만 채우고, 채운 날 · 까닭은 같은 줄 `hist` 에(제4조 10항).
재료 방향은 그날 이미 있던 것으로만 — 공시 원문(그날 접수) · 등급 변경 의견 · 야후 실적 표의 예상 · 실제 주당순이익(발표 때 값).
원인 후보를 그날 창(전날 16:00 ~ 그날 16:00, 동부)에서 다시 받아 기록된 원인(main 의 출처 · 이름 · 시각)과 같은 것을 찾고
cause_day.material 로 방향을 잰다. 못 찾으면 mat = 유보(`원인 후보를 다시 못 찾음`). 매일 판정 단계 뒤에 돌고, 이미 채운 줄은 건너뜀.
SEC 요청 = 줄마다 0 ~ 2(종목 목록 · 원문) · 야후 = 실적 원인 종목만 한 번(아시아 서버) · AI 0.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cause_day as C  # noqa: E402


def _rows(store):
    out = {}
    for p in sorted(glob.glob(os.path.join(store, "records", "cause", "us", "*.jsonl"))):
        out[p] = [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
    return out


def want(r):
    return r.get("type") == "verdict" and r.get("kind_layer", r.get("layer")) == "종목" and "agree" not in r and "mat" not in r


def against_of(r):
    return [{"label": d.get("label"), "t": d.get("t")} for d in r.get("dropped") or [] if d.get("why") == "의견 방향 반대"]


def find_main(r):
    """기록된 원인(main)과 같은 후보를 그날 창에서 다시 찾음 → 후보(원래 꼴) 또는 None."""
    m = r.get("main") or {}
    d = pd.Timestamp(r["day"])
    prev = d - pd.offsets.BDay(1)
    lo, hi = prev + pd.Timedelta(hours=16), d + pd.Timedelta(hours=16)
    lo -= pd.Timedelta(days=3)   # 주말 · 휴일을 넘는 창(판정은 장 달력의 앞 장 날) — 시각으로 다시 맞추므로 넓게
    src = m.get("src")
    if src == "SEC":
        cs, _ = C.sec_candidates(r["sym"], lo, hi)
    elif src == "실적 일정":
        cs = C.earnings_candidates(r["sym"], lo, hi)
    elif src == "등급 변경":
        cs = C.broker_candidates(r["sym"], lo, hi)
    else:
        return None
    for c in cs:
        t = None if c["t"] is None else c["t"].strftime("%m-%d %H:%M")
        if c.get("label") == m.get("label") and (t == m.get("t") or m.get("t") is None):
            return {**c, "_t": c["t"]}
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--limit", type=int, default=80)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    C.RULE_NOW = "v2"   # 지난 줄의 후보를 그 줄 판정 때 꼴 그대로 다시 만듦(임원 변경을 빼지 않음 — 재료 방향은 원문이 정함)
    files = _rows(a.store)
    allw = [(p, i) for p, rs in files.items() for i, r in enumerate(rs) if want(r)]
    todo = [x for x in allw if not files[x[0]][x[1]].get("main")] + [x for x in allw if files[x[0]][x[1]].get("main")][: a.limit]   # 원인 없는 줄은 받을 것 없음 — 다 채움
    syms = {files[p][i]["sym"] for p, i in todo if (files[p][i].get("main") or {}).get("src") in ("실적 일정", "SEC")}
    if syms:
        try:
            C.prefetch_tables(syms)   # 실적 표(주당순이익) · 등급 변경 — 야후 아시아 서버
        except Exception as e:  # noqa: BLE001
            print(f"::warning::야후 표 못 받음 — 실적 줄은 유보로 ({type(e).__name__})")
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    n = {"채움": 0, "어긋남": 0, "맞음": 0, "비교 안 함": 0, "원인 없음": 0, "다시 못 찾음": 0}
    dirty = set()
    for p, i in todo:
        r = files[p][i]
        new = {}
        if r.get("main"):
            c = find_main(r)
            if c is None:
                new["mat"] = {"dir": "유보", "how": "원인 후보를 다시 못 찾음"}
                new["agree"] = "비교 안 함"
                n["다시 못 찾음"] += 1
            else:
                g = C.gap_fields(r, c, [])
                new.update({k: v for k, v in g.items() if k != "against"})
        else:
            new["agree"] = "비교 안 함"
            n["원인 없음"] += 1
        ag = against_of(r)
        if ag:
            new["against"] = ag
        if "agree" in new and new["agree"] in n:
            n[new["agree"]] += 1
        r.update(new)
        r.setdefault("hist", []).append({"at": today, "from": {k: None for k in new}, "why": "어긋남 칸 채움(새 칸 — 기준 0-3 의 15)", "by": "채움"})
        dirty.add(p)
        n["채움"] += 1
    if not a.dry:
        for p in dirty:
            with open(p, "w", encoding="utf-8") as f:
                for r in files[p]:
                    f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    left = sum(1 for rs in files.values() for r in rs if want(r))
    print(f"[어긋남 칸] 채운 줄 {n['채움']} · 맞음 {n['맞음']} · 어긋남 {n['어긋남']} · 비교 안 함 {n['비교 안 함']}"
          f"(원인 없음 {n['원인 없음']} · 원인 후보 다시 못 찾음 {n['다시 못 찾음']}) · 남은 줄 {left}" + (" · 시험(안 씀)" if a.dry else ""))


if __name__ == "__main__":
    main()
