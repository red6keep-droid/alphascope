"""미국 종목 하루 공매도 거래량 — FINRA Reg SHO 일별 파일(무료 · 키 없음)을 받아 우리 종목만 그날 기록에 덧붙인다.

    python experiments/us_short_records.py --rec DIR --syms AAPL,NVDA [--days 7]
    (collect_quick 이 미국 실행에서 부른다 — 기록 = {rec}/records/short/us/{연}-{월}.jsonl)

파일 = https://cdn.finra.org/equity/regsho/daily/CNMSshvol{YYYYMMDD}.txt (FINRA 보고 시설 합계 — 거래소 자체 체결은 빠짐,
그래서 `전체 거래량` 은 시장 전체 거래량보다 작다. 비중 = 공매도 ÷ 이 파일의 전체). 미국 장 마감 뒤 저녁에 나온다.
실행마다 최근 --days 일을 다시 묻고 (날짜, 종목) 처음 본 값만 적는다. 잔고(월 2번)는 기존 상세 값 기록이 맡는다.
"""

import argparse
import datetime
import os
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_records as DR  # noqa: E402

URL = "https://cdn.finra.org/equity/regsho/daily/CNMSshvol{}.txt"


def record(rec, syms, days=7):
    """미국 공매도 일별 자료(FINRA)를 최근 days 일(주말 제외) 받아 종목별 기록을 덧붙이고, 새로 적은 줄 수를 돌려준다."""
    want = {s.upper().replace("-", "/").replace(".", "/"): s for s in syms if s and not s.startswith("^")}   # FINRA 는 BRK/B 꼴 → 기록은 우리 기호
    if not rec or not want:
        return 0
    rows, got_days = [], []
    today = datetime.datetime.now(DR.KST).date()
    for i in range(days, -1, -1):
        d = today - datetime.timedelta(days=i)
        if d.weekday() >= 5:
            continue
        try:
            r = requests.get(URL.format(d.strftime("%Y%m%d")), timeout=30)
            time.sleep(0.3)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::[미국 공매도] {d} 실패: {type(e).__name__}")
            continue
        if r.status_code != 200:
            continue
        n0 = len(rows)
        for line in r.text.splitlines()[1:]:
            p = line.split("|")
            if len(p) < 5 or p[1] not in want:
                continue
            try:
                sv, ex, tv = float(p[2]), float(p[3]), float(p[4])
            except ValueError:
                continue
            rows.append({"date": f"{p[0][:4]}-{p[0][4:6]}-{p[0][6:]}", "source": "finra", "id": want[p[1]], "short_vol": round(sv),
                         "exempt_vol": round(ex), "total_vol": round(tv), "short_pct": round(sv / tv * 100, 2) if tv else None})
        if len(rows) > n0:
            got_days.append(d.strftime("%m-%d"))
    n = DR.append_new(rec, "short/us", rows)
    print(f"[미국 공매도] 받은 날 {' '.join(got_days) or '없음'} · 우리 종목 줄 {len(rows)} · 새로 적음 {n}")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--syms", required=True)
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    record(a.rec, a.syms.split(","), a.days)
