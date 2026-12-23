"""전장 일지 자동화 4차 시험 — 코드가 카드 후보를 좁히고, 글쓴이가 그 안에서 카드를 고르며 쓴다.

    python experiments/war-map/diary_test4.py            # 호출 → diary-test/results4.json → 목업
    python experiments/war-map/diary_test4.py --page     # 목업만 다시(저장된 답으로 조립 · 검사)
    python experiments/war-map/diary_test4.py --prompt   # 프롬프트만 보기(호출 없음)

순서(12-04 사용자 확정, 기획 문서 0절):
  1. 코드 = 그날 숫자로 묶음 · 그림 수를 정하고, 칸마다 후보 카드 3 ~ 4장(묶음 · 계절 · 최근 안 쓴 것).
     상승한 날 둘째 칸 = 여가 칸(이긴 날의 포상). 이 시험에서는 후보를 2-6-4절 카드표에서 손으로 골랐다(CANDS).
  2. 글쓴이 = 재료 + 후보 카드를 보고 칸마다 카드 하나 · 날씨 · 밤낮을 골라 그 장면 안에서 쓴다.
  3. 코드 검사 = 3차 검사 + 카드(후보 안 · 한 편 안 장소 겹침 없음 · 카드 장소 말이 글에 · 다른 카드 장소 말 없음 ·
     날씨 · 밤낮 말이 고른 값과 어긋나지 않음 · 여가 칸은 포상으로 읽힘). 걸린 칸만 한 번 다시 쓴다.
  4. 그림(이 시험에서는 안 돌림) = 고른 카드 + 날씨 · 밤낮 → 고치기 지시는 코드가 만든다.
3차와 같은 것 = 재료 잘라 내기 · 세기 말 · 끝 물음은 코드가 붙임 · 숫자 문장 빼기. 바뀐 것 = 재료에 대표 종목 이름,
본보기 글의 종목 이름은 [종목] 으로 지움, 모델 사실 확인은 뺌(3차 13건 모두 헛짚음).
쓰는 모델 = Nemotron 3 Ultra · Qwen 3.8 27B, 편마다 두 번. 키는 .env 의 GROQ · NVIDIA 만.
"""
import html
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diary_test as D1  # noqa: E402
import diary_test2 as D2  # noqa: E402
import diary_test3 as D3  # noqa: E402

T = D1.T
WRITERS = ["nvidia-nemotron", "groq-qwen"]
RUNS = 2
MAX_WRITES = 2

# 2-6-4절 카드표에서 옮김: 번호 → (묶음, 장소, 행동, 표정, 계절, 장소 말 — 글에 나와야 할 낱말)
CARDS = {
    "X01": ("절정의 전투", "참호", "바로 옆 흰 섬광, 참호로 몸을 던짐 · 배낭 날아감", "눈 휘둥그레", "가을", ["참호"]),
    "X02": ("절정의 전투", "잠수함 안", "물 뿜는 격벽 문을 어깨로 막음", "이 악묾", "안쪽", ["잠수함", "격벽"]),
    "X03": ("절정의 전투", "추락하는 전투기", "낙하산 사출 순간", "비명", "겨울", ["전투기", "사출", "낙하산"]),
    "X04": ("절정의 전투", "공장 안", "무너지는 철골 아래로 몸을 날림", "공포", "안쪽", ["공장", "철골"]),
    "F01": ("축제", "함락한 요새 성벽 꼭대기", "깃발을 꽂으며 포효", "눈 감고 함성", "가을", ["성벽"]),
    "F06": ("축제", "군함 함교", "축포 터지는 하늘로 경례", "뿌듯", "겨울", ["군함", "함교"]),
    "F09": ("축제 · 여가", "스키장 슬로프", "점프하며 스키 폴 번쩍", "활짝 웃음", "겨울", ["스키"]),
    "F10": ("축제 · 여가", "잔칫상(치킨 · 케이크)", "치킨 두 손에 들고 음료 건배", "활짝 웃음", "가을", ["잔칫상", "잔치", "케이크", "치킨"]),
    "F11": ("축제 · 여가", "쇼핑 거리", "쇼핑백 양손 가득 들고 빙글", "활짝 웃음", "겨울", ["쇼핑"]),
    "F12": ("축제 · 여가", "관광 명소 위 열기구", "바구니에서 손 흔듦", "감탄", "가을", ["열기구"]),
    "J04": ("기쁨", "잠수함 잠망경 앞", "잠망경 보며 주먹 쥠", "씩 웃음", "안쪽", ["잠망경", "잠수함"]),
    "J05": ("기쁨", "달리는 기차 지붕", "깃발 들고 바람 맞음", "활짝 웃음", "가을", ["기차"]),
    "J07": ("기쁨", "철조망 앞", "철조망을 뛰어넘음", "결의에 찬 웃음", "겨울", ["철조망"]),
    "J08": ("기쁨", "흙길", "사이드카 오토바이 몰고 흙먼지", "신남", "가을", ["사이드카", "오토바이"]),
    "J09": ("기쁨 · 여가", "치킨집", "치킨 다리 한입", "행복", "겨울", ["치킨"]),
    "J11": ("기쁨 · 여가", "캠핑장", "모닥불에 마시멜로 굽기", "흐뭇", "가을", ["캠핑", "모닥불", "마시멜로"]),
    "J14": ("기쁨 · 여가", "길거리 시장", "떡볶이 · 어묵 들고 걸음", "신남", "겨울", ["시장", "떡볶이", "어묵"]),
    "J15": ("기쁨 · 여가", "단풍 산 정상", "정상석 옆 만세", "활짝 웃음", "가을", ["단풍", "정상석"]),
}

