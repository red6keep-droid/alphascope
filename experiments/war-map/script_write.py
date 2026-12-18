"""전장 일지 대본 길 7단계 — 코드 조립판의 빈칸을 AI 한 번으로 채우고, 검사하고, 글로 조립한다.

설계 = 비공개 `전장-일지-대본-설계.md` 3-5절 7단계 · 5절(AI 다듬기 허용 범위 · 코드 검사).
1 ~ 6단계(카드 · 갈래 · 날씨 짝 · 칸 틀)는 `pick_script.match()` 가 맡는다. 이 파일이 맡는 것은 그 뒤다.

  조립판 → fill_code()  : `{종목들}` 은 코드가 그날 종목 표에서 채운다(설계 3-3)
         → enrich()     : 칸마다 `{잇는말N}`(그날 사실을 그림 속 낱말에 빗댄 한 문장) · `{사실N}`(더하는 사실 한 문장) 줄을 끼운다
         → build()      : AI 프롬프트 한 장 — AI 는 빈칸 값만 돌려준다
         → checks()     : 뼈대 빈칸(원인 · 소식 · 다음) · 제목 · 끝 물음 — 걸리면 편 전체를 코드 조립판으로
         → soft_checks(): 더한 빈칸(잇는말 · 사실) — 걸린 문장만 뺀다
         → assemble()   : 코드가 줄에 빈칸 값을 끼워 칸 글을 만든다(장면 · 맺음 줄은 글자 그대로)
         → code_only()  : AI 답을 버리고 코드가 재료 낱말로 채운 글(다시 부르지 않는다)

칸 글은 코드가 잇는다 — AI 는 줄을 옮겨 쓰지 않으므로 장면 줄이 바뀌거나 빠질 수 없다.
여기 검사는 AI 가 채운 값이 재료 밖으로 나갔는지 · 그림에 없는 것을 말했는지만 본다.
"""
import json
import re

BLANK_AI = ("원인", "소식", "다음")      # AI 가 늘 채우는 빈칸
BLANK_CODE = ("종목들", "종목")          # 코드가 먼저 채우고, 종목 표에 방향이 없으면 AI 에게 넘기는 빈칸(설계 3-3)
BLANK_SOFT = ("잇는말", "사실")          # 칸마다 더하는 빈칸(`{잇는말1}` · `{사실2}`) — 걸리면 그 문장만 뺀다
MAX_CUT = 200                            # 한 칸 글자 수 — 넘으면 더한 사실 문장부터 뺀다
MARK = re.compile(r"\{([^{}]+)\}")
HEROES = ("상승이", "하락이", "분석이")
PRESS = re.compile(r"기자|진행자|앵커|TV|Biz|방송|증권|연구원|애널리스트|전략가|리서치")   # 말한 사람 · 언론사가 든 문장은 재료에 넣지 않는다
POINTER = re.compile(r"(?:^|\s)(?:이|그|저)\s|닿")
JOSA = (("이", "가"), ("은", "는"), ("을", "를"), ("과", "와"), ("으로", "로"))
INDEX_WORDS = ("코스피", "코스닥", "나스닥", "S&P", "다우", "지수")
STREAK_WORDS = re.compile(r"이틀째|사흘째|나흘째|닷새째|엿새째|이레째|여드레째|아흐레째|열흘째|\d+일째|연속")
NUM = re.compile(r"\d|[일이삼사오육칠팔구십백천만]+\s?(?:년|개월|거래일|건|대|명|조|억|퍼센트|%)(?![가-힣])|(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|스무|서른|열[가-힣]{1,2})\s?(?:건|개|명|번|차례|배|곳|대)(?![가-힣])")   # 한글로 푼 수도 숫자다
META = re.compile(r"상징|의미|뜻[이을은]|비유|가리키는|나타내|보여\s?[주준]")   # 빗댄 것을 풀이하는 말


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


