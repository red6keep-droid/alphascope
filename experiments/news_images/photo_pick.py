"""뉴스 글 자료 사진 고르기 — 발행기(news-posts) 가 글마다 부른다. AI 0 · 바깥 요청 0 · 쓰기 0.

    import photo_pick as PP
    pick = PP.pick(post, stocks)    # stocks = news_render.match_stocks 결과 [(ticker, name, "kr"|"us")]
    html = PP.figure(pick)          # 사진 없으면 ""

재료: photo_index.json (photo_store.py — 사진마다 분류 cat · 나라 nation · 예비 · 방향 · AI) · ../ref/quick_ref.json (853종목 세부 업종) · categories.py (분류표).
규칙 = 운영지침 4-6 · 비공개 기획/자료-사진-이어가기.md 4절. 고르는 순서(위에서 먼저 맞는 것 — 틀린 사진보다 사진 없음):
  제목이 기준이다(12-04) — 글 종목 · 수집기 분류는 제목과 맞을 때만 쓴다. 검수표 = photo_check.py(고친 뒤 꼭 돌린다).
  1 인물  제목에 인물 이름(뒤에 '장남 · 가족' 이면 X)
  2 한국거래소  한국거래소가 한 일(제목 · 첫 문장 주어) = 한국거래소 건물 사진만, 회사보다 먼저
  2 그룹  제목에 `○○그룹` = 기업 건물 + 그룹 이름표(계열사 하나의 업종 사진 X — SK그룹 임원 인사에 2차전지 사진)
  2 증시  증시 기사(MARKET_STRUCTURE)이고 제목에 코스피 · 코스닥 = 시세 화면(글 종목의 업종 사진 X)
  2 회사  글 종목 중 제목에 이름이 나온 첫 종목만 — 회사 사진 있음 = 회사 사진만 · 없음 = 세부 업종 분류 사진(공통 먼저) + 이름표 · 그것도 없으면 기업 건물 + 이름표
          회사 사진이 없고 제목의 일이 회사 업종과 다르면(categories.TOPIC_WORD — 네이버 새벽배송 = 물류) 그 일 사진 + 이름표(12-10)
          제목에 이름이 나온 종목이 없으면 이 단계를 건너뛴다(수집기가 나열한 관련 종목 첫째를 주인공으로 삼지 않는다)
  3 교통 시설  제목에 철도 · KTX · GTX · 지하철 = 철도 · 공항 = 항공 · 항만 = 해운 사진(사진 없으면 사진 없음 — 글 업종 '건설' 크레인 X). 파업 낱말이 있으면 건너뜀
  3 기관 · 국제 · 시장  제목 낱말(코스피 · 증시 = 시세 화면 · 한국거래소 · 여의도 · AI, 글 방향과 반대 화면 X)
  4 기업 사건 · 실적인데 종목 없음 = 글 업종 사진
  5 사건  제목 낱말(파업 · 폐점 · 관세 · 선거 · 원자재) → 수집기 분류(categories.EVENT_CAT) — 같은 나라 사진 먼저, 없으면 공통
          수집기 분류 사진은 제목에 그 분류 낱말이 있을 때만(CAT_NEED). 없으면 도시 전경(국내총생산 기사에 채용 박람회 · 금값 기사에 석유 사진 X)
  6 없음
나라 규칙(11-29 사용자): 기사 나라 = 글 종목 시장 → 제목 나라 낱말 → 한국. 한국 기사 = 공통 · 한국 표지만, 미국 기사 = 공통 · 미국 표지만, 그 밖 표지는 어느 쪽에도 X.
예비 사진은 같은 분류 · 나라에 다른 사진이 없을 때만. 같은 분류 기사끼리는 돌려 쓴다 — 발행기가 다른 글에 붙은 사진(used)을 넘기면 안 쓴 · 가장 오래전 쓴 사진 먼저(12-10),
이미 붙은 사진(keep)은 기준일 고치기 때 그대로. 넘기지 않으면 글 번호 해시(검수표).
"""
import hashlib
import html as _h
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import categories as CT  # noqa: E402

INDEX = os.path.join(HERE, "photo_index.json")
REF = os.path.join(HERE, "..", "ref", "quick_ref.json")

