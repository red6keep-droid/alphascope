"""전장 일지 대본 길 7단계 — 코드 조립판의 빈칸을 AI 한 번으로 채우고, 검사하고, 글로 조립한다.

설계 = 비공개 `전장-일지-대본-설계.md` 3-5절 7단계 · 5절(AI 다듬기 허용 범위 · 코드 검사).
1 ~ 6단계(카드 · 갈래 · 날씨 짝 · 칸 틀)는 `pick_script.match()` 가 맡는다. 이 파일이 맡는 것은 그 뒤다.

  조립판 → fill_code()  : `{종목들}` 은 코드가 그날 종목 표에서 채운다(설계 3-3)
         → build()      : AI 프롬프트 한 장(빈칸 채우기 · 다듬기만)
         → checks()     : 장면 · 맺음 문장이 글자 그대로인지 · 빈칸 값이 재료에 있는 말인지
         → assemble()   : 칸 글 · 제목 · 끝 물음 · 한마디를 갖춘 글
         → code_only()  : 검사에 걸리면 AI 답을 버리고 코드가 재료 낱말로 채운 글(다시 부르지 않는다)

AI 가 글을 처음부터 쓰지 않으므로 지금 운영 검사(카드 · 장소 · 길이 · 문체)는 코드가 보장한다.
여기 검사는 AI 가 손대면 안 되는 것을 손댔는지와, 채운 빈칸이 재료 밖으로 나갔는지만 본다.
"""
import json
import re

BLANK_AI = ("원인", "소식", "다음")      # AI 가 늘 채우는 빈칸
BLANK_CODE = ("종목들", "종목")          # 코드가 먼저 채우고, 종목 표에 방향이 없으면 AI 에게 넘기는 빈칸(설계 3-3)
JOSA = (("이", "가"), ("은", "는"), ("을", "를"), ("과", "와"), ("으로", "로"))
INDEX_WORDS = ("코스피", "코스닥", "나스닥", "S&P", "다우", "지수")
STREAK_WORDS = re.compile(r"이틀째|사흘째|나흘째|닷새째|엿새째|이레째|여드레째|아흐레째|열흘째|\d+일째|연속")
NUM = re.compile(r"\d")


# ── 코드가 채우는 빈칸 ──────────────────────────────────

def has_batchim(word):
    c = (word or " ")[-1]
    return "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28 != 0


def put(line, key, value):
    """`{종목들}이` → `삼성전자가` — 빈칸 바로 뒤 조사를 값 받침에 맞춘다."""
    mark = "{" + key + "}"
    if mark not in line:
        return line
    jong = has_batchim(value)
    if mark + "이다" in line:   # `남은 것은 {다음}이다.` — 받침이 없으면 `지표다.`(`이` → `가` 로 바꾸지 않는다)
        return line.replace(mark + "이다", value + ("이다" if jong else "다"))
    for a, b in JOSA:
        if mark + a in line:
            return line.replace(mark + a, value + (a if jong else b))
        if mark + b in line:
            return line.replace(mark + b, value + (a if jong else b))
    return line.replace(mark, value)


W_UP = r"상승|급등|올랐|올라|오르며|오르고|반등|강세|뛰었"
W_DOWN = r"하락|급락|내렸|내리며|내리고|밀렸|떨어|약세|빠졌"


def moves_in_text(names, mat_text, moves=None):
    """종목 표에 방향이 없는 종목은 재료 문장에서 읽는다(주간 편은 종목 표가 없다).

    `테슬라가 14.98% 하락하고` → 내림. 표에서 온 방향(moves)이 먼저다.
    """
    out = dict(moves or {})
    for n in names:
        if n in out:
            continue
        for m in re.finditer(re.escape(n) + r"(?:[^.\n]|\.(?=\d)){0,30}", mat_text):   # `9.85%` 의 점은 문장 끝이 아니다
            s = m.group()
            u, d = re.search(W_UP, s), re.search(W_DOWN, s)
            if not u and not d:
                continue
            out[n] = "오름" if u and (not d or u.start() < d.start()) else "내림"   # 이름에 가까운 쪽
            break
    return out