# 운영에서 코드가 정할 값 — 이 시험에서는 손으로(계절 = 가을 · 겨울 · 안쪽만). 칸마다 후보, 여가 칸 표시.
CANDS = {
    "1123": {"group": "절정의 전투(급락)", "slots": [["X01", "X02", "X03", "X04"], ["X01", "X02", "X03", "X04"]], "leisure": []},
    "1130": {"group": "축제(급등)", "slots": [["F01", "F06"], ["F09", "F10", "F11", "F12"], ["F01", "F06", "F09", "F10", "F11", "F12"]], "leisure": [2]},
    "1201": {"group": "기쁨(상승)", "slots": [["J04", "J05", "J07", "J08"], ["J09", "J11", "J15"]], "leisure": [2]},
    "1201kr": {"group": "기쁨(상승 나흘째)", "slots": [["J04", "J05", "J07", "J08"], ["J09", "J11", "J14", "J15"]], "leisure": [2]},
}

WEATHER = {  # 고를 수 있는 날씨 → 글에 나오면 그 날씨로 읽히는 말
    "맑음": r"맑|햇살|햇빛|해가 쨍|파란 하늘",
    "흐림": r"흐리|흐린|먹구름|구름이 낮",
    "비": r"(?<![가-힣])비[가를에는도]|빗|소나기|장대비",
    "눈": r"눈발|눈보라|눈송이|눈이 내|함박눈|눈 덮인|눈밭",
    "안개": r"안개",
}
TIMES = {"낮": r"한낮|햇살|햇빛", "노을": r"노을|해 질|저녁놀|석양", "밤": r"달빛|별빛|한밤|밤하늘"}
REWARD = r"포상|회식|휴가|상으로|축하|한턱|잔치|상을 받|선물|쉬는 날|휴식"


def card_text(cid):
    g, place, act, face, season, _ = CARDS[cid]
    return f"{cid} — 장소: {place} / 행동: {act} / 표정: {face}"


def names_in(key):
    """시황 글의 변수 문단 · 주요 종목 줄에 나온 종목 이름(나온 순서)."""
    f = D1.FACTS[key]
    src = open(os.path.join(T, "src", f["src"] + ".txt"), encoding="utf-8").read()
    if f["market"] == "us":
        src = "\n".join(x for x in src.split("\n") if "한국" not in x)
    body = src.split("장을 움직인 변수", 1)[-1].split("관전 포인트", 1)[0]
    found = []
    for n in D1.unit_names():
        if len(n) < 2 or re.search(D2.EXPERT, n):
            continue  # 증권사 · 전문가 이름은 싣지 않는다
        # 낱말 앞이 비고, 뒤는 비거나 조사 — `실효성`의 효성 · `번지며`의 번지를 거른다
        m = re.search(r"(?:(?<![가-힣A-Za-z])|(?<=원))" + re.escape(n) + r"(?=$|[^가-힣A-Za-z]|[와과가이는은을를의도만에]|[A-Z]{2,}|금융|기술|산업재|커뮤니케이션|경기|헬스|에너지|부동산|필수|소재|유틸)", body)
        if m:
            found.append((m.start(), -len(n), n))
    out = []
    for _, _, n in sorted(found):
        if not any(n in o or o in n for o in out):
            out.append(n)
    return out


