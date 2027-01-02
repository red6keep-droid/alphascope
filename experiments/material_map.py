"""재료 지도 줄 대응표 — 우리 기록을 읽을 때 재료 지도(비공개 기획/재료-지도.md 8절) 줄 번호를 붙인다.

기록 줄에는 지도 줄 번호를 적지 않는다(쓰는 쪽을 바꾸지 않음 · 지난 기록에도 같은 표로 붙음). 표가 바뀌면 이 파일만 고친다.
돌려주는 값 = 줄 번호 튜플.
    ("A3",)            한 줄로 정해짐
    ("A8-1", "A8-2")   후보가 여럿 — 원문(당사자 · 내용)을 봐야 가림
    ()                 이름만으로 못 정함(기타경영사항 · 8-K 8.01 등) — 원문
    NOT_MATERIAL       재료 아님(주주명부 · 투자설명서 · 주총 소집 · 첨부 서류 …)
AI 0 · 수집 0.

    python experiments/material_map.py <records/disclosures/kr/YYYY-MM.jsonl> [...]   # 공시 기록에 줄을 붙여 셈(표 점검용)
"""

import json
import re
import sys

NOT_MATERIAL = ("—",)

# ---------------------------------------------------------------- 종목 카드 판정 키(signal_groups.py) → 지도 줄. 조건 줄은 `조건:이름`
VERDICT_KEY = {
    "revenue": ("A1-4",),
    "eps": ("C④",),
    "analysts": ("C②",),
    "broker": ("C③",),
    "bsi": ("B3-2a",),
    "biz_work": ("B3-2b",),
    "biz_work2": ("B3-2b",),
    "biz_money": ("B3-2c",),
    "pairs": ("B5-3", "N6"),
    "sector_flow": ("C⑧", "C⑩-2"),
    "short": ("C⑨",),
    "picks": ("N9",),
    "news": (),          # 뉴스 · 방송 분위기 — 여러 재료가 섞인 값
    "news_ops": (),
    "momentum": ("조건:12개월 모멘텀",),
    "ma": ("조건:평균선 대비",),
    "tech": ("조건:기술지표 방향",),
    "overheat": ("조건:과열 신호",),
    "regime": ("조건:증시 분위기",),
    "shock": ("조건:시장 충격 국면",),
}


def verdict_lines(row):
    """판정 기록 한 줄(id = '종목/키' · 방송 의견은 해시) → 줄."""
    key = str(row.get("id") or "").split("/")[-1]
    if key in VERDICT_KEY:
        return VERDICT_KEY[key]
    return ("N9",) if row.get("family") == "바깥 의견" else ()


# ---------------------------------------------------------------- 그날 시장 기록 칸 → 지도 줄 (앞에서부터 가장 긴 경로가 이김)
KR_MARKET_FIELD = {   # kr-state records/market/{연}/{날짜}.json
    "idx": ("B1",), "top": ("B1",), "groups": ("B1", "C⑧"), "crash": ("조건:급락장에서 버틴 종목",),
    "market.heat": ("B1",), "market.mcap": ("B1",), "market.kospi": ("B1",),
    "market.foreign": ("C⑥",), "market.investor_m": ("C⑥",), "market.investor_share": ("C⑥",),
    "market.funds_m": ("C⑨",), "market.money": ("C⑨", "C⑥"), "market.derivatives": ("C⑨-1",),
    "market.rates.base_rate": ("B2-2",), "market.rates.ktb3": ("B2-4",), "market.rates.ktb10": ("B2-4",),
    "market.rates.corp_aa": ("C⑫",), "market.rates.corp_bbb": ("C⑫",), "market.valuation": ("C⑫",),
    "market.fx": ("B2-4",), "market.macro": ("B2-1",), "market.macro.bsi": ("B3-2a",), "market.macro.op_margin": ("B3-2c",),
    "market.news": ("B2-1",),        # 한국은행 뉴스심리지수 — 보도량 아님
    "market.household": ("B2-1",), "market.overnight": ("N6", "B5-3"),
    "cal": ("N1", "B2-1"), "earn": ("A1-1",), "sectors": ("C⑧",), "rs": ("C⑧",), "market_state": ("조건:자리",),
    "market.rates": ("B2-4",),   # 아래 칸이 표에 없을 때
}
US_MARKET_FIELD = {   # report-state history/{날짜}.json
    "series": ("B1",), "series.CL=F": ("B3-1",), "series.GC=F": ("B3-1",), "series.HG=F": ("B3-1",), "series.GLD": ("B3-1",),
    "series.^TNX": ("B2-4",), "series.^FVX": ("B2-4",), "series.^IRX": ("B2-4",), "series.KRW=X": ("B2-4",), "series.HYG": ("C⑫",), "series.TLT": ("B2-4",),
    "series.EWY": ("N6",), "series.^VIX": ("조건:시장 충격 국면",), "position": ("B1",), "normal": ("B1",), "split": ("B1",), "breadth": ("조건:시장 폭",),
    "sectors": ("C⑧",), "rs": ("C⑧",), "rs_idx": ("C⑧",), "regime": ("조건:증시 분위기",), "status": ("조건:증시 분위기",),
    "mood": ("조건:증시 분위기",), "shock": ("조건:시장 충격 국면",), "vix": ("조건:시장 충격 국면",), "tech_idx": ("조건:지수 기술지표 방향",),
    "rates": ("B2-4",), "rates.fed_funds": ("B2-2",), "fx": ("B2-4",), "korea": ("N6", "B5-3"), "ewy": ("N6",),
    "calendar": ("N1", "B2-1"),
}   # 표에 없는 칸(date · as_of · symbols · watch · *_check · stats_built) = 실행 정보, 재료 아님


def field_lines(path, table):
    """'market.rates.corp_bbb' 같은 칸 경로 → 줄. 가장 긴 앞부분이 표에 있으면 그것."""
    parts = path.split(".")
    for i in range(len(parts), 0, -1):
        k = ".".join(parts[:i])
        if k in table:
            return table[k]
    return ()


# ---------------------------------------------------------------- 한국 공시 이름(DART 목록 보고서 이름) → 지도 줄
# 순서가 뜻이다 — 앞 규칙이 먼저(`…배당을위한주주명부폐쇄` 는 재료 아님이 배당보다 먼저).
KR_RULES = [
    (("주주명부폐쇄", "투자설명서", "일괄신고", "효력발생안내", "주주총회", "의결권대리행사", "공정거래자율준수", "지속가능경영보고서",
      "동일인등출자계열회사와의상품", "특수관계인과의내부거래", "부동산임대", "부동산임차", "특수관계인에대한증여",
      "특수관계인으로부터기타유가증권", "정정신고서제출요구", "기업설명회",
      # 공정거래법 대규모 내부거래 공시 — 계열사끼리 돈 · 자산이 오가는 일. 회사 밖으로 나가는 큰 거래는 거래소 공시(유형자산 취득 등)로 따로 나옴
      "특수관계인으로부터부동산매수", "특수관계인과의수익증권거래", "약관에의한금융거래",
      "기업지배구조보고서", "정보보호현황",
      "대규모기업집단현황공시", "지급수단별ㆍ지급기간별지급금액"), NOT_MATERIAL),   # 공정거래법 그룹 현황 · 하도급 대금 지급 현황(12-20 사용자)
    (("단일판매ㆍ공급계약",), ("A3",)),
    (("영업(잠정)실적", "매출액또는손익구조", "결산실적공시예고", "분기보고서", "반기보고서", "사업보고서"), ("A1-1",)),
    (("장래사업ㆍ경영계획",), ("A1-3",)),
    (("회사분할합병", "회사분할결정"), ("A8-3 분할",)),
    (("회사합병", "증권신고서(합병)", "합병등종료", "주식교환ㆍ이전"), ("A8-1", "A8-2")),
    (("공개매수",), ("A10",)),
    (("영업정지",), ("A8-3 사업 철수",)),
    (("유형자산양도", "영업양도", "타법인주식및출자증권처분", "자산양도", "특수관계인에대한주식의처분"), ("A8-3 자산 매각",)),
    (("벌금등의부과",), ("A15-3",)),
    (("영업양수", "유형자산양수", "자산양수"), ("A8-2",)),
    (("타법인주식및출자증권취득", "타법인주식및출자증권양수", "특수관계인에대한출자", "특수관계인으로부터주식의취득",
      "지주회사의자회사편입"), ("A20",)),
    (("유상증자", "전환사채권발행", "신주인수권부사채권발행", "증권발행결과", "자기전환사채매도",
      "전환사채매수선택권행사자지정", "전환가액의조정", "행사가액의조정"), ("A9-1",)),
    (("교환사채권발행", "조건부자본증권발행", "채무증권발행", "증권신고서(채무증권)", "단기차입금증가", "사채권발행"), ("A9-2",)),
    (("기업가치제고계획", "자기주식", "주식소각", "현금ㆍ현물배당결정", "무상증자", "감자결정", "주식분할결정", "주식병합결정", "신탁계약", "주식배당결정"), ("A9-3",)),
    (("대표이사변경", "대표이사(대표집행임원)변경"), ("A11-1",)),
    (("독립이사", "주식매수선택권", "임원의변동"), ("A11-2",)),
    (("최대주주변경", "주식등의대량보유", "특정증권등소유상황", "특정증권등거래계획", "최대주주등소유주식"), ("A10",)),
    (("소송등의판결",), ("A15-1",)),
    (("소송등의제기",), ("A15-2",)),
    (("풍문또는보도", "조회공시요구"), ("A16-4",)),
    (("관리종목", "상장폐지", "회생절차", "파산", "부도발생", "해산사유", "상장적격성"), ("A16-2",)),
    (("회계처리기준위반", "감사의견", "외부감사인", "감사인지정"), ("A16-1",)),
    (("자본잠식", "채무보증", "금전대여", "자금대여", "채무인수", "타인에대한담보제공", "특수관계인에대한담보제공"), ("A21",)),
    (("신규시설투자", "유형자산취득"), ("A5",)),   # 유형자산취득 = 거래소 수시공시(설비 · 토지 · 건물 — 짓기 · 사기 모두)
    (("생산중단", "생산재개", "중대재해발생"), ("A14",)),
    (("투자판단관련주요경영사항",), ()),   # 임상 · 허가 · 수주 · 투자 등 무엇이든 — 원문을 읽어야 줄이 정해짐(12-20 사용자, 전엔 A7-1 고정)
    (("횡령ㆍ배임",), ("A15-2",)),   # 돌발 수사 · 고소(12-20 사용자)
    (("불성실공시법인",), ("A16-1",)),   # 공시 위반 — 지정 · 지정예고(12-20 사용자)
    (("특허권취득",), ("A6",)),
]
SUBSIDIARY = re.compile(r"\((자회사의 ?주요경영사항|종속회사의 ?주요경영사항)\)")


