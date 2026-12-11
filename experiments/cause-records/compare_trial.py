"""자동 판정(cause_day.py 결과)과 손 판정 표(csv: day · sym · verdict · cause · infl_from · cont)를 줄마다 견준다.

    python experiments/cause-records/compare_trial.py auto.jsonl hand.csv [--detail]
"""
import json
import sys

import pandas as pd

GROUP = {"명확": "원인", "유력": "원인", "쌓인 압력": "원인", "못 찾음": "못 찾음", "거울": "거울", "따라감": "따라감", "기계적": "기계적"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    auto = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8") if x.strip()]
    auto = pd.DataFrame([x for x in auto if x.get("type") == "verdict"])
    hand = pd.read_csv(sys.argv[2])
    hand = hand.drop_duplicates(["day", "sym"])
    m = hand.merge(auto, on=["day", "sym"], how="outer", suffixes=("_h", "_a"), indicator=True)
    print("줄 맞춤:", m["_merge"].map({"both": "둘 다", "left_only": "손만", "right_only": "자동만"}).value_counts().to_dict())
    b = m[m["_merge"] == "both"].copy()
    b["vh"], b["va"] = b["verdict_h"], b["verdict_a"]
    print("\n같은 줄 판정 (행 = 손, 열 = 자동)")
    print(pd.crosstab(b["vh"], b["va"], margins=True).to_string())
    b["gh"], b["ga"] = b["vh"].map(GROUP), b["va"].map(GROUP)
    print("\n묶음 판정 (원인 / 못 찾음 / 거울)")
    print(pd.crosstab(b["gh"], b["ga"], margins=True).to_string())
    agree = (b["gh"] == b["ga"]).mean()
    print(f"묶음 일치 {agree:.0%} ({(b['gh'] == b['ga']).sum()}/{len(b)})")
    # 손 = 못 찾음 + 영향 · 이어짐 → 자동도 영향 · 이어짐을 달았나
    h4 = b[b["nf_kind_h"].astype(str).str.startswith("4")] if "nf_kind_h" in b else b.iloc[0:0]
    if len(h4):
        got = h4.apply(lambda r: isinstance(r.get("infl"), list) or isinstance(r.get("cont"), list), axis=1)
        print(f"\n손 `못 찾음 + 영향 · 이어짐` {len(h4)} 줄 중 자동도 영향 · 이어짐 칸 있음 {int(got.sum())}")
    if "--detail" in sys.argv:
        print("\n갈린 줄")
        for _, r in b[b["gh"] != b["ga"]].sort_values(["day", "sym"]).iterrows():
            print(f"- {r.day} {r.sym} {r.get('name_h') or r.get('name_a')}: 손 {r.vh}({r.get('cause_h') if pd.notna(r.get('cause_h')) else ''})"
                  f" → 자동 {r.va}({r.get('cause_a') or ''}) 후보 {r.get('n_cand')} · 출처 {r.get('sources')}")
        for tag, part in (("손만", m[m["_merge"] == "left_only"]), ("자동만", m[m["_merge"] == "right_only"])):
            print(f"\n{tag} {len(part)}")
            for _, r in part.sort_values(["day", "sym"]).iterrows():
                v = r.verdict_h if tag == "손만" else r.verdict_a
                c = r.cause_h if tag == "손만" else r.cause_a
                print(f"  {r.day} {r.sym} {v} {c if isinstance(c, str) else ''} {r.get('note_h') if tag == '손만' and isinstance(r.get('note_h'), str) else ''}")


if __name__ == "__main__":
    main()
