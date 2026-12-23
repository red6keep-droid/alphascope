"""공시 사슬 기록 — 같은 일이 단계를 밟는 공시끼리 짝을 지어 덧붙인다(시작 · 진행 · 끝 · 끊김).

공시 기록(disclosure_records.py) · 원문 기록(dart_docs.py)이 쓴 뒤에 돈다. 새 수집 · AI 0 · 가격 없음.
    읽기  records/disclosures/{kr,us}/YYYY-MM.jsonl(한국 = dart + dart_stake — 지분 · 발행 실적 공시도 사슬 단계가 있음 · 미국 = 8-K 항목 US_CHAIN_ITEM + 8-K 밖 서식 US_CHAIN_FORM) · records/disclosure_docs/kr · records/contracts/kr · records/rumors/kr
          · records/series/kr · records/chain_keys/kr · records/disclosure_docs/us(8-K 원문 — 1.01 계약 종류 · 1.01 / 2.01 상대 열쇠 `상대:` · edgar_docs.py)
          · records/free_text/us(8-K 7.01 · 8.01 자유 문장 — edgar_free_text.py, 단계 = US_FREE_*)
    쓰기  records/chains/{kr,us}/YYYY-MM.jsonl   사슬 줄(덧붙이기만 — 이미 적은 공시는 건너뜀)
          records/chains/open.json               지금 열린 사슬(다음 실행이 이어 붙일 곳 — 사슬 줄에서 다시 만들 수 있는 값)
                                                 + 사슬마다 start(시작 날) · days(시작부터 평일) · idle(마지막 단계부터 평일) · overdue(기한 지남)
    풍문(K9) 열쇠 = records/rumors/kr 의 요구일 · 보도 발생일(dart_docs.rumor_rows), 다음 공시 기한 next_by 도 열린 사슬에 들고 있음.
사슬 줄 = date · code · id · no(접수 번호) · time(접수 시각 — 있는 것만, 미국 8-K 는 UTC) · title · chain · cid(사슬 하나의 번호)
          · stage · fix(정정) · link(새 사슬 · 이음 · 못 이음 · 앞 단계가 기록 밖) · prev(앞 단계 줄) · gap(달력 날) · bgap(평일)
          · key(같은 일 열쇠) · lines(재료 줄) · dir(방향) · seen. 한국 접수 시각 = 공시 기록 time 칸(kr_filing_times.py · DART 날짜별 화면).
열린 사슬 세기 = 회차마다 로그 [열린 사슬] 한 줄. 어느 날이든 사슬 줄로 다시 셀 수 있어 따로 쌓지 않는다(open_on · --open-on 날짜).
`못 이음` = 같은 종목에 같은 사슬이 둘 이상 열려 있고 열쇠로 못 가를 때 — 억지로 잇지 않는다.
실패해도 다른 단계는 계속.

    python experiments/chain_records.py --rec /tmp/qrec
    python experiments/chain_records.py --rec /tmp/qrec --open-on 2026-12-18   # 그날 열린 사슬 다시 세기(쓰지 않음)
"""

import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
START, GO, END, BREAK, PLAN = "시작", "진행", "끝", "끊김", "계획"

# 한국 보고서 이름 → (사슬, 단계). 순서가 뜻이다 — 좁은 이름이 앞. (낱말들, 사슬, 단계). None = 사슬 아님.
KR_CHAIN_RULES = [
    # K9 풍문 — 답 꼴이 이름에 있다
    (("(부인)",), "K9", BREAK),
    (("(확정)",), "K9", END),
    (("풍문또는보도에대한해명", "조회공시요구(풍문또는보도)에대한답변"), "K9", GO),
    (("조회공시요구(풍문또는보도)",), "K9", START),
    # K1 합병 · 주식 교환 / K2 분할
    (("합병등종료보고서", "증권발행실적보고서(합병등)"), "K1|K2", END),
    (("회사분할합병결정", "회사분할결정"), "K2", START),
    (("증권신고서(분할)",), "K2", GO),
    (("증권신고서(합병)",), "K1", GO),
    (("회사합병결정", "주식교환ㆍ이전결정"), "K1", START),
    # K3 주식 · 주식 관련 사채 발행 / K14 빚 조달
    (("유상증자또는주식관련사채등의발행결과",), "K3", END),
    (("증권발행실적보고서",), "K3|K14", END),
    (("유상증자결정", "전환사채권발행결정", "신주인수권부사채권발행결정"), "K3", START),
    (("증권신고서(지분증권)",), "K3", GO),
    (("자본으로인정되는채무증권발행결정",), "K14|K3", START),   # 전환사채가 이 서식으로 한 번 더 나오기도 함(엘앤에프 제12회)
    (("교환사채권발행결정", "채무증권발행결정", "조건부자본증권발행결정", "증권신고서(채무증권)"), "K14", START),
    # K4 수주
    (("단일판매ㆍ공급계약해지",), "K4", BREAK),
    (("단일판매ㆍ공급계약체결",), "K4", START),
    # K5 실적(달력 사슬)
    (("결산실적공시예고",), "K5", START),
    (("영업(잠정)실적", "매출액또는손익구조"), "K5", GO),
    (("분기보고서", "반기보고서", "사업보고서"), "K5", END),
    # K6 소송
    (("소송등의판결",), "K6", GO),
    (("소송등의제기",), "K6", START),
    # K7 생산
    (("생산재개",), "K7", END),
    (("생산중단",), "K7", START),
    # K8 자사주 취득 → 소각 / K15 자사주 처분
    (("자기주식취득신탁계약해지결정", "신탁계약해지결과보고서"), "K8", BREAK),
    (("자기주식취득결과보고서", "신탁계약에의한취득상황보고서"), "K8", GO),
    (("자기주식취득신탁계약체결결정", "자기주식취득결정"), "K8", START),
    (("주식소각결정",), "K8", END),
    (("자기주식처분결과보고서",), "K15", END),
    (("자기주식처분결정",), "K15", START),
    # K10 상장 유지 — 좁은 이름 먼저
    (("관리종목지정우려",), "K10", START),            # 거래소 경고 — 지정 전
    (("기타경영사항",), None, None),                  # 안의 `상장폐지 …가처분` 같은 낱말은 단계가 아님
    (("관리종목지정해제", "상장적격성실질심사사유해소"), "K10", BREAK),
    (("상장폐지", "회생절차", "파산"), "K10", END),
    (("관리종목지정", "상장적격성실질심사"), "K10", GO),
    (("감사의견", "회계처리기준위반", "자본잠식"), "K10", START),
    # K11 공개매수 · 경영권
    (("공개매수결과보고서",), "K11", END),
    (("공개매수신고서", "공개매수설명서"), "K11", START),
    (("최대주주변경을수반하는주식담보제공계약",), None, None),   # 담보 계약 — 경영권이 넘어간 것이 아님
    (("최대주주변경",), "K11", END),
    # K17 임원 · 주요주주 거래 계획 → 실행(소유상황 보고 — 같은 보고자, 열린 계획이 있을 때만) / K18 주식배당 → 정기 주총 확정
    (("특정증권등거래계획",), "K17", START),
    (("특정증권등소유상황",), "K17", END),
    (("주식배당결정",), "K18", START),
    (("정기주주총회결과",), "K18", END),
    # K12 시설 투자 / K16 지분 취득
    (("신규시설투자",), "K12", START),
    (("타법인주식및출자증권취득결정", "타법인주식및출자증권양수결정", "영업양수결정"), "K16", START),   # 영업양수 = 사업 인수(12-19 더함)
    # K19 매각(지분 · 사업부 · 자산) — K16 의 반대편. 돈이 들어오는 쪽이라 따로 번호(12-19, 기사 사슬 Q61 과 같은 번호)
    (("타법인주식및출자증권처분결정", "영업양도결정", "유형자산양도결정"), "K19", START),
]

