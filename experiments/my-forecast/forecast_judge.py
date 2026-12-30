"""가상 투자자 전망 — AI 가 방향 · 자신감 · 글을 정하는 지시문 채우기와 답 검사 (재료 = forecast_mats.serve, 기획 0절 `가상 투자자 전망을 다시 짬`).

    python experiments/my-forecast/forecast_judge.py --check 전망.json 답.json     # 전망 = [{no, who, tone, invest, nm, price, day, trigger, view, items, rec}] · 답 = {번호: AI 답}
전망 줄의 rec = {"상승": {pct, n10, sent …}, "하락": {…}} — 두 방향의 폭 · 기록 문장을 코드가 미리 세어 두고, AI 가 고른 방향의 것을 쓴다.
코드가 하는 일 = 재료 차림 · 받침 줄이 재료에 있고 같은 쪽인지 · 자신감이 받침에 못 미치면 내림 · 글의 수치가 재료에 있는지 · 쓰지 않는 말. 방향과 이유는 AI 가 정한다.
운영에서 AI 를 부르는 곳은 아직 없다.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "comments"), os.path.dirname(HERE)]
import characters_check as CC  # noqa: E402
import forecast_mats as M  # noqa: E402
from forecast_text import numbers  # noqa: E402

DAYS = 20
LIMIT = {"title_max": 30, "text_max": 900, "sentences": [7, 15]}
WORDS = r"샀|팔았|올랐|내렸|까닭|매매|다만|올라온|떨어[졌진지]|투자자입니다|추천|확실|무조건|반드시|보장|\((?:굳은 사실|소식|의견)"
WAYS = ("상승", "하락")


def prompt(f):
    with open(os.path.join(HERE, "forecast_judge_prompt.txt"), encoding="utf-8") as fp:
        t = fp.read()
    rec = lambda w: (f["rec"].get(w) or {}).get("sent") or "(세지 못함 — 이 방향은 고르지 않음)"  # noqa: E731
    return t.format(who=f.get("who") or "", tone=f.get("tone") or "담담한 말투", invest=f.get("invest") or "(없음)", days=DAYS, nm=f["nm"], date=f"{int(f['day'][5:7])}월 {int(f['day'][8:])}일", price=f["price"], trigger=f["trigger"], view=f.get("view") or "(없음)",
                    up=M.lines(f["items"], "up"), down=M.lines(f["items"], "down"), flat=M.lines(f["items"], "flat"), rec_up=rec("상승"), rec_down=rec("하락"))


def check(f, got):  # 공용과 다른 일: 전망 글 답(방향 · 자신감 · 받침 줄 · 글)을 준 재료에 대어 검사
    """AI 답 → (걸린 까닭 목록, 고친 답 {dir, conf, conf_ai, support, against, note}). 까닭이 비면 통과. 자신감 내림은 걸린 것이 아니라 note 에 적는다."""
    way, title, text = got.get("dir"), (got.get("title") or "").strip(), (got.get("text") or "").strip()
    if way not in WAYS or not f["rec"].get(way):
        return [f"방향이 없음 · 세지 못한 방향({way})"], None
    by = {g["n"]: g for g in f["items"]}
    sup, agn = [n for n in got.get("support") or [] if n in by], [n for n in got.get("against") or [] if n in by]
    conf, note = M.confidence(f["items"], way, sup, got.get("conf"))
    card = CC.load()
    banned = {**card["banned"], "patterns": [p for p in card["banned"]["patterns"] if "예상|전망" not in p]}
    src = prompt(f).split("[대상]")[1]
    why = [w for w in CC.problems({"limits": LIMIT, "banned": banned}, title, text)      # 재료에 있는 말(남의 의견 속 목표가 · 재료 이름의 AI)은 옮겨 써도 된다
           if not (w.startswith("금지어") and w.split("`")[1] in src)]
    rec = f["rec"][way]["sent"]
    if rec not in text:
        why.append("기록 문장이 바뀜")
    if len(text.split("\n\n")) != 3:
        why.append(f"문단 {len(text.split(chr(10) * 2))}개")
    rest = text.replace(rec, "")
    if rest.count(f"{way}할 것으로 봅니다") != 1 or f"{M.SIDE['down' if way == '상승' else 'up']}할 것으로 봅니다" in rest:
        why.append("전망 문장이 한 번이 아님 · 반대 방향 전망 문장이 있음")
    if not [n for n in sup if M.SIDE.get(by[n]["side"]) == way]:
        why.append("같은 쪽 받침 줄이 없음")
    if len(sup) > 4:
        why.append(f"받침 줄이 {len(sup)}개 — 글에 쓴 것만 둘에서 넷")
    if not agn and any(M.SIDE.get(g["side"]) not in (None, way) for g in f["items"]):
        why.append("반대쪽 재료가 있는데 against 가 빔")
    ok = set(numbers(src))
    why += [f"재료에 없는 수치 {x}" for x in dict.fromkeys(numbers(f"{title} {text}")) if x not in ok]
    why += [f"쓰지 않는 말 `{m}`" for m in dict.fromkeys(re.findall(WORDS, f"{title} {rest}")) if m not in src]      # 투자법 이름(`이동평균 교차 매매`)처럼 재료에 있는 말은 된다
    if re.search(r"목표\s?주?가", rest) and not re.search(r"목표\s?주?가", src):
        why.append("재료에 없는 목표가")
    head = f["nm"].split("(")[0].split(" ")
    if head[0] not in title and not ("(" in f["nm"] and (head[1] in title or f["nm"].split("(")[1].rstrip(")") in title)):
        why.append("제목에 대상 이름이 없음")
    return why, {"dir": way, "conf": conf, "conf_ai": got.get("conf"), "support": sup, "against": agn, "note": note}


def main():
    _, src, dst = sys.argv[1:4]
    with open(src, encoding="utf-8") as fp:
        fs = json.load(fp)
    with open(dst, encoding="utf-8") as fp:
        got = json.load(fp)
    bad = 0
    for f in fs:
        g = got.get(str(f["no"]))
        if g:
            why, fixed = check(f, g)
            bad += bool(why)
            print(f["no"], f["nm"], fixed and f"{fixed['dir']} · {M.CONF[fixed['conf']]}", "통과" if not why else why, *(fixed["note"] if fixed else []))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
