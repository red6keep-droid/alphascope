"""전장 일지 자동화 6차 시험 — 5차 위에 5차 글을 읽고 찾은 것 넷 + 헛걸림 하나를 고침, Nemotron 만.

    python experiments/war-map/diary_test6.py            # 호출 → diary-test/results6.json → 목업
    python experiments/war-map/diary_test6.py --page     # 목업만 다시
    python experiments/war-map/diary_test6.py --recheck  # 5차 답을 6차 검사로 다시 재 봄(호출 없음)

5차 13편을 읽고 고친 것(기획 문서 0절 `12-04 밤 집: 5차 13편을 Claude 가 읽음`):
  ① 안쪽 카드(잠수함 안 · 공장 안 · 오락실 · 치킨집 …)는 날씨 = `없음` 하나. 글에 날씨 말이 나오면 걸림.
  ② 관전 포인트 일(청문회 · 고용 보고서 · 회의 …)을 넘겼다 · 걷혔다 · 끝났다로 쓰면 걸림(제목 · 다른 제목 포함).
  ③ 한국 편 — 재료의 지난 일(머리 제목 · 한눈에 보기)에 간밤 · 밤사이 · 뉴욕이 없으면 바다 건너 바람을 까닭으로 쓰면 걸림.
  ④ 고지가 장중이면 고지 숫자 든 문장에 장중 · 내려옴 쪽 말이 있어야 함.
  헛걸림: 절정 카드(X)는 무너짐 · 섬광 장면이라 글의 먼지 · 연기를 날씨로 치지 않음.
쓰는 모델 = Nemotron 하나 × 다섯 편(11.18 미국 더함) × 두 번.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diary_test as D1  # noqa: E402
import diary_test2 as D2  # noqa: E402
import diary_test3 as D3  # noqa: E402
import diary_test4 as D4  # noqa: E402
import diary_test5 as D5  # noqa: E402

T = D1.T
CARDS = D5.CARDS

# 11.18 미국 편(12-05 더함) — `만화로 보는 증시시황` 목업(mock_float_story)의 바탕 시황 글과 같은 날.
# S&P 500 11.12 ~ 11.17 나흘 연속 하락, pick_scene = S3(하락 연속 · 하락이 · 강도 2) → 치열한 전투 묶음 2장.
D1.FACTS["1118"] = dict(src="us-1118", market="us", date="2026년 11월 17일 화요일(미국 현지)", strength="패배 (하락)",
                        words=["패배", "후퇴"], streak="나흘째 패배", hill=None, hero="하락이",
                        scene="하락 연속 — 주인공 뒤에서 쏟아지는 흙 · 파도를 버팀", cuts=2, prev=None, example="1123")
D5.SEASON_OF["1118"] = "가을"
D5.DAYS["1118"] = ("C", 2, [])
D5.DOWN.add("C")
D5.ORDER.insert(0, "1118")
ORDER = D5.ORDER

# 2-6-4절 치열한 전투 C01 ~ C21 — (장소, 행동, 표정, 계절, 장소 말). 장소 말은 이 시험에서 Claude 가 붙임.
_C = """C01|공장 안 컨베이어 사이|무너지는 선반을 피해 달림|찡그림|안쪽|컨베이어,공장
C02|참호|벽에 붙어 흙비 맞으며 버팀|입 앙다묾|가을|참호
C03|해변 모래언덕|모래주머니를 던져 쌓음|이 악묾|여름|모래언덕,모래주머니,해변
C04|철조망 밑 진흙|철조망 밑을 기어감|찡그림|봄|철조망
C05|탱크 안|흔들리는 탱크에서 조종간 붙잡음|땀 흘리며 굳음|안쪽|탱크
C06|군함 갑판|덮치는 파도에 밧줄 붙잡고 버팀|버팀|겨울|군함,갑판
C07|대포 옆|대포 반동에 귀 막고 웅크림|눈 꽉 감음|가을|대포
C08|공중전 조종석|연기 나는 날개, 조종간을 당김|굳은 얼굴|여름|조종석,조종간
C09|숲길|쓰러지는 나무 사이로 달림|눈 휘둥그레|가을|숲길
C10|눈보라 산등성이|맞바람에 몸 기울여 전진|찡그림|겨울|산등성이
C11|흔들다리|끊어지는 다리를 건너뜀|다급|봄|흔들다리
C12|물에 잠긴 거리|무릎까지 물 헤치며 무전기를 머리 위로|입 앙다묾|봄|물에 잠긴,무전기
C13|정글 강|쏟아지는 비 속 보트에서 노를 붙잡음|이 악묾|여름|정글,보트
C14|사막|고글 쓰고 모래 폭풍에 맞서 전진|찡그림|여름|사막,고글
C15|항구 크레인 아래|흔들리는 컨테이너 피해 달림|다급|가을|항구,크레인,컨테이너
C16|지하 터널|흙 떨어지는 천장 아래 등불 들고 기어감|굳은 얼굴|안쪽|터널
C17|달리는 기차 지붕|엎드려 바람에 버팀|찡그림|겨울|기차
C18|댐 위|넘치는 물 속 수문 바퀴를 돌림|이 악묾|여름|댐,수문
C19|상륙정 안|파도에 흔들리며 웅크림|긴장|봄|상륙정
C20|공장 안 보일러 옆|흰 증기 속 밸브를 잠금|땀|안쪽|보일러,밸브
C21|갈대 늪|빠진 발을 빼며 전진|찡그림|가을|갈대,늪"""
for _l in _C.split("\n"):
    _cid, _place, _act, _face, _season, _keys = _l.split("|")
    CARDS[_cid] = ("치열한 전투", _place, _act, _face, _season, _keys.split(","))
FIXED_W = {"C10": ["눈", "센 바람"], "C13": ["비", "폭우"], "C14": ["먼지", "센 바람"]}  # 장소 · 행동에 날씨가 든 카드
D4.CARD_HERO.setdefault("C", "하락이")
_names4 = D4.names_in
_NAMES = {}


def names_in(key):
    """4차 names_in 은 종목 이름 853개를 정규식으로 찾아 느림 — 날마다 한 번만."""
    if key not in _NAMES:
        _NAMES[key] = _names4(key)
    return list(_NAMES[key])


D4.names_in = names_in
GROUP_NAME = {"X": "절정의 전투(급락)", "C": "치열한 전투(하락)", "F": "축제(급등)", "J": "기쁨(상승)"}
SHARED = {"X"}  # 절정은 카드가 적어 칸끼리 후보를 나눠 씀(5차와 같음), 치열은 21장이라 칸마다 다른 후보


def candidates(key, record):
    """5차 candidates 그대로 + 치열한 전투 묶음."""
    g, n, lei = D5.DAYS[key]
    season = D5.SEASON_OF[key]
    pool = [c for c in CARDS if c[0] == g]
    order = lambda c: (record.get(c, {}).get("i", -1), D5.season_rank(c, season), c)  # noqa: E731
    slots, taken = [], set()
    for i in range(1, n + 1):
        if i in lei:
            base = [c for c in pool if c in D5.LEISURE]
        elif i == 1 or g in SHARED:
            base = [c for c in pool if c not in D5.LEISURE]
        else:
            base = pool
        base = sorted((c for c in base if c not in taken), key=order)
        inner = [c for c in base if CARDS[c][4] == "안쪽"][:2]
        rest = [c for c in base if c not in inner]
        pick = sorted(inner + rest[:4 - len(inner)], key=order)
        slots.append(pick)
        if g not in SHARED:
            taken |= set(pick)
    return {"group": GROUP_NAME[g], "slots": slots, "leisure": lei}


D5.candidates = candidates

_material3 = D3.material


def material(key):
    """미국 편은 한국 · 국내 이야기를 뺀다(5차까지는 `한국`만 — 11.18 관전 포인트에 `국내 주가`)."""
    m = _material3(key)
    if D1.FACTS[key]["market"] == "us":
        m["glance"] = [s for s in m["glance"] if "국내" not in s]
        m["watch"] = [x for x in m["watch"] if "국내" not in x]
    return m


D3.material = material

WEATHER, SAME, TIMES = D5.WEATHER, D5.SAME, D5.TIMES
INDOOR = {c for c in CARDS if CARDS[c][4] == "안쪽"}
NO_WEATHER = "없음"
WRITERS = ["nvidia-nemotron"]
RUNS = 2


# ① 안쪽 카드는 날씨 없음 ─────────────────────────────
_weathers5 = D5.weathers_for


def weathers_for(cid):
    if cid in INDOOR:
        return [NO_WEATHER]
    return FIXED_W.get(cid) or _weathers5(cid)


D5.weathers_for = weathers_for  # 5차 prompt() 의 카드별 날씨 목록도 이것을 씀


def sched_named(e, body, mat):
    """`브로드컴 실적 발표` — 재료에 `브로드컴 실적` 이 있으면 재료의 일정(글의 모든 `실적 발표` 앞에 재료에 있는 이름이 붙을 때만)."""
    head = e.split()[0]
    if head == e:
        return False
    flat = mat.replace(" ", "")
    hits = re.findall(r"([가-힣A-Za-z0-9]+)\s+" + re.escape(e), body)
    return bool(hits) and len(hits) == body.count(e) and all(
        len(w := re.sub(r"(의|가|이)$", "", h)) >= 2 and (w + head) in flat for h in hits)


def weather_checks(key, raw, v, info, record):
    """5차 날씨 · 밤낮 검사 + ① 안쪽 날씨 없음 + 절정 카드 먼지 · 연기 헛걸림 고침."""
    out = []
    for i, c in enumerate(v["cuts"]):
        rc = raw.get(f"cut{i + 1}") if isinstance(raw.get(f"cut{i + 1}"), dict) else {}
        cid = (rc.get("card") or "").strip().upper()[:3]
        if cid not in CARDS:
            continue
        text = c.get("text") or ""
        for a in info["added"]:
            text = text.replace(a, "")
        for word in re.findall(r"흙먼지|먼지|연기|물보라", CARDS[cid][2]):
            text = text.replace(word, "")
        for word in sorted([CARDS[cid][1]] + list(CARDS[cid][5]), key=len, reverse=True):
            text = text.replace(word, "")   # 카드 장소 이름에 든 날씨 말(`눈 덮인 고지` · `눈더미`)은 그림의 장소이지 고른 날씨가 아님
        if cid.startswith("X"):  # 무너짐 · 섬광 · 물기둥 장면 — 먼지 · 연기는 장면의 일부
            text = re.sub(r"흙먼지|먼지|연기|매캐", "", text)
        w, t = (rc.get("weather") or "").strip(), (rc.get("time") or "").strip()
        n = i + 1
        bad_w = [x for x, rx in WEATHER.items() if x != w and x not in SAME.get(w, ()) and re.search(rx, text)]
        if cid in INDOOR:
            out.append((n, "안쪽 카드 = 날씨 없음 · 글에 날씨 말 없음", w == NO_WEATHER and not bad_w,
                        f"고름 {w or '빈칸'}" + (f" · 글에 {', '.join(bad_w)}" if bad_w else "")))
        else:
            out.append((n, "날씨가 목록 안 · 글과 같음", w in weathers_for(cid) and not bad_w,
                        f"고름 {w or '없음'}" + (" (목록 밖)" if w not in weathers_for(cid) else "") + (f" · 글에 {', '.join(bad_w)}" if bad_w else "")))
        ok_t = t in D5.NIGHT_ONLY.get(cid, TIMES)
        bad_t = [x for x, rx in TIMES.items() if x != t and re.search(rx, text)]
        out.append((n, "밤낮이 목록 안 · 글과 같음", ok_t and not bad_t,
                    f"고름 {t or '없음'}" + ("" if ok_t else " (목록 밖)") + (f" · 글에 {', '.join(bad_t)}" if bad_t else "")))
        if cid[:1] in D5.DOWN:   # 12-11: 카드 묶음으로(되밀림 날에 빌린 치열 카드가 맑음 + 한낮으로 나감)
            out.append((n, "하락 쪽 카드 맑음 + 한낮 아님", not (w == "맑음" and t == "한낮"), f"{w} + {t}"))
        last = record.get(cid)
        if last:
            out.append((n, "그 카드 지난번과 다른 조합", (w, t) != (last["w"], last["t"]), f"지난번 {last['w']} + {last['t']}"))
    return out


# ② ~ ④ 재료와 어긋남 ─────────────────────────────
EVENTS = ["청문회", "증언", "고용 보고서", "고용 지표", "통화정책 회의", "금리 회의", "회의", "발표"]
DONE = r"뚫은|뚫었|뚫고|넘긴|넘은|넘었|넘기고|넘겨|걷고|걷힌|걷혔|걷어|끝난|끝났|끝내|마친|마쳤|통과한|통과했|무사히 지나"
OVERSEA = r"바다 건너|밤사이|간밤|미국|뉴욕"
CAUSE = r"훈풍|순풍|바람|힘입|덕에|덕분|타고|불어"
FUTURE = r"오늘 밤|청문회|회의|금리|고용|증언|발표|\?"
SCHEDULE = ["고용 보고서", "고용 지표", "실적 발표", "발언", "청문회", "연설", "의사록", "물가 지표"]
INTRADAY = r"장중|내려|물러|한 발|아래로|미끄|고지 앞"


def sentences(s):
    """마침표 · 느낌표에서만 자름 — `청문회 파도? 서핑하듯 넘었다!` 가 물음표에서 갈려 빠져나가지 않게."""
    return [x.strip() for x in re.split(r"(?<=[.!。])\s+|\n", s or "") if x.strip()]


# ⑤ 종목 오르내림(6차 첫 판에서 찾음: 11.18 브로드컴 ▲2.43% 를 `쓰러지며`)
FALL = r"쓰러|무너|꺾|곤두박질|주저앉|밀려|휩쓸|빠져나|잔가지|흔들린|내렸|내린|하락|빠졌"
RISE = r"치솟|솟구|뛰어올|날아올|올랐|오른|상승|홀로 버|버텼|선방"


def clauses(s):
    """쉼표 · `-고 ` · `-며 ` 에서 끊음 — `브로드컴만 올랐고, 마이크로소프트는 밀려났다` 를 종목마다 따로."""
    return [x for x in re.split(r",|(?<=고) |(?<=며) |(?<=가운데) |(?<=지만) |(?<=으나) |(?<=는데) ", s) if x.strip()]   # `가운데` = `브로드컴이 실적을 발표한 가운데 물가가 떠올랐다`


def day_down(key):
    return bool(re.search(r"하락|급락", D1.FACTS[key]["strength"]))


def stock_moves(key):
    """시황 글 `업종과 주요 종목` 표에서 그날의 종목마다 오름 · 내림 → {이름: '오름'|'내림'}. 표에 없으면 빠짐."""
    src = open(os.path.join(T, "src", D1.FACTS[key]["src"] + ".txt"), encoding="utf-8").read()
    body = src.split("업종과 주요 종목", 1)[-1].split("관전 포인트", 1)[0]
    body = next((x for x in body.split("\n") if "오늘 움직인 종목" in x), "")  # 종목 표 줄만(앞 문장 `매수세는 브로드컴 등…` 뒤 업종 ▼ 를 집지 않게)
    out = {}
    for n in D4.names_in(key):
        m = re.search(re.escape(n) + r".{0,80}?([▲▼])\s?\d+(?:\.\d+)?%(?!p)", body, re.S)
        if m:
            out[n] = "오름" if m.group(1) == "▲" else "내림"
    return out


def fact_checks(key, raw, v):
    out = []
    m = D3.material(key)
    mat = D3.material_text(m)
    f = D1.FACTS[key]
    body = D2.diary_text(v) + "\n" + "\n".join(raw.get("alts") or [])
    # ② 아직 안 일어난 일을 끝난 일로
    ev = [e for e in EVENTS if e in mat]
    hit = []
    for e in ev:
        for s in sentences(body):
            for mm in re.finditer(re.escape(e) + r"[^.!\n]{0,12}?(" + DONE + ")", s):
                if "우려" not in mm.group(0):  # `청문회 우려를 뚫고` = 시황 제목 그대로(우려를 뚫음), 청문회를 넘긴 것 아님
                    hit.append(s[:40])
    out.append((0, "관전 포인트 일을 끝난 일로 쓰지 않음", not hit, " / ".join(dict.fromkeys(hit)) or "없음"))
    # ③ 한국 편: 재료에 없는 바다 건너 까닭
    if f["market"] == "kr":
        past = str(m.get("head") or "") + " " + str(m.get("glance") or "")
        if not re.search(r"간밤|밤사이|뉴욕", past):
            bad = [s[:40] for s in sentences(body) if re.search(OVERSEA, s) and re.search(CAUSE, s) and not re.search(FUTURE, s)]
            out.append((0, "재료에 없는 바다 건너 까닭 없음", not bad, " / ".join(bad) or "없음"))
    # ④ 장중 고지
    hill = f.get("hill") or ""
    if "장중" in hill:
        num = re.search(r"\d[\d,]*", hill).group(0)
        bad = [s[:40] for s in sentences(body) if num in s and not re.search(INTRADAY, s)]
        out.append((0, "장중 고지를 마감처럼 쓰지 않음", not bad, " / ".join(bad) or "없음"))
    # ⑥ 재료에 없는 일정(6차 다시 돌림에서 찾음: 11.18 `내일 고용 보고서` · `연준 인사들 발언이 오늘 밤`)
    sched = [e for e in SCHEDULE if e in body and e.replace(" ", "") not in mat.replace(" ", "") and not sched_named(e, body, mat)]  # `고용 보고서` = 재료 `고용보고서`(7차 헛걸림)
    out.append((0, "재료에 없는 일정 없음", not sched, ", ".join(sched) or "없음"))
    # ⑤ 종목 오르내림과 반대 말
    moves = stock_moves(key)
    against = RISE if day_down(key) else FALL  # 표에 없는 종목은 그날 방향과 반대로 쓰지 않음
    bad = []
    for s in sentences(body):
        for c in clauses(s):
            for n in D4.names_in(key):
                if n not in c:
                    continue
                d = moves.get(n)
                before = (c[:c.index(n)].split() or [""])[-1]   # 이름 바로 앞 꾸밈말(`쓰러진 브로드컴` · `하락한 엔비디아`)은 그 종목의 움직임
                c = (before if re.search(r"[한진린른은]$", before) else "") + " " + c[c.index(n):]   # 그 밖엔 이름 뒤 말만 — `금리 하락과 엔비디아 반등` 의 하락은 엔비디아의 움직임이 아님
                if (d == "오름" and re.search(FALL, c)) or (d == "내림" and re.search(RISE, c)) or (d is None and re.search(against, c)):
                    bad.append(f"{n}({d or '표에 없음'}) {c.strip()[:30]}")
    out.append((0, "종목 오르내림과 반대로 쓰지 않음", not bad, " / ".join(bad) or "없음"))
    return out


_REC = D5._REC


def all_checks(key, raw):
    v, info, r = D5._all_checks4(key, raw)
    r = [x for x in r if x[1] not in ("날씨 말이 고른 날씨와 같음", "밤낮 말이 고른 밤낮과 같음")]
    return v, info, r + weather_checks(key, raw, v, info, _REC) + fact_checks(key, raw, v)


# 프롬프트 ─────────────────────────────
ADD_RULES = """덧붙임 규칙:
- 안쪽 카드({indoor})는 weather 를 "없음" 으로 하고, 글에 날씨(비 · 흐림 · 바람 · 맑음 …)를 쓰지 않는다.
- 관전 포인트에 있는 일(청문회 · 고용 보고서 · 회의 · 발표)은 아직 안 일어났다. 넘겼다 · 걷혔다 · 끝났다 · 통과했다고 쓰지 않는다(제목도).
- 재료에 없는 일정(고용 보고서 · 실적 발표 · 발언 · 회의 …)을 쓰지 않는다. 다음에 볼 것은 재료에 적힌 것만.
- 그날 오르고 내린 까닭은 재료의 머리 제목 · 한눈에 보기에 적힌 것만 쓴다. 거기에 없는 까닭(예: 밤사이 바다 건너 바람)을 지어내지 않는다.
{hill}- 그날의 종목 옆 (오름) · (내림)을 지킨다. 오른 종목을 쓰러졌다 · 무너졌다고, 내린 종목을 치솟았다고 쓰지 않는다. (오르내림 모름) 종목은 그날 지수와 반대로 움직였다고 쓰지 않는다.