PEOPLE = {
    "트럼프": "트럼프", "파월": "파월", "젠슨 황": "젠슨_황", "젠슨황": "젠슨_황", "머스크": "일론_머스크", "이재명": "이재명",
    "이창용": "이창용", "시진핑": "시진핑", "푸틴": "푸틴", "젤렌스키": "젤렌스키", "네타냐후": "네타냐후", "김정은": "김정은",
    "베센트": "베센트", "러트닉": "러트닉", "그리어": "그리어_무역대표", "밴스": "밴스", "해싯": "연준_의장_후보_해싯", "워시": "워시",
    "이시바": "이시바_·_일본_총리", "버핏": "워런_버핏", "올트먼": "샘_올트먼", "저커버그": "저커버그", "팀 쿡": "팀_쿡",
    "나델라": "사티아_나델라", "리사 수": "리사_수", "캐시 우드": "캐시_우드", "크레이머": "짐_크레이머", "이재용": "이재용",
    "정의선": "정의선", "최태원": "최태원",
}
INST = {
    "한국은행": "한국은행", "한은": "한국은행", "금통위": "한국은행", "연준": "미국_연준", "Fed": "미국_연준", "FOMC": "미국_연준",
    "백악관": "백악관", "대통령실": "한국_대통령실", "국회": "한국_국회", "의회": "미국_의회", "상원": "미국_의회", "하원": "미국_의회",
    "공정위": "공정거래위원회", "공정거래위": "공정거래위원회", "대법원": "미국_대법원", "재무부": "미국_재무부", "상무부": "미국_상무부_·_무역",
    "SEC": "미국_증권거래위원회", "증권거래위원회": "미국_증권거래위원회", "ECB": "유럽중앙은행", "유럽중앙은행": "유럽중앙은행",
    "일본은행": "일본은행", "日銀": "일본은행", "BOJ": "일본은행", "펜타곤": "펜타곤", "국방부": "펜타곤",
    "기재부": "정부세종청사", "기획재정부": "정부세종청사", "금융위": "정부서울청사", "금융위원회": "정부서울청사", "금감원": "정부서울청사",
    "금융감독원": "정부서울청사", "중국 정부": "중국_정부", "국무원": "중국_정부",
    "헌법재판소": "헌법재판소", "헌재": "헌법재판소",   # 헌재 건물(글자 · 간판) = 헌재 기사에만(11-29 사용자 — 정부 발표 글에 헌재 사진이 붙었다)
    "정부": "정부청사",   # 제목에 '정부' = 정부세종청사 · 정부서울청사(11-29 사용자). 외국 정부 · 미국 기사는 아래에서 건너뜀
}
LAWSUIT = r"소송|재판|판결|법원|기소|고소|고발|제소|선고|항소|상고|피소|배심|위헌|헌재|헌법재판"
OTHER_GOV = r"(中|중국|日|일본|美|미국|EU|유럽|러시아|북한|대만|英|영국|독일|프랑스|인도|트럼프|바이든)\s*정부"
WORLD = {
    "북한": "북한", "우크라이나": "우크라이나_전쟁", "러시아": "우크라이나_전쟁", "이스라엘": "이스라엘_·_가자", "가자": "이스라엘_·_가자",
    "이란": "중동_·_이란", "중동": "중동_·_이란", "대만": "대만_해협", "미중": "미중_관계", "G7": "G7_·_정상회의", "G20": "G7_·_정상회의",
    "정상회담": "G7_·_정상회의", "OPEC": "OPEC", "제재": "제재_·_수출_통제", "수출 통제": "제재_·_수출_통제", "수출통제": "제재_·_수출_통제",
    "지진": "자연재해", "태풍": "자연재해", "홍수": "자연재해", "산불": "자연재해", "감염병": "감염병", "독감": "감염병", "유조선": "유가_·_유조선",
}
MARKET = {
    "코스피": "한국거래소_·_코스피", "코스닥": "한국거래소_·_코스피", "한국거래소": "한국거래소_·_코스피", "여의도": "여의도",
    "나스닥": "나스닥", "뉴욕증시": "뉴욕증권거래소", "뉴욕 증시": "뉴욕증권거래소", "다우": "뉴욕증권거래소", "S&P": "뉴욕증권거래소",
    "월가": "월가", "월스트리트": "월가", "상하이": "상하이_·_홍콩_증시", "홍콩증시": "상하이_·_홍콩_증시", "항셍": "상하이_·_홍콩_증시",
}
NEED = {
    "대만": r"해협|양안|군사|침공|중국.*(압박|훈련)", "러시아": r"우크라|전쟁|휴전|드론|공격|파병", "대법원": r"미국|美|연방",
    "국방부": r"미국|美|펜타곤", "의회": r"미국|美|하원|상원", "정상회담": r"정상", "다우": r"지수|뉴욕|증시|마감",
}
SKIP_AFTER = r"\s*(장남|차남|아들|딸|일가|가족|동생|부인|전 부인|측근)"

US_WORDS = r"미국|美|뉴욕|나스닥|S&P|다우|월가|연준"
NAT_OK = {"kr": {"공통", "한국"}, "us": {"공통", "미국"}}   # 그 밖 · 불분명 표지는 어느 기사에도 X
KR_BRAND = r"KOREA|SEOUL|BUSAN|HANA|SAMSUNG|HYUNDAI|\bLG\b|OLG|\bSK\b|\bKIA\b|I ?PARK|LOTTE|HANWHA|POSCO|NAVER|KAKAO|SHINHAN|WOORI|\bKB\b|CC-?BY|SHINSEGAE|KOSPI|KRX"   # 사진 글자 중 문제없는 것(한국 회사 로마자 · 사진 저작자 표시)
FOREIGN = r"Tokyo|Tokio|Japan|NYSE|Nasdaq|Wall Street|New York|Shanghai|Hong Kong"   # 나라 표지 없는 시장 폴더 사진 중 한국 기사에서 뺄 외국 거래소(제목 기준)
BORROW = {"증권": {"kr": ["여의도"]}}   # 분류 사진이 그 나라에 없을 때 빌릴 대상 폴더(한국 증권사 → 여의도)
HANGUL = "가-힣A-Za-z0-9"
NO_CREDIT = ("Unsplash License", "Pixabay License", "퍼블릭 도메인", "CC0", "")   # 표시 의무 없는 이용 조건(11-29 사용자: 의무 없으면 표시 안 함)