def kr_title_lines(title):
    """보고서 이름 → 줄. `[기재정정]` · `주요사항보고서(…)` 껍데기를 벗기고 앞 규칙부터. `기타경영사항` · `수시공시의무관련사항` = () 원문."""
    t = re.sub(r"^(\[[^\]]*\])+", "", str(title or "")).replace(" ", "")
    m = re.match(r"주요사항보고서\((.*)\)", t)
    if m:
        t = m.group(1)
    for words, lines in KR_RULES:
        if any(w.replace(" ", "") in t for w in words):
            return lines
    return ()


def kr_is_subsidiary(title):
    """자회사 · 종속회사의 일을 모회사가 낸 공시인가 — 같은 줄이지만 대상이 다르다."""
    return bool(SUBSIDIARY.search(str(title or "")))


# ---------------------------------------------------------------- 미국 8-K 항목 번호 · 서식 → 지도 줄
US_8K_ITEM = {
    "1.01": ("A3", "A8-1", "A8-2", "A9-2", "A20"),   # 중요 계약 — 수주 · 인수 · 차입 · 출자 무엇이든, 원문으로 가림
    "1.02": ("A3",), "1.03": ("A16-2",), "1.05": ("A14",),
    "2.01": ("A8-1", "A8-2", "A8-3 자산 매각"), "2.02": ("A1-1",), "2.03": ("A9-2",), "2.04": ("A21",),
    "2.05": ("A13", "A8-3 사업 철수"), "2.06": ("A21",),
    "3.01": ("A16-2",), "3.02": ("A9-1",), "3.03": ("A9-3",),
    "4.01": ("A16-1",), "4.02": ("A16-1",),
    "5.01": ("A10", "A8-1"), "5.02": ("A11-1", "A11-2"), "5.03": ("A11-2",),
    "5.04": NOT_MATERIAL, "5.05": NOT_MATERIAL, "5.07": NOT_MATERIAL, "9.01": NOT_MATERIAL,
    "7.01": (), "8.01": (),   # 공정 공시 · 기타 — 원문
}


def us_filing_lines(form, title):
    """미국 공시 한 줄 → 8-K 항목마다 줄을 모은 것. Form 4 = A10. 첨부(9.01)만 있으면 재료 아님."""
    if str(form) == "4":
        return ("A10",)
    out, unknown = [], False
    for it in re.findall(r"Item (\d\.\d\d)", str(title or "")):
        lines = US_8K_ITEM.get(it, ())
        if lines == NOT_MATERIAL:
            continue
        if not lines:
            unknown = True
        out += [x for x in lines if x not in out]
    if out:
        return tuple(out)
    return () if unknown else NOT_MATERIAL


def disclosure_lines(row):
    """공시 기록(records/disclosures) 한 줄 → 줄."""
    if str(row.get("id", "")).startswith("kr/"):
        return kr_title_lines(row.get("title"))
    return us_filing_lines(row.get("form"), row.get("title"))


# ---------------------------------------------------------------- 미국 뉴스 분류(이슈 코드 18종 + 세부 주제) · 인물 발언 → 지도 줄
# 이슈 코드는 굵어서 줄 여럿으로 갈린다(지도 4절 · 9-4). 세부 주제(영어 topic)가 줄 하나를 가리키면 그 줄, 아니면 코드의 후보 줄 전부.
US_TOPIC_LINE = [   # 앞에서부터 처음 맞는 것. 가격 그 자체를 말한 주제 = B1(카드 · 전망 재료에 싣지 않는 줄)
    (r"stock performance|stock price|price move|valuation|technical|market cap|52.week|all.time high", "B1"),
    (r"analyst rating|price target|upgrade|downgrade", "C②"),
    (r"earnings estimate|estimate revision", "C④"),
    (r"guidance|earnings preview|outlook", "A1-2"),
    (r"earnings|revenue|cash flow|margin|sales growth", "A1-1"),
    (r"dividend|buyback|share repurchase|share buy", "A9-3"),
    (r"stock offering|share offering|equity offering|dilution", "A9-1"),
    (r"debt|bond offering|notes offering|credit facility", "A9-2"),
    (r"executive|ceo|management change|leadership", "A11-1"),
    (r"layoff|job cut|restructuring", "A13"),
    (r"cyber|data breach|outage|recall|accident", "A14"),
    (r"lawsuit|litigation|legal|settlement|investigation|probe", "A15-2"),
    (r"drug approval|fda|clinical|trial result", "A7-1"),
    (r"product|launch|technology|new service", "A6"),
    (r"partnership|collaboration|alliance", "A4"),
    (r"contract|order win|deal win|supply agreement", "A3"),
    (r"institutional holding|13f|insider", "C⑪-1"),
    (r"export control|tariff|antitrust|regulat|subsid|sanction", "B4"),
    (r"capex|capital expenditure|data.?center|ai infrastructure|ai investment|ai spending|capacity|plant|factory|fleet expansion", "A5"),
    (r"asset sale|divestiture", "A8-3 자산 매각"),
    (r"index inclusion|index addition", "A23-1"),
]
US_ISSUE_LINES = {
    "RATES_FED": ("B2-2", "B2-3", "B2-4", "B8-1"), "INFLATION": ("B2-1",), "GROWTH_JOBS": ("B2-1", "B2-5"), "TARIFF_TRADE": ("B4", "B8-2"),
    "GEOPOLITICS": ("B7-1", "B7-2", "N4"), "OIL_ENERGY": ("B3-1",), "AI_CAPEX": ("B3-3", "B5-1", "A5"), "EARNINGS": ("A1-1", "A1-2", "C③"),
    "CORP_EVENT": ("A8-1", "A8-2", "A9-3", "A11-1", "A16-3", "A3", "A6"), "REGULATION": ("B4", "A15-2"), "FISCAL_POLITICS": ("B10", "N5"),
    "CREDIT_BANKS": ("C⑫", "N4", "A21"), "MARKET_STRUCTURE": ("B1", "N1", "N2", "N7", "A23-1", "C⑥", "C⑨"), "INVESTOR_CALLS": ("C⑪-2", "N9"),
    "FX_GLOBAL": ("B2-4", "N6"), "CRYPTO": ("B3-1",), "REAL_ESTATE": ("B11",), "OTHER": (),
}


def us_news_lines(issue, topic=""):
    """미국 뉴스 분류 한 줄(이슈 코드 · 세부 주제) → 줄 튜플. 세부 주제가 줄 하나를 가리키면 그 줄 하나, 아니면 이슈 코드의 후보 줄."""
    t = str(topic or "").lower()
    for pat, line in US_TOPIC_LINE:
        if t and re.search(pat, t):
            return (line,)
    return US_ISSUE_LINES.get(issue or "", ())


PEOPLE_LINE = {   # 인물 발언 기록의 말한 사람(speaker) → 줄. 표에 없는 사람은 줄을 붙이지 않는다
    "fed": "B8-1", "timiraos": "B8-1", "powell": "B8-1",
    "trump": "B8-2",
    "bessent": "B8-3", "greer": "B8-3", "lutnick": "B8-3",
    "cramer": "C⑪-2", "burry": "C⑪-2", "wood": "C⑪-2", "ackman": "C⑪-2", "buffett": "C⑪-2", "dalio": "C⑪-2",
    "musk": "A22", "huang": "A22", "altman": "A22",   # 경영진 발언 — 자기 회사 · 자기 업계를 말한 것
}


def people_line(speaker):
    """인물 발언 기록의 speaker 값 → 줄(없으면 None)."""
    return PEOPLE_LINE.get(str(speaker or "").lower())