def example(key):
    """본보기 = 다른 날 목표 글, 종목 이름은 [종목] 으로 지움."""
    import build_plans as BP
    d = next(x for x in BP.DAYS if x["key"] == key)
    t = json.dumps(D1.target(key), ensure_ascii=False, indent=1)
    for n in sorted(set(d["c"].get("names") or []) | {"젠슨 황"}, key=len, reverse=True):
        t = t.replace(n, "[종목]")
    return t


RULES = """너는 증권 뉴스 사이트의 '전장 일지' 칸을 쓴다. 그날 증시 시황 글을 읽은 독자가 이어서 보는, 신문 만평 같은 짧은 글이다. 증시를 전장에 빗대지만 재미가 목적이다.
칸마다 그림이 한 장 붙는다. 그림은 아래 후보 카드 가운데 네가 고른 것으로 그려진다. 글은 고른 카드의 장면과 맞아야 한다.

규칙:
1. 아래 재료에 있는 사실만 쓴다. 재료에 없는 사실 · 종목 · 사람 · 기관을 지어내지 않는다. 종목 이름은 '그날의 종목'에 있는 것만.
2. 이야기의 중심 = 그날 가장 큰 이슈 하나. 머리 제목 · 한눈에 보기 · 그날의 변수에서 그날 시장을 움직인 일(정책 · 규제 · 업종 소식 · 수급)을 하나 고른다.
   다루는 순서: 그 이슈 → 그 이슈로 웃고 운 업종 · 대표 종목 → 지수의 하루는 배경으로 한 마디. 나머지는 버린다. 종목의 움직임은 그날의 종목 줄에 오름 · 내림이 적힌 종목만 쓴다.
   지수가 몇 선을 넘었다 · 되찾았다 · 내줬다는 이슈가 아니다. 고지 · 선을 탈환했다 · 되찾았다 · 내줬다고 쓰지 않는다.
3. 이름은 실제 이름 그대로 쓴다. 증권사 · 전문가 이름은 쓰지 않는다.
4. 전장 말은 움직임과 분위기에만. 적은 없다. 죽음 · 피 · 부상을 쓰지 않는다.
5. 날짜(월 · 일)는 숫자로 쓴다(12월 17일 · 12월 중순 — `십이월`처럼 한글로 풀어 쓰지 않는다). 그 밖의 숫자는 쓰지 않는다. 숫자가 든 문장은 코드가 지운다.
6. 시점: {view}
7. 관전 포인트는 아직 안 일어난 일이다. 끝난 일처럼 쓰지 않고 때(오늘 밤 · 금요일)를 바꾸지 않는다.
8. 그림이 {n}장이다. 칸마다 2 ~ 3문장, 60 ~ 110자.
   - 칸마다 아래 후보에서 카드 하나(card)를 고르고, 날씨(weather: 맑음 · 흐림 · 비 · 눈 · 안개 중 하나)와 밤낮(time: 낮 · 노을 · 밤 중 하나)을 고른다.
   - 글은 그 카드의 장소에서, 카드의 행동 · 표정대로 움직이는 장면으로 쓴다. 카드 장소 이름을 한 번 쓴다. 다른 장소로 옮겨 가지 않는다.
   - 날씨 · 밤낮을 글에 쓸 때는 고른 값과 같게 쓴다.
   - 한 편 안에서 같은 카드 · 같은 장소를 두 번 쓰지 않는다.
   - 카드를 고를 때 그날 소식과 가장 잘 어울리는 장면을 고른다.
{slots}
9. cut1 = 그날 가장 큰 이슈가 벌어진 전투, 작은 제목 없음. 그 이슈를 카드 장면 속 사건으로 빗대어 보여 주고, 그 이슈로 움직인 종목을 넣는다. 주인공 '{hero}'가 한 번 나온다. cut1 끝에는 코드가 "{strength_sentence}" 를 붙인다 — 몇째 승리 · 패배는 네가 쓰지 않는다.
   그 밖의 칸 = 작은 제목(15자 안) + 그 이슈의 뒷이야기(그 이슈로 웃고 운 업종)나 다음에 볼 것.{leisure}
   (캐릭터: 상승이 = 불꽃 머리 병사, 하락이 = 파란 큰 귀 병사, 분석이 = 노란 새 참모)
10. question = 다음에 볼 것을 묻는 물음 한 문장(30자 안, '?' 로 끝). 코드가 마지막 칸 끝에 붙인다. 칸 글에는 물음을 쓰지 않는다.
11. {prev}
12. 제목: 그날 가장 큰 이슈를 빗댄 메타포로, 20자 안. 지수 이름(코스피 · 코스닥 · 나스닥 · S&P · 다우) · 선 숫자 · 고지를 넣지 않는다. 다른 제목 시안 2개도.
13. say = 캐릭터 한마디(숫자 없음, 25자 안). who 는 상승이 · 하락이 · 분석이 중 하나.
14. 사라 · 팔라는 권유를 하지 않는다. 규칙 · 카드 · 후보 같은 지시문 말을 글에 쓰지 않는다.
본보기(다른 날 글 — 짜임과 말투만 참고. [종목] 자리는 그날 종목이 들어갈 곳. 이 본보기는 카드를 쓰기 전 글이다):
{example}

오늘의 재료({date}):
<<<
{material}
그날의 종목: {names}
>>>

JSON 하나만 답한다:
{shape}"""


