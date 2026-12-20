"""DART 공시 원문 읽기 — 목록 제목만으로는 모르는 칸을 원문에서 뽑아 그날 기록에 덧붙인다. AI 없음.

    python experiments/dart_docs.py --rec DIR --kr dart_list.json [--kr …]
    (quick-data `Disclosure records` 단계가 부른다 — 키 = DART_API_KEY)

뽑는 것 (재료 지도 줄):
- 공급계약(B5-2 거래처의 일 · A3): `단일판매ㆍ공급계약` 공시의 계약 상대 · 회사와의 관계 · 지역 · 금액 · 매출액 대비 · 기간 → records/contracts/kr
  (계약 상대가 쌓이면 회사마다 거래처 목록이 된다)
- 증권신고서 · 투자설명서(A23-2 보호예수 · N8 매물 부담 · C⑤ 신용평가): 전 시장(새 상장 회사 포함) 원문에서
  `보호예수 · 의무보유 · 매각제한` · `신용등급 · 신용평가` 가 든 문단을 그대로 → records/offers/kr
- 방향 칸(재료 지도 8절 · material_map.kr_doc_dir): 증자 · 사채 배정 방식 · 공급계약 정정 금액 · 합병 존속 · 소멸 ·
  분할 방법 · 소송 피고 · 잠정실적 영업이익 전년 대비 · 현금배당 앞 배당 대비(같은 회사 · 같은 갈래의 앞 결정 원문 — 우리 기록 먼저, 없으면 DART 목록 1 ~ 5번 + 원문 · 12-18) · 임원 · 대주주 사고팔기 · 주식 담보 · 타법인 주식 취득 상대 · 채무보증 · 자금대여 상대를 서식 칸에서 읽어 방향 · 어떻게 · 사실 칸 → records/disclosure_docs/kr
  (원문은 날마다 받고 버리니, 읽은 결과를 남겨야 지난 날을 다시 부르지 않는다)
- 자유 문장 공시(투자판단 관련 주요경영사항 · 기타경영사항 · 소송 등의 판결 · 결정): 원문 내용을 Gemini 가 읽고 파이썬이 검사(disclosure_read.py)
  → 같은 records/disclosure_docs/kr 에 방향 · 검사 결과(통과 · 버림 · 갈림 · 읽지 못함) · 모델 · 프롬프트 판. 키 = GEMINI_API_KEY(없으면 건너뜀)
  정정 공시가 같은 사건(판결 사건번호)의 앞 답과 방향이 다르면 `conflict` 칸에 앞 id. 버림 · 갈림 · 다름 수는 경고 줄 → 운영 현황.
원문은 접수 번호마다 한 번만 부른다(이미 적은 id 는 건너뜀). 하루 수십 번 — DART 하루 한도(키당 2만)의 작은 몫.
"""

import argparse
import io
import json
import os
import re
import sys
import time
import zipfile

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_records as DR  # noqa: E402
import disclosure_read as RD  # noqa: E402
import material_map as MM  # noqa: E402

DOC = "https://opendart.fss.or.kr/api/document.xml"
FIELDS = [("party", "계약상대"), ("relation", "회사와의 관계"), ("region", "판매ㆍ공급지역"), ("amount", "계약금액"),
          ("sales_pct", "매출액대비"), ("start", "시작일"), ("end", "종료일"), ("signed", "계약(수주)일자")]
# kr_doc_dir 가 서식 칸으로 읽는 이름만 원문을 부른다 — 자유 문장(투자판단 · 기타경영사항 · 판결)은 disclosure_read(Gemini)
READS = re.compile(r"유상증자|사채권발행|청약결과|합병|주식교환|분할|소송등의제기|잠정.*실적|^\[?[^\]]*정정.*단일판매"
                   r"|특정증권등소유상황|특정증권등거래계획|최대주주등소유주식변동|대량보유상황|주식담보제공"   # 지분 변동(12-15)
                   r"|타법인주식및출자증권(?:취득|양수)|특수관계인에대한출자|특수관계인으로부터주식의취득|채무보증|자금대여|타인에대한담보제공|특수관계인에대한담보제공"   # 취득 · 양수 · 보증 · 담보 · 대여
                   r"|조회공시요구(?!.*답변)|기업가치제고계획예고|중대재해발생|지주회사의자회사편입|증권발행실적보고서"
                   r"|신탁계약해지결과보고서|전환가액의조정|행사가액의조정|주권매매거래정지"
                   r"|주식배당결정|자기전환사채매도|전환사채매수선택권행사자지정|유형자산취득"   # 사실 칸(11-8)   # 둘째 묶음(12-15)
                   r"|현금ㆍ현물배당결정")   # 앞 배당과 견줌(12-18 · dividend_vs_prev)
