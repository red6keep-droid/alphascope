"""장중 값 막기 시험 — 늦게 온 정기 실행이 장중에 돌아도 장중 값이 화면 · 기록 · 시황 묶음으로 나가지 않는가 (네트워크 없음).

    python experiments/tools/test_intraday_guard.py

실패할 상황을 일부러 만든다: 사고가 났던 시각(뉴욕 11:09 · 11:55 · 15:36, 한국 11:40)에 실행이 온 것으로 치고
① 정기 실행 건너뛰기(check_session_closed) ② 그날 일봉 기록(day_records.bar_rows) ③ 시황 묶음 종가 대조(build_briefing.close_problem)가
각각 막는지 본다. 마감 뒤 정시 실행은 그대로 도는지도 같이 본다(막기만 하고 못 내면 안 된다).
"""
import datetime as dt
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for p in ("", "daily-report", "market-commentary"):
    sys.path.insert(0, os.path.join(ROOT, p))
import build_briefing as BB  # noqa: E402
import check_session_closed as CS  # noqa: E402
import day_records as DR  # noqa: E402
import price_source as PS  # noqa: E402

U = dt.timezone.utc
BAD = []


def t(*a):
    return dt.datetime(*a, tzinfo=U)


def expect(name, got, want):
    if got != want:
        BAD.append(f"{name}: 기대 {want!r} · 실제 {got!r}")


def chart(days, last, closes, price):
    return {"meta": {"regularMarketTime": int(last.timestamp()), "regularMarketPrice": price},
            "timestamp": [int(d.timestamp()) for d in days], "indicators": {"quote": [{"close": closes}]}}