GROUP_RE = re.compile(r"(?<![가-힣A-Za-z0-9])([가-힣A-Za-z][가-힣A-Za-z0-9&]{0,9})\s?그룹(?![가-힣])")   # `SK그룹` · `현대차그룹` · `하나금융그룹`. `4대 그룹` 처럼 이름이 아닌 것은 아래에서 거름
GROUP_STOP = r"^(\d+대|대|주요|재계|국내|해외|글로벌|각|전|타|동|이|그|한|두|세|일부|상위|하위|소|대형|중견|단체|연령|실무|자문|워킹|스터디)$"
GROUP_LOGO = {   # 이름표 로고 = 그룹 지주사 · 대표 회사(없는 그룹은 로고 없이 이름만)
    "SK": "034730", "삼성": "005930", "현대차": "005380", "현대자동차": "005380", "LG": "003550", "롯데": "004990", "한화": "000880",
    "GS": "078930", "포스코": "005490", "HD현대": "267250", "신세계": "004170", "CJ": "001040", "두산": "000150", "한진": "180640",
    "LS": "006260", "효성": "004800", "DL": "000210", "HDC": "294870", "KT": "030200", "카카오": "035720", "네이버": "035420",
    "KB금융": "105560", "신한금융": "055550", "하나금융": "086790", "우리금융": "316140",
}
ALIAS = {   # 제목에서 흔히 줄여 쓰는 이름(수집기 종목 이름 → 제목 속 표기). 양쪽 다 낱말로 찾는다
    "한국항공우주산업": ["KAI", "한국항공우주"], "한국항공우주": ["KAI"], "피에스케이": ["PSK"], "현대자동차": ["현대차"], "현대차": ["현대자동차"],
    "한화에어로스페이스": ["한화에어로"], "에쓰오일": ["S-OIL", "S-Oil", "에스오일"], "S-OIL": ["에쓰오일", "에스오일"], "S-Oil": ["에쓰오일", "에스오일"],
    "LG에너지솔루션": ["LG엔솔", "엘지에너지솔루션"], "삼성바이오로직스": ["삼성바이오", "삼바"], "SK하이닉스": ["하이닉스"], "삼성전자": ["삼전"],
    "NAVER": ["네이버"], "네이버": ["NAVER"], "POSCO홀딩스": ["포스코홀딩스", "포스코"], "포스코홀딩스": ["POSCO홀딩스", "포스코"],
    "한국전력": ["한전"], "한국전력공사": ["한전"], "HD현대중공업": ["현대중공업"], "두산에너빌리티": ["두산에너빌"], "현대모비스": ["모비스"],
    "LG전자": ["엘지전자"], "KT&G": ["케이티앤지"], "IPARK현대산업개발": ["HDC현대산업개발", "현대산업개발"], "HDC현대산업개발": ["현대산업개발"],
    "알파벳": ["구글"], "메타": ["메타플랫폼스", "페이스북"], "마이크로소프트": ["MS"],
}
MARKET_WORD = r"코스피|코스닥"   # 한국 증시 기사 제목 낱말 — 있으면 글 종목보다 먼저
CAT_NEED = {   # 수집기 분류 사진을 쓰려면 제목에 있어야 하는 낱말(수집기 분류가 제목과 어긋나는 글 · 한 분류에 여러 주제가 든 글 거르기, 12-04 점검 556건)
    "GROWTH_JOBS": r"고용|일자리|실업|취업|채용|구인|임금|근로|노동|정년",
    "CREDIT_BANKS": r"은행|금융|대출|연체|채권|카드|저축|신용|예금|적금|뱅크|여신|증안|퇴직연금|보험|부실",
    "REAL_ESTATE": r"부동산|주택|아파트|집값|분양|재건축|재개발|정비사업|종부세|전세|월세|임대|상가|공실|미분양|청약|착공|입주|택지|오피스텔",
    "FX_GLOBAL": r"환율|달러|외환|원화|엔화|위안|유로|통화|외화",
    "OIL_ENERGY": r"유가|원유|석유|휘발유|경유|기름값|주유|정유|OPEC|WTI|브렌트|화석연료",
    "INFLATION": r"물가|PCE|CPI|PPI|인플레|디플레",
    "TARIFF_TRADE": r"수출|수입|무역|관세|통상|교역|세관",
    "AI_CAPEX": r"AI|인공지능|데이터 ?센터|GPU|반도체|칩|엔비디아|오픈AI|앤트로픽|AMD|브로드컴|클라우드",
    "CRYPTO": r"비트코인|이더리움|코인|가상 ?자산|암호 ?화폐|스테이블|업비트|빗썸|코빗|블록체인",
}
TRANSPORT = [   # 교통 시설 기사 = 그 시설 사진(12-05 사용자: 5차 국가철도망 글에 미국 공사장 크레인 — 글 업종 '건설' 사진). 회사 다음 · 기관 낱말보다 먼저(국토부 · 당정 철도망 계획 = 철도가 주제)
    (r"철도|고속철|지하철|전철|열차|트램|(?<![A-Za-z])(KTX|SRT|GTX|JTX|CTX)(?![A-Za-z])", "철도"),   # 철도 사진 없음 = 사진 없음(공사장 · 정부청사 X)
    (r"공항|활주로", "항공"),
    (r"항만|신항|부두", "해운"),
]
TRANSPORT_SKIP = r"총파업|파업|노조|쟁의"   # 철도노조 파업 = 파업 사진(사건 낱말이 더 구체적)
NEUTRAL = "도시 전경"   # 분류 낱말이 제목에 없을 때 쓰는 사진 — 어느 업종 · 사건도 가리키지 않는다

_DATA = {}


