"""증권사 해외(미국) 종목 리포트 받기 — 로그인 없이 · robots 에 걸리지 않는 네 곳만.

    python experiments/broker-reports/fetch_reports.py --store DIR [--days 14] [--only mirae,kiwoom] [--dry]

받는 곳 (2026-12-09 조사, 비공개 시장-전망-리포트-기획.md 0절 표)
  mirae   미래에셋증권  기업분석 게시판(categoryId=1800)을 제목 "US" 로 검색 → /bbs/download/{번호}.pdf
  kiwoom  키움증권      AI 보고서 게시판 목록 JSON → bbn.kiwoom.com/rf{메뉴}{번호}   (제목이 「[AI …」 면 ai=true)
  ibk     IBK투자증권   해외기업분석 목록 HTML → 상세 페이지의 PDF 이름 → /files/tradeinfo/overseasreport/{이름}
  hmsec   현대차증권    해외주식 리포트 목록 JSON → /documents/research/{이름}

쓰는 자리 = --store (워크플로에선 비공개 상태 저장소 alphascope-state 의 broker-reports 브랜치)
  index.json                          받은 리포트 전부(한 줄 = 한 리포트). 키 = "{증권사}:{번호}" — 이미 있으면 다시 받지 않는다
  pdf/{증권사}/{YYYY-MM}/{날짜}_{번호}.pdf   원문 PDF
PDF 는 저작물이라 공개 저장소 · gh-pages · 실행 artifact 에 올리지 않는다. 내부 분석 재료로만(원문을 싣지 않음).

AI 0 · Blogger 0 · gh-pages 0. 요청 사이 2초 쉼. 한 곳이 실패해도 나머지는 받는다(실패 줄은 ::warning::).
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
BROKERS = {"mirae": "미래에셋증권", "kiwoom": "키움증권", "ibk": "IBK투자증권", "hmsec": "현대차증권"}
# 제목 속 미국 종목 표시: "(CRDO US/매수)" · "(SBUX.US)" · "[NVIDIA]" 는 못 잡음(빈 칸으로 둔다)
TICKER_RE = re.compile(r"\b([A-Z][A-Z0-9.\-]{0,9})(?:\.| )US\b")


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
    return r


def _tickers(title: str) -> list[str]:
    return sorted(set(TICKER_RE.findall(title)))


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


# ---------------------------------------------------------------- 증권사별 목록 → 항목 [{id, date, title, analyst, pdf_url, page_url, extra}]

def list_mirae(since: dt.date) -> list[dict]:
    out, page, seen = [], 1, set()
    today = dt.datetime.now(KST).date()
    while True:
        # 쪽 넘김은 사이트 쪽 링크와 같은 묶음(listType · startId · startPage · curPage · direction)이 있어야 먹는다 — curPage 만 주면 늘 첫 쪽
        r = _get("GET", "https://securities.miraeasset.com/bbs/board/message/list.do",
                 params={"categoryId": "1800", "searchType": "2", "searchText": "US",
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
    return [x for x in out if _tickers(x["title"])]   # "US" 검색은 본문 · 다른 말에도 걸린다 — 제목에 미국 종목 표시가 있는 것만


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


LISTERS = {"mirae": list_mirae, "kiwoom": list_kiwoom, "ibk": list_ibk, "hmsec": list_hmsec}


# ---------------------------------------------------------------- 받기 · 기록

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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True, help="index.json · pdf/ 를 두는 폴더")
    ap.add_argument("--days", type=int, default=14, help="며칠 전 글까지 볼지(이미 받은 것은 건너뜀)")
    ap.add_argument("--only", default="", help="쉼표로 증권사 고르기: " + ",".join(BROKERS))
    ap.add_argument("--dry", action="store_true", help="목록만 보고 PDF 는 받지 않음")
    a = ap.parse_args()

    os.makedirs(a.store, exist_ok=True)
    idx = load_index(a.store)
    since = dt.datetime.now(KST).date() - dt.timedelta(days=a.days)
    pick = [b for b in (a.only.split(",") if a.only else BROKERS) if b]
    now = dt.datetime.now(KST).isoformat(timespec="seconds")
    total_new = fails = 0

    for b in pick:
        name = BROKERS[b]
        try:
            items = LISTERS[b](since)
        except Exception as e:  # 한 곳이 막혀도 나머지는 받는다
            fails += 1
            print(f"::warning::[broker] {name} 목록 실패 — {type(e).__name__}: {str(e)[:200]}")
            continue
        new = [it for it in items if f"{b}:{it['id']}" not in idx]
        print(f"[broker] {name} 목록 {len(items)}건 (since {since}) · 새로 {len(new)}건")
        for it in new:
            if not it.get("pdf_url"):
                print(f"::warning::[broker] {name} {it['id']} PDF 주소 없음 — {it['title'][:40]}")
                continue
            rec = {"broker": b, "broker_name": name, **{k: v for k, v in it.items() if k != "extra"},
                   "tickers": _tickers(it["title"]), "ai": bool(it.get("ai")), "fetched_at": now, **({"extra": it["extra"]} if it.get("extra") else {})}
            if a.dry:
                print(f"  (dry) {it['date']} {it['title'][:70]}")
                continue
            try:
                r = _get("GET", it["pdf_url"], headers={"Referer": it.get("page_url") or ""})
            except Exception as e:
                fails += 1
                print(f"::warning::[broker] {name} {it['id']} PDF 받기 실패 — {type(e).__name__}: {str(e)[:150]}")
                continue
            data = r.content
            if not data.startswith(b"%PDF"):
                fails += 1
                print(f"::warning::[broker] {name} {it['id']} PDF 아님({r.headers.get('content-type')}, {len(data)}B) — 건너뜀")
                continue
            rel = f"pdf/{b}/{it['date'][:7]}/{it['date']}_{re.sub(r'[^0-9A-Za-z_-]', '_', it['id'])}.pdf"
            path = os.path.join(a.store, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            rec.update({"pdf": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            idx[f"{b}:{it['id']}"] = rec
            total_new += 1
            print(f"  + {it['date']} {it['title'][:70]} ({len(data) // 1024}KB)")

    if not a.dry:
        save_index(a.store, idx)
    print(f"[broker] 새로 받음 {total_new}건 · 실패 {fails}곳/건 · 전체 기록 {len(idx)}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