def stocks_for(names, moves, down, limit=2):
    """그날 방향과 같은 종목 1 ~ 3개(설계 3-3) — 방향을 모르는 종목 · 지수 이름은 쓰지 않는다."""
    want = "내림" if down else "오름"
    same = [n for n in names if moves.get(n) == want and not any(w in n for w in INDEX_WORDS)]
    return same[:limit]


def join_ko(words):
    return "와 ".join(words) if len(words) == 2 and not has_batchim(words[0]) else "과 ".join(words) if len(words) == 2 else words[0] if words else ""


def fill_code(assembly, names, moves, down):
    """조립판의 `{종목들}` · `{종목}` 을 코드가 채운다(종목 표에 그날 방향이 붙은 종목만).

    표에 방향이 없는 날은 빈칸을 그대로 두어 AI 가 변수 문단에서 채운다(설계 3-3). 돌려줌 = 코드가 채운 종목.
    """
    picked = stocks_for(names, moves, down)
    if picked:
        many, one = join_ko(picked), picked[0]
        for c in assembly["cuts"]:
            c["lines"] = [put(put(l, "종목들", many), "종목", one) for l in c.get("lines", [])]
    for c in assembly["cuts"]:
        c["blanks"] = sorted({b for l in c.get("lines", []) for b in BLANK_AI + BLANK_CODE if "{" + b + "}" in l})
    return picked


# ── 프롬프트 ───────────────────────────────────────────

HEAD = """너는 증권 뉴스 사이트의 '전장 일지' 칸을 다듬는다. 그날 증시 시황 글을 읽은 독자가 이어서 보는, 신문 만평 같은 짧은 글이다.
글의 뼈대는 이미 짜여 있다. 네가 할 일은 빈칸을 그날 재료에 있는 사실로 채우고, 줄을 이어 한 칸 글로 만드는 것뿐이다. 새로 쓰지 않는다.

받는 것 = 칸마다 줄 목록. 줄 앞 표시의 뜻은 이렇다.
- `=` 로 시작하는 줄 = **글자 하나도 바꾸지 않고 그대로 옮길 줄**(그림에 맞춰 미리 써 둔 장면 · 코드가 만든 맺음).
- `+` 로 시작하는 줄 = 빈칸(`{…}`)을 채워 넣을 줄.

**칸 글(cut1 · cut2 …) = 그 칸의 모든 줄을 적힌 차례대로 하나도 빼지 않고 이어 붙인 글**이다.
줄 번호 · `=` · `+` 표시는 글에 쓰지 않는다. 줄을 빼면 그림과 글이 어긋나 그 편은 나가지 못한다.

해도 되는 것
- `{원인}` · `{소식}` · `{다음}` 빈칸을 재료에 있는 말로 채운다.
- 빈칸을 채운 뒤 조사(이 · 가 · 은 · 는 · 을 · 를 · 와 · 과)를 앞말에 맞춘다.
- `+` 줄과 `=` 줄 사이에 이음말 하나(`그 사이` · `그때`)를 넣는다.
- `+` 줄 안에서 어순을 다듬는다.
- 제목의 `{소재}` 를 채우고 끝 물음을 쓴다.

하면 안 되는 것
- `=` 줄의 글자를 바꾸거나, 빼거나, 순서를 옮긴다.
- 빈칸 밖에 사실 문장을 새로 더한다.
- 숫자를 쓴다(이미 들어 있는 고지 숫자만 예외).
- 연속 일수(이틀째 · 사흘 연속)를 쓴다 — 맺음 줄이 이미 말한다.
- 종목이 움직인 방향을 바꾼다(오른 종목을 무너졌다고 쓰지 않는다).
- 캐릭터 한마디를 고친다(이미 정해져 있다).
- 사라 · 팔라는 권유를 한다. 증권사 · 전문가 이름을 쓴다.

빈칸에 넣을 것
- `{원인}` = 그날 오르내린 까닭. 재료의 머리 제목 · 한눈에 보기 · 변수 제목에 있는 말 그대로의 명사구(10자 안).
- `{소식}` = 둘째 변수의 사실 한 문장(40자 안, `~다` 로 맺음).
- `{다음}` = 아직 안 일어난 일(관전 포인트) 하나의 이름. 끝난 일처럼 쓰지 않고 때를 바꾸지 않는다.
종목 이름은 코드가 이미 넣었다. 종목을 더 넣거나 바꾸지 않는다.
"""