def main():
    # ① 정기 실행 건너뛰기 — 장중이면 True(건너뜀)
    for name, market, now, want in [
        ("미국 종목 예약이 뉴욕 11:09 에 옴(12-15 사고)", "us", t(2026, 12, 15, 16, 9), True),
        ("미국 종목 예약이 뉴욕 15:36 에 옴(12-14 사고)", "us", t(2026, 12, 14, 20, 36), True),
        ("간단 종목 미국 예약이 뉴욕 11:52 에 옴", "us", t(2026, 12, 15, 16, 52), True),
        ("미국 마감 10분 뒤(여유 안)", "us", t(2026, 12, 15, 21, 10), True),
        ("리포트 뒤 이어 붙인 실행(뉴욕 16:41)", "us", t(2026, 12, 15, 21, 41), False),
        ("뉴욕 17:30 정시", "us", t(2026, 12, 15, 22, 30), False),
        ("한국 13:00 낮 갱신", "us", t(2026, 12, 16, 4, 0), False),
        ("주말", "us", t(2026, 12, 12, 16, 0), False),
        ("단축 장(13:00 마감) 중", "us", t(2026, 11, 27, 17, 30), True),
        ("단축 장 마감 뒤", "us", t(2026, 11, 27, 18, 30), False),
        ("한국 종목 예약이 다음 날 11:40 에 옴", "kr", t(2026, 12, 16, 2, 40), True),
        ("한국 15:50 정시", "kr", t(2026, 12, 16, 6, 50), False),
        ("한국 16:40 간단 종목 정시", "kr", t(2026, 12, 16, 7, 40), False),
        ("수능일 15:50(마감 16:30 전)", "kr", t(2026, 11, 19, 6, 50), True),
    ]:
        expect("건너뛰기 · " + name, CS.open_now(market, now)[0], want)
    # 미국 리포트 — 다룰 장이 끝났나
    expect("리포트 · 뉴욕 11:55(12-16 사고)", CS.check(t(2026, 12, 15, 16, 55))[0], False)
    expect("리포트 · 뉴욕 12:15(12-03 사고)", CS.check(t(2026, 12, 2, 17, 15))[0], False)
    expect("리포트 · 뉴욕 16:40 정시", CS.check(t(2026, 12, 15, 21, 40))[0], True)

    # ② 그날 일봉 기록 — 안 끝난 장의 봉은 적지 않는다(사람이 누른 장중 실행 포함)
    bars = {"AAPL": [{"day": "2026-12-14", "close": 1}, {"day": "2026-12-15", "close": 2}],
            "^GSPC": [{"day": "2026-12-15", "close": 3}],
            "005930.KS": [{"day": "2026-12-15", "close": 1}, {"day": "2026-12-16", "close": 2}]}
    def rows(now):
        return {(r["id"], r["date"]) for r in DR.bar_rows(bars, "yahoo", now=now)}
    r = rows(t(2026, 12, 15, 16, 9))
    expect("기록 · 뉴욕 장중이면 그날 미국 봉 없음", {x for x in r if x[1] == "2026-12-15" and x[0] != "005930.KS"}, set())
    expect("기록 · 뉴욕 장중에도 전날 봉은 적음", ("AAPL", "2026-12-14") in r, True)
    r = rows(t(2026, 12, 15, 21, 41))
    expect("기록 · 미국 마감 뒤엔 그날 봉 적음", ("AAPL", "2026-12-15") in r and ("^GSPC", "2026-12-15") in r, True)
    expect("기록 · 한국 장중이면 그날 한국 봉 없음", ("005930.KS", "2026-12-16") in rows(t(2026, 12, 16, 2, 40)), False)
    expect("기록 · 한국 15:51 엔 그날 봉 적음", ("005930.KS", "2026-12-16") in rows(t(2026, 12, 16, 6, 51)), True)

    # ③ 시황 묶음 종가 대조 — 장중 값 묶음은 만들지 않는다
    days = [t(2026, 12, 14, 14, 30), t(2026, 12, 15, 14, 30)]
    def brief(pct):
        return {"session": "open", "market": "US", "trade_date": "2026-12-15", "close": {"indices": [{"name": "S&P 500", "chg_pct": pct}]}}
    live = chart(days, t(2026, 12, 15, 16, 55), [6984.58, 6948.12], 6948.12)      # 야후도 장중
    done = chart(days, t(2026, 12, 15, 21, 0), [6984.58, None], 6893.46)          # 마감 뒤 — 일봉 종가 칸이 빈 날(12-15)도
    slow = chart(days, t(2026, 12, 15, 20, 40), [6984.58, 6900.0], 6900.0)        # 마감 뒤인데 지연 시세가 아직 마감 전
    expect("묶음 · 장중에 만든 묶음(12-16 사고 −0.52%)", bool(BB.close_problem(brief(-0.52), live, now=t(2026, 12, 15, 16, 55))), True)
    expect("묶음 · 마감 뒤인데 숫자만 장중 값", bool(BB.close_problem(brief(-0.52), done, now=t(2026, 12, 15, 21, 41))), True)
    expect("묶음 · 종가와 맞으면 냄", BB.close_problem(brief(-1.30), done, now=t(2026, 12, 15, 21, 41)), None)
    expect("묶음 · 지연 시세라 가릴 수 없으면 냄", BB.close_problem(brief(-1.30), slow, now=t(2026, 12, 15, 21, 41)), None)
    # ④ 야후 일봉에 앞 장날이 빠진 날(12-24 사고: 12-22 봉 없음 → 12-23 등락을 12-21 종가와 견줘 +0.82% 가 +0.40% 로 나감)
    gdays = [t(2026, 12, 21, 14, 30), t(2026, 12, 23, 14, 30)]
    gap = chart(gdays, t(2026, 12, 23, 21, 0), [7348.93, 7378.44], 7378.44)
    def gbrief(pct):
        return dict(brief(pct), trade_date="2026-12-23")
    fb = lambda sym, day: {"2026-12-22": 7318.07}.get(day)  # noqa: E731
    expect("묶음 · 앞 장 봉이 빠져 이틀치 등락(+0.40%)", bool(BB.close_problem(gbrief(0.40), gap, now=t(2026, 12, 23, 21, 44), fallback=fb)), True)
    expect("묶음 · 앞 장 봉이 빠져도 하루 등락(+0.82%)이면 냄", BB.close_problem(gbrief(0.82), gap, now=t(2026, 12, 23, 21, 44), fallback=fb), None)
    expect("묶음 · 예비 출처도 못 주면 가릴 수 없어 냄", BB.close_problem(gbrief(0.40), gap, now=t(2026, 12, 23, 21, 44), fallback=lambda s, d: None), None)
    expect("빠진 날 · 미국 지수 12-22", PS.missing_days("^GSPC", ["2026-12-18", "2026-12-21", "2026-12-23"]), ["2026-12-22"])
    expect("빠진 날 · 주말 · 휴장(12-25)은 빠진 날이 아님", PS.missing_days("AAPL", ["2026-12-23", "2026-12-24", "2026-12-28"]), [])
    expect("빠진 날 · 환율 · 금리는 가리지 않음", PS.missing_days("KRW=X", ["2026-12-21", "2026-12-23"]) + PS.missing_days("^TNX", ["2026-12-21", "2026-12-23"]), [])
    real, PS.close_on = PS.close_on, lambda sym, day, skip=(): {"^GSPC": 7318.07}.get(sym)
    try:
        got = PS.prev_closes({"^GSPC": {"2026-12-21": 7348.93, "2026-12-23": 7378.44}, "^RUT": {"2026-12-21": 2695.8, "2026-12-23": 2688.78},
                              "AAPL": {"2026-12-22": 300.0, "2026-12-23": 303.0}})
    finally:
        PS.close_on = real
    expect("전날 종가 · 메운 심볼은 메운 값 · 못 메운 심볼은 뺌 · 멀쩡한 심볼은 그대로", got, {"^GSPC": 7318.07, "AAPL": 300.0})
    expect("묶음 · 휴장 날(지난 장 묶음)은 대조 안 함", BB.close_problem(dict(brief(-0.52), session="closed"), live), None)
    kdays = [t(2026, 12, 15, 0, 0), t(2026, 12, 16, 0, 0)]
    kb = {"session": "open", "market": "KR", "trade_date": "2026-12-16", "close": {"indices": [{"name": "코스피", "chg_pct": 0.4}]}}
    expect("묶음 · 한국 장중(11:40)에 만든 저녁 묶음", bool(BB.close_problem(kb, chart(kdays, t(2026, 12, 16, 2, 20), [4000.0, 4016.0], 4016.0), now=t(2026, 12, 16, 2, 40))), True)
    expect("묶음 · 한국 마감 뒤 맞는 묶음", BB.close_problem(kb, chart(kdays, t(2026, 12, 16, 6, 31), [4000.0, None], 4016.0), now=t(2026, 12, 16, 6, 52)), None)

    for b in BAD:
        print("틀림 —", b)
    print("장중 값 막기 시험", "통과" if not BAD else f"{len(BAD)}건 틀림")
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
