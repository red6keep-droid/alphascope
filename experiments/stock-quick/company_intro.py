"""종목 주가(간단 종목) 기업 소개 두 문장 — 한 번 만들어 저장, 다시 부르지 않는다.

왜: 종목마다 고정 페이지(전용 주소)를 만들면, 같은 틀로 찍은 853개가 서로 닮아 구글이 색인하지 않을 수 있다
    (11-10 정식 미국 종목 `크롤링됨 - 현재 색인 생성되지 않음` → 맨 앞 요약 닮음 87% → 74% 로 낮춘 일). 회사마다 다른 소개 문장이 가장 큰 차이.
모양: 정식 종목 소개(universe.ABOUT · universe_kr.ABOUT)와 같은 꼴 — "스타벅스는 … 기업이다. …" 두 문장, 숫자 없음.
      첫 문장 = 맨 앞 요약 아래 10px ※ 줄(lead_note), 전체 = `기업` 탭 소개. 정식 렌더러가 ABOUT 표를 읽으므로 apply() 가 표에 넣기만 한다.

재료: 야후 회사 설명(info.longBusinessSummary, 영어) — 하루 FETCH_CAP 종목까지 받아 저장(받은 날짜와 함께, 빈 설명도 저장해 다시 안 받음).
AI: Gemini lite 만(사슬 json-lite-only), 20종목 묶음, 하루 CALL_CAP 번까지.
    하루 한도(429 PerDay)면 사슬이 그 모델을 버리고 RuntimeError → 즉시 멈추고 다음 날 이어서. flash · Groq 로 넘기지 않는다.
    검사 통과 못 한 문장은 버린다(다음 날 다시). 야후 설명이 없는 종목 = 업종 문장(파이썬, AI 0).
저장: --cache(비공개 quick-state)/intro.json {sym: {"ko", "src": "yahoo"|"sector", "at", "model"}} · intro_src.json {sym: {"en", "at"}}

    .venv/bin/python experiments/stock-quick/company_intro.py --cache DIR [--only UBER,259960.KS] [--fetch N] [--calls N] [--dry]
"""
import argparse
import datetime
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, os.path.join(EXP, "stock-radar"), os.path.join(EXP, "kr-stocks")]

import design_kit as dk  # noqa: E402

FETCH_CAP = 200   # 하루 야후 회사 설명 받기 상한 — 상세 값(미국 90 · 한국 60)과 합쳐도 야후 요청이 몰리지 않게. 768종목이면 약 4거래일
CALL_CAP = 25     # 하루 Gemini lite 호출 상한 = 하루 500회의 5%
BATCH = 20
SRC_CHARS = 700   # 설명 앞부분만 — 첫 몇 문장에 무엇을 하는 회사인지가 있다

PROMPT = """아래는 상장 회사들의 영어 회사 설명이다. 회사마다 한국어 소개를 정확히 두 문장으로 써라.
- 첫 문장: "<한국어 회사 이름>은 … 기업이다." 또는 "<이름>는 …" (받침에 맞는 조사 하나만) 꼴로, 이 회사를 다른 회사와 구별하는 핵심 사업 하나를 구체적으로(예: "온라인 게임을 만드는", "차량 호출 앱을 운영하는").
  '관련 사업 · 솔루션 · 서비스를 제공하는' 같은 막연한 말과 지역 나열은 쓰지 마라. 회사 이름은 주어진 한국어 이름 그대로, 조사는 받침에 맞게.
- 둘째 문장: 설명에 나온 대표 제품 · 브랜드 · 서비스 이름과 주요 고객을 구체적으로. 예: "대표 게임은 …이다." "…와 …를 만들어 …에 판다."
- 업종 칸은 참고만 하고 그 이름을 문장에 그대로 붙이지 마라("식당 기업" X → "커피 전문점을 운영하는 기업" O).
- 문체: 평서체 '-다'로 끝낸다. 각 문장 70자 안팎.
- 숫자 · 연도 · 순위 · 점유율을 쓰지 마라. '최고 · 최대 · 선도 · 혁신 · 세계적' 같은 평가 말, 앞으로의 전망 · 투자 의견을 쓰지 마라.
- 설명에 없는 내용을 지어내지 마라. 영어 고유 제품명은 한국어로 옮기거나 그대로 둔다.
JSON 하나로만 답한다: {"<키>": "<두 문장>", ...} — 아래 모든 키를 빠짐없이.

키\t한국어 이름\t업종\t영어 설명"""


