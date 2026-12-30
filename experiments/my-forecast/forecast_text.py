"""가상 투자자 전망 글 — 지시문 채우기와 검사 (forecast_run.py 가 고른 전망 줄 하나 → 제목 + 세 문단, 기획 4-1a절 글 형식).

    python experiments/my-forecast/forecast_text.py --prompts 전망.json 폴더      # 지시문만 파일로(시험용 — AI 0)
    python experiments/my-forecast/forecast_text.py --check 전망.json 글.json     # 글 = {번호: {"title", "text"}}
운영에서 AI 를 부르는 곳은 아직 없다. 수치 · 기록 문장은 코드가 만들고 AI 는 문장만 잇는다.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "comments"), os.path.dirname(HERE)]
import characters_check as CC  # noqa: E402

LIMIT = {"title_max": 30, "text_max": 800, "sentences": [7, 13]}      # 기록 문장이 3 ~ 5문장이라 위쪽을 넉넉히
WORDS = r"매수했|매도했|샀|팔았|올랐|내렸|까닭|매매|다만|상승합니다|하락합니다|올라온|떨어[졌진지]|기세|꾸준|저는|제가|투자자입니다|추천|목표가|확실|무조건|반드시|한 날도|오늘 실제 값|기록 문장"
PAIRS = [("상승", "하락"), ("위", "아래"), ("앞서", "뒤처"), ("앞섰", "뒤처"), ("앞섬", "뒤처"), ("증가", "감소"), ("낮", "높"), ("흑자", "적자")]
WAY = {a: i for i, (a, _) in enumerate(PAIRS)}


def prompt(f):
    with open(os.path.join(HERE, "forecast_prompt.txt"), encoding="utf-8") as fp:
        t = fp.read()
    j = lambda xs: " / ".join(xs) or "(없음)"  # noqa: E731
    return t.format(way=f["dir"], nm=f["nm"], date=f"{int(f['day'][5:7])}월 {int(f['day'][8:])}일", price=f["price"], cond=f["cond"],
                    now=j(f["now"]), why=f["why"], same=j(f["same"]), rec=f["rec"]["sent"], other=j(f["other"]))


def numbers(s):
    return [x.rstrip(".,") for x in re.findall(r"\d[\d,.]*", s.replace("S&P 500", ""))]


def _side(s):
    """글 조각에서 처음 나오는 방향 낱말 → (짝 번호, 앞쪽인가). 없으면 None."""
    hits = [(m.start(), n, i == 0) for n, pair in enumerate(PAIRS) for i, w in enumerate(pair) for m in [re.search(r"(?<![가-힣])위|위(?=[에로·])" if w == "위" else re.escape(w), s)] if m]
    return min(hits)[1:] if hits else None


def turned(f, text):
    """재료와 방향이 뒤바뀐 수치 — `13.7% 상승`을 `13.7% 하락`으로 적은 것."""
    want = {}
    for piece in f["now"] + f["same"] + f["other"]:
        for m in re.finditer(r"([\d,.]+)%(포인트)?", piece):
            side = _side(piece[m.end():])
            if side:
                want.setdefault(m.group(1), set()).add(side)
    out = []
    for m in re.finditer(r"([\d,.]+)%(포인트)?", text):
        side = _side(re.split(r"[.,]\s|\d", text[m.end():m.end() + 22])[0])
        for pair, front in want.get(m.group(1), ()):
            a, b = PAIRS[pair]
            if side and side[0] == pair and side[1] != front and (pair, not front) not in want[m.group(1)]:
                out.append(f"`{m.group(1)}%` 방향이 재료({a if front else b})와 다름")
    return out


def check_text(f, title, text):
    """걸린 까닭 목록 — 비면 통과."""
    card = CC.load()
    banned = {**card["banned"], "patterns": [p for p in card["banned"]["patterns"] if "예상|전망" not in p]}
    why = CC.problems({"limits": LIMIT, "banned": banned}, title, text)
    both, rec = f"{title} {text}", f["rec"]["sent"]
    if rec not in text:
        why.append("기록 문장이 바뀜")
    parts = text.split("\n\n")
    if len(parts) != 3:
        why.append(f"문단 {len(parts)}개")
    rest = text.replace(rec, "")
    if text.count(f"{f['dir']}할 것으로 봅니다") != 1:
        why.append("전망 문장이 한 번이 아님")
    ok = set(numbers(prompt(f).split("[대상]")[1]))
    # `50일 평균` · `최근 50거래일의 평균` 처럼 풀어 쓴 기간은 재료의 기간과 같은 수라 따로 두지 않는다
    why += [f"재료에 없는 수치 {x}" for x in dict.fromkeys(numbers(both)) if x not in ok]
    why += [f"쓰지 않는 말 `{m}`" for m in dict.fromkeys(re.findall(WORDS, f"{title} {rest}"))]
    why += turned(f, rest)
    if not any(set(numbers(x)) & set(numbers(rest.split("\n\n")[-1])) for x in f["other"] if numbers(x)) and f["other"]:
        why.append("셋째 문단에 반대로 볼 수치가 없음")
    head = f["nm"].split("(")[0].split(" ")       # 업종 펀드(`미국 기술 업종 펀드(XLK)`)는 이름이 길어 업종 이름이나 코드만 있어도 된다
    if head[0] not in title and not ("(" in f["nm"] and (head[1] in title or f["code"] in title)):
        why.append("제목에 대상 이름이 없음")
    return why


def main():
    mode, src, dst = sys.argv[1:4]
    with open(src, encoding="utf-8") as fp:
        fs = json.load(fp)
    if mode == "--prompts":
        os.makedirs(dst, exist_ok=True)
        for f in fs:
            with open(os.path.join(dst, f"{f['no']}.txt"), "w", encoding="utf-8") as fp:
                fp.write(prompt(f))
        print(f"지시문 {len(fs)}개")
        return 0
    with open(dst, encoding="utf-8") as fp:
        got = json.load(fp)
    bad = 0
    for f in fs:
        g = got.get(f["no"])
        if g:
            why = check_text(f, g["title"].strip(), g["text"].strip())
            bad += bool(why)
            print(f["no"], f["name"], f["nm"], len(g["text"]), "통과" if not why else why)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
