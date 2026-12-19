"""종목별 야후 등급 변경 · 실적 일정을 야후 아시아 서버에서 받아 JSON 으로 남긴다 — cause_day.py 가 판정할 종목을 넘겨 부른다.

    python experiments/cause-records/yahoo_tables.py SYM1,SYM2 --out tables.json

왜 아시아 서버: 미국 서버의 등급 변경 표는 11월 중순 뒤 줄이 비어 있다(experiments/yahoo_asia.py 참고).
왜 따로 프로세스: yfinance 는 세션 · 쿠키를 프로세스 전체에 하나로 붙잡는다. 판정 프로세스의 일봉 · 1시간 받기와 섞이지 않게
캐시 폴더를 새로 잡고 첫 접속부터 아시아 서버 세션으로 나간다.
"""
import argparse
import json
import os
import sys
import tempfile

import yfinance as yf

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from yahoo_asia import session  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("syms")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    yf.set_tz_cache_location(tempfile.mkdtemp(prefix="yf-asia-"))  # 쿠키 · 시간대 캐시를 새로
    s = session()  # 아시아 주소를 못 구하면 멈춤 — 판정하지 않고 다음 실행이 이어 감
    out = {}
    for sym in [x for x in a.syms.split(",") if x]:
        t = yf.Ticker(sym.replace(".", "-"), session=s)
        row = {}
        try:
            u = t.upgrades_downgrades
            row["ud"] = [] if u is None else [{"t": str(i), **{k: (None if v != v else v) for k, v in r.items()}} for i, r in u.iterrows()]
        except Exception as e:  # noqa: BLE001
            row["ud_err"] = str(e)[:200]
        try:
            e = t.get_earnings_dates(limit=12)
            row["earn"] = [] if e is None else [str(x) for x in e.index]
            row["eps"] = [] if e is None else [{"t": str(i), "est": r.get("EPS Estimate"), "rep": r.get("Reported EPS")} for i, r in e.iterrows()]   # 재료 방향(예상 대비)
        except Exception as e:  # noqa: BLE001
            row["earn_err"] = str(e)[:200]
        out[sym] = row
        top = max(row.get("ud") or [{}], key=lambda r: r.get("t") or "")
        print(f"  {sym} 등급 변경 {len(row.get('ud') or [])}줄 · 맨 위 {top.get('t')} {top.get('Firm')} {top.get('Action')} · 실적 {len(row.get('earn') or [])}", flush=True)
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, default=str)
    print("야후 아시아 서버", len(out), "종목 · 등급 변경 못 받음", sum("ud_err" in r for r in out.values()))


if __name__ == "__main__":
    main()
