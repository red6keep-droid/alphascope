"""장 달력 — 미국(NYSE) · 한국(KRX) 이 날 장이 열리나, 몇 시에 열고 닫나. 일정을 계산하는 코드는 모두 여기 하나를 본다.

    import market_calendar as mc
    mc.is_session("us", "2026-11-26")        # False — 추수감사절
    s = mc.session("us", "2026-11-27")        # Session(open 09:30, close 13:00, minutes 210, note "단축 장")
    mc.session("kr", "2026-11-19").open       # 10:00 — 수능일
    mc.add_sessions("kr", "2026-09-23", 3)    # 추석 연휴를 건너뛴 셋째 거래일
    python experiments/market_calendar.py     # 라이브러리 ↔ 우리 표 대조 + 앞으로 60일 특별한 날

원본 둘을 겹친다.
- 라이브러리 exchange_calendars(XNYS · XKRX): 1999년부터 약 1년 앞까지 휴장 · 단축 장 · 늦은 개장. 없거나 범위 밖이면 건너뛴다.
- 우리 표(아래 KR_HOLIDAYS · US_HOLIDAYS · US_HALF_DAYS · KR_EXAM_DAYS): 거래소 공지를 보고 해마다 다음 해 날짜를 더한다.
  라이브러리가 아직 모르는 날(올해 수능일 · 임시공휴일)과 라이브러리 범위 밖(1년 넘게 앞)을 맡는다. 둘이 다르면 우리 표가 이긴다.
  design_kit(브라우저 장중 판정) · universe_kr(수능일)은 이 표를 그대로 가져다 쓴다 — 표를 고칠 곳은 여기 하나.
라이브러리 없이도 돈다(우리 표 + 평일 규칙). AI 0 · 외부 요청 0.
"""
import datetime as dt
import functools
from typing import NamedTuple, Optional
from zoneinfo import ZoneInfo

TZ = {"us": ZoneInfo("America/New_York"), "kr": ZoneInfo("Asia/Seoul")}
KST = TZ["kr"]
CODE = {"us": "XNYS", "kr": "XKRX"}
NORMAL = {"us": ("09:30", "16:00"), "kr": ("09:00", "15:30")}   # 정규장(현지 시각) — 둘 다 390분
NORMAL_MIN = 390
US_HALF_CLOSE = "13:00"           # 단축 장 마감(추수감사절 다음 날 · 성탄 전날 · 7월 3일)
KR_EXAM = ("10:00", "16:30")      # 수능일 — 한 시간 늦게 열고 닫는다
KR_NEWYEAR_OPEN = "10:00"         # 새해 첫 거래일 — 늦게 열고 마감은 그대로

# ── 우리 표 (거래소 공지 기준, 해마다 다음 해 날짜를 더한다) ──
# 순서 · 값을 바꾸면 design_kit 장중 판정 스크립트가 바뀌어 종목 페이지가 전부 다시 올라간다 — 더하기만 한다.
KR_HOLIDAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-08", "2027-02-09", "2027-03-01", "2027-05-05", "2027-05-13", "2027-08-16",
               "2027-09-14", "2027-09-15", "2027-09-16", "2027-10-04", "2027-10-11", "2027-12-27", "2027-12-31"]
US_HOLIDAYS = ["2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05",
               "2027-09-06", "2027-11-25", "2027-12-24"]
US_HALF_DAYS = ["2026-11-27", "2026-12-24", "2027-11-26"]
KR_EXAM_DAYS = ["2026-11-19", "2027-11-18"]   # 매년 11월 셋째 목요일 근처 — 교육부 발표 뒤 한 줄

_HOL = {"us": set(US_HOLIDAYS), "kr": set(KR_HOLIDAYS)}


class Session(NamedTuple):
    """거래일 하나의 개장 · 마감 시각, 거래 분 수와 특이 사항(단축 장 등)을 담는 묶음."""
    market: str
    day: dt.date
    open: dt.datetime     # 현지 시각(시간대 붙음)
    close: dt.datetime
    minutes: int
    note: str             # "" · "단축 장" · "수능일" · "새해 첫 거래일"


def _d(day) -> dt.date:
    if isinstance(day, dt.datetime):
        return day.date()
    if isinstance(day, dt.date):
        return day
    return dt.date.fromisoformat(str(day)[:10].replace(".", "-"))


@functools.lru_cache(maxsize=None)
def _lib(market):
    """exchange_calendars 달력 — 없으면 None (우리 표만으로)."""
    try:
        import exchange_calendars as xc
        try:
            return xc.get_calendar(CODE[market], start="1999-01-01")
        except Exception:  # noqa: BLE001  — 시작일을 못 받는 판이면 기본 범위로
            return xc.get_calendar(CODE[market])
    except Exception:  # noqa: BLE001
        return None


def _in_lib(cal, d):
    return cal is not None and cal.first_session.date() <= d <= cal.last_session.date()


def _lib_is_session(market, d):
    """라이브러리 답 — 범위 밖 · 라이브러리 없음이면 None."""
    cal = _lib(market)
    if not _in_lib(cal, d):
        return None
    return bool(cal.is_session(d.isoformat()))


def is_session(market, day) -> bool:
    """이 날 장이 열리나."""
    d = _d(day)
    if d.weekday() >= 5 or d.isoformat() in _HOL[market]:
        return False
    lib = _lib_is_session(market, d)
    return True if lib is None else lib


def _at(market, d, hhmm):
    h, m = map(int, hhmm.split(":"))
    return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=TZ[market])