def _load():
    if not _DATA:
        idx = json.load(open(INDEX, encoding="utf-8"))
        by_folder, by_sym, by_cat = {}, {}, {}
        for p in idx["photos"]:
            p = dict(p, url=idx["base"] + p["id"] + ".webp")
            if p.get("sym"):
                by_sym.setdefault((p["group"].split("/")[-1].lower(), p["sym"].upper()), []).append(p)
            elif p.get("nation"):   # 같이 쓰는 사진(업종 · 사건 · 시세 화면) = 분류 · 나라로
                by_cat.setdefault(p["cat"], []).append(p)
                if p["group"].startswith(("4_", "5_", "6_")):   # 기관 · 인물 · 국제 폴더에 새로 넣은 사진(정부청사 · 국회)은 폴더로도
                    by_folder.setdefault(p["group"].split("/")[-1], []).append(p)
            else:                   # 대상 자신(인물 · 기관 · 국제 · 시장 폴더 · AI 코스피)
                by_folder.setdefault(p["group"].split("/")[-1], []).append(p)
        ref = json.load(open(REF, encoding="utf-8")) if os.path.exists(REF) else {"kr": {}, "us": {}}
        _DATA.update(folder=by_folder, sym=by_sym, cat=by_cat, ref=ref)
    return _DATA


def word_re(name):
    # 앞: 글자 아님 · 뒤: 글자 아님 또는 조사 하나 — '파월'이 '파월스'에 붙지 않게
    return re.compile(rf"(?<![{HANGUL}]){re.escape(name)}(?=$|[^{HANGUL}]|[은는이가을를의에과와도로만](?:$|[^{HANGUL}]))")


def _nm(s):
    return re.sub(r"[\s·,.\-_()㈜]", "", s or "").upper()


def in_title(title, *names):
    """종목 이름(수집기 이름 · 853종목 한글 이름 · 줄임 이름)이 제목에 나오나 — 띄어쓰기 · 대소문자는 무시."""
    t = _nm(title)
    for n in names:
        for a in [n] + ALIAS.get(n or "", []):
            a = _nm(a)
            if not a:
                continue
            if re.fullmatch(r"[A-Z0-9&]{1,4}", a):   # 짧은 영문(KAI · GS · MS) = 낱말로 떨어져 있을 때만
                if re.search(rf"(?<![A-Za-z0-9]){re.escape(a)}(?![A-Za-z0-9])", title, re.I):
                    return True
            elif a in t:
                return True
        stem = re.sub(r"(지주|홀딩스|테크놀로지|테크놀로지스|그룹|인더스트리)$", "", (n or "").strip())   # `우리금융지주` ↔ 제목 `우리금융` · `신한지주` ↔ `신한은행` · `마벨 테크놀로지` ↔ `마벨`
        stem = re.sub(r"\s+(테크놀로지|홀딩스|그룹).*$", "", stem).strip()
        if stem and stem != (n or "").strip() and len(_nm(stem)) >= 2:
            if len(_nm(stem)) >= 4 and _nm(stem) in t:
                return True
            if re.search(rf"(?<![{HANGUL}]){re.escape(stem)}", title):   # 짧은 줄기(신한 · 마벨) = 낱말 첫머리일 때만
                return True
    return False


def group_of(title):
    """제목 속 `○○그룹` → 그룹 이름(`SK` · `현대차` · `하나금융`) 또는 None."""
    for m in GROUP_RE.finditer(title or ""):
        if not re.search(GROUP_STOP, m.group(1)):
            return m.group(1)
    return None


def _choose(photos, key, used=None, keep=None):
    """같은 분류 글끼리 돌려 쓰기(12-10 사용자: 6장 분류에서 같은 사진이 다시 나옴 — 해시만으로는 최근 쓴 사진을 피하지 못함).
    keep = 이 글에 이미 붙은 사진(기준일 고치기) — 후보에 있으면 그대로. used = {사진 id: 마지막 쓴 시각} 다른 글 기록 —
    안 쓴 사진 먼저, 다 썼으면 가장 오래전에 쓴 사진. 같은 조건끼리는 글 번호 해시(같은 입력 = 같은 사진)."""
    photos = sorted(photos, key=lambda p: p["id"])
    if keep:
        k = next((p for p in photos if p["id"] == keep), None)
        if k:
            return k
    if used:
        last = min(used.get(p["id"], "") for p in photos)
        photos = [p for p in photos if used.get(p["id"], "") == last]
    return photos[int(hashlib.sha1(str(key).encode()).hexdigest(), 16) % len(photos)]


def _stock_rec(ticker, mk):
    ref = _load()["ref"]
    if mk == "kr":
        return next((v for s, v in ref["kr"].items() if s.split(".")[0] == ticker), None)
    return ref["us"].get(ticker)


def _ref_find(code, name):
    """853종목에서 코드 또는 한글 이름으로 → (ticker, name, mk)."""
    ref = _load()["ref"]
    for mk in ("kr", "us"):
        for s, v in ref[mk].items():
            t = s.split(".")[0] if mk == "kr" else s
            if (code and t == code) or (name and v["ko"] == name):
                return t, v["ko"], mk
    return None


CODE_SCREEN = {"e0703a792b", "2930834de7", "8c0e1b8857"}   # 화면 속 글자 = 프로그램 코드(간판 · 상표 아님) — 외국 글자 규칙에서 뺀다(12-10 사용자: 소프트웨어 6장 중 2장만 돌던 것). 눈으로 본 사진만 · 위키미디어 로고 티셔츠(1a8208a665)는 그대로 뺌