# ---------------------------------------------------------------- 방향 (지도 8절 — 상식으로 붙인 라벨, 가격으로 검증한 값 아님)
# 돌려주는 값 = (방향, 어떻게). 방향 = "▲" · "▼" · None.
#   어떻게 = "이름"(종류 이름만으로) · "본값"(상식으로 둔 출발점 — 기사 · 방송에 반대 견해가 있으면 그 사건만 뒤집음)
#          · "원문:무엇"(원문의 그 내용을 읽어야 정함) · "견해"(언론 · 투자회사 평가로 정함) · "방향 모름:까닭"
#          · "판정"(종목 카드 판정 방향 — 관행 해석) · "값 변화"(시장 기록 값의 오름 · 내림 — 대상마다 반대인 줄은 대상이 정해져야 ▲ · ▼)
#          · "라벨 없음"(가격 그 자체) · "재료에서 뺌" · "재료 아님"
UP, DOWN = "▲", "▼"

# 한국 공시 이름 → 방향. 앞 규칙이 먼저. 이름이 방향을 말하지 않는 줄은 원문.
KR_DIR_RULES = [
    (("관리종목지정해제", "상장적격성실질심사사유해소"), (UP, "이름")),
    (("단일판매ㆍ공급계약해지",), (DOWN, "이름")),
    (("단일판매ㆍ공급계약체결",), (UP, "이름")),
    (("자기주식처분", "자기주식교환"), (DOWN, "이름")),
    (("자기주식취득신탁계약해지",), (DOWN, "이름")),
    (("자기주식취득", "주식소각", "무상증자"), (UP, "이름")),
    (("감자결정",), (DOWN, "이름")),
    (("주식분할결정", "주식병합결정"), (None, "방향 모름:주식 분할 · 병합")),
    (("현금ㆍ현물배당결정",), (None, "원문:배당 늘림 · 줄임(앞 배당 대비)")),
    (("기업가치제고계획",), (None, "원문:주주환원 내용")),
    (("생산재개",), (UP, "이름")),
    (("생산중단",), (DOWN, "이름")),
    (("관리종목", "상장폐지", "회생절차", "파산", "부도발생", "해산사유", "상장적격성"), (DOWN, "이름")),
    (("회계처리기준위반", "감사의견", "외부감사인", "감사인지정"), (DOWN, "이름")),
    (("자본잠식",), (DOWN, "이름")),
    (("채무보증", "금전대여", "자금대여", "채무인수", "타인에대한담보제공", "특수관계인에대한담보제공"), (None, "원문:재무가 나빠지는 일인가(지도 8절 A21 — 이름 규칙 없음)")),
    (("공개매수",), (UP, "이름")),
    (("최대주주변경", "주식등의대량보유", "특정증권등소유상황", "특정증권등거래계획", "최대주주등소유주식"), (None, "원문:사고팔기 · 경영권 분쟁")),
    (("유상증자",), (None, "원문:배정 방식(주주배정 · 일반공모 = ▼ · 제3자배정 = 대상자 tp_dir)")),
    (("전환사채권발행", "신주인수권부사채권발행", "증권발행결과"), (None, "원문:배정 방식")),
    (("자기전환사채매도",), (DOWN, "본값")),
    (("전환사채매수선택권행사자지정",), (None, "방향 모름:지정 대상자(최대주주 쪽 = 싼 값에 지분이 넘어감 · 바깥 = 나중 매물)")),
    (("전환가액의조정", "행사가액의조정"), (None, "원문:조정 사유 · 낮춤 · 높임")),
    (("주식배당결정",), (UP, "본값")),   # 무상증자와 같은 꼴(주주 모두에게 주식이 공짜로 늘어남 · 지도 8절 A9-3)
    (("중대재해발생",), (None, "원문:사망 · 부상 · 작업 중지")),
    (("지주회사의자회사편입",), (None, "원문:편입 사유(분할 · 취득의 뒤 단계)")),   # 사들인 사모 전환사채를 다시 팖 = 빚 + 나중에 몫 줄어듦(사모 사채 ▼ 와 같은 규칙)
    (("교환사채권발행", "조건부자본증권발행", "채무증권발행", "증권신고서(채무증권)", "단기차입금증가", "사채권발행"), (DOWN, "본값")),
    (("회사분할합병", "회사분할결정"), (None, "원문:물적분할(▼) · 인적분할(견해)")),
    (("회사합병", "증권신고서(합병)", "합병등종료", "주식교환ㆍ이전"), (None, "원문:하는 쪽 · 당하는 쪽")),
    (("영업정지",), (DOWN, "본값")),
    (("유형자산양도", "영업양도", "타법인주식및출자증권처분", "자산양도", "특수관계인에대한주식의처분"), (DOWN, "본값")),
    (("벌금등의부과",), (DOWN, "이름")),
    (("영업양수", "유형자산양수", "자산양수"), (UP, "본값")),
    (("타법인주식및출자증권취득", "타법인주식및출자증권양수", "특수관계인에대한출자", "특수관계인으로부터주식의취득"), (None, "방향 모름:투자 · 출자 자체")),
    (("대표이사변경", "대표이사(대표집행임원)변경"), (None, "견해")),
    (("독립이사", "주식매수선택권", "임원의변동"), (None, "재료에서 뺌")),
    (("소송등의판결",), (None, "원문:이겼나 졌나")),
    (("소송등의제기",), (None, "원문:거는 쪽 · 당하는 쪽(당하는 쪽 = ▼)")),
    (("풍문또는보도", "조회공시요구"), (None, "원문:무슨 풍문 · 맞다 아니다")),
    (("신규시설투자", "유형자산취득"), (None, "견해")),
    (("투자판단관련주요경영사항",), (None, "원문:무슨 판단 사항(임상 · 허가 · 수주 · 투자 등)")),
    (("횡령ㆍ배임",), (DOWN, "이름")),
    (("불성실공시법인",), (DOWN, "이름")),
    (("장래사업ㆍ경영계획",), (None, "원문:앞 목표 대비")),
    (("영업(잠정)실적", "매출액또는손익구조", "결산실적공시예고", "분기보고서", "반기보고서", "사업보고서"), (None, "원문:예상 · 앞 해 대비")),
    (("특허권취득",), (None, "원문:지도 8절 A6 에 특허 규칙 없음")),
]


# ── 제3자 배정 증자 대상자 → 방향(지도 8절 A9-1, 사용자 12-14)
TP_SEC = "제3자배정 대상자별 선정경위"
TP_SHARES = re.compile(r"\s\d{1,3}(?:,\d{3})+(?=\s|$)")   # 배정 주식 수 = 대상자 한 줄의 끝


def tp_groups(t, names):
    """제3자 배정 증자 원문의 `대상자별 선정경위` 표 → 대상자마다 갈래 집합.
    갈래 = control(증자로 최대주주가 바뀜) · related(최대주주 · 특수관계인 · 계열회사 · 임원) · fund(투자조합 · 펀드 · 사모 · 신탁)
           · listed(관계 없는 상장사 — `(주)` · `주식회사` 가 붙은 이름이 DART 상장사 이름과 같음) · corp(관계 없는 비상장 회사)
           · person(관계 없는 개인 — 이름 꼴) · other(공공기관 등 못 가름). 표를 못 읽으면 빈 집합.
    원문 어디에든 대금 상계 · 출자전환이 적혀 있으면 offset 을 더한다(빚을 주식으로 바꾼 증자).
    t = 원문 한 줄 텍스트 · names = 상장사 이름 집합(DART corpCode 에서 종목 코드 있는 회사)."""
    i = t.find(TP_SEC)
    if i < 0:
        return set()
    seg = t[i:].split("【", 1)[0]   # 표 = 제목 다음 `【` 앞까지
    body = seg.split("비 고", 1)[1] if "비 고" in seg else ""
    parts = TP_SHARES.split(body)[:-1]   # 마지막 조각 = 마지막 줄의 비고
    out = {"offset"} if re.search(r"상계|출자\s?전환", t) else set()
    for c in parts:
        c = re.sub(r"^.*(?:보호예수|의무보유)\S*\)?\s*", "", c.strip())   # 앞 줄의 비고를 떼어 냄
        c = re.sub(r"^(?:-\s*)+", "", c)
        head = c[:40]   # 대상자 이름이 놓이는 자리
        firms = re.findall(r"(?:\(주\)|㈜|주식회사\s?)([^\s(]+)|([^\s(]+?)\s?(?:\(주\)|㈜|주식회사)", head)
        firms = [x or y for x, y in firms]
        if re.search(r"최대주주\s*변경", c):
            out.add("control")
        elif re.search(r"최대주주|특수관계|계열회사|임원|대표이사|사내이사|자회사|모회사", c):
            out.add("related")
        elif re.search(r"조합|펀드|사모|유한회사|신탁|PEF|파트너스|인베스트|캐피탈|자산운용", head):
            out.add("fund")
        elif firms:
            out.add("listed" if any(f in names for f in firms) else "corp")
        elif re.match(r"(?:[가-힣]{2,4}|[A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+){1,3})(?:\s|$)", c):
            out.add("person")
        else:
            out.add("other")   # 공공기관 · 금융기관 등 이름 꼴로 못 가른 대상자
    return out