def _kr_first_of_year(d):
    """그해 첫 거래일인가 (1월 1일은 늘 휴장)."""
    if d.month != 1:
        return False
    x = dt.date(d.year, 1, 1)
    while not is_session("kr", x):
        x += dt.timedelta(days=1)
    return x == d


def session(market, day) -> Optional[Session]:
    """이 날 장 — 휴장이면 None."""
    d = _d(day)
    if not is_session(market, d):
        return None
    o, c = (_at(market, d, t) for t in NORMAL[market])
    cal = _lib(market)
    if _in_lib(cal, d):
        o = cal.session_open(d.isoformat()).tz_convert(TZ[market]).to_pydatetime()
        c = cal.session_close(d.isoformat()).tz_convert(TZ[market]).to_pydatetime()
    iso, note = d.isoformat(), ""
    if market == "us" and iso in US_HALF_DAYS:
        c = _at(market, d, US_HALF_CLOSE)
    if market == "kr" and iso in KR_EXAM_DAYS:
        o, c = (_at(market, d, t) for t in KR_EXAM)
    elif market == "kr" and _kr_first_of_year(d):
        o = _at(market, d, KR_NEWYEAR_OPEN)
    o0, c0 = (_at(market, d, t) for t in NORMAL[market])
    if c < c0 and (c - o) < (c0 - o0):
        note = "단축 장"
    elif market == "kr" and o > o0:
        note = "수능일" if c > c0 else "새해 첫 거래일"
    return Session(market, d, o, c, int((c - o).total_seconds() // 60), note)


def minutes(market, day) -> Optional[int]:
    """시장과 날짜의 거래 분 수를 돌려준다. 휴장이면 None."""
    s = session(market, day)
    return s.minutes if s else None


def add_sessions(market, day, n) -> str:
    """day 에서 거래일 n 개 뒤(n<0 이면 앞) 날짜 — day 자신은 세지 않는다."""
    d, step, left = _d(day), (1 if n >= 0 else -1), abs(n)
    while left:
        d += dt.timedelta(days=step)
        if is_session(market, d):
            left -= 1
    return d.isoformat()


def prev_session(market, day) -> str:
    """day 전 마지막 거래일 (day 자신 제외)."""
    return add_sessions(market, day, -1)


def on_or_before(market, day) -> str:
    """day 가 거래일이면 그날, 아니면 그 전 마지막 거래일."""
    d = _d(day)
    return d.isoformat() if is_session(market, d) else prev_session(market, d)


def on_or_after(market, day) -> str:
    """day 가 거래일이면 그날, 아니면 그 뒤 첫 거래일."""
    d = _d(day)
    return d.isoformat() if is_session(market, d) else add_sessions(market, d, 1)


def specials(market, start, days=60):
    """start 부터 days 일 안의 특별한 날 — [(날짜, "휴장" · "단축 장 09:30 ~ 13:00" · …)]. 주말은 뺀다."""
    out, d0 = [], _d(start)
    for i in range(days):
        d = d0 + dt.timedelta(days=i)
        if d.weekday() >= 5:
            continue
        s = session(market, d)
        if s is None:
            out.append((d.isoformat(), "휴장"))
        elif s.note:
            out.append((d.isoformat(), f"{s.note} {s.open:%H:%M} ~ {s.close:%H:%M}"))
    return out


def check(market, start=None, days=400):
    """라이브러리 ↔ 우리 표 대조 — 둘 다 아는 기간에서 다른 날 목록(빈 목록 = 맞음). 라이브러리가 없으면 None."""
    cal = _lib(market)
    if cal is None:
        return None
    d0, diffs = _d(start or dt.date.today()), []
    for i in range(days):
        d = d0 + dt.timedelta(days=i)
        if d.weekday() >= 5 or not _in_lib(cal, d):
            continue
        lib_open, ours_closed = bool(cal.is_session(d.isoformat())), d.isoformat() in _HOL[market]
        if lib_open and ours_closed:
            diffs.append(f"{d} 우리 표 = 휴장 · 라이브러리 = 열림 (우리 표를 따름)")
        elif not lib_open and not ours_closed:
            diffs.append(f"{d} 라이브러리 = 휴장 · 우리 표에 없음 (라이브러리를 따름 — 표에 더할 것)")
        elif lib_open:
            lc = cal.session_close(d.isoformat()).tz_convert(TZ[market]).strftime("%H:%M")
            lo = cal.session_open(d.isoformat()).tz_convert(TZ[market]).strftime("%H:%M")
            s = session(market, d)
            if (lo, lc) != (f"{s.open:%H:%M}", f"{s.close:%H:%M}"):
                diffs.append(f"{d} 라이브러리 {lo} ~ {lc} · 우리 {s.open:%H:%M} ~ {s.close:%H:%M} (우리 표를 따름)")
    return diffs


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    today = dt.datetime.now(KST).date()
    for m, name in (("us", "미국"), ("kr", "한국")):
        cal = _lib(m)
        rng = f"{cal.first_session.date()} ~ {cal.last_session.date()}" if cal is not None else "없음 — 우리 표만"
        print(f"[{name}] 라이브러리 범위 {rng}")
        diffs = check(m, today)
        if diffs:
            for x in diffs:
                print("   다름 ·", x)
        elif diffs is not None:
            print("   라이브러리와 우리 표 맞음")
        for day, what in specials(m, today, 60):
            print(f"   {day} {what}")
