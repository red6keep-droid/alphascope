"""공식 발표 목록(RSS · Atom) 기록 — 새 글만 그날 덧붙인다. AI 없음.

    python experiments/feed_records.py --rec DIR
    (데일리 리포트 record_day 가 부른다 — 기록 = {rec}/records/feeds/{연}-{월}.jsonl)

받는 곳 (재료 지도 줄):
- 한국은행 보도자료 · 총재 기자간담회 · 금융통화위원회 의사록 (B8-1 한국 · B2-2 · B2-3)
- 재정경제부 보도자료 (B8-3 한국 — 정책브리핑 RSS 는 2026-07 중단)
- 미국 SEC 신규 상장 신고서 S-1 · F-1 (A16-3 미국) — SEC 는 연락처 있는 User-Agent 만 받는다:
  환경 변수 EDGAR_USER_AGENT(GitHub 시크릿)가 없으면 SEC 두 목록만 건너뛴다
줄 = {date(발표 날, 한국 시간), source, feed, id(글 주소), title}. (date, id) 처음 본 것만 — 목록 창(20 ~ 100건)보다
하루 글이 많으면 넘친 글은 빠진다(창 가득이면 경고).
"""

import argparse
import datetime
import email.utils
import os
import sys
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


def record(rec):
    sec_ua = os.environ.get("EDGAR_USER_AGENT", "").strip()
    rows, notes = [], []
    for name, url, is_sec in FEEDS:
        if is_sec and not sec_ua:
            notes.append(f"{name} 건너뜀(EDGAR_USER_AGENT 없음)")
            continue
        try:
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
    n = DR.append_new(rec, "feeds", rows)
    print(f"[발표 목록] {' · '.join(notes)} · 새로 적음 {n}")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    record(ap.parse_args().rec)