def tp_dir(groups):
    """제3자 배정 대상자 갈래 → 방향(사용자 12-14): 관계 없는 상장사만 = 상승팩트 · 투자조합 · 펀드 · 개인만 = 하락팩트.
    최대주주 · 특수관계인 · 최대주주가 바뀌는 증자 · 비상장 회사 · 못 가른 대상자 · 갈래가 섞임 · 표를 못 읽음
    · 대금 상계 · 출자전환(offset) = 라벨 없음."""
    if "offset" in groups:
        return None
    if groups and groups == {"listed"}:
        return "positive"
    if groups and groups <= {"fund", "person"}:
        return "negative"
    return None


def _clean(text):
    """DART document.xml 텍스트 → 서식 앞 스타일을 벗긴 한 줄."""
    t = re.sub(r"\s+", " ", str(text or ""))
    return t.split("text-align:left; } ", 1)[-1].strip()


def kr_dividend_facts(text):
    """현금ㆍ현물배당결정 서식 칸 — 배당구분 · 1주당 배당금(보통주) · 배당금총액 · 배당기준일 · 자회사명(자회사 공시).
    서식에 앞 배당이 없어 늘림 · 줄임은 dart_docs.dividend_vs_prev 가 같은 회사의 앞 배당 결정과 견준다."""
    t = _clean(text)
    kind = re.search(r"배당구분 (결산배당|중간배당|분기배당|특별배당|\S+)", t)
    dps = re.search(r"1주당 배당금\(원\) 보통주식 ([\d,.]+|-)", t)
    tot = re.search(r"배당금총액\(원\) ([\d,]+)", t)
    day = re.search(r"배당기준일 (\d{4}-\d{2}-\d{2})", t)
    sub = re.search(r"자회사명 ?: ?([^\s※]+(?: ?\(주\))?)", t)
    return {"div_kind": kind.group(1) if kind else None,
            "dps": _num(dps.group(1)) if dps and dps.group(1) != "-" else (0.0 if dps else None),
            "total": _num(tot.group(1)) if tot else None, "base_day": day.group(1) if day else None,
            "sub": sub.group(1) if sub else None}


def dividend_dir(now, prev):
    """배당 하나를 같은 갈래의 앞 배당과 견준다 → (방향, 어떻게). 주주에게는 1주당 금액이 몫이라 1주당을 먼저 본다.
    1주당이 같으면 총액이 달라도(소각 · 증자로 주식 수만 바뀜) 같음. 1주당과 총액이 반대쪽이면 분할 · 병합 · 증자로 주식 수가 크게 바뀐 것 = `갈림`.
    자회사 배당(지주가 받는 돈)은 총액만."""
    who = "자회사 배당(지주가 받는 금액) " if now.get("sub") else ""
    if now.get("dps") == 0 or now.get("total") == 0:
        return DOWN, f"원문:{who}배당 없음"
    if not prev:
        return UP, f"원문:{who}배당 시작 · 다시 시작(앞 배당 결정 없음)"
    sign = lambda a, b: None if a is None or b is None else (a > b) - (a < b)   # noqa: E731
    d_total = sign(now.get("total"), prev.get("total"))
    d_dps = d_total if now.get("sub") else sign(now.get("dps"), prev.get("dps"))
    if d_dps is None:
        d_dps = d_total
    if d_dps is None:
        return None, "원문:앞 배당 금액을 못 읽음"
    if d_dps == 0:
        return None, f"원문:{who}앞 배당과 같음(새 재료 아님)"
    if d_total is not None and d_total == -d_dps:
        return None, f"갈림:{who}1주당 · 총액이 다른 쪽(주식 수가 크게 바뀜)"
    return (UP, f"원문:{who}배당 늘림") if d_dps > 0 else (DOWN, f"원문:{who}배당 줄임")


def _num(s):
    try:
        return float(str(s).replace(",", ""))
    except (TypeError, ValueError):
        return None


def kr_doc_dir(title, text):
    """원문 방향 — 자회사 · 종속회사 공시는 원문이 정한 방향을 중립으로 두고 까닭에 남김(뉴스 Timeline 규칙과 같게, 12-20 사용자)."""
    d, how, facts = _kr_doc_dir(title, text)
    if d and kr_is_subsidiary(title):
        return None, f"자회사 일:중립(원문이면 {d} — {how})", facts
    return d, how, facts