def _foreign_text(p):
    """사진 속 읽히는 외국 글자(photo_text.py) — 한국 회사 이름 로마자(KOREAN AIR · I PARK · Hana · LG …)는 괜찮다. 코드 화면(CODE_SCREEN)도 괜찮다."""
    if p.get("id") in CODE_SCREEN:
        return []
    return [t for t in p.get("text") or [] if not re.search(KR_BRAND, t, re.I)]


def _direction(post):
    d = (post.get("direction") or "").lower()
    return "up" if d == "up" else "down" if d == "down" else "flat"


def _dir_ok(photos, post):
    """시세 화면 = 글 방향과 반대 화면 X(오른 날 하락 화면 · 내린 날 상승 화면). 방향 없는 사진은 늘 괜찮다."""
    d = _direction(post)
    bad = {"up": "down", "down": "up"}.get(d)
    return [p for p in photos if not bad or p.get("dir") != bad]


def _ai(post):
    """AI 생성 코스피 그림(사용자 생성) — 글 방향에 맞는 색만(상승 = 빨강 · 하락 = 파랑, 한국식)."""
    key = {"up": "코스피_상승", "down": "코스피_하락"}.get(_direction(post), "코스피_보합")
    return list(_load()["folder"].get(key, []))


def _cat_pool(cat, mk, prefer="common", post=None):
    """분류 하나의 사진 중 기사 나라에 맞는 것. prefer = common(업종: 공통 먼저) · own(사건: 같은 나라 먼저). 예비는 맨 끝."""
    ph = [p for p in _load()["cat"].get(cat, []) if p["nation"] in NAT_OK.get(mk, {"공통"})]
    if post is not None:
        ph = _dir_ok(ph, post)
    main = [p for p in ph if not p.get("reserve")] or ph
    first = [p for p in main if (p["nation"] == "공통") == (prefer == "common")]
    return first or main


def _folder(names, mk=None):
    ph = [p for n in names for p in _load()["folder"].get(n, [])]
    if mk == "kr":   # 한국 기사에 외국 거래소 사진 X(11-28 삼성증권 → 도쿄증권거래소)
        ph = [p for p in ph if not re.search(FOREIGN, p.get("title") or "")]
    return ph


def _board(mk, post):
    """증시 기사 = 시세 화면 + 거래소 · 증권가(한국 = 한국거래소 · 여의도 · AI 코스피, 미국 = 나스닥 · 월가 · 뉴욕증권거래소). 월가 사진을 한국 기사에 쓰지 않는다."""
    screens = _cat_pool("코스피", mk, "common", post) + _cat_pool("전광판", mk, "common", post)
    if mk == "kr":
        return screens + _folder(["한국거래소_·_코스피", "여의도"], "kr") + _ai(post)
    return screens + _folder(["나스닥", "월가", "뉴욕증권거래소"])


MNA = r"인수|합병|M&A|매각|지분|경영권|피인수|합작"   # 악수 사진 = 이 낱말이 제목에 있을 때만(12-01)
FIN = r"금융|증권|은행|보험|펀드|증시|자본시장"   # 인수합병 아닌 금융권 기업 사건 = 여의도
KRX_OTHER = r"가상자산|코인|암호|업비트|빗썸|코빗|뉴욕|도쿄|상하이|홍콩|런던|나스닥|NYSE|美|미국|일본|중국"   # '거래소' 가 한국거래소가 아닌 기사


def _krx_actor(post):
    """한국거래소가 직접 한 일(사이드카 · 서킷브레이커 · 거래 정지 · 상장 · 시장 조치) 기사인가(12-01 사용자).
    제목에 한국거래소 · 거래소(가상자산 · 외국 거래소 X) 또는 요약 · 본문 첫 문장 주어가 한국거래소('한국거래소에 따르면' 같은 출처 인용 X)."""
    title = post.get("title") or ""
    if re.search(r"한국거래소|KRX", title) or (re.search(r"(?<![가-힣])거래소", title) and not re.search(KRX_OTHER, title)):
        return True
    for txt in (post.get("summary"), post.get("body")):
        first = re.split(r"(?<=[.!?。])\s|\n", re.sub(r"[*=]", "", txt or "").strip(), maxsplit=1)[0]
        if re.search(r"한국거래소(?:\(KRX\))?(?:는|가|은|이)(?![가-힣])", first):
            return True
    return False


def _krx_building():
    """한국거래소 건물 사진만(시장 폴더의 여의도 · 시세 화면 · 외국 거래소 사진 X)."""
    return [p for p in _folder(["한국거래소_·_코스피"], "kr") if re.search(r"한국거래소|KRX|Korea Exchange", p.get("title") or "", re.I)]