def shape(n):
    cuts = ['"cut1": {"card": "번호", "weather": "...", "time": "...", "text": "..."}'] + [
        f'"cut{i}": {{"card": "번호", "weather": "...", "time": "...", "subtitle": "...", "text": "..."}}' for i in range(2, n + 1)]
    return '{"title": "...", "alts": ["...", "..."], ' + ", ".join(cuts) + ', "question": "...?", "say": {"who": "...", "line": "..."}}'


def prompt(key):
    f, c = D1.FACTS[key], CANDS[key]
    n = len(c["slots"])
    slots = "\n".join(f"   cut{i + 1} 후보" + (" (여가 칸)" if i + 1 in c["leisure"] else "") + ":\n" +
                      "\n".join(f"     · {card_text(x)}" for x in s) for i, s in enumerate(c["slots"]))
    leisure = ("\n   여가 칸은 그날 이긴 상으로 받은 휴식 · 회식 · 축하 장면이다. '이긴 날의 포상'으로 읽히게 쓴다(예: 승전 회식을 열었다 · 하루 휴가를 받았다)."
               if c["leisure"] else "")
    prev = (f"앞 편(같은 시장)의 끝 물음은 \"{f['prev']}\" 이다. cut1 첫 문장은 그 물음에 답하듯 시작한다. 오늘 question 은 그 물음과 달라야 한다."
            if f["prev"] else "앞 편과 잇지 않는다(첫 편).")
    return RULES.format(view=D1.VIEW[f["market"]], n=n, slots=slots, hero=f["hero"], strength_sentence=D3.strength_sentence(f),
                        leisure=leisure, prev=prev, example=example(f["example"]), date=f["date"],
                        material=D3.material_text(D3.material(key)), names=" · ".join(names_in(key)) or "없음", shape=shape(n))


ECHO = D3.ECHO + ["카드", "후보", "여가 칸", "포상으로 읽"]


def other_slot_ok(c, n, cid, pool):
    """다른 칸 후보에 적힌 카드를 골랐을 때 — 칸 후보는 같은 묶음을 덜 쓴 순으로 나눈 것뿐이라 그림으로는 어느 칸에 써도 된다.
    지킬 것은 여가 칸 = 여가 카드 · 첫 칸 = 전투 카드뿐(같은 카드 · 같은 장소 두 번은 `한 편 안 장소 겹침 없음` 이 따로 막는다)."""
    if cid not in pool or cid not in CARDS:
        return False
    lei = "여가" in (CARDS[cid][0] or "")
    return lei if n in c["leisure"] else (not lei or n > 1)