# K13 임상 · 허가 — 단계가 공시 이름에 없다. 원문 기록의 성격 `나`인 줄에서 제목 괄호 + 근거 구절의 낱말로.
# 셋째 칸 = 세부 단계(phase). 기사 사슬 K13 세부 단계와 같은 이름(News-text-doc 88-3 R137). 못 가르면 빈 칸.
K13_STAGE = [
    (("중단", "반려", "자진취하", "철회"), BREAK, ""),
    (("품목허가신청", "허가신청", "판매승인권고", "승인권고"), GO, "허가 신청"),
    (("품목허가", "판매허가", "시판허가", "허가획득", "허가승인"), END, "허가"),
    (("결과", "톱라인", "탑라인", "CSR"), GO, "결과 발표"),
    (("계획승인신청", "IND신청", "임상시험계획"), START, "임상 신청(IND)"),
]

# 미국 8-K 항목 → (사슬, 단계). 1.01 은 계약 종류를 원문으로 가려야 해 K1 · K4 후보 둘(2.03 이 같이 있으면 빚 = K14).
# 2.03 단독 = 빚 조달 끝(발행 · 차입이 생김) · 5.01 = 지배권 변경(공개매수 · 경영권 끝) · 5.07 주총 결과 = 열린 합병이 있을 때만(NEED_OPEN — 없으면 정기 주총).
US_CHAIN_ITEM = {
    "1.01": ("K1|K4", START), "2.01": ("K1", END), "1.02": ("K4", BREAK),
    "2.02": ("K5", GO), "3.02": ("K3", START), "2.03": ("K14", END), "5.01": ("K11", END), "5.07": ("K1", GO),
    "4.02": ("K10", START), "3.01": ("K10", GO), "1.03": ("K10", END),
}
# 2.05 감원 · 2.06 손상 · 2.04 채무 조기 상환 사유 = 다른 종류 사슬 X3(cross_records) 한 곳에서만 센다(12-19 — 두 곳에서 세던 것 줄임).

