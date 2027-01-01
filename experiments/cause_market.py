"""증시 리포트의 `왜 이런 움직임일까?` 카드 — 쌓인 기록에서 그날 상승팩트 · 하락팩트를 모아 리포트 첫 질문 카드 앞에 끼운다. AI 0 · 새 수집 0.

    python experiments/cause_market.py --market us --out deploy-cards   # 만든 리포트 본문(report_body.html)에 카드를 끼우고 지난 거래일 파일을 deploy-cards/cause/us/ 에
    python experiments/cause_market.py --market kr --out deploy-home

켜는 곳 = 저장소 변수 CAUSE_MARKET=true. 꺼져 있으면 아무것도 읽지 않는다. 기록을 하나라도 못 받거나 오류가 나면 본문을 고치지 않는다 — 리포트는 카드 없이 그대로 나간다.
기록 = 상태 저장소 브랜치 BRANCHES(임시 폴더에 얕게 받음) + 이 실행이 방금 쓴 그날 기록(아직 브랜치에 없음 — overlay).
본문에는 그날 것만 싣는다. 지난 거래일은 날마다 파일 하나(day_file)로 gh-pages `cause/{시장}/{날짜}.json` 에 두고, 버튼을 누를 때 테마 스크립트(cause-records/cause_card.js)가 불러온다.
같은 부품으로 업종 · 종목 카드 목업(cause-records/mock_cause_card.py)도 그린다. 요인 줄 읽기 = cause_ledger, 시장 카드의 뉴스 줄 고르기 = cause_news_fit, 카드 틀 · 줄 = cause_card.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import tempfile

EXP = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(EXP, "daily-report"), os.path.join(EXP, "issue_store"), EXP):
    if _p not in sys.path:
        sys.path.append(_p)
import broker_names as BN  # noqa: E402
import cards as CD  # noqa: E402
import cause_ledger as LG  # noqa: E402
import cause_news_fit as NF  # noqa: E402
import design_kit as dk  # noqa: E402
import hypo_pages as H  # noqa: E402
import market_calendar as MC  # noqa: E402
import price_source as PS  # noqa: E402
import state_git  # noqa: E402
from cause_card import GRID, NAME, SIDES, card_answer, factor, kst, row, steps_line  # noqa: E402

PRICE_TALK = re.compile(r"급락|급등|폭락|폭등|약세|강세|특징주|종목NOW|신저가|신고가|붕괴|주가.{0,12}(하락|상승|반토막)|%대\s?[↓↑]|(하락|상승) (마감|출발)")   # 가격 그 자체를 말하는 글 — 원인이 아니라 결과라 뺀다
STOCK_TALK = re.compile(r"핫스탁|프리마켓|장 초반|코스피|코스닥|상승 출발|시총|(하락|상승)$")   # 업종 · 종목 카드에서 빼는 장 모습 · 지수 이야기

SEP = H.POP_SEP.replace(f"margin:{H.POP_SEP_GAP}px 0 {H.POP_SEP_BELOW}px", f"margin:{H.POP_SEP_BELOW}px 0")   # 두 묶음 사이 점선 — 위아래 여백 같게(증시 전망 팝업의 공용 값은 그대로)
GO = f'<span aria-hidden="true" style="flex:none;display:inline-flex;transform:rotate(-90deg);color:{dk.SUB};">{H.CHEV14}</span>'   # 누르면 설명 팝업이 뜨는 줄의 끝 화살표


def item(when, text, ext):
    """재료 한 줄 — 문장 + 나온 때 + 출처 라벨(뉴스 · 방송 · 발언 · 증권사 · 공시 · 경제 지표 · 수급 · 증시 데이터), 단계가 있으면 아래 한 줄."""
    tags = dk.pill_row("".join(dk.pill(x, "neutral", bare=True) for x in ext["src"]))
    tail = f'<span style="display:inline-block;white-space:nowrap;font-size:{dk.TINY};color:{dk.SUB};">{when.replace("-", ".")} {tags}</span>'
    li = H._pop_li(dk.esc(text) + '\u2060<span style="display:inline-block;width:8px;"></span><wbr>' + tail + (f'<span style="display:block;margin-top:4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{dk.esc(ext["note"])}</span>' if ext.get("note") else "") + (steps_line(ext["steps"]) if ext.get("steps") else ""), html=True)
    return f'<div data-news-pop="{dk.esc(ext["pid"])}" role="button" tabindex="0" style="display:flex;align-items:center;gap:8px;cursor:pointer;"><div style="flex:1;min-width:0;">{li}</div>{GO}</div>' if ext.get("pid") else li


def chg(v):
    return f'<span style="color:{dk.UP if v > 0 else dk.DOWN};font-weight:400;white-space:nowrap;">{dk.tri_span(v > 0, 16)}{abs(v):.2f}%</span>'


def usd(v):
    """달러 금액 → `630만 달러` · `1.2억 달러` · `50.5억 달러`."""
    if v >= 1e8:
        return f"{v / 1e8:,.1f}".rstrip("0").rstrip(".") + "억 달러"
    return f"{round(v / 1e4):,}만 달러"


def role_ko(role):
    """임원 거래 공시의 직함 → 최고경영자 · 최고재무책임자 · 이사 · 대주주 · 임원(그 밖)."""
    r = role.upper()
    for keys, word in ((("CEO", "CHIEF EXECUTIVE"), "최고경영자"), (("CFO", "CHIEF FINANCIAL"), "최고재무책임자"), (("이사",), "이사"), (("10% 보유자",), "대주주")):
        if any(k in r for k in keys):
            return word
    return "임원"


FORM4 = re.compile(r"^임원 거래 공시 · .+? \((.+?)\): (매수|매도) ([\d,]+)주 · 약 \$([\d.,]+)([KMB])")
ROLE_ORDER = ["최고경영자", "최고재무책임자", "대주주", "이사", "임원"]
GRADE = {"매수": 2, "보유": 1, "매도": 0}


def insider_text(rs):
    """같은 날 · 같은 쪽 임원 거래 공시들 → 한 문장(사람 수 · 주식 수 · 금액을 더함). 방향이 붙은 것 = 사전 계획에 없던 거래."""
    ms = [FORM4.match(r["text"]) for r in rs]
    ms = [m for m in ms if m]
    if not ms:
        return None
    side = ms[0].group(2)
    n = sum(int(m.group(3).replace(",", "")) for m in ms)
    amt = sum(float(m.group(4).replace(",", "")) * {"K": 1e3, "M": 1e6, "B": 1e9}[m.group(5)] for m in ms)
    roles = sorted({role_ko(m.group(1)) for m in ms}, key=ROLE_ORDER.index)
    who = roles[0] if len(ms) == 1 else f"{roles[0]} 등 {len(ms)}명" if len(roles) > 1 else f"{roles[0]} {len(ms)}명"
    return f"{who}, 사전 계획 없이 회사 주식 {n:,}주 {side} (약 {usd(amt)})"


def broker_text(r):
    """증권사 변경 한 줄 → `웰스파고, 목표가 250달러 → 200달러로 하향` · 등급이 바뀌면 `투자의견 보유 → 매수로 상향`. 증권사 이름 = 한글 이름표(broker_names)."""
    num = lambda v: f"{v:,.2f}".rstrip("0").rstrip(".")   # noqa: E731
    word = "상향" if r["dir"] == "▲" else "하향"
    g0, g1 = BN.grade_ko(r.get("grade_from")), BN.grade_ko(r.get("to"))
    parts = []
    if g0 and g1 and g0 != g1:
        parts.append(f"투자의견 {g0} → {g1}로 {'상향' if GRADE[g1] > GRADE[g0] else '하향'}")
    if r.get("pt") and r.get("pt_prior") and r["pt"] != r["pt_prior"]:
        parts.append(f"목표가 {num(r['pt_prior'])}달러 → {num(r['pt'])}달러로 {'상향' if r['pt'] > r['pt_prior'] else '하향'}")
    return f"{BN.ko(r['firm'])}, " + (" · ".join(parts) if parts else f"투자의견 {word}")


NEW_NOTES = re.compile(r"indenture|\bnotes\b|debt securities|public offering|underwriting agreement|underwritten offering|Officers’ Certificate|Junior", re.I)
NEW_LOAN = re.compile(r"credit agreement|loan agreement|facilit(?:y|ies)|commercial paper", re.I)
NOT_NEW = re.compile(r"\bAmend|\bExten|Commitment Increase|Increase Agreement|Assumption|guarantee agreement|Consent Solicitation", re.I)
CORP_TAIL = re.compile(r",? (?:Inc|Incorporated|Corp|Corporation|LLC|Ltd|Limited|LP|L\.P|plc|S\.A|N\.V|Holdings)\b\.?")


def filing_text(items):
    """8-K 원문 읽기 항목들(한 공시) → [(방향, 문장)]. 문장은 고정 틀 — 읽은 칸(종류 · 상대 · 쪽)만 쓴다.
    빚 계약은 새로 빌리거나 회사채를 낸 것만(만기 연장 · 조건 변경 · 보증 · 넘겨받은 빚은 새 빚이 아니라 싣지 않음). 전환사채가 있으면 같은 공시의 빚 · 주식 발행 줄은 같은 일이라 뺀다."""
    out, conv = [], any(x["doc"].get("use") == "전환사채" for x in items)
    for x in items:
        v, dr = x["doc"], x["dir"]
        if dr not in ("▲", "▼"):
            continue
        kind, agr = v.get("kind"), v.get("agreement") or ""
        who = CORP_TAIL.sub("", v.get("party") or "").strip()
        if v.get("use") == "전환사채":
            t = "전환사채(주식으로 바꿀 수 있는 회사채) 발행"
        elif kind == "합병 · 인수" and v.get("side") == "당하는 쪽":
            t = f"{who}에 인수되는 계약 체결" if who else "다른 회사에 인수되는 계약 체결"
        elif kind == "합병 · 인수":
            t = f"{who} 인수 " .lstrip() + ("추진 계약 체결" if "proposed acquisition" in agr else "계약 체결")
        elif kind == "자사주":
            t = "자사주 매입 계약 체결"
        elif conv:
            continue
        elif kind == "주식 발행":
            t = "새 주식 발행 계약 체결"
        elif kind == "빚" and not NOT_NEW.search(agr) and (NEW_NOTES.search(agr) or NEW_LOAN.search(agr)):
            t = "회사채 발행" if NEW_NOTES.search(agr) else "새 대출 계약 체결"
        elif v.get("ceo_leave"):
            t = "최고경영자 물러남"
        else:
            continue
        out.append((dr, t))
    return out


def won(v):
    """원 금액 → `2,738억 원` · `1조 2,345억 원` · `5,000만 원`(억 아래는 만 원까지)."""
    v = abs(float(v))
    jo, eok = int(v // 1e12), int(round(v % 1e12 / 1e8))
    if jo or eok:
        return " ".join(x for x in (f"{jo:,}조" if jo else "", f"{eok:,}억" if eok else "") if x) + " 원"
    return f"{int(round(v / 1e4)):,}만 원"


KR_FILING_NAME = [   # 공시 이름(껍데기를 벗긴 것)에 든 말 → 풀어 쓴 이름. 앞에서부터 처음 맞는 것
    ("단일판매ㆍ공급계약해지", "공급계약 해지"), ("단일판매ㆍ공급계약체결", "공급계약 체결"), ("단기차입금증가결정", "단기차입금 증가 결정"),
    ("주식소각결정", "주식 소각 결정"), ("자기주식취득결정", "자기주식 취득 결정"), ("자기주식처분결정", "자기주식 처분 결정"),
    ("자기주식취득결과보고서", "자기주식 취득을 마침"), ("자기주식처분결과보고서", "자기주식 처분을 마침"),
    ("자기주식취득신탁계약체결결정", "자기주식 취득 신탁계약 체결 결정"), ("자기주식취득신탁계약해지결정", "자기주식 취득 신탁계약 해지 결정"),
    ("유상증자결정", "유상증자 결정"), ("무상증자결정", "무상증자 결정"), ("전환사채권발행결정", "전환사채 발행 결정"), ("신주인수권부사채권발행결정", "신주인수권부사채 발행 결정"),
    ("교환사채권발행결정", "교환사채 발행 결정"), ("회사합병결정", "회사 합병 결정"), ("회사분할결정", "회사 분할 결정"), ("주식교환ㆍ이전결정", "주식 교환 · 이전 결정"),
    ("타법인주식및출자증권취득결정", "다른 회사 지분 취득 결정"), ("타법인주식및출자증권양수결정", "다른 회사 지분 양수 결정"), ("타법인주식및출자증권양도결정", "다른 회사 지분 양도 결정"),
    ("증권신고서(채무증권)", "회사채 발행 신고"), ("불성실공시법인지정예고", "불성실공시법인 지정 예고"), ("불성실공시법인지정", "불성실공시법인 지정"), ("청약결과", "증자 · 주식 관련 사채 청약 결과"), ("타법인주식및출자증권처분결정", "다른 회사 지분 처분 결정"), ("타인에대한채무보증결정", "채무보증 결정"),
    ("신규시설투자", "신규 시설 투자 결정"), ("유형자산취득결정", "유형자산 취득 결정"), ("유형자산처분결정", "유형자산 처분 결정"), ("현금ㆍ현물배당결정", "배당 결정"),
    ("소송등의제기", "소송이 제기됨"), ("소송등의판결ㆍ결정", "소송 판결 · 결정"), ("중대재해발생", "중대재해 발생"), ("영업정지", "영업 정지"), ("생산중단", "생산 중단"),
    ("횡령ㆍ배임", "횡령 · 배임 혐의 발생"), ("감자결정", "감자 결정"), ("최대주주변경", "최대주주 변경"), ("대표이사변경", "대표이사 변경"), ("금전대여결정", "금전 대여 결정"),
]
KR_HOLDER = [("최대주주등소유주식변동", "최대주주 쪽"), ("대량보유상황", "5% 이상 주주"), ("특정증권등소유상황", "임원 · 주요 주주")]
KR_WAY = {"주주배정증자": "주주배정", "일반공모증자": "일반공모", "제3자배정증자": "제3자배정", "주주우선공모증자": "주주우선공모", "주주배정후실권주일반공모증자": "주주배정 뒤 일반공모"}


def kr_filing_text(r):
    """한국 공시 줄(cause_ledger.kr_disclosures) → 독자 문장. 공시 이름을 풀어 쓰고 원문 읽기 · 계약 기록의 값(계약금액 · 매출 대비 · 정정 앞뒤 금액 · 매수 · 매도 건수 · 배정 방식 · 배당금 · 제목의 괄호 내용)이 있으면 넣는다.
    값이 없으면 풀어 쓴 이름만. 새 사실을 만들지 않는다 — 기록에 있는 칸만."""
    import html
    title = str(r.get("text") or "")
    fix = bool(re.match(r"\s*\[[^\]]*정정", title))
    t = re.sub(r"^(\s*\[[^\]]*\])+", "", title).strip()
    sub = "자회사 · " if re.search(r"\((?:자|종속)회사의 ?주요경영사항\)", t) else ""
    note = (re.search(r"\s\((.{6,})\)\s*$", t) or [None, ""])[1]   # 자유 문장 공시 제목 끝의 괄호 = 회사가 적은 내용
    name = t.replace(" ", "")
    name = m.group(1) if (m := re.match(r"주요사항보고서\((.*)\)", name)) else name   # 껍데기 이름을 벗긴다
    doc, deal = r.get("doc") or {}, r.get("deal") or {}
    num = lambda v: float(m.group().replace(",", "")) if (m := re.match(r"[\d,]{4,}(?:\.\d+)?", str(v or "").strip())) else None   # noqa: E731
    if "단일판매ㆍ공급계약체결" in name:
        b, a = doc.get("amount_before"), doc.get("amount_after")
        if fix and b and a and b != a:
            return f"{sub}공급계약 금액 정정: {won(b)} → {won(a)}"
        if fix:
            return f"{sub}공급계약 정정"
        amt, pct = num(deal.get("amount")), re.fullmatch(r"[\d.]+", str(deal.get("sales_pct") or "").strip())
        who = html.unescape(str(deal.get("party") or "")).strip(" -")
        head = f"{who}와 공급계약 체결" if who and len(who) <= 30 and who[-1] not in "과와" else "공급계약 체결"
        if who and head.startswith(who):
            head = f"{who}{'과' if (ord(who[-1]) - 0xAC00) % 28 and '가' <= who[-1] <= '힣' else '와'} 공급계약 체결"
        return sub + head + (f": 계약금액 {won(amt)}" + (f"(최근 매출의 {float(pct.group()):.1f}%)" if pct else "") if amt else "")
    who = next((w for k, w in KR_HOLDER if k in name), None)
    if who and (doc.get("buys") or doc.get("sells")) and not (doc.get("buys") and doc.get("sells")):
        return f"{who} 주식 매수 {doc['buys']}건" if doc.get("buys") else f"{who} 주식 매도 {doc['sells']}건"
    if "유상증자결정" in name and KR_WAY.get(doc.get("way")):
        return f"{sub}유상증자 결정({KR_WAY[doc['way']]})"
    if "현금ㆍ현물배당결정" in name and doc.get("dps") and doc.get("prev_dps"):
        return f"{sub}배당 결정: 1주에 {doc['dps']:,.0f}원(앞 배당 {doc['prev_dps']:,.0f}원)"
    if "중대재해발생" in name and (doc.get("dead") or doc.get("hurt")):
        return "중대재해 발생: " + " · ".join(x for x in (f"사망 {doc['dead']:.0f}명" if doc.get("dead") else "", f"부상 {doc['hurt']:.0f}명" if doc.get("hurt") else "") if x)
    if "채무보증결정" in name and doc.get("relation"):
        return f"{sub}{doc['relation']}에 대한 채무보증 결정"
    if doc.get("reader") and (note or doc.get("evidence")):   # 자유 문장 공시(투자판단 · 기타경영사항 · 판결) — 제목의 괄호 내용, 없으면 읽은 근거 문장
        return sub + (note or re.sub(r"^당사는 (?:아래와 같이 )?", "", html.unescape(doc["evidence"]).strip())[:90])
    plain = next((w for k, w in KR_FILING_NAME if k in name), None) or re.sub(r"\(.*", "", name).strip()
    if isinstance(doc.get("amount"), (int, float)) and doc["amount"] and plain.startswith(("신규 시설", "유형자산")):
        plain += f": {won(doc['amount'])}"
    return sub + plain + ("(정정 공시)" if fix else "")


def people_rows(rs, name, en, ko):
    """발언 줄 → 요인 줄. 싣는 것 = 방향이 있고 · 한국어 헤드라인이 있고 · 그 종목 이야기인 것(헤드라인에 회사 이름, 또는 붙은 종목이 하나이고 영어 제목에 회사 이름) · 주가를 말하는 글이 아닌 것.
    같은 사람 · 같은 날 · 같은 쪽은 가장 먼저 나온 한 줄."""
    out, seen = [], set()
    for r in sorted((r for r in rs if r["kind"] == "발언" and r["dir"]), key=lambda r: r["at"]):
        h = (r.get("headline_ko") or ko.get(r["url"], "")).replace("Nvidia", "엔비디아")
        if not h or "주가" in h or not (name in h or (r["n_sym"] == 1 and en.lower() in r["text"].lower())) or (r["speaker"], r["dir"]) in seen:
            continue
        seen.add((r["speaker"], r["dir"]))
        out.append(["up" if r["dir"] == "▲" else "down", kst(r["at"]), h, {"src": ["발언"]}])
    return out


EPS = re.compile(r"주당순이익 ([\d.\-]+) · 예상 ([\d.\-]+)")


def ledger_rows(sym, day, name, en, ko, rs=None):
    """재료 장부(cause_ledger)의 그 종목 · 그 거래일 줄 가운데 방향이 붙은 공시 · 증권사 · 발언 줄 → 카드 요인 줄 [방향, 나온 때, 문장, {src}].
    실적 = 판정 기록부의 예상 대비(나온 때는 그날 실적 공시 접수 시각) · 임원 거래 = 같은 쪽을 한 줄로 · 자유 문장 공시 = 기록의 한 줄 까닭 · 8-K 원문 읽기 항목 = filing_text ·
    증권사 = 목표가 · 등급 변경 · 발언 = people_rows."""
    rs = LG.rows(sym, day, day) if rs is None else rs
    side = {"▲": "up", "▼": "down"}
    out = []
    filed = min((r["at"] for r in rs if r["kind"] == "공시" and r.get("form") == "8-K" and "2.02" in r["text"]), default=None)
    for r in rs:
        if r["kind"] == "판정" and r["cause"] == "실적" and r["dir"] in side and EPS.search(r["how"] or ""):
            act, est = EPS.search(r["how"]).groups()
            tail = "를 넘음" if r["dir"] == "▲" else "에 못 미침"
            out.append([side[r["dir"]], kst(filed) if filed else day[5:], f"주당순이익 {act}달러, 시장 예상 {est}달러{tail}", {"src": ["공시"]}])
    for k in side:
        f4 = [r for r in rs if r["kind"] == "공시" and r.get("form") == "4" and r["dir"] == k]
        text = insider_text(f4)
        if text:
            out.append([side[k], kst(max(r["at"] for r in f4)), text, {"src": ["공시"]}])
    for r in rs:
        if r["kind"] == "공시" and r.get("form") != "4":
            out += [[side[x["dir"]], kst(r["at"]), x["how"], {"src": ["공시"]}] for x in r["dirs"] if x["item"] == "자유 문장" and x["dir"] in side]
            out += [[side[dr], kst(r["at"]), t, {"src": ["공시"]}] for dr, t in filing_text([x for x in r["dirs"] if x.get("doc")])]
        if r["kind"] == "증권사" and r["dir"] in side and not r.get("rec"):   # 등급 · 목표가 변경 줄만 — 이익 예상 · 한국 증권사 리포트 줄(rec)은 record_rows 가 만든다
            out.append([side[r["dir"]], kst(r["at"]), broker_text(r), {"src": ["증권사"]}])
    return out + people_rows(rs, name, en, ko)


NAME_MORE = {"TSM": "TSMC", "ASML": "ASML"}
# ---------------------------------------------------------------- 기록에서만 만드는 세 장(시장 · 업종 · 종목) — 재료 장부의 층 합친 줄(cause_ledger.layered)
VALUE_NAME = {"fred/hy_spread": "고수익 회사채와 국채의 금리 차이", "fred/ig_spread": "투자등급 회사채와 국채의 금리 차이", "fred/baa_10y": "Baa 등급 회사채와 10년 국채의 금리 차이",
              "fred/philly_mfg": "필라델피아 제조업지수", "fred/ny_mfg": "뉴욕 제조업지수", "fred/dallas_mfg": "댈러스 제조업지수", "fred/dallas_svc": "댈러스 서비스업지수",
              "fred/cfnai": "시카고 연준 전미활동지수", "macro/claims": "신규 실업수당 청구", "macro/claims_cont": "계속 실업수당 청구", "macro/cpi": "소비자물가지수", "macro/unemployment_rate": "실업률",
              "macro/us10y": "미국 10년 국채 금리", "macro/us2y": "미국 2년 국채 금리", "macro/fed_funds": "미국 기준금리",
              **{rec: name for rec, _, name in LG.KR_PRICE.values()}}
UNIT = {"fred/hy_spread": "%p", "fred/ig_spread": "%p", "fred/baa_10y": "%p", "macro/us10y": "%", "macro/us2y": "%", "macro/fed_funds": "%", "macro/unemployment_rate": "%", "macro/claims": "건", "macro/claims_cont": "건",
        "kr/usdkrw": "원", "kr/ktb3": "%", "kr/ktb10": "%"}
VAL_HEAD = "함께 바뀐 값"   # 시장 카드에서 상승 · 하락 어느 쪽으로도 정하지 못하는 값(금리 · 환율 · 실업수당 …)의 묶음 — 숫자만
BROKER_WORDS = tuple(sorted(set(BN.KO.values()) | {"JP모건", "시티", "씨티", "모건스탠리", "골드만삭스", "시포트", "웰스파고", "뱅크오브아메리카", "UBS", "바클레이즈", "도이체방크", "제프리스", "에버코어", "번스타인"}, key=len, reverse=True))
LABELS = ["공시", "뉴스", "방송", "발언", "증권사", "수급", "경제 지표", "증시 데이터", "실적"]
OPEN_N = 5
DATA_N = 2   # 펼친 OPEN_N 줄 가운데 데이터 줄(글 줄이 아닌 것) 몫 — 한 곳에서만 나오는 값 줄이 뉴스 줄에 밀려 `모두 보기` 안에만 남지 않게
LABEL_RANK = ["실적", "공시", "경제 지표", "수급", "증권사", "증시 데이터", "뉴스", "방송", "발언"]   # 라벨의 앞뒤(시안 · 상식 기준 — 가격으로 잰 힘이 아니다): 회사 · 나라가 낸 숫자와 문서 → 돈의 움직임 → 전문가 의견 → 시장 값 → 보도 · 말(뉴스 · 방송은 붙여 둔다). 데이터 줄의 차례 · 팝업 탭의 차례
TALK_KINDS = ("뉴스", "방송", "발언")   # 서로 다른 기록의 줄을 한 줄로 합치는 것은 글 줄끼리만 — 값 · 공시 · 증권사 줄은 합치지 않는다
GENERIC = {"AI", "반도체", "미국", "중국", "한국", "전망", "발표", "시장", "증시", "투자", "기업", "우려", "확대", "상승", "하락", "관련", "영향", "가능성", "분석", "글로벌", "경제", "성장", "실적", "주식", "업계", "기대", "강화", "지속", "내년", "올해", "정부", "트럼프"}   # 어느 일에나 나오는 낱말 — 같은 일인지 견줄 때 세지 않는다
LAYER_PILL = {"시장": "시장", "업종": "업종"}
KR_MARKET_TALK = re.compile(r"핫스탁|프리마켓|장 초반|상승 출발|하락 출발|시총|마감|개장|\d+선|시황|(하락|상승|반등|약세|강세|강보합|약보합)$")   # 한국 시장 카드 — 지수 이름은 대상 그 자체라 빼지 않고, 장 모습을 적은 줄만 뺀다


def _num(v):
    return f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"


def value_text(r, name):
    """값 줄(그날 값 · 돈의 흐름 · 종목 값 · 종목 판정) → 문장. 고정 틀 — 기록의 값만 끼운다. name = 그 줄의 대상 이름(다른 대상의 줄이면 앞에 붙인다)."""
    rec, now, prev = r.get("rec", ""), r.get("now"), r.get("prev")
    if rec.startswith("cftc/"):
        idx = {"cftc/sp500": "S&P 500", "cftc/nasdaq": "나스닥100"}[rec]
        if (now > 0) != (prev > 0):
            return f"헤지펀드, {idx} 선물을 {'순매도에서 순매수로' if now > 0 else '순매수에서 순매도로'} 전환"
        word, pct = ("순매수" if now > 0 else "순매도"), abs(now) / abs(prev) * 100 - 100
        return f"헤지펀드, {idx} 선물 {word}를 {abs(pct):.1f}% {'늘림' if pct > 0 else '줄임'}"
    if rec.startswith("flow/"):
        return f"{name} ETF({rec[5:]}), 최근 5거래일 자금이 {'순유출에서 순유입으로' if now > 0 else '순유입에서 순유출로'} 전환"
    if rec == "short" and "of" in r:
        return f"공매도 잔고, 값이 새로 나온 {name} {r['of']}종목 가운데 {now}종목에서 증가"
    if rec == "short":
        pct = now / prev * 100 - 100
        return f"{name} 공매도 잔고, 한 달 새 {abs(pct):.1f}% {'증가' if pct > 0 else '감소'}"
    if rec == "eps" and not isinstance(now, str):   # 한국 종목 판정의 이익 예상은 낱말 — 아래 판정 틀로
        pct = now / prev * 100 - 100
        return f"{name} 이익 예상 {abs(pct):.1f}% {'상향' if pct > 0 else '하향'}" if f"{abs(pct):.1f}" != "0.0" else None   # 0.0% 로 보이는 변화는 카드에 안 싣는다(기록에는 남음)
    if rec == "kr/foreign":
        return f"외국인, {r['where']}에서 {'순매도에서 순매수로' if now > 0 else '순매수에서 순매도로'} 전환"
    if rec == "kr/base_rate":
        return f"한국 기준금리 {_num(prev)}% → {_num(now)}%로 {'인상' if now > prev else '인하'}"
    if rec in LG.STATE_KEYS or rec in LG.KR_STATE_MORE:
        return f"{(r.get('card') or '').rstrip('?')}: {prev} → {now}"
    u = UNIT.get(rec, "")
    num = (lambda v: f"{v:.3f}") if rec.startswith("kr/ktb") else _num   # 국고채 금리는 소수 셋째 자리까지 — 두 자리면 달라진 날도 같아 보인다
    line = f"{VALUE_NAME.get(rec, rec)} {num(prev)}{u} → {num(now)}{u}"
    return line + (f"{'으로' if u in ('원', '건') else '로'} {'상승' if now > prev else '하락'}" if r.get("dir") else "")


def talk_only_row(r, key):
    """카드에 싣지 않는 뉴스 · 방송 줄인가 — 가격 그 자체 · 장 모습을 적은 글, 재료가 아닌 줄."""
    return bool(r.get("line") in ("B1", "N6", "재료 아님") or PRICE_TALK.search(r["text"]) or (KR_MARKET_TALK if key == "kr" else STOCK_TALK).search(r["text"]))


def record_rows(rs, key, name, en, ko, names, th=None):
    """한 거래일의 층 합친 장부 줄 → 카드 요인 줄 [방향(up · down · flat), 나온 때, 문장, {src, layer, n}].
    문장 = 기록의 일 이름 · 주제 이름 · 사실 줄 · 헤드라인 그대로, 값 줄은 고정 틀(value_text), 공시 · 증권사 변경은 ledger_rows 의 틀. 주가 이야기(가격 그 자체 줄 · 주가 낱말)는 뺀다.
    같은 쪽의 글 줄(뉴스 · 방송 · 발언)끼리 문장의 낱말이 둘 이상 겹치면(흔한 낱말 GENERIC 은 세지 않음) 한 줄로 합치고 출처 라벨을 나란히(가장 먼저 나온 것의 문장 · 때). flat = 제목들의 쪽이 갈린 뉴스 · 방향 규칙이 없는 값.
    차례 = 자기 층 먼저 → (며칠 잇기 답이 있으면) 여러 날 이어진 일 → 출처 라벨이 많은 것 → 보도한 곳이 많은 것 → 늦게 나온 것. 앞 OPEN_N 줄만 카드에 펼친다.
    th = 며칠 잇기 답(threads) — 같은 날 · 같은 쪽 · 같은 일의 글 줄을 한 줄로 합치고, 절차표 · 일정 단계가 없는 줄에 그 일의 단계를 붙인다."""
    side, cands, said = {"▲": "up", "▼": "down"}, [], set()
    own = lambda r: not r.get("layer")   # noqa: E731
    market = LG.target(key)["kind"] == "시장"
    who = lambda r: names.get(r.get("from") or r["sym"], r.get("from") or r["sym"])   # noqa: E731
    for r in rs:
        k, kind, lab = side.get(r["dir"]), r["kind"], [r["kind"]]
        text = None
        if kind in ("뉴스", "방송"):
            if not k and r.get("how") == "갈림":
                k = "flat"
            if talk_only_row(r, key):
                continue
            text, n = r["text"], len(r.get("outlets") or r.get("channels") or [])
            if kind == "방송" and any(w in text for w in BROKER_WORDS):
                lab = ["방송", "증권사"]
        elif kind == "발언":
            h = (r.get("headline_ko") or ko.get(r.get("url"), "")).replace("Nvidia", "엔비디아")
            if not h or "주가" in h or (r["speaker"], k) in said or (own(r) and LG.target(key)["kind"] == "종목" and not (name in h or (r["n_sym"] == 1 and en.lower() in r["text"].lower()))):
                continue
            said.add((r["speaker"], k))
            text, n = h, 1
        elif kind == "공시" and r.get("rec") == "kr":   # 한국 공시 = 공시 이름 그대로, 방향이 붙은 것만
            text, n = (r["text"] if own(r) else f"{who(r)} · {r['text']}") if k else None, 1
        elif kind == "증권사" and r.get("rec") in LG.KR_STATE_MORE:
            k, text, n = k or "flat", value_text(r, who(r)), 1
        elif kind == "증권사" and r.get("rec") == "eps":
            text, n = value_text(r, who(r)), 1
        elif kind == "증권사" and r.get("rec"):
            text, n = (f"{who(r)} · " if r.get("layer") in ("대형주", "소속 종목") else "") + r["text"].replace(" · ", ", ", 1), 1   # 딸린 종목의 줄은 어느 회사 이야기인지 이름을 앞에 적는다
        elif kind == "증권사":
            text, n = (broker_text(r) if own(r) else f"{who(r)} · {broker_text(r)}"), 1
        elif kind in ("수급", "경제 지표", "증시 데이터", "실적"):
            k, text, n = k or "flat", value_text(r, who(r) if r.get("rec") in ("short", "eps") else {"us": "S&P 500"}.get(r.get("from") or r["sym"], who(r))), 1
        if k and text:
            t = (th or {}).get(f'{r["day"]}|{text}') or {}   # AI 가 이은 일 — 같은 날 · 같은 쪽 · 같은 일은 한 줄로, 단계는 절차표 · 일정이 없을 때만
            cands.append({"k": k, "at": LG._utc(r["at"]), "when": kst(r["at"]), "text": text, "lab": lab, "own": own(r), "layer": r.get("layer"), "n": n, "val": k == "flat" and own(r) and market and kind in ("경제 지표", "증시 데이터"), "info": [r], "talk": kind in TALK_KINDS, "steps": r.get("steps") or t.get("steps"), "story": t.get("story"), "span": t.get("span") or 0})
    us_rs = [r for r in rs if r["kind"] in ("공시", "판정") and r.get("rec") != "kr"]
    for sym in dict.fromkeys(r.get("from") or r["sym"] for r in us_rs):   # 미국 공시 · 실적 = 종목마다 ledger_rows 의 틀
        mine = [r for r in us_rs if (r.get("from") or r["sym"]) == sym]
        layer = next((r.get("layer") for r in mine), None)
        for k, when, t, ext in ledger_rows(sym, None, names.get(sym, sym), "", {}, rs=mine):
            if "(약 0만 달러)" not in t:
                cands.append({"k": k, "at": when, "when": when, "text": t if not layer else f"{names.get(sym, sym)} · {t}", "lab": ext["src"], "own": not layer, "layer": layer, "n": 1, "talk": False, "info": []})
    groups = []
    for c in sorted(cands, key=lambda c: c["when"]):
        w = LG.words(c["text"], (name,)) - GENERIC
        g = next((g for g in groups if c["talk"] and g["talk"] and g["k"] == c["k"] and (len(w & g["w"]) >= 2 or (c.get("story") and c["story"] in g["stories"]))), None)
        if g is None:
            groups.append(g := {**c, "w": w, "lab": [], "stories": set(), "info": []})
        if c["own"] and not g["own"]:
            g["text"], g["when"] = c["text"], c["when"]   # 자기 층 줄이 위층 줄과 합쳐지면 자기 줄의 문장 · 때를 앞세운다 — 시장 · 업종 이야기의 문장이 그 대상의 재료로 읽히지 않게
        elif any(x.get("facts") for x in c["info"]) and not any(x.get("facts") for x in g["info"]) and (c["own"] or not g["own"]):
            g["text"] = c["text"]   # 사실 문장이 있는 사건의 이름을 앞세운다 — 누르면 뜨는 설명 글의 제목이 된다
        g["info"] = g["info"] + c["info"]
        g["stories"].add(c.get("story"))
        g["span"] = max(g.get("span") or 0, c.get("span") or 0)
        g["lab"] = [x for x in LABELS if x in g["lab"] + c["lab"]]
        g["own"], g["n"] = g["own"] or c["own"], g["n"] + (c["n"] if g is not c else 0)
        if c.get("steps") and len(c["steps"]) >= len(g.get("steps") or []):   # 합친 줄의 단계 = 가장 멀리 간 것
            g["steps"] = c["steps"]
    groups.sort(key=lambda g: (not g["own"], -(g.get("span") or 0) if th and (g.get("span") or 0) > 1 else 0, -len(g["lab"]), -g["n"], g["when"]), reverse=False)
    return [[g["k"], g["when"], g["text"], {"src": g["lab"] + ([LAYER_PILL[g["layer"]]] if not g["own"] and g["layer"] in LAYER_PILL else []), "n": g["n"], "own": g["own"], "val": bool(g.get("val")), "info": g["info"], "note": next((t for x in g["info"] if x["kind"] not in TALK_KINDS and (t := value_note(x))), ""), **({"steps": g["steps"]} if g.get("steps") else {})}] for g in groups]


def record_days(key, sym, d0, d1, name, en, down=False, ko=None, th=None, closes=None, steps_from=None):
    """기록에서만 만드는 카드의 날 목록(최신 먼저) — key = 장부의 대상 열쇠(us · 업종 코드 · 종목), sym = 등락을 읽는 야후 기호.
    steps_from = 날짜 — 주면 그날부터의 미국 글 줄로 법안의 앞 단계까지 센다(cause_ledger.with_steps 의 back, 카드는 주지 않는다).
    ko = {기사 주소: 한국어 헤드라인}(기록에 그 칸이 생기기 전 발언 줄용) · th = 며칠 잇기 답 — 둘 다 목업만 준다. closes = {날짜: 종가}(종목 페이지를 만든 일봉) — 주면 등락을 그것으로 셈해 페이지의 등락과 같게 한다."""
    import pandas as pd
    import yfinance as yf
    mk = LG.market_of(key)
    if closes:
        px = pd.Series({pd.Timestamp(d): float(v) for d, v in closes.items() if v})
    else:
        px = yf.download(sym, start=MC.add_sessions(mk, d0, -3), end=(dt.date.fromisoformat(d1) + dt.timedelta(days=3)).isoformat(), progress=False, auto_adjust=False)["Close"].squeeze()
    d, first = MC.on_or_before(mk, d1), px.index[0].strftime("%Y-%m-%d")
    while d > first:   # 야후 일봉에 빠진 장날은 예비 출처 종가로 — 비워 두면 그날과 다음 날 등락이 틀어진다
        if (pd.Timestamp(d) not in px.index or pd.isna(px.loc[pd.Timestamp(d)])) and (v := PS.close_on(sym, d)):
            px.loc[pd.Timestamp(d)] = v
        d = MC.prev_session(mk, d)
    ret = (px.sort_index().pct_change() * 100).round(2)
    us = json.load(open(os.path.join(EXP, "ref", "quick_ref.json"), encoding="utf-8"))[mk]
    names = {**{s: v.get("ko") or s for s, v in us.items()}, **NAME_MORE, "us": "S&P 500", "kr": "코스피", **{k: LG.target(k)["names"][0] for k in LG.sector_of(key)[:1]}, key: name}
    rs = LG.with_facts(LG.with_steps(LG.layered(key, d0, d1, down=down), back=steps_from))
    if LG.target(key)["kind"] == "시장":
        rs = NF.pick(rs, key, lambda r: talk_only_row(r, key) or not (r["dir"] or r.get("how") == "갈림"))
    days, d = [], MC.on_or_before(mk, d1)
    while d >= d0:
        lab = dt.date.fromisoformat(d) + dt.timedelta(days=1 if mk == "us" else 0)   # 미국 거래일은 한국 날짜로 다음 날 새벽 마감
        days.append({"day": d, "label": f"{lab.month}.{lab.day:02d}", "ret": float(v) if (v := ret.get(pd.Timestamp(d))) == v and v is not None else None, "rows": record_rows([r for r in rs if r["day"] == d], key, name, en, ko or {}, names, th), "fold": True})
        d = MC.prev_session(mk, d)
    if key == "us":
        for r in (r for x in days for r in x["rows"]):
            r[3]["core"] = any(NF.us_core(x) for x in r[3]["info"])
    return days


def _labs(r):
    return [x for x in LABEL_RANK if x in r[3]["src"]]


def by_label(rs):
    """한 쪽의 줄 차례 — 데이터 줄(글 라벨 뉴스 · 방송 · 발언이 없는 줄)은 자기 층 먼저 → LABEL_RANK 차례, 글 줄은 사실 문장이 있는 것 먼저 → record_rows 의 차례.
    앞 OPEN_N 줄 = 데이터 줄 DATA_N + 글 줄(한쪽이 모자라면 다른 쪽으로 채움), 데이터 줄이 앞. 나머지도 데이터 줄 → 글 줄."""
    data = sorted((r for r in rs if not set(r[3]["src"]) & set(TALK_KINDS)), key=lambda r: (not r[3].get("own", True), LABEL_RANK.index(_labs(r)[0]) if _labs(r) else 99))
    talk = sorted((r for r in rs if set(r[3]["src"]) & set(TALK_KINDS)), key=lambda r: (not r[3].get("core"), not said_of(r)))   # 미국 시장 카드는 시장 전체의 재료(core) 먼저, 사실 문장이 있는 줄(누르면 설명 글) 먼저, 그 안은 record_rows 차례
    nd = min(len(data), max(DATA_N, OPEN_N - len(talk)))
    nt = min(len(talk), OPEN_N - nd)
    return data[:nd] + talk[:nt] + data[nd:] + talk[nt:]


POP_BODY_TOP = 12   # 테마 팝업 본문(.rt-pop-body)의 위 안쪽 여백 — 탭 줄 흰 바탕이 이 여백까지 덮어야 스크롤한 글이 탭 위로 비치지 않는다


def pop_tabs(rs):
    """팝업 맨 위 라벨 탭 — 그 쪽 줄에 있는 라벨(LABEL_RANK 차례 · 건수), `전체` 탭은 없고 처음엔 첫 라벨이 골라져 있다. 뉴스 탭 분야 칩과 같은 꼴(하나로 이은 둥근 박스 · 선택 = 굵은 검정 + 1px 검정 외곽선). 라벨이 하나뿐이면 탭 없음.
    여러 라벨이 붙은 줄은 그 라벨 탭마다 나온다. 누르기 = cause_card.js."""
    tabs = [(x, n) for x in LABEL_RANK if (n := sum(x in r[3]["src"] for r in rs))]
    if len(tabs) < 2:
        return ""
    last = len(tabs) - 1
    css = lambda i: (f"flex:1 0 auto;padding:6px 14px;margin:0;background:#fff;font:inherit;font-size:{dk.TINY};line-height:{dk.LH_TINY};cursor:pointer;white-space:nowrap;"   # noqa: E731
                     f"border:1px solid #E2E8F0;{'border-left:0;' if i else ''}border-radius:{'7px' if i == 0 else '0'} {'7px' if i == last else '0'} {'7px' if i == last else '0'} {'7px' if i == 0 else '0'};"
                     + ("color:#111;font-weight:700;box-shadow:inset 0 0 0 1px #111;" if i == 0 else "color:#333;font-weight:400;"))
    return (f'<div data-cause-tabs="1" style="position:sticky;top:-{POP_BODY_TOP}px;z-index:1;display:flex;overflow-x:auto;margin:-{POP_BODY_TOP}px 0 0;padding:{POP_BODY_TOP}px 0 {dk.POP_ITEM_GAP}px;background:#fff;-webkit-overflow-scrolling:touch;scrollbar-width:none;">'
            + "".join(f'<button type="button" data-cause-tab="{dk.esc(x)}" aria-pressed="{"true" if i == 0 else "false"}" style="{css(i)}">{dk.esc(x)} <span style="color:{dk.SUB};font-weight:400;">{n}</span></button>' for i, (x, n) in enumerate(tabs)) + "</div>")


def more_pop(key, d, k, rs, title, theme):
    """접어 둔 요인 줄 — `상승팩트 n건 모두 보기` 버튼(카드 안 접기 버튼과 같은 꼴 · 오른쪽 화살표), 누르면 팝업에 그 쪽 요인 전부.
    팝업 제목 = 방향 아이콘 + 그 쪽 색 글씨(`상승팩트` · `하락팩트`), 날짜는 닫기 버튼 앞 작은 글씨 — 제목 꼴 · 날짜는 cause_card.js 가 얹는다(테마 팝업은 제목을 글자로만 받는다)."""
    pid = dk.news_pop_id("cause", f'{key}-{d["day"]}-{k}')
    chev = f'<span aria-hidden="true" style="flex:none;display:inline-flex;transform:rotate(-90deg);">{H.CHEV14}</span>'
    head = f'<span style="display:inline-flex;align-items:center;gap:6px;color:{dk.UP if k == "up" else dk.DOWN};">{H.pop_icon(k)}{dk.esc(title)}</span>'
    tabs = pop_tabs(rs)
    first = next(x for x in LABEL_RANK if any(x in r[3]["src"] for r in rs)) if tabs else None
    lis = "".join(f'<div data-labs="|{"|".join(_labs(r))}|"{" hidden" if first and first not in r[3]["src"] else ""}>{H.art_gap(item(r[1], r[2], r[3]), 1)}</div>' for r in rs)
    body = f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(title)}" data-pop-head="{html.escape(head, quote=True)}" data-pop-date="{dk.esc(d["label"])}" hidden>{tabs}{lis}</div>'
    return (f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="cursor:pointer;padding-top:{CD.MORE_GAP_TOP}px;">'
            f'<span style="{dk.emph_more_style(theme)}border-color:{(col := dk.UP if k == "up" else dk.DOWN)};color:{col};"><span>{dk.esc(title)} {len(rs)}건 모두 보기</span>{chev}</span>{body}</div>')   # 외곽선 · 글자 · 화살표 = 그 쪽 색


def side_tabs(up, down, n_up, n_down):
    """상승팩트 · 하락팩트를 나란한 두 탭으로 — 콘텐츠 탭 꼴(높이 44 · 글자 15 · 테두리 1.5), 고른 탭 = 그 쪽 색 굵은 글자 + 그 쪽 색 외곽선. 처음엔 상승팩트, 상승이 0건이고 하락이 있으면 하락팩트. 누르기 = cause_card.js."""
    first = "down" if n_down and not n_up else "up"
    hide = {k: "" if k == first else " hidden" for k, _ in SIDES}

    def btn(k, name, n, i):
        col, on = dk.UP if k == "up" else dk.DOWN, k == first
        return (f'<button type="button" data-cause-side="{k}" data-col="{col}" aria-pressed="{"true" if on else "false"}" style="flex:1 1 0;display:flex;align-items:center;justify-content:center;gap:6px;height:44px;margin:0;padding:0 8px;box-sizing:border-box;'
                f'background:#fff;border:1.5px solid {col if on else "#E2E8F0"};border-radius:{"8px 0 0 8px" if i == 0 else "0 8px 8px 0"};font:inherit;font-size:15px;line-height:22px;font-weight:{700 if on else 400};color:{col if on else "#333"};cursor:pointer;white-space:nowrap;">'
                f'{H.pop_icon(k)}{name} {n}</button>')
    return (f'<div data-cause-sides="1"><div style="display:flex;margin:12px 0;">{btn("up", SIDES[0][1], n_up, 0)}{btn("down", SIDES[1][1], n_down, 1)}</div>'
            f'<div data-side="up"{hide["up"]}>{up}</div><div data-side="down"{hide["down"]}>{down}</div></div>')


def none_row():
    return row(f'<span style="display:block;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};color:{dk.SUB};">찾은 팩트 없음</span>', "")


def factor_go(r, line):
    """카드 안 요인 줄 — 설명 팝업이 있으면 줄 전체가 눌리고 끝에 화살표."""
    pid = r[3].get("pid")
    return f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="cursor:pointer;">{factor(r, line, GO)}</div>' if pid else factor(r, line)


def factor_fold(key, d, line, theme):
    """기록에서 만든 날의 요인 묶음 — 상승 · 하락 두 탭, 쪽마다 앞 OPEN_N 줄만 펼치고 나머지는 팝업(more_pop). 방향이 갈린 글 줄은 싣지 않고, 시장 카드의 방향 없는 값은 탭 아래 VAL_HEAD 묶음에 숫자만."""
    side, n = {}, {}
    for k, name in SIDES:
        rs = by_label([r for r in d["rows"] if r[0] == k])
        n[k] = len(rs)
        side[k] = "".join(factor_go(r, line if i else "") for i, r in enumerate(rs[:OPEN_N])) or none_row()
        if len(rs) > OPEN_N:
            side[k] += more_pop(key, d, k, rs, name, theme)
    out = side_tabs(side["up"], side["down"], n["up"], n["down"])
    vals = [r for r in d["rows"] if r[3].get("val")]
    if vals:
        out += (f'<span style="display:block;padding:{CD.FLAT_PAD}px 0;margin-top:{CD.ROW_GROUP_GAP}px;font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:#111;">{VAL_HEAD}</span>'
                + "".join(factor_go(r, line) for r in vals))
    return out


def day_tabs(rows):
    """지난 날 팝업 글 — 카드와 같은 두 탭 + 방향 없는 값."""
    lis = lambda rs: "".join(H.art_gap(item(r[1], r[2], r[3]), i) for i, r in enumerate(rs))   # noqa: E731
    by = {k: by_label([r for r in rows if r[0] == k]) for k, _ in SIDES}
    out = side_tabs(lis(by["up"]) or none_row(), lis(by["down"]) or none_row(), len(by["up"]), len(by["down"]))
    vals = [r for r in rows if r[3].get("val")]
    return out + (SEP + f'<span style="display:block;font-size:{dk.BODY};line-height:{dk.POP_LH}px;font-weight:700;color:#111;">{VAL_HEAD}</span>' + lis(vals) if vals else "")


# 값 줄 아래 작은 글씨 — 이름만으로 뜻을 알기 어려운 값의 풀이. 이름이나 문장이 스스로 말하는 값(순매수 · ETF 자금)은 없음.
SPREAD = "회사에 돈을 빌려줄 때 더 받는 이자"
SURVEY = "0보다 크면 경기가 좋아졌다고 답한 기업이 더 많음"
VALUE_NOTE = {
    "short": "주식을 빌려서 판 뒤 아직 갚지 않은 수량", "eps": "증권사들이 예상한 올해 주당순이익의 평균",
    "kr/ktb3": "한국 정부가 3년 동안 빌리는 돈의 금리", "kr/ktb10": "한국 정부가 10년 동안 빌리는 돈의 금리",
    "macro/us10y": "미국 정부가 10년 동안 빌리는 돈의 금리", "macro/us2y": "미국 정부가 2년 동안 빌리는 돈의 금리",
    "macro/claims_cont": "실업수당을 이어서 신청한 건수",
    "fred/hy_spread": SPREAD, "fred/ig_spread": SPREAD, "fred/baa_10y": SPREAD,
    "fred/philly_mfg": SURVEY, "fred/ny_mfg": SURVEY, "fred/dallas_mfg": SURVEY, "fred/dallas_svc": SURVEY,
}


def value_note(r):
    """값 줄 아래 작은 글씨 한 줄 — 뜻 · 평소 하루 변화의 몇 배인지(평소를 셈한 값만). 붙일 것이 없으면 ""."""
    if isinstance(r.get("now"), str):   # 판정이 바뀐 줄은 문장에 다 있다
        return ""
    why = "환율이 오르면 반도체 수출 대금을 원화로 바꾼 금액이 늘어남" if r.get("rec") == "kr/usdkrw" and r.get("dir") and "KR:SMH" in (r.get("sym"), r.get("from")) else ""   # 환율이 왜 그 쪽 요인인지 — 문장만으로는 모른다
    return " · ".join(x for x in (VALUE_NOTE.get(r.get("rec") or "") or why, f"평소 하루 변화의 {abs(r['now'] - r['prev']) / r['usual']:.0f}배" if r.get("usual") else "") if x)


def said_of(r):
    """요인 줄의 사실 문장 [(글, 출처)] — 기사 사건 기록의 문장(cause_ledger.with_facts), 없으면 미국 기사 분류가 적은 사실 줄 · 자세한 줄. 없으면 빈 것."""
    info = r[3].get("info") or []
    said = list(dict.fromkeys(tuple(f) for x in info for f in x.get("facts") or []))
    return said or [(t, "") for t in dict.fromkeys(t for x in info for q in x.get("parts") or [] if q.get("more") for t in (q["text"], q["more"])) if t != r[2]]


STEP_ROW_N = 3   # 가로로 놓는 단계 수 — 넷부터는 폰에서 칸이 좁아 세로로
STEP_SVG = '<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:block;"><path d="{}"/></svg>'


def step_cards(steps, head):
    """설명 팝업의 단계 — 단계마다 카드 한 장(날짜 위 · 이름 아래), 사이는 화살표. 셋까지 가로(→), 넷부터 세로(↓).
    지난 단계 = 회색 면 · 이번 단계 = 흰 면에 진한 테두리 · 아직 안 온 단계 = 점선 테두리에 `다음 일정`(날짜 있음) · `다음 절차`(날짜 없음)."""
    nxt = lambda s: s[2] == 2 or not s[1]   # noqa: E731
    word = lambda s: "다음 일정" if s[1] else "다음 절차"   # noqa: E731
    solo, wide = all(nxt(s) for s in steps), len(steps) <= STEP_ROW_N   # solo = 지난 단계 없이 앞으로의 일정만 — 소제목이 그 이름
    cards = []
    for s in steps:
        on = s[2] == 1 and not nxt(s)
        box = "background:#fff;border:1px dashed #94A3B8;" if nxt(s) else "background:#fff;border:1px solid #475569;" if on else "background:#F8FAFC;border:1px solid #E2E8F0;"
        when = f"{word(s)} {s[1]}".strip() if nxt(s) and not solo else s[1]
        name = " ".join(f'<span style="white-space:nowrap;">{dk.esc(w)}</span>' for w in s[0].split())   # 좁은 칸에서 낱말 가운데 줄바꿈 없음
        cards.append(f'<span data-cause-step style="display:block;{"flex:1 1 0;" if wide else ""}min-width:0;box-sizing:border-box;padding:10px 6px;border-radius:10px;text-align:center;{box}">'
                     + (f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{dk.esc(when)}</span>' if when else "")
                     + f'<span style="display:block;margin-top:4px;font-size:17px;line-height:24px;color:{"#111;font-weight:700" if on else "#333"};">{name}</span></span>')
    arrow = f'<span aria-hidden="true" style="flex:none;display:flex;align-items:center;justify-content:center;{"" if wide else "margin:5px 0;"}color:#94A3B8;">{STEP_SVG.format("M2 8h12M9 3l5 5-5 5" if wide else "M8 2v12M3 9l5 5 5-5")}</span>'
    return head(word(steps[0]) if solo else "이어진 과정") + f'<span style="display:{"flex;align-items:stretch;gap:4px" if wide else "block"};margin:14px 0 {dk.POP_ITEM_GAP}px;">{arrow.join(cards)}</span>'


def explain_pop(d, k, r):
    """요인 한 줄의 설명 팝업 글 — 기록에 있는 것만(AI 0): 사실 문장 → 이어진 과정 → 같은 일을 다룬 기사 · 방송 줄(누르면 원문). 카드에 없는 내용이 없으면 ""."""
    _, when, text, ext = r
    head = lambda t: SEP + f'<span style="display:block;font-size:15px;line-height:22px;font-weight:700;color:#111;">{t}</span>'   # noqa: E731
    out, seen = "", {text}
    said = said_of(r)
    lis, n_lis, more_any = "", 0, False
    for x in [] if said else sorted((dict(q, kind=x["kind"]) for x in ext["info"] for q in x.get("parts") or [{"at": x["at"], "text": x.get("headline_ko") or "", "url": x.get("url")}] if x["kind"] in TALK_KINDS), key=lambda q: LG._utc(q["at"])):
        t, more = x["text"], x.get("more") or ""
        if not re.search("[가-힣]", t) or (t in seen and not more and not x.get("url")) or (t, x.get("url")) in seen:
            continue
        seen.add((t, x.get("url")))
        n_lis, more_any = n_lis + 1, more_any or bool(more and more != t)
        tag = f'<a href="{dk.esc(x["url"])}" target="_blank" rel="noopener" data-trhelp="skip" style="color:{dk.SUB};text-decoration:underline;text-underline-offset:3px;">원문</a>' if x.get("url") else ""
        lis += H.art_gap(H._pop_li(dk.esc(t) + (f'<span style="display:block;color:{dk.SUB};">{dk.esc(more)}</span>' if more and more != t else "")
                                   + f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{kst(x["at"]).replace("-", ".")} {dk.pill(x["kind"], "neutral", bare=True)} {tag}</span>', html=True), 1 if lis else 0)
    if n_lis > 1 or more_any:   # 기사 한 건의 제목과 원문 링크뿐이면 카드 문장과 같은 내용이라 싣지 않는다
        out += head("이 일을 다룬 소식") + lis
    if said:   # 사실 문장이 있는 사건 — 종목 페이지 뉴스 팝업과 같은 글(문장 + 작은 회색 출처)
        body = dk.formal(dk.news_pop_body("x", text, said))   # 문장 끝 = 합니다체(종목 페이지와 같은 공용 바꾸기)
        out = body[body.index(">") + 1:-len("</div>")] + out
    if not out:   # 카드 줄에 이미 있는 것(값 · 목표가 · 단계)뿐이면 팝업을 달지 않는다
        return ""
    if ext.get("steps"):
        steps = step_cards(ext["steps"], head)
        out = out + steps if said else steps + out
    tags = dk.pill_row("".join(dk.pill(x, "neutral", bare=True) for x in ext["src"]))
    return f'<span style="display:flex;flex-wrap:wrap;align-items:center;margin:4px 0 12px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};"><span>{when.replace("-", ".")} {tags}</span></span>' + out


def explain_bodies(key, days):
    """날마다 요인 줄의 설명 팝업을 만들고 줄에 팝업 번호(pid)를 단다 → 숨긴 글 모음(카드 뒤에 한 번만). 목록 팝업 · 지난 날 팝업의 줄도 같은 글을 연다."""
    out = ""
    for d in days:
        for i, r in enumerate(d["rows"]):
            if (r[0] == "flat" and not r[3].get("val")) or not (body := explain_pop(d, r[0], r)):
                continue
            r[3]["pid"] = pid = dk.news_pop_id("cause-why", f'{key}-{d["day"]}-{i}')
            out += f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(r[2])}" hidden>{body}</div>'   # 팝업 제목 = 요인 문장(뉴스 팝업과 같은 꼴)
    return out


WEEK_N = 5   # 지난 기간 버튼이 한 번에 여는 거래일 수
PAST_H = 40   # 지난 기간 버튼 높이


def file_ver(files):
    """지난 거래일 파일 주소에 붙일 글 `발행 시각(한국 시간)-내용 지문` — 다시 발행하면 독자 브라우저가 파일을 새로 받는다. 게시 비교(publish_pages._digest)는 시각만 빼고 보므로 내용이 같으면 다시 쓰지 않는다."""
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    return f'{now:%Y%m%d%H%M}-{hashlib.sha1("".join(files[d] for d in sorted(files)).encode("utf-8")).hexdigest()[:8]}'


def past_fold(key, past, line, theme, src="", ver=""):
    """지난 거래일 — 버튼 하나가 누를 때마다 한 주(WEEK_N 거래일)씩 더 연다: `지난 1주일 전 거래일 보기` → `지난 2주일 전 거래일 보기` → `접기`. 앞 아이콘 = 공용 시계(타임라인과 같은 그림). 누르기 = cause_card.js.
    src = 날마다의 파일(day_file)이 있는 자리(`us/`) — 주면 줄을 싣지 않고 날짜만 적어 두며, 누를 때 cause_card.js 가 불러와 채운다. 없으면 줄을 그대로 싣는다. ver = 파일 주소에 붙일 글(file_ver)."""
    weeks = [past[i:i + WEEK_N] for i in range(0, len(past), WEEK_N)]
    days_of = lambda w: f' data-days="{",".join(d["day"] for d in w)}"' if src else ""   # noqa: E731
    out = "".join(f'<div data-past="{i}"{days_of(w)} hidden><div style="margin-top:{CD.ROW_GROUP_GAP}px;padding:{CD.FLAT_PAD}px 0;font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:#111;">지난 {i}주일</div>'
                  + ("" if src else "".join(day_row(key, d, line) for d in w)) + "</div>" for i, w in enumerate(weeks, 1))
    at = f' data-cause-src="{dk.esc(src)}" data-cause-ver="{dk.esc(ver)}"' if src else ""
    icon = f'<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;margin-right:2px;">{dk.ICON_GLYPHS["clock"]}</svg>'
    style = dk.emph_more_style(theme).replace(f"height:{dk.FOLD_BOX}px", f"height:{PAST_H}px")
    return (f'<div data-cause-weeks="{len(weeks)}"{at}>{out}<div style="padding-top:{CD.MORE_GAP_TOP}px;"><button type="button" data-cause-past="0" style="{style}font-family:inherit;margin:0;padding:0;cursor:pointer;">'
            f'{icon}<span data-past-label="1">지난 1주일 전 거래일 보기</span><span data-past-chev="1" aria-hidden="true" style="display:inline-flex;">{H.CHEV14}</span></button></div></div>')


def side_groups(rows, first_top=False):
    """상승 재료 · 하락 재료 두 묶음 — 증시 전망 팝업과 같은 소제목 · 줄 · 점선."""
    out = ""
    for k, name in SIDES:
        rs = sorted((r for r in rows if r[0] == k), key=lambda r: r[1])
        out += H.pop_group_head(name, k, first=not out).replace(H.POP_SEP, SEP)
        out += "".join(H.art_gap(item(when, t, ext), i) for i, (_, when, t, ext) in enumerate(rs)) if rs else (
            f'<span style="display:block;margin:{dk.POP_ITEM_GAP}px 0;font-size:{dk.NAME};line-height:{dk.LH_CARD};color:{dk.SUB};">찾은 팩트 없음</span>')
    return out


def day_row(key, d, line):
    """지난 날 한 줄 — 날짜 · 등락, 아래 방향마다 가장 늦게 나온 요인 한 줄. 누르면 그날 요인 팝업."""
    pid = dk.news_pop_id("cause", f'{key}-{d["day"]}')
    lines = ""
    for k, name in SIDES:
        rs = sorted((r for r in d["rows"] if r[0] == k), key=lambda r: r[1])
        if rs:
            lines += f'<span style="display:flex;align-items:center;min-width:0;margin-top:4px;">{H._side_pill(name[:2], k)}{H._one_line(dk.esc(rs[-1][2]), grow=False, color=H.TL_WHY_INK)}</span>'
    chev = f'<span aria-hidden="true" style="flex:none;display:inline-flex;margin-left:4px;transform:rotate(-90deg);color:#333;">{H.CHEV14}</span>'
    head = (f'<span style="display:flex;justify-content:space-between;align-items:center;gap:12px;font-size:{CD.FLAT_FS}px;line-height:{CD.FLAT_LH}px;color:#111;">'
            f'<span style="white-space:nowrap;">{dk.esc(d["label"])} {chg(d["ret"]) if d["ret"] is not None else ""}</span>'
            f'{chev}</span>')
    body = f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(d["label"])} 상승 · 하락팩트" hidden>{day_tabs(d["rows"]) if d.get("fold") else side_groups(d["rows"])}</div>'
    return f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="cursor:pointer;padding:{CD.FLAT_PAD}px 0;border-top:1px solid {line};">{head}{lines}{body}</div>'


def market_card(key, days, src="", ver=""):
    """날 목록(record_days) → 카드 html. src 를 주면 지난 거래일은 파일에서(past_fold), 없으면 안에 다 싣는다. 설명 팝업 글은 카드 뒤에."""
    t, past = days[0], days[1:]
    ans, theme, col = card_answer(t)
    line = CD.line_col(theme)
    why = explain_bodies(key, days[:1] if src else days)   # 줄을 그리기 앞에 — 팝업 번호를 줄에 단다
    body = factor_fold(key, t, line, theme)
    if past:
        body = f'<span data-qmore-end="1" style="display:block;">{body}{past_fold(key, past, line, theme, src, ver)}</span>'
    return CD.end_fix(CD.question_card(NAME, ans, theme, col, [(body, "html")])).replace('<div style="', '<div data-cause-card="1" style="', 1) + why


STYLE = re.compile(r'style="([^"]*)"')


def day_file(key, d):
    """지난 거래일 하루 → 파일 글 {"s": [스타일 글 …], "h": html, "f": [[up|down, 나온 때, 글, 라벨] …]}. 같은 스타일이 줄마다 되풀이돼 번호(`¤n¤`)로 줄인다 — 푸는 곳 = cause_card.js.
    f = 전망 글쓰기의 이유 줄(my-forecast/why_rows.py)이 읽는다."""
    why = explain_bodies(key, [d])
    h, css = day_row(key, d, CD.line_col("neutral")) + why, {}
    if "¤" in h:
        h = h.replace("¤", "")
    h = STYLE.sub(lambda m: f"¤{css.setdefault(m.group(1), len(css))}¤", h)
    f = [[k, when, t, ext["src"][0]] for k, when, t, ext in d["rows"] if k in ("up", "down") and ext.get("src")]
    return json.dumps({"s": list(css), "h": h, "f": f}, ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------- 발행
PAST_N = 10   # 지난 거래일 수 — 두 주
BRANCHES = ("cause-records", "broker-reports", "kr-facts", "media-state", "news-records", "quick-records", "nvda-state", "radar-state", "report-state", "kr-state")
MARKETS = {   # 시장 → (야후 기호, 이름, 리포트 폴더의 결과 자리, 날짜 파일 · 칸, 이 실행이 방금 쓴 기록 = (브랜치, 폴더들))
    "us": ("^GSPC", "S&P 500", "daily-report/output", ("analysis.json", "as_of"), ("report-state", ("experiments/daily-report/output/state/history", "experiments/daily-report/output/state/records"))),
    "kr": ("^KS11", "코스피", "kr-market-report/output", ("meta.json", "day"), ("kr-state", ("experiments/kr-stocks/data/records",))),
}


def _run(args, **kw):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        raise RuntimeError(f"{' '.join(args[:6])}: {r.stderr.strip()[:200]}")
    return r.stdout.strip()


def fetch_records(tmp):
    """기록 브랜치를 임시 저장소에 얕게 받는다 — 리포트 실행의 저장소를 얕은 이력으로 바꾸지 않으려고 따로 둔다. 하나라도 못 받으면 오류(반쪽 카드를 내지 않는다)."""
    main = state_git.ROOT
    ssh = subprocess.run(["git", "-C", main, "config", "core.sshCommand"], capture_output=True, text=True).stdout.strip()
    _run(["git", "init", "-q", tmp])
    if ssh:
        _run(["git", "-C", tmp, "config", "core.sshCommand", ssh])
    _run(["git", "-C", tmp, "remote", "add", "state", _run(["git", "-C", main, "remote", "get-url", "state"])])
    _run(["git", "-C", tmp, "fetch", "-q", "--no-tags", "--depth", "1", "state", *(f"+{b}:refs/remotes/state/{b}" for b in BRANCHES)], timeout=180)


def overlay(tmp, branch, folders):
    """이 실행이 방금 쓴 기록(작업 폴더)을 임시 저장소의 그 브랜치 위에 얹는다 — 상태 저장소에 올리는 것은 리포트 실행의 맨 끝이라 그 전엔 브랜치에 오늘 줄이 없다."""
    have = [f for f in folders if os.path.isdir(os.path.join(state_git.ROOT, f))]
    if not have:
        return
    ref = f"refs/remotes/state/{branch}"
    env = {**os.environ, "GIT_DIR": os.path.join(tmp, ".git"), "GIT_WORK_TREE": state_git.ROOT, "GIT_INDEX_FILE": os.path.join(tmp, "overlay.index"),
           **{f"GIT_{w}_{k}": v for w in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "bot"), ("EMAIL", "bot@localhost"))}}
    _run(["git", "read-tree", ref], env=env, cwd=state_git.ROOT)
    _run(["git", "add", "-f", "--", *have], env=env, cwd=state_git.ROOT)
    commit = _run(["git", "commit-tree", _run(["git", "write-tree"], env=env, cwd=state_git.ROOT), "-m", "overlay"], env=env, cwd=state_git.ROOT)
    _run(["git", "update-ref", ref, commit], env=env, cwd=state_git.ROOT)


def build(market, day):
    """그 거래일의 카드 → (본문에 끼울 html, {날짜: 지난 거래일 파일 글}). 그날 줄이 하나도 없으면 (None, {})."""
    sym, name = MARKETS[market][:2]
    days = record_days(market, sym, MC.add_sessions(market, day, -PAST_N), day, name, "", down=True)
    if not days or days[0]["day"] != day or not any(r[0] in ("up", "down") for r in days[0]["rows"]):
        return None, {}
    files = {d["day"]: day_file(market, d) for d in days}   # 그날 것도 — 다음 리포트의 지난 거래일이 된다
    return market_card(market, days, src=f"{market}/", ver=file_ver(files)), files


def write_files(out, name, files):
    """지난 거래일 파일 → {out}/cause/{name}/{날짜}.json."""
    folder = os.path.join(out, "cause", name)
    os.makedirs(folder, exist_ok=True)
    for d, t in files.items():
        with open(os.path.join(folder, f"{d}.json"), "w", encoding="utf-8", newline="") as f:
            f.write(t)


def write_body(path, body):
    with open(path + ".tmp", "w", encoding="utf-8", newline="") as f:
        f.write(body)
    os.replace(path + ".tmp", path)


CARD_AT = '<div data-cause-card="1"'
WHY_AT = '<div data-news-pop-body="cause-why-'   # 카드 바로 뒤에 붙는 설명 팝업 글(explain_bodies)


def _div_end(html, at):
    """at 에서 여는 <div> 가 닫히는 자리."""
    n = 0
    for m in re.finditer(r"<div\b|</div>", html[at:]):
        n += 1 if m.group() != "</div>" else -1
        if n == 0:
            return at + m.end()
    raise ValueError("닫는 </div> 를 못 찾음")


def card_span(body):
    """본문에서 카드와 그 뒤 설명 팝업 글의 (처음, 끝). 카드가 하나가 아니면 None."""
    if body.count(CARD_AT) != 1:
        return None
    a = body.index(CARD_AT)
    b = _div_end(body, a)
    while body.startswith(WHY_AT, b):
        b = _div_end(body, b)
    return a, b


def renew_report(day, out, dry=False):
    """게시된 미국 증시 리포트의 카드만 지금 기록으로 다시 만들어 바꿔 끼운다 — 리포트가 나간 뒤에 저장되는 밤사이 뉴스 분류를 싣는다. 부르는 곳 = cause_stock.main(기록을 이미 받아 둔 뒤).
    글이 없거나 · 카드가 없거나 · 카드의 지난 거래일이 다르거나(다른 날 글) · 내용이 같으면 쓰지 않는다. 카드 밖의 본문 · 제목 · 라벨은 그대로."""
    sys.path.append(os.path.join(EXP, "daily-report"))
    import publish_blogger as PB
    import report_title as RT
    found = PB.find_post(RT.match_titles((dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()))   # 제목 날짜 = 한국 날짜(거래일 다음 날)
    if not found:
        return print(f"[cause_market] us {day} 리포트 글을 못 찾음 — 그대로 둠")
    post = PB.get_post(found["id"])
    body, (card, files) = post["content"], build("us", day)
    span = card_span(body)
    if not card or not span:
        return print(f"[cause_market] us {day} 바꿀 카드가 없음 — 그대로 둠")
    old, past = body[span[0]:span[1]], lambda h: re.findall(r'data-days="([^"]*)"', h)
    if past(old) != past(card):
        return print(f"[cause_market] us {day} 글의 카드가 다른 날 것 — 그대로 둠")
    mark = lambda h: re.sub(r'(data-cause-ver=")\d+-', r"\1", h)   # noqa: E731 — 발행 시각만 다른 것은 같은 카드
    if mark(old) == mark(card):
        return print(f"[cause_market] us {day} 카드가 그대로 — 다시 쓰지 않음")
    write_files(out, "us", files)
    if not dry:
        PB.update_post(post["id"], post["title"], body[:span[0]] + card + body[span[1]:], post.get("labels") or PB.LABELS)
    n = lambda h: " · ".join(re.findall(r"(?:상승|하락)팩트 ?\d+", re.sub(r"<[^>]+>", "", h))[:2])   # noqa: E731
    print(f"[cause_market] us {day} 리포트 카드 {'바꿀 것(쓰지 않음)' if dry else '다시 씀'} — {n(old)} → {n(card)} · 카드 {len(old.encode()) / 1e3:.0f} → {len(card.encode()) / 1e3:.0f}KB")
    return body, body[:span[0]] + card + body[span[1]:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--market", choices=list(MARKETS), required=True)
    ap.add_argument("--out", required=True, help="gh-pages 에 올릴 폴더 — 그 아래 cause/{시장}/{날짜}.json")
    a = ap.parse_args()
    if os.environ.get("CAUSE_MARKET") != "true":
        print("[cause_market] 꺼짐 — 저장소 변수 CAUSE_MARKET=true 로 켠다")
        return
    _, _, folder, (meta, col), (branch, folders) = MARKETS[a.market]
    folder = os.path.join(EXP, *folder.split("/"))
    path = os.path.join(folder, "report_body.html")
    body = open(path, encoding="utf-8", newline="").read()
    day = str(json.load(open(os.path.join(folder, meta), encoding="utf-8"))[col])[:10]
    if "data-cause-card" in body or GRID not in body:
        sys.exit(f"[cause_market] 카드 자리를 못 찾았거나 이미 있음 — {path}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        fetch_records(tmp)
        overlay(tmp, branch, folders)
        state_git.ROOT = tmp   # 이 뒤의 기록 읽기는 모두 임시 저장소에서
        if a.market == "kr":   # 한국 종목 페이지도 이 실행이 만든다 — 받은 기록을 같이 쓴다. 미국 종목은 종목 실행이 따로(cause_stock.main)
            try:
                import cause_stock
                cause_stock.put_pages("kr", a.out)
            except Exception as e:  # noqa: BLE001 — 종목 카드 때문에 리포트 카드가 빠지지 않게
                print(f"::warning::[cause_stock] 종목 카드 실패 — 카드 없이: {e!r}"[:300])
        card, files = build(a.market, day)
    if not card:
        print(f"[cause_market] {a.market} {day} 실을 줄이 없음 — 카드 없이")
        return
    write_files(a.out, a.market, files)
    write_body(path, body.replace(GRID, GRID + card, 1))
    print(f"[cause_market] {a.market} {day} · 카드 {len(card.encode()) / 1e3:.0f}KB · 본문 {len(body.encode()) / 1e3:.0f}KB · 지난 날 파일 {len(files)}개 {sum(len(t.encode()) for t in files.values()) / 1e3:.0f}KB")


if __name__ == "__main__":
    main()