def card_checks(key, raw, v, added=None):
    """칸마다 카드 검사 → [(칸 번호 1부터, 이름, 통과?, 설명)]"""
    c = CANDS[key]
    pool = {x for s in c["slots"] for x in s}
    used, out = [], []
    for i, s in enumerate(c["slots"]):
        cut = raw.get(f"cut{i + 1}") if isinstance(raw.get(f"cut{i + 1}"), dict) else {}
        cid = (cut.get("card") or "").strip().upper()[:3]
        text = v["cuts"][i]["text"] if i < len(v["cuts"]) else ""
        for a in added or []:  # 코드가 붙인 문장(세기 말 · 끝 물음)은 앞날 이야기라 날씨 · 밤낮 검사에서 뺌
            text = text.replace(a, "")
        n = i + 1
        ok_c = cid in s or other_slot_ok(c, n, cid, pool)
        out.append((n, "카드가 후보 안", ok_c, cid or "안 고름"))
        if not ok_c:
            continue
        place = CARDS[cid][1]
        out.append((n, "한 편 안 장소 겹침 없음", place not in used, place))
        used.append(place)
        keys = CARDS[cid][5]
        ptext = re.sub(r"\d[\d,]*\s?고지|바다\s?건너", "", text)   # `5,100 고지`(고지 값) · `바다 건너`(미국 시장)는 카드 장소 말이 아님 — V06 눈 덮인 고지 · V02 바다
        out.append((n, "카드 장소 말이 글에", any(k in ptext for k in keys), "/".join(keys)))
        # 이 카드 장소 글에 든 말은 빼고 셈 — C20 `공장 안 보일러 옆` 칸에 `공장`(C01 장소 말)을 써서 걸린 일(12-09 저녁 편 둘째 칸 빠짐)
        other = sorted({k for o in pool if o != cid and CARDS[o][1] != place for k in CARDS[o][5]
                        if k in ptext and k not in keys and k not in place})
        out.append((n, "다른 카드 장소 말 없음", not other, ", ".join(other) or "없음"))
        w, t = (cut.get("weather") or "").strip(), (cut.get("time") or "").strip()
        bad_w = [x for x, rx in WEATHER.items() if x != w and re.search(rx, text)]
        out.append((n, "날씨 말이 고른 날씨와 같음", w in WEATHER and not bad_w, f"고름 {w or '없음'}" + (f" · 글에 {', '.join(bad_w)}" if bad_w else "")))
        bad_t = [x for x, rx in TIMES.items() if x != t and re.search(rx, text)]
        out.append((n, "밤낮 말이 고른 밤낮과 같음", t in TIMES and not bad_t, f"고름 {t or '없음'}" + (f" · 글에 {', '.join(bad_t)}" if bad_t else "")))
        if n in c["leisure"]:
            out.append((n, "여가 칸이 포상으로 읽힘", bool(re.search(REWARD, text)), "포상 · 회식 · 휴가 · 축하 …"))
    return out


CUT_OF = {"주인공 등장": 1}
CHARS = ["상승이", "하락이", "분석이"]
CARD_HERO = {"X": "하락이", "C": "하락이", "F": "상승이", "J": "상승이", "V": "상승이", "M": "분석이"}  # 2-6-4절 묶음별 주인공
TIME_WORDS = ["다음 주", "다음 달", "내년", "지난달", "내일 밤", "내일 새벽"]  # 재료에 없으면 때를 바꾼 것


def char_in(name, text):
    """캐릭터 이름으로 쓰였나 — `금리 하락이 가팔라` · `상승이 이어졌다` 의 하락이 · 상승이(오르내림 + 조사)는 캐릭터가 아니다.
    캐릭터 = 이름 뒤에 조사(는 · 가 · 의 · 도 · 와 · 를 · 에게 · 만)나 문장 부호가 바로 붙을 때."""
    if name == "분석이":
        return name in text
    return bool(re.search(name + r"(?=[는가의도와를에만,.!?]|$)", text))


def extra_checks(key, raw, v):
    """4차 결과를 읽고 더한 검사(12-04): 그림에 없는 캐릭터 · 재료에 없는 때 말."""
    out = []
    for i, c in enumerate(v["cuts"]):
        rc = raw.get(f"cut{i + 1}") if isinstance(raw.get(f"cut{i + 1}"), dict) else {}
        cid = (rc.get("card") or "").strip().upper()[:3]
        hero = CARD_HERO.get(cid[:1])
        if cid in CARDS and hero:
            other = [x for x in CHARS if x != hero and char_in(x, c.get("text") or "")]
            out.append((i + 1, "그림에 없는 캐릭터 없음", not other, f"그림 = {hero}" + (f" · 글에 {', '.join(other)}" if other else "")))
    mat = D3.material_text(D3.material(key))
    text = D2.diary_text(v)
    hit = [w for w in TIME_WORDS if w in text and w not in mat]
    out.append((0, "재료에 없는 때 말 없음", not hit, ", ".join(hit) or "없음"))
    return out