# 미국 서식 → (사슬, 단계). 8-K 밖의 서식은 같은 SEC 목록에서 받아 기록에 있다(collect_extra.MORE_FORMS, 12-18).
# 424B5 · EFFECT 는 어느 신고서 · 발행인지 서식 이름으로 갈리지 않아 후보 여럿. 서식 이름으로 보통주 · 채권이 갈리지 않는 상장폐지(25-NSE)와
# 신고서 효력(EFFECT) · 주총 결과(5.07)는 열린 사슬이 있을 때만 단계로 붙인다(NEED_OPEN). 선반 등록 · 기존 주주 매도 · 경영 참여 지분은 기록만.
US_CHAIN_FORM = {
    "425": ("K1", GO), "S-4": ("K1", GO), "S-4/A": ("K1", GO), "PREM14A": ("K1", GO), "DEFM14A": ("K1", GO),
    "EFFECT": ("K1|K3|K14", GO),
    "25-NSE": ("K1|K10", END), "25": ("K1|K10", END), "8-K12B": ("K1|K10", END), "15-12B": ("K1|K10", END), "15-12G": ("K1|K10", END),
    "SC TO-T": ("K11", START), "SC TO-T/A": ("K11", GO), "SC TO-C": ("K11", GO), "SC 14D9": ("K11", GO), "SC 14D9/A": ("K11", GO),
    "SC TO-I": ("K8", START), "SC TO-I/A": ("K8", GO),
    "424B5": ("K3|K14", GO),
    "10-Q": ("K5", END), "10-K": ("K5", END), "10-Q/A": ("K5", END), "10-K/A": ("K5", END),
    "NT 10-Q": ("K5", GO), "NT 10-K": ("K5", GO),
}
# 8-K 원문(records/disclosure_docs/us · edgar_docs.py)으로 1.01 계약 종류를 가린다 — 합병 · 인수 = K1 · 매각 = K19(열쇠 = 상대) · 빚 = K14 · 주식 발행 = K3 · 그 밖 계약 = K4.
# 2.01 도 상대를 열쇠로 붙인다. 2.01 처분 = K19 끝(12-19 — 전에는 K1 끝) · 그 앞에 K1 으로 열린 매각 계약(NRG · TXT)은 열린 K19 가 없을 때만 K1 쪽으로 닫는다. 원문을 못 읽은 공시는 사흘 동안 기다렸다가 항목 이름만으로 적는다.
US_DOC_ITEMS = {"1.01", "2.01"}
US_DOC_CHAIN = {"합병 · 인수": "K1", "매각": "K19", "빚": "K14", "주식 발행": "K3", "그 밖 계약": "K4"}
US_DOC_WAIT = 3
US_BACKFILL_BEFORE = "2026-10-19"   # 이 날 앞 공시 = 지난 공시 채우기(12-20 한꺼번에 읽음) — 자유 문장 줄이 늦게 적혀도 잇는다(대기 규칙은 그날그날 읽는 줄에만)
NEED_OPEN = {"EFFECT", "25-NSE", "25", "8-K12B", "15-12B", "15-12G", "5.07"}
# 8-K 7.01 · 8.01 자유 문장(records/free_text/us) → 사슬 단계. 파이썬 줄은 규칙이 정한 사슬 칸(`K19 시작` 꼴)을 그대로 —
# 인수 완료는 8.01 인수 계약(K16)으로 열렸든 1.01 합병(K1)으로 열렸든 닫는다. AI 줄은 줄 이름만 알아 단계를 모른다 →
# 열린 사슬이 있을 때만 `진행`으로 잇고(need_open), 소송 제기 · 끝만 스스로 연다. 그 밖 줄(전망 · 제휴 · 요금 · 사고 …)은 사슬 아님.
US_FREE_PY = {"K1 끝": ("K1|K16", END)}
US_FREE_AI = {"A8-1": ("K1", GO, True), "A8-2": ("K1|K16", GO, True), "A8": ("K1|K16|K19", GO, True), "A8-3": ("K19|K1", GO, True),
              "A9-1": ("K3", GO, True), "A9-2": ("K14", GO, True), "A9-3": ("K8", GO, True),
              "A15-2": ("K6", START, False), "A15-1": ("K6", END, False)}
# 자유 문장을 늦게 읽은 공시(첫 따라잡기 · 받기 실패 뒤)는 사슬에 넣지 않는다 — 지난 날짜 단계를 지금 열린 사슬 위에 끼우면 순서가 꼬인다.
# 8-K 원문 읽기와 같은 사흘(US_DOC_WAIT).


def us_free_stage(f):
    """자유 문장 기록 한 줄 → (사슬, 단계, 열린 사슬 있을 때만) 또는 None."""
    if f.get("by") == "python":
        c = str(f.get("chain") or "")
        if c in US_FREE_PY:
            return (*US_FREE_PY[c], False)
        if " " in c:
            chain, stage = c.split(" ", 1)
            return chain, stage, False
        return None
    if f.get("verdict") == "버림":
        return None
    return US_FREE_AI.get(f.get("line"))


def norm(title):
    """공시 제목에서 앞의 대괄호 말머리와 띄어쓰기를 뺀 비교용 문자열을 만든다."""
    return re.sub(r"^(\[[^\]]*\])+", "", str(title or "")).replace(" ", "")


def is_fix(title):
    """제목이 정정 공시(기재정정 · 첨부정정 · 첨부추가 · 발행조건확정)인지 가린다."""
    return bool(re.match(r"\[(기재정정|첨부정정|첨부추가|발행조건확정)\]", str(title or "")))


def kr_stage(title, doc=None):
    """보고서 이름(+ 원문 기록 한 줄) → (사슬, 단계, 세부 단계) 또는 (None, None, ""). 세부 단계는 K13 만 — K6 은 공시 제목으로 심급을 몰라 빈 칸."""
    t = norm(title)
    if t.startswith(("효력발생안내", "정정신고서제출요구")):   # 금감원 알림 — 안에 적힌 신고서의 사슬 · 진행
        chain = kr_stage(t.split("제출", 1)[-1])[0]
        return (chain, GO, "") if chain else (None, None, "")
    if "풍문또는보도에대한해명" in t and "(미확정)" not in t:
        return "K9", END, ""                  # (미확정) 없는 해명 = 확정 답(12-18 원문 확인 — 한화오션 사업 불참 결정)
    for words, chain, stage in KR_CHAIN_RULES:
        if any(w in t for w in words):
            return chain, stage, ""
    if doc and doc.get("kind") == "나":   # 임상 · 허가
        text = t + str(doc.get("evidence") or "").replace(" ", "")
        for words, stage, phase in K13_STAGE:
            if any(w in text for w in words):
                return "K13", stage, phase
        return "K13", GO, ""
    return None, None, ""


