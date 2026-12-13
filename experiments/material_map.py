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
      "특수관계인으로부터기타유가증권", "정정신고서제출요구", "기업설명회"), NOT_MATERIAL),
    (("단일판매ㆍ공급계약",), ("A3",)),
    (("영업(잠정)실적", "매출액또는손익구조", "결산실적공시예고", "분기보고서", "반기보고서", "사업보고서"), ("A1-1",)),
    (("장래사업ㆍ경영계획",), ("A1-3",)),
    (("회사분할합병", "회사분할결정"), ("A8-3 분할",)),
    (("회사합병", "증권신고서(합병)", "합병등종료", "주식교환ㆍ이전"), ("A8-1", "A8-2")),
    (("공개매수",), ("A10",)),
    (("영업정지",), ("A8-3 사업 철수",)),
    (("유형자산양도", "영업양도", "타법인주식및출자증권처분", "자산양도"), ("A8-3 자산 매각",)),
    (("영업양수", "유형자산양수", "자산양수"), ("A8-2",)),
    (("타법인주식및출자증권취득", "특수관계인에대한출자", "특수관계인으로부터주식의취득"), ("A20",)),
    (("유상증자", "전환사채권발행", "신주인수권부사채권발행", "증권발행결과"), ("A9-1",)),
    (("교환사채권발행", "조건부자본증권발행", "채무증권발행", "증권신고서(채무증권)", "단기차입금증가", "사채권발행"), ("A9-2",)),
    (("기업가치제고계획", "자기주식", "주식소각", "현금ㆍ현물배당결정", "무상증자", "감자결정", "주식분할결정", "주식병합결정", "신탁계약"), ("A9-3",)),
    (("대표이사변경",), ("A11-1",)),
    (("독립이사", "주식매수선택권", "임원의변동"), ("A11-2",)),
    (("최대주주변경", "주식등의대량보유", "특정증권등소유상황", "최대주주등소유주식"), ("A10",)),
    (("소송등의판결",), ("A15-1",)),
    (("소송등의제기",), ("A15-2",)),
    (("풍문또는보도", "조회공시요구"), ("A16-4",)),
    (("관리종목", "상장폐지", "회생절차", "파산", "부도발생", "해산사유", "상장적격성"), ("A16-2",)),
    (("회계처리기준위반", "감사의견", "외부감사인", "감사인지정"), ("A16-1",)),
    (("자본잠식", "채무보증", "금전대여", "자금대여", "채무인수"), ("A21",)),
    (("신규시설투자",), ("A5",)),
    (("생산중단", "생산재개"), ("A14",)),
    (("투자판단관련주요경영사항",), ("A7-1",)),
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


def main():
    """공시 기록 파일에 줄을 붙여 갈래별 건수 · 못 정한 이름을 보여 준다(표 점검용)."""
    import collections
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    kinds, lines, unknown = collections.Counter(), collections.Counter(), collections.Counter()
    for p in sys.argv[1:]:
        with open(p, encoding="utf-8") as f:
            for raw in f:
                r = json.loads(raw)
                got = disclosure_lines(r)
                k = "재료 아님" if got == NOT_MATERIAL else "원문" if not got else "한 줄" if len(got) == 1 else "후보 여럿"
                kinds[k] += 1
                if got and got != NOT_MATERIAL:
                    lines[" · ".join(got)] += 1
                if not got:
                    unknown[re.sub(r"^\[[^\]]*\]", "", str(r.get("title")))[:60]] += 1
    print("갈래", dict(kinds))
    print("줄", lines.most_common())
    print("원문(못 정함)", unknown.most_common(20))


if __name__ == "__main__":
    main()