def all_checks(key, raw):
    """조립 + 검사 → (v, info, [(칸 또는 0, 이름, 통과?, 설명)])"""
    v, info = D3.assemble(key, raw)
    r = []
    for name, y, x in D3.check(key, v, info):
        if name == "지시문 말 베끼기 없음":
            echo = [w for w in ECHO if w in D2.diary_text(v)]
            y, x = not echo, ", ".join(echo) or "없음"
        cut = CUT_OF.get(name, 0)
        if name == "주인공 등장" and not y:
            gone = [s for s in D3.sentences((raw.get("cut1") or {}).get("text") or "") if x in s]
            if gone:   # 주인공이 든 문장이 숫자 · 세기 말로 코드에 지워짐 — 이름만 주면 모델이 같은 글을 다시 씀(12-11 저녁 시험)
                x = f"{x} — 이 문장은 숫자 · 승패 말이 있어 코드가 지웠다: 「{gone[0]}」 → {x}를 숫자 없는 문장에 쓴다"
        if name == "길이" and not y:
            cut = next((i + 1 for i, c in enumerate(v["cuts"]) if len(c.get("text") or "") > D3.MAX_CUT), 0)
        r.append((cut, name, y, x))
    r += card_checks(key, raw, v, info["added"])
    r += extra_checks(key, raw, v)
    return v, info, r


FIX = """

---
네가 앞서 쓴 글:
{prev}

이 글은 아래에 걸렸다. {scope} 같은 JSON 형식으로 다시 써라(걸리지 않은 칸은 그대로 옮겨 적는다):
{issues}"""


def issue_line(key, c, a, x):
    """고쳐 쓰기 지시 한 줄. 카드가 후보 밖이면 그 칸 후보를 다시 보여 준다 — 걸림 이름만 주면 같은 카드를 또 골랐다(12-09 저녁 편 cut2 C20 세 번)."""
    line = f"- {('cut' + str(c) + ' ') if c else ''}{a}: {x}"
    slots = (CANDS.get(key) or {}).get("slots") or []
    if a == "카드가 후보 안" and c and c <= len(slots):
        line += (f" → cut{c} 카드는 이 가운데서만 고르고, 글도 고른 카드 장소 · 행동에 맞게 다시 쓴다(다른 칸 후보 카드는 쓰지 않는다):\n"
                 + "\n".join(f"     · {card_text(y)}" for y in slots[c - 1]))
    if a == "그 카드 지난번과 다른 조합":
        line += " → 이 카드는 그 조합을 쓰지 않는다. time 을 다른 값으로 바꾼다(글에 밤낮 말이 있으면 같이 고친다)"
    return line


def merge(old, new, cuts):
    """걸린 칸만 새 글에서 가져온다. cuts 가 비면 새 글 통째."""
    if not cuts:
        return new
    out = dict(old)
    for n in cuts:
        if isinstance(new.get(f"cut{n}"), dict):
            out[f"cut{n}"] = new[f"cut{n}"]
    return out


def one_run(pool, key, writer):
    base = prompt(key)
    tries, p, raw = [], base, None
    for n in range(MAX_WRITES):
        t0 = time.time()
        try:
            new = pool.generate_json(p, temperature=0.7, steps=[writer], quiet=True)
        except Exception as e:  # noqa: BLE001
            tries.append({"raw": None, "error": str(e)[:200], "sec": round(time.time() - t0, 1)})
            continue
        if raw is not None:
            new = merge(raw, new, scope_cuts)
        raw = new
        _, _, ch = all_checks(key, raw)
        fails = [(c, a, x) for c, a, y, x in ch if not y]
        tries.append({"raw": raw, "fails": fails, "sec": round(time.time() - t0, 1)})
        print(f"  {key} {writer} 쓰기 {n + 1}: 걸림 {len(fails)}", flush=True)
        if not fails:
            break
        scope_cuts = sorted({c for c, _, _ in fails if c}) if all(c for c, _, _ in fails) else []
        scope = (f"걸린 칸({', '.join(f'cut{c}' for c in scope_cuts)})만 고치고," if scope_cuts else "걸린 것만 고치고 나머지 좋은 부분은 살려,")
        issues = "\n".join(issue_line(key, c, a, x) for c, a, x in fails)
        p = base + FIX.format(prev=json.dumps({k: x for k, x in raw.items() if not k.startswith("_")}, ensure_ascii=False), scope=scope, issues=issues)  # `_` = 코드 기록(7차 제목 바꿈)
    last = next((t for t in reversed(tries) if t.get("raw")), None)
    return {"tries": tries, "pass": bool(last and not last["fails"]), "writes": len(tries)}