def us_items_stages(items):
    """8-K 한 공시의 항목들 → [(항목, 사슬, 단계)]. 1.01 + 2.03 한 공시 = 빚 계약(K14) ·
    1.01 과 한 공시의 1.02 = 신용 계약 갈아타기(끊김 아님 → 뺌)."""
    items = list(items)
    out = []
    for it in items:
        if it not in US_CHAIN_ITEM:
            continue
        chain, stage = US_CHAIN_ITEM[it]
        if it == "1.01" and "2.03" in items:
            chain = "K14"
        if it in ("1.02", "2.03") and "1.01" in items:   # 1.01 과 한 공시 = 갈아타기 · 빚 계약 시작(1.01 이 K14 시작으로 받음)
            continue
        out.append((it, chain, stage))
    return out


def us_stages(title):
    """미국 공시 제목의 Item 번호들을 사슬 단계 목록으로 바꾼다."""
    return us_items_stages(re.findall(r"Item (\d\.\d\d)", str(title or "")))


def _name(s):
    s = re.sub(r"\(주\)|㈜|주식회사|\s", "", str(s or ""))
    return s if len(s) >= 2 and re.search(r"[가-힣A-Za-z]{2}", s) and not re.search(r"[):]", s) else ""


def key_of(chain, doc, con, ck=None, title=""):
    """같은 일 열쇠 — 원문 서식 칸에서. 없으면 ''. ck = records/chain_keys/kr 한 줄(12-18).
    K2 분할(신설회사 상호가 서식 칸이 아니라 분할방법 문장 안) · K13 임상(품목이 자유 문장)은 열쇠를 붙이지 않는다 —
    서식 칸이 아닌 것을 억지로 뽑으면 틀린 열쇠로 다른 일을 잇게 된다(11-3 ⓒ)."""
    cs = set(str(chain or "").split("|"))   # `K1|K4` 꼴이 있어 낱말로 가른다 — `"K1" in chain` 은 K10 ~ K16 에도 맞는다
    if "K4" in cs and con:
        return _name(con.get("party")) or ""
    if cs & {"K1", "K2"} and doc:
        return _name(doc.get("merged")) or ""
    if "K6" in cs:
        if doc and doc.get("case_no"):
            return str(doc["case_no"])
        if ck and ck.get("case"):
            return f"사건:{ck['case']}"
    if ck:
        if "K15" in cs and ck.get("shares_plan"):
            return f"처분:{ck['shares_plan']}주"
        if "K8" in cs:
            if ck.get("trustee"):
                return f"신탁:{ck['trustee']}"          # 신탁 체결 → 취득 상황 → 해지
            if ck.get("shares_plan"):
                return f"취득:{ck['shares_plan']}주"    # 직접 취득 결정 → 취득 결과(소각 결정은 수량이 달라 열쇠 없음)
        if "K16" in cs and ck.get("issuer"):
            return f"발행:{ck['issuer']}"
        if "K12" in cs and ck.get("board_day"):
            return f"결의:{ck['board_day']}" + (f":{ck['amount']}원" if ck.get("amount") else "")
        if "K11" in cs and ck.get("target"):
            return f"공개매수:{ck['target']}"
        if "K7" in cs and ck.get("area"):
            return f"중단:{ck['area']}"
        if "K5" in cs and ck.get("period"):
            return f"기간:{ck['period']}"
    if "K5" in cs:
        m = re.search(r"\((\d{4})\.(\d{2})\)", str(title or ""))   # 분기 · 반기 · 사업보고서 제목의 기간
        if m:
            return f"기간:{m.group(1)}-{m.group(2)}"
    return ""


def series_key(sr):
    """증자 · 사채(K3 · K14) 열쇠 — 회차가 있으면 `회차:N`, 없으면(주식 증자) `결의:이사회 결의일:새 주식 수`."""
    if not sr:
        return ""
    if sr.get("series"):
        return f"회차:{sr['series']}"
    if sr.get("board_day"):
        return f"결의:{sr['board_day']}" + (f":{sr['shares']}주" if sr.get("shares") else "")
    return ""


def rumor_stage_key(stage, title, rm):
    """풍문 사슬(K9) — 원문 칸(records/rumors)으로 단계 · 열쇠. 거래소 요구 → 회사 답 = `요구:요구일`,
    회사가 먼저 낸 해명 = `보도:발생일`(재공시가 아니면 시작). 칸이 없으면 이름 규칙 그대로 · 열쇠 없음."""
    if not rm:
        return stage, ""
    if rm.get("kind") == "해명":
        if rm.get("answer") == "미확정":
            stage = GO if rm.get("redo_of") else START
        return stage, f"보도:{rm['rumor_day']}" if rm.get("rumor_day") else ""
    return stage, f"요구:{rm['ask_day']}" if rm.get("ask_day") else ""


def bdays(a, b):
    """a 다음 날 ~ b 까지 평일 수(a == b 면 0)."""
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    n, d = 0, d0
    while d < d1:
        d += dt.timedelta(days=1)
        n += d.weekday() < 5
    return n