def pick(post, stocks=(), used=None, keep=None):
    """post = 수집기 글(title · cat · sector · direction · id) · stocks = [(ticker, name, mk)] 글 종목(블로그 목록에 맞은 것).
    used = {사진 id: 마지막 쓴 시각} 다른 글에 붙은 사진(돌려 쓰기) · keep = 이 글에 이미 붙은 사진 id(_choose).
    → {photo, label: (로고 심볼, 이름) | None, kind, why} 또는 None."""
    d = _load()
    folders = d["folder"]
    title = post.get("title") or ""
    key = post.get("id") or post.get("slug") or title
    us = bool(re.search(US_WORDS, title))
    mk_title = "us" if us else "kr"

    def out(photos, kind, why, label=None, mk=None, text_ok=False):
        mk = mk or mk_title
        if not photos:
            return None
        if text_ok:   # 글자 규칙 풀기 = 철도(열차 이름 · KORAIL 은 외국 상표가 아님, 12-05 사용자)
            return {"photo": _choose(photos, key, used, keep), "label": label, "kind": kind, "why": why}
        shared = [p for p in photos if p.get("nation")]
        if shared:   # 같이 쓰는 사진 = 글자(상표 · 회사 이름)가 읽히면 뒤로 — 글자가 특정 회사를 가리킴(11-28 크래프톤 → BLACKPINK)
            photos = [p for p in photos if not (p.get("nation") and p.get("text") and p.get("id") not in CODE_SCREEN)] or photos
        if mk == "kr":   # 한국 기사 = 외국 글자(간판 · 상품 · 시세)가 읽히는 사진 빼기(11-28 홈플러스), 다 빠지면 그대로
            photos = [p for p in photos if not _foreign_text(p)] or photos
        return {"photo": _choose(photos, key, used, keep), "label": label, "kind": kind, "why": why}

    for k, f in PEOPLE.items():
        m = word_re(k).search(title)
        if m and not re.match(SKIP_AFTER, title[m.end():]):
            ph = folders.get(f) or []
            wide = [p for p in ph if p["w"] >= p["h"] * 1.2]   # 인물 = 가로 사진만(세로 사진은 높이 200 띠에서 얼굴이 잘림, 11-28 사용자 젠슨 황)
            return out(wide or ph, "인물", k)

    if not us and _krx_actor(post) and _krx_building():   # 한국거래소가 한 일 = 건물 사진(종목 · 증시 묶음보다 먼저 — 12-01 사이드카 기사에 여의도 사진)
        return out(_krx_building(), "기관", "한국거래소(건물)", mk="kr")

    cat = post.get("cat") or ""
    grp = group_of(title)
    if grp:   # 그룹 기사 = 기업 건물 + 그룹 이름표(12-04 — 계열사 첫째의 업종 사진이 붙던 것). 회장 이름이 제목에 있으면 위 인물 단계에서 이미 끝났다
        logo = GROUP_LOGO.get(grp, "")
        return out(_cat_pool(CT.FALLBACK, mk_title), "그룹", f"{grp}그룹 → {CT.FALLBACK}", ((logo + ".KS") if logo else "", grp + "그룹"), mk=mk_title)

    if cat == "MARKET_STRUCTURE" and not us and re.search(MARKET_WORD, title):   # 한국 증시 기사 = 시세 화면(12-04 — `코스피 상승 마감` 에 삼성전자 반도체 사진이 붙던 것)
        return out(_board("kr", post), "시장", "증시 기사 · 제목 " + re.search(MARKET_WORD, title).group(0), mk="kr")

    hit = None   # 주인공 = 글 종목 중 제목에 이름이 나온 첫 종목. 제목에 없는 종목(수집기가 나열한 관련 종목)은 주인공으로 삼지 않는다(12-04)
    for st in post.get("stocks") or []:
        code, nm = str(st.get("code") or ""), (st.get("name") or "").strip()
        h = next(((t, n, mk) for t, n, mk in stocks if t == code or n == nm), None) or _ref_find(code, nm) \
            or (code, nm, "kr" if re.fullmatch(r"\d{6}", code) else "")
        if in_title(title, nm, h[1]):
            hit = h
            break
    if not hit and not post.get("stocks"):
        hit = next(((t, n, mk) for t, n, mk in stocks if in_title(title, n)), None)
    if hit:
        t, name, mk = hit
        mk = mk or mk_title
        own = d["sym"].get((mk, t.upper())) if t else None
        if own:
            return out(own, "회사 사진", name, mk=mk)
        rec = _stock_rec(t, mk) if t else None
        c = CT.industry((rec or {}).get("sub"), t) if rec else (CT.industry(post.get("sector")) or CT.FALLBACK)
        logo = ((t + ".KS") if mk == "kr" else t) if t else ""
        for pat, tc in CT.TOPIC_WORD:   # 제목의 일이 회사 업종과 다르면(네이버 새벽배송 = 물류) 그 일 사진 + 회사 이름표. 사진이 없거나 같은 갈래(반도체 장비 ↔ 반도체)면 회사 업종 그대로
            m = re.search(pat, title)
            if m and tc != c and not (c or "").startswith(tc) and not tc.startswith(c or "-"):
                tp = _cat_pool(tc, mk, "own" if tc in CT.TOPIC_OWN else "common")
                if tp:
                    return out(tp, "주제 사진 + 이름표", f"{name} → 제목 {m.group(0)} → {tc} (회사 업종 {c})", (logo, name), mk=mk)
                break
        pool = _cat_pool(c, mk) or _folder(BORROW.get(c, {}).get(mk, []), mk)
        if not pool and c != CT.FALLBACK:
            c, pool = CT.FALLBACK + "(빌림)", _cat_pool(CT.FALLBACK, mk)
        return out(pool, "업종 사진 + 이름표", f"{name} → {c}" + ("" if rec else " (글 업종)"), (logo, name), mk=mk)

    if not re.search(TRANSPORT_SKIP, title):
        for pat, c in TRANSPORT:
            m = re.search(pat, title)
            if m:
                return out(_cat_pool(c, mk_title, "own"), "교통 시설", f"제목 {m.group(0)} → {c}", text_ok=(c == "철도"))   # 같은 나라 시설 먼저(12-05 한국 KTX 사진 등록) · 낱말은 맞았는데 사진이 없으면 사진 없음

    for kind, table in (("기관", INST), ("국제", WORLD), ("시장", MARKET)):
        for k, f in table.items():
            if word_re(k).search(title) and (k not in NEED or re.search(NEED[k], title)):
                if k == "정상회담" and re.search(r"미국|美|미중", title) and re.search(r"중국|中|미중", title):
                    f = "미중_관계"
                if f == "정부청사":   # 한국 정부 기사만 — 외국 정부 · 미국 기사는 다음 낱말로
                    if us or re.search(OTHER_GOV, title):
                        continue
                    return out(_folder(["정부세종청사", "정부서울청사"]), kind, k, mk="kr")
                if f == "한국거래소_·_코스피":   # 코스피 · 코스닥 기사 = 시세 화면 · 한국거래소 · 여의도 · AI(글 방향)
                    return out(_board("kr", post), kind, k, mk="kr")
                return out(folders.get(f) or [], kind, k)   # 낱말은 맞았는데 폴더가 비면 사진 없음(아래 분류로 내려가 엉뚱한 사진 X — 11-28 한국은행 → 연준 건물)

    if cat in ("CORP_EVENT", "EARNINGS"):   # 회사 이름 없는 기업 사건 · 실적 = 글 업종 사진(공통 먼저)
        c = CT.industry(post.get("sector"))
        if c and c != CT.FALLBACK and _cat_pool(c, mk_title):
            return out(_cat_pool(c, mk_title), "업종 사진", f"글 업종 '{post.get('sector')}' → {c}")
    for pat, c in CT.EVENT_WORD:   # 사건 낱말 — 분류보다 먼저(홈플러스 휴업 = 폐점 사진)
        if re.search(pat, title):
            pool = _cat_pool(c, mk_title, "own")
            if not pool and c == "관세":   # 한국 관세 기사 = 항구 컨테이너(관세 사진 = 미국 세관 건물)
                c, pool = "무역", _cat_pool("무역", mk_title, "own")
            if not pool and c == "선거":   # 한국 선거 = 국회(스웨덴 투표함 X)
                c, pool = "한국 국회", _folder(["한국_국회"]) if not us else []
            return out(pool, "사건", f"{re.search(pat, title).group(0)} → {c}")   # 파업처럼 그 나라 사진이 없으면 사진 없음(외국 시위 사진 X)
    if cat == "MARKET_STRUCTURE":
        return out(_board(mk_title, post), "시장", f"증시({'미국' if us else '한국'})")
    if cat == "RATES_FED":   # 금리 = 한국 기사 한국은행 · 미국 기사 연준 건물(금리 분류 사진 = 연준)
        return out(_folder(["한국은행"]) if not us else _folder(["미국_연준"]) + _cat_pool("금리", "us", "own"), "기관", f"금리({'미국' if us else '한국'})")
    if cat == "FISCAL_POLITICS":   # 정치 · 재정 = 한국 국회 · 미국 의회(11-28 점검: 한국 기사에 미국 의사당 X)
        return out(_folder(["한국_국회"]) if not us else _folder(["미국_의회"]) + _cat_pool("정치", "us", "own"), "기관", f"정치({'미국' if us else '한국'})")
    if cat == "REGULATION" and not us and not re.search(LAWSUIT, title):   # 한국 규제 · 정책 발표 = 정부청사(법정 · 판사봉은 소송 기사만, 11-29 사용자)
        return out(_folder(["정부세종청사", "정부서울청사"]), "기관", "규제(한국 · 소송 낱말 없음) → 정부청사", mk="kr")
    c = CT.EVENT_CAT.get(cat)
    if c and cat == "REGULATION" and not re.search(LAWSUIT, title):   # 미국 규제 기사인데 소송 낱말 없음 = 판사봉 X
        return out(_cat_pool(NEUTRAL, mk_title, "own"), "분류", f"{cat}(소송 낱말 없음) → {NEUTRAL}")
    if c and cat in CAT_NEED and not re.search(CAT_NEED[cat], title):   # 수집기 분류가 제목과 안 맞음 = 어느 업종도 가리키지 않는 사진
        return out(_cat_pool(NEUTRAL, mk_title, "own"), "분류", f"{cat}(제목에 분류 낱말 없음) → {NEUTRAL}")
    if c:
        pool = _cat_pool(c, mk_title, "own")
        if c == "인수합병" and not re.search(MNA, title):   # 인수합병 낱말 없는 기업 사건 = 악수 X(12-01 사용자: 증권시장안정펀드 기사에 악수 손)
            if not us and re.search(FIN, (post.get("sector") or "") + " " + title):
                return out(_folder(["여의도"]), "분류", f"{cat}(인수합병 낱말 없음 · 금융) → 여의도", mk="kr")
            c, pool = CT.FALLBACK, _cat_pool(CT.FALLBACK, mk_title)
        if not pool and c == "인수합병":   # 양복 악수가 그 나라에 없으면 기업 건물(11-29 사용자: 인수합병 = 악수 · 기업 빌딩)
            c, pool = CT.FALLBACK, _cat_pool(CT.FALLBACK, mk_title)
        return out(pool, "분류", f"{cat} → {c}")
    return None


