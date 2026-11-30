"""한국 휴장일 자동 대조 — 한국투자증권 `국내휴장일조회`(거래소 달력)와 공용 장 달력(market_calendar)을 앞으로 두 달치 맞춰 본다.

    HOME_SOURCE_ADDRESS=<VPN 주소> python experiments/tools/holiday_check.py   # GitHub(home-ip.yml, 월요일만)
    python experiments/tools/holiday_check.py                                  # 로컬(.env 의 KIS 키)

왜: 임시공휴일 · 새로 생긴 공휴일(2026 노동절 · 제헌절)처럼 장 달력 표에 빠진 날은 실행을 멈추진 않지만
장날로 잘못 보고 종가를 기다리거나 `발행 누락`으로 찍힌다. 거래소는 임시공휴일을 1~3주 전에 공지하므로 매주 두 달치를 보면 미리 잡힌다.
두 달로 자르는 까닭: 한국투자증권은 1년 넘게 앞까지 답하지만 먼 날은 거래소 연간 공지 전 기본 공휴일만 있다
(2026-11-30 조회: 2027-05-03 · 07-19 대체공휴일이 아직 개장으로 나옴) — 멀리까지 보면 거짓 알림이 난다.

어긋나면 Slack 운영 알림 한 번(notify.event) — 날짜 · 거래소 답 · 우리 표 답. 고칠 곳 = market_calendar.KR_HOLIDAYS · KR_EXAM_DAYS.
한국투자증권 값은 화면에 싣지 않는다(대조만). 실행마다 토큰 1번(폰 알림 1번) · 호출 3~4번.
"""

import datetime as dt
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import market_calendar as MC  # noqa: E402
import notify  # noqa: E402

KST = ZoneInfo("Asia/Seoul")
DAYS = 62
BASE = "https://openapi.koreainvestment.com:9443"   # 휴장일 조회는 실전 서버만
PATH = "/uapi/domestic-stock/v1/quotations/chk-holiday"


def _session():
    if os.environ.get("GITHUB_ACTIONS") == "true":
        import home_ip   # GitHub 주소로 몰래 나가지 않게 — VPN 주소 없으면 예외
        return home_ip.session()
    import requests
    return requests.Session()


def fetch(sess, start, end):
    """start ~ end 날짜별 개장 여부 {YYYY-MM-DD: True/False}. 한 번에 약 24일씩 와서 다음 날부터 다시 부른다."""
    key, sec = os.environ["KIS_APP_KEY"], os.environ["KIS_APP_SECRET"]
    tok = sess.post(BASE + "/oauth2/tokenP", json={"grant_type": "client_credentials", "appkey": key, "appsecret": sec},
                    timeout=15).json().get("access_token")
    if not tok:
        raise RuntimeError("토큰 거절")
    hdr = {"content-type": "application/json; charset=utf-8", "authorization": "Bearer " + tok, "appkey": key,
           "appsecret": sec, "tr_id": "CTCA0903R", "custtype": "P"}
    out, day = {}, start
    for _ in range(10):
        j = sess.get(BASE + PATH, params={"BASS_DT": day.strftime("%Y%m%d"), "CTX_AREA_NK": "", "CTX_AREA_FK": ""},
                     headers=hdr, timeout=15).json()
        rows = j.get("output") or []
        if j.get("rt_cd") != "0" or not rows:
            raise RuntimeError("조회 실패")
        for r in rows:
            out[dt.datetime.strptime(r["bass_dt"], "%Y%m%d").date().isoformat()] = r["opnd_yn"] == "Y"
        last = dt.datetime.strptime(rows[-1]["bass_dt"], "%Y%m%d").date()
        if last >= end:
            break
        day = last + dt.timedelta(days=1)
        time.sleep(1)
    return out


def main():
    today = dt.datetime.now(KST).date()
    end = today + dt.timedelta(days=DAYS)
    try:
        kis = fetch(_session(), today, end)
    except Exception as e:  # noqa: BLE001
        notify.event("수집 실패", f"휴장일 대조 — 한국투자증권 휴장일 조회 못 함({type(e).__name__})")
        return
    bad = []
    d = today
    while d <= end:
        iso = d.isoformat()
        if iso in kis:
            ours = MC.is_session("kr", d)
            if kis[iso] != ours:
                bad.append(iso)
                notify.event("휴장일 어긋남",
                             f"{iso} 거래소 = {'개장' if kis[iso] else '휴장'} · 우리 장 달력 = {'개장' if ours else '휴장'} "
                             f"→ market_calendar.KR_HOLIDAYS 확인")
        d += dt.timedelta(days=1)
    print(f"[휴장일 대조] {today} ~ {end} · 거래소 답 {len(kis)}일 · 어긋남 {len(bad)}" + (f": {', '.join(bad)}" if bad else ""))


if __name__ == "__main__":
    main()