TAIL = """
제목 · 끝 물음
- title = 제목 틀의 `{소재}` 자리에 그날 소재를 넣은 한 문장(20자 안). 지수 이름(코스피 · 코스닥 · 나스닥 · S&P · 다우)을 넣지 않는다. 뒷말은 그대로 둔다.
- alts = 같은 틀을 쓰지 않은 다른 제목 2개(20자 안).
- question = 다음에 볼 것을 묻는 물음 한 문장(**30자 안**, '?' 로 끝). 길면 잘려 나가지 못한다.
- topic = 그 일의 이름 하나(재료에 있는 말 그대로, **2 ~ 8자**). 예: `FOMC` · `고용 보고서` · `소비자물가`.
  일을 둘 묶지 않는다(`FOMC와 실적` X). 두루뭉술한 말(`미국 증시` · `시장 흐름` · `지표`)도 아니다.
- question 안에 topic 낱말을 글자 그대로 넣는다.

JSON 하나만 답한다:
@@JSON@@"""


def cut_block(assembly):
    out = []
    for c in assembly["cuts"]:
        ls = c.get("lines", [])
        head = (f"cut{c['slot']} ({c.get('role') or '소식'}) — "
                + (f"아래 {len(ls)}줄을 차례대로 모두 이어 한 칸 글로" if len(ls) > 1 else "아래 줄이 그대로 칸 글"))
        lines = [f"  {i} {'+' if re.search(r'{[^}]+}', l) else '='} {l}" for i, l in enumerate(ls, 1)]
        out.append(head + "\n" + "\n".join(lines))
    return "\n\n".join(out)


def need_blanks(assembly):
    """AI 가 채워야 하는 빈칸 — 코드가 못 채운 종목 빈칸도 포함."""
    return sorted({x for c in assembly["cuts"] for x in c.get("blanks", [])})


def answer_shape(assembly):
    sh = {"blanks": {b: "..." for b in need_blanks(assembly)}}
    for c in assembly["cuts"]:
        sh[f"cut{c['slot']}"] = f"{len(c.get('lines', []))}줄을 모두 이은 글"
    sh.update(title="...", alts=["...", "..."], question="...?", topic="...")
    return json.dumps(sh, ensure_ascii=False)


def names_line(names, moves):
    return "그날의 종목: " + (" · ".join(f"{n}({moves.get(n, '오르내림 모름')})" for n in names) or "없음")


def build(assembly, mat_text, date_word, prev_titles=()):
    """mat_text 에는 `그날의 종목` 줄(names_line)이 들어 있어야 한다 — 검사도 같은 글자를 본다."""
    p = [HEAD, "", f"오늘의 재료({date_word}):", "<<<", mat_text, ">>>", "",
         "코드가 짜 둔 글(빈칸만 채운다):", "", cut_block(assembly), "",
         f"제목 틀: {assembly['title']}"]
    if assembly.get("say"):
        p.append(f"한마디(고치지 않음): {assembly['say']['name']} 「{assembly['say']['text']}」")
    if prev_titles:
        p.append("같은 시장 앞 편 제목: " + " · ".join(f"『{t}』" for t in prev_titles) + ". 제목은 이 제목들과 이어진 두 낱말이 겹치지 않게 짓는다.")
    p.append(TAIL.replace("@@JSON@@", answer_shape(assembly)))
    return "\n".join(p)


# ── 검사 ───────────────────────────────────────────────

def _norm(s):
    return re.sub(r"\s+", "", s or "")


def keep_lines(cut):
    """그 칸에서 글자 그대로 나가야 하는 줄(장면 · 조연 · 고지 · 맺음) = 빈칸이 없는 줄."""
    return [l for l in cut.get("lines", []) if not re.search(r"\{[^}]+\}", l)]