# 방향은 이름으로 정해져도 사실 칸(사슬 단계 · 크기 조건)을 남기려고 원문을 읽는 이름(기준 11-8)
FACTS = re.compile(r"주식배당결정|자기전환사채매도|전환사채매수선택권행사자지정|유형자산취득")
NEXT = r"(?=\s(?:\d+\.\s|회사와의 관계|- |판매ㆍ공급지역|계약기간|시작일|종료일|주요 계약조건|최근매출액|매출액대비|대규모법인여부|$))"


_TEXT = {}


def text_of(key, no):
    """공시 번호 no 의 원문 텍스트를 받는다. 한 번 받은 것은 메모리에 두고 다시 쓴다."""
    if no in _TEXT:
        return _TEXT[no]
    _TEXT[no] = _text_of(key, no)
    return _TEXT[no]


def _text_of(key, no):
    r = requests.get(DOC, params={"crtfc_key": key, "rcept_no": no}, timeout=90)
    time.sleep(0.3)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    parts = []
    for name in z.namelist():
        t = z.read(name).decode("utf-8", "ignore")
        parts.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))
    return " ".join(parts)


BACKFILL = 60   # 한 회차에 기록에서 채우는 지난 공시 수(원문 받기 · 자유 문장은 Gemini 한 번씩)
FREE_FROM = "2026-12-07"   # 기록에서 채우는 자유 문장(Gemini)은 이날부터 — 그 전은 지난 공시 채우기(06-07 ~ 12-06, AI 0 으로 받음 · 12-20)
LIST = "https://opendart.fss.or.kr/api/list.json"
_CORP = []


def corp_list(key):
    """DART 회사 목록(corpCode.xml) 중 종목 코드가 있는 회사 전부 — [{"code": 종목 코드, "corp": DART 회사 번호, "name": 회사 이름}]. 한 실행에 한 번 받는다.
    거르기(정식 종목만 · 숫자 여섯 자리만)와 꼴(코드 → 번호 · 이름 → 코드)은 부르는 쪽이 고른다."""
    if not _CORP:
        import xml.etree.ElementTree as ET
        r = requests.get("https://opendart.fss.or.kr/api/corpCode.xml", params={"crtfc_key": key}, timeout=120)
        r.raise_for_status()
        z = zipfile.ZipFile(io.BytesIO(r.content))
        for el in ET.fromstring(z.read(z.namelist()[0])).iter("list"):
            sc = (el.findtext("stock_code") or "").strip()
            if sc:
                _CORP.append({"code": sc, "corp": (el.findtext("corp_code") or "").strip(), "name": (el.findtext("corp_name") or "").strip()})
    return _CORP


def corp_code_of(key, code):
    """종목 코드 → DART 회사 번호. 코드가 비면 빈 글자, 목록에 없으면 None."""
    if not code:
        return ""
    return {c["code"]: c["corp"] for c in corp_list(key)}.get(str(code))


def _div_group(kind):
    return "결산" if kind == "결산배당" else "중간 · 분기" if kind in ("중간배당", "분기배당") else kind


DIV_DAYS = 400   # 같은 갈래의 가장 가까운 앞 배당 — 결산 = 앞 해 결산 · 분기 배당 회사 = 바로 앞 분기 · 한 해 한 번 중간배당(반기 · 자회사) = 앞 해 중간