def run():
    D1.load_keys()
    import llm_chain as LC
    LC.CHAINS["diary-test4"] = WRITERS
    pool = LC.LLMPool("diary-test4", label="diary-test4", quiet=True)
    res = {"writers": WRITERS, "runs": RUNS, "days": {}}
    for r in range(RUNS):
        for key in CANDS:
            d = res["days"].setdefault(key, {"prompt_chars": len(prompt(key)), "names": names_in(key), "out": {}})
            for w in WRITERS:
                d["out"].setdefault(w, []).append(one_run(pool, key, w))
                json.dump(res, open(os.path.join(T, "results4.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


# ── 목업 ────────────────────────────────────────────────────

CSS = D3.CSS + """
.cols{grid-template-columns:repeat(3,minmax(280px,1fr))}
.card{font-size:.78rem;border:1px dashed var(--line);border-radius:6px;padding:4px 8px;margin:.5em 0 .2em;background:var(--chip)}
.card b{margin-right:.3em}
.cands{font-size:.82rem}.cands li{margin:.1em 0}
"""


def piece4(key, raw, v, info):
    def mark(t):
        s = html.escape(t)
        for a in info["added"]:
            s = s.replace(html.escape(a), f"<span class='add'>{html.escape(a)}</span>")
        return s
    out = ""
    for i, c in enumerate(v["cuts"]):
        rc = raw.get(f"cut{i + 1}") if isinstance(raw.get(f"cut{i + 1}"), dict) else {}
        cid = (rc.get("card") or "").strip().upper()[:3]
        lab = (f"<b>그림 {i + 1} · {cid}</b>{html.escape(CARDS[cid][1])} — {html.escape(CARDS[cid][2])} · {html.escape(CARDS[cid][3])}"
               if cid in CARDS else f"<b>그림 {i + 1}</b>카드 {html.escape(cid or '안 고름')}")
        lab += f" · <b>{html.escape(rc.get('weather') or '-')} · {html.escape(rc.get('time') or '-')}</b>"
        out += f"<div class='card'>{lab}</div>" + (f"<h4>{html.escape(c['subtitle'])}</h4>" if c.get("subtitle") else "") + f"<p>{mark(c.get('text') or '')}</p>"
    say = v.get("say") or {}
    rm = "".join(f"<div class='rm'><b>코드가 뺀 문장</b>{html.escape(s)}</div>" for s in info["removed"])
    rm += "".join(f"<div class='rm'><b>모델이 스스로 쓴 세기 말 — 코드가 뺌</b>{html.escape(s)}</div>" for s in info["dups"])
    return (f"<h2>{html.escape(v.get('title') or '')}</h2><div class='alts'>{' / '.join(html.escape(a) for a in v.get('alts') or [])}</div>"
            f"{out}{rm}<div class='say'>{html.escape(say.get('who', ''))} “{html.escape(say.get('line', ''))}”</div>")


def page():
    import build_plans as BP
    res = json.load(open(os.path.join(T, "results4.json"), encoding="utf-8"))
    tabs, days = [], []
    stat = {w: {"pass": 0, "first": 0, "n": 0, "writes": 0} for w in res["writers"]}
    for d in BP.DAYS:
        k = d["key"]
        if k not in res["days"]:
            continue
        day = res["days"][k]
        tabs.append(f'<button data-day="{k}">{d["tab"]}</button>')
        c = CANDS[k]
        cand = "".join(f"<li>그림 {i + 1}" + (" (여가)" if i + 1 in c["leisure"] else "") + ": " + " · ".join(f"{x} {html.escape(CARDS[x][1])}" for x in s) + "</li>"
                       for i, s in enumerate(c["slots"]))
        top = (f"<details class='mat'><summary>묶음 {html.escape(c['group'])} · 칸마다 카드 후보 · 재료 (프롬프트 {day['prompt_chars']:,}자)</summary>"
               f"<ul class='cands'>{cand}</ul><p>그날의 종목: {html.escape(' · '.join(day['names']) or '없음')}</p>"
               f"<p>{html.escape(D3.material_text(D3.material(k))).replace(chr(10), '<br>')}</p></details>")
        cols = [f'<div class="col goal"><span class="tag">목표 글(Claude · 카드 쓰기 전 글)</span>{D1.piece(D1.target(k))}</div>']
        for w in res["writers"]:
            blocks = []
            for i, run in enumerate(day["out"].get(w) or []):
                s = stat[w]
                s["n"] += 1
                s["writes"] += run["writes"]
                tries = run["tries"]
                last = next((t for t in reversed(tries) if t.get("raw")), None)
                if not last:
                    blocks.append(f"<div class='run'><b>{i + 1}번째 · <span class='fail'>빈 응답</span></b></div>")
                    continue
                v, info, ch = all_checks(k, last["raw"])
                fails = [(cc, a, x) for cc, a, y, x in ch if not y]
                ok = not fails
                s["pass"] += ok
                first = tries[0].get("raw")
                s["first"] += bool(first and not [1 for _, _, y, _ in all_checks(k, first)[2] if not y])
                hist = " → ".join("빈 응답" if not t.get("raw") else ("통과" if not t["fails"] else f"걸림 {len(t['fails'])}") for t in tries)
                fl = "".join(f"<li class='n'>✗ {('cut' + str(cc) + ' ') if cc else ''}{html.escape(a)} — {html.escape(str(x))}</li>" for cc, a, x in fails)
                blocks.append(f'<div class="run"><b>{i + 1}번째 · <span class="{"pass" if ok else "fail"}">{"통과" if ok else "끝내 못 통과"}</span></b>'
                              f'<div class="tries">쓰기 {run["writes"]}번: {html.escape(hist)}</div>{piece4(k, last["raw"], v, info)}'
                              f'<ul class="chk">{fl or "<li class=y>✓ 검사 전부 통과</li>"}</ul></div>')
            cols.append(f'<div class="col"><span class="tag">{D1.NAMES[w]}</span>{"".join(blocks)}</div>')
        days.append(f'<div class="day" id="d{k}">{top}<div class="cols">{"".join(cols)}</div></div>')
    rows = "".join(f"<tr><td>{D1.NAMES[w]}</td><td>{s['first']}/{s['n']}</td><td>{s['pass']}/{s['n']}</td><td>{s['writes'] / max(s['n'], 1):.1f}번</td></tr>"
                   for w, s in stat.items())
    first = BP.DAYS[0]["key"]
    js = ("function show(k){document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+k)});"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===k)})}"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){show(b.dataset.day)}});"
          f"show('{first}');")
    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>전장 일지 자동화 4차 시험</title><style>{CSS}</style></head><body><div class="wrap">
