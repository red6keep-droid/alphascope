"""누구나 아는 인물은 이름만 — 직위 · 직함을 붙이지 않는다 (시황 해설 · 뉴스 기사).

    도널드 트럼프(미국 대통령)            → 도널드 트럼프
    도널드 트럼프 미국 대통령이 …         → 도널드 트럼프가 …   (조사를 이름 받침에 맞춤)
    엔비디아 CEO 젠슨 황은 …              → 젠슨 황은 …
    이재명 대통령과 시진핑 중국 국가주석은 → 이재명과 시진핑은

`전 대통령`처럼 지금 자리가 아닌 말은 그대로 둔다. 인물 발언 페이지는 쓰지 않는다.
글은 수집기가 쓰고 블로그는 발행 전에 한 번 더 거르는 안전망(AI 0). 명단은 아래 FAMOUS 에 더한다.
"""
import re

# 이름 꼴(띄어쓰기 있고 없고 · 표기 흔들림). 긴 꼴을 먼저 — `도널드 트럼프`가 `트럼프`보다 먼저 잡히게.
FAMOUS = [
    r"도[널날]드\s?트럼프", r"트럼프",
    r"일론\s?머스크", r"머스크",
    r"젠슨\s?황",
    r"이재명", r"김정은", r"시진핑",
    r"블라디미르\s?푸틴", r"푸틴",
    r"볼로디미르\s?젤렌스키", r"젤렌스키",
    r"베냐민\s?네타냐후", r"네타냐후",
    r"팀\s?쿡", r"마크\s?저커버그", r"저커버그", r"샘\s?올트먼", r"올트먼", r"워런\s?버핏", r"버핏",
    r"제프\s?베이조스", r"베이조스", r"빌\s?게이츠", r"이재용",
]
NAME = "(?:" + "|".join(FAMOUS) + ")"

# 직함 앞에 붙는 나라 · 회사 이름(없어도 됨)
WHERE = (r"(?:미국|미|美|러시아|러|中|중국|북한|北|우크라이나|한국|韓|엔비디아|테슬라|스페이스X|xAI|애플|메타|오픈AI|"
         r"버크셔\s?해서웨이|버크셔|이스라엘|아마존|마이크로소프트|MS|삼성전자|삼성|더불어민주당|노동당)")
CORE = (r"(?:대통령\s?당선인|대통령|총리|국가주석|주석|국무위원장|총비서|위원장|"
        r"최고경영자\s?\(CEO\)|최고경영자|CEO|공동\s?창업자|창업자|회장|대표)")
TITLE = rf"(?:{WHERE}\s?)?{CORE}"
TITLES = rf"{TITLE}(?:\s?(?:겸|·|,)\s?{TITLE})*"   # `국무위원장 겸 총비서`

# 조사 — (받침 있는 이름, 받침 없는 이름). 긴 것 먼저.
PARTICLES = [("이라고", "라고"), ("이라며", "라며"), ("이었", "였"), ("으로", "로"), ("이며", "며"), ("이나", "나"),
             ("이자", "자"), ("이다", "다"), ("이", "가"), ("은", "는"), ("을", "를"), ("과", "와")]
_P_ALL = sorted({p for pair in PARTICLES for p in pair}, key=len, reverse=True)
_P_RE = "(?:" + "|".join(_P_ALL) + ")"
_KEY = {p: i for i, pair in enumerate(PARTICLES) for p in pair}

PAREN_AFTER = re.compile(rf"({NAME})\s?\(\s?{TITLES}\s?\)")                       # 트럼프(미국 대통령)
# 직함 뒤 = 바꿀 조사(없어도 됨) + 그대로 둘 조사(의 · 에게 · 부터 …) + 낱말 끝. `대통령실` 같은 다른 낱말은 건드리지 않는다
KEEP = r"(?:의|에게|에|도|만|께서|부터|까지|처럼|보다|조차|마저)"
# 직함 자체가 소식이면 그대로 — 바로 뒤 몇 글자 안에 `복귀 · 취임 …` (`젠슨 황 CEO 전격 복귀` · `CEO가 최근 복귀`)
ROLE_NEWS = r"(?![^.,\n]{0,8}?(?:복귀|승계|사임|취임|선임|해임|교체|퇴임|퇴진|자리|직에|직을|후보|임기|재선|당선|선출|연임|권한))"
AFTER = re.compile(rf"({NAME})\s(?!전\s){TITLES}{ROLE_NEWS}({_P_RE})?(?={KEEP}?(?:[^가-힣]|$))")   # 트럼프 미국 대통령이
# 이름 앞 직함은 나라 · 회사 이름이 붙은 꼴만 — `화웨이 창업자 트럼프 감사`(다른 사람 직함)를 지우지 않게
BEFORE = re.compile(rf"(?<![가-힣])(?<!전\s){WHERE}\s?{CORE}\s({NAME})")          # 미국 대통령 트럼프


def _batchim(name):
    """이름 끝 글자 받침 번호(0 = 없음, 8 = ㄹ)."""
    ch = name.strip()[-1]
    return (ord(ch) - 0xAC00) % 28 if "가" <= ch <= "힣" else 0


def _particle(name, p):
    if not p:
        return ""
    pair = PARTICLES[_KEY[p]]
    b = _batchim(name)
    if pair == ("으로", "로"):
        return "으로" if b and b != 8 else "로"
    return pair[0] if b else pair[1]


def plain(text):
    """글 한 덩이에서 유명 인물의 직위 · 직함을 뺀다. 문자열이 아니면 그대로."""
    if not isinstance(text, str) or not text:
        return text
    t = PAREN_AFTER.sub(lambda m: m.group(1), text)
    t = BEFORE.sub(lambda m: m.group(1), t)
    t = AFTER.sub(lambda m: m.group(1) + _particle(m.group(1), m.group(2)), t)
    return t


SKIP_KEYS = {"url", "href", "src", "slug", "id", "ticker", "tickers", "key"}


def clean_obj(obj):
    """dict · list 안 글자 칸 전부에 plain (주소 · 키 칸은 건드리지 않음). 새 객체를 돌려준다."""
    if isinstance(obj, dict):
        return {k: (v if k in SKIP_KEYS else clean_obj(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean_obj(v) for v in obj]
    return plain(obj)


if __name__ == "__main__":
    for s in ["도널드 트럼프(미국 대통령)는 관세를 예고했다.", "도날드 트럼프 (미국대통령) 발언",
              "도널드 트럼프 미국 대통령이 해외 데이터센터에 세금을 예고했다.", "트럼프 대통령은 말했다.",
              "엔비디아 CEO 젠슨 황은 수요가 강하다고 했다.", "젠슨 황 엔비디아 최고경영자(CEO)가 방한했다.",
              "이재명 대통령과 시진핑 중국 국가주석은 만났다.", "김정은 북한 국무위원장 겸 총비서를 만났다.",
              "푸틴 러시아 대통령으로부터", "트럼프 전 대통령은", "미국 대통령 도널드 트럼프", "(도널드 트럼프 미국 대통령)",
              "테슬라 CEO 일론 머스크는", "머스크 CEO의 발언", "JD 밴스 미국 부통령", "트럼프 대통령이다."]:
        print(f"{s}\n  → {plain(s)}")
