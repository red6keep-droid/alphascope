"""가상 투자자 전망의 재료 — 차림은 공용(cause_serve)이 하고, 여기는 AI 가 고른 자신감을 근거 줄로 확인한다 (AI 0 · 새 수집 0).

    python experiments/my-forecast/forecast_mats.py 207940.KS 2026-12-29 삼성바이오로직스      # 차린 재료를 보여 준다

차리는 법 = cause_serve 머리글(기획 0절 `가상 투자자 전망을 다시 짬`). 전망이 쓰는 것:
  싣기   그 대상 자신의 방향 붙은 재료가 하나도 없으면 싣지 않는다(serve 의 own = 0). 수상 · 인증 · 평가 등급 줄(WEAK)은 여기에 세지 않는다 — 그것뿐인 대상은 전망을 싣지 않는다.
  층 글  시장 층의 글 줄은 글에서 `시장 상황` 묶음으로 가고, 자신감의 `종류가 다른 재료`로 세지 않는다.
  이름   다른 회사의 일로 뺀 줄(cut 의 why)은 기록에만 남고 화면의 `글에 담지 않은 소식`에는 싣지 않는다(forecast_ai.evidence).
자신감(1 살짝이요 · 2 꽤 자신 있어요 · 3 확신해요!) = AI 가 고르고 받침 줄 번호를 대면 confidence() 가 확인해 못 미치면 내린다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import cause_ledger as LG  # noqa: E402,F401  — forecast_judge 가 M.LG 로 쓴다
import cause_serve as SV  # noqa: E402
from cause_pick import rated_other  # noqa: E402,F401
from cause_serve import SIDE, WEAK, lines, serve, steps_text  # noqa: E402,F401  — 전망 코드가 M.serve · M.lines … 로 쓴다

CONF = {1: "살짝이요", 2: "꽤 자신 있어요", 3: "확신해요!"}


def confidence(items, way, support, claimed):
    """AI 가 고른 자신감을 받침 줄로 확인 → (자신감, 까닭). way = 상승 · 하락, support = AI 가 댄 줄 번호.
    3 = 같은 쪽 굳은 사실 1 + 종류가 다른 재료 1 + 굳은 사실로 된 반대쪽 없음 / 2 = 같은 쪽 굳은 사실 1 또는 종류가 다른 재료 2 / 1 = 그 밖."""
    by = {g["n"]: g for g in items}
    mine = [by[n] for n in dict.fromkeys(support) if n in by and SIDE.get(by[n]["side"]) == way]
    hard = any(g["cls"] == "hard" and not g["layer"] for g in mine)      # 확신 · 꽤 자신의 굳은 사실 = 그 대상 자신의 것(업종 · 시장 층의 값은 종류로만 센다)
    kinds = len({g["kind"] for g in mine if (g["cls"] == "hard" or not g["layer"]) and g["kind"] not in WEAK})      # 업종 · 시장 층의 글 줄은 종류로 세지 않는다(그 대상의 일이 아니다)
    against = any(g["cls"] == "hard" and not g["layer"] and g["side"] in SIDE and SIDE[g["side"]] != way for g in items)
    level = 3 if hard and kinds >= 2 and not against else 2 if hard or kinds >= 2 else 1
    got = max(1, min(int(claimed or 1), level))
    why = [] if got == claimed else [f"자신감 {claimed} → {got}: 같은 쪽 굳은 사실 {'있음' if hard else '없음'} · 종류 {kinds} · 굳은 사실로 된 반대쪽 {'있음' if against else '없음'}"]
    if len(mine) < len(set(support)):
        why.append("받침 줄에 다른 쪽 · 없는 번호가 섞임")
    return got, why


if __name__ == "__main__":
    sys.exit(SV.main())