<h1>전장 일지 자동화 4차 시험 — 카드 후보 안에서 고르며 쓰기</h1>
<table class="sumt"><tr><th>쓰는 모델</th><th>첫 번에 통과</th><th>걸린 칸 다시 써서 통과</th><th>평균 쓰기 횟수</th></tr>{rows}</table>
<div class="tabs">{"".join(tabs)}</div>{"".join(days)}
<p class="cap">목업 — 편마다 모델마다 두 번(온도 0.7), 걸리면 걸린 칸만 한 번 다시 씀. 점선 상자 = 모델이 고른 카드 · 날씨 · 밤낮(그림은 이 시험에서 안 그림).
<span class="add">노란 바탕</span> = 코드가 붙인 문장(세기 말 · 끝 물음). 줄 그은 문장 = 코드가 뺀 문장. 모델 사실 확인은 하지 않음 — 검사는 코드만.</p>
</div><script>{js}</script></body></html>"""
    open(os.path.join(HERE, "output", "mock_diary_test4.html"), "w", encoding="utf-8").write(out)
    print(re.sub(r"<[^>]+>", " ", rows))


if __name__ == "__main__":
    if "--prompt" in sys.argv:
        for k in CANDS:
            print("=====", k, names_in(k))
            print(prompt(k))
        sys.exit()
    if "--page" not in sys.argv:
        run()
    page()