def stocks_for(names, moves, down, limit=3):
    """그날 방향과 같은 종목 1 ~ 3개(설계 3-3) — 방향을 모르는 종목 · 지수 이름은 쓰지 않는다."""
    want = "내림" if down else "오름"
    same = [n for n in names if moves.get(n) == want and not any(w in n for w in INDEX_WORDS)]
    return same[:limit]


def join_ko(words):
    """`테슬라와 엔비디아` · `SK하이닉스와 삼성전자, 한미반도체`."""
    if not words:
        return ""
    if len(words) == 1:
        return words[0]
    two = words[0] + ("과 " if has_batchim(words[0]) else "와 ") + words[1]
    return two + "".join(", " + w for w in words[2:])


def var_bodies(src_text, market="kr"):
    """시황 글 `장을 움직인 변수` 의 본문 문장들 — 변수 제목만으로는 사실이 모자라 글이 얇아진다.

    말한 사람 · 언론사가 든 문장은 뺀다(의견은 싣지 않는다). 미국 편은 한국 이야기를 뺀다.
    """
    body = src_text.split("장을 움직인 변수", 1)[-1].split("업종과 주요 종목", 1)[0]
    out = []
    for line in body.split("\n"):
        line = line.strip()
        if not line or re.match(r"^\d+\.\s", line):
            continue
        for sen in re.split(r"(?<=[.!?])\s+", line):
            if sen and not PRESS.search(sen) and not (market == "us" and "한국" in sen):
                out.append(sen)
    return out


def blank_names(lines):
    return [m for l in lines for m in MARK.findall(l)]


def enrich(assembly, facts=True):
    """칸마다 `{잇는말N}` 줄(장면 · 조연 줄 바로 뒤) · `{사실N}` 줄(맺음 · 다음 줄 앞)을 끼운다.

    facts = 재료에 변수가 있는 날. 없는 날은 끼우지 않는다(지어낼 사실이 없다).
    """
    for c in assembly["cuts"]:
        ls, n = c.get("lines") or [], c["slot"]
        scene = c.get("scene_text")
        if not facts or scene not in ls:
            continue
        at = ls.index(c["support"]) if c.get("support") in ls else ls.index(scene)
        ls.insert(at + 1, "{잇는말%d}" % n)
        end = len(ls)
        while end > at + 2 and (ls[end - 1] in (c.get("code_lines") or []) or "{다음}" in ls[end - 1]):
            end -= 1
        ls.insert(end, "{사실%d}" % n)
        c["lines"] = ls
    for c in assembly["cuts"]:
        c["blanks"] = sorted(set(blank_names(c.get("lines", []))))
    return assembly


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
        c["blanks"] = sorted(set(blank_names(c.get("lines", []))))
    return picked


# ── 프롬프트 ───────────────────────────────────────────