def doubts(post, pick):
    """고른 사진을 한 번 더 본다 — 고르는 규칙과 따로, 제목과 사진이 어긋나 보이는 꼴을 찾는다(12-04). → [의심 이름]. 빈 목록 = 걸린 것 없음.
    발행기가 기록(records photo.doubt)에 남기고, photo_check.py 가 지난 기사 전체에 돌려 유형별로 센다. 글 발행은 막지 않는다."""
    title = post.get("title") or ""
    if not pick:
        return ["사진 없음"]
    out, p, kind = [], pick["photo"], pick["kind"]
    us = bool(re.search(US_WORDS, title))
    label = (pick.get("label") or ("", ""))[1]
    names = [(s.get("name") or "") for s in post.get("stocks") or []]
    if label and kind != "그룹" and not in_title(title, label, *names):
        out.append("이름표 회사가 제목에 없음")
    if kind == "회사 사진" and not in_title(title, pick["why"], *names):
        out.append("회사 사진의 회사가 제목에 없음")
    if group_of(title) and kind not in ("그룹", "인물"):
        out.append("그룹 기사인데 그룹 사진 아님")
    if re.match(rf"\s*({MARKET_WORD})", title) and kind not in ("시장", "기관", "인물"):
        out.append("제목 첫 낱말이 코스피 · 코스닥인데 시세 화면 아님")
    if p.get("nation") in ("한국", "미국") and p["nation"] != ("미국" if us else "한국") and kind not in ("회사 사진",):
        out.append("기사 나라와 사진 나라가 다름")
    if p.get("nation") == "그 밖":
        out.append("나라 표지가 그 밖인 사진")
    if not us and _foreign_text(p) and kind not in ("회사 사진", "인물"):
        out.append("한국 기사에 외국 글자 사진")
    if kind != "교통 시설" and kind not in ("회사 사진", "인물") and not re.search(TRANSPORT_SKIP, title) and any(re.search(pt, title) for pt, _ in TRANSPORT):
        out.append("교통 시설 기사인데 그 시설 사진 아님")
    cat = post.get("cat") or ""
    if kind == "분류" and cat in CAT_NEED and p.get("cat") == CT.EVENT_CAT.get(cat) and not re.search(CAT_NEED[cat], title):
        out.append("분류 사진인데 제목에 분류 낱말 없음")
    return out


