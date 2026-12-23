"""전장 일지 자동화 7차 시험 — 6차 위에: 이어 쓰기 사슬(소재가 있을 때만) · 6차 남은 어긋남 검사 · 미국 편 다음 볼 일.

    python experiments/war-map/diary_test7.py            # 호출 → diary-test/results7.json → 목업
    python experiments/war-map/diary_test7.py --page     # 목업만 다시
    python experiments/war-map/diary_test7.py --material # 편마다 재료 · 이을 소재만 찍어 봄(호출 없음)

날짜 = 같은 시장 이어지는 다섯 날씩, 발행 순서대로 사슬:
  한국 11.30 → 12.01 → 12.02 → 12.03 → 12.04 · 미국 12.01 → 12.02 → 12.03 → 12.04 → 12.05 (시황 글 발행 날짜).
이어 쓰기(기획 2-3절, 12-05 사용자 = 소재가 있을 때만):
  쓸 때 끝 물음과 함께 그 소재 낱말(topic)을 받음 → 다음 편(같은 시장)의 머리 제목 · 변수 제목에 그 낱말이 나오면
  cut1 첫 문장이 앞 편 물음을 받고, 안 나오면 잇지 않음(앞 편 이야기 X). 잇느냐는 코드가 정함.
  한눈에 보기는 보지 않음 — `오늘 밤 발표될 고용보고서` 처럼 아직 답이 없는 일이 다시 나오기 때문.
6차 남은 어긋남 → 검사 · 지시:
  ① 나란히 적힌 두 일을 원인으로 이음 = 지시만(코드로 못 잡음, Claude 가 읽음)
  ② 일정의 때를 바꿈(그날 밤 청문회 → `내일의 변수`) = 검사
  ③ 장중 고지를 제목에서 넘었다고 = 검사(제목 · 다른 제목)
  ④ 날씨 · 밤낮 값 이름을 그대로(`맑음 한낮의 하늘`) = 검사
  ⑤ 시황 글의 연속 일수 오류를 옮김(`닷새 연속 오르던` — 실제 사흘) = 검사(코드 연속 값과 다른 일수)
  미국 편: 한눈에 보기의 한국 독자용 문장을 버리지 않고 `다음 볼 일` 줄로 넘김(11.18 `장 마감 뒤 엔비디아 호실적`이 빠졌던 것),
  관전 포인트는 `한국장 첫 반응` 줄만 빼고 국내 말이 든 줄은 앞 이름만 남김. 미국 편 글에 한국 이야기가 나오면 걸림.
실내 카드 = 안쪽 + 치킨집 · 카페 · 잔칫상 · 작전 천막(pick_cards 와 같게) — 6차 남은 물음 J09.
대치 묶음(보합 날 · 분석이) M01 ~ M27 을 시험 카드로.
7차 마무리(12-06):
  ① 제목은 코드가 고름 — 제목 · 다른 제목 가운데 걸림이 가장 적은 것, 걸림을 더하는 다른 제목은 뺌(fix_titles, 모델 원래 제목 = raw["_code_titles"])
  ② 이음 지시에 오늘 재료에서 그 낱말이 든 줄을 그대로 줌 + 앞 물음 낱말이 이음 문장에 있는데 오늘 사실 재료에 없으면 걸림(12.05 `금리 인하 기대`)
  ③ 첫 칸에 그날 종목 이름 · 머리 제목 · 변수 제목 낱말 하나 이상(12.04 미국 `잠수함 소나실 … 제자리 대치다.`만)
  숫자 검사 = 고지 값만, 고지 값 수까지(12.04 한국 5,500 · 5,300 이 1개 제한에 걸리던 것)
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
import diary_test6 as D6  # noqa: E402

T = D1.T
CARDS = D5.CARDS

# ── 날짜 ─────────────────────────────────────────────
# 장면 번호 = pick_scene b 순서(12-05 지수 시세로 계산): 미국 12.01 S1 · 12.02 M1 · 12.03 M1 · 12.04 D1 / 한국 12.02 S2 · 12.03 U3 · 12.04 D3
_NEW = {
    "1202us": dict(src="us-1202", market="us", date="2026년 12월 1일 화요일(미국 현지)", strength="승리 (상승)", words=["승리", "전진"],
                   streak="사흘째 승리", hill=None, hero="상승이", scene="연속 승리 — 함성 지르며 달려 나가는 장면", cuts=2, example="1130"),
    "1203us": dict(src="us-1203", market="us", date="2026년 12월 2일 수요일(미국 현지)", strength="제자리 대치 (보합)", words=["대치", "제자리"],
                   streak="제자리 대치", hill=None, hero="분석이", scene="대치 — 분석이가 살피며 기다리는 장면", cuts=2, example="1130"),
    "1204us": dict(src="us-1204", market="us", date="2026년 12월 3일 목요일(미국 현지)", strength="제자리 대치 (보합)", words=["대치", "제자리"],
                   streak="제자리 대치", hill=None, hero="분석이", scene="대치 — 분석이가 살피며 기다리는 장면", cuts=2, example="1130"),
    "1205us": dict(src="us-1205", market="us", date="2026년 12월 4일 금요일(미국 현지)", strength="패배 (하락)", words=["패배", "후퇴"],
                   streak="패배", hill=None, hero="하락이", scene="하락 — 주인공이 버티는 장면", cuts=3, example="1123"),
    "1202kr": dict(src="kr-1202", market="kr", date="2026년 12월 2일 수요일", strength="승리 (상승)", words=["승리", "전진"],
                   streak="닷새째 승리", hill="5,300 고지에 다시 올라섬", hero="상승이", scene="연속 승리 닷새째 — 축제 장면", cuts=2, example="1130"),
    "1203kr": dict(src="kr-1203", market="kr", date="2026년 12월 3일 목요일", strength="대승 (급등)", words=["대승", "승리", "전진"],
                   streak="엿새째 승리", hill="5,500 고지를 넘어섬", hero="상승이", scene="급등 — 축제 장면", cuts=2, example="1130"),
    "1204kr": dict(src="kr-1204", market="kr", date="2026년 12월 4일 금요일", strength="크게 진 하루 (급락)", words=["크게", "패배", "진 하루", "후퇴"],
                   streak="엿새 만의 패배", hill="5,500 고지를 내주고 5,300 고지 아래로 밀려남", hero="하락이",
                   scene="급락 — 충격이 주인공 바로 옆에 떨어지는 장면", cuts=2, example="1123"),
}
for _k, _f in _NEW.items():
    _f["prev"] = None
    D1.FACTS[_k] = _f
D5.SEASON_OF.update({k: "겨울" for k in _NEW})
D5.DAYS.update({"1202us": ("J", 2, [2]), "1203us": ("M", 2, []), "1204us": ("M", 2, []), "1205us": ("C", 3, []),
                "1202kr": ("F", 2, [2]), "1203kr": ("F", 2, [2]), "1204kr": ("X", 2, [])})
ORDER = ["1130", "1201", "1201kr", "1202us", "1202kr", "1203us", "1203kr", "1204us", "1204kr", "1205us"]  # 발행 순서
TAB = {"1130": "11.30 한국", "1201": "12.01 미국", "1201kr": "12.01 한국", "1202us": "12.02 미국", "1202kr": "12.02 한국",
       "1203us": "12.03 미국", "1203kr": "12.03 한국", "1204us": "12.04 미국", "1204kr": "12.04 한국", "1205us": "12.05 미국"}

# 2-6-4절 대치 M01 ~ M27 — (장소, 행동, 표정, 계절, 장소 말). 장소 말은 이 시험에서 Claude 가 붙임.
_M = """M01|작전 천막|지도 위 말을 옮김|골똘|겨울|작전 천막,천막
M02|잠수함 소나실|헤드폰 끼고 귀 기울임|집중|안쪽|잠수함,소나
M03|망루|망원경으로 살핌|덤덤|가을|망루
M04|레이더실|화면의 점을 바라봄|눈 가늘게|안쪽|레이더
M05|안개 낀 나루|막대로 물살을 잼|갸웃|봄|나루
M06|갈림길 이정표|지도와 이정표를 번갈아 봄|어리둥절|가을|갈림길,이정표
M07|등대 꼭대기|바다를 살핌|덤덤|겨울|등대
M08|정찰기 조종석|구름 사이로 아래를 살핌|집중|여름|정찰기,조종석
M09|풀숲|엎드려 쌍안경|숨죽임|여름|풀숲
M10|기차역 승강장|회중시계 보며 기다림|기다림|겨울|기차역,승강장
M11|카페 창가|신문 보며 차 한 잔|덤덤|가을|카페
M12|호숫가|낚싯대 드리우고 찌를 바라봄|느긋한 기다림|봄|호숫가,낚싯대
M13|모닥불 옆|체스판 앞에서 수를 고민|고민|겨울|모닥불,체스
M14|다리 밑|등불 들고 살핌|긴장|가을|다리 밑
M15|활주로 옆|새벽 출발 채비, 배낭 끈 조임|결의|봄|활주로
M16|해변 초소|밀물 보며 모래시계|기다림|여름|초소,모래시계
M17|해안 절벽 위|쌍안경으로 수평선|덤덤|여름|절벽
M18|산장 창가|눈 내리는 창밖 보며 지도|골똘|겨울|산장
M19|기상 관측소|풍향계 · 기압계 들여다봄|갸웃|봄|관측소,풍향계,기압계
M20|원두막|부채질하며 먼 하늘 봄|느긋|여름|원두막
M21|작전 서고|책 더미 속 자료 찾기|집중|안쪽|서고
M22|갈대 습지 보트|노 멈추고 귀 기울임|숨죽임|가을|습지,보트
M23|산 능선|손가락 들어 바람 방향 잼|갸웃|가을|능선
M24|열기구 바구니|망원경으로 아래를 살핌|덤덤|봄|열기구
M25|통신실|무전기 다이얼 돌림|집중|안쪽|통신실,무전기
M26|다리 난간|물살 보며 동전 던지기|고민|봄|난간
M27|눈 덮인 참호|손 녹이며 하늘 봄|덤덤|겨울|참호"""
for _l in _M.split("\n"):
    _cid, _place, _act, _face, _season, _keys = _l.split("|")
    CARDS[_cid] = ("대치", _place, _act, _face, _season, _keys.split(","))
D6.FIXED_W.update({"M05": ["안개"], "M18": ["눈"], "M27": ["눈"]})  # 장소 · 행동에 날씨가 든 카드
D6.GROUP_NAME["M"] = "대치(보합)"
# 실내 = 안쪽 + 창밖만 보이는 곳(pick_cards 의 indoor 와 같은 말) — 날씨 없음
D6.INDOOR.update(c for c in CARDS if any(w in CARDS[c][1] for w in ("치킨집", "카페", "잔칫상", "작전 천막")))
INDOOR = D6.INDOOR

# ── 재료: 미국 편 다음 볼 일 ─────────────────────────────
KR_WORD = r"한국|국내"


def material(key):
    """3차 재료 + 미국 편: 한국 독자용 문장을 버리지 않고 next 로, 관전 포인트는 `한국장 첫 반응`만 빼고 국내 줄은 앞 이름만."""
    f = D1.FACTS[key]
    lines = [x.strip() for x in open(os.path.join(T, "src", f["src"] + ".txt"), encoding="utf-8").read().split("\n")]
    head = lines[0].split(":", 1)[-1].strip()
    glance = lines[lines.index("한눈에 보기") + 1]
    j = lines.index("장을 움직인 변수")
    k = next(n for n, x in enumerate(lines) if x == "업종과 주요 종목")
    vars_ = [re.sub(r"^\d+\.\s*", "", x) for x in lines[j + 1:k] if re.match(r"^\d+\.\s", x)]
    # 수집기 글의 points 가 비면 발행 화면에 관전 포인트 구획이 없다(12-21 저녁) — 빈 목록으로 씀
    w = next((n for n, x in enumerate(lines) if x.endswith("관전 포인트")), None)
    e = next((n for n, x in enumerate(lines) if x == "함께 보는 페이지"), len(lines))
    watch = [x for x in lines[w + 1:e] if x] if w is not None else []
    gl = D3.sentences(glance)
    nxt = []
    if f["market"] == "us":
        nxt = [s for s in gl if re.search(KR_WORD, s)]
        gl = [s for s in gl if not re.search(KR_WORD, s)]
        out = []
        for x in watch:
            if "한국장 첫 반응" in x:
                continue
            if re.search(KR_WORD, x):
                if " : " not in x:
                    continue
                x = x.split(" : ")[0].strip()
            out.append(x)
        watch = out
    return {"head": head, "glance": gl, "vars": vars_, "watch": watch, "next": nxt}


_material_text3 = D3.material_text


def material_text(m):
    t = _material_text3(m)
    if m.get("next"):
        t += "\n다음 볼 일(한국 독자에게 쓴 문장 — 한국 이야기는 빼고 미국의 일만 가져다 쓴다): " + " ".join(m["next"])
    return t


D3.material = material
D3.material_text = material_text

# ── 이어 쓰기 ─────────────────────────────────────────
GENERIC = {"미국", "오늘", "내일", "다음", "이번", "여부", "지표", "발표", "확인", "흐름", "향방", "시장", "증시", "보고서", "결과", "청구", "신규"}
LINK = {}   # key → {"prev_q", "prev_topic", "tok"(이을 낱말 · 없으면 None)} — 사슬을 돌 때 채움


SUFFIX = ("보고서", "지표", "발표", "결과", "청구")  # 일의 이름 꼬리 — 답이 난 날엔 `고용 감소` · `실업수당` 처럼 꼬리 없이 나옴(7차: 고용보고서 → 12.05 고용 감소를 놓침)


def tokens(topic):
    out = []
    for t in re.split(r"[\s·,()/]+", topic or ""):
        if len(t) < 2 or t in GENERIC:
            continue
        out.append(t)
        for s in SUFFIX:
            if t.endswith(s) and len(t) - len(s) >= 2 and t[:-len(s)] not in GENERIC:
                out.append(t[:-len(s)])  # 줄기는 뒤에 — 온 낱말이 먼저 맞으면 그것을 씀
    return out


def link_token(key, prev_topic):
    """앞 편 소재 낱말 가운데 오늘 머리 제목 · 변수 제목에 나오는 것 — 없으면 None(잇지 않음)."""
    m = D3.material(key)
    today = (m["head"] + " " + " ".join(m["vars"])).replace(" ", "")
    return next((t for t in reversed(tokens(prev_topic)) if t.replace(" ", "") in today), None)  # 뒤 낱말 먼저(엔비디아 청문회 → 청문회)


def fact_lines(key):
    """오늘 일어난 일만 적힌 재료 줄 — 머리 제목 · 한눈에 보기 · 변수 제목(관전 포인트 · 다음 볼 일은 아직 안 일어난 일이라 뺌)."""
    m = D3.material(key)
    return [m["head"]] + m["glance"] + m["vars"]


def link_lines(key, tok):
    """오늘 재료에서 이을 낱말이 든 줄 — 이음 문장의 답은 이 줄에서만(8차 전 ②: 12.05 `금리 인하 기대` 지어냄)."""
    t = tok.replace(" ", "")
    return [x for x in fact_lines(key) if t in x.replace(" ", "")]


def link_rule(key):
    lk = LINK.get(key) or {}
    if lk.get("tok"):
        lines = " / ".join(f"「{x}」" for x in link_lines(key, lk["tok"]))
        return (f"11. 앞 편(같은 시장)의 끝 물음은 \"{lk['prev_q']}\" 이다. 오늘 재료에 그 소재({lk['tok']})가 나온다: {lines}. "
                f"cut1 첫 문장은 이 줄에 적힌 것만으로 그 물음에 답하며 시작하고, 그 문장에 낱말 '{lk['tok']}' 를 그대로 쓴다. "
                f"앞 물음의 나머지(소재 말고 물은 것)가 이 줄에 없으면 쓰지 않는다 — 물음에 다 답하지 못해도 된다. 오늘 question 은 그 물음과 달라야 한다.")
    return "11. 앞 편과 잇지 않는다. 앞 편 · 어제 물음 이야기를 꺼내지 않는다."


TOPIC_RULE = ("16. topic = question 이 묻는 일의 이름. 재료에 있는 말 그대로, 2 ~ 8자(예: 청문회 · 고용 보고서). 코드가 다음 편과 이을지 정할 때 쓴다.\n"
              "   - question 은 관전 포인트(없으면 다음 볼 일)에 적힌 일 하나를 묻는다. 그 일의 이름이 topic 이다.\n"
              "   - question 문장 안에 topic 낱말을 글자 그대로 넣는다. 다른 말로 풀거나 줄이지 않는다(topic 이 `FOMC` 면 question 에도 `FOMC`).\n"
              "   - `미국 증시` · `시장 흐름` · `지표` 처럼 두루뭉술한 말은 topic 이 아니다.\n")

# ── 6차 남은 어긋남 → 지시 ─────────────────────────────
ADD7 = """더한 규칙(7차):
- 재료에 나란히 적힌 두 일을 원인과 결과로 잇지 않는다(예: 'A가 B까지 흔들었다'). 원인 · 결과는 재료가 직접 이어 쓴 것만.
- 일정의 때(오늘 밤 · 내일 밤 · 다음 주)는 재료에 적힌 그대로 쓴다. 그날 밤 일을 '내일'로 바꾸지 않는다.
- 연속 일수(이틀째 · 닷새 연속 …)는 쓰지 않는다. 코드가 cut1 끝에 붙인다.
- 날씨 · 밤낮 값 이름(맑음 · 흐림 · 한낮 · 땅거미)을 그대로 이어 붙이지 않고 장면 말로 풀어 쓴다(예: 맑음 → 햇살이 쨍한).
- (오르내림 모름) 종목엔 오름 · 내림 · 힘 보탬 · 앞장 · 제자리 같은 움직임 말을 붙이지 않는다. 재료 문장이 그 종목의 움직임을 직접 적었을 때만 그대로 쓴다.
{us}{hill}{titles}
"""
TITLES_RULE = "- 같은 시장 앞 편 제목: {t}. 제목은 이 제목들과 이어진 두 낱말이 겹치지 않게 새로 짓는다.\n"
US_RULE = "- 미국 편이다. '다음 볼 일' 줄은 한국 독자에게 쓴 문장이라 한국 · 국내 이야기는 빼고 미국의 일만 쓴다.\n"
HILL7 = "- 제목 · 다른 제목에도 고지를 넘었다 · 정복했다고 쓰지 않는다(장중의 일).\n"


def prompt(key, record):
    p = D6.prompt(key, record)
    f = D1.FACTS[key]
    p, n = re.subn(r"^11\. .*$", lambda _m: link_rule(key), p, count=1, flags=re.M)
    assert n == 1
    marker = "본보기(다른 날 글"
    assert marker in p
    pt = (LINK.get(key) or {}).get("prev_titles") or []
    add = ADD7.format(us=US_RULE if f["market"] == "us" else "", hill=HILL7 if "장중" in (f.get("hill") or "") else "",
                      titles=TITLES_RULE.format(t=" · ".join(f"『{t}』" for t in pt)) if pt else "")
    p = p.replace(marker, TOPIC_RULE + add + marker, 1)
    old = '"question": "...?",'
    assert old in p
    return p.replace(old, '"question": "...?", "topic": "...",', 1)


# ── 검사 ─────────────────────────────────────────────
EVK = ["청문회", "고용", "실업수당", "FOMC", "실적", "증언", "회의", "물가"]
TW = [("오늘 밤", "오늘 밤"), ("내일 밤", "내일"), ("내일 새벽", "내일"), ("내일", "내일"), ("다음 주", "다음 주"), ("이번 주", "이번 주")]
DAYW = r"([월화수목금토일])요일|\(([월화수목금토일])\)"  # `금요일` = 재료의 `12월 4일(금)`
COUNTW = r"이틀|사흘|나흘|닷새|엿새|이레|여드레|아흐레|열흘"
LITERAL = (r"(맑음|흐림)(?![가-힣])|(?:맑음|흐림|폭우|안개|센 바람)\s?(?:의\s)?(?:" + "|".join(D5.TIMES) + r")")
US_KR = r"한국|국내|코스피|코스닥|우리 전선|바다 건너"


def times_in(s):
    out = set()
    for w, norm in TW:
        if w in s:
            out.add(norm)
            s = s.replace(w, " ")
    out |= {(a or b) + "요일" for a, b in re.findall(DAYW, s)}
    return out


MOVE = D6.RISE + "|" + D6.FALL + r"|반등|보탰|보태|이끌|앞장|선두|선봉|따라|보폭|제자리|맴돌|맴돈|가라앉|끌어올|밀어 올|치고 나|힘을|진격|뒷걸음|주춤"
JOSA = re.compile(r"(이|가|을|를|은|는|의|에|도|로|와|과)$")


def pairs(title):
    """제목의 이어진 두 낱말(조사 뗌) — `잃었던 고지, 깃발이 다시 섰다` → (잃었던, 고지) …"""
    w = [JOSA.sub("", x) if len(x) > 2 else x for x in re.findall(r"[가-힣A-Za-z0-9]+", title or "")]
    return {(a, b) for a, b in zip(w, w[1:])}


def model_texts(raw, v, info):
    """모델이 쓴 글 전부(코드가 붙인 세기 말 뺌) — 칸 · 제목 · 다른 제목 · 물음 · 한마디."""
    cuts = []
    for c in v["cuts"]:
        t = c.get("text") or ""
        for a in info["added"][:1]:
            t = t.replace(a, "")
        cuts.append(t)
    say = (v.get("say") or {}).get("line") or ""
    return cuts, [v.get("title") or ""] + list(v.get("alts") or []), info.get("q") or "", say


NOSTORY = {"코스피", "코스닥", "나스닥", "다우", "S&P", "종합", "상승", "하락", "급등", "급락", "마감", "돌파", "회복", "연속", "거래일"} | GENERIC
VERB_END = re.compile(r"(까|나|지|냐|가|다|며|고|요)\??$")


def words(text):
    """낱말(조사 뗌, 2자 이상, 숫자 · 흔한 말 · 물음꼴 끝 뺌)."""
    out = []
    for x in re.findall(r"[가-힣A-Za-z&]+", text or ""):
        x = JOSA.sub("", x) if len(x) > 2 else x
        if len(x) < 2 or x in NOSTORY or VERB_END.search(x) and not x.endswith(("국가", "평가", "주가", "물가", "유가")):
            continue
        out.append(x)
    return list(dict.fromkeys(out))


def story_words(key):
    """그날 이야기 낱말 = 종목 이름(앞 낱말도) + 머리 제목 · 변수 제목 낱말."""
    m = D3.material(key)
    names = [y for n in D4.names_in(key) for y in {n, n.split()[0]} if len(y) >= 2]
    return list(dict.fromkeys(names + words(m["head"] + " " + " ".join(m["vars"]))))


FIGURE = {"전선", "전장", "전황", "진지", "고지", "깃발", "방어선", "이후", "영향", "우리", "바다", "건너"}   # 일지가 늘 쓰는 비유 · 이음 말 — 사실 낱말이 아님


def topic_why(topic, toks, flat, q):
    """소재 검사 설명 — 걸렸으면 셋 중 무엇인지와 고칠 길(이름만 주면 물음을 그대로 두고 또 냈다)."""
    if not topic:
        return "빈칸"
    if not toks:
        return f"{topic} — 두루뭉술한 말뿐이다 → 관전 포인트에 적힌 일 하나의 이름으로 바꾸고 question 도 그 일을 묻는다"
    out = [t for t in toks if t.replace(" ", "") not in flat]
    if out:
        return f"{topic} — 재료에 없는 낱말 {', '.join(out)} → 재료에 적힌 말 그대로 쓴다"
    if not any(t in q.replace(" ", "") or t in q for t in toks):
        return f"{topic} — question 에 이 낱말이 없다 → question 을 '{toks[0]}' 가 글자 그대로 들어가게 다시 쓴다"
    return topic


def checks7(key, raw, v, info):
    out = []
    f = D1.FACTS[key]
    m = D3.material(key)
    mat = D3.material_text(m)
    cuts, titles, q, say = model_texts(raw, v, info)
    allt = cuts + titles + [q]  # 한마디 = 만화 대사(12-06 사용자) — 사실 검사에서 뺌, 금지 낱말 · 숫자만 1차 검사가 봄
    # 이어 쓰기: 소재 낱말
    topic = (raw.get("topic") or "").strip()
    toks = tokens(topic)
    flat = mat.replace(" ", "")
    ok = bool(toks) and all(t.replace(" ", "") in flat for t in toks) and any(t in q.replace(" ", "") or t in q for t in toks)
    out.append((0, "끝 물음 소재(topic)가 재료에 있고 물음과 같음", ok, topic_why(topic, toks, flat, q)))
    lk = LINK.get(key) or {}
    first = (D6.sentences(cuts[0]) or [""])[0] if cuts else ""
    if lk.get("tok"):
        out.append((1, "첫 문장이 앞 편 물음을 받음", lk["tok"] in first, f"'{lk['tok']}' · 첫 문장 {first[:30]}"))
        # 8차 전 ② 앞 물음의 나머지를 재료 없이 메움 — 앞 물음 낱말이 첫 문장에 있는데 오늘 사실 재료엔 없음
        facts = " ".join(fact_lines(key)).replace(" ", "")
        extra = [w for w in words(lk.get("prev_q") or "") if w not in FIGURE and w in first and w.replace(" ", "") not in facts
                 and not any(w in t or t in w for t in tokens(lk.get("prev_topic")))]
        out.append((1, "이음 문장에 재료에 없는 앞 물음 낱말 없음", not extra, ", ".join(extra) or "없음"))
    else:
        bad = bool(re.search(r"어제.{0,8}(물음|질문|궁금)|앞 편", " ".join(allt)))
        out.append((0, "잇지 않는 날 앞 편 이야기 없음", not bad, "있음" if bad else "없음"))
    # 8차 전 ③ 첫 칸에 그날 이야기 — 종목 이름 · 머리 제목 · 변수 제목 낱말 하나 이상(숫자 문장 뺀 뒤, 코드가 붙인 세기 말 뺌)
    mw = story_words(key)
    c1 = cuts[0] if cuts else ""
    has = [w for w in mw if w in c1]
    out.append((1, "첫 칸에 그날 재료 낱말(종목 · 변수)", bool(has), ", ".join(has[:3]) or f"없음 — {c1.strip()[:40]}"))
    # 7차 마무리 읽기에서 찾음: 다른 제목의 금지 낱말(`적진 한가운데` — 1차 검사는 다른 제목을 안 봄, 코드가 다른 제목을 제목으로 올리므로)
    fb = sorted({w for t in titles[1:] for w in re.findall(D3.FORBID, t)})
    out.append((0, "다른 제목에 금지 낱말 없음", not fb, ", ".join(fb) or "없음"))
    # 지시문 말 베끼기(`버크셔 해서웨이는 오르내림이 없다`) · 고지 값 이름꼴 그대로(`5,300 고지에 다시 올라섬.`)
    echo = [w for w in ("오르내림", "모름", "(오름)", "(내림)") if any(w in t for t in allt)]   # `고려아연(오름)` = 그날의 종목 표시를 베낌(12-23 저녁)
    hv = (f.get("hill") or "").strip()
    # 끝말(`밀려남` · `올라섬`)이 낱말 그대로 나오면 베낀 것 — 숫자를 한글로 바꿔 써도(`오천오백 고지를 내주고 … 밀려남.`, 12-06 운영 백테스트) · `올라섬이라는` · `올라섬을`
    tail = hv.split()[-1] if hv else ""
    if tail and "가" <= tail[-1] <= "힣" and (ord(tail[-1]) - 0xAC00) % 28 == 16 and any(re.search(re.escape(tail) + r"(?:(?![가-힣])|이라|을|이|은|으로|의)", t) for t in cuts):
        echo.append(hv)
    out.append((0, "지시문 · 코드 값 말을 그대로 쓰지 않음", not echo, ", ".join(echo) or "없음"))
    # ② 일정의 때
    items = m["watch"] + m["glance"] + m.get("next", []) + m["vars"] + [m["head"]]
    hit = []
    for k in EVK:
        mt = set().union(*[times_in(x) for x in items if k in x]) if any(k in x for x in items) else set()
        for s in [y for t in allt for x in D6.sentences(t) for y in re.split(r",|(?<=[와과고며]) ", x)]:  # `청문회와 금요일 고용 보고서` = 따로
            if k not in s:
                continue
            bt = times_in(s) - mt
            if bt:
                hit.append(f"{k} {'·'.join(sorted(bt))} (재료 {'·'.join(sorted(mt)) or '때 없음'}) {s[:30]}")
    out.append((0, "일정의 때가 재료와 같음", not hit, " / ".join(dict.fromkeys(hit)) or "없음"))
    # ③ 장중 고지 — 제목
    if "장중" in (f.get("hill") or ""):
        bad = [t for t in titles if "고지" in t and not re.search(D6.INTRADAY, t)]
        out.append((0, "제목에서 장중 고지를 넘었다고 쓰지 않음", not bad, " / ".join(bad) or "없음"))
    # ④ 값 이름 그대로
    lit = [mm.group(0) for t in cuts for mm in re.finditer(LITERAL, t)]
    out.append((0, "날씨 · 밤낮 값 이름을 그대로 쓰지 않음", not lit, ", ".join(dict.fromkeys(lit)) or "없음"))
    # ⑤ 연속 일수 — 낱말 + 꼴: `N 만에`는 코드 값이 `N 만의`일 때만(7차 `닷새 만에 되찾다` — 코드 = 닷새째)
    code = f["streak"] + " " + (f.get("hill") or "")
    allowed = set(re.findall(COUNTW, code))
    after = {w for w, _ in re.findall(rf"({COUNTW})\s?(만)", code)}
    cnt = []
    for t in allt:
        for w, k in re.findall(rf"({COUNTW})(\s?만)?", t):
            if w not in allowed or (k and w not in after):
                cnt.append(w + (" 만에" if k else ""))
    out.append((0, "연속 일수가 코드 값과 같음", not cnt, (", ".join(dict.fromkeys(cnt)) + f" (코드 = {f['streak']})") if cnt else "없음"))
    # 7차 ① 같은 시장 앞 편 제목과 이어진 두 낱말 겹침
    prev_t = (LINK.get(key) or {}).get("prev_titles") or []
    mine = pairs(titles[0]) if titles else set()
    dup = sorted({" ".join(p) for t in prev_t for p in pairs(t) & mine})
    out.append((0, "앞 편 제목과 겹치지 않음", not dup, ", ".join(dup) or "없음"))
    # 제목이 시황 머리 제목 · 변수 제목을 그대로 옮김(12-15 저녁 한국 `원유 수급 불안과 거래대금 축소`) — 코드가 다른 제목으로 바꿈
    heads = [re.sub(r"[^가-힣A-Za-z0-9]", "", h) for h in [m["head"]] + list(m["vars"])]
    cp = [t for t in titles if len(re.sub(r"[^가-힣A-Za-z0-9]", "", t)) >= 6
          and any(re.sub(r"[^가-힣A-Za-z0-9]", "", t) in h for h in heads)]
    out.append((0, "제목이 시황 제목을 그대로 옮기지 않음", not cp, " / ".join(cp) or "없음"))
    # 7차 ② 오르내림 모름 종목에 움직임 말(재료 문장이 그 종목 움직임을 적었으면 봐줌)
    moves = D6.stock_moves(key)
    msents = D6.sentences(mat)
    bad = []
    for n in D4.names_in(key):
        if n in moves or any(n in s and re.search(MOVE, s) for s in msents):
            continue
        nm = {n, n.split()[0]} if len(n.split()[0]) >= 2 else {n}  # `버크셔 해서웨이` → 버크셔
        for t in cuts + titles:
            for s in D6.sentences(t):
                for c in D6.clauses(s):
                    if any(x in c for x in nm) and re.search(MOVE, c):
                        bad.append(f"{n} {c.strip()[:30]}")
    out.append((0, "오르내림 모름 종목에 움직임 말 없음", not bad, " / ".join(dict.fromkeys(bad)) or "없음"))
    # 미국 편에 한국 이야기
    if f["market"] == "us":
        kr = sorted({mm.group(0) for t in allt for mm in re.finditer(US_KR, t)})
        out.append((0, "미국 편에 한국 이야기 없음", not kr, ", ".join(kr) or "없음"))
    return out


_all6 = D6.all_checks


def _checks(key, raw):
    v, info, r = _all6(key, raw)
    ok = D3.known_numbers(key)
    for i, (c, a, y, x) in enumerate(r):
        if a == "숫자 0 ~ 1개":  # 세는 것은 수치값뿐 — 어림 말(고지 · 재료에 적힌 선 · 2배 · 3대 지수)은 세지 않는다(D3.nums_of)
            nums = D3.nums_of(" ".join(cc.get("text") or "" for cc in v["cuts"]), ok)
            y = not nums
            r[i] = (c, "숫자 = 고지 값만", y, f"수치값 {len(nums)}개" + (f" ({' · '.join(nums)})" if nums else ""))
    return v, info, r + checks7(key, raw, v, info)


def _fails(key, raw, title, alts):
    r = dict(raw, title=title, alts=alts)
    return {(c, a, str(x)) for c, a, y, x in _checks(key, r)[2] if not y}


def fix_titles(key, raw):
    """8차 전 ① 제목은 코드가 고름 — 제목 · 다른 제목 가운데 걸림이 가장 적은 것(같으면 모델 제목), 걸림을 더하는 다른 제목은 뺌.
    모델에게 다시 쓰라 하면 또 겹쳤다(7차 한국 12.02 두 사슬 `반도체 훈풍`). 바꾼 기록 = raw["_code_titles"](모델 원래 제목 · 다른 제목)."""
    note = raw.get("_code_titles")
    title = (note or {}).get("title", raw.get("title")) or ""
    alts = [a.strip() for a in ((note or {}).get("alts", raw.get("alts")) or []) if isinstance(a, str) and a.strip()]
    cands = list(dict.fromkeys([t for t in [title.strip()] + alts if t]))
    if not cands:
        return
    score = {t: _fails(key, raw, t, []) for t in cands}
    best = min(cands, key=lambda t: (len(score[t]), cands.index(t)))
    keep = [a for a in cands if a != best and len(_fails(key, raw, best, [a])) <= len(score[best])]
    if best != title.strip() or keep != alts:
        raw["_code_titles"] = {"title": title, "alts": alts}
        raw["title"], raw["alts"] = best, keep
    else:
        raw.pop("_code_titles", None)


def all_checks(key, raw):
    fix_titles(key, raw)
    return _checks(key, raw)


_fact6 = D6.fact_checks


def use():
    D6.use()
    D6.fact_checks = lambda key, raw, v: _fact6(key, raw, dict(v, say={}))  # 6차 사실 검사도 한마디는 뺌(12-06 사용자: 한마디 = 대사)
    D4.all_checks = all_checks
    D5.all_checks = all_checks


# ── 실행 ─────────────────────────────────────────────
WRITERS = ["nvidia-nemotron"]
RUNS = 2
_REC = D5._REC


def final(out, key):
    """한 편의 마지막 판 → (물음, topic)."""
    last = next((t for t in reversed(out["tries"]) if t.get("raw")), None)
    if not last:
        return None, None
    _, info = D3.assemble(key, last["raw"])
    return info["q"] or None, (last["raw"].get("topic") or "").strip() or None


def run():
    D1.load_keys()
    import llm_chain as LC
    LC.CHAINS["diary-test7"] = WRITERS
    pool = LC.LLMPool("diary-test7", label="diary-test7", quiet=True)
    use()
    res = {"writers": WRITERS, "runs": RUNS, "days": {}}
    for r in range(RUNS):
        for w in WRITERS:
            record, prev, ptitles = {}, {"us": (None, None), "kr": (None, None)}, {"us": [], "kr": []}
            for i, key in enumerate(ORDER):
                f = D1.FACTS[key]
                pq, pt = prev[f["market"]]
                LINK[key] = {"prev_q": pq, "prev_topic": pt, "tok": link_token(key, pt) if pt else None,
                             "prev_titles": list(ptitles[f["market"]])}
                f["prev"] = pq  # 3차 검사 `끝 물음이 앞 편 물음과 다름`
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
                out["link"] = dict(LINK[key])
                last = next((t for t in reversed(out["tries"]) if t.get("raw")), None)
                for n in range(1, D5.DAYS[key][1] + 1):
                    rc = (last or {}).get("raw", {}).get(f"cut{n}") if last else None
                    if isinstance(rc, dict) and (rc.get("card") or "")[:3].upper() in CARDS:
                        record[rc["card"][:3].upper()] = {"i": i * 10 + n, "w": rc.get("weather"), "t": rc.get("time"), "day": key}
                q, tp = final(out, key)
                prev[f["market"]] = (q, tp) if (q and out["pass"]) else (None, None)  # 7차 ③ 걸린 채 끝난 편의 물음은 넘기지 않음
                if last and (last["raw"].get("title") or "").strip():
                    ptitles[f["market"]].append(last["raw"]["title"].strip())
                print(f"    → 물음 {q} · 소재 {tp} · 이음 {LINK[key]['tok'] or '없음'}", flush=True)
                d = res["days"].setdefault(key, {"names": D4.names_in(key), "out": {}})
                d["out"].setdefault(w, []).append(out)
                json.dump(res, open(os.path.join(T, "results7.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


def recheck():
    """6차 답(마지막 판)을 7차 검사로 — 6차에서 Claude 가 찾은 어긋남(고지 넘었다 · 맑음 한낮 · 내일의 변수 · 나흘 연속)을 잡는지. 6차엔 topic 이 없어 그 줄은 빼고 봄."""
    use()
    res = json.load(open(os.path.join(T, "results6.json"), encoding="utf-8"))
    for k in [x for x in ORDER if x in res["days"]]:
        for w, runs in res["days"][k]["out"].items():
            for i, run in enumerate(runs):
                D4.CANDS[k] = run["cands"]
                _REC.clear()
                _REC.update(run["record_before"])
                LINK[k] = {}
                last = next((t for t in reversed(run["tries"]) if t.get("raw")), None)
                if not last:
                    continue
                v, info = D3.assemble(k, last["raw"])
                ch = checks7(k, last["raw"], v, info)
                fails = [f"{a}: {x}" for c, a, y, x in ch if not y and "topic" not in a]
                print(f"{k} {i + 1}번째 —", "7차 새 검사 통과" if not fails else "\n    " + "\n    ".join(fails))


def show_material():
    for key in ORDER:
        m = D3.material(key)
        print(f"== {key} {TAB[key]} · {D5.DAYS[key][0]} · {D1.FACTS[key]['streak']}")
        print("  " + D3.material_text(m).replace("\n", "\n  "))
        print("  그날의 종목:", " · ".join(f"{n}({D6.stock_moves(key).get(n, '모름')})" for n in D4.names_in(key)))


# ── 목업 ─────────────────────────────────────────────
def page(src="results7.json", dst="mock_diary_test7.html", title="전장 일지 자동화 7차 시험", head="전장 일지 자동화 7차 시험 — 이어지는 열 편 사슬, 이어 쓰기는 소재가 있을 때만"):
    use()
    res = json.load(open(os.path.join(T, src), encoding="utf-8"))
    tabs, days = [], []
    stat = {w: {"pass": 0, "first": 0, "n": 0, "writes": 0} for w in res["writers"]}
    links = {"yes": 0, "no": 0}
    for k in ORDER:
        if k not in res["days"]:
            continue
        day = res["days"][k]
        tabs.append(f'<button data-day="{k}">{TAB[k]}</button>')
        cols = []
        for w in res["writers"]:
            for i, run in enumerate(day["out"].get(w) or []):
                D4.CANDS[k] = run["cands"]
                _REC.clear()
                _REC.update(run["record_before"])
                LINK[k] = run.get("link") or {}
                D1.FACTS[k]["prev"] = LINK[k].get("prev_q")
                s = stat[w]
                s["n"] += 1
                s["writes"] += run["writes"]
                tries = run["tries"]
                last = next((t for t in reversed(tries) if t.get("raw")), None)
                if not last:
                    cols.append(f"<div class='col'><span class='tag'>{D1.NAMES[w]} · {i + 1}번째 사슬</span><b class='fail'>빈 응답</b></div>")
                    continue
                v, info, ch = all_checks(k, last["raw"])
                fails = [(cc, a, x) for cc, a, y, x in ch if not y]
                ok = not fails
                s["pass"] += ok
                s["first"] += bool(tries[0].get("raw") and not [1 for _, _, y, _ in all_checks(k, tries[0]["raw"])[2] if not y])
                lk = LINK[k]
                if lk.get("prev_q"):
                    links["yes" if lk.get("tok") else "no"] += 1
                link = ("첫 편 — 앞 편 없음" if not lk.get("prev_q") else
                        f"앞 편 물음: {lk['prev_q']} (소재 {lk.get('prev_topic') or '없음'}) → " +
                        (f"<b>이음</b> — 오늘 머리 제목 · 변수 제목에 '{lk['tok']}'" if lk.get("tok") else "<b>잇지 않음</b> — 오늘 머리 제목 · 변수 제목에 소재 없음"))
                hist = " → ".join("빈 응답" if not t.get("raw") else ("통과" if not t["fails"] else f"걸림 {len(t['fails'])}") for t in tries)
                cand = " / ".join(f"칸{n + 1}: " + " · ".join(f"{x} {html.escape(CARDS[x][1])}" for x in sl) for n, sl in enumerate(run["cands"]["slots"]))
                fl = "".join(f"<li class='n'>✗ {('cut' + str(cc) + ' ') if cc else ''}{html.escape(a)} — {html.escape(str(x))}</li>" for cc, a, x in fails)
                earlier = "".join(f"<li class='n'>{j + 1}번째 쓰기 걸림: " + html.escape(" · ".join(f"{('cut' + str(c) + ' ') if c else ''}{a}" for c, a, _ in t["fails"])) + "</li>"
                                  for j, t in enumerate(tries[:-1]) if t.get("raw") and t["fails"])
                topic = html.escape(last["raw"].get("topic") or "빈칸")
                ct = last["raw"].get("_code_titles")
                if ct:
                    gone = [a for a in [ct["title"]] + ct["alts"] if a and a != v["title"] and a not in v["alts"]]
                    topic += ("<br><span class='add'>코드가 제목을 고름</span> 모델 제목 『" + html.escape(ct["title"]) + "』 → 『" + html.escape(v["title"]) + "』"
                              + (" · 뺀 다른 제목 " + " / ".join("『" + html.escape(a) + "』" for a in gone) if gone else ""))
                cols.append(f'<div class="col"><span class="tag">{D1.NAMES[w]} · {i + 1}번째 사슬</span><div class="run">'
                            f'<b><span class="{"pass" if ok else "fail"}">{"통과" if ok else "끝내 못 통과"}</span></b>'
                            f'<div class="tries">쓰기 {run["writes"]}번: {html.escape(hist)}</div>'
                            f'<div class="tries">{link}</div>'
                            f'<details class="mat"><summary>후보 · 앞선 걸림</summary><p>{cand}</p><ul class="chk">{earlier}</ul></details>'
                            f'{D4.piece4(k, last["raw"], v, info)}<div class="tries">이 편 소재(topic): {topic}</div>'
                            f'<ul class="chk">{fl or "<li class=y>✓ 검사 전부 통과</li>"}</ul></div></div>')
        mat = (f"<details class='mat'><summary>재료 · 그날의 종목 · 코드 값</summary><p>코드 값: {html.escape(D1.FACTS[k]['strength'])} · {html.escape(D1.FACTS[k]['streak'])}"
               f" · 고지 {html.escape(D1.FACTS[k].get('hill') or '없음')} · 묶음 {D6.GROUP_NAME[D5.DAYS[k][0]]}</p>"
               f"<p>그날의 종목: {html.escape(' · '.join(day['names']))}</p>"
               f"<p>{html.escape(D3.material_text(D3.material(k))).replace(chr(10), '<br>')}</p></details>")
        days.append(f'<div class="day" id="d{k}">{mat}<div class="cols">{"".join(cols)}</div></div>')
    rows = "".join(f"<tr><td>{D1.NAMES[w]}</td><td>{s['first']}/{s['n']}</td><td>{s['pass']}/{s['n']}</td><td>{s['writes'] / max(s['n'], 1):.1f}번</td>"
                   f"<td>이음 {links['yes']} · 잇지 않음 {links['no']}</td></tr>" for w, s in stat.items())
    js = ("function show(k){document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+k)});"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===k)})}"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){show(b.dataset.day)}});"
          f"show('{ORDER[0]}');")
    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{D4.CSS}.cols{{grid-template-columns:repeat(2,minmax(280px,1fr))}}</style></head><body><div class="wrap">
<h1>{head}</h1>
<table class="sumt"><tr><th>쓰는 모델</th><th>첫 번에 통과</th><th>걸린 칸 다시 써서 통과</th><th>평균 쓰기 횟수</th><th>이어 쓰기</th></tr>{rows}</table>
<div class="tabs">{"".join(tabs)}</div>{"".join(days)}
<p class="cap">목업 — 사슬 두 번(1번째 · 2번째), 발행 순서로 같은 시장끼리 앞 편 끝 물음을 넘김. 이음 = 앞 편 소재 낱말이 오늘 머리 제목 · 변수 제목에 있을 때.
6차에서 더한 검사: 일정의 때 · 제목의 장중 고지 · 날씨 · 밤낮 값 이름 · 연속 일수 · 미국 편 한국 이야기 · 끝 물음 소재. 점선 상자 = 고른 카드 · 날씨 · 밤낮(그림은 안 그림).
<span class="add">노란 바탕</span> = 코드가 붙인 문장.</p>
</div><script>{js}</script></body></html>"""
    open(os.path.join(HERE, "output", dst), "w", encoding="utf-8").write(out)
    print(re.sub(r"<[^>]+>", " ", rows))


if __name__ == "__main__":
    if "--recheck" in sys.argv:
        recheck()
        sys.exit()
    if "--material" in sys.argv:
        show_material()
        sys.exit()
    if "--page" not in sys.argv:
        run()
    page()
