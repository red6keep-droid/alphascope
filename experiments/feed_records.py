"""공식 발표 목록(RSS · Atom) 기록 — 새 글만 그날 덧붙인다. AI 없음.

    python experiments/feed_records.py --rec DIR
    (데일리 리포트 record_day 가 부른다 — 기록 = {rec}/records/feeds/{연}-{월}.jsonl)

받는 곳 (재료 지도 줄):
- 한국은행 보도자료 · 총재 기자간담회 · 금융통화위원회 의사록 (B8-1 한국 · B2-2 · B2-3)
- 재정경제부 보도자료 (B8-3 한국 — 정책브리핑 RSS 는 2026-07 중단)
- 금융위원회 보도자료 · 대통령실 브리핑(B8-3 한국 — RSS 가 없어 목록 화면 첫 쪽을 읽음, HTML_LISTS)
- 미국 SEC 신규 상장 신고서 S-1 · F-1 (A16-3 미국) · 유명 투자자 13F 보유 공개(C⑪-1 — 아래 FAMOUS_13F) —
  SEC 는 연락처 있는 User-Agent 만 받는다: 환경 변수 EDGAR_USER_AGENT(GitHub 시크릿)가 없으면 SEC 목록만 건너뛴다
- 미국 FDA 의약품 허가(A7-1 미국, openFDA — 키 없음) — 최근 14일 허가 · 변경 승인을 신청 번호마다 (feeds 같은 파일, source fda)
- S&P 500 구성 종목(A23-1 미국, 위키백과 표) — 바뀐 날만 records/index/us (구성이 바뀐 날 = 편입 · 편출 날)
줄 = {date(발표 날, 한국 시간), source, feed, id(글 주소), title}. (date, id) 처음 본 것만 — 목록 창(20 ~ 100건)보다
하루 글이 많으면 넘친 글은 빠진다(창 가득이면 경고).
"""

import argparse
import datetime
import email.utils
import os
import sys
import time
import xml.etree.ElementTree as ET

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_records as DR  # noqa: E402

BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
BOK = "https://www.bok.or.kr/portal/bbs/{}"
SEC = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type={}&count=100&output=atom"
FEEDS = [   # (feed 이름, 주소, SEC 인가)
    ("bok_press", BOK.format("B0000552/news.rss?menuNo=200690"), False),      # 한국은행 보도자료(전체)
    ("bok_governor", BOK.format("B0000169/news.rss?menuNo=200059"), False),   # 총재 기자간담회
    ("bok_mpb_minutes", BOK.format("B0000245/news.rss?menuNo=200761"), False),  # 금융통화위원회 의사록
    ("mofe_press", "https://www.mofe.go.kr/com/detailRssTagService.do?bbsId=MOSFBBS_000000000028", False),   # 재정경제부 보도자료
    ("sec_s1", SEC.format("S-1"), True),
    ("sec_f1", SEC.format("F-1"), True),
]
FAMOUS_13F = {   # 유명 투자자 13F(분기 보유 공개) — CIK 는 SEC 회사 이름으로 확인(12-13)
    "berkshire": "0001067983", "pershing_square": "0001336528", "scion_burry": "0001649339", "bridgewater": "0001350694",
    "renaissance": "0001037389", "soros": "0001029160", "duquesne_druckenmiller": "0001536411", "appaloosa": "0001656456",
    "third_point": "0001040273", "greenlight": "0001079114", "baupost": "0001061768", "tiger_global": "0001167483",
    "icahn": "0000921669", "ark": "0001697748",
}
FEEDS += [(f"sec_13f_{k}", f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={c}&type=13F-HR&count=10&output=atom", True)
          for k, c in FAMOUS_13F.items()]
HTML_LISTS = [   # (feed 이름, 목록 주소, 글 주소 앞, 줄 정규식: 글 번호 · 제목 · 날짜)
    ("fsc_press", "https://www.fsc.go.kr/no010101", "https://www.fsc.go.kr/no010101/",
     r'href="/no010101/(\d+)\?[^"]*" title="([^"]*)".*?<div class="day">(\d{4}-\d{2}-\d{2})</div>'),
    ("pres_briefing", "https://www.korea.kr/briefing/presidentList.do", "https://www.korea.kr/briefing/presidentView.do?newsId=",
     r'presidentView\.do\?newsId=(\d+)"[^>]*><strong>(.*?)</strong>.*?<span class="date">(\d{4}\.\d{2}\.\d{2})'),
]
FDA_URL = "https://api.fda.gov/drug/drugsfda.json"
SP500_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"


def _day(s):
    """RSS pubDate · Atom updated · 'YYYY-MM-DD …' → 한국 시간 날짜."""
    s = (s or "").strip()
    if not s:
        return None
    try:
        dt = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return s[:10].replace(".", "-") if len(s) >= 10 and s[4] in "-." else None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=DR.KST)
    return dt.astimezone(DR.KST).date().isoformat()