"""
HILL_RULE = "- 고지는 장중의 일이다. '장중'이라고 쓰고, 고지에 깃발을 꽂아 지켰다고 쓰지 않는다.\n"


def prompt(key, record):
    p = D5.prompt(key, record)
    indoor = " · ".join(sorted({CARDS[c][1] for s in D4.CANDS[key]["slots"] for c in s if c in INDOOR})) or "없음"
    marker = "본보기(다른 날 글"
    assert marker in p
    hill = HILL_RULE if "장중" in (D1.FACTS[key].get("hill") or "") else ""
    p = p.replace(marker, ADD_RULES.format(indoor=indoor, hill=hill) + marker, 1)
    moves = stock_moves(key)
    names = D4.names_in(key)
    old = "그날의 종목: " + (" · ".join(names) or "없음")
    assert old in p
    return p.replace(old, "그날의 종목: " + (" · ".join(f"{n}({moves[n]})" if n in moves else f"{n}(오르내림 모름)" for n in names) or "없음"), 1)


def use():
    D5.use(D4)
    D4.all_checks = all_checks
    D5.all_checks = all_checks


# 실행 ─────────────────────────────
def run():
    D1.load_keys()
    import llm_chain as LC
    LC.CHAINS["diary-test6"] = WRITERS
    pool = LC.LLMPool("diary-test6", label="diary-test6", quiet=True)
    use()
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    path = os.path.join(T, "results6.json")
    res = json.load(open(path, encoding="utf-8")) if only and os.path.exists(path) else {"writers": WRITERS, "runs": RUNS, "days": {}}
    for k in only or []:
        res["days"].pop(k, None)
    for r in range(RUNS):
        for w in WRITERS:
            record = {}
            for i, key in enumerate(ORDER):
                if only and key not in only:
                    continue
                D4.CANDS[key] = D5.candidates(key, record)
                _REC.clear()
                _REC.update(record)
                p = prompt(key, record)
                orig = D4.prompt
                D4.prompt = lambda k, _p=p: _p
                try:
                    out = D4.one_run(pool, key, w)
                finally:
                    D4.prompt = orig
                out["cands"] = D4.CANDS[key]
                out["record_before"] = dict(record)
                last = next((t for t in reversed(out["tries"]) if t.get("raw")), None)
                for n in range(1, D5.DAYS[key][1] + 1):
                    rc = (last or {}).get("raw", {}).get(f"cut{n}") if last else None
                    if isinstance(rc, dict) and (rc.get("card") or "")[:3].upper() in CARDS:
                        record[rc["card"][:3].upper()] = {"i": i * 10 + n, "w": rc.get("weather"), "t": rc.get("time"), "day": key}
                d = res["days"].setdefault(key, {"names": D4.names_in(key), "out": {}})
                d["out"].setdefault(w, []).append(out)
                json.dump(res, open(os.path.join(T, "results6.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


def recheck():
    """5차 답(마지막 판)을 6차 검사로 — 새 검사가 5차에서 찾은 것을 잡는지."""
    use()
    res = json.load(open(os.path.join(T, "results5.json"), encoding="utf-8"))
    for k in ORDER:
        for w, runs in res["days"].get(k, {}).get("out", {}).items():
            for i, run in enumerate(runs):
                D4.CANDS[k] = run["cands"]
                _REC.clear()
                _REC.update(run["record_before"])
                last = next((t for t in reversed(run["tries"]) if t.get("raw")), None)
                if not last:
                    continue
                _, _, ch = all_checks(k, last["raw"])
                fails = [f"{('cut' + str(c) + ' ') if c else ''}{a}: {x}" for c, a, y, x in ch if not y]
                print(f"{k} {w} {i + 1}번째 —", "통과" if not fails else "\n    " + "\n    ".join(fails))


def page():
    import build_plans as BP
    use()
    res = json.load(open(os.path.join(T, "results6.json"), encoding="utf-8"))
    tabs, days = [], []
    stat = {w: {"pass": 0, "first": 0, "n": 0, "writes": 0} for w in res["writers"]}
    bp = {d["key"]: d for d in BP.DAYS}
    for k in ORDER:
        if k not in res["days"]:
            continue
        day = res["days"][k]
        tabs.append(f'<button data-day="{k}">{bp[k]["tab"] if k in bp else "11.18 미국"}</button>')
        cols = ([f'<div class="col goal"><span class="tag">목표 글(Claude · 카드 쓰기 전 글)</span>{D1.piece(D1.target(k))}</div>'] if k in bp else [])
        for w in res["writers"]:
            for i, run in enumerate(day["out"].get(w) or []):
                D4.CANDS[k] = run["cands"]
                _REC.clear()
                _REC.update(run["record_before"])
                s = stat[w]
                s["n"] += 1
                s["writes"] += run["writes"]
                tries = run["tries"]
                last = next((t for t in reversed(tries) if t.get("raw")), None)
                if not last:
                    cols.append(f"<div class='col'><span class='tag'>{D1.NAMES[w]} · {i + 1}번째</span><b class='fail'>빈 응답</b></div>")
                    continue
                v, info, ch = all_checks(k, last["raw"])
                fails = [(cc, a, x) for cc, a, y, x in ch if not y]
                ok = not fails
                s["pass"] += ok
                s["first"] += bool(tries[0].get("raw") and not [1 for _, _, y, _ in all_checks(k, tries[0]["raw"])[2] if not y])
                hist = " → ".join("빈 응답" if not t.get("raw") else ("통과" if not t["fails"] else f"걸림 {len(t['fails'])}") for t in tries)
                cand = " / ".join(f"칸{n + 1}: " + " · ".join(f"{x} {html.escape(CARDS[x][1])}" for x in sl) for n, sl in enumerate(run["cands"]["slots"]))
                used = ", ".join(f"{c}({r['day']})" for c, r in run["record_before"].items()) or "없음"
                fl = "".join(f"<li class='n'>✗ {('cut' + str(cc) + ' ') if cc else ''}{html.escape(a)} — {html.escape(str(x))}</li>" for cc, a, x in fails)
                earlier = "".join(f"<li class='n'>{j + 1}번째 쓰기 걸림: " + html.escape(" · ".join(f"{('cut' + str(c) + ' ') if c else ''}{a}" for c, a, _ in t["fails"])) + "</li>"
                                  for j, t in enumerate(tries[:-1]) if t.get("raw") and t["fails"])
                cols.append(f'<div class="col"><span class="tag">{D1.NAMES[w]} · {i + 1}번째</span><div class="run">'
                            f'<b><span class="{"pass" if ok else "fail"}">{"통과" if ok else "끝내 못 통과"}</span></b>'
                            f'<div class="tries">쓰기 {run["writes"]}번: {html.escape(hist)}</div>'
                            f'<details class="mat"><summary>후보 · 앞서 쓴 카드 · 앞선 걸림</summary><p>{cand}</p><p>앞서 쓴 카드: {html.escape(used)}</p><ul class="chk">{earlier}</ul></details>'
                            f'{D4.piece4(k, last["raw"], v, info)}<ul class="chk">{fl or "<li class=y>✓ 검사 전부 통과</li>"}</ul></div></div>')
        mat = (f"<details class='mat'><summary>재료 · 그날의 종목</summary><p>그날의 종목: {html.escape(' · '.join(day['names']))}</p>"
               f"<p>{html.escape(D3.material_text(D3.material(k))).replace(chr(10), '<br>')}</p></details>")
        days.append(f'<div class="day" id="d{k}">{mat}<div class="cols">{"".join(cols)}</div></div>')
    rows = "".join(f"<tr><td>{D1.NAMES[w]}</td><td>{s['first']}/{s['n']}</td><td>{s['pass']}/{s['n']}</td><td>{s['writes'] / max(s['n'], 1):.1f}번</td></tr>"
                   for w, s in stat.items())
    first = ORDER[0]
    js = ("function show(k){document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+k)});"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===k)})}"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){show(b.dataset.day)}});"
          f"show('{first}');")
    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>전장 일지 자동화 6차 시험</title><style>{D4.CSS}</style></head><body><div class="wrap">
<h1>전장 일지 자동화 6차 시험 — Nemotron 하나, 5차 글에서 찾은 넷을 검사에</h1>
<table class="sumt"><tr><th>쓰는 모델</th><th>첫 번에 통과</th><th>걸린 칸 다시 써서 통과</th><th>평균 쓰기 횟수</th></tr>{rows}</table>
<div class="tabs">{"".join(tabs)}</div>{"".join(days)}
<p class="cap">목업 — 편마다 두 번, 날짜 순으로 사용 기록을 이어 씀. 5차에서 더한 것: 안쪽 카드는 날씨 없음 · 관전 포인트 일을 끝난 일로 쓰지 않음 ·
재료에 없는 바다 건너 까닭 없음 · 장중 고지를 마감처럼 쓰지 않음. 점선 상자 = 고른 카드 · 날씨 · 밤낮(그림은 안 그림). <span class="add">노란 바탕</span> = 코드가 붙인 문장.</p>
</div><script>{js}</script></body></html>"""
    open(os.path.join(HERE, "output", "mock_diary_test6.html"), "w", encoding="utf-8").write(out)
    print(re.sub(r"<[^>]+>", " ", rows))


if __name__ == "__main__":
    if "--recheck" in sys.argv:
        recheck()
        sys.exit()
    if "--page" not in sys.argv:
        run()
    page()