def words_of(text):
    return [w for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", text or "")]


JOSA_TAIL = ("으로써", "에서는", "이라는", "으로는", "에게서", "으로", "에서", "에게", "부터", "까지", "라며", "라는", "과의", "와의", "에는", "만큼", "조차", "마저")
JOSA1 = "이가은는을를의로도와과에만랑야여"
VERB_END = "다며고서어아지면나자게여듯며"


def _stem(w):
    """낱말에서 조사를 뗀다 — `변동성이` → `변동성`, `소비자물가와` → `소비자물가`."""
    for t in JOSA_TAIL:
        if w.endswith(t) and len(w) > len(t) + 1:
            return w[: -len(t)]
    if len(w) > 2 and w[-1] in JOSA1:
        return w[:-1]
    return w


def in_material(value, mat_text):
    """빈칸 값이 재료에 있는 말인가.

    `{소식}` 은 문장이라 어미 · 조사가 재료와 다를 수 있다(설계 5절 — 어순 다듬기 · 조사 맞추기는 허용).
    그래서 보는 것은 **체언**뿐이다. 용언(`위축됐다` · `커지며`)은 건너뛰고, 조사를 뗀 꼴로 재료를 다시 본다.
    재료에 없는 이름 · 기관 · 사건을 지어내면 그 낱말이 남아 걸린다.
    """
    v = _norm(value)
    if not v:
        return False, "빈칸"
    if v in _norm(mat_text):
        return True, "재료 그대로"
    out = []
    for w in words_of(value):
        if w in mat_text or w[-1] in VERB_END:
            continue
        if _stem(w) in mat_text:
            continue
        out.append(w)
    return (not out), ("재료에 없는 말: " + ", ".join(out) if out else "낱말 모두 재료에")


def checks(assembly, ans, mat, mat_text, prev_titles=(), names=(), moves=None, down=False):
    """돌려줌 = [(칸 또는 0, 이름, 설명)] — 걸린 것만. 설계 5절 `코드 검사` 1 ~ 3."""
    bad = []
    blanks = ans.get("blanks") or {}
    moves = moves or {}
    for b in BLANK_CODE:
        v = (blanks.get(b) or "").strip()
        if not v:
            continue
        inside = [n for n in names if n in v]
        if not inside:
            bad.append((0, f"빈칸 {b} 이 그날의 종목", v))
            continue
        wrong = [n for n in inside if moves.get(n) and moves[n] != ("내림" if down else "오름")]
        if wrong:
            bad.append((0, f"빈칸 {b} 움직임 방향", f"{v} — {', '.join(n + '(' + moves[n] + ')' for n in wrong)}"))
    for c in assembly["cuts"]:
        n = c["slot"]
        text = ans.get(f"cut{n}")
        if not isinstance(text, str) or not text.strip():
            bad.append((n, "칸 글 있음", "없음"))
            continue
        flat = _norm(text)
        rest = flat                     # 그대로 옮길 줄을 뺀 나머지 = AI 가 쓴 글(숫자 · 연속 일수는 여기서만 본다)
        for l in keep_lines(c):
            if _norm(l) not in flat:
                bad.append((n, "그대로 옮길 줄이 빠짐", l))
            else:
                rest = rest.replace(_norm(l), "", 1)
        if "=" in text or "※" in text or re.search(r"^\s*\d\s", text):
            bad.append((n, "줄 표시를 글에 쓰지 않음", text[:40]))
        if NUM.search(rest):
            bad.append((n, "숫자 없음(고지만 예외)", rest[:60]))
        if STREAK_WORDS.search(rest):
            bad.append((n, "연속 일수 안 씀", STREAK_WORDS.search(rest).group()))
        if re.search(r"[습합]니다|니다[.!]?$", text):
            bad.append((n, "칸 글 문체 = ~다", text[-20:]))
    for b, v in blanks.items():
        if b not in BLANK_AI:
            continue
        ok, why = in_material(v, mat_text)
        if not ok:
            bad.append((0, f"빈칸 {b} 값이 재료 안", f"{v} — {why}"))
        if NUM.search(str(v)):
            bad.append((0, f"빈칸 {b} 에 숫자 없음", str(v)))
    miss = [b for b in need_blanks(assembly) if not (blanks.get(b) or "").strip()]
    if miss:
        bad.append((0, "빈칸 값이 다 옴", " · ".join(miss)))
    title = ans.get("title") or ""
    if not title:
        bad.append((0, "제목 있음", "없음"))
    else:
        if len(title) > 24:
            bad.append((0, "제목 24자 안", f"{len(title)}자"))
        ix = [w for w in INDEX_WORDS if w in title]
        if ix:
            bad.append((0, "제목에 지수 이름 없음", ", ".join(ix)))
        for t in prev_titles:
            pair = _two_word_overlap(title, t)
            if pair:
                bad.append((0, "앞 편 제목과 두 낱말 겹침 없음", f"{t} — {pair}"))
                break
    q, topic = ans.get("question") or "", ans.get("topic") or ""
    if not q.endswith("?"):
        bad.append((0, "끝 물음이 물음꼴", q or "없음"))
    if len(q) > 34:
        bad.append((0, "끝 물음 34자 안", f"{len(q)}자"))
    if not topic or topic not in mat_text:
        bad.append((0, "끝 물음 소재가 재료 안", topic or "없음"))
    elif topic not in q:
        bad.append((0, "물음 안에 소재 낱말", f"{topic} / {q}"))
    elif len(topic) > 10:
        bad.append((0, "끝 물음 소재 10자 안", f"{topic} — {len(topic)}자"))
    elif mat["watch"] and not any(topic in w for w in mat["watch"]):
        bad.append((0, "소재가 아직 안 일어난 일", topic))
    return bad


def _two_word_overlap(a, b):
    wa = [w for w in words_of(a) if len(w) >= 2]
    wb = set(words_of(b))
    for i in range(len(wa) - 1):
        if wa[i] in wb and wa[i + 1] in wb:
            return wa[i] + " " + wa[i + 1]
    return ""


# ── 조립 ───────────────────────────────────────────────

def assemble(assembly, ans):
    """AI 답 → 편 꼴. 칸 글은 AI 가 다듬은 것, 작은 제목 · 한마디는 대본에서."""
    cuts = []
    for c in assembly["cuts"]:
        cuts.append({"n": c["slot"], "card": c["card"], "file": c.get("file"), "weather": c.get("weather"), "time": c.get("time"),
                     "branch": c.get("branch"), "frame": c.get("frame"), "edit": c.get("edit"),
                     "subtitle": None if c["slot"] == 1 else c.get("title_part"),
                     "text": (ans.get(f"cut{c['slot']}") or "").strip()})
    say = assembly.get("say")
    return {"title": (ans.get("title") or "").strip(), "alts": [t.strip() for t in (ans.get("alts") or []) if t],
            "cuts": cuts, "question": (ans.get("question") or "").strip(), "topic": (ans.get("topic") or "").strip(),
            "say": {"who": say["name"], "line": say["text"]} if say else None,
            "blanks": ans.get("blanks") or {}, "by": "ai"}


def code_words(mat, names, moves, down):
    """검사에 걸린 날 코드가 쓰는 빈칸 값 — 재료에서 그대로 뽑는다(설계 5절 4번)."""
    cause = re.sub(r"^\d+\.\s*", "", (mat["vars"] or [""])[0]).split(" : ")[0].strip()
    news = (mat["vars"][1] if len(mat["vars"]) > 1 else "").strip()
    nxt = (mat["watch"] or [""])[0].split(" : ")[0].strip()
    picked = stocks_for(names, moves, down)
    return {"원인": cause, "소식": news, "다음": nxt,
            "종목들": join_ko(picked), "종목": picked[0] if picked else ""}


def code_only(assembly, mat, names, moves, down):
    """AI 를 쓰지 않은 글 — 빈칸은 재료 낱말, 그 밖은 조립판 그대로. 빈칸 값이 없으면 그 줄을 뺀다."""
    vals = code_words(mat, names, moves, down)
    cuts = []
    for c in assembly["cuts"]:
        lines = []
        for l in c.get("lines", []):
            miss = [b for b in BLANK_AI + BLANK_CODE if "{" + b + "}" in l and not vals.get(b)]
            if miss:
                continue
            for b in BLANK_AI + BLANK_CODE:
                l = put(l, b, vals.get(b, ""))
            lines.append(l)
        cuts.append({"n": c["slot"], "card": c["card"], "file": c.get("file"), "weather": c.get("weather"), "time": c.get("time"),
                     "branch": c.get("branch"), "frame": c.get("frame"), "edit": c.get("edit"),
                     "subtitle": None if c["slot"] == 1 else c.get("title_part"), "text": " ".join(lines)})
    say = assembly.get("say")
    title = assembly["title"].replace("{소재}", vals["원인"]).strip()
    return {"title": title, "alts": [], "cuts": cuts, "question": "", "topic": "",
            "say": {"who": say["name"], "line": say["text"]} if say else None, "blanks": vals, "by": "code"}
