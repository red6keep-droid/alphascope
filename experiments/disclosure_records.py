"""공시 기록 — 며칠 창 작업 파일(한국 dart_list.json · 미국 edgar_us.json)이 지우기 전에 줄마다 덧붙인다.

작업 파일은 8일이 지나면 줄을 지운다. 그 전에 같은 실행이 받은 줄을 그대로 옮겨 적는다 — 새 수집 · AI 0.
    records/disclosures/kr/YYYY-MM.jsonl   한국 공시 — 접수일 · 종목 코드 · 보고서 이름 · 접수 번호 · 접수 시각(DART 공시 목록 + 날짜별 화면 kr_filing_times)
    records/disclosures/us/YYYY-MM.jsonl   미국 공시 — 8-K(항목 번호가 든 제목) · Form 4(거래자 · 매수 매도) · 접수 시각 · 우리가 붙인 방향(direction · area)
                                           + 사슬 서식(edgar_more_us.json — 합병 · 공개매수 · 발행 조건 · 상장폐지 · 분기 보고서 …, 보고 기간 period)
                                           + 정식 종목의 8-K · Form 4(edgar_full_us.json)
줄 = {date, source, id, seen, ...원래 칸}. date = 접수일(달 파일을 가름), seen = 우리가 처음 적은 날(한국 시간).
이미 있는 id(한국 = 접수 번호 · 미국 = 종목:접수 번호)는 건너뛴다 — 처음 본 날 · 그때 붙인 방향을 고쳐 쓰지 않는다.
저장 위치 = 비공개 alphascope-state 의 quick-records 브랜치(덮어쓰지 않음, quick-data 실행이 올린다).
실패해도 다른 단계는 계속.

    python experiments/disclosure_records.py --rec /tmp/qrec --kr /tmp/qcache/dart_list.json --kr experiments/kr-stocks/data/dart_list.json --us /tmp/qcache/edgar_us.json --us /tmp/qcache/edgar_full_us.json --us /tmp/qcache/edgar_more_us.json
"""

import argparse
import datetime
import json
import os
import sys

KST = datetime.timezone(datetime.timedelta(hours=9))


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def kr_rows(window, times=None):
    """dart_list.json {days: {YYYYMMDD: [{c, t, no, d}]}} → 기록 줄.
    times = {(날, 접수 번호): "HH:MM"}(kr_filing_times) — 있는 줄에만 time 칸을 붙인다(DART 목록에는 시각이 없다)."""
    out = []
    for key, src in (("days", "dart"), ("stake_days", "dart_stake")):   # stake = 지분 공시(대량보유 · 임원 소유) — 화면엔 없음, 기록만
        for rows in ((window or {}).get(key) or {}).values():
            for r in rows or []:
                no, d = r.get("no"), str(r.get("d") or "")
                if not no or len(d) != 8:
                    continue
                day = f"{d[:4]}-{d[4:6]}-{d[6:]}"
                at = (times or {}).get((day, no))
                out.append({"date": day, "source": src, "id": f"kr/{no}",
                            "code": r.get("c"), "title": r.get("t"), "no": no,
                            **({"time": at} if at else {}),
                            **({"filer": r["f"]} if r.get("f") else {})})
    return out


def us_rows(window):
    """edgar_us.json · edgar_full_us.json · edgar_more_us.json {종목:접수 번호: {sym, form, filed, at, url, title, direction, area, emphasis, period}} → 기록 줄."""
    out = []
    for key, r in (window or {}).items():
        filed = str((r or {}).get("filed") or "")[:10]
        if not filed or not isinstance(r, dict):
            continue
        out.append({"date": filed, "source": "edgar", "id": f"us/{key}", **{k: r.get(k) for k in
                    ("sym", "form", "at", "title", "direction", "area", "emphasis", "url")},
                    **({"period": r["period"]} if r.get("period") else {})})
    return out


def append(rec_dir, market, rows, seen):
    """월별 파일에 새 id 만 덧붙인다. 쓴 줄 수."""
    by_month = {}
    for r in rows:
        by_month.setdefault(r["date"][:7], []).append(r)
    n = 0
    for month, new in sorted(by_month.items()):
        path = os.path.join(rec_dir, "records", "disclosures", market, f"{month}.jsonl")
        have = set()
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    try:
                        have.add(json.loads(line).get("id"))
                    except ValueError:
                        continue
        add = []
        for r in sorted(new, key=lambda x: (x["date"], x["id"])):
            if r["id"] in have:
                continue
            have.add(r["id"])
            add.append({**r, "seen": seen})
        if add:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                for r in add:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += len(add)
    return n


def main():
    """명령줄의 한국 · 미국 공시 창 파일을 읽어 시장별로 공시 기록 폴더 rec 에 추가하고 개수를 출력한다. 접수 시각을 못 읽어도 기록은 계속한다."""
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True, help="quick-records 브랜치를 받은 폴더")
    ap.add_argument("--kr", action="append", default=[], help="한국 공시 창 dart_list.json (여럿 가능 — 정식 · 간단)")
    ap.add_argument("--us", action="append", default=[], help="미국 공시 창 edgar_us.json")
    a = ap.parse_args()
    seen = datetime.datetime.now(KST).strftime("%Y-%m-%d")
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import kr_filing_times
        times = kr_filing_times.times_of(a.rec)
    except Exception as e:  # noqa: BLE001 — 시각이 없어도 공시 기록은 그대로
        print(f"::warning::[공시 기록] 접수 시각 못 읽음 — {type(e).__name__}: {e}")
        times = {}
    for market, paths, fn in (("kr", a.kr, lambda w: kr_rows(w, times)), ("us", a.us, us_rows)):
        rows, got = [], 0
        for p in paths:
            w = _load(p)
            if w is None:
                print(f"[공시 기록] {market} 창 파일 없음: {p}")
                continue
            got += 1
            rows += fn(w)
        try:
            n = append(a.rec, market, rows, seen)
            print(f"[공시 기록] {market} 창 {got}개 · 줄 {len(rows)} · 새로 적음 {n}")
        except Exception as e:  # noqa: BLE001 — 기록은 다른 단계를 막지 않는다
            print(f"::warning::[공시 기록] {market} 실패: {e!r}")


if __name__ == "__main__":
    main()
