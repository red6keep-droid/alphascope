"""특별한 날 시험 — 휴장 · 단축 장 · 늦은 개장 날에 일정을 계산하는 코드가 맞게 도는지. 네트워크 없음.

    python experiments/tools/test_special_days.py      # 실패가 하나라도 있으면 끝 코드 1

보는 것
1. 공용 장 달력(market_calendar)이 지난 특별한 날 · 앞으로 아는 날을 맞게 답하나
2. 라이브러리 ↔ 우리 표 대조 — 아는 차이(KNOWN_DIFFS) 말고 새 차이가 생기면 실패(표에 더하거나 고칠 때)
3. 우리 표에 앞날이 남아 있나 — 해마다 다음 해 휴장일을 더했나
4. 홈 하루 그래프(intraday.shape) — 가짜 5분봉으로 단축 장 · 수능일 · 새해 첫날 · 앞 봉 빠짐 · 개장 전 봉
5. 홈 카드 올리기 전 검사(check_card) — 11-28 깨진 카드를 잡고 고친 카드는 통과
6. 달력을 쓰는 곳 — 시황 묶음 여는 시각 · 한국 마감 기다리기 · 장중 시세 · 전망 거래일 · 한국 옵션 만기 · 운영 현황 장날
7. 11-29 점검에서 고친 곳 — 시황 아침 편 한국장 시작 줄 · 인물 발언 반응일 · 한국 리포트 N 기준 · 전망 한국 근거 마감 · 운영 현황 늦음

새 특별한 날 때문에 무언가 깨졌으면, 고치는 커밋에서 그날을 아래 표에 한 줄 더한다 — 같은 실수가 다시 들어오지 않게.
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
for p in (EXP, os.path.join(EXP, "daily-report"), os.path.join(EXP, "kr-stocks"), os.path.join(EXP, "market-commentary"),
          os.path.join(EXP, "issue_store"), os.path.join(EXP, "ops-dashboard"), os.path.join(EXP, "people-radar")):
    if p not in sys.path:
        sys.path.append(p)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import market_calendar as MC  # noqa: E402

FAILS, SKIPS = [], []
HAS_LIB = MC._lib("us") is not None and MC._lib("kr") is not None


def ok(cond, what):
    print(("  ✓ " if cond else "  ✗ ") + what)
    if not cond:
        FAILS.append(what)


# ── 1. 달력이 아는 특별한 날 — (시장, 날짜, None = 휴장 | (여는, 닫는), 라이브러리가 있어야 아는 날인가) ──
FACTS = [
    ("us", "2026-11-26", None, False, "추수감사절"),
    ("us", "2026-11-27", ("09:30", "13:00"), False, "추수감사절 다음 날 단축 장 — 11-27 홈 그래프가 왼쪽에만 그려진 날"),
    ("us", "2026-12-24", ("09:30", "13:00"), False, "성탄 전날 단축 장"),
    ("us", "2026-12-25", None, False, "성탄"),
    ("us", "2025-01-09", None, True, "카터 전 대통령 추모 휴장"),
    ("us", "2025-04-18", None, True, "성금요일 — 연방 공휴일 아님, 거래소만 쉼"),
    ("us", "2025-07-03", ("09:30", "13:00"), True, "독립기념일 전날 단축 장"),
    ("us", "2025-10-13", ("09:30", "16:00"), True, "콜럼버스의 날 — 연방 공휴일인데 거래소는 엶"),
    ("us", "2025-11-11", ("09:30", "16:00"), True, "재향군인의 날 — 연방 공휴일인데 거래소는 엶"),
    ("us", "2026-07-03", None, True, "독립기념일 대체 휴장"),
    ("kr", "2026-11-19", ("10:00", "16:30"), False, "수능일 — 한 시간 늦게 열고 닫음 (라이브러리는 아직 모름 → 우리 표)"),
    ("kr", "2025-11-13", ("10:00", "16:30"), True, "지난 수능일"),
    ("kr", "2026-01-02", ("10:00", "15:30"), True, "새해 첫 거래일 늦은 개장"),
    ("kr", "2027-01-04", ("10:00", "15:30"), False, "새해 첫 거래일(1-1 금 휴장, 주말 뒤)"),
    ("kr", "2026-12-31", None, False, "연말 폐장"),
    ("kr", "2026-12-30", ("09:00", "15:30"), False, "연말 폐장 전날은 정상"),
    ("kr", "2025-06-03", None, True, "대통령 선거일"),
    ("kr", "2026-06-03", None, True, "지방 선거일"),
    ("kr", "2025-10-08", None, True, "추석 연휴"),
    ("kr", "2025-10-10", ("09:00", "15:30"), True, "추석 · 한글날 연휴 뒤 첫 거래일"),
    ("kr", "2025-01-27", None, True, "임시공휴일"),
    ("kr", "2026-05-01", None, True, "근로자의날"),
]


def t_calendar():
    print("1. 공용 장 달력 — 특별한 날")
    for m, d, want, need_lib, why in FACTS:
        if need_lib and not HAS_LIB:
            SKIPS.append(f"{m} {d} {why} (라이브러리 없음)")
            continue
        s = MC.session(m, d)
        got = None if s is None else (f"{s.open:%H:%M}", f"{s.close:%H:%M}")
        ok(got == want, f"{m} {d} {why}: {got or '휴장'}")
    ok(MC.session("us", "2026-11-27").minutes == 210, "단축 장 길이 210분")
    ok(MC.add_sessions("us", "2026-11-25", 1) == "2026-11-27", "미국 거래일 더하기가 추수감사절을 건너뜀")
    ok(MC.add_sessions("us", "2026-12-23", 2) == "2026-12-28", "미국 거래일 더하기가 성탄 · 주말을 건너뜀")
    ok(MC.add_sessions("kr", "2027-09-13", 1) == "2027-09-17", "한국 거래일 더하기가 2027 추석 연휴를 건너뜀")
    ok(MC.add_sessions("kr", "2026-12-30", 1) == "2027-01-04", "한국 거래일 더하기가 연말 폐장 · 새해 첫날을 건너뜀")
    ok(MC.on_or_before("kr", "2027-05-13") == "2027-05-12", "휴장이면 그 앞 거래일 (2027 부처님오신날)")
    ok(MC.prev_session("us", "2026-11-30") == "2026-11-27", "월요일 앞 마지막 미국 장 = 금요일")


# ── 2. 라이브러리 ↔ 우리 표 — 아는 차이 (날짜: 까닭). 새 차이 = 실패 ──
KNOWN_DIFFS = {
    "2027-05-03": "라이브러리 = 근로자의날 대체 휴장 · 거래소 2027 공지 전 (12월 공지 뒤 우리 표 맞추기)",
    "2027-11-18": "2027 수능일 — 라이브러리가 아직 모름, 우리 표가 맞음",
}


def t_tables():
    print("2. 라이브러리 ↔ 우리 표")
    if not HAS_LIB:
        SKIPS.append("라이브러리 ↔ 우리 표 대조 (라이브러리 없음)")
        return
    today = dt.datetime.now(MC.KST).date()
    for m in ("us", "kr"):
        diffs = MC.check(m, today, 400)
        new = [x for x in diffs if x[:10] not in KNOWN_DIFFS]
        ok(not new, f"{m} 새 차이 없음" + ("" if not new else " — " + " / ".join(new)))
    print("3. 우리 표 앞날")
    for name, tab in (("미국 휴장", MC.US_HOLIDAYS), ("한국 휴장", MC.KR_HOLIDAYS), ("수능일", MC.KR_EXAM_DAYS)):
        last = max(dt.date.fromisoformat(x) for x in tab)
        ok(last >= today + dt.timedelta(days=60), f"{name} 표 마지막 {last} — 60일 넘게 남음")
        if last < today + dt.timedelta(days=300):
            print(f"    · 알림: {name} 표가 {last} 에서 끝남 — 다음 해 날짜를 더할 때")


# ── 4. 홈 하루 그래프 ──
def bars(market, day, start, end, step=5):
    tz = MC.TZ[market]
    y, mo, d = map(int, day.split("-"))
    h0, m0 = map(int, start.split(":"))
    h1, m1 = map(int, end.split(":"))
    t, stop, out = dt.datetime(y, mo, d, h0, m0, tzinfo=tz), dt.datetime(y, mo, d, h1, m1, tzinfo=tz), []
    while t <= stop:
        out.append(t)
        t += dt.timedelta(minutes=step)
    return out


def t_intraday():
    print("4. 홈 하루 그래프")
    import intraday as ID
    W, S = 340, 390   # 테마 fillDayChart: X(m) = min(m, 390) / 390 × 340

    def run(market, day, start, end, why, first=0, extra=None):
        ts = (extra or []) + bars(market, day, start, end)
        cs = [100 + i * 0.1 for i in range(len(ts))]
        out = ID.shape("^GSPC" if market == "us" else "^KS11", dt.date.fromisoformat(day), ts, cs, 99.0, 105.0, 106.0, 98.0, market == "us")
        if out is None:
            ok(False, f"{why}: 결과 없음")
            return None
        m = out["m"]
        x0, x1 = min(m[0], S) / S * W, min(m[-1], S) / S * W
        ok(m[-1] == S and x1 == W, f"{why}: 선 끝 = 카드 오른쪽 끝 ({m[-1]}분 · x {x1:.0f})")
        ok(m[0] == first, f"{why}: 선 시작 {m[0]}분 (기대 {first})" + ("" if first else f" · x {x0:.0f}"))
        ok(all(a < b for a, b in zip(m, m[1:])), f"{why}: 분이 앞으로만 감")
        ok(out["c"][-1] == 105.0, f"{why}: 마지막 점 = 일봉 종가")
        return out

    run("us", "2026-11-25", "09:30", "15:55", "미국 정규장")
    run("us", "2026-11-27", "09:30", "12:55", "미국 단축 장(11-27)")
    run("us", "2026-12-24", "09:30", "12:55", "미국 단축 장(12-24)")
    run("us", "2026-11-25", "10:00", "15:55", "미국 앞 30분 봉 빠짐", first=30)
    run("us", "2026-11-25", "09:30", "15:55", "미국 개장 전 봉 섞임", extra=bars("us", "2026-11-25", "09:00", "09:25"))
    run("kr", "2026-11-27", "09:00", "14:55", "한국 정규장(야후 14:55 끝)")
    run("kr", "2026-11-19", "10:00", "15:55", "한국 수능일")
    run("kr", "2027-01-04", "10:00", "14:55", "한국 새해 첫 거래일")
    print("   카드 날짜 맞추기")
    D = dt.date.fromisoformat
    ok(ID.day_ok(D("2026-11-27"), D("2026-11-28"), True), "미국: 토요일 아침 카드 ← 금요일 단축 장")
    ok(ID.day_ok(D("2026-11-30"), D("2026-12-01"), True), "미국: 화요일 아침 카드 ← 월요일 장")
    ok(not ID.day_ok(D("2026-11-20"), D("2026-12-01"), True), "미국: 열하루 전 봉은 받지 않음")
    ok(ID.day_ok(D("2026-11-25"), D("2026-11-27"), True), "미국: 금요일 아침 카드 ← 수요일 장(목요일 추수감사절)")
    ok(ID.day_ok(D("2026-11-27"), D("2026-11-27"), False), "한국: 같은 날")
    ok(not ID.day_ok(D("2026-11-26"), D("2026-11-27"), False), "한국: 전날 봉은 받지 않음")


# ── 5. 홈 카드 올리기 전 검사 ──
def t_check_card():
    print("5. 홈 카드 올리기 전 검사")
    import check_card as CC
    import intraday as ID
    ts = bars("us", "2026-11-27", "09:30", "12:55")
    cs = [7240 + i for i in range(len(ts))]
    good = ID.shape("^GSPC", dt.date(2026, 11, 27), ts, cs, 7182.78, 7297.49, 7304.1, 7200.0, True)
    old_m = [i * 5 for i in range(len(ts))] + [210]   # 11-28 에 실제로 나간 모양 — 210분에서 끝
    broken = dict(good, m=old_m)
    g, d, note = CC.problems({"date": "2026.11.28", "intraday": broken}, "us")
    ok(any("210분" in x for x in g), f"11-28 깨진 카드를 잡음: {g}")
    ok("단축 장" in note, f"알림에 그날 장 설명: {note}")
    g, d, _ = CC.problems({"date": "2026.11.28", "intraday": good}, "us")
    ok(not g and not d, f"고친 카드는 통과 {g + d}")
    g, d, _ = CC.problems({"date": "2026.12.01", "intraday": good}, "us")
    ok(any("기대 날짜" in x for x in g), "화요일 카드에 금요일 그래프 = 날짜 어긋남")
    g, d, _ = CC.problems({"date": "2026.12.31", "intraday": None}, "kr")
    ok(any("휴장" in x for x in d), "한국 카드가 휴장일 날짜 = 알림")


# ── 6. 달력을 쓰는 곳 ──
def t_users():
    print("6. 달력을 쓰는 곳")
    K, D = MC.KST, dt.date
    import build_briefing as B
    ok(B.kr_open_time(D(2026, 11, 19)) == "10:00", "시황 묶음: 수능일 10:00 개장")
    ok(B.kr_open_time(D(2027, 1, 4)) == "10:00", "시황 묶음: 새해 첫 거래일 10:00 개장")
    ok(B.kr_open_time(D(2026, 11, 30)) == "09:00", "시황 묶음: 보통 날 09:00")
    import wait_close as WC
    ok(f"{WC.close_time(D(2026, 11, 19)):%H:%M}" == "16:30", "마감 기다리기: 수능일 16:30")
    ok(f"{WC.close_time(D(2026, 11, 27)):%H:%M}" == "15:30", "마감 기다리기: 보통 날 15:30")
    import collect_kr_live as L
    ok(L.session(dt.datetime(2026, 11, 19, 9, 30, tzinfo=K)) == "closed", "장중 시세: 수능일 09:30 은 장 전")
    ok(L.session(dt.datetime(2026, 11, 19, 16, 10, tzinfo=K)) == "open", "장중 시세: 수능일 16:10 은 장중")
    ok(L.session(dt.datetime(2026, 12, 31, 11, 0, tzinfo=K)) == "closed", "장중 시세: 연말 폐장일은 닫힘")
    import forecast_register as R
    ok(R.kst_partial_day(dt.datetime(2026, 11, 19, 16, 40, tzinfo=K)) == "2026-11-19", "전망: 수능일 16:40 은 아직 장중 값")
    ok(R.kst_partial_day(dt.datetime(2026, 11, 27, 16, 10, tzinfo=K)) is None, "전망: 보통 날 16:10 은 마감 뒤")
    ok(R.kst_partial_day(dt.datetime(2026, 12, 31, 13, 0, tzinfo=K)) is None, "전망: 휴장일은 장중 값 없음")
    ok(R._future_tdays("2025-04-17", 1) == "2025-04-21", "전망 만료일: 성금요일 건너뜀")
    ok(R._future_tdays("2025-10-10", 1) == "2025-10-13", "전망 만료일: 콜럼버스의 날은 거래일")
    ok(R._future_tdays("2025-10-02", 1, True) == "2025-10-10", "전망 만료일: 한국 추석 연휴 건너뜀")
    import render_kr as RK
    days = [x["day"] for x in RK.kr_opex("2027-05-01", "2027-05-31")]
    ok(days == ["2027-05-12"], f"한국 옵션 만기: 둘째 목요일이 휴장이면 앞 거래일 {days}")
    import ontime as OT
    ok(OT._us_day(D(2026, 11, 28)) and not OT._us_day(D(2026, 11, 27)), "운영 현황: 미국 리포트 날 (금 아침 X · 토 아침 O)")
    ok(not OT._kr_day(D(2026, 12, 31)) and OT._kr_day(D(2026, 12, 30)), "운영 현황: 한국 장날 (연말 폐장)")


# ── 7. 11-29 점검에서 고친 곳 ──
def t_audit_1129():
    print("7. 11-29 점검에서 고친 곳")
    K, U = MC.KST, dt.timezone.utc
    import build_briefing as B
    data = {"trade_date": "2026-12-24", "indices": [], "sectors": [{"name": "반도체", "cp": 1.2}], "stocks": []}
    am = B.build_am("2026-12-25", {}, data=data, hypo={}, news=[])
    ok(not [x for x in am["next_session"]["items"] if x.get("kind") == "open"], "시황 아침 편: 한국 휴장 평일(12-25)엔 한국장 시작 줄 없음")
    am = B.build_am("2026-12-24", {}, data=dict(data, trade_date="2026-12-23"), hypo={}, news=[])
    ok([x for x in am["next_session"]["items"] if x.get("kind") == "open"], "시황 아침 편: 한국 장날(12-24)엔 한국장 시작 줄 있음")

    import prices as P
    real = P.trading_days
    P.trading_days = lambda: ["2026-11-25", "2026-11-27", "2026-11-30"]
    ok(P.effective_day("2026-11-27T17:00:00Z") == "2026-11-27", "인물 발언: 단축 장 12:00(뉴욕) 발언 = 그날 반응")
    ok(P.effective_day("2026-11-27T19:00:00Z") == "2026-11-30", "인물 발언: 단축 장 14:00(뉴욕) 발언 = 다음 거래일 반응 (13:00 마감 뒤)")
    ok(P.effective_day("2026-11-26T15:00:00Z") == "2026-11-27", "인물 발언: 추수감사절 발언 = 다음 거래일")
    P.trading_days = lambda: ["2026-11-24", "2026-11-25"]
    ok(P.effective_day("2026-11-25T22:00:00Z") == "2026-11-27", "인물 발언: 달력 끝 뒤 대기 = 휴장 건너뛴 다음 거래일")
    P.trading_days = real

    import importlib.util
    spec = importlib.util.spec_from_file_location("kr_report_main", os.path.join(EXP, "kr-market-report", "main.py"))
    KM = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(KM)
    ok(KM._prev_run_kst(dt.datetime(2026, 12, 28, 15, 50, tzinfo=K))["at"] == "2026-12-24T07:10", "한국 리포트 N: 성탄 다음 월요일 → 기준 = 12-24 발행")
    ok(KM._prev_run_kst(dt.datetime(2027, 1, 4, 15, 50, tzinfo=K))["at"] == "2026-12-30T07:10", "한국 리포트 N: 새해 첫 거래일 → 기준 = 12-30 발행")

    import kr_why as KW
    ok(KW._utc_bound("2026-11-19") == "2026-11-19T07:30", "전망 한국 근거: 수능일 마감 16:30")
    ok(KW._utc_bound("2026-11-27") == "2026-11-27T06:30", "전망 한국 근거: 보통 날 마감 15:30")

    import build_ops as BO
    ok(BO.last_kr_day(dt.datetime(2026, 12, 31, 18, 0, tzinfo=K)) == dt.date(2026, 12, 30), "운영 현황: 연말 폐장일 저녁의 마지막 한국 장 = 12-30")
    ok(BO.last_kr_day(dt.datetime(2026, 12, 28, 10, 0, tzinfo=K)) == dt.date(2026, 12, 24), "운영 현황: 성탄 다음 월요일 아침 = 12-24")
    h = BO.biz_hours_since(dt.datetime(2026, 11, 26, 7, 0, tzinfo=K), dt.datetime(2026, 11, 28, 6, 0, tzinfo=K))
    ok(h <= 30, f"운영 현황: 추수감사절 뒤 미국 리포트 파일을 늦음으로 안 봄 ({h:.0f}시간 ≤ 30)")


if __name__ == "__main__":
    print(f"라이브러리 {'있음' if HAS_LIB else '없음 — 라이브러리로만 아는 날은 건너뜀'}")
    for t in (t_calendar, t_tables, t_intraday, t_check_card, t_users, t_audit_1129):
        try:
            t()
        except Exception as e:  # noqa: BLE001  — 불러오기 실패도 실패로 센다
            import traceback
            traceback.print_exc()
            FAILS.append(f"{t.__name__}: {type(e).__name__} {e}")
    for s in SKIPS:
        print("  - 건너뜀:", s)
    print(f"\n실패 {len(FAILS)} · 건너뜀 {len(SKIPS)}")
    sys.exit(1 if FAILS else 0)