def dividend_prev(key, own, code, no, date, now):
    """같은 회사 · 같은 갈래(결산 / 중간 · 분기) · 같은 자회사의 바로 앞 배당 결정. 우리 기록 먼저, 없으면 DART 목록 → 원문.
    → (앞 배당 사실 칸 + prev_id · prev_date · prev_from) 또는 None(창 안에 없음) · 못 찾으면 예외."""
    import datetime as dt
    grp = _div_group(now.get("div_kind"))
    days = DIV_DAYS
    start = (dt.date.fromisoformat(date) - dt.timedelta(days=days)).isoformat()
    sub = lambda f: re.sub(r"\(주\)|㈜|주식회사|\s", "", str(f.get("sub") or ""))   # noqa: E731 — `(주)경남은행` = `경남은행`
    same = lambda f: _div_group(f.get("div_kind")) == grp and sub(f) == sub(now)   # noqa: E731
    mine = [r for r in own if r.get("code") == code and start <= r["date"] <= date and r["id"] < f"kr/{no}"
            and "현금ㆍ현물배당결정" in str(r.get("title", "")).replace(" ", "") and same(r)]
    if mine:
        r = max(mine, key=lambda r: r["id"])
        return {"dps": r.get("dps"), "total": r.get("total"), "div_kind": r.get("div_kind"),
                "prev_id": r["id"], "prev_date": r["date"], "prev_from": "기록"}
    cc = corp_code_of(key, code)
    if not cc:
        raise ValueError("회사 번호 없음")
    found = []
    for page in range(1, 6):
        r = requests.get(LIST, params={"crtfc_key": key, "corp_code": cc, "bgn_de": start.replace("-", ""), "end_de": date.replace("-", ""),
                                       "pblntf_ty": "I", "page_no": page, "page_count": 100}, timeout=60)
        time.sleep(0.3)
        j = r.json()
        if j.get("status") == "013":   # 조회 결과 없음
            break
        if j.get("status") != "000":
            raise ValueError(f"DART 목록 {j.get('status')}")
        found += [x for x in j.get("list") or [] if "현금ㆍ현물배당결정" in x.get("report_nm", "").replace(" ", "") and x["rcept_no"] < no
                  and ("자회사" in x["report_nm"]) == bool(now.get("sub"))]
        if page >= int(j.get("total_page") or 1):
            break
    for x in sorted(found, key=lambda x: x["rcept_no"], reverse=True)[:12]:   # 정정이 원래 공시보다 뒤라 먼저 잡힘 · 지주는 자회사가 여럿이라 넉넉히
        f = MM.kr_dividend_facts(text_of(key, x["rcept_no"]))
        if same(f):
            d = x["rcept_dt"]
            return {**f, "prev_id": f"kr/{x['rcept_no']}", "prev_date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "prev_from": "DART"}
    return None


def dividend_vs_prev(key, own, r, no, date, facts):
    """현금ㆍ현물배당결정 → (방향, 어떻게, 사실 칸 + 앞 배당). 특별배당 = 한 번 더 주는 돈이라 견주지 않음."""
    if facts.get("div_kind") == "특별배당":
        return MM.UP, "원문:특별배당(한 번 더 줌)", facts
    prev = dividend_prev(key, own, r.get("c"), no, date, facts)
    dr, how = MM.dividend_dir(facts, prev)
    if prev:
        facts = {**facts, **{f"prev_{k}" if not k.startswith("prev_") else k: v for k, v in prev.items() if k in ("dps", "total", "prev_id", "prev_date", "prev_from")}}
    return dr, how, facts


def contract_fields(txt):
    """공급계약 원문에서 항목 이름 뒤의 값을 찾아 {항목 키: 값} dict 로 돌려준다. 값은 200자까지."""
    out = {}
    for k, label in FIELDS:
        m = re.search(re.escape(label) + r"(?:\(%\)|\(원\))?\s+(.+?)" + NEXT, txt)
        if m:
            out[k] = m.group(1).strip()[:200]
    return out


def snippets(txt, pat, width=600, most=6):
    """원문에서 정규식에 맞는 자리 앞뒤 글을 잘라 최대 most 개 목록으로 돌려준다. 겹치는 자리는 건너뛴다."""
    out, last = [], -1
    for m in re.finditer(pat, txt):
        if m.start() < last:
            continue
        a, b = max(0, m.start() - 150), min(len(txt), m.start() + width)
        out.append(txt[a:b])
        last = b
        if len(out) >= most:
            break
    return out


def _have(rec, kind):
    ids = set()
    d = os.path.join(rec, "records", kind)
    if os.path.isdir(d):
        for f in os.listdir(d):
            if f.endswith(".jsonl"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    for line in fh:
                        try:
                            ids.add(json.loads(line).get("id"))
                        except ValueError:
                            pass
    return ids


def _rows(rec, kind):
    out = []
    d = os.path.join(rec, "records", kind)
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".jsonl"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    for line in fh:
                        try:
                            out.append(json.loads(line))
                        except ValueError:
                            pass
    return out


def free_rows(rec, frees, key, have_d):
    """자유 문장 공시 — Gemini 가 읽고 파이썬이 검사. (기록 줄들, 실패 수)"""
    todo = [(no, r) for no, r in sorted(frees.items()) if f"kr/{no}" not in have_d]
    if not todo:
        return [], 0
    if not os.environ.get("GEMINI_API_KEY"):
        print(f"::warning::[공시 AI] GEMINI_API_KEY 없음 — 자유 문장 공시 {len(todo)}건 건너뜀(다음 회차에 다시)")
        return [], 0
    from llm_chain import LLMPool
    pool = LLMPool("disclosure-read", label="disclosure-read", quiet=True)
    try:   # 정식 창 줄에는 회사 이름이 없다 — DART 회사 개황 캐시(코드 → 이름). 판결에서 회사 자리를 읽는 데 씀
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kr-stocks", "data", "dart_company.json"), encoding="utf-8") as fh:
            names = {c: (v or {}).get("corp_name") for c, v in (json.load(fh).get("map") or {}).items()}
    except (OSError, ValueError):
        names = {}
    prev = {}
    for p in _rows(rec, "disclosure_docs/kr"):
        if p.get("case_no") and p.get("dir"):
            prev[(p.get("code"), p["case_no"])] = p
    rows, fail = [], 0
    for no, r in todo:
        try:
            txt = text_of(key, no)
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        got = RD.read(r.get("t"), txt, r.get("n") or names.get(r.get("c")) or "", pool)
        d = r["d"]
        row = {"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "dart", "id": f"kr/{no}", "code": r.get("c"), "title": r.get("t"), **got}
        before = prev.get((row["code"], row.get("case_no")))
        if before and row.get("dir") and before["dir"] != row["dir"] and "정정" in (row["title"] or ""):
            row["conflict"] = before["id"]
        if row.get("case_no") and row.get("dir"):
            prev[(row["code"], row["case_no"])] = row
        rows.append(row)
    c = {k: sum(1 for x in rows if x.get("check") == k) for k in ("통과", "버림", "갈림", "읽지 못함")}
    other = sum(1 for x in rows if x.get("conflict"))
    print(f"[공시 AI] 자유 문장 {len(rows)} · 통과 {c['통과']} · 버림 {c['버림']} · 갈림 {c['갈림']} · 읽지 못함 {c['읽지 못함']} · 앞 답과 다름 {other}")
    wait = c["버림"] + c["갈림"] + c["읽지 못함"] + other
    if wait:
        print(f"::warning::[공시 AI] 점검 대기 {wait}건 — 버림 {c['버림']} · 갈림 {c['갈림']} · 읽지 못함 {c['읽지 못함']} · 앞 답과 다름 {other}")
    return rows, fail


RUMOR = re.compile(r"조회공시요구\(풍문또는보도\)|풍문또는보도에대한해명")


def rumor_fields(title, text, day):
    """풍문 · 보도 공시(거래소 요구 · 회사 답 · 회사 해명) 원문 서식 → 칸. AI 0 (12-18 원문 10건으로 서식 확인).
    kind = 요구 · 답 · 해명 · rumor = 무슨 풍문(주제) · media = 매체 · rumor_day = 보도 발생일 · ask_day = 거래소 요구일
    · redo_of = 재공시면 앞 공시 날 · next_by = 다음 공시 기한(답변 시한 · 재공시 기한) · answer = 미확정 · 부인 · 확정."""
    import html
    t = re.sub(r"\s+", " ", html.unescape(text or ""))
    tt = str(title or "").replace(" ", "")
    kind = "해명" if "해명" in tt else ("답" if "답변" in tt else "요구")
    answer = None if kind == "요구" else next((a for a in ("부인", "미확정", "확정") if f"({a})" in tt), "확정")
    f = {"kind": kind, "answer": answer}
    m = (re.search(r"1\.\s*풍문 또는 보도의 내용\s*(.+?)\s*2\.\s*풍문 또는 보도의 매체", t)
         or re.search(r"1\.\s*제목\s*(.+?)\s*2\.\s*(?:답변)?(?:내용|조회공시요구내용)", t)
         or re.search(r"조회공시요구내용\s*(.+?)\s*(?:의|에 대한) 사실\s*여부", t))
    if m:
        r = re.sub(r"\s*(?:에 (?:대한|관한) )?조회공시\s*(?:요구|답변).*$", "", m.group(1)).strip()
        r = re.sub(r"\s*(?:보도|설)?에 (?:대한|관한)$", "", r).strip()
        r = re.sub(r"^(?:\(주\)[^,]{1,30}|[^,]{1,30}\(주\)),\s*", "", r)   # 앞에 붙은 회사 이름
        f["rumor"] = r[:120] or None
    m = re.search(r"2\.\s*풍문 또는 보도의 매체\s*(.+?)\s*3\.", t) or re.search(r"\(([가-힣A-Za-z]{2,12}) \d{4}\.\d{2}\.\d{2}일자\)", t)
    f["media"] = m.group(1).strip()[:30] if m else None
    m = re.search(r"풍문 또는 보도의 발생일자\s*(\d{4}-\d{2}-\d{2})", t)
    f["rumor_day"] = m.group(1) if m else None
    m = (re.search(r"조회공시\s*요구일\s*(\d{4}-\d{2}-\d{2})", t)
         or re.search(r"조회(?:공시\s*)?요구\s*\((\d{4})(?:년 ?|\.)(\d{1,2})(?:월 ?|\.)(\d{1,2})", t))
    f["ask_day"] = day if kind == "요구" else (
        (m.group(1) if m.lastindex == 1 else f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}") if m else None)
    m = re.search(r"(\d{4}-\d{2}-\d{2}) 일자 .{0,40}?재공시 사항", t)
    f["redo_of"] = m.group(1) if m else None
    m = re.search(r"(?:재공시\s*(?:예정일|기한\s*기한)|답변시한|공시시한)\s*(\d{4}-\d{2}-\d{2})", t)
    f["next_by"] = m.group(1) if m else None
    return f


def rumor_rows(rec, key):
    """기록된 한국 공시 중 풍문 · 보도 줄 → records/rumors/kr. 공시 기록 전부에서 아직 안 적은 것만(지난 줄도 채움)."""
    have = _have(rec, "rumors/kr")
    rows, fail = [], 0
    for r in _rows(rec, "disclosures/kr"):
        if r.get("source") != "dart" or r["id"] in have or not RUMOR.search(str(r.get("title") or "").replace(" ", "")):
            continue
        try:
            f = rumor_fields(r["title"], text_of(key, r["no"]), r["date"])
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        rows.append({"date": r["date"], "source": "dart", "id": r["id"], "code": r.get("code"), "title": r.get("title"), **f})
    return rows, fail


SERIES = re.compile(r"유상증자결정|전환사채권발행결정|신주인수권부사채권발행결정|교환사채권발행결정|채무증권발행결정|조건부자본증권발행결정"
                    r"|유상증자또는주식관련사채등의발행결과")   # 증권발행실적보고서 · 증권신고서는 뺌(증권사 파생결합증권이 대부분 · 원문이 큼)


def series_fields(text):
    """증자 · 사채 결정 · 발행 결과 원문 → 회차 · 이사회 결의일(12-18 원문 13건으로 서식 확인, AI 0).
    결정 = `1. 사채의 종류 회차 12` · `이사회결의일(결정일) 2026년 11월 26일`, 결과 = `1. 증권의 종류 제12회` · `발행결정 최초 이사회결의일 2026-11-26`.
    shares = 새로 내는 주식 수(결정 `신주의 종류와 수` · 결과 `발행예정주식수`) — 회차 없는 증자를 같은 날 둘 낼 때 가름."""
    t = re.sub(r"\s+", " ", text or "")
    m = re.search(r"(?:사채|증권)의 종류\s*(?:회차\s*(\d+)|제\s*(\d+)\s*회)", t)
    b = re.search(r"최초 이사회결의일\s*(\d{4})-(\d{2})-(\d{2})", t) or re.search(r"이사회결의일\s*\(결정일\)\s*(\d{4})[년.-]\s*(\d{1,2})[월.-]\s*(\d{1,2})", t)
    n = re.search(r"신주의 종류와 수 보통주식 \(주\) ([\d,]+|-) 기타주식 \(주\) ([\d,]+|-)", t)   # 결정 — 보통 · 기타 중 하나
    shares = sum(int(x.replace(",", "")) for x in n.groups() if x != "-") if n else None
    if shares is None:
        n = re.search(r"발행예정주식수\(주\)\s*([\d,]+)", t)   # 결과
        shares = int(n.group(1).replace(",", "")) if n else None
    return {"series": (m.group(1) or m.group(2)) if m else None,
            "board_day": f"{b.group(1)}-{int(b.group(2)):02d}-{int(b.group(3)):02d}" if b else None,
            "shares": shares or None}


def series_rows(rec, key):
    """기록된 한국 증자 · 사채 결정 · 결과 공시 → records/series/kr(회차 · 결의일 — 사슬 열쇠). 안 적은 것만(지난 줄도 채움)."""
    have = _have(rec, "series/kr")
    rows, fail = [], 0
    for r in _rows(rec, "disclosures/kr"):
        t = str(r.get("title") or "").replace(" ", "")
        if r.get("source") != "dart" or r["id"] in have or not SERIES.search(t) or re.match(r"\[첨부(?:정정|추가)\]", t):
            continue
        try:
            f = series_fields(text_of(key, r["no"]))
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        rows.append({"date": r["date"], "source": "dart", "id": r["id"], "code": r.get("code"), "title": r.get("title"), **f})
    return rows, fail


USE = [("facility", "시설"), ("business", "영업양수"), ("operating", "운영"), ("debt", "채무상환"), ("equity", "타법인 ?증권 ?취득"), ("other", "기타 ?")]


def fund_use_fields(text):
    """증자 · 사채 결정 원문의 `자금조달의 목적` 여섯 칸(원) — 다른 종류 사슬 X1(조달 → 쓰임)의 열쇠.
    서식 = `시설자금 (원) - 영업양수자금 (원) - 운영자금 (원) 99,999,984,640 채무상환자금 (원) - 타법인 증권취득자금 (원) - 기타자금 (원) -`
    (12-18 원문 다섯 꼴 확인 · AI 0). 칸이 없으면(발행 결과 공시) 빈 dict."""
    t = re.sub(r"\s+", " ", text or "")
    i = t.find("자금조달의 목적")
    if i < 0:
        return {}
    seg = t[i:i + 400]
    out = {}
    for k, w in USE:
        m = re.search(w + r"자금 ?\(원\) ?([\d,]+|-)", seg)
        if m:
            out[k] = int(m.group(1).replace(",", "")) if m.group(1) != "-" else 0
    return out


def fund_use_rows(rec, key):
    """기록된 한국 증자 · 사채 결정 공시 → records/fund_use/kr(자금 목적 여섯 칸). 안 적은 것만(지난 줄도 채움 · 결과 공시는 칸이 없어 뺌)."""
    have = _have(rec, "fund_use/kr")
    rows, fail = [], 0
    for r in _rows(rec, "disclosures/kr"):
        t = str(r.get("title") or "").replace(" ", "")
        if r.get("source") != "dart" or r["id"] in have or not SERIES.search(t) or "발행결과" in t or re.match(r"\[첨부(?:정정|추가)\]", t):
            continue
        try:
            f = fund_use_fields(text_of(key, r["no"]))
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        if f:
            rows.append({"date": r["date"], "source": "dart", "id": r["id"], "code": r.get("code"), "title": r.get("title"), "use": f})
    return rows, fail


CHAINKEY = re.compile(r"자기주식(?:처분|취득)(?:결정|결과보고서)|신탁계약(?:체결|해지)결정|신탁계약(?:해지결과|에의한취득상황)보고서"
                      r"|신규시설투자|생산(?:중단|재개)|공개매수(?:신고서|결과보고서)|소송등의(?:제기|판결)"
                      r"|타법인주식및출자증권(?:취득|양수)결정|영업\(잠정\)실적")


def _field(t, pat, cut=60):
    """원문 서식 칸 한 개 — 뒤에 붙은 영문 괄호(회사 영문명)를 떼고 자른다."""
    m = re.search(pat, t)
    if not m:
        return None
    s = re.sub(r"\s*\([^)]*[A-Za-z][^)]*\)", "", m.group(1)).strip(" .:")
    return re.sub(r"\s+", " ", s)[:cut] or None


def chain_key_fields(title, text):
    """사슬 열쇠 칸 — 같은 일을 가리는 원문 서식 칸(12-18 원문 14건으로 서식 확인 · AI 0).
    shares_plan = 자사주 처분 · 취득 예정 주식 수(결정 `1. 처분예정주식(주)` · 결과 `4. … 처분예정주식(주)`)
    · trustee = 신탁업자(체결 `계약체결기관` · 해지 결정 `해지기관` · 취득상황 · 해지결과 `신탁업자의 명칭`)
    · board_day · amount = 시설 투자 이사회 결의일 · 투자 금액 · area = 생산 중단 · 재개 분야 · target = 공개매수 대상 회사
    · case = 사건의 명칭 · issuer = 타법인 발행회사
    · period = 잠정실적 당기 기간의 끝 달(보고서 제목 괄호와 맞춘다)."""
    t = re.sub(r"\s+", " ", text or "")
    tt = str(title or "").replace(" ", "")
    f = {}
    for kind in ("처분", "취득"):
        if f"자기주식{kind}" not in tt:
            continue
        n = (re.search(rf"{kind}예정주식\(주\) 보통주식 ([\d,]+|-) 기타주식 ([\d,]+|-)", t)
             or re.search(rf"{kind}예정주식\(주\) {kind}주식 ?총수\(주\).*?보통주식 기타주식 보통주식 기타주식 ([\d,]+|-) ([\d,]+|-)", t))
        if n:
            f["shares_plan"] = sum(int(x.replace(",", "")) for x in n.groups() if x != "-") or None
    if "신탁계약" in tt:
        s = _field(t, r"(?:계약체결기관|해지기관|신탁업자의 명칭 ?: ?회사명 ?:) ?([^(]+?) ?(?:\(|회사고유번호|\d\.|다\.)", 40)
        f["trustee"] = re.sub(r"주식회사|㈜|\(주\)|\s", "", s) or None if s else None
    if "신규시설투자" in tt:
        b = re.search(r"이사회결의일 ?\(결정일\) ?(\d{4})[년.-] ?(\d{1,2})[월.-] ?(\d{1,2})", t)
        f["board_day"] = f"{b.group(1)}-{int(b.group(2)):02d}-{int(b.group(3)):02d}" if b else None
        a = re.search(r"투자금액\(원\) ([\d,]+)", t)   # 같은 날 시설 투자를 둘 내는 회사를 가른다
        f["amount"] = int(a.group(1).replace(",", "")) if a else None
    if "생산중단" in tt or "생산재개" in tt:
        f["area"] = _field(t, r"생산(?:중단|재개)분야 (.+?) 2\.")
    if "공개매수" in tt:
        f["target"] = _field(t, r"공개매수 대상 회사명 (.+?) 2\.", 40)
    if "소송등의" in tt:
        f["case"] = _field(t, r"사건의 명칭 (.+?) 2\. ?(?:원고|피고|신청)", 80)
    if "타법인주식및출자증권" in tt:
        f["issuer"] = _field(t, r"발행회사 회사명 (.+?) (?:국적|대표자)", 40)
    if "영업(잠정)실적" in tt.replace("연결재무제표기준", ""):
        m = re.search(r"당기실적 (\d{4})-(\d{2})-\d{2} ?~ ?(\d{4})-(\d{2})-\d{2}", t)
        f["period"] = f"{m.group(3)}-{m.group(4)}" if m else None
    return {k: v for k, v in f.items() if v is not None}


def chain_key_rows(rec, key):
    """기록된 한국 공시 중 사슬 열쇠 칸이 있는 줄 → records/chain_keys/kr. 안 적은 것만(지난 줄도 채움).
    첨부만 고친 정정은 원문 본문이 없어 건너뛴다."""
    have = _have(rec, "chain_keys/kr")
    rows, fail = [], 0
    for r in _rows(rec, "disclosures/kr"):
        t = str(r.get("title") or "").replace(" ", "")
        if r.get("source") != "dart" or r["id"] in have or not CHAINKEY.search(t) or re.match(r"\[첨부(?:정정|추가)\]", t):
            continue
        try:
            f = chain_key_fields(r["title"], text_of(key, r["no"]))
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        if not f:
            continue
        rows.append({"date": r["date"], "source": "dart", "id": r["id"], "code": r.get("code"), "title": r.get("title"), **f})
    return rows, fail


def record(rec, windows, key=None):
    """DART 공시 원문으로 계약 · 증권신고서 · 방향 · 자유 문장 기록을 채우고, 새로 적은 줄 수를 돌려준다."""
    key = key or os.environ.get("DART_API_KEY")
    if not (rec and key):
        print("::warning::[공시 원문] 키 · 기록 폴더 없음 — 건너뜀")
        return 0
    con, off = {}, {}
    for w in windows:
        for rows in (w.get("days") or {}).values():
            for r in rows or []:
                if "공급계약" in r.get("t", "") and r.get("no"):
                    con[r["no"]] = r
        for rows in (w.get("offer_days") or {}).values():
            for r in rows or []:
                if r.get("no"):
                    off[r["no"]] = r
    dirs, frees = {}, {}
    for w in windows:
        for rows in [*(w.get("days") or {}).values(), *(w.get("stake_days") or {}).values()]:   # stake = 임원 · 대주주 지분 공시
            for r in rows or []:
                t = str(r.get("t", "")).replace(" ", "")
                if r.get("no") and READS.search(t) and (MM.kr_title_dir(r.get("t"))[1].startswith(("원문", "예상 대비", "방향 모름")) or FACTS.search(t)):
                    dirs[r["no"]] = r
                elif r.get("no") and RD.is_free(t):
                    frees[r["no"]] = r
    have_c, have_o, have_d = _have(rec, "contracts/kr"), _have(rec, "offers/kr"), _have(rec, "disclosure_docs/kr")
    # 기록 채우기(12-18) — 그날 목록 창에 없던 공시(창에서 빠진 날 · 읽는 이름이 늘기 전 공시)를 공시 기록에서 골라 회차마다 BACKFILL 건씩
    back = 0
    for x in _rows(rec, "disclosures/kr"):
        no = x.get("no")
        if not no or x.get("source") not in ("dart", "dart_stake") or x["id"] in have_d or no in dirs or no in frees:
            continue
        t = str(x.get("title", "")).replace(" ", "")
        r = {"c": x.get("code"), "t": x.get("title"), "no": no, "d": x["date"].replace("-", "")}
        if READS.search(t) and (MM.kr_title_dir(x.get("title"))[1].startswith(("원문", "예상 대비", "방향 모름")) or FACTS.search(t)):
            dirs[no] = r
        elif RD.is_free(t) and x["date"] >= FREE_FROM:
            frees[no] = r
        else:
            continue
        back += 1
        if back >= BACKFILL:
            break
    rows_c, rows_o, fail = [], [], 0
    for no, r in sorted(con.items()):
        if f"kr/{no}" in have_c:
            continue
        try:
            f = contract_fields(text_of(key, no))
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        d = r["d"]
        rows_c.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "dart", "id": f"kr/{no}", "code": r.get("c"), "title": r.get("t"), **f})
    for no, r in sorted(off.items()):
        if f"kr/{no}" in have_o:
            continue
        try:
            txt = text_of(key, no)
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        d = r["d"]
        rows_o.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "dart", "id": f"kr/{no}", "code": r.get("c") or None,
                       "corp": r.get("n"), "corp_code": r.get("k"), "title": r.get("t"),
                       "lockup": snippets(txt, r"보호예수|의무보유|매각제한|매도제한"),
                       "rating": snippets(txt, r"신용등급|신용평가", width=400, most=4)})
    rows_d, own = [], None
    for no, r in sorted(dirs.items()):
        if f"kr/{no}" in have_d:
            continue
        try:
            if re.match(r"\s*\[첨부(?:정정|추가)\]", str(r.get("t", ""))):   # 첨부만 고친 정정 — 원문 본문이 없음(DART 가 zip 을 안 줌)
                dr, how, facts = None, "정정:첨부 서류만(새 재료 아님)", {}
            else:
                dr, how, facts = MM.kr_doc_dir(r.get("t"), text_of(key, no))
                if how == "원문:앞 배당과 견줌":
                    d = r["d"]
                    if own is None:
                        own = _rows(rec, "disclosure_docs/kr")
                    dr, how, facts = dividend_vs_prev(key, own + rows_d, r, no, f"{d[:4]}-{d[4:6]}-{d[6:]}", facts)
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        d = r["d"]
        rows_d.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "dart", "id": f"kr/{no}", "code": r.get("c"), "title": r.get("t"),
                       "dir": dr, "how": how, **facts})
    rows_f, fail_f = free_rows(rec, frees, key, have_d)
    fail += fail_f
    rows_r, fail_r = rumor_rows(rec, key)   # 풍문 주제 칸(12-18) — 사슬 열쇠 · 기사 잇기용
    fail += fail_r
    rows_s, fail_s = series_rows(rec, key)   # 증자 · 사채 회차 칸(12-18) — 사슬 열쇠
    fail += fail_s
    rows_u, fail_u = fund_use_rows(rec, key)   # 증자 · 사채 자금 목적(12-18) — 다른 종류 사슬 X1
    fail += fail_u
    rows_k, fail_k = chain_key_rows(rec, key)   # 자사주 · 시설 투자 · 소송 · 공개매수 · 생산 · 타법인 · 실적 열쇠 칸(12-18)
    fail += fail_k
    n = (DR.append_new(rec, "contracts/kr", rows_c) + DR.append_new(rec, "offers/kr", rows_o)
         + DR.append_new(rec, "disclosure_docs/kr", rows_d + rows_f) + DR.append_new(rec, "rumors/kr", rows_r)
         + DR.append_new(rec, "series/kr", rows_s) + DR.append_new(rec, "chain_keys/kr", rows_k)
         + DR.append_new(rec, "fund_use/kr", rows_u))
    print(f"[공시 원문] 기록에서 채움 {back} · 공급계약 {len(rows_c)} · 증권신고서 · 투자설명서 {len(rows_o)} · 방향 칸 {len(rows_d)} · 자유 문장 {len(rows_f)} · 풍문 {len(rows_r)} · 회차 {len(rows_s)} · 사슬 열쇠 {len(rows_k)} · 자금 목적 {len(rows_u)} · 실패 {fail} · 새로 적음 {n}")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--kr", action="append", default=[])
    a = ap.parse_args()
    ws = []
    for p in a.kr:
        try:
            with open(p, encoding="utf-8") as fh:
                ws.append(json.load(fh))
        except (OSError, ValueError):
            pass
    record(a.rec, ws)