def _kr_doc_dir(title, text):
    """원문이 필요한 한국 공시 → (방향, 어떻게, 사실 칸). 서식 칸만 규칙으로 읽는다(AI 0). 못 읽으면 원문 표시를 그대로.
    읽는 것: 증자 방식 · 공급계약 정정 금액 · 합병 존속 · 소멸 · 분할 방법 · 소송 원고 · 피고 · 잠정실적 전년 대비(사실만)
    · 지분 변동(사고팔기 · 담보) · 타법인 주식 취득 · 채무보증 · 자금대여(상대가 그룹 안인가 바깥인가)."""
    t = _clean(text)
    m = re.search(r"회 ?사 ?명 ?: ?((?:주식회사|\(주\)|㈜)?\s?\S+)", t[:600])   # 주요사항보고서 머리 — `회 사 명 : 성호전자(주)`
    name = m.group(1) if m else (t.split("/", 1)[0].strip() if "/" in t[:80] else "")
    if not name:   # 정정 신고 서식 — `주요사항보고서(…) 6.2 (주)회사 정 정 신 고`
        m = re.match(r"\S+\([^)]*\) [\d.]+ (.+?) 정 ?정 ?신 ?고", t)
        name = m.group(1).strip() if m else ""
    base = kr_title_dir(title)
    tt = str(title or "").replace(" ", "")
    facts = {}
    if "유상증자" in tt or "사채권발행" in tt or "청약결과" in tt or "사채등의발행결과" in tt:
        m = re.search(r"(?:증자방식|발행방법|배정방법|사채발행방법|모집방법)\s*:?\s*(\S+)", t)
        if m:
            facts["way"] = m.group(1)
        if "발행결과" in tt:   # 결정 공시를 따름(규칙 7) — 12-15 사용자
            return None, "결과:결정 공시를 따름(새 재료 아님)", facts
        if "정정" in tt:   # 정정사항에 금액 · 가격 · 방식이 없으면 문구 · 절차 보완 = 새 재료 아님(정정 규칙)
            i = t.find("정정사항")
            sec = t[i:i + 3000].split("주요사항보고서 /", 1)[0] if i >= 0 else ""
            if sec and not re.search(r"권면|발행가액|전환가액|행사가액|신주의 종류와 수|증자방식|사채발행방법|자금조달의 목적", sec):
                return None, "정정:문구 · 절차 보완(새 재료 아님)", facts
        if m:
            if "제3자" in m.group(1):   # 주식 수 늘어 기존 주주 몫 줄어듦 ▼ · 전략적 투자자 배정이면 ▲ — 12-15 사용자
                if "전략적" in t:
                    return UP, "원문:제3자배정 · 전략적 투자자", facts
                return DOWN, "원문:제3자배정(몫 줄어듦)", facts
            if "사모" in m.group(1):    # 사모 전환 · 신주인수권부 사채 = 빚 + 나중에 몫 줄어듦 ▼ — 12-15 사용자
                return DOWN, "원문:사모 사채(빚 · 몫 줄어듦)", facts
            if "주주배정" in m.group(1) or "일반공모" in m.group(1) or "공모" in m.group(1):
                return DOWN, "원문", facts
    if "정정" in tt and "단일판매" in tt:
        # 정정사항 칸 — 끝 = 기타 · 관련 공시 · 바뀐 뒤 본문(`단일판매ㆍ공급계약체결 1.`)
        m = re.search(r"정정사항 정정항목 정정전 정정후 (.*?)(?: 9\. 기타| ※ ?관련 공시| 계약 내용 변경|(?: -)? ?단일판매ㆍ공급계약 ?체결 1\.|$)", t)
        body = m.group(1) if m else ""
        # `계약금액(원) 매출액대비(%) 정정전 금액 비율 정정후 금액 비율` 꼴도 · 금액은 네 자리 이상
        a = re.search(r"계약금액(?:\(원\))?\s*(?:-\s*)?(?:매출액\s*대비\s*\(%\)\s*)?([\d,]{4,})\s+(?:[\d.]+\s+)?([\d,]{4,})", body)
        p = c = None
        if a:
            p, c = _num(a.group(1)), _num(a.group(2))
        else:   # 칸 꼴이 다른 정정(12-19 — 금액 사이 `-` · 확정 금액 · 총액 두 줄 · 가로 / 세로 놓임): 5번 앞까지 원 단위 금액을 차례로
            seg = re.split(r"\s(?:[3-9]|1\d)\.\s?[가-힣]", body, 1)[0]
            nums = [_num(x) for x in re.findall(r"(?<![\d,])\d{1,3}(?:,\d{3}){2,}(?![\d,])", seg)]
            if len(nums) >= 2 and nums[0] != nums[1]:
                p, c = nums[0], nums[1]                      # 정정 전 · 정정 후가 나란히
            elif len(nums) >= 4 and len(nums) % 2 == 0:
                p, c = nums[0], nums[len(nums) // 2]         # 정정 전 묶음(확정 = 총액) 뒤에 정정 후 묶음
        if p is not None:
            facts.update(amount_before=p, amount_after=c)
            if p and c and c != p:
                return (UP if c > p else DOWN), "원문", facts
            if p and c and c == p:
                return None, "정정:금액 그대로(새 재료 아님)", facts
        if m and "계약금액" not in body:
            return None, "정정:금액 그대로(새 재료 아님)", facts
    if "주식교환" in tt:   # 합병과 같은 줄(지도 A8-1 · A8-2) — 완전모회사 = 하는 쪽 · 완전자회사 = 당하는 쪽 합의
        if re.search(r"\[(?:기재정정|첨부추가|첨부정정)\]", str(title or "")):
            return None, "정정:주식교환 일정 · 서류 보완(새 재료 아님)", facts
        bare = lambda x: re.sub(r"\(주\)|㈜|주식회사|\s", "", x)
        key = bare(name)
        par = re.search(r"완전모회사가 되는 회사\s*\(([^)]+)\)", t)
        sub = re.search(r"완전자회사가 되는 회사\s*\(([^)]+)\)", t)
        if par and sub:
            facts.update(survivor=par.group(1), merged=sub.group(1))
            if key and key in bare(par.group(1)):
                return UP, "본값:하는 쪽(완전모회사 — A8-2)", facts
            if key and key in bare(sub.group(1)):
                return UP, "원문:당하는 쪽 합의(완전자회사 — A8-1)", facts
    if "합병" in tt and "분할" not in tt:
        key = re.sub(r"\(주\)|㈜|주식회사|\s", "", name)
        bare = lambda x: re.sub(r"\(주\)|㈜|주식회사|\s", "", x)
        pairs = list(zip(re.finditer(r"존속회사\s*:\s*((?:주식회사\s+)?[^-\s]+)", t),
                         re.finditer(r"소멸회사\s*:\s*((?:주식회사\s+)?[^-\s]+)", t)))
        # 이 회사가 존속 · 소멸 어느 한쪽인 첫 쌍(증권신고서의 지난 합병 연혁 줄 거름) · 이름을 모르면 첫 쌍
        s, d = next(((a, b) for a, b in pairs if key and key in (bare(a.group(1)), bare(b.group(1)))),
                    pairs[0] if pairs and not key else (None, None))
        if s and d:
            facts.update(survivor=s.group(1), merged=d.group(1))
        if re.search(r"\[(?:기재정정|첨부추가|첨부정정)\]", str(title or "")):
            # 이미 낸 합병 결정의 서류 보완 — 일정 · 평가 · 첨부만 바뀜(합병 상대 · 비율이 바뀐 정정은 아직 못 봄)
            return None, "정정:합병 일정 · 서류 보완(새 재료 아님)", facts
        if s and d and name:
            if key and key in bare(s.group(1)):
                return UP, "본값:하는 쪽(A8-2)", facts
            if key and key in bare(d.group(1)):
                return UP, "원문:당하는 쪽 합의(A8-1)", facts
    if "분할" in tt:
        m = re.search(r"분할방법\s*:?\s*(.{0,120})", t)
        if m:
            facts["split"] = m.group(1)[:80]
            if "물적분할" in m.group(1):
                return DOWN, "원문:물적분할", facts
            if "인적분할" in m.group(1):
                return None, "견해:인적분할", facts
    if "소송등의제기" in tt:
        if "정정" in tt and re.search(r"정정사유 [^.]{0,20}사건번호", t):
            return None, "정정:사건 번호만(새 재료 아님)", facts
        m = re.search(r"피고(?:ㆍ피신청인)?\s*:?\s*(.{0,80})", t)
        if m and name:
            facts["defendant"] = m.group(1)[:60]
            key = re.sub(r"\(주\)|㈜|주식회사|\s", "", name)
            if key and key in re.sub(r"\(주\)|㈜|주식회사|\s", "", m.group(1)):
                return DOWN, "원문:당하는 쪽", facts
            return None, "방향 모름:거는 쪽", facts
    # ── 12-15 상식 기준(사용자: 상식으로 정하고, 안 서면 대기) — 지분 변동 · 타법인 취득 · 채무보증 · 자금대여
    fix_sec = t[t.find("정정사항"):t.find("정정사항") + 1500] if "정정" in tt and "정정사항" in t else ""
    cut = re.search(r"\s-?\s?[가-힣ㆍ ]{4,40}\s1\.\s", fix_sec[30:])   # 정정사항 뒤에 다시 적힌 원래 서식(`- 타인에 대한 채무보증 결정 1. 채무자`) 앞까지
    fix_sec = fix_sec[:30 + cut.start()] if cut else fix_sec
    rel_m = re.search(r"회사와(?:의)? ?관계\s*:?\s*([^\s\d-][^\s]*)", t)
    rel = rel_m.group(1) if rel_m else ""
    inside = bool(re.search(r"계열|종속|자회사", rel))
    if "주식담보제공" in tt:
        if "정정" in tt:
            return None, "정정:담보 연장 · 상환(새 재료 아님)", facts
        return DOWN, "원문:최대주주 주식 담보(반대매매로 최대주주가 바뀔 수 있음)", facts
    if "특정증권등거래계획" in tt:   # 임원 · 주요주주가 30일 뒤 사고팔 계획(사전 공시) — 사슬의 시작, 실행은 소유상황 보고서
        who = re.search(r"성명\(명칭\) 한 ?글 (.+?) 한자", t)
        own = re.search(r"주수\(주\) 비율\(%\) ([\d,]+) [-\d,. ]*?([\d.]+) A B", t)
        total = re.search(r"발행주식 ?총수 ([\d,]+)", t)
        goal = re.search(r"거래목적 거래목적 (.+?) \(2\)", t)
        rows = re.findall(r"(\d{4})년 (\d{2})월 (\d{2})일 (\d{4})년 (\d{2})월 (\d{2})일 (\d+) (\S+) (\S+) ([\d,]+) ([\d,]+) ([\d,]+)", t)
        facts.update(reporter=who.group(1).strip() if who else None, major=bool(re.search(r"주요주주 ?10%이상주주", t)),
                     own_pct=_num(own.group(2)) if own else None, goal=goal.group(1)[:80] if goal else None)
        if rows:
            r = rows[-1]   # 정정 공시는 바뀐 뒤 표가 마지막
            n = _num(r[9])
            facts.update(start=f"{r[0]}-{r[1]}-{r[2]}", end=f"{r[3]}-{r[4]}-{r[5]}", method=r[7], kind=r[8], shares=n, amount=_num(r[11]),
                         plan_pct=round(n / _num(total.group(1)) * 100, 2) if n and total and _num(total.group(1)) else None)
        if "정정" in tt:
            return None, "정정:계획 수량 · 금액 확정(새 재료 아님 · 법적 효력은 처음 공시)", facts
        m, k = facts.get("method") or "", facts.get("kind") or ""
        if "교환사채" in k or "교환사채" in (facts.get("goal") or ""):
            return DOWN, "원문:대주주 주식으로 교환사채(교환 청구 때 매물)", facts
        if re.search(r"매도|처분", m):
            return DOWN, "원문:임원 · 대주주 팔 계획(매물)", facts
        if re.search(r"매수|취득", m):
            return UP, "원문:임원 · 대주주 살 계획", facts
        return None, "원문:거래 방법을 못 가림", facts
    if re.search(r"특정증권등소유상황|최대주주등소유주식변동|대량보유상황", tt):
        buy, sell = len(re.findall(r"매수\s*\(\+\)", t)), len(re.findall(r"매도\s*\(-\)", t))
        who = re.search(r"성명\(명칭\) 한 ?글 (.+?) 한자", t)   # 보고자 — 거래 계획(K17)과 실행 보고를 잇는 열쇠
        facts.update(buys=buy, sells=sell, reporter=who.group(1).strip() if who else None)
        if buy and not sell:
            return UP, "원문:임원 · 대주주가 샀음", facts
        if sell and not buy:
            return DOWN, "원문:임원 · 대주주가 팔았음", facts
        if buy and sell:
            return None, "대기:사고판 것이 섞임", facts
        return None, "지분 변동:사고판 것 아님(증자 · 옵션 · 증여 등)", facts
    if re.search(r"타법인주식및출자증권(?:취득|양수)|특수관계인에대한출자|특수관계인으로부터주식의취득", tt):
        goal = re.search(r"(?:취득|출자|양수)목적\s*:?\s*(.{0,80})", t)
        pct = re.search(r"자기자본대비\s*\(%\)\s*(?:\(A/C\)\s*)?([\d.]+)", t)   # 양수 서식 = `자기자본대비(%)(A/C) 18.80`
        facts.update(relation=rel or None, goal=goal.group(1)[:60] if goal else None, equity_pct=_num(pct.group(1)) if pct else None)
        if "정정" in tt:   # 이미 낸 취득 결정의 완료 · 확정 내역 · 일정 — 결정 공시가 재료
            return None, "정정:취득 완료 · 확정 내역(새 재료 아님)", facts
        if inside or "특수관계인" in tt:
            return None, "그룹 안 돈 이동(계열 · 자회사 출자)", facts
        g = goal.group(1) if goal else ""
        if "단순투자" in g.replace(" ", ""):
            return None, "단순 투자", facts
        if "사업재편" in g.replace(" ", ""):
            # 처음엔 대기 → 12-10 기사(석화 구조조정 탄력 · 여수 3사 통합) · 12-09~10 증권사 산업 리포트(설비 감축 → 적자 축소, 상승 쪽)와 같은 방향
            return UP, "원문:업계 사업 재편 참여(설비 감축 → 적자 축소)", facts
        return UP, "원문:바깥 회사 지분 · 사업 투자(양수 본값)", facts
    if re.search(r"채무보증|자금대여|타인에대한담보제공|특수관계인에대한담보제공", tt):
        facts["relation"] = rel or None
        if fix_sec and not re.search(r"채무보증금액|거래금액|대여금|담보설정금액|채무\(차입\)금액", fix_sec):
            return None, "정정:기간 · 문구만(새 재료 아님)", facts
        if re.search(r"차환|리파이낸싱|만기 ?도래에 따라|기 ?대여된", t):
            return None, "이어 가는 보증 · 대여(차환 · 만기 연장 — 새 재료 아님)", facts
        if "사업재편" in t.replace(" ", ""):   # 재편 묶음에 딸린 보증 — 재료는 재편 결정 쪽
            return None, "업계 사업 재편 묶음의 일부(재료는 재편 결정)", facts
        if inside and not re.search(r"계열", rel):
            return None, "자회사 빚 보증 · 대여(연결 안)", facts
        return DOWN, "원문:남의 빚을 떠안음(계열 · 바깥)", facts
    # ── 12-15 상식 기준 둘째 묶음(정답지 두 벌과 맞춰 봄 — 비공개 disclosure-gold/rest)
    if "조회공시요구" in tt:
        return None, "일정 안내:거래소 물음(재료는 답변 공시)", facts
    if "기업가치제고계획예고" in tt:
        return None, "일정 안내:계획 발표 예고(재료는 계획 공시)", facts
    if "대표이사변경" in tt:
        return None, "대표 변경(방향 없음)", facts
    if "신규시설투자" in tt:
        return None, "시설 투자(투자판단 표 라 — 없음)", facts
    if "현금ㆍ현물배당결정" in tt:   # 앞 배당과 견주기는 dart_docs(같은 회사의 앞 결정 원문)
        facts.update(kr_dividend_facts(text))
        if "정정" in tt:
            return None, "정정:배당 내역 고침", facts
        return None, "원문:앞 배당과 견줌", facts
    if "주식배당결정" in tt:   # 1주당 배당 주식 수가 클수록 무상증자에 가까움 — 사슬 K18(결정 → 배당기준일 → 정기 주총 확정)
        per = re.search(r"1주당 ?배당주식수 ?\(주\) ?보통주식 ([\d.]+)", t)
        tot = re.search(r"배당주식총수 ?\(주\) ?보통주식 ([\d,]+)", t)
        day = re.search(r"배당기준일 (\d{4}-\d{2}-\d{2})", t)
        facts.update(per_share=_num(per.group(1)) if per else None, shares=_num(tot.group(1)) if tot else None, base_day=day.group(1) if day else None)
        if "정정" in tt:
            return None, "정정:주식배당 내역 고침", facts
        return UP, "원문:주식배당(무상증자와 같은 꼴)", facts
    if "전환사채매수선택권행사자지정" in tt or "자기전환사채매도" in tt:
        # 행사자 지정 = 회사의 콜옵션을 남에게 넘김(최대주주 쪽 = 싼 값에 지분 · 바깥 = 전환 뒤 매물) · 자기 전환사채 매도 = 사들인 사채를 다시 팖
        ser = re.search(r"사채의 종류 ?회차 ?(\d+)", t)
        face = (re.search(r"지정\(양도\) ?전환사채의 권면\(전자등록\) ?금액\(원\) ?(?:\(A\) ?)?([\d,]+)", t)
                or re.search(r"매도 대상 사채의 권면\(전자등록\)금액\(원\) ([\d,]+)", t))
        price = re.search(r"전환가액\(원/주\) ([\d,]+)", t)
        sh = re.search(r"주식수 ([\d,]+) 주식총수 ?대비 ?비율\(%\) ([\d.]+)", t)
        fee = re.search(r"행사자 지정대가 ?\(양도금액\) ?금액\(원\) ([\d,]+)", t) or re.search(r"매도금액 금액\(원\) ([\d,]+)", t)
        goal = re.search(r"매도 목적 (.+?) \d+\. ", t)
        tb = re.search(r"(?:지정대가\(양도금액\)|매수한사채의 권면금액\(원\)) 비고 (.{0,600})", t)   # 대상자 · 매수자 표(머리줄 뒤)
        body = tb.group(1) if tb else ""
        facts.update(series=ser.group(1) if ser else None, face=_num(face.group(1)) if face else None, price=_num(price.group(1)) if price else None,
                     shares=_num(sh.group(1)) if sh else None, share_pct=_num(sh.group(2)) if sh else None, fee=_num(fee.group(1)) if fee else None,
                     goal=goal.group(1)[:60] if goal else None, party=body[:120] or None,
                     insider=bool(re.search(r"최대주주|특수관계|계열|대표이사|임원|자회사", body)) if body else None)
        if "정정" in tt:
            return None, "정정:지정 · 매도 내역 고침" + (" — 지정 해제" if "해제" in t[:1500] else ""), facts
        if "자기전환사채매도" in tt:
            return DOWN, "원문:사들인 전환사채를 다시 팖(빚 · 나중 주식)", facts
        if facts["insider"]:
            return None, "원문:최대주주 · 특수관계인 쪽 지정(싼 값에 지분이 넘어감)", facts
        return None, "원문:바깥 지정(전환 뒤 매물)", facts
    if "유형자산취득" in tt:   # 자산 대비 · 본업 밖 · 빚으로 사는가가 크기를 가름 — 정정은 바뀐 뒤 서식이 마지막
        def last(pat):
            xs = re.findall(pat, t)
            return xs[-1] if xs else None
        kind = last(r"취득물건 ?구분 ([^-]{1,20}?) - 취득물건명")
        amt = last(r"취득(?:가액|금액)\(원\) ([\d,]+) 자산총액")
        pct = last(r"자산총액대비\(%\) ([\d.]+)")
        party = last(r"\d\. 거래상대 (.+?) \d\. 취득목적")
        goal = last(r"취득목적 (.+?) \d\. 취득예정일자")
        due = last(r"취득예정일자 (\d{4}-\d{2}-\d{2})")
        facts.update(kind=kind, amount=_num(amt) if amt else None, asset_pct=_num(pct) if pct else None,
                     party=(party or "").strip(" -") or None, goal=goal[:60] if goal else None, due=due)
        if "정정" in tt:
            return None, "정정:취득 내역 고침", facts
        return None, "견해", facts
    if "중대재해발생" in tt:   # 커지는 조건 = 사망자 · 작업 중지 · 건설사(영업정지로 이어질 수 있음) — 사실 칸만 남김
        dead = re.search(r"사망자 ?수 (\d+)", t)
        hurt = re.search(r"부상자 ?수 (\d+)", t)
        day = re.search(r"중대재해 ?발생일자 (\d{4}-\d{2}-\d{2})", t)
        rep = re.search(r"고용노동부 ?보고일자 (\d{4}-\d{2}-\d{2})", t)
        facts.update(dead=_num(dead.group(1)) if dead else None, hurt=_num(hurt.group(1)) if hurt else None,
                     happened=day.group(1) if day else None, reported=rep.group(1) if rep else None)
        return DOWN, "원문:중대재해(사고)", facts
    if "지주회사의자회사편입" in tt:   # 분할 · 지분 취득이 끝난 뒤 따라오는 공시 — 재료는 앞 결정
        why = re.search(r"편입사유 (.+?) \d\. ?편입일자", t)
        pct = re.search(r"편입 후 소유주식\(주\) [\d,]+ 소유비율\(%\) ([\d.]+)", t)
        facts.update(reason=why.group(1)[:60] if why else None, own_pct=_num(pct.group(1)) if pct else None)
        return None, "그룹 안 편입 · 탈퇴", facts
    if re.search(r"증권발행실적보고서|신탁계약해지결과보고서", tt):
        return None, "결과:앞 결정을 따름(새 재료 아님)", facts
    if "전환가액의조정" in tt or "행사가액의조정" in tt:
        m = re.search(r"조정후 (?:전환|행사)가액 \(원\) (?:\S+ ){1,3}?([\d,]+) ([\d,]+)", t)
        why = re.search(r"조정사유\s*(.{0,60})", t)
        if m:
            facts.update(price_before=_num(m.group(1)), price_after=_num(m.group(2)))
        reason = why.group(1) if why else ""
        facts["reason"] = reason[:50] or None
        if re.search(r"시가 ?하락|시가 ?상승|시가 ?변동|리픽싱", reason) and m:
            p, c = _num(m.group(1)), _num(m.group(2))
            if p and c and c < p:
                return DOWN, "원문:주가가 내려 전환가 낮춤(나올 주식 늘어남)", facts
            if p and c and c > p:
                return UP, "원문:주가가 올라 전환가 높임(나올 주식 줄어듦)", facts
        return None, "전환가 조정:증자 · 배당 등 기계적 조정(새 재료 아님)", facts
    if "주권매매거래정지" in tt:
        m = re.search(r"(?:정지|변경)사유\s*(.{0,40}?)\s*\d\.\s*정지기간", t) or re.search(r"\(([^)]+)\)", str(title or ""))
        reason = m.group(1) if m else ""
        facts["reason"] = reason[:40] or None
        bad = re.search(r"상장적격성|실질심사|불성실|감사의견|관리종목|횡령|배임|부도|회생|파산|상장폐지|투자주의환기", reason.replace(" ", ""))
        if "정정" in tt:   # 정지 공시의 날짜 · 문구 정정
            return None, "정정:정지 공시 고침(새 재료 아님)", facts
        if "해제" in tt:
            return (UP, "원문:나쁜 사유 정지가 풀림", facts) if bad else (None, "절차 정지 풀림(새 재료 아님)", facts)
        if bad:
            return DOWN, "원문:상장 유지 위험 사유로 정지", facts
        return None, "절차 정지(큰 공시 확인 · 증자 · 병합 등 — 재료는 그 공시)", facts
    if "결산실적공시예고" in tt:
        return None, "일정 안내:실적 발표 예고(재료는 발표 때)", facts
    if re.search(r"분기보고서|반기보고서|사업보고서", tt):
        return None, "예상 대비:우리 실적 추정 기록(C④)과 견줌 — 잠정실적을 먼저 낸 회사는 그 공시가 재료", facts
    if "잠정" in tt and "실적" in tt:
        m = re.search(r"영업이익 당해실적 ([-\d,.]+) ([-\d,.]+) ([-\d.]+|-) (\S+) ([-\d,.]+) ([-\d.]+|-) (\S+)", t)
        if m:
            facts.update(op=_num(m.group(1)), op_yoy_pct=_num(m.group(6)), op_turn=m.group(7) if m.group(7) != "-" else None)
        return None, "예상 대비:우리 실적 추정 기록(C④)과 견줌", facts
    return base[0], base[1], facts


def earnings_dir(day, beat, title="", within=5, prelim_day=None):
    """실적 공시(날) → 예상 대비 방향(지도 8절 A1-1). beat = 상세 캐시 `beat`({dates: [{day, est, act}]} — 야후 실적 이력, 서울 날짜).
    prelim_day = 같은 분기에 앞서 낸 잠정실적 공시 날(공시 기록에서 — 있으면 분기 · 반기 · 사업보고서는 새 재료 아님).
    공시 날부터 within 일 안의 첫 발표일과 잇는다. 실제 > 예상 = ▲ · 실제 < 예상 = ▼ · 같음 = 방향 없음. 문턱 없음(헌법 제3조)."""
    import datetime as _dt
    try:
        d0 = _dt.date.fromisoformat(str(day)[:10])
    except ValueError:
        return None, "예상 대비:날짜 없음", {}
    dates = sorted((beat or {}).get("dates") or [], key=lambda x: x.get("day") or "")
    t = str(title or "")
    if prelim_day and re.search(r"분기보고서|반기보고서|사업보고서", t):   # 같은 분기에 잠정실적을 먼저 냄 — 야후는 보고서 날을 발표일로 적는 종목이 많다
        return None, f"새 재료 아님:앞 잠정실적({prelim_day})의 보고서", {"prelim_day": prelim_day}
    earlier = [r for r in dates if r.get("day") and 0 < (d0 - _dt.date.fromisoformat(r["day"])).days <= 45]
    if earlier and (re.search(r"분기보고서|반기보고서|사업보고서", t) or ("정정" in t[:12] and "잠정" in t)):
        return None, f"새 재료 아님:앞 발표({earlier[-1]['day']})의 보고서 · 정정", {"beat_day": earlier[-1]["day"]}
    if dates and (d0 - _dt.date.fromisoformat(dates[-1]["day"])).days > 120:
        return None, "예상 대비:야후 실적 이력이 멈춤", {"beat_last": dates[-1]["day"]}
    for r in dates:
        try:
            d = _dt.date.fromisoformat(r["day"])
        except (KeyError, ValueError):
            continue
        if 0 <= (d - d0).days <= within or 0 <= (d0 - d).days <= 1:
            est, act = r.get("est"), r.get("act")
            facts = {"beat_day": r["day"], "eps_est": est, "eps_act": act}
            if est is None or act is None:
                return None, "예상 대비:예상 · 실제 값 없음", facts
            return (UP if act > est else DOWN if act < est else None), "예상 대비", facts
    return None, "예상 대비:이을 발표일 없음", {}


def kr_title_dir(title):
    """한국 공시 이름 → (방향, 어떻게). 줄을 못 정한 이름은 원문 · 재료 아님은 재료 아님."""
    lines = kr_title_lines(title)
    if lines == NOT_MATERIAL:
        return None, "재료 아님"
    t = re.sub(r"^(\[[^\]]*\])+", "", str(title or "")).replace(" ", "")
    if "정정" in str(title or "")[:12] and "단일판매" in t:
        return None, "원문:정정 금액이 늘었나 줄었나"
    for words, got in KR_DIR_RULES:
        if any(w in t for w in words):
            if got[0] and kr_is_subsidiary(title):   # 자회사가 한 일 — 모회사 주주에게 바로 재료라 할 수 없어 중립(뉴스 Timeline 규칙과 같게, 12-20 사용자)
                return None, f"자회사 일:중립(이름이면 {got[0]})"
            return got
    return None, "원문:이름으로 줄을 못 정함" if not lines else "원문:이름 규칙 없음"


# 미국 8-K 항목 → (방향, 어떻게). 한 공시에 항목이 여럿이면 항목마다.
US_8K_DIR = {
    "1.01": (None, "원문:무슨 계약(수주 · 인수 · 차입 · 출자)"), "1.02": (DOWN, "이름"), "1.03": (DOWN, "이름"), "1.05": (DOWN, "이름"),
    "2.01": (None, "원문:하는 쪽 · 당하는 쪽 · 매각"), "2.02": (None, "예상 대비:우리 실적 기록(야후 실적 이력)과 견줌"), "2.03": (DOWN, "본값"),
    "2.04": (DOWN, "이름"), "2.05": (None, "원문:감원(방향 모름) · 사업 철수(본값 ▼)"), "2.06": (DOWN, "이름"),
    "3.01": (DOWN, "이름"), "3.02": (None, "원문:배정 방식"), "3.03": (None, "원문:주주 권리 무엇이 바뀌나"),
    "4.01": (DOWN, "이름"), "4.02": (DOWN, "이름"), "5.01": (None, "원문:지배권 변경 내용"),
    "5.02": (None, "원문:대표 물러남(▼) · 새 대표(견해) · 그 밖 인사(재료에서 뺌)"), "5.03": (None, "재료에서 뺌"),
    "7.01": (None, "원문:이름으로 줄을 못 정함"), "8.01": (None, "원문:이름으로 줄을 못 정함"),
}
FORM4_DIR = {"positive": (UP, "이름"), "negative": (DOWN, "이름"), "neutral": (None, "방향 모름:계획 매도 · 매매 없음")}


def us_filing_dirs(form, title, direction=None):
    """미국 공시 한 줄 → [(항목, 방향, 어떻게)]. Form 4 는 우리가 붙인 방향(매수 ▲ · 계획 아닌 매도 ▼)."""
    if str(form) == "4":
        return [("4", *FORM4_DIR.get(direction or "neutral", FORM4_DIR["neutral"]))]
    out = []
    for it in re.findall(r"Item (\d\.\d\d)", str(title or "")):
        if US_8K_ITEM.get(it) == NOT_MATERIAL:
            continue
        out.append((it, *US_8K_DIR.get(it, (None, "원문:항목 규칙 없음"))))
    return out


# 판정 기록 · 시장 기록
VERDICT_DIR = {1: UP, -1: DOWN}   # signal_groups UP · DOWN · FLAT = 1 · -1 · 0
NO_LABEL = {"B1", "C⑥", "C①", "N7", "보도량"}   # 가격 그 자체 · 가격과 한 몸 — 방향 없음


def verdict_dir(row):
    """판정 기록 한 줄 → (방향, 어떻게). 판정 방향은 관행 해석(지도 8절 다섯째 갈래)."""
    try:
        d = int(row.get("direction"))
    except (TypeError, ValueError):
        return None, "판정"
    return VERDICT_DIR.get(d), "판정"


def field_dir(lines, prev, cur):
    """시장 기록 칸 값의 직전 대비 → (방향, 어떻게). 가격 그 자체 줄은 라벨 없음, 그 밖은 값 오름 ▲ · 내림 ▼ 를 `값 변화`로.
    ▲ · ▼ 는 값의 오름 · 내림이다 — 금리 · 환율 · 원자재처럼 대상마다 반대인 줄은 대상(업종 · 종목)이 정해진 뒤 뒤집어 읽는다."""
    if lines and all(x in NO_LABEL for x in lines):
        return None, "라벨 없음"
    try:
        p, c = float(prev), float(cur)
    except (TypeError, ValueError):
        return None, "값 변화:숫자 아님"
    return (UP if c > p else DOWN if c < p else None), "값 변화"


# ---------------------------------------------------------------- 재료 묶음 (지도 10절 — 먼저 정한 가설, 라벨 × 라벨 표에서 나온 묶음과 견줌)
GROUPS = {
    "테마 형성": ("B4", "A6", "C②", "C③", "C⑩-1", "C⑩-2", "C⑧"),
    "거시": ("B2-1", "B2-2", "B2-3", "B2-4", "조건:시장의 걱정"),
    "경쟁": ("B5-1", "B5-2", "B5-3"),   # 경쟁사 · 거래처의 사건이 이 회사에 미치는 쪽만. 그 회사 자기 일(A 줄)은 넣지 않음 —
                                        # 회사 X 의 A 줄은 X 의 경쟁사 · 거래처 Y 쪽에서 B5 줄이 될 때 경쟁 묶음(사건 잇기는 ④ 표에서)
    "수급": ("C⑥", "C⑨", "C⑨-1"),
    "실적": ("A1-1", "A1-4", "C③", "B3-2b"),
}


def line_groups(lines):
    """줄 번호들 → 묶음 이름들(겹치면 여럿 — C③ 은 테마 형성 · 실적 둘)."""
    out = []
    for ln in lines or ():
        base = ln.split(" ")[0]
        for g, members in GROUPS.items():
            if (ln in members or base in members) and g not in out:
                out.append(g)
    return tuple(out)


# ---------------------------------------------------------------- 독자 질문 (이유 질문 2 ~ 20번) — 지도 줄 → 질문 번호
QUESTIONS = {   # 번호: (질문, 순위). 2 ~ 6 = 시장 · 업종이 다 같이 움직인 날의 이유 · 7 ~ 20 = 그 회사만 움직인 날의 이유
    2: ("전쟁 · 금융 위기 · 전염병 · 큰 관세 · 정치 급변 때문인가", 1), 3: ("금리 결정 · 물가 · 고용 지표 때문인가", 2), 4: ("그 업종을 덮는 일 때문인가", 3),
    5: ("간밤 미국 증시 · 환율 때문인가", 4), 6: ("일상 지표 · 기관 전망 · 발언 때문인가", 5),
    7: ("인수 제안 · 공개매수 · 경영권 다툼 때문인가", 1), 8: ("큰 증자 · 감자 때문인가", 1), 9: ("상장 폐지 위험 · 거래 정지 · 부도 · 감사 의견 때문인가", 1), 10: ("횡령 · 회계 조작 때문인가", 1),
    11: ("실적이 예상과 달라서인가", 2), 12: ("큰 계약 · 계약 해지 때문인가", 2), 13: ("회사 전망이 바뀌어서인가", 2), 14: ("허가 · 임상 결과 때문인가", 2), 15: ("핵심 제품의 판매 · 점유율 때문인가", 2),
    16: ("소송 · 과징금 · 리콜 · 사고 · 해킹 · 파업 때문인가", 3), 17: ("자사주 · 배당 · 분할 · 자회사 상장 때문인가", 4), 18: ("증권사 평가 때문인가", 5), 19: ("누가 사고팔아서인가", 5),
    20: ("신제품 발표 · 협약 · 투자 계획 · 임원 인사 때문인가", 6),
}
LINE_QUESTION = {
    "B7-1": 2, "B7-2": 2, "N4": 2, "N5": 2, "B10": 2,
    "B2-1": 3, "B2-2": 3, "B2-3": 3,
    "B3-1": 4, "B3-2a": 4, "B3-2b": 4, "B3-2c": 4, "B3-3": 4, "B4": 4, "B5-1": 4, "B5-2": 4, "B5-3": 4, "B6": 4, "B9": 4, "B11": 4, "C⑧": 4, "C⑩-1": 4,
    "N6": 5,
    "B2-4": 6, "B2-5": 6, "B8-1": 6, "B8-2": 6, "B8-3": 6, "C⑦": 6, "C⑪-2": 6, "C⑫": 6,
    "A8-1": 7, "A8-2": 7, "A10": 7,
    "A9-1": 8,
    "A16-2": 9, "A21": 9, "C⑤": 9,
    "A16-1": 10, "A12": 10,
    "A1-1": 11, "A1-4": 11,
    "A3": 12,
    "A1-2": 13, "A1-3": 13,
    "A7-1": 14, "A7-2": 14, "A7-3": 14,
    "A2-1": 15, "A2-2": 15, "A2-3": 15,
    "A13": 16, "A14": 16, "A15-1": 16, "A15-2": 16, "A15-3": 16, "N3": 16,
    "A9-3": 17, "A8-3": 17, "A8-3a": 17, "A8-3b": 17, "A8-3c": 17, "A16-3": 17,
    "C②": 18, "C③": 18, "C④": 18, "N9": 18,
    "C⑥": 19, "C⑨": 19, "C⑨-1": 19, "C⑩-2": 19, "A23-1": 19, "A23-2": 19, "N1": 19, "N2": 19, "N7": 19, "N8": 19, "C⑪-1": 19,
    "A4": 20, "A5": 20, "A6": 20, "A9-2": 20, "A11-1": 20, "A11-2": 20, "A16-4": 20, "A17": 20, "A18": 20, "A19": 20, "A20": 20, "A22": 20, "A24": 20,
}
NO_QUESTION = ("C①", "B1")   # 주가만 적힌 기사 · 시장 흐름 그 자체 — 이유 질문을 붙이지 않는 줄
FX_VALUES = ("kr/usdkrw",)   # 금리 · 환율 시세(B2-4) 가운데 환율 값 기록은 5번
TARIFF_WORDS = ("관세",)     # 정책 줄(B4) 가운데 관세는 2번


def line_questions(lines, text="", rec=None, issue=None):
    """지도 줄 번호들 → 이유 질문 번호들(작은 번호부터). 하나면 정해진 것, 여럿이면 후보, 없으면 질문이 없는 줄.
    text = 그 줄의 글(관세 낱말을 봄) · rec = 값 기록 이름(환율을 가름) · issue = 미국 뉴스 이슈 코드."""
    out = set()
    for ln in lines or ():
        base = ln.split(" ")[0]
        if base in NO_QUESTION:
            continue
        if base == "B2-4" and rec in FX_VALUES:
            out.add(5)
        elif base == "B4" and (issue == "TARIFF_TRADE" or any(w in (text or "") for w in TARIFF_WORDS)):
            out.add(2)
        elif base in LINE_QUESTION:
            out.add(LINE_QUESTION[base])
    return tuple(sorted(out))


def disclosure_label(row, beat=None, prelim_day=None):
    """공시 기록 한 줄 → {lines, dirs, groups}. dirs = [(항목 · 이름, 방향, 어떻게)].
    beat = 그 종목 실적 이력 {dates: [{day, est, act}]} — 한국 = 상세 캐시 `beat`, 미국 = 스냅숏 `earnings`[종목](뉴욕 날짜).
    주면 실적 공시(한국 잠정실적 · 보고서, 미국 8-K 2.02)에 예상 대비 방향을 붙인다."""
    lines = disclosure_lines(row)
    if str(row.get("id", "")).startswith("kr/"):
        dirs = [("이름", *kr_title_dir(row.get("title")))]
        if beat and str(dirs[0][2]).startswith(("원문:예상", "예상 대비")) and "결산실적공시예고" not in str(row.get("title")):
            dr, how, _ = earnings_dir(row.get("date"), beat, row.get("title"), prelim_day=prelim_day)
            dirs = [("이름", dr, how)]
    else:
        dirs = us_filing_dirs(row.get("form"), row.get("title"), row.get("direction"))
        if beat:
            dirs = [(it, *earnings_dir(row.get("date"), beat, within=1)[:2]) if it == "2.02" else (it, dr, how) for it, dr, how in dirs]
    return {"lines": lines, "dirs": dirs, "groups": line_groups(() if lines == NOT_MATERIAL else lines)}


def main():
    """공시 기록 파일(records/disclosures jsonl) 또는 한국 작업 파일(dart_list.json)에 줄 · 방향 · 묶음을 붙여 셈(표 점검용)."""
    import collections
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    kinds, lines, unknown = collections.Counter(), collections.Counter(), collections.Counter()
    how, groups, need = collections.Counter(), collections.Counter(), collections.Counter()
    rows = []
    for p in sys.argv[1:]:
        with open(p, encoding="utf-8") as f:
            if p.endswith(".json"):   # dart_list.json {days: {YYYYMMDD: [{c, t, no}]}}
                rows += [{"id": f"kr/{r.get('no')}", "title": r.get("t")} for v in (json.load(f).get("days") or {}).values() for r in v or []]
            else:
                rows += [json.loads(x) for x in f if x.strip()]
    for r in rows:
        got = disclosure_lines(r)
        k = "재료 아님" if got == NOT_MATERIAL else "원문" if not got else "한 줄" if len(got) == 1 else "후보 여럿"
        kinds[k] += 1
        if got and got != NOT_MATERIAL:
            lines[" · ".join(got)] += 1
        if not got:
            unknown[re.sub(r"^\[[^\]]*\]", "", str(r.get("title")))[:60]] += 1
        if got == NOT_MATERIAL:
            continue
        lab = disclosure_label(r)
        for _, d, h in lab["dirs"]:
            how[(d or "") + " " + h.split(":")[0]] += 1
            if h.startswith("원문"):
                need[h] += 1
        for g in lab["groups"] or ("(묶음 없음)",):
            groups[g] += 1
    print("줄 갈래", dict(kinds))
    print("줄", lines.most_common())
    print("줄 못 정함(원문)", unknown.most_common(20))
    print("방향", how.most_common())
    print("원문이 정할 것", need.most_common())
    print("묶음", groups.most_common())


if __name__ == "__main__":
    main()
