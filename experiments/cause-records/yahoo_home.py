"""종목별 야후 등급 변경 · 실적 일정을 집 IP 로만 받아 JSON 으로 남긴다 — cause_day.py 가 판정할 종목을 넘겨 부른다.

    HOME_SOURCE_ADDRESS=<VPN 주소> python experiments/cause-records/yahoo_home.py SYM1,SYM2 --out tables.json

왜 따로 프로세스인가: yfinance 는 첫 접속에서 받은 쿠키 · crumb 을 프로세스 안(과 캐시 폴더)에 붙잡아 둔다. 판정 프로세스는
일봉 · 1시간을 GitHub 주소로 먼저 받으므로, 같은 프로세스에서 집 IP 연결로 바꿔도 GitHub 주소로 받은 쿠키가 따라간다
(12-12 CI 시험: VPN 을 열어도 등급 변경 표의 최근 줄이 비었음). 여기서는 캐시 폴더를 새로 잡고 첫 접속부터 집 IP 로 나간다.
"""
import argparse
import json
import os
import sys
import tempfile

import yfinance as yf
from curl_cffi import requests as cr


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("syms")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ip = os.environ.get("HOME_SOURCE_ADDRESS", "").strip()
    if not ip:
        sys.exit("HOME_SOURCE_ADDRESS 없음 — GitHub 주소로 몰래 받지 않는다")
    yf.set_tz_cache_location(tempfile.mkdtemp(prefix="yf-home-"))  # 쿠키 · 시간대 캐시를 새로
    s = cr.Session(impersonate="chrome", interface=ip)
    # 나가는 주소 확인 — 주소는 공개 로그라 찍지 않고 같음 · 다름만
    try:
        home = s.get("https://api.ipify.org", timeout=20).text.strip()
        plain = cr.Session(impersonate="chrome").get("https://api.ipify.org", timeout=20).text.strip()
        want = os.environ.get("VPN_EXPECT", "").strip()
        print("나가는 주소: 집 IP 연결 vs 기본 연결 =", "다름" if home != plain else "같음",
              "· 집 IP 연결 vs 공유기 주소 =", ("같음" if home == want else "다름") if want else "모름", flush=True)
    except Exception as e:  # noqa: BLE001
        print("나가는 주소 확인 실패", type(e).__name__, flush=True)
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
        except Exception as e:  # noqa: BLE001
            row["earn_err"] = str(e)[:200]
        out[sym] = row
        top = (row.get("ud") or [{}])[0]
        print(f"  {sym} 등급 변경 {len(row.get('ud') or [])}줄 · 맨 위 {top.get('t')} {top.get('Firm')} {top.get('Action')} · 실적 {len(row.get('earn') or [])}", flush=True)
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, default=str)
    print("집 IP 야후", len(out), "종목 · 등급 변경 못 받음", sum("ud_err" in r for r in out.values()))


if __name__ == "__main__":
    main()