def parse(text):
    """→ [(title, link, date)] — RSS item · Atom entry 둘 다."""
    root = ET.fromstring(text)
    out = []
    for it in root.iter():
        if it.tag.split("}")[-1] not in ("item", "entry"):
            continue
        f = {c.tag.split("}")[-1]: c for c in it}
        title = (f["title"].text if f.get("title") is not None else "") or ""
        link = f.get("link")
        href = (link.get("href") or link.text or "") if link is not None else ""
        when = next((f[k].text for k in ("pubDate", "updated", "published", "date") if f.get(k) is not None and f[k].text), "")
        if href:
            out.append((" ".join(title.split()), href.strip(), _day(when)))
    return out


def fda_rows(days=14):
    """openFDA 의약품 허가 — 최근 days 일에 상태가 정해진 신청(신규 · 변경)."""
    end = datetime.datetime.now(DR.KST).date()
    start = end - datetime.timedelta(days=days)
    q = f"submissions.submission_status_date:[{start:%Y%m%d} TO {end:%Y%m%d}]"
    out, skip = [], 0
    while skip < 1000:
        j = requests.get(FDA_URL, params={"search": q, "limit": 100, "skip": skip}, timeout=30).json()
        res = j.get("results") or []
        for r in res:
            prods = sorted({p.get("brand_name") for p in r.get("products") or [] if p.get("brand_name")})
            for sub in r.get("submissions") or []:
                d = sub.get("submission_status_date") or ""
                if len(d) == 8 and f"{start:%Y%m%d}" <= d <= f"{end:%Y%m%d}":
                    out.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "fda", "feed": "fda_drugs",
                                "id": f"fda/{r.get('application_number')}/{sub.get('submission_type')}{sub.get('submission_number')}",
                                "title": f"{r.get('sponsor_name')} · {', '.join(prods)[:120]}",
                                "sponsor": r.get("sponsor_name"), "type": sub.get("submission_type"), "status": sub.get("submission_status"),
                                "class": sub.get("submission_class_code_description")})
        skip += 100
        if skip >= int((j.get("meta") or {}).get("results", {}).get("total") or 0):
            break
    return out


def holdings_13f(rec, rows, sec_ua):
    """13F 목록 줄마다 보유 내역(infotable XML)을 받아 records/13f/{투자자}/{접수 번호}.json.gz 에 한 번만 둔다.
    목록 창(투자자마다 최근 10건) 안에서 아직 없는 것만 — 첫 실행은 약 140건(약 1.5MB) 한 번. 받은 건수."""
    import gzip
    import json
    got = 0
    by = {}
    for r in rows:
        if r["feed"].startswith("sec_13f_"):
            by.setdefault(r["feed"][8:], []).append(r)
    for who, rs in by.items():
        d = os.path.join(rec, "records", "13f", who)
        have = set(os.listdir(d)) if os.path.isdir(d) else set()
        for r in rs:
            m = __import__("re").search(r"/data/(\d+)/(\d{18})/", r["id"])
            if not m or f"{m.group(2)}.json.gz" in have:
                continue
            base = f"https://www.sec.gov/Archives/edgar/data/{m.group(1)}/{m.group(2)}"
            try:
                time.sleep(0.15)
                items = requests.get(f"{base}/index.json", headers={"User-Agent": sec_ua}, timeout=25).json()["directory"]["item"]
                xml = next((x["name"] for x in items if x["name"].endswith(".xml") and x["name"] != "primary_doc.xml"), None)
                if not xml:
                    continue
                time.sleep(0.15)
                root = ET.fromstring(requests.get(f"{base}/{xml}", headers={"User-Agent": sec_ua}, timeout=60).content)
            except Exception as e:  # noqa: BLE001
                print(f"::warning::[13F] {who} {m.group(2)} 실패: {type(e).__name__}")
                continue
            hold = []
            for it in root.iter():
                if it.tag.split("}")[-1] != "infoTable":
                    continue
                f = {c.tag.split("}")[-1]: c for c in it.iter()}
                txt = lambda k: (f[k].text or "").strip() if f.get(k) is not None else None   # noqa: E731
                hold.append({"name": txt("nameOfIssuer"), "cusip": txt("cusip"), "value": txt("value"),
                             "shares": txt("sshPrnamt"), "kind": txt("sshPrnamtType"), "put_call": txt("putCall")})
            os.makedirs(d, exist_ok=True)
            with gzip.open(os.path.join(d, f"{m.group(2)}.json.gz"), "wt", encoding="utf-8") as fh:
                json.dump({"investor": who, "filed": r["date"], "url": r["id"], "holdings": hold}, fh, ensure_ascii=False)
            got += 1
    return got


