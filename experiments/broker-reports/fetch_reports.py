"""증권사 종목 리포트 받기 → 숫자 · 논리 뽑기 → 정보만 기록 (PDF 는 저장하지 않음).

    python experiments/broker-reports/fetch_reports.py --store DIR [--days 14] [--only kiwoom_kr,hmsec_kr] [--ai-max 40] [--dry]

받는 곳 (로그인 없이 · robots 에 걸리지 않는 곳만, 비공개 시장-전망-리포트-기획.md 0절 표)
  미국 종목  mirae     미래에셋증권  기업분석 게시판(categoryId=1800)을 제목 "US" 로 검색 (PDF 글자가 도형 — pdf_read 로 Gemini 에 쪽째 넘겨 읽는다)
             kiwoom    키움증권      AI 보고서 게시판 (제목이 「[AI …」 면 ai=true — 증권사 의견이 아니라 컨센서스)
             ibk       IBK투자증권   해외기업분석 (숫자 틀 없음 — 공통 칸 · 논리만)
             hmsec     현대차증권    해외주식 리포트 (숫자 틀 없음 — 공통 칸 · 논리만)
  한국 종목  mirae_kr  미래에셋증권  같은 게시판에서 제목에 한국 종목 코드가 있는 글 (읽는 길은 mirae 와 같음)
             kiwoom_kr 키움증권      기업분석(CR)
             hmsec_kr  현대차증권    기업 리포트 · 기업 노트
  한국 산업  kiwoom_ind 키움증권     산업분석(CI)
             hmsec_ind  현대차증권   산업 리포트 · 산업 노트
             ibk_ind    IBK투자증권  기업분석 게시판(이름과 달리 업종 · 이슈 리포트)
             산업 리포트는 종목 · 의견 · 목표가 칸이 없다 — 기록에 board="산업", 숫자 칸은 비우고 논리만 담는다.

한 건마다: PDF 를 메모리로 받기 → (글자 없는 PDF 면 pdf_read 로 첫 두 쪽 읽기, AI 1회) → extract_facts(숫자, AI 0) → analyze_claims(논리, AI 사슬 "broker" = 3.1 lite → 3.5 lite → Nemotron)
→ 원문 겹침 · 없는 숫자 거르기 → reports/ · claims/ 월별 jsonl 에 덧붙임 → PDF 버림.
AI 는 실행마다 --ai-max 건까지, 넘거나 사슬이 막히면 `대기` 로 남겨 다음 실행이 이어 한다(버리지 않음).
로그에는 건수 · 제목만 찍는다(실행 로그는 공개 — 뽑은 논리 글은 찍지 않음). 요청 사이 2초 쉼.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import ssl
import sys
import time

import requests
from requests.adapters import HTTPAdapter

KST = dt.timezone(dt.timedelta(hours=9))
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9",
}
PAUSE = 2.0
BROKERS = {"mirae": "미래에셋증권", "kiwoom": "키움증권", "ibk": "IBK투자증권", "hmsec": "현대차증권",
           "mirae_kr": "미래에셋증권", "kiwoom_kr": "키움증권", "hmsec_kr": "현대차증권",
           "kiwoom_ind": "키움증권", "hmsec_ind": "현대차증권", "ibk_ind": "IBK투자증권"}
HOME_ONLY = {"hmsec", "hmsec_kr", "hmsec_ind"}             # GitHub 실행 주소에서는 접속 시간 초과 — 집 IP 실행(home-ip.yml)만 받는다
INDUSTRY = {"kiwoom_ind", "hmsec_ind", "ibk_ind"}          # 산업 리포트 게시판 — 종목 칸 없이 논리만
READ_PDF = {"mirae", "mirae_kr"}                           # PDF 글자가 도형(글꼴 0개) — pypdf 로 안 나오면 pdf_read 로 읽는다
MARKET = {"mirae_kr": "kr", "kiwoom_kr": "kr", "hmsec_kr": "kr", **{b: "kr" for b in INDUSTRY}}   # 나머지는 미국 종목 리포트
PARSER = {"kiwoom": "kiwoom", "kiwoom_kr": "kiwoom", "hmsec_kr": "hmsec"}   # extract_facts 숫자 틀. 없는 곳은 공통 칸만
# 제목 속 미국 종목 표시: "(CRDO US/매수)" · "(SBUX.US)" · "[NVIDIA]" 는 못 잡음(빈 칸으로 둔다)
TICKER_RE = re.compile(r"\b([A-Z][A-Z0-9.\-]{0,9})(?:\.| )US\b")
REDO = {"mirae_kr:2148974", "mirae_kr:2148952", "mirae_kr:2148951"}
REDO_BEFORE = "2026-12-10T16:00"
# 미래에셋증권 제목: "LS (006260/매수)" · "크레도 테크놀로지 (CRDO US/매수)" → 이름 · 코드 · 의견
MIRAE_TITLE = re.compile(r"^(.+?)\s*\(\s*([0-9][0-9A-Z]{5}|[A-Z][A-Z0-9.\-]{0,9} US)\s*/\s*([^)]+?)\s*\)")


class _LegacyTLS(HTTPAdapter):
    """IBK투자증권 서버는 옛 암호 묶음만 받는다 — OpenSSL 기본(SECLEVEL 2)으론 악수 실패. 그 주소에만 끼운다."""

    def init_poolmanager(self, *a, **k):
        ctx = ssl.create_default_context()
        ctx.set_ciphers("DEFAULT:@SECLEVEL=1")
        ctx.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4)
        k["ssl_context"] = ctx
        return super().init_poolmanager(*a, **k)


S = requests.Session()
S.headers.update(UA)
S.mount("https://www.ibks.com", _LegacyTLS())
_last = [0.0]


def _get(method: str, url: str, **kw) -> requests.Response:
    wait = PAUSE - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    try:
        r = S.request(method, url, timeout=40, **kw)
    finally:
        _last[0] = time.time()
    r.raise_for_status()
    # IBK투자증권은 영업일 08:00 ~ 19:00 밖이면 어느 주소든 200 으로 `이용시간 안내` 쪽을 준다 — 목록 0건으로 조용히 넘어가지 않게 실패로
    if "ibks.com" in url and "이용시간 안내".encode("utf-8") in r.content[:4000]:
        raise RuntimeError("IBK투자증권 홈페이지 이용시간 밖(영업일 08:00 ~ 19:00) — 다음 실행에 받음")
    return r


def _tickers(title: str) -> list[str]:
    return sorted(set(TICKER_RE.findall(title)))


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


# ---------------------------------------------------------------- 증권사별 목록 → 항목 [{id, date, title, analyst, pdf_url, page_url, extra}]

def list_mirae(since: dt.date) -> list[dict]:
    return [x for x in _list_mirae(since, "US") if _tickers(x["title"])]   # "US" 검색은 본문 · 다른 말에도 걸린다 — 제목에 미국 종목 표시가 있는 것만


def list_mirae_kr(since: dt.date) -> list[dict]:
    out, seen = [], set()
    for x in _list_mirae(since, ""):
        m = MIRAE_TITLE.match(x["title"])
        if not m or not m.group(2)[0].isdigit() or (x["date"], x["title"]) in seen:   # 같은 날 같은 제목으로 두 번 올라온 글은 하나만
            continue
        seen.add((x["date"], x["title"]))
        out.append(x)
    return out


def _list_mirae(since: dt.date, search: str) -> list[dict]:
    out, page, seen = [], 1, set()
    today = dt.datetime.now(KST).date()
    while True:
        # 쪽 넘김은 사이트 쪽 링크와 같은 묶음(listType · startId · startPage · curPage · direction)이 있어야 먹는다 — curPage 만 주면 늘 첫 쪽
        r = _get("GET", "https://securities.miraeasset.com/bbs/board/message/list.do",
                 params={"categoryId": "1800", "searchType": "2", "searchText": search,
                         "searchStartYear": since.year, "searchStartMonth": f"{since.month:02d}", "searchStartDay": f"{since.day:02d}",
                         "searchEndYear": today.year, "searchEndMonth": f"{today.month:02d}", "searchEndDay": f"{today.day:02d}",
                         "listType": "1", "startId": "zzzzz~", "startPage": "1", "curPage": page, "direction": "1"})
        r.encoding = "euc-kr"
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", r.text, re.S)
        got = 0
        for row in rows:
            m_pdf = re.search(r"downConfirm\('(https://securities\.miraeasset\.com/bbs/download/(\d+)\.pdf[^']*)'", row)
            m_day = re.search(r"(\d{4}-\d{2}-\d{2})", row)
            m_sub = re.search(r'<div class="subject">(.*?)</div>', row, re.S)
            if not (m_pdf and m_day and m_sub):
                continue
            got += 1
            if m_pdf.group(2) in seen:   # 쪽 넘김이 안 먹어 같은 쪽이 다시 오면 여기서 끊긴다
                continue
            seen.add(m_pdf.group(2))
            day = dt.date.fromisoformat(m_day.group(1))
            if day < since:
                continue
            m_view = re.search(r"view\('(\d+)','(\d+)'\)", m_sub.group(1))
            title = _text(m_sub.group(1).replace("<br/>", " — ").replace("<br>", " — "))
            title = re.sub(r"\s*New$", "", title)
            tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            out.append({"id": m_pdf.group(2), "date": day.isoformat(), "title": title,
                        "analyst": _text(tds[-1]) if tds else "",
                        "pdf_url": html.unescape(m_pdf.group(1)),
                        "page_url": (f"https://securities.miraeasset.com/bbs/board/message/view.do?messageId={m_view.group(1)}"
                                     f"&messageNumber={m_view.group(2)}&categoryId=1800") if m_view else ""})
        # 한 쪽 10건. 덜 차면 마지막 쪽 · 새 글이 하나도 없으면(같은 쪽 반복) 멈춤
        if got < 10 or len(seen) < page * 10 or page >= 50:
            break
        page += 1
    return out


def list_kiwoom(since: dt.date) -> list[dict]:
    out, page = [], 1
    today = dt.datetime.now(KST).date()
    while True:
        r = _get("POST", "https://bbn.kiwoom.com/research/SResearchAIListAjax",
                 data={"pageNo": page, "stdate": since.strftime("%Y%m%d"), "eddate": today.strftime("%Y%m%d"),
                       "f_keyField": "", "f_key": ""},
                 headers={"X-Requested-With": "XMLHttpRequest", "Referer": "https://bbn.kiwoom.com/research/VMarketAIView"})
        lst = r.json().get("researchList") or []
        for x in lst:
            day = dt.datetime.strptime(x["makeDt"], "%Y.%m.%d").date()
            if day < since:
                continue
            title = (x.get("titl") or "").strip()
            out.append({"id": f'{x["rMenuGb"]}{x["sqno"]}', "date": day.isoformat(), "title": title,
                        "analyst": (x.get("workId") or "").strip(),
                        "pdf_url": f'https://bbn.kiwoom.com/rf{x["rMenuGb"]}{x["sqno"]}',
                        "page_url": "https://www3.kiwoom.com/h/invest/research/VMarketAIView",
                        "ai": title.startswith("[AI"),
                        "extra": {"sector": x.get("tpobNm") or "", "file_name": x.get("attaFileName") or "",
                                  "summary": (x.get("expl") or "").strip()}})
        if len(lst) < 15 or page >= 50:
            break
        page += 1
    return out


def list_ibk(since: dt.date) -> list[dict]:
    r = _get("GET", "https://www.ibks.com/investment/research/overseasBus_list.do")
    h = r.content.decode("euc-kr", "replace")
    items = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", h, re.S):
        m_seq = re.search(r"DetailView\('(\d+)'\)", row)
        m_day = re.search(r'td_type_day">\s*(\d{4}-\d{2}-\d{2})', row)
        if not (m_seq and m_day):
            continue
        day = dt.date.fromisoformat(m_day.group(1))
        if day < since:
            continue
        m_t = re.search(r"DetailView\('\d+'\);\">(.*?)</a>", row, re.S)
        m_w = re.search(r'td_type_wrt">(.*?)</td>', row, re.S)
        items.append({"id": m_seq.group(1), "date": day.isoformat(), "title": _text(m_t.group(1)) if m_t else "",
                      "analyst": _text(m_w.group(1)) if m_w else "",
                      "page_url": f"https://www.ibks.com/investment/research/overseasBus_view.do?seq={m_seq.group(1)}"})
    # 목록 첫 쪽(10건)이 한 달 넘게 걸친다(한 달 0 ~ 3건) — 쪽 넘기기 없이 충분. 첫 쪽이 전부 기간 안이면 알린다
    if len(items) >= 10:
        print(f"::warning::[broker] IBK투자증권 첫 쪽 10건이 모두 {since} 이후 — 둘째 쪽은 안 봄, --days 를 줄여 다시 돌리기")
    for it in items:
        v = _get("GET", it["page_url"]).content.decode("euc-kr", "replace")
        m = re.search(r"download\.jsp\?filepath=([^&\"]+)&(?:amp;)?filename=([^\"&]+\.pdf)", v)
        it["pdf_url"] = f"https://www.ibks.com{m.group(1)}/{m.group(2)}" if m else ""
    return items


def list_hmsec(since: dt.date) -> list[dict]:
    out, page = [], 1
    while True:
        body = json.dumps({"category": "해외주식", "categoryMenu": "58", "query": "", "pageNum": page, "pageSize": 30},
                          ensure_ascii=False).encode("utf-8")
        r = _get("POST", "https://www.hmsec.com/api/v2/investor/oversea/list", data=body,
                 headers={"Content-Type": "application/json; charset=utf-8"})
        res = (r.json().get("data") or {}).get("result") or []
        lst = res[0].get("items", []) if res else []
        old = False
        for x in lst:
            day = dt.date.fromisoformat(x["date"][:10])
            if day < since:
                old = True
                continue
            if not x.get("pdf_file_name"):
                continue
            out.append({"id": x["document_id"], "date": day.isoformat(), "title": (x.get("title") or "").strip(),
                        "analyst": (x.get("analyst") or "").strip(),
                        "pdf_url": f'https://www.hmsec.com/documents/research/{x["pdf_file_name"]}',
                        "page_url": "https://www.hmsec.com/main/investment-information/overseas-research/overseas-stock-reports",
                        "extra": {"category": x.get("category") or "", "summary": _text(x.get("coment") or "")}})
        if old or len(lst) < 30 or page >= 50:
            break
        page += 1
    return out


def list_kiwoom_kr(since: dt.date, menu: str = "CR", view: str = "VAnalCorpView") -> list[dict]:
    """키움증권 기업분석(CR) · 산업분석(CI) — AI 보고서와 같은 목록 몸통. 기업분석 제목 꼴 「종목 (코드): …」."""
    out, page = [], 1
    today = dt.datetime.now(KST).date()
    while True:
        r = _get("POST", f"https://bbn.kiwoom.com/research/SResearch{menu}ListAjax",
                 data={"pageNo": page, "stdate": since.strftime("%Y%m%d"), "eddate": today.strftime("%Y%m%d"),
                       "f_keyField": "", "f_key": ""},
                 headers={"X-Requested-With": "XMLHttpRequest", "Referer": f"https://bbn.kiwoom.com/research/{view}"})
        lst = r.json().get("researchList") or []
        for x in lst:
            day = dt.datetime.strptime(x["makeDt"], "%Y.%m.%d").date()
            if day < since:
                continue
            out.append({"id": f'{x["rMenuGb"]}{x["sqno"]}', "date": day.isoformat(), "title": (x.get("titl") or "").strip(),
                        "analyst": (x.get("workId") or "").strip(),
                        "pdf_url": f'https://bbn.kiwoom.com/rf{x["rMenuGb"]}{x["sqno"]}',
                        "page_url": f"https://www3.kiwoom.com/h/invest/research/{view}",
                        "extra": {"sector": (x.get("tpobNm") or "").strip()}})
        if len(lst) < 15 or page >= 50:
            break
        page += 1
    return out


def list_hmsec_kr(since: dt.date, menus: tuple = ("1", "2")) -> list[dict]:
    """현대차증권 국내 기업산업분석 — categoryMenu 1 = 기업 리포트 · 2 = 기업 노트 · 7 = 산업 리포트 · 8 = 산업 노트."""
    out = []
    for menu in menus:
        page = 1
        while True:
            body = json.dumps({"category": "기업산업분석", "categoryMenu": menu, "query": "", "pageNum": page, "pageSize": 30},
                              ensure_ascii=False).encode("utf-8")
            r = _get("POST", "https://www.hmsec.com/api/v2/investor/domestic/list", data=body,
                     headers={"Content-Type": "application/json; charset=utf-8"})
            res = (r.json().get("data") or {}).get("result") or []
            lst = res[0].get("items", []) if res else []
            old = False
            for x in lst:
                day = dt.date.fromisoformat(x["date"][:10])
                if day < since:
                    old = True
                    continue
                if not x.get("pdf_file_name"):
                    continue
                out.append({"id": x["document_id"], "date": day.isoformat(), "title": (x.get("title") or "").strip(),
                            "analyst": (x.get("analyst") or "").strip(),
                            "pdf_url": f'https://www.hmsec.com/documents/research/{x["pdf_file_name"]}',
                            "page_url": "https://www.hmsec.com/",
                            "extra": {"category": x.get("category") or "", "stock_name": (x.get("stk_name") or "").strip()}})
            if old or len(lst) < 30 or page >= 50:
                break
            page += 1
    return out


def list_ibk_ind(since: dt.date) -> list[dict]:
    """IBK투자증권 기업분석 게시판 — 올라오는 글은 업종 · 이슈 리포트(제목 머리 「[업종]」). 아침 묶음(Morning Brief)은 받지 않는다. 한 쪽 10건, 기간을 벗어날 때까지 쪽을 넘긴다."""
    base = "https://www.ibks.com/investment/research/enterpriseAnalysis"
    items, page, seen = [], 1, set()
    while True:
        r = _get("GET", f"{base}_list.do") if page == 1 else _get("POST", f"{base}_list.do?popup=null", data={"current_page": page})
        h = r.content.decode("euc-kr", "replace")
        got, old = 0, False
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", h, re.S):
            m_seq = re.search(r"enterpriseAnalysisView\('(\d+)'\)", row)
            m_day = re.search(r'td_type_day">\s*(\d{4}-\d{2}-\d{2})', row)
            if not (m_seq and m_day) or m_seq.group(1) in seen:
                continue
            seen.add(m_seq.group(1))
            got += 1
            day = dt.date.fromisoformat(m_day.group(1))
            if day < since:
                old = True
                continue
            m_t = re.search(r"enterpriseAnalysisView\('\d+'\);\">(.*?)</a>", row, re.S)
            m_w = re.search(r'td_type_wrt">(.*?)</td>', row, re.S)
            title = _text(m_t.group(1)) if m_t else ""
            if "Morning Brief" in title:   # 그날 낸 리포트를 다시 모은 아침 묶음 — 같은 논리가 두 번 담긴다
                continue
            m_sec = re.match(r"\[([^\]]{1,20})\]", title)
            items.append({"id": f"EA{m_seq.group(1)}", "date": day.isoformat(), "title": title,
                          "analyst": _text(m_w.group(1)) if m_w else "",
                          "page_url": f"{base}_view.do?seq={m_seq.group(1)}",
                          "extra": {"sector": m_sec.group(1) if m_sec else ""}})
        if old or got == 0 or page >= 20:   # 새 글이 하나도 없으면(같은 쪽 반복) 멈춤
            break
        page += 1
    for it in items:
        v = _get("GET", it["page_url"]).content.decode("euc-kr", "replace")
        m = re.search(r"download\.jsp\?filepath=([^&\"]+)&(?:amp;)?filename=([^\"&]+\.pdf)", v)
        it["pdf_url"] = f"https://www.ibks.com{m.group(1)}/{m.group(2)}" if m else ""
    return items


LISTERS = {"mirae": list_mirae, "mirae_kr": list_mirae_kr, "kiwoom": list_kiwoom, "ibk": list_ibk, "hmsec": list_hmsec,
           "kiwoom_kr": list_kiwoom_kr, "hmsec_kr": list_hmsec_kr,
           "kiwoom_ind": lambda since: list_kiwoom_kr(since, "CI", "VAnalIndustryView"),
           "hmsec_ind": lambda since: list_hmsec_kr(since, ("7", "8")),
           "ibk_ind": list_ibk_ind}


# ---------------------------------------------------------------- 분석 · 기록
#
# index.json            받은 리포트 목록(한 줄 = 한 리포트, 키 "{곳}:{번호}"). status = 끝 · 대기(AI 못 돌림 → 다음 실행에 다시) · 받기 실패
# reports/{YYYY-MM}.jsonl  리포트 표 ① — 한 줄 = 한 리포트(숫자 칸 · 원문 주소 · sha256). 덧붙이기만. board = 기업 · 산업(ver 1 줄은 칸 없음 = 기업)
# claims/{YYYY-MM}.jsonl   논리 표 ② — 한 줄 = 주장 하나(우리 말 요지 · 근거 숫자 · 확인 지표). 덧붙이기만
# 달 = 리포트 날짜의 달. PDF 는 메모리에서만 읽고 버린다(저장 X). 리포트 문장 · 브로커 요약 글은 남기지 않는다.

VER = "3"   # 뽑는 틀 버전(2 = board 칸 · 산업 리포트 게시판 더함, 3 = 글자 없는 PDF 를 pdf_read 로 읽음 · 미래에셋증권 한국 종목 더함) — 칸 · 정의를 바꾸면 올리고 비공개 정의-변경-이력에 한 줄


def load_index(store: str) -> dict:
    p = os.path.join(store, "index.json")
    if not os.path.exists(p):
        return {}
    return {f'{x["broker"]}:{x["id"]}': x for x in json.load(open(p, encoding="utf-8"))}


def save_index(store: str, idx: dict) -> None:
    rows = sorted(idx.values(), key=lambda x: (x["date"], x["broker"], x["id"]), reverse=True)
    tmp = os.path.join(store, "index.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(store, "index.json"))


def append(store: str, kind: str, month: str, rows: list[dict]) -> None:
    if not rows:
        return
    p = os.path.join(store, kind, f"{month}.jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _pool():
    try:
        from llm_chain import LLMPool
        return LLMPool("broker", label="broker-claims")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[broker] AI 사슬을 못 엶 — 숫자만 담고 논리는 대기 ({type(e).__name__}: {str(e)[:120]})")
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True, help="index.json · reports/ · claims/ 를 두는 폴더")
    ap.add_argument("--days", type=int, default=14, help="며칠 전 글까지 볼지(이미 받은 것은 건너뜀)")
    ap.add_argument("--only", default="", help="쉼표로 고르기: " + ",".join(BROKERS))
    ap.add_argument("--ai-max", type=int, default=40, help="이번 실행 AI 호출 상한(리포트 수). 넘는 것은 대기 → 다음 실행")
    ap.add_argument("--dry", action="store_true", help="목록만 보고 받지 않음")
    a = ap.parse_args()

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from extract_facts import extract          # noqa: E402
    from analyze_claims import analyze         # noqa: E402
    from pdf_read import read_text             # noqa: E402
    import home_ip                             # noqa: E402

    home = bool(os.environ.get("HOME_SOURCE_ADDRESS", "").strip())
    if home:
        S.mount("https://www.hmsec.com", home_ip.adapter())
    skip_home = home_ip.on_github() and not home   # 내 PC 에서는 바로 받힌다

    os.makedirs(a.store, exist_ok=True)
    idx = load_index(a.store)
    since = dt.datetime.now(KST).date() - dt.timedelta(days=a.days)
    pick = [b for b in (a.only.split(",") if a.only else BROKERS) if b]
    now = dt.datetime.now(KST).isoformat(timespec="seconds")
    fails = 0

    # 1) 목록 → 새 항목을 index 에 `대기` 로
    for b in pick:
        name = BROKERS[b]
        if b in HOME_ONLY and skip_home:
            print(f"[broker] {name}({b}) = 집 IP 실행이 받음 — 건너뜀")
            continue
        try:
            items = LISTERS[b](since)
        except Exception as e:  # 한 곳이 막혀도 나머지는 받는다
            fails += 1
            print(f"::warning::[broker] {name}({b}) 목록 실패 — {type(e).__name__}: {str(e)[:200]}")
            continue
        new = [it for it in items if f"{b}:{it['id']}" not in idx]
        print(f"[broker] {name}({b}) 목록 {len(items)}건 (since {since}) · 새로 {len(new)}건")
        for it in new:
            if a.dry:
                print(f"  (dry) {it['date']} {it['title'][:70]}")
                continue
            idx[f"{b}:{it['id']}"] = {"broker": b, "broker_name": name, "market": MARKET.get(b, "us"),
                                      **{k: v for k, v in it.items() if k != "extra"},
                                      "tickers": _tickers(it["title"]), "ai": bool(it.get("ai")),
                                      **({"sector": it["extra"]["sector"]} if (it.get("extra") or {}).get("sector") else {}),
                                      "fetched_at": now, "status": "대기"}
    if a.dry:
        return 0

    # 글자가 없어 빈 줄로 끝났던 리포트 — 이제 읽을 수 있으니 다시 대기로(기록은 덧붙이기라 같은 key 의 새 줄이 생긴다 — ver 가 큰 줄이 맞는 줄)
    for x in idx.values():
        if x.get("broker") in READ_PDF and x.get("status") == "끝" and x.get("text_ok") is False:
            x["status"] = "대기"
    for k in REDO:   # 종목 · 의견 칸이 빈 채 담긴 줄(글자가 나오는 미래에셋증권 PDF 에 제목을 안 읽던 때) — 한 번 다시
        if k in idx and idx[k].get("status") == "끝" and idx[k].get("analyzed_at", "") < REDO_BEFORE:
            idx[k]["status"] = "대기"

    # 2) 대기 줄(새 것 + 지난 실행에서 남은 것 + status 없는 옛 줄) — 최근 것부터 받아 분석
    todo = sorted([k for k, x in idx.items() if x.get("status", "대기") == "대기"], key=lambda k: idx[k]["date"], reverse=True)
    pool, ai_used, ai_fail_run = None, 0, 0
    done = waiting = 0
    for key in todo:
        rec = idx[key]
        if rec.get("broker") in HOME_ONLY and skip_home:
            continue   # 대기 그대로 — 집 IP 실행이 받는다
        if not rec.get("pdf_url"):
            rec["status"] = "받기 실패"
            print(f"::warning::[broker] {key} PDF 주소 없음")
            continue
        try:
            r = _get("GET", rec["pdf_url"], headers={"Referer": rec.get("page_url") or ""})
            data = r.content
            if not data.startswith(b"%PDF"):
                raise ValueError(f"PDF 아님({r.headers.get('content-type')}, {len(data)}B)")
        except Exception as e:  # noqa: BLE001
            fails += 1
            print(f"::warning::[broker] {key} PDF 받기 실패 — {type(e).__name__}: {str(e)[:150]}")
            continue   # 대기 그대로 — 다음 실행에 다시
        rec.update({"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        rec.pop("pdf", None)    # 옛 실행이 저장하던 PDF 경로 — 이제 PDF 를 두지 않는다
        rec.pop("extra", None)  # 옛 실행이 담던 증권사 요약 글 — 원문 문장은 남기지 않는다

        try:
            facts = extract(PARSER.get(rec["broker"], rec["broker"]), data)
        except Exception as e:  # noqa: BLE001
            facts = {"text_ok": False, "missing": ["text"], "error": f"{type(e).__name__}: {str(e)[:120]}"}
        text = None
        if not facts.get("text_ok") and rec["broker"] in READ_PDF:
            if ai_used + 2 > a.ai_max or ai_fail_run >= 3:   # 읽기 + 논리 = 2회 — 읽기만 하고 상한에 걸려 버리지 않게
                waiting += 1
                continue
            ai_used += 1
            text, read_model, err = read_text(data)
            if err or len(re.sub(r"\s", "", text)) < 200:
                ai_fail_run += 1
                print(f"::warning::[broker] {key} PDF 읽기 실패 — {err or '읽은 글자가 적음'}")
                waiting += 1
                continue   # 대기 그대로 — 다음 실행에 다시
            facts = extract(PARSER.get(rec["broker"], rec["broker"]), None, text=text)
            facts.update({"read": "pdf_read", "read_model": read_model})
        m = MIRAE_TITLE.match(rec.get("title", "")) if rec["broker"] in READ_PDF and facts.get("text_ok") else None
        if m:   # 제목 = 게시판이 적은 종목 · 의견 — 글자에서 찾은 것보다 먼저(글자가 나오는 PDF 도 같다)
            facts["stock_name"], facts["stock_code"] = m.group(1).strip(), m.group(2).removesuffix(" US")
            facts["rating"] = facts.get("rating") or m.group(3)
            facts["missing"] = [k for k in facts.get("missing") or [] if not facts.get(k)]
        industry = rec["broker"] in INDUSTRY
        if industry and facts.get("text_ok"):
            # 산업 리포트 — 종목 하나의 의견 · 목표가가 아니다. 본문에 나온 아무 종목이 잡히지 않게 숫자 칸을 비운다
            facts = {"text_ok": True, "ai": bool(facts.get("ai")), "stock_name": None, "stock_code": None, "missing": []}

        claims = None
        if facts.get("text_ok"):
            if ai_used >= a.ai_max or ai_fail_run >= 3:
                waiting += 1
                continue   # 대기 그대로 — 숫자도 다음 실행에 같이 담는다(한 리포트 = 한 줄)
            pool = pool or _pool()
            if pool is None:
                waiting += 1
                continue
            ai_used += 1
            try:
                claims = analyze(data, pool, facts=facts, text=text)
                ai_fail_run = 0
            except Exception as e:  # noqa: BLE001
                ai_fail_run += 1
                print(f"::warning::[broker] {key} 논리 뽑기 실패 — {type(e).__name__}: {str(e)[:150]}")
                waiting += 1
                continue

        month = rec["date"][:7]
        base = {"key": key, "broker": rec["broker_name"], "market": rec["market"] if "market" in rec else MARKET.get(rec["broker"], "us"),
                "date": rec["date"], "ai": bool(facts.get("ai") or rec.get("ai")), "stock_code": facts.get("stock_code"), "stock_name": facts.get("stock_name"),
                "board": "산업" if industry else "기업", **({"sector": rec["sector"]} if industry and rec.get("sector") else {})}
        row = {**base, "title": rec.get("title", ""), "analyst": rec.get("analyst", ""), "sector": rec.get("sector", ""),
               "kind": (claims or {}).get("kind", ""), "facts": facts,
               "claims_n": len((claims or {}).get("claims") or []),
               **({k: claims[k] for k in ("dropped_copied", "dropped_numbers", "dropped_invalid", "model", "rewrite_model") if k in claims} if claims else {}),
               "pdf_url": rec["pdf_url"], "page_url": rec.get("page_url", ""), "sha256": rec["sha256"],
               "ver": VER, "analyzed_at": now}
        append(a.store, "reports", month, [row])
        append(a.store, "claims", month, [{**base, "kind": claims.get("kind", ""), "model": claims.get("model"), "ver": VER, **c}
                                          for c in (claims or {}).get("claims") or []])
        rec.update({"status": "끝", "analyzed_at": now, "text_ok": bool(facts.get("text_ok")), "claims_n": row["claims_n"]})
        done += 1
        print(f"  + {rec['date']} {rec['broker_name']} {(facts.get('stock_name') or rec.get('title', ''))[:30]} — "
              f"숫자 빈칸 {len(facts.get('missing') or [])} · 논리 {row['claims_n']}줄" + ("" if facts.get("text_ok") else " (글자 없음)"))

    save_index(a.store, idx)
    left = sum(1 for x in idx.values() if x.get("status") == "대기")
    print(f"[broker] 분석 담음 {done}건 · AI 호출 {ai_used}회(상한 {a.ai_max}) · 대기 {left}건 · 실패 {fails}곳/건 · 전체 기록 {len(idx)}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