def figure(pick, logo_html=None):
    """제목 아래 사진 칸(운영지침 4-6): 높이 200 · 모서리 10 · 출처 줄 11/16 #9CA3AF 오른쪽 · 요약 상자와 8(11-29 사용자 26 → 8).
    logo_html = 이름표 로고 그리는 함수(design_kit.ticker_logo) — 이름표가 있을 때만."""
    if not pick:
        return ""
    p = pick["photo"]
    chip = ""
    if pick.get("label") and logo_html:
        sym, name = pick["label"]
        logo = logo_html(sym, 24).replace("vertical-align:-4px;", "flex:none;") if sym else ""
        chip = (f'<span style="position:absolute;right:12px;bottom:12px;display:flex;align-items:center;gap:6px;height:32px;padding:0 12px 0 {4 if logo else 12}px;'
                f'border-radius:16px;background:#fff;font-size:14px;line-height:20px;font-weight:700;color:#111;">{logo}{_h.escape(name)}</span>')
    a = 'style="color:inherit;text-decoration:none;"'
    pos = "object-position:center 30%;" if p["h"] > p["w"] * 0.8 else ""   # 세로에 가까운 사진 = 위쪽 1/3 기준으로 잘라 얼굴 · 간판이 남게
    if p.get("ai"):   # 생성 이미지 = 출처 줄에 `AI 생성 이미지`만(운영지침 4-6)
        return (f'<figure data-news-photo="{p["id"]}" style="margin:0 0 8px;"><div style="position:relative;">'
                f'<img src="{p["url"]}" alt="AI 생성 이미지: {_h.escape(p["title"])}" width="{p["w"]}" height="{p["h"]}" loading="eager" '
                f'style="display:block;width:100%;height:200px;object-fit:cover;{pos}border-radius:10px;">{chip}</div>'
                f'<figcaption style="margin:6px 0 0;font-size:11px;line-height:16px;color:#9CA3AF;text-align:right;">AI 생성 이미지</figcaption></figure>')
    if p["license"] in NO_CREDIT:   # 출처 표시 의무 없는 사진 = 저작자 · 이용 조건 · 링크 없이 `자료 사진` 만(11-29 사용자). `자료 사진` = 그 사건 현장 사진 아님 표시라 남긴다
        cap = "자료 사진" + (" · 일부 자름" if p.get("crop") else "")
    else:   # CC BY · BY-SA = 저작자 → 원본 · 이용 조건 → 조건 글 링크가 이용 조건 / 공공누리 1유형 = 출처 표시 조건
        cap = (f'자료 사진 · <a href="{_h.escape(p["source"])}" {a} rel="nofollow noopener" target="_blank">{_h.escape(p["artist"])}</a>'
               f' · <a href="{_h.escape(p["license_url"])}" {a} rel="nofollow noopener" target="_blank">{_h.escape(p["license"])}</a>'
               + (" · 일부 자름" if p.get("crop") else ""))
    what = re.sub(r"^(File:|flickr: )", "", p.get("title") or "").rsplit(".", 1)[0] if (p.get("title") or "").startswith("File:") else re.sub(r"^flickr: ", "", p.get("title") or "")
    return (f'<figure data-news-photo="{p["id"]}" style="margin:0 0 8px;"><div style="position:relative;">'
            f'<img src="{p["url"]}" alt="자료 사진: {_h.escape(what)}" width="{p["w"]}" height="{p["h"]}" loading="eager" '
            f'style="display:block;width:100%;height:200px;object-fit:cover;{pos}border-radius:10px;">{chip}</div>'
            f'<figcaption style="margin:6px 0 0;font-size:11px;line-height:16px;color:#9CA3AF;text-align:right;">{cap}</figcaption></figure>')