def wiki_members(url):
    """위키백과 구성 종목 표(id=constituents)의 종목 기호 칸."""
    import re
    h = requests.get(url, headers={"User-Agent": "Newfact data-records"}, timeout=30).text
    i = h.find('id="constituents"')
    if i < 0:
        return []
    t = h[i:h.find("</table>", i)]
    strip = lambda x: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)).strip()   # noqa: E731
    heads = [strip(x) for x in re.findall(r"<th[^>]*>(.*?)</th>", t, re.S)]
    col = next((k for k, x in enumerate(heads) if x.lower() in ("symbol", "ticker")), 0)
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(tds) > col and strip(tds[col]):
            out.append(strip(tds[col]))
    return out


def html_list(url, base, pat):
    """목록 화면 첫 쪽 → [(제목, 글 주소, 날짜)]."""
    import html as H
    import re
    t = requests.get(url, headers={"User-Agent": BROWSER}, timeout=25).text
    return [(H.unescape(" ".join(title.split())), base + no, day.replace(".", "-"))
            for no, title, day in re.findall(pat, t, re.S)]


def record(rec):
    """공시 · 발표 목록(RSS · HTML · FDA · SEC 13F · S&P 500 구성)을 받아 feeds 기록에 새 줄을 적는다."""
    sec_ua = os.environ.get("EDGAR_USER_AGENT", "").strip()
    rows, notes = [], [] if sec_ua else ["SEC 목록 건너뜀(EDGAR_USER_AGENT 없음)"]
    for name, url, is_sec in FEEDS:
        if is_sec and not sec_ua:
            continue
        try:
            if is_sec:
                time.sleep(0.15)   # SEC 초당 10번 안
            r = requests.get(url, headers={"User-Agent": sec_ua if is_sec else BROWSER}, timeout=25)
            r.raise_for_status()
            items = parse(r.content)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::[발표 목록] {name} 실패: {type(e).__name__}")
            continue
        for title, link, day in items:
            rows.append({"date": day or DR.today(), "source": name.split("_")[0], "feed": name, "id": link, "title": title})
        notes.append(f"{name} {len(items)}")
        days = sorted(d for _, _, d in items if d)
        if len(items) >= 100 and days and days[0] >= (datetime.datetime.now(DR.KST).date() - datetime.timedelta(days=2)).isoformat():
            print(f"::warning::[발표 목록] {name} 창 가득({len(items)}, 이틀 안 글로만) — 넘친 글이 빠졌을 수 있음")
    for name, url, base, pat in HTML_LISTS:
        try:
            items = html_list(url, base, pat)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::[발표 목록] {name} 실패: {type(e).__name__}")
            continue
        if not items:
            print(f"::warning::[발표 목록] {name} 0건 — 화면 모양이 바뀌었을 수 있음")
        rows += [{"date": d, "source": name.split("_")[0], "feed": name, "id": link, "title": title} for title, link, d in items]
        notes.append(f"{name} {len(items)}")
        if len(items) >= 10 and len({d for _, _, d in items}) == 1:
            print(f"::warning::[발표 목록] {name} 첫 쪽이 전부 같은 날 — 넘친 글이 빠졌을 수 있음")
    try:
        fda = fda_rows()
        rows += fda
        notes.append(f"fda {len(fda)}")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[발표 목록] fda 실패: {type(e).__name__}")
    n = DR.append_new(rec, "feeds", rows)
    print(f"[발표 목록] {' · '.join(notes)} · 새로 적음 {n}")
    if sec_ua:
        try:
            print(f"[13F] 보유 내역 새로 {holdings_13f(rec, rows, sec_ua)}건")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::[13F] 실패: {type(e).__name__}")
    try:
        sp = wiki_members(SP500_URL)
        if len(sp) >= 490:   # 표 모양이 바뀌어 덜 읽히면 적지 않는다(가짜 편출 막기)
            print(f"[지수 구성] S&P 500 {len(sp)}종목 · 바뀐 것 {DR.append_changed(rec, 'index/us', {'sp500': sorted(sp)}, 'wiki')}줄")
        else:
            print(f"::warning::[지수 구성] S&P 500 {len(sp)}종목만 읽힘 — 적지 않음")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[지수 구성] S&P 500 실패: {type(e).__name__}")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    record(ap.parse_args().rec)
