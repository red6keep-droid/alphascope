"""주요 일정 — 한 주씩 묶은 증시 일정(휴장 · 조기 폐장 · 경제 지표 · 금리 결정 · 의사록 · 옵션 만기 · 실적). MY 알림 화면이 읽는 schedule.json.

    python experiments/market_schedule.py --date 2026-12-28 [--briefing 묶음.json]   # 화면에 찍어 보기

- 날짜 · 시각은 한국 시간. 새벽에 나오는 미국 발표는 한국 날짜로 옮긴다. 장이 일찍 닫는 날은 그 장의 날짜에 두고 시각만 `다음 날` 로 적는다.
- 한국 · 미국 발표 일정은 주간 시황과 같은 함수(build_weekly) · 일본 · 홍콩 장은 exchange_calendars. 새 수집 · AI 0.
- US_BOND_EARLY = 미국 채권시장이 14:00(뉴욕)에 닫는 날. SIFMA 공지를 확인한 날만 적는다(없는 날은 일정에 안 나옴).
"""
import argparse
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import market_calendar as MC  # noqa: E402

V, WEEKS = 1, 3   # 이번 주 · 다음 주 · 그다음 주 — 연휴로 아침 실행이 며칠 쉬어도 화면이 비지 않게
KST, NY = MC.KST, MC.TZ["us"]
WD = "월화수목금토일"
US_BOND_EARLY = ["2026-12-31"]
FOMC_FILE = os.path.join(HERE, "daily-report", "static", "daily_stats.json")
MARKETS = ["한국", "미국", "일본", "홍콩"]


def week_name(mon):
    """`12월 다섯째 주` — 그 주 목요일이 든 달 · 그 달의 몇째 목요일인가(달을 걸친 주는 날이 더 많은 달로)."""
    th = mon + dt.timedelta(days=3)
    return f'{th.month}월 {["첫째", "둘째", "셋째", "넷째", "다섯째"][(th.day - 1) // 7]} 주'


def _ny(d, h, m=0):
    return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=NY).astimezone(KST)


def _other(code, mon):
    """일본 · 홍콩 장 → [(날짜, 'off' | 'early', 닫는 시각)]. 라이브러리가 없거나 범위 밖이면 빈 목록."""
    try:
        import exchange_calendars as xc
        cal = xc.get_calendar(code)
    except Exception as e:  # noqa: BLE001
        print(f"[일정] {code} 달력 없음 — 뺀다: {str(e)[:80]}")
        return []
    out = []
    for i in range(5):
        d = mon + dt.timedelta(days=i)
        if not cal.first_session.date() <= d <= cal.last_session.date():
            continue
        if not cal.is_session(d.isoformat()):
            out.append((d, "off", ""))
        elif d in {x.date() for x in cal.early_closes}:
            out.append((d, "early", cal.session_close(d.isoformat()).tz_convert(KST).strftime("%H:%M")))
    return out


def _minutes(mon):
    """FOMC 의사록 = 금리 결정 3주 뒤 14:00(뉴욕) → 한국 날짜 · 시각."""
    with open(FOMC_FILE, encoding="utf-8") as f:
        days = json.load(f).get("fomc_upcoming") or []
    ks = [_ny(dt.date.fromisoformat(x) + dt.timedelta(days=21), 14) for x in days]
    return [k for k in ks if mon <= k.date() <= mon + dt.timedelta(days=5)]


def week(mon, calendar=None):
    """월요일 → {name, from, to, days: [{day, wd, items: [{w, t, m}]}]}. m = MY 보유 종목 위에 알릴 시장(kr · us, 일본 · 홍콩만의 일정은 빈 목록). calendar = 데일리 리포트의 14일 일정(없으면 미국 지표 · 실적만 빠진다)."""
    sys.path.append(os.path.join(HERE, "market-commentary"))
    import build_briefing as BB
    import build_weekly as BW
    off, rows = {}, []   # off = {날짜: 쉬는 시장}, rows = (날짜, 차례, 시각, 무엇, 알릴 시장)
    for r in BW._kr_events(mon) + BW._us_events(calendar, mon):
        d = dt.date.fromisoformat(r["day"])
        if r["kind"] == "holiday":
            off.setdefault(d, set()).add("한국" if r["market"] == "KR" else "미국")
            continue
        t = r["time"]
        if t.endswith(" (다음 날)"):   # 새벽 발표 = 한국 날짜로
            d, t = d + dt.timedelta(days=1), t[:5]
        ms = ["kr", "us"] if "FOMC" in r["what"] else [r["market"].lower()]   # 금리 결정은 두 시장 모두
        rows.append((d, 2, t, ("한국 " if r["kind"] in ("expiry", "trade") else "") + r["what"], ms))   # 나라 이름이 없는 줄(옵션 만기 · 수출입)에만 붙인다
    for name, code in (("일본", "XTKS"), ("홍콩", "XHKG")):
        for d, k, t in _other(code, mon):
            if k == "off":
                off.setdefault(d, set()).add(name)
            else:
                rows.append((d, 1, t, f"{name} 증시 조기 폐장", []))
    for i in range(5):
        d = mon + dt.timedelta(days=i)
        s = MC.session("us", d)
        if s and s.note == "단축 장":
            rows.append((d, 1, "다음 날 " + s.close.astimezone(KST).strftime("%H:%M"), "미국 증시 조기 폐장", ["us"]))
        if d.isoformat() in US_BOND_EARLY:
            rows.append((d, 1, "다음 날 " + _ny(d, 14).strftime("%H:%M"), "미국 채권시장 조기 폐장", ["us"]))
        if MC.is_session("kr", d) and MC.add_sessions("kr", d, 1)[:4] != str(d.year):
            rows.append((d, 0, "", "한국 증시 올해 마지막 거래일", ["kr"]))
    rows += [(k.date(), 2, k.strftime("%H:%M"), "FOMC 의사록 공개", ["kr", "us"]) for k in _minutes(mon)]
    rows += [(d, 0, "", " · ".join(m for m in MARKETS if m in ms) + " 증시 휴장", [k for k, n in (("kr", "한국"), ("us", "미국")) if n in ms]) for d, ms in off.items()]
    days = {}
    for d, _, t, w, ms in sorted(rows, key=lambda r: (r[0], r[2].startswith("다음 날"), r[1], r[2])):   # 휴장 → 조기 폐장 → 발표 시각순, 다음 날 새벽 것은 맨 끝
        days.setdefault(d, []).append({"w": w, "t": t, "m": ms})
    return {"name": week_name(mon), "from": mon.isoformat(), "to": (mon + dt.timedelta(days=4)).isoformat(),
            "days": [{"day": d.isoformat(), "wd": WD[d.weekday()], "items": x} for d, x in days.items()]}


def build(day, calendar=None):
    """그날이 든 주부터 WEEKS 주. 새 파일 하나 = schedule.json."""
    mon = day - dt.timedelta(days=day.weekday())
    return {"v": V, "generated": dt.datetime.now(KST).isoformat(timespec="seconds"),
            "weeks": [week(mon + dt.timedelta(days=7 * i), calendar) for i in range(WEEKS)]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.datetime.now(KST).date().isoformat())
    ap.add_argument("--briefing", help="calendar 칸이 든 묶음 파일")
    a = ap.parse_args()
    c = json.load(open(a.briefing, encoding="utf-8")).get("calendar") if a.briefing else None
    for w in build(dt.date.fromisoformat(a.date), c)["weeks"]:
        print(w["name"])
        for x in w["days"]:
            print(" ", x["day"], x["wd"], " / ".join(f'{i["w"]} {i["t"]}'.strip() for i in x["items"]))