def _gap(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


# 열린 사슬 기한(평일) — 마지막 단계 뒤 이만큼 다음 단계가 없으면 닫는다(`기한 지나 닫음`, 줄은 쓰지 않음). 없는 갈래 = 기한 없음.
# 값 = 지난 공시 채우기(12-20)로 다시 만든 사슬의 이어진 단계 간격 95%(한국 K1 66 · K3 64 · K8 69 · K9 79 · K14 10 · K15 22, 미국 K3 89 · K14 97).
# 표본이 적은 갈래(한국 소송 · 생산 · 공급계약, 미국 상장 유지 · 공개매수 · 지분 취득)는 기한 없음. 미국 합병은 승인 대기로 몇 달 공시가 없어 95%(28) 대신 130.
# 시험(지난 줄 + 지금 기록): 못 이음 한국 225 → 186 · 미국 250 → 111, 원래 이어졌다가 못 이음으로 바뀐 줄 미국 30 → 6 · 한국 6 → 4
EXPIRE = {"kr": {"K1": 70, "K3": 65, "K8": 70, "K9": 80, "K14": 15, "K15": 25},
          "us": {"K1": 130, "K3": 90, "K14": 100}}
# 같은 일 다른 서식 — 서식이 짝으로 나오는 갈래(한국 발행 결정 + 증권신고서 · 미국 합병 계약 1.01 + 합병 안내문 425)에서
# 시작 공시가 열쇠 하나만 있는 같은 갈래 열린 사슬과 SAME_DAYS 평일 안이면 한 사슬로 잇는다(열쇠는 있는 쪽으로)
SAME_WORK = {"kr": {"K3", "K14"}, "us": {"K1"}}   # 시험: 한국 K14 못 이음 13 → 0 · 미국 K1 38 → 0
SAME_DAYS = 5
_EXPIRED = collections.Counter()


def _expire(open_, code, sub, chain, day, market):
    """그날(day) 기준 기한이 지난 열린 사슬을 open_ 에서 뺀다."""
    lim = EXPIRE.get(market, {}).get(chain)
    if lim is None:
        return
    k = (code, sub, chain)
    for ch in list(open_.get(k, [])):
        if bdays(ch["last_date"], day) > lim:
            for kk in [kk for kk, v in open_.items() if ch in v]:
                open_[kk].remove(ch)
            _EXPIRED[(market, chain)] += 1


def link(rows, stage_of, sub_of=lambda t: "", open_=None, market=""):
    """rows = 공시 줄(date · code · title · id · no). stage_of(row) → (사슬, 단계, 열쇠, 정정, 덧칸) 또는 None.
    open_ = {(code, sub, chain): [사슬]} — 앞 실행의 열린 사슬(고쳐 씀). (사슬 줄 목록, open_) 을 돌려준다."""
    open_ = open_ if open_ is not None else collections.defaultdict(list)
    out = []
    for r in sorted(rows, key=lambda x: (x["date"], str(x.get("no") or x["id"]))):
        got = stage_of(r)
        if not got:
            continue
        chain, stage, key, fix, extra = got
        sub = sub_of(r["title"])
        need_key = extra.pop("need_key", False)
        if extra.pop("need_open", False) and not any(open_.get((r["code"], sub, c)) for c in chain.split("|")):
            continue                            # 열린 사슬이 있을 때만 단계(미국 상장폐지 · 신고서 효력 · 주총 결과)
        t = norm(r["title"])
        if t.startswith("증권발행실적보고서") and "(합병등)" not in t and not any(open_.get((r["code"], sub, c)) for c in chain.split("|")):
            continue                            # 시작 없는 발행 실적 = 증권사 파생결합증권(12-17 시험)
        for c in chain.split("|"):
            _expire(open_, r["code"], sub, c, r["date"], market)
        cands, seen_cid = [], set()
        for c in chain.split("|"):              # 후보 여럿에 열어 둔 사슬(K3|K14)은 한 번만 센다
            for ch in open_.get((r["code"], sub, c), []):
                if ch["cid"] not in seen_cid:
                    seen_cid.add(ch["cid"])
                    cands.append((c, ch))
        if chain == "K5" and not key:
            cands = []                          # 기간 열쇠 없으면 실적 줄끼리 잇지 않음(달마다 내는 회사)
        if key:
            cands = [x for x in cands if not (x[1]["key"] and x[1]["key"] != key)]   # 열쇠가 다른 사슬은 다른 일
        if need_key and not any(x[1]["key"] == key for x in cands):
            continue                            # 열쇠가 같은 열린 사슬이 있을 때만 단계(K17 실행 보고)
        base = {"date": r["date"], "code": r["code"], "id": r["id"], "title": r["title"], "sub": sub}
        no = r.get("no") or (r["id"].rsplit(":", 1)[-1] if ":" in r["id"] else None)   # 한국 = 접수 번호 칸 · 미국 = id 안의 접수 번호
        if no:
            base["no"] = no
        if r.get("at") or r.get("time"):
            base["time"] = r.get("at") or r.get("time")   # 받은 값 그대로(미국 8-K = UTC `…Z`) — 시각을 고치는 것은 재는 쪽
        line = {**base, "stage": stage, "fix": fix, "key": key, **extra}
        hit = [x for x in cands if key and x[1]["key"] == key] or (cands if len(cands) == 1 and not (key and cands[0][1]["key"]) else [])
        if stage == START and not fix and key.startswith("회차:"):   # 같은 날 · 같은 회차로 이미 열린 사슬 = 같은 일을 다른 서식으로 한 번 더 낸 것
            same = [x for x in cands if x[1]["key"] == key and x[1]["last_date"] == r["date"]]
            if same:
                line.update(chain=same[0][0], cid=same[0][1]["cid"], link="같은 일 다른 서식", prev=same[0][1]["last_id"], gap=0, bgap=0)
                out.append(line)
                continue
        if stage == START and not fix and not any(key and x[1]["key"] == key for x in cands):
            same = [x for x in cands if x[0] in SAME_WORK.get(market, ()) and bool(key) != bool(x[1]["key"])
                    and bdays(x[1]["start"] or x[1]["last_date"], r["date"]) <= SAME_DAYS]
            if len(same) == 1:
                c, ch = same[0]
                line.update(chain=c, cid=ch["cid"], link="같은 일 다른 서식", prev=ch["last_id"],
                            gap=_gap(ch["last_date"], r["date"]), bgap=bdays(ch["last_date"], r["date"]))
                ch["key"] = ch["key"] or key
                out.append(line)
                continue
        if len(hit) > 1:
            hit = hit[-1:]                      # 같은 열쇠가 둘이면 가장 가까운 앞 단계
        if stage == START and not fix:
            hit = []
        if not hit and len(cands) > 1 and not (stage == START and not fix):
            line.update(chain=chain, cid=None, link="못 이음", cands=[x[1]["cid"] for x in cands])
            out.append(line)
            continue
        if hit and chain == "K8" and stage == END and not fix and hit[0][1]["last_date"] == r["date"] and hit[0][1]["stage"] == START:
            stage = line["stage"] = PLAN        # 취득 결정과 같은 날 소각 결정 = 소각 목적 취득의 계획, 끝 아님
        if hit:
            c, ch = hit[0]
            line.update(chain=c, cid=ch["cid"], link="이음", prev=ch["last_id"],
                        gap=_gap(ch["last_date"], r["date"]), bgap=bdays(ch["last_date"], r["date"]))
            if not fix and stage != PLAN:
                ch.update(last_id=r["id"], last_date=r["date"], stage=stage, next_by=extra.get("next_by"))
            if stage in (END, BREAK) and not fix:
                for k in [k for k, v in open_.items() if ch in v]:
                    open_[k].remove(ch)
        else:
            cs = chain.split("|")
            ch = {"cid": f"{cs[0]}-{r['code']}-{r['date']}-{r.get('no') or r['id'].split('/')[-1]}", "key": key,
                  "start": r["date"], "last_id": r["id"], "last_date": r["date"], "stage": stage, "next_by": extra.get("next_by")}
            many = len(cs) > 1 and stage in (START, GO)   # 후보가 여럿인 시작 · 진행(미국 1.01 · 424B5) = 후보 모두에 열어 둠
            line.update(chain=chain if many else cs[0], cid=ch["cid"],
                        link="새 사슬" if stage == START and not fix else "앞 단계가 기록 밖")
            if stage not in (END, BREAK) and cs[0] != "K5":   # 끝 · 끊김(정정 포함)으로 처음 보는 사슬 = 기록 밖에서 이미 끝난 일
                for c in (cs if many else cs[:1]):
                    open_.setdefault((r["code"], sub, c), []).append(ch)
        out.append(line)
    return out, open_


def _read_jsonl(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]
    except (OSError, ValueError):
        return []


def _month_files(rec, *parts):
    return sorted(glob.glob(os.path.join(rec, "records", *parts, "*.jsonl")))


def _open_load(raw):
    """open.json 의 목록 꼴 → {(code, sub, chain): [사슬]} (같은 사슬이 두 열쇠에 걸리면 같은 dict 하나)."""
    by_cid, out = {}, collections.defaultdict(list)
    for x in raw or []:
        ch = by_cid.setdefault(x["cid"], {k: x.get(k) for k in ("cid", "key", "start", "last_id", "last_date", "stage", "next_by")})
        ch["start"] = ch["start"] or _cid_date(x["cid"])
        out[(x["code"], x["sub"], x["chain"])].append(ch)
    return out


def _cid_date(cid):
    """사슬 번호 `사슬-종목-시작 날-접수 번호` 의 시작 날(종목 이름에 - 가 있어도 첫 날짜 꼴)."""
    m = re.search(r"\d{4}-\d{2}-\d{2}", cid or "")
    return m.group(0) if m else None


def _age(ch, today):
    """열린 사슬 하나의 세기 — 시작부터 · 마지막 단계부터 평일 수, 다음 공시 기한(next_by)이 오늘보다 앞이면 지남."""
    return {"days": bdays(ch["start"], today) if ch.get("start") else None,
            "idle": bdays(ch["last_date"], today),
            "overdue": bool(ch.get("next_by") and ch["next_by"] < today)}


def _open_dump(open_, today):
    return [{"code": k[0], "sub": k[1], "chain": k[2], **ch, **_age(ch, today)} for k, v in sorted(open_.items()) for ch in v]


def count_open(chains, today):
    """열린 사슬 목록(cid 하나에 한 번) → 로그 한 줄. 건수로 거르지 않고 모두 센다."""
    u = {ch["cid"]: {**ch, **_age(ch, today)} for ch in chains}
    if not u:
        return "0"
    old = max(u.values(), key=lambda x: (x["days"] or 0, x["cid"]))
    due = sorted(x["cid"] for x in u.values() if x["overdue"])
    by = collections.Counter(x["cid"].split("-")[0] for x in u.values())
    s = (f"{len(u)} · 기한 지남 {len(due)}{(' ' + ', '.join(due)) if due else ''}"
         f" · 가장 오래 {old['days']}평일({old['cid']}) · " + " ".join(f"{k} {n}" for k, n in sorted(by.items())))
    return s


def open_on(rec, market, day):
    """사슬 줄만 읽어 그날(day, 그날 공시까지) 열린 사슬을 다시 만든다 — open.json 과 같은 꼴(cid 하나에 한 줄).
    link() 와 같은 규칙: 끝 · 끊김(정정 아님)이 오면 닫힘 · 끝 · 끊김으로만 보이는 사슬과 K5 는 열지 않음 ·
    마지막 단계 · 기한은 정정 · 계획이 아닌 마지막 줄(없으면 첫 줄)."""
    by = collections.defaultdict(list)
    for p in _month_files(rec, "chains", market):
        for x in _read_jsonl(p):
            if x.get("cid") and x["date"] <= day:
                by[x["cid"]].append(x)
    out = []
    for cid, xs in by.items():
        xs.sort(key=lambda x: (x["date"], str(x.get("no") or x["id"])))
        if cid.startswith("K5-") or any(x["stage"] in (END, BREAK) and not x.get("fix") for x in xs):
            continue
        if all(x["stage"] in (END, BREAK) for x in xs):
            continue
        main = [x for x in xs if not x.get("fix") and x["stage"] != PLAN] or xs[:1]
        last = main[-1]
        lim = EXPIRE.get(market, {}).get(cid.split("-")[0])
        if lim is not None and bdays(last["date"], day) > lim:
            continue                            # 기한 지나 닫힘(link 와 같은 규칙)
        out.append({"cid": cid, "code": xs[0]["code"], "chain": cid.split("-")[0], "start": xs[0]["date"],
                    "key": xs[0].get("key") or "", "last_id": last["id"], "last_date": last["date"],
                    "stage": last["stage"], "next_by": last.get("next_by")})
    return out


def run(rec, today=None):
    """공시 목록을 사슬 줄로 이어 월별 chains 기록에 붙이고, 열린 사슬 상태(open.json)를 저장한다."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import material_map as mm
    today = today or dt.datetime.now(KST).date().isoformat()
    base = os.path.join(rec, "records", "chains")
    state_path = os.path.join(base, "open.json")
    try:
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    msg, opened = [], []

    def lines_of(title):
        ls = mm.kr_title_lines(title)
        return [] if not ls or ls == mm.NOT_MATERIAL else list(ls)

    for market in ("kr", "us"):
        done_rows = [x for p in _month_files(rec, "chains", market) for x in _read_jsonl(p)]
        done = {x["id"] for x in done_rows}
        done_free = {x["id"] for x in done_rows if str(x.get("how") or "").startswith("자유 문장:")}
        # 미국 자유 문장 줄만 따로 — 1.01 + 8.01 처럼 한 8-K 의 자유 문장 줄이 다른 항목보다 늦게 붙을 수 있다.
        # 다른 항목은 공시 단위 그대로(이미 적은 공시의 건너뛴 항목 — 열린 사슬이 없던 5.07 등 — 을 되살리지 않음)
        rows = [r for p in _month_files(rec, "disclosures", market) for r in _read_jsonl(p)
                if (market == "us" or r["id"] not in done) and (r.get("source") in ("dart", "dart_stake") if market == "kr" else str(r.get("form")) in US_CHAIN_FORM or str(r.get("form")) == "8-K")]
        if market == "kr":
            docs = {r["id"]: r for p in _month_files(rec, "disclosure_docs", "kr") for r in _read_jsonl(p)}
            cons = {r["id"]: r for p in _month_files(rec, "contracts", "kr") for r in _read_jsonl(p)}
            rums = {r["id"]: r for p in _month_files(rec, "rumors", "kr") for r in _read_jsonl(p)}
            sers = {r["id"]: r for p in _month_files(rec, "series", "kr") for r in _read_jsonl(p)}
            cks = {r["id"]: r for p in _month_files(rec, "chain_keys", "kr") for r in _read_jsonl(p)}

            def stage_of(r):
                doc, con = docs.get(r["id"]), cons.get(r["id"])
                chain, stage, phase = kr_stage(r["title"], doc)
                if not chain:
                    return None
                key, extra = key_of(chain, doc, con, cks.get(r["id"]), r["title"]), {}
                if chain == "K13":
                    extra["phase"] = phase
                if "K3" in chain or "K14" in chain:
                    key = series_key(sers.get(r["id"]))
                if chain == "K17":   # 열쇠 = 보고자. 실행 보고는 같은 보고자의 계획이 열려 있을 때만(임원 소유 보고는 대부분 계획 없는 일)
                    who = (doc or {}).get("reporter")
                    key = "보고:" + re.sub(r"\s", "", who) if who else ""
                    if not key:
                        return None                     # 보고자를 아직 못 읽음 — 이번 회차는 건너뛰고 원문을 읽은 회차에 적는다(8일 창)
                    if stage == END:
                        extra["need_key"] = True
                    extra["next_by"] = (doc or {}).get("end")   # 거래 종료일 — 지나도 실행 보고가 없으면 기한 지남
                if chain == "K18" and stage == END:
                    extra["need_open"] = True
                if chain == "K9":
                    rm = rums.get(r["id"])
                    stage, key = rumor_stage_key(stage, r["title"], rm)
                    extra = {k: (rm or {}).get(k) for k in ("rumor", "media", "next_by")}
                return chain, stage, key, is_fix(r["title"]), {
                    "lines": lines_of(r["title"]), "dir": (doc or {}).get("dir"), "how": (doc or {}).get("how"), **extra}
            sub_of = mm.kr_is_subsidiary
        else:
            rows = [dict(r, code=r.get("sym")) for r in rows]
            udocs = {r["id"]: r.get("items") or {} for p in _month_files(rec, "disclosure_docs", "us") for r in _read_jsonl(p)}
            free = {r["id"]: r for p in _month_files(rec, "free_text", "us") for r in _read_jsonl(p)}
            split = []
            for r in rows:   # 한 8-K 에 사슬 항목이 여럿이면 항목마다 한 줄 · 8-K 밖 서식은 서식 하나가 한 줄
                if r.get("form") in US_CHAIN_FORM:
                    chain, stage = US_CHAIN_FORM[r["form"]]
                    split.append(dict(r, _it=r["form"], _chain=chain, _stage=stage))
                    continue
                for it, chain, stage in us_stages(r.get("title")):
                    split.append(dict(r, _it=it, _chain=chain, _stage=stage))
                f = free.get(r["id"])
                got = us_free_stage(f) if f and (r["date"] < US_BACKFILL_BEFORE or _gap(r["date"], str(f.get("seen") or r["date"])) <= US_DOC_WAIT) else None
                if got:
                    its = re.findall(r"Item (\d\.\d\d)", str(r.get("title") or ""))
                    split.append(dict(r, _it="8.01" if "8.01" in its else "7.01", _chain=got[0], _stage=got[1], _free=f, _need=got[2]))
            rows = [x for x in split if (x["id"] not in done_free if x.get("_free") else x["id"] not in done)]

            def stage_of(r):
                p = str(r.get("period") or "")[:7]
                key = f"기간:{p}" if r["_chain"] == "K5" and r["_it"] != "2.02" and len(p) == 7 else ""   # 분기 · 연간 보고서 = 목록의 보고 기간
                chain, extra = r["_chain"], {"item": r["_it"], "dir": r.get("direction")}
                if r["_it"] in US_DOC_ITEMS:
                    d = (udocs.get(r["id"]) or {}).get(r["_it"])
                    if d is None and r["id"] not in udocs and _gap(r["date"], today) <= US_DOC_WAIT:
                        return None                     # 원문을 아직 못 읽음(받기 실패) — 다음 회차에 다시(사흘 창)
                    if d and d.get("kind"):
                        if r["_it"] == "1.01" and not (chain == "K14" and US_DOC_CHAIN.get(d["kind"]) != "K1"):
                            chain = US_DOC_CHAIN.get(d["kind"], chain)   # 2.03 이 같이 있는 빚 계약(K14)은 합병 · 매각일 때만 바꾼다
                        if r["_it"] == "2.01" and d["kind"] == "처분":
                            chain = "K19" if open_.get((r["code"], "", "K19")) else "K19|K1"
                        key = f"상대:{d['key']}" if d.get("key") and set(chain.split("|")) & {"K1", "K19"} else key
                        extra.update({k: d[k] for k in ("kind", "side") if d.get(k)})
                        extra.update(dir=d.get("dir"), how=d.get("how"), lines=d.get("lines"))
                if r["_it"] in NEED_OPEN or r.get("_need"):
                    extra["need_open"] = True
                f = r.get("_free")
                if f:   # 자유 문장 줄 — 재료 줄 · 방향 · 누가 정했나(파이썬 · AI 검사 결과)
                    extra.update(lines=[f.get("line")], dir=f.get("dir"), how=f"자유 문장:{f.get('by')}:{f.get('verdict') or '규칙'}:{f.get('why') or ''}"[:80])
                return chain, r["_stage"], key, r["_it"].endswith("/A"), extra
            sub_of = lambda t: ""   # noqa: E731
        open_ = _open_load(state.get(market))
        _EXPIRED.clear()
        out, open_ = link(rows, stage_of, sub_of, open_, market)
        for k in list(open_):                   # 오늘 기준 기한 지난 사슬도 닫음(열린 사슬 세기 · 다음 회차)
            _expire(open_, k[0], k[1], k[2], today, market)
        n_exp = sum(_EXPIRED.values())
        by_month = collections.defaultdict(list)
        for x in out:
            x["seen"] = today
            by_month[x["date"][:7]].append(x)
        os.makedirs(os.path.join(base, market), exist_ok=True)
        for m, xs in sorted(by_month.items()):
            with open(os.path.join(base, market, f"{m}.jsonl"), "a", encoding="utf-8") as f:
                for x in xs:
                    f.write(json.dumps(x, ensure_ascii=False) + "\n")
        state[market] = _open_dump(open_, today)
        n = collections.Counter(x["link"] for x in out)
        msg.append(f"{market} 새 {len(out)}줄(새 사슬 {n['새 사슬']} · 이음 {n['이음']} · 못 이음 {n['못 이음']} · 앞 단계 기록 밖 {n['앞 단계가 기록 밖']})"
                   f" · 열린 사슬 {len({ch['cid'] for v in open_.values() for ch in v})}" + (f" · 기한 지나 닫음 {n_exp}" if n_exp else ""))
        opened.append(f"{market} {count_open([ch for v in open_.values() for ch in v], today)}")
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=0)
    print("[사슬 기록] " + " / ".join(msg))
    print("[열린 사슬] " + " / ".join(opened))


def main():
    """명령줄 진입점. --open-on 이면 그날 열린 사슬을 보여 주고, 아니면 사슬 기록을 돌린다."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--open-on", help="그날 열린 사슬을 사슬 줄로 다시 세어 보여 줌(쓰지 않음)")
    a = ap.parse_args()
    if a.open_on:
        for m in ("kr", "us"):
            xs = open_on(a.rec, m, a.open_on)
            print(f"[열린 사슬 {a.open_on}] {m} {count_open(xs, a.open_on)}")
            for x in sorted(xs, key=lambda x: x["cid"]):
                print("  " + json.dumps({**x, **_age(x, a.open_on)}, ensure_ascii=False))
        return
    try:
        run(a.rec)
    except Exception as e:  # noqa: BLE001 — 기록 실패가 다른 단계를 막지 않게
        print(f"::warning::사슬 기록 실패 — {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
