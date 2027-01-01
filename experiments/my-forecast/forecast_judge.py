"""가상 투자자 전망 — AI 가 방향 · 자신감 · 글을 정하는 지시문 채우기와 답 검사 (재료 = forecast_mats.serve, 기획 0절 `가상 투자자 전망을 다시 짬` · 4-1a절 `글 묶음`).

    python experiments/my-forecast/forecast_judge.py --check 전망.json 답.json     # 전망 = [{no, who, tone, invest, method, nm, price, day, trigger, view, items, rec}] · 답 = {번호: AI 답}
전망 줄의 rec = {"상승": {pct, n10, sent …}, "하락": {…}} — 두 방향의 폭 · 기록 문장을 코드가 미리 세어 두고, 고른 방향의 폭 · `10번 중 n번`을 거기서 읽는다. 기록 문장은 지시문에 넣지 않는다(8판 ~) — 근거 칸의 `지난 기록`은 글의 방향이 투자법 신호와 같을 때만 싣는다(forecast_ai.evidence). 세지 못한 방향은 지시문의 `고를 수 있는 방향`에서 빠진다.
AI 답 = {dir, conf, title, open 여는 문단, good [{n 재료 번호, t 문장}], view 판단 · 전망, other [{n, t}] 반대쪽, weigh 견줌} — 묶음 제목 · 그래프는 forecast_parts 가 붙인다.
코드가 하는 일 = 재료 차림 · 문장마다 댄 재료 줄이 재료에 있고 그 쪽인지 · 그 문장이 그 줄을 쓴 것인지(날짜 · 핵심 말) · 대상 자신의 굳은 사실이 있으면 그것을 하나는 골랐는지 · view 칸이 다른 칸에 없는 일을 꺼내지 않았는지 · 여는 문단의 자리 말(긴 흐름의 평균 · 1년 최고가)이 계기의 그날 값에 있는지 · good 문장이 재료 줄을 옮기기만 하지 않았는지 · 제목이 투자법 이름 · 가벼운 재료로 되지 않았는지 · 자신감이 받침에 못 미치면 내림 · 글의 수치가 재료에 있는지 · 쓰지 않는 말.
방향과 이유는 AI 가 정한다.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "comments"), os.path.dirname(HERE)]
import characters_check as CC  # noqa: E402
import forecast_mats as M  # noqa: E402
import forecast_parts as P  # noqa: E402
from forecast_text import numbers  # noqa: E402

DAYS = 20
LIMIT = {"title_max": 30, "text_max": 900, "sentences": [5, 15]}
WORDS = (r"샀|팔았|올랐|내렸|까닭|매매|다만|올라온|떨어[졌진지]|투자자입니다|추천|확실|무조건|반드시|보장|굳은 사실|(?<!뒷)받침|재료|대상 자신|대상 회사|이어진 과정|\((?:소식|의견|확인된 사실)")
VAGUE = r"긍정적|경쟁력|성장 가능성|도움이 되|기대[됩되]|투자심리|여러 날 이어"      # 어느 소식에나 붙는 이유 · 합친 소식을 기간으로 읽은 말 — 재료 문장에 있는 말은 된다
OPEN_NO = r"투자법|조건|점검표"      # 여는 문단 = 읽는 사람의 말(그 투자법을 모른다)
OPEN_NEED = ((r"긴 흐름의 평균|장기 평균|200일 평균", "200일 평균"), (r"1년 (?:가운데|중) 가장 높은|1년 최고가", "1년 최고가"))      # 여는 문단의 자리 말 → [계기]의 그날 값에 있어야 하는 값(지시문 예시를 그 값이 없는 대상에 옮겨 쓰면 없는 사실이 된다)
EVENTS = r"실적|매출|영업이익|순이익|계약|수주|공시|배당|자사주|증자|인수|합병|소송|승인|허가|목표가|금리|환율|순매수|순매도"      # view 칸이 꺼내면 안 되는 새 일 — good · open · other 에 없는 것만 걸린다
WAYS = ("상승", "하락")


def prompt(f):
    with open(os.path.join(HERE, "forecast_judge_prompt.txt"), encoding="utf-8") as fp:
        t = fp.read()
    return t.format(who=f.get("who") or "", tone=f.get("tone") or "담담한 말투", invest=f.get("invest") or "(없음)", days=DAYS, nm=f["nm"], date=f"{int(f['day'][5:7])}월 {int(f['day'][8:])}일", price=f["price"], trigger=f["trigger"], view=f.get("view") or "(없음)",
                    up=M.lines(f["items"], "up"), down=M.lines(f["items"], "down"), flat=M.lines(f["items"], "flat"), dirs=" · ".join(w for w in WAYS if f["rec"].get(w)))


def linked(g, para, skip=()):
    """재료 줄 g 가 그 문장에 쓰였는가 — 줄의 수치가 문장에 있거나, 줄의 낱말 둘 이상(조사 한두 글자는 떼고 견줌)이 있음. 낱말이 하나뿐인 줄은 그 하나, 네 글자 넘는 낱말은 하나만 있어도 됨."""
    if set(numbers(g["text"])) & set(numbers(para)) - {str(int(g["d1"][5:7])), str(int(g["d1"][8:]))}:
        return True
    ws = M.LG.words(g["text"], skip)
    hit = sum(1 for w in ws if _hit(w, para))
    return hit >= min(2, len(ws)) or any(len(w) > 3 and w in para + para.replace(" ", "") for w in ws)      # 긴 낱말 하나(`위탁생산계약`)는 그것만으로 그 일이다


SAYING = r"소식|전해|알려|발표|밝혔|밝혀|있었|있습|확인|했습|됐습|되었|하여|따르면|규모|기록"      # 일을 전하는 말 — 이것만 보탠 문장은 재료 줄을 옮긴 것이다


def bare(g, para, skip=()):
    """그 문장이 재료 줄을 옮기기만 했는가 — 날짜 · 대상 이름 · 재료 줄에 있는 말(앞 두 글자가 같으면 같은 말) · 일을 전하는 말을 빼고 남는 낱말이 둘이 안 됨."""
    left = [w for w in re.findall(r"[0-9A-Za-z가-힣]+", para) if len(w) > 1 and not re.fullmatch(r"\d+[월일]", w) and not any(a and a in w for a in skip)
            and w[:2] not in g["text"] and not re.match(SAYING, w)]
    return len(left) < 2


def next_step(g):
    """재료 줄의 단계 가운데 아직 오지 않은 첫 단계(다음 절차 · 다음 일정) — 없으면 None."""
    return next((s for s in g.get("steps") or [] if s[2] == 2 or not s[1]), None)


def step_said(step, para):
    """그 문장이 다음 단계를 말했는가 — 날짜가 잡힌 일정은 그 날짜(`1월 28일`), 날짜 없는 절차는 이름의 낱말 하나."""
    name, day, _ = step
    if day:
        m, _, d = day.partition(".")
        return f"{int(m)}월 {int(d)}일" in para
    return any(w in para for w in name.split())


def _hit(w, para):
    """낱말이 그 글에 있는가 — 조사 한두 글자는 떼고, 띄어 쓴 것(`잠정 합의`)도 같은 말로 견준다."""
    para += " " + para.replace(" ", "")
    return w in para or (len(w) > 2 and w[:-1] in para) or (len(w) > 3 and w[:-2] in para)


def strays(f, got, skip=()):
    """view 칸이 글의 다른 칸에 없는 일을 새로 꺼냈는가 → 걸린 까닭 목록. 견주는 글 = 고른 재료 줄 · good · other 문장 · 여는 문단 · 계기 · 투자법이 본 것.
    ① 고르지 않은 재료 줄의 수치 · 낱말 둘 이상(네 글자 넘는 낱말은 하나)이 view 에만 있음 ② 일 이름(EVENTS)이 view 에만 있음."""
    view, by = str(got.get("view") or ""), {g["n"]: g for g in f["items"]}
    rows = [x for key in ("good", "other") for x in got.get(key) or [] if isinstance(x, dict)]
    picked = {x.get("n") for x in rows}
    known = " ".join([str(got.get("open") or ""), str(f.get("trigger") or ""), str(f.get("view") or ""), f["nm"], *(str(x.get("t") or "") for x in rows), *(by[n]["text"] for n in picked if n in by)])
    seen, why = set(numbers(known)), []
    for g in f["items"]:
        if g["n"] in picked:
            continue
        ws = {w for w in M.LG.words(g["text"], skip) if not w.isdigit() and _hit(w, view) and not _hit(w, known)}
        if set(numbers(g["text"])) & set(numbers(view)) - seen or len(ws) >= 2 or any(len(w) > 3 and w[:-1] in view + view.replace(" ", "") for w in ws):      # 긴 낱말 하나로 볼 때는 끝 한 글자만 뗀다(`회사채와`를 `회사`로 읽지 않게)
            why.append(f"view 칸이 good 에 쓰지 않은 {g['n']}번(`{g['text'][:24]}`)의 일을 새로 꺼냄")
    why += [f"view 칸이 good 에 쓰지 않은 일 `{m}`을 새로 꺼냄" for m in dict.fromkeys(re.findall(EVENTS, view)) if m not in known and not (m == "실적" and re.search("매출|영업이익|순이익", known))]      # `실적` = 매출 · 이익을 묶어 부른 말
    return why


def pairs(f, way, got, text):
    """문장과 근거 칸의 짝 — 걸린 까닭 목록. 문장마다 댄 재료 줄이 재료에 있고 그 쪽이며, 문장이 그 줄을 날짜 · 핵심 말로 썼는가."""
    by, why, skip = {g["n"]: g for g in f["items"]}, [], tuple(f["nm"].split("(")[0].split())
    md = lambda g: f"{int(g['d1'][5:7])}월 {int(g['d1'][8:])}일"  # noqa: E731
    for key, name, want in (("good", "같은 쪽", way), ("other", "반대쪽", WAYS[1 - WAYS.index(way)])):
        for x in got.get(key) or []:
            g = by.get(x.get("n")) if isinstance(x, dict) else None
            t = str((x or {}).get("t") or "") if isinstance(x, dict) else ""
            if not g or M.SIDE.get(g["side"]) != want:
                why.append(f"{name} 칸의 {x.get('n') if isinstance(x, dict) else x}번은 {want} 쪽 재료가 아님 · 없는 번호")
            elif md(g) not in t or not linked(g, t, skip):
                why.append(f"{name} 칸 {g['n']}번(`{g['text'][:24]}`) 문장이 그 줄의 날짜 · 핵심 말을 쓰지 않음")
            elif key == "good" and bare(g, t, skip):
                why.append(f"{name} 칸 {g['n']}번 문장이 재료 줄을 옮기기만 함 — 그 일이 {f['nm']}의 무엇을 어떻게 바꾸는지를 둘째 문장으로 붙임")
            elif (nxt := next_step(g)) and not step_said(nxt, t):
                why.append(f"{name} 칸 {g['n']}번 문장에 그 일의 다음 단계(`{M.steps_text([nxt])}`)가 없음")
    own = lambda side: [g for g in f["items"] if not g.get("layer") and M.SIDE.get(g["side"]) == side]  # noqa: E731
    used = lambda key: [by[x["n"]] for x in got.get(key) or [] if isinstance(x, dict) and x.get("n") in by]  # noqa: E731
    if own(way) and used("good") and all(g.get("layer") for g in used("good")):
        why.append("그 회사 자신의 같은 쪽 재료가 있는데 고른 줄이 모두 업종 · 시장 값")
    elif any(g["cls"] == "hard" for g in own(way)) and used("good") and not any(g["cls"] == "hard" and not g.get("layer") for g in used("good")):
        why.append(f"{f['nm']} 자신의 같은 쪽 확인된 사실 줄이 있는데 good 칸에 고른 줄이 모두 소식 · 의견")
    if used("other") and own(WAYS[1 - WAYS.index(way)]) and all(g.get("layer") for g in used("other")):
        why.append("그 회사 자신의 반대쪽 재료가 있는데 고른 줄이 모두 업종 · 시장 값")
    if used("other") and not str(got.get("weigh") or "").strip():
        why.append("반대쪽 재료를 알고도 이 방향인 이유(weigh)가 빔")
    why += strays(f, got, skip)
    why += [f"여는 문단에 읽는 사람이 모르는 말 `{m}`" for m in dict.fromkeys(re.findall(OPEN_NO, str(got.get("open") or "")))]
    why += [f"여는 문단의 `{m.group()}`은 [계기]의 그날 값에 없는 값({need}) — 그날 값에 있는 것만 풀어 씀"
            for pat, need in OPEN_NEED if (m := re.search(pat, str(got.get("open") or ""))) and need not in str(f.get("trigger") or "")]
    ends = [" ".join(x.split()[-2:]) for x in re.split(r"(?<=[다요])\.\s*", text.replace("\n", " ").strip()) if x.strip()]
    why += [f"같은 맺음말 `{e}`을 {ends.count(e)}번 되풀이" for e in dict.fromkeys(ends) if ends.count(e) > 2]
    return why


def title_off(f, got, title, skip=()):
    """제목이 재료가 아닌 것으로 됐는가 → 걸린 까닭 목록. ① 투자법 이름(`상대 모멘텀 투자`의 `상대 모멘텀`)이 제목에 있음 ② good 에 고른 가벼운 재료 줄(forecast_mats.WEAK — 수상 · 인증 · 평가 등급)의 낱말 둘 이상이 제목에 있음."""
    why, flat = [], title.replace(" ", "")
    core = re.sub(r"\s*(?:투자|매매)$", "", str(f.get("method") or "")).strip()
    if core and core.replace(" ", "") in flat:
        why.append(f"제목에 투자법 이름 `{core}` — 읽는 사람은 그 투자법을 모름. 제목은 대상 이름 + good 에 쓴 재료 하나")
    by = {g["n"]: g for g in f["items"]}
    for x in got.get("good") or []:
        g = by.get(x.get("n")) if isinstance(x, dict) else None
        if g and g["kind"] in M.WEAK and sum(1 for w in M.LG.words(g["text"], skip) if not w.isdigit() and _hit(w, title)) >= 2:
            why.append(f"제목이 가벼운 재료({g['n']}번 `{g['text'][:24]}`)로 됨 — 수상 · 인증 · 평가 등급은 제목으로 삼지 않고 good 의 다른 재료로 씀")
    return why


def check(f, got):  # 공용과 다른 일: 전망 글 답(방향 · 자신감 · 칸마다 문장과 재료 번호)을 준 재료에 대어 검사
    """AI 답 → (걸린 까닭 목록, 고친 답 {dir, conf, conf_ai, support, against, note, text}). 까닭이 비면 통과. 자신감 내림은 걸린 것이 아니라 note 에 적는다. text = 칸을 이어 붙인 글(서버에 올리는 것)."""
    way, title = got.get("dir"), str(got.get("title") or "").strip()
    if way not in WAYS or not f["rec"].get(way):
        return [f"방향이 없음 · 세지 못한 방향({way})"], None
    if not str(got.get("open") or "").strip() or not str(got.get("view") or "").strip() or not isinstance(got.get("good"), list):
        return ["open · good · view 칸이 빔"], None
    by = {g["n"]: g for g in f["items"]}
    nums = lambda key: list(dict.fromkeys(x["n"] for x in got.get(key) or [] if isinstance(x, dict) and x.get("n") in by))  # noqa: E731
    sup, agn = nums("good"), nums("other")
    conf, note = M.confidence(f["items"], way, sup, got.get("conf"))
    text = P.plain(f["items"], way, got)
    card = CC.load()
    banned = {**card["banned"], "patterns": [p for p in card["banned"]["patterns"] if "예상|전망" not in p]}
    src = prompt(f).split("[대상]")[1]
    why = [w for w in CC.problems({"limits": LIMIT, "banned": banned}, title, text)      # 재료에 있는 말(남의 의견 속 목표가 · 재료 이름의 AI)은 옮겨 써도 된다
           if not (w.startswith("금지어") and w.split("`")[1] in src)]
    view = str(got["view"])
    if text.count(f"{way}할 것으로 봅니다") != 1 or f"{way}할 것으로 봅니다" not in view or f"{WAYS[1 - WAYS.index(way)]}할 것으로 봅니다" in text:
        why.append("전망 문장은 view 칸에 한 번만 · 반대 방향 전망 문장이 있음")
    if not [n for n in sup if M.SIDE.get(by[n]["side"]) == way]:
        why.append("같은 쪽 재료 문장이 없음")
    if len(sup) > 4:
        why.append(f"같은 쪽 재료가 {len(sup)}개 — 둘에서 넷")
    if not agn and any(M.SIDE.get(g["side"]) not in (None, way) for g in f["items"]):
        why.append("반대쪽 재료가 있는데 other 칸이 빔")
    why += pairs(f, way, got, text)
    ok = {x.replace(",", "") for x in numbers(src)}
    ok |= {x.split(".")[0] for x in ok}      # 쉼표 없이 쓴 수(`2738억`) · 소수 아래를 뗀 수(`405.3%` → `405%`)는 재료의 그 수치다
    why += [f"재료에 없는 수치 {x}" for x in dict.fromkeys(numbers(f"{title} {text}")) if x.replace(",", "") not in ok]
    why += [f"쓰지 않는 말 `{m}`" for m in dict.fromkeys(re.findall(WORDS, f"{title} {text}")) if not any(m in g["text"] for g in f["items"]) and m not in f["nm"]]      # 재료 문장에 든 말(`2차전지 재료` · `주식 매매`)은 된다
    why += [f"이유가 두루뭉술한 말 `{m}`" for m in dict.fromkeys(re.findall(VAGUE, text)) if m not in src or m == "여러 날 이어"]
    if re.search(r"[가-힣](?:어요|아요|네요|에요|해요|세요|지요|죠)[.!?]|!", text):
        why.append("합니다체가 아님 · 느낌표")
    if re.search(rf"{DAYS}거래일(?! ?평균)", text):      # `20거래일 평균`은 평균의 이름이다
        why.append("전망 기간을 글에 다시 씀")
    if re.search(r"목표\s?주?가", text) and not re.search(r"목표\s?주?가", src):
        why.append("재료에 없는 목표가")
    head = f["nm"].split("(")[0].split(" ")
    if head[0] not in title and not ("(" in f["nm"] and (head[1] in title or f["nm"].split("(")[1].rstrip(")") in title)):
        why.append("제목에 대상 이름이 없음")
    why += title_off(f, got, title, tuple(head))
    return why, {"dir": way, "conf": conf, "conf_ai": got.get("conf"), "support": sup, "against": agn, "note": note, "text": text}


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