def _now():
    return datetime.date.today().isoformat()


def _load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(path, v):
    tmp = path + ".tmp"
    json.dump(v, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    os.replace(tmp, path)


def fix_josa(ko, name):
    """첫 머리 `한화는(는)` · `우버은(는)` 처럼 AI 가 지시문의 `은(는)` 을 베낀 것 → 받침에 맞는 조사 하나 (파이썬, dk.josa)."""
    m = re.match(r"^(.+?)\s*(?:은|는)?\s*\((?:은|는)\)\s*", ko or "")
    if m and name and m.group(1).strip() == name:
        return dk.josa(name, "은") + " " + ko[m.end():]
    return ko


def load(cache_dir):
    """{sym: 두 문장} — 렌더러가 쓰는 값만. 조사는 읽을 때도 고친다(예전에 저장된 것)."""
    ref = _load(os.path.join(EXP, "ref", "quick_ref.json"), {})
    names = {s: e.get("ko") or "" for m in ("us", "kr") for s, e in (ref.get(m) or {}).items()}
    return {s: fix_josa(v["ko"], names.get(s, "")) for s, v in _load(os.path.join(cache_dir, "intro.json"), {}).items() if v.get("ko")}


def apply(cache_dir):
    """정식 렌더러의 ABOUT 표에 넣는다 — 미국 = 티커, 한국 = 6자리 코드. 정식 종목 문구(직접 쓴 것)는 덮지 않는다."""
    import universe as U
    import universe_kr as K
    n = 0
    for s, ko in load(cache_dir).items():
        if s.endswith((".KS", ".KQ")):
            c = s.split(".")[0]
            if c not in K.ABOUT:
                K.ABOUT[c] = ko
                n += 1
        elif s not in U.ABOUT:
            U.ABOUT[s] = ko
            n += 1
    return n


def check(ko, name):
    """두 문장 · 한국어 · 숫자 없음 · 길이 · 평가 말 없음 · 회사 이름으로 시작."""
    if not isinstance(ko, str):
        return None
    ko = fix_josa(re.sub(r"\s+", " ", ko).strip(), name)
    sents = [x for x in re.split(r"(?<=다\.)\s*", ko) if x]
    hangul = len(re.findall(r"[가-힣]", ko))
    if not (1 <= len(sents) <= 3 and 30 <= len(ko) <= 260 and hangul >= len(ko) * 0.5):
        return None
    # 숫자 금지는 매출 · 순위 같은 수치를 막으려는 것 — 회사 이름(3M · F5 · L3해리스)과 기술 이름(3D · 5G)의 숫자는 뺀다
    # (2026-11-26: 이 넷이 날마다 AI 1번을 쓰고도 버려져 전용 페이지가 안 생겼다)
    bare = re.sub(r"\b[2-6][DG]\b", "", ko.replace(name, "")) if name else ko
    if re.search(r"\d", bare) or re.search(r"최고|최대|선도|혁신|세계적|유망|추천|매수|매도|전망", ko):
        return None
    if not ko.endswith("다.") or not ko.startswith(name[:2]):
        return None
    return ko


# 직접 쓴 소개 — AI 문장이 검사에서 날마다 버려지는 종목(설명에 제품 번호 · 연도가 많아 숫자가 섞임) · 야후 설명이 없어 업종 한 문장뿐인 종목.
# 근거 = 한국은 DART 최근 분기보고서 `사업의 개요`, 미국은 회사 연차보고서. AI 0, intro.json 에 src "hand" 로 저장(업종 문장 · AI 문장을 덮는다)
HAND = {
    "336260.KS": "두산퓨얼셀은 발전용 연료전지를 만들어 파는 기업이다. 천연가스에서 뽑은 수소로 전기와 열을 함께 만드는 인산형 연료전지 발전 설비를 공급하고, 수소 에너지 설비도 만든다.",
    "FISV": "파이서브는 은행과 가맹점에 결제 · 금융 소프트웨어를 파는 핀테크 기업이다. 은행의 계좌 관리 · 카드 처리 시스템을 공급하고, 가맹점용 결제 단말 · 소프트웨어 클로버(Clover)를 운영한다.",
    "000250.KQ": "삼천당제약은 처방 위주의 전문의약품을 만들어 파는 제약 기업이다. 항생제와 순환기 · 소화기 질환 치료제, 안약을 생산하고, 자회사 옵투스제약을 통해 점안제를 만든다.",
    "007390.KQ": "네이처셀은 자기 지방에서 뽑은 줄기세포로 치료제를 개발하는 바이오 기업이다. 퇴행성관절염 줄기세포치료제 조인트스템의 미국 임상을 진행하고, 줄기세포 배양 배지 · 배양액 화장품 · 비건 건강음료도 판다.",
    "023160.KQ": "태광은 플랜트 배관을 잇는 관이음쇠를 만드는 기업이다. 산업용 배관 자재를 만들어 각종 플랜트 설비에 공급하고, 자회사를 통해 이차전지 생산설비 부품도 만든다.",
    "031980.KQ": "피에스케이홀딩스는 반도체 패키징 공정용 장비를 만드는 기업이다. 패키징 공정의 잔여물을 걷어 내는 디스컴(Descum) 장비와 범프를 녹여 붙이는 리플로우(Reflow) 장비를 팔고, 부품 · 기술 서비스도 제공한다.",
    "032820.KQ": "우리기술은 원자력발전소의 감시 · 제어 시스템을 만드는 기업이다. 원전의 두뇌 역할을 하는 계측제어설비(MMIS)를 국산화해 공급하고, 해상풍력 · 방위 · 스마트팜 사업도 한다.",
    "036930.KQ": "주성엔지니어링은 반도체 · 디스플레이 · 태양광 제조 장비를 만드는 기업이다. 웨이퍼 위에 얇은 막을 입히는 증착 장비가 주력이며, 원자층 증착(ALD) 장비를 반도체 회사에 공급한다.",
    "039200.KQ": "오스코텍은 신약 후보물질을 개발해 제약회사에 기술이전하는 바이오 기업이다. 국내 제약사에 넘긴 폐암 표적항암제 물질에서 로열티를 받고, 치과용 골이식재와 건강기능식품 소재도 판다.",
    "041830.KQ": "인바디는 체성분분석기를 만드는 의료기기 기업이다. 병원 · 피트니스센터용 전문가용 체성분분석기가 매출의 대부분이고, 가정용 체성분분석기와 자동혈압계도 만들어 주로 해외에 판다.",
    "041960.KQ": "코미팜은 동물용 백신 · 의약품을 만드는 기업이다. 동물용 백신과 임상병리검사 대행 서비스를 팔고, 아프리카돼지열병 백신과 사람용 항암제 · 암성 통증 치료제를 개발하고 있다.",
    "043260.KQ": "성호전자는 필름 콘덴서와 전원공급장치를 만드는 전자부품 기업이다. 전기 · 전자기기의 전류를 안정시키는 필름 콘덴서가 주력이고, 자회사를 통해 광통신 공정장비와 반도체 온도제어장비도 만든다.",
    "050890.KQ": "쏠리드는 이동통신 중계기와 기지국 장비를 만드는 통신장비 기업이다. 건물 안 통신 품질을 높이는 인빌딩 분산안테나(DAS)와 광전송장비를 국내외 통신사에 공급하고, 자회사를 통해 군 통신 장비도 만든다.",
    "058610.KQ": "에스피지는 소형 기어드 모터를 만드는 기업이다. 모터에 감속 기어를 붙인 제품을 공장 자동화 설비 · 사무기기 · 가전에 공급하고, 로봇용 정밀 감속기도 만든다.",
    "060370.KQ": "LS마린솔루션은 해저케이블과 땅속 전력케이블을 깔고 유지보수하는 시공 기업이다. 해저 시공과 자회사 LS빌드윈의 지중 시공을 묶어 일괄 공사를 맡으며, 매출 대부분이 해외에서 나온다.",
    "064760.KQ": "티씨케이는 반도체 장비에 들어가는 소모성 부품을 만드는 기업이다. 반도체 공정 장비용 실리콘카바이드(SiC) 링 · 웨이퍼가 매출의 대부분이고, 잉곳 성장 장비용 흑연 부품도 만든다.",
    "067310.KQ": "하나마이크론은 반도체 패키징과 테스트를 맡는 후공정 기업이다. 반도체 칩을 패키징 · 테스트해 모듈로 만들고, 자회사 하나머티리얼즈를 통해 식각 장비용 실리콘 부품도 만든다.",
    "077360.KQ": "덕산하이메탈은 반도체 패키징용 접합 소재를 만드는 기업이다. 칩과 기판을 납땜으로 잇는 솔더볼과 아주 작은 마이크로 솔더볼, 솔더 페이스트를 반도체 후공정 업체에 판다.",
    "078600.KQ": "대주전자재료는 전자부품용 소재를 만드는 기업이다. 적층세라믹콘덴서(MLCC) 같은 칩 부품에 쓰는 전도성 페이스트를 팔고, 전기차 배터리용 실리콘 음극재와 태양전지 전극 소재도 만든다.",
    "080220.KQ": "제주반도체는 모바일 · 사물인터넷 기기용 메모리 반도체를 설계하는 기업이다. 낸드 플래시와 디램을 한 패키지에 담은 낸드 MCP가 주력이고, 저전력 디램 · 낸드 플래시도 자동차 · 사물인터넷 기기 업체에 판다.",
    "082920.KQ": "비츠로셀은 리튬 일차전지를 만드는 배터리 기업이다. 계량기 · 군수 장비 등에 쓰이는 리튬전지를 팔고, 미국 자회사를 통해 석유 시추 장비용 고온 배터리 팩도 만든다.",
    "083450.KQ": "GST는 반도체 · 디스플레이 공정용 가스 정화 장비를 만드는 기업이다. 공정에서 나온 유해가스를 걸러 내는 스크러버와 공정 온도를 일정하게 지키는 칠러가 주력 제품이다.",
    "083650.KQ": "비에이치아이는 발전소 보일러와 열교환 설비를 만드는 발전 기자재 기업이다. 복합화력 · 열병합 발전소용 배열회수보일러(HRSG)가 매출의 절반을 넘고, 화력발전 보일러와 복수기 · 열교환기도 만들어 전력회사 · 건설사에 공급한다.",
    "084370.KQ": "유진테크는 반도체 웨이퍼 위에 얇은 막을 입히는 증착 장비를 만드는 기업이다. 저압 화학기상증착(LPCVD) 장비와 원자층 증착(ALD) 장비를 반도체 회사에 공급하고, 반도체용 전구체 소재도 판다.",
    "086450.KQ": "동국제약은 일반의약품과 전문의약품을 만드는 제약 기업이다. 잇몸약 인사돌, 상처 치료제 마데카솔, 구내염 치료제 오라메디, 갱년기 치료제 훼라민큐가 대표 제품이고, 항암제 · 마취제 같은 전문의약품도 만든다.",
    "087010.KQ": "펩트론은 약효가 오래가는 펩타이드 의약품을 개발하는 바이오 기업이다. 약물을 몸속에 오래 머물게 하는 스마트데포(SmartDepot) 기술로 장기 지속형 주사제를 설계하고, 자체 공장에서 임상 · 상업용 의약품을 만든다.",
    "090710.KQ": "휴림로봇은 공장 자동화용 산업 로봇을 만드는 기업이다. 직선으로 움직이는 직각좌표로봇과 모션 컨트롤러, 로봇 응용 시스템을 팔고, 서비스 로봇 사업도 한다.",
    "092870.KQ": "엑시콘은 메모리 반도체 검사장비를 만드는 기업이다. 디램 같은 메모리 칩의 성능과 불량을 가려내는 테스터를 개발해 반도체 회사의 양산 라인에 공급한다.",
    "095340.KQ": "ISC는 반도체 칩 검사에 쓰는 테스트 소켓을 만드는 기업이다. 실리콘 러버 소켓과 포고핀 소켓을 국내외 반도체 회사에 팔고, 테스트 장비 부품 · 소재도 공급한다.",
    "095610.KQ": "테스는 반도체 전공정 장비를 만드는 기업이다. 얇은 막을 입히는 플라즈마 화학기상증착(PECVD) 장비와 가스로 막을 깎아 내는 건식 식각 장비를 주로 국내 반도체 회사에 공급한다.",
    "099320.KQ": "쎄트렉아이는 지구관측 인공위성을 만드는 기업이다. 중 · 소형 위성과 위성 탑재체 · 부품, 위성 관제 소프트웨어를 만들고, 자회사를 통해 위성 영상을 팔고 분석한다.",
    "100790.KQ": "미래에셋벤처투자는 벤처기업에 투자하는 벤처캐피털이다. 투자조합과 사모펀드(PEF)를 만들어 초기 기업과 중소 · 중견 기업에 투자하고, 투자금을 회수해 다시 투자한다.",
    "101490.KQ": "에스앤에스텍은 반도체 · 디스플레이용 블랭크마스크를 만드는 소재 기업이다. 웨이퍼에 회로를 새기는 포토마스크의 원재료인 블랭크마스크를 석영 기판에 금속막과 감광액을 입혀 만든다.",
    "102710.KQ": "이엔에프테크놀로지는 반도체 · 디스플레이 공정용 특수 화학제품을 만드는 기업이다. 식각액 · 신너 · 현상액 같은 공정 약품과 포토레지스트 원료, 반도체 연마(CMP)용 슬러리를 공급한다.",
    "126340.KQ": "비나텍은 전기를 빠르게 저장하고 내보내는 슈퍼커패시터를 만드는 기업이다. 데이터센터 무정전 전원장치 · 전력망 등에 쓰이는 슈퍼커패시터와 수소연료전지 핵심 소재 · 부품을 만든다.",
    "131290.KQ": "티에스이는 반도체 검사에 쓰는 부품 · 장비를 만드는 기업이다. 웨이퍼 상태의 칩을 검사하는 프로브카드와 인터페이스 보드 · 테스트 소켓이 주력이고, 전자제품 검사 부품과 반도체 검사 용역도 한다.",
    "131970.KQ": "두산테스나는 시스템 반도체 후공정 중 테스트를 전문으로 하는 기업이다. 반도체 회사가 맡긴 웨이퍼 · 패키지의 불량을 검사하고, 검사가 끝난 웨이퍼를 다시 배열 · 분류하는 공정도 맡는다.",
    "140410.KQ": "메지온은 희귀 질환 신약을 개발하는 제약 기업이다. 선천성 심장 질환인 단심실증 치료제의 미국 추가 임상을 진행하고, 다낭신증 치료제도 개발하고 있다.",
    "189300.KQ": "인텔리안테크는 위성통신 안테나를 만드는 기업이다. 선박 · 육상 · 항공기용 위성통신 안테나와 저궤도 위성 지상국 안테나를 만들어 위성통신 사업자에 공급한다.",
    "214370.KQ": "케어젠은 펩타이드를 설계 · 생산하는 생명공학 기업이다. 펩타이드와 성장인자 단백질로 전문 테라피 제품, 기능성 화장품, 건강기능식품 원료를 만들어 팔고, 펩타이드 신약 후보물질도 개발한다.",
    "218410.KQ": "RFHIC는 질화갈륨(GaN) 화합물 반도체를 만드는 기업이다. 무선통신 기지국과 레이더 같은 방위 장비에 쓰는 질화갈륨 트랜지스터 · 전력증폭기와 마이크로웨이브 발생기를 만든다.",
    "237690.KQ": "에스티팜은 의약품 원료를 위탁 개발 · 생산(CDMO)하는 기업이다. 올리고핵산 치료제 원료 생산이 주력이고, 저분자 신약 원료와 mRNA 치료제용 소재도 만든다.",
    "388720.KQ": "유일로보틱스는 공장 자동화용 산업 로봇을 만드는 기업이다. 사출성형기에서 제품을 꺼내 옮기는 직교 로봇과 다관절 · 협동 로봇, 원료 자동공급장치를 묶은 자동화 시스템을 판다.",
    "415640.KS": "KB발해인프라는 사회기반시설 사업에 투자하는 인프라 투융자회사다. 민간투자 도로 같은 사업에 돈을 빌려주거나 지분을 사서 받은 이자 · 배당을 주주에게 나눠 준다.",
    "445680.KQ": "큐리옥스바이오시스템즈는 세포 분석 공정을 자동화하는 장비와 소모품을 만드는 기업이다. 원심분리기 없이 세포를 씻어 내는 플루토 워시(Pluto Wash) 기술을 자동 실험 장비에 얹어 바이오 연구 · 신약 개발 현장에 판다.",
    "457190.KS": "이수스페셜티케미컬은 정밀화학 제품을 만드는 화학 기업이다. 합성고무 첨가제 TDM 같은 정밀화학 제품과 용제를 만들고, 전고체 배터리 고체전해질 원료인 황화리튬도 생산한다.",
    "950160.KQ": "코오롱티슈진은 세포 유전자 치료제를 개발하는 바이오 기업이다. 무릎 골관절염 치료제 TG-C의 미국 마지막 단계 임상을 진행하고, 고관절 골관절염 · 척추 디스크 질환으로 넓히는 개발도 하고 있다.",
}


def sector_sentence(e):
    """야후 설명이 없을 때 — 업종 · 세부 업종으로 (AI 0). 한 문장."""
    name, sub, sec = e.get("ko") or e.get("en"), e.get("sub") or "", e.get("sector") or ""
    what = f"{sec} 업종의 {sub} 기업이다." if sub and sub != sec else f"{sec} 업종 기업이다."
    return f"{dk.josa(name, '은')} {what}"


def fetch_src(syms, cap):
    """야후 회사 설명 — 종목마다 info 한 번. 실패하면 그 종목은 다음 날 다시(저장 안 함)."""
    import yfinance as yf
    got = {}
    for s in syms[:cap]:
        try:
            got[s] = {"en": ((yf.Ticker(s).info or {}).get("longBusinessSummary") or "").strip(), "at": _now()}
        except Exception as e:  # noqa: BLE001
            print(f"[intro] {s} 설명 실패: {str(e)[:80]}")
        time.sleep(0.6)
    return got


def run(cache_dir, ref, only=None, fetch_cap=FETCH_CAP, call_cap=CALL_CAP, dry=False):
    """ref = quick_ref.json — 정식 종목(full)은 건너뛴다(직접 쓴 소개가 있다)."""
    intro_p, src_p = os.path.join(cache_dir, "intro.json"), os.path.join(cache_dir, "intro_src.json")
    intro, src = _load(intro_p, {}), _load(src_p, {})
    entries = {s: e for m in ("us", "kr") for s, e in (ref.get(m) or {}).items() if not e.get("full")}
    if only:
        entries = {s: e for s, e in entries.items() if s in only}
    todo = [s for s in sorted(entries) if s not in intro]
    # 업종 문장은 업종을 고치면 다시 쓴다 — AI 0 (2026-11-25: 네이처셀 `무알코올 음료 기업` · 케어젠 `종합 화학 기업`, ref/kr_industry_fix.json)
    for s in sorted(entries):
        if (intro.get(s) or {}).get("src") == "sector" and intro[s]["ko"] != (new := sector_sentence(entries[s])):
            intro[s] = {"ko": new, "src": "sector", "at": _now(), "model": ""}

    for s in [x for x in entries if x in HAND and (intro.get(x) or {}).get("ko") != HAND[x]]:
        intro[s] = {"ko": HAND[s], "src": "hand", "at": _now(), "model": ""}
    todo = [s for s in todo if s not in intro]

    need_src = [s for s in todo if s not in src]
    if need_src and fetch_cap:
        src.update(fetch_src(need_src, fetch_cap))
        if not dry:
            _save(src_p, src)

    # 설명이 빈 종목 = 업종 문장 (AI 0)
    for s in todo:
        if s in src and not src[s]["en"]:
            intro[s] = {"ko": sector_sentence(entries[s]), "src": "sector", "at": _now(), "model": ""}

    ready = [s for s in todo if s not in intro and (src.get(s) or {}).get("en")]
    calls = made = 0
    if ready and call_cap:
        from llm_chain import LLMPool
        pool = LLMPool("json-lite-only", label="quick-intro")
        for i in range(0, len(ready), BATCH):
            if calls >= call_cap:
                break
            part = ready[i:i + BATCH]
            body = "\n".join(f"{s}\t{entries[s].get('ko') or entries[s].get('en')}\t{entries[s].get('sub') or entries[s].get('sector') or ''}\t"
                             + re.sub(r"\s+", " ", src[s]["en"])[:SRC_CHARS] for s in part)
            calls += 1
            try:
                val = pool.generate_json(PROMPT + "\n" + body, temperature=0.2, max_tokens=4000)
            except Exception as e:  # noqa: BLE001 — 하루 한도(PerDay) 포함: 멈추고 다음 날 이어서
                print(f"[intro] AI 멈춤 — 다음 실행에 이어서: {str(e)[:160]}")
                break
            for s in part:
                ko = check((val or {}).get(s) if isinstance(val, dict) else None, entries[s].get("ko") or "")
                if ko:
                    intro[s] = {"ko": ko, "src": "yahoo", "at": _now(), "model": pool.last_model or ""}
                    made += 1
    if not dry:
        _save(intro_p, intro)
    left = sum(1 for s in entries if s not in intro)
    print(f"[intro] 설명 받음 {sum(1 for s in need_src[:fetch_cap] if s in src)} · AI {calls}번 · 새 소개 {made}"
          f" · 업종 문장 {sum(1 for v in intro.values() if v['src'] == 'sector')} · 전체 {len(intro)}/{len(entries)} · 남음 {left}")
    return intro


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--fetch", type=int, default=FETCH_CAP)
    ap.add_argument("--calls", type=int, default=CALL_CAP)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    ref = _load(os.path.join(EXP, "ref", "quick_ref.json"), {})
    only = {x.strip() for x in a.only.split(",") if x.strip()} or None
    out = run(a.cache, ref, only, a.fetch, a.calls, a.dry)
    for s in sorted(only or [])[:10]:
        print(s, "→", (out.get(s) or {}).get("ko"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from dotenv import load_dotenv

    load_dotenv(os.path.join(EXP, "..", ".env"))
    main()