HEAD = """너는 증권 뉴스 사이트의 '전장 일지' 칸에 들어갈 빈칸을 채운다. 그날 증시 시황 글을 읽은 독자가 이어서 보는, 신문 만평 같은 짧은 글이다.
글의 뼈대는 이미 짜여 있다. 칸마다 그림이 하나 있고, 그림에 맞춘 장면 줄은 미리 써 두었다. 줄을 잇는 일은 코드가 한다.
네가 할 일은 **빈칸(`{…}`)에 들어갈 말만** 그날 재료에서 골라 돌려주는 것이다. 글을 새로 쓰지 않는다.

받는 것 = 칸마다 줄 목록.
- `=` 줄 = 이미 정해진 줄(그림 장면 · 맺음). 읽기만 한다.
- `+` 줄 = 빈칸이 든 줄. 빈칸 이름마다 값을 하나씩 돌려준다.

빈칸에 넣을 것
- `{원인}` = 그날 오르내린 까닭. 재료의 머리 제목 · 한눈에 보기 · 변수 제목에 있는 말 그대로의 명사구(10자 안).
- `{소식}` = 둘째 변수의 사실 한 문장(40자 안, `~다.` 로 맺음).
- `{다음}` = 아직 안 일어난 일(관전 포인트) 하나의 이름. 끝난 일처럼 쓰지 않고 때를 바꾸지 않는다.
- `{사실1}` · `{사실2}` … = 그 칸에 더하는 사실 한 문장(40자 안, `~다.` 로 맺음). 재료(변수 본문까지)에 있는 일 하나를 그대로 옮긴다.
  재료에 쓰인 낱말로 쓴다(바꿔 쓰지 않는다 — `줄어든` 을 `감소` 로 X). 같은 칸의 다른 줄 · 다른 칸의 빈칸이 이미 말한 일은 고르지 않는다. 그날 흐름과 반대로 움직인 종목 · 업종이 재료에 있으면 그것도 좋다.
  종목이 움직인 방향은 `그날의 종목` 줄에 적힌 대로만 쓴다.
- `{잇는말1}` · `{잇는말2}` … = **그 칸의 그림과 그날 일을 잇는 한 문장**(20 ~ 45자, `~다.` 로 맺음). 이 글의 맛은 여기서 나온다.
  그 칸 `=` 장면 줄에 있는 낱말(장소 · 소품 · 날씨 · 행동) 하나를 글자 그대로 쓰고, 거기에 재료의 낱말(원인 · 그 칸의 사실) 하나를 빗댄다.
  꼴 예(다른 날 · 다른 그림): 장면 줄이 `…센 바람 속에 비탈을 미끄러져 내려갔다.` 이고 원인이 금리 인상이면 → `비탈로 밀어낸 센 바람은 금리 인상이었다.`
  재료의 일이 그림 속에서 **무엇을 했는지**를 쓴다: `(재료 낱말)이 (장면의 물건)을 (장면의 움직임)했다.` · `(장면의 물건)을 (움직임)한 것은 (재료 낱말)이었다.`
  장소 · 때 · 날씨를 일과 같다고만 쓰지 않는다(`시장은 재편이었다` · `안개는 자금 경색이었다` X — 무엇을 했는지가 없다).
  **장면 줄과 재료에 있는 낱말만으로 짓는다.** 장면 줄에 없는 물건 · 사람 · 날씨를 만들지 않는다(탱크 그림이라고 `포신` 을 만들지 않는다).
  빗댄 것을 풀이하지 않는다(`~을 상징한다` · `~을 뜻한다` · `~을 가리킨다` X). 재료에 없는 일 · 이름을 만들지 않는다. 예문을 베끼지 않는다.
  칸마다 다른 재료 낱말을 고른다. 같은 칸의 `+` 줄이 이미 말한 낱말보다 그 칸 `{사실N}` 에 넣을 일을 빗대면 더 좋다.

모든 빈칸에 지킬 것
- 숫자를 쓰지 않는다(한글로 푼 수 `육 년` 도 숫자다 — 수가 든 대목은 빼고 쓴다). 연속 일수(이틀째 · 사흘 연속)를 쓰지 않는다.
- 종목이 움직인 방향을 바꾸지 않는다(오른 종목을 무너졌다고 쓰지 않는다).
- 사라 · 팔라는 권유를 하지 않는다. 증권사 · 전문가 · 언론사 이름을 쓰지 않는다.
- `이` · `그` · `저` 로 앞말을 가리키지 않는다(`그 소식` X → 무슨 소식인지 쓴다).
- 캐릭터 이름(상승이 · 하락이 · 분석이)은 그 칸 장면 줄에 나온 캐릭터만 쓴다.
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
        lines = [f"  {'+' if MARK.search(l) else '='} {l}" for l in ls]
        out.append(f"cut{c['slot']} ({c.get('role') or '소식'})\n" + "\n".join(lines))
    return "\n\n".join(out)


def need_blanks(assembly):
    """AI 가 채워야 하는 빈칸 — 코드가 못 채운 종목 빈칸도 포함."""
    return sorted({x for c in assembly["cuts"] for x in c.get("blanks", [])})


def answer_shape(assembly):
    sh = {"blanks": {b: "..." for b in need_blanks(assembly)}}
    sh.update(title="...", alts=["...", "..."], question="...?", topic="...")
    return json.dumps(sh, ensure_ascii=False)


def names_line(names, moves):
    return "그날의 종목: " + (" · ".join(f"{n}({moves.get(n, '오르내림 모름')})" for n in names) or "없음")


def build(assembly, mat_text, date_word, prev_titles=()):
    """mat_text 에는 `그날의 종목` 줄(names_line)이 들어 있어야 한다 — 검사도 같은 글자를 본다."""
    p = [HEAD, "", f"오늘의 재료({date_word}):", "<<<", mat_text, ">>>", "",
         "코드가 짜 둔 글(빈칸 값만 돌려준다):", "", cut_block(assembly), "",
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


def in_material(value, mat_text, spare=0):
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
    return (len(out) <= spare), ("재료에 없는 말: " + ", ".join(out) if out else "낱말 모두 재료에")   # spare = 봐주는 낱말 수(바꿔 쓴 말 하나)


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
    miss = [b for b in need_blanks(assembly) if b in BLANK_CODE and not (blanks.get(b) or "").strip()]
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


def dir_wrong(value, names, moves):
    """문장 안 종목 이름 뒤 오르내림 말이 `그날의 종목` 방향과 다른 것 → [이름(방향)]."""
    out = []
    for n in names:
        if n not in value or not moves.get(n):
            continue
        tail = value.split(n, 1)[1][:30]
        if tail[:1] not in ("이", "가", "은", "는", "도", "와", "과", ",", " "):   # `엔비디아의 대안으로` 는 엔비디아가 움직인 말이 아니다
            continue
        u, d = re.search(W_UP, tail), re.search(W_DOWN, tail)
        if not u and not d:
            continue
        said = "오름" if u and (not d or u.start() < d.start()) else "내림"
        if said != moves[n]:
            out.append(f"{n}({moves[n]})")
    return out


def scene_words(cut):
    """그 칸 그림의 낱말 — 장면 줄 · 조연 줄에서 조사를 뗀 것(주인공 이름은 뺀다)."""
    out = set()
    for w in words_of((cut.get("scene_text") or "") + " " + (cut.get("support") or "")):
        t = _stem(w)
        if len(t) >= 2 and t not in HEROES and t[-1] not in VERB_END:
            out.add(t)
    return out


def soft_checks(assembly, ans, mat_text, names=(), moves=None, universe=()):
    """AI 가 채운 빈칸마다 걸린 까닭 → {빈칸 이름: 까닭}. 걸린 빈칸은 그 줄만 뺀다(편은 그대로 나간다).

    `{원인}` 이 걸리면 assemble 이 코드 값(변수 제목)으로 바꿔 넣는다. 종목 빈칸은 checks 가 본다."""
    blanks, moves, out = ans.get("blanks") or {}, moves or {}, {}
    core = [_norm(str(blanks.get(b) or "")) for b in BLANK_AI]
    seen = []
    for c in assembly["cuts"]:
        pic = " ".join(str(c.get(k) or "") for k in ("scene_text", "support", "title_part"))
        for b in c.get("blanks", []):
            if b in BLANK_CODE or b in out:
                continue
            v = str(blanks.get(b) or "").strip()
            why = None
            if not v:
                why = "값 없음"
            elif b in ("원인", "다음"):
                ok, note = in_material(v, mat_text)
                why = None if ok else note
                if ok and (NUM.search(v) or STREAK_WORDS.search(v) or len(v) > 24):
                    why = "숫자 · 연속 일수 · 길이"
            elif NUM.search(v):
                why = "숫자"
            elif STREAK_WORDS.search(v):
                why = "연속 일수"
            elif b not in ("원인", "다음") and (not re.search(r"다[.!]?$", v) or re.search(r"[습합]니다", v)):
                why = "문체 = ~다"
            elif PRESS.search(v):
                why = "증권사 · 언론사 · 전문가 말"
            elif POINTER.search(v):
                why = "가리키는 말(이 · 그 · 저) 또는 금지 낱말"
            elif dir_wrong(v, names, moves):
                why = "종목 방향 — " + ", ".join(dir_wrong(v, names, moves))
            elif b not in ("원인", "다음") and [h for h in HEROES if h in v and h not in pic]:
                why = "그 칸 그림에 없는 캐릭터"
            elif [n for n in universe if len(n) >= 2 and n in v and n not in mat_text]:
                why = "재료에 없는 종목 이름"
            elif b in ("원인", "다음"):
                pass
            elif not b.startswith("잇는말"):
                ok, note = in_material(v, mat_text, spare=2)
                if not ok:
                    why = note
                elif len(v) > 60:
                    why = f"{len(v)}자"
                elif any(x and (_norm(v) in x or x in _norm(v)) for x in [y for y in core if y != _norm(v)] + seen):
                    why = "다른 빈칸과 같은 말"
            else:
                sw = [w for w in scene_words(c) if w in v]
                mw = [t for t in (_stem(w) for w in words_of(v)) if len(t) >= 2 and t in mat_text and t not in pic]
                new = [w for w in words_of(v) if len(w) > 2 and w[-1] not in VERB_END and _stem(w) not in mat_text and _stem(w) not in pic
                       and w not in mat_text and w not in pic]
                if not 12 <= len(v) <= 60:
                    why = f"{len(v)}자"
                elif META.search(v):
                    why = "빗댄 것을 풀이함"
                elif len(new) > 1:
                    why = "장면 줄 · 재료에 없는 말: " + ", ".join(new)
                elif not sw:
                    why = "장면 줄의 낱말이 없음"
                elif not mw:
                    why = "재료의 낱말이 없음"
            if why:
                out[b] = f"{why}: {v[:60]}"
            else:
                seen.append(_norm(v))
    return out


def _two_word_overlap(a, b):
    wa = [w for w in words_of(a) if len(w) >= 2]
    wb = set(words_of(b))
    for i in range(len(wa) - 1):
        if wa[i] in wb and wa[i + 1] in wb:
            return wa[i] + " " + wa[i + 1]
    return ""


# ── 조립 ───────────────────────────────────────────────

def _sentence(v):
    v = str(v or "").strip()
    return v if not v or v[-1] in ".!?" else v + "."


def cut_text(cut, values, drop=()):
    """줄에 빈칸 값을 끼워 칸 글로 — 값이 없거나 걸린 빈칸의 줄은 뺀다. 넘치면 더한 사실 줄부터 뺀다."""
    def build(skip):
        out = []
        for l in cut.get("lines", []):
            keys = MARK.findall(l)
            if any(k in skip or not str(values.get(k) or "").strip() for k in keys):
                continue
            for k in keys:
                v = str(values[k]).strip()
                l = _sentence(v) if l == "{" + k + "}" else put(l, k, v.rstrip("."))
            out.append(l)
        return " ".join(out)
    skip = set(drop)
    text = build(skip)
    for k in [b for b in cut.get("blanks", []) if b.startswith("사실")]:
        if len(text) <= MAX_CUT:
            break
        skip.add(k)
        text = build(skip)
    return text, sorted(skip - set(drop))


def _cut_row(c, text):
    return {"n": c["slot"], "card": c["card"], "file": c.get("file"), "weather": c.get("weather"), "time": c.get("time"),
            "branch": c.get("branch"), "frame": c.get("frame"), "edit": c.get("edit"),
            "subtitle": None if c["slot"] == 1 else c.get("title_part"), "text": text}


def assemble(assembly, ans, drop=None, code=None, fails=()):
    """AI 답 → 편 꼴. 칸 글은 코드가 잇는다. drop = soft_checks 가 걸러 낸 빈칸 → 그 줄만 뺀다.

    code = code_words() 값 — `{원인}` 이 걸렸으면 이 값으로 바꿔 넣고, 제목이 걸렸으면 제목 틀에 이 값을 넣는다.
    fails = checks() 가 걸러 낸 제목 · 끝 물음 → 제목은 코드 제목, 끝 물음은 뺀다."""
    drop, code = dict(drop or {}), code or {}
    vals, cuts = dict(ans.get("blanks") or {}), []
    if "원인" in drop and code.get("원인"):
        vals["원인"] = code["원인"]
        drop["원인"] += " → 코드 값"
    used_drop = {k: v for k, v in drop.items() if not (k == "원인" and code.get("원인"))}
    bad_title = any("제목" in n for _, n, _ in fails)
    bad_q = any("물음" in n or "소재" in n for _, n, _ in fails)
    for c in assembly["cuts"]:
        text, over = cut_text(c, vals, used_drop)
        drop.update({k: f"칸 글 {MAX_CUT}자 넘음" for k in over})
        used_drop.update({k: 1 for k in over})
        cuts.append(_cut_row(c, text))
    say = assembly.get("say")
    title = (ans.get("title") or "").strip()
    if bad_title or not title:
        title = assembly["title"].replace("{소재}", vals.get("원인") or code.get("원인") or "").strip()
    return {"title": title, "alts": [] if bad_title else [t.strip() for t in (ans.get("alts") or []) if t],
            "cuts": cuts, "question": "" if bad_q else (ans.get("question") or "").strip(),
            "topic": "" if bad_q else (ans.get("topic") or "").strip(),
            "say": {"who": say["name"], "line": say["text"]} if say else None,
            "blanks": {k: v for k, v in vals.items() if k not in used_drop}, "dropped": drop,
            "title_by": "code" if bad_title else "ai", "by": "ai"}


def hard(fails):
    """편 전체를 코드 조립판으로 돌릴 걸림 — 종목 빈칸뿐. 제목 · 끝 물음은 assemble 이 따로 처리한다."""
    return [f for f in fails if "빈칸" in f[1]]


def code_words(mat, names, moves, down):
    """검사에 걸린 날 코드가 쓰는 빈칸 값 — 재료에서 그대로 뽑는다(설계 5절 4번)."""
    def name(x):   # 변수 제목만 — 주간 편은 `제목 — 본문` 이 한 줄이다
        return re.sub(r"^\d+\.\s*", "", x).split(" : ")[0].split(" — ")[0].strip()
    cause = name((mat["vars"] or [""])[0])
    news = name(mat["vars"][1]) if len(mat["vars"]) > 1 else ""
    news = news if re.search(r"다\.?$", news) else ""   # 문장이 아닌 제목은 소식 줄에 쓰지 않는다
    nxt = (mat["watch"] or [""])[0].split(" : ")[0].strip()
    picked = stocks_for(names, moves, down)
    return {"원인": cause, "소식": news, "다음": nxt,
            "종목들": join_ko(picked), "종목": picked[0] if picked else ""}


def code_only(assembly, mat, names, moves, down):
    """AI 를 쓰지 않은 글 — 빈칸은 재료 낱말, 그 밖은 조립판 그대로. 값이 없는 빈칸(잇는말 · 사실 포함)의 줄은 뺀다."""
    vals = code_words(mat, names, moves, down)
    cuts = [_cut_row(c, cut_text(c, vals)[0]) for c in assembly["cuts"]]
    say = assembly.get("say")
    title = assembly["title"].replace("{소재}", vals["원인"]).strip()
    return {"title": title, "alts": [], "cuts": cuts, "question": "", "topic": "",
            "say": {"who": say["name"], "line": say["text"]} if say else None, "blanks": vals, "by": "code"}
