"""한국 공시 접수 시각 — DART 날짜별 공시 화면에서 받아 기록에 덧붙인다.

DART OpenAPI 목록에는 접수 날짜만 있고 시각이 없다. 날짜별 화면(dsac001)에는 분 단위 시각이 있다.
받는 것은 목록 줄뿐이고 공시 원문은 열지 않는다. 쪽 사이 1초 · 세 번 실패하면 멈춘다(막힌 것일 수 있음).
접수 시각은 사슬 줄 · 판정 기록부가 장중인지 마감 뒤인지(한국 15:30)를 가르는 데 쓴다.

    쓰기  records/filing_times/kr/{연}-{월}.jsonl   날 · 접수 번호(id = `kr/{번호}` — 공시 기록과 같은 열쇠) · 시각 · 회사 이름.
                                              덧붙이기만 — 이미 적은 줄은 건너뛴다. 우리 종목 밖 공시도 전부 적는다
                                              (보고서 이름 · 그 밖은 접수 번호로 DART 에서 다시 받을 수 있어 적지 않는다)
    읽기  times_of(rec) → {(날, 접수 번호): "HH:MM"}  공시 기록(disclosure_records)이 줄에 time 칸을 붙일 때 쓴다

    python experiments/kr_filing_times.py --rec /tmp/qrec            오늘 포함 4일(KST)
    python experiments/kr_filing_times.py --rec /tmp/qrec --day 2026-12-17
"""

import argparse
import datetime as dt
import glob
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_records as DR  # noqa: E402

URL = "https://dart.fss.or.kr/dsac001/search.ax"
KST = dt.timezone(dt.timedelta(hours=9))


def ua():
    """우리를 밝히는 이름 — 연락처는 공개 문의 메일(환경 변수), 없으면 이름 · 주소만."""
    m = re.search(r"[\w.+-]+@[\w.-]+", os.environ.get("CONTACT_USER_AGENT") or os.environ.get("EDGAR_USER_AGENT") or "")
    return "Newfact/1.0 (+https://www.newfact.app" + (f"; {m.group(0)})" if m else ")")


def clean(s):
    """HTML 태그를 지우고 HTML 문자를 풀고 연속 공백을 한 칸으로 줄인 글을 돌려준다."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def fetch(day, page):
    """그날 공시 목록의 한 쪽 HTML 을 받는다. 실패하면 간격을 두고 세 번까지 다시 받고, 그래도 안 되면 RuntimeError."""
    body = urllib.parse.urlencode({"currentPage": page, "maxResults": 100, "maxLinks": 10, "sort": "", "series": "",
                                   "pageGrouping": "", "mdayCnt": 0, "selectDate": day.strftime("%Y.%m.%d"),
                                   "textCrpCik": ""}).encode()
    req = urllib.request.Request(URL, data=body, headers={"User-Agent": ua()})
    err = None
    for wait in (0, 5, 20):
        time.sleep(wait)
        try:
            return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001 — 세 번 안 되면 멈춘다
            err = e
    raise RuntimeError(f"{day} {page}쪽 받기 실패: {err}")


def parse(text, day):
    """날짜별 화면 한 쪽 → (줄 목록, 전체 쪽 수)."""
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, flags=re.S):
        td = re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S)
        m = re.search(r"rcpNo=(\d+)", tr)
        if len(td) < 4 or not m:
            continue
        name = clean(re.sub(r"<span class=\"tagCom_[\s\S]*?</span>", "", td[1]))
        rows.append({"date": day.isoformat(), "source": "dart_times", "id": f"kr/{m.group(1)}", "no": m.group(1),
                     "time": clean(td[0]), "name": name})
    pages = re.search(r"\[\d+/(\d+)\]", text)
    return rows, int(pages.group(1)) if pages else 1


def day_rows(day, known=()):
    """하루치 줄. 화면은 시각 내림차순(1쪽이 가장 늦은 시각)이라, 이미 적은 접수 번호가 나온 쪽까지만 읽고 멈춘다 —
    그 뒤 쪽은 모두 이미 받은 줄이다. 첫 회차는 그날 전부(쪽 수만큼) · 그다음 회차는 새로 올라온 공시만."""
    rows, page, pages = [], 1, 1
    while page <= pages:
        got, pages = parse(fetch(day, page), day)
        rows += got
        if any(r["no"] in known for r in got):   # 그 쪽은 끝까지 읽고 멈춘다(같은 시각 여러 건의 순서가 흔들려도 안 놓치게)
            break
        page += 1
        if page <= pages:
            time.sleep(1)
    return rows


def times_of(rec):
    """기록된 접수 시각 → {(날, 접수 번호): "HH:MM"}. 공시 기록이 줄에 붙일 때 쓴다.
    정정이 원 접수 번호를 그대로 들고 다른 날 화면에 다시 나오는 줄이 있어(11-13 화면 1,579줄 중 13줄) 날까지 맞춘다 —
    날이 다르면 붙이지 않는다(틀린 시각보다 빈 칸이 낫다)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(rec, "records", "filing_times", "kr", "*.jsonl"))):
        try:
            with open(p, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        if r.get("no") and r.get("time") and r.get("date"):
                            out[(r["date"], r["no"])] = r["time"]
        except (OSError, ValueError):
            continue
    return out


def record(rec, days=None):
    """최근 4일(또는 주어진 날)의 공시 접수 시각 줄을 받아 filing_times 기록에 새로 적고, 새로 적은 줄 수를 돌려준다."""
    today = dt.datetime.now(KST).date()
    # 그날 공시는 회차마다 늘어난다 · 지난 늦은 공시도 한 번 더 채운다. 오늘 포함 4일 — 금요일 마지막 회차 뒤 공시를
    # 월요일 회차가 채우게(어제 · 오늘만이면 금요일 저녁 줄이 빠진다). 이미 받은 날은 이미 적은 번호가 나온 쪽에서 멈춰 1쪽 남짓.
    days = days or [today - dt.timedelta(days=k) for k in (3, 2, 1, 0)]
    known = {no for _, no in times_of(rec)}
    rows, fail = [], 0
    for d in days:
        try:
            rows += day_rows(d, known)
        except Exception as e:  # noqa: BLE001 — 시각이 없어도 공시 기록 · 사슬은 그대로 돈다
            fail += 1
            print(f"::warning::[접수 시각] {d} 못 받음 — {type(e).__name__}: {e}")
    n = DR.append_new(rec, "filing_times/kr", rows)
    print(f"[접수 시각] 받은 줄 {len(rows)} · 새로 적음 {n} · 못 받은 날 {fail}")
    return n


def main():
    """명령줄 진입점. --day 로 준 날(없으면 어제 · 오늘)의 접수 시각을 기록한다."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--day", action="append", default=[], help="YYYY-MM-DD (없으면 어제 · 오늘)")
    a = ap.parse_args()
    try:
        record(a.rec, [dt.date.fromisoformat(x) for x in a.day] or None)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::접수 시각 기록 실패 — {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
