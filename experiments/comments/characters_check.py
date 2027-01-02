"""가상 투자자 댓글 카드 — 불러오기 · AI 지시문 채우기 · 글 검사 (AI 없음, 글자 대조만).

characters.json (3판: 상한 · 금지어 · 상황별 견본) + personas.json (사람 31명) + characters_prompt.txt (지시문 틀).
사람 목록은 personas.json 이 원본이다 — load() 가 card["chars"] 로 붙인다(이름 · 그림 · 소개 한 줄).

검사 = 글 하나에 걸린 까닭 목록(빈 목록 = 통과): 금지어(banned.patterns) · 길이(제목 · 본문 · 문장 수) · 줄표.
말투는 모두 같다(공손하고 무난하게) — 사람마다 다른 말투 검사는 없다.
비슷한 글 검사(글자 3개 묶음 겹침)도 여기 있다 — 지난 글 목록은 부르는 쪽이 준다.

  python experiments/comments/characters_check.py     # 자체 시험: 카드 · 견본 글 · 그림 · 지시문
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CARD = os.path.join(HERE, "characters.json")
PEOPLE = os.path.join(HERE, "personas.json")
PROMPT = os.path.join(HERE, "characters_prompt.txt")
ANSWER = os.path.join(HERE, "characters_answer_prompt.txt")

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def load():
    """카드 + 사람 31명. chars = [{id, name, avatar, intro(서버 프로필 한 줄), p(personas.json 의 그 사람 전체)}]."""
    card = json.load(open(CARD, encoding="utf-8"))
    card["chars"] = [{"id": p["id"], "name": p["name"], "avatar": p["avatar"], "intro": p["intro"]["trait"], "p": p}
                     for p in json.load(open(PEOPLE, encoding="utf-8"))["people"]]
    return card


def sentences(text):
    return [s for s in SENT_SPLIT.split(text.strip()) if s]


def problems(card, title, text, sent=None):
    """글 하나 검사 — 길이 · 줄표 · 금지어. 답글은 제목이 없고(title=None) 문장 수를 따로 준다(sent=(1, 3))."""
    lim, out = card["limits"], []
    if title is not None and (not title or len(title) > lim["title_max"]):
        out.append(f"길이: 제목 1 ~ {lim['title_max']}자 아님")
    if len(text) > lim["text_max"]:
        out.append(f"길이: 본문 {lim['text_max']}자 넘음")
    n = len(sentences(text))
    lo, hi = sent or lim["sentences"]
    if not lo <= n <= hi + 1:   # 짧은 맺음 인사 한 문장은 봐준다
        out.append(f"길이: 문장 {n}개({lo} ~ {hi} 아님)")
    both = (title or "") + " " + text
    if "—" in both or "~" in both:
        out.append("줄표 · 물결표")
    for p in card["banned"]["patterns"]:
        m = re.search(p, both)
        if m:
            out.append(f"금지어 `{m.group(0)}`")
    return out


def _grams(s):
    s = re.sub(r"\s+", "", s)
    return {s[i:i + 3] for i in range(len(s) - 2)}


def too_similar(card, text, others):
    """다른 글(같은 캐릭터 지난 14일 · 그날 다른 캐릭터)과 글자 3개 묶음 겹침 비율 · 첫 글자가 같으면 True."""
    sim = card["similarity"]
    g = _grams(text)
    head = re.sub(r"\s+", "", text)[:sim["first_chars"]]
    for o in others:
        og = _grams(o)
        if g and og and len(g & og) / min(len(g), len(og)) > sim["trigram_overlap_max"]:
            return True
        if re.sub(r"\s+", "", o)[:sim["first_chars"]] == head:
            return True
    return False


def prompt(card, c, key_label, who, method, piece, situation, facts, material, samples, recent=(), parent=""):
    """지시문 채우기. parent = 답글일 때 붙이는 덩어리(받는 글 · 묻는 말) — 부르는 쪽이 만든다."""
    lim = card["limits"]
    return open(PROMPT, encoding="utf-8").read().format(
        name=c["name"], who=who, method=method, piece=piece, situation=situation, facts=facts,
        key_label=key_label, material=material,
        samples="\n".join(f"- {e}" for e in samples) or "(없음)",
        recent="\n".join(f"- {r}" for r in recent) or "(없음)",
        parent=f"\n{parent}\n" if parent else "",
        title_max=lim["title_max"], text_max=lim["text_max"], sent_min=lim["sentences"][0], sent_max=lim["sentences"][1])


def answer_prompt(c, who, method, brief, post, mine, reader_nick, reader):
    """독자 답글에 답하는 지시문."""
    return open(ANSWER, encoding="utf-8").read().format(
        name=c["name"], who=who, method=method, brief=brief, post=post,
        mine="\n".join(f"- {m}" for m in mine) or "(없음)", reader_nick=reader_nick, reader=reader)


def selftest():
    card, bad = load(), []
    cs, lim = card["chars"], card["limits"]
    if len(cs) != 31:
        bad.append(f"사람 {len(cs)}명")
    for k in ("id", "name", "avatar"):
        if len({c[k] for c in cs}) != len(cs):
            bad.append(f"{k} 겹침")
    if sum(lim["slots"].values()) != lim["per_day"]:
        bad.append("세 때 몫의 합 ≠ 하루 상한")
    avas = os.path.join(HERE, "output", "avatars")
    for c in cs:
        if c["avatar"] != "m" + c["id"][-2:]:
            bad.append(f"{c['name']}: 그림 {c['avatar']} (가상 투자자 얼굴 = m + 인물 번호)")
        if not os.path.exists(os.path.join(avas, c["avatar"] + ".webp")):
            bad.append(f"{c['name']}: 그림 파일 없음")
        if not 1 <= len(c["intro"]) <= 100:
            bad.append(f"{c['name']}: 소개 한 줄 {len(c['intro'])}자")
    for sit, rows in card["samples"].items():
        if sit == "note":
            continue
        if sit not in card["situations"]:
            bad.append(f"견본 `{sit}`: 상황 표에 없음")
        for i, e in enumerate(rows, 1):
            for p in problems(card, "제목", e):
                bad.append(f"견본 {sit} {i}: {p}")
    for sit in card["situations"]:
        if not card["samples"].get(sit):
            bad.append(f"상황 `{sit}`: 견본 없음")
    answer_prompt(cs[0], "(당신)", "(방식)", "(기록)", "(글)", ["앞 답글"], "독자", "왜 매수하셨나요?")
    prompt(card, cs[0], "kr-report", "(당신)", "(방식)", "(조각)", "(상황)", "(사실)", "(재료)", ["견본"], ["지난 글"], "받는 글")
    ok = problems(card, "제목", "코웨이를 매도했습니다. 정해 둔 선에 걸렸습니다. 아쉬워도 정한 대로 했습니다.")
    no = problems(card, "제목", "지금 매수하세요. 무조건 상승할 겁니다. AI 가 그랬습니다.")
    if ok or len(no) < 3:
        bad.append(f"검사 자체 시험 실패: {ok} / {no}")
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    b = selftest()
    print("\n".join(b) if b else "가상 투자자 댓글 카드 자체 시험 통과")
    sys.exit(1 if b else 0)
