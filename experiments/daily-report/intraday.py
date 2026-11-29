"""홈 미국 증시 · 한국 증시 카드의 하루(장중) 그래프 재료 — 지수 5분봉 하루치.

    fetch("^GSPC", "2026.11.14", us=True)  → {"sym","day","prev","close","h","l","m":[분],"c":[값]} 또는 None

- 요청 = 지수 하나에 야후 2번(5분봉 하루치 · 일봉 5일) — 장 마감 뒤 정기 실행에서 카드 JSON 을 만들 때 한 번만. AI 0, 방문자 요청 0.
- m = 그날 개장 시각(공용 장 달력, 모르면 첫 봉)으로부터 지난 분, 0 ~ 390 (테마가 0 ~ 390 을 카드 폭 전체로 그린다).
  그날 장 길이는 공용 장 달력(experiments/market_calendar.py)에서 — 정규장 390분, 단축 장(미국 13:00 마감) 210분, 수능일 10:00 ~ 16:30 도 390분.
  390분이 아닌 날은 그날 장 길이를 0 ~ 390 으로 늘려 싣는다(그래프가 카드 폭을 다 씀). 달력이 모르면 봉으로 짐작(마지막 봉이 350분 전이면 단축 장).
- 마지막 점 = 일봉 종가(동시호가 · 마감 경매 반영)를 장 마감 자리에 — 5분봉 마지막 값과 종가가 다를 수 있다.
- prev · close · h · l = 일봉(그날 실제 최고 · 최저). 카드 숫자는 이것만 쓴다.
- 날짜 확인: 한국 = 카드 날짜와 같은 날, 미국 = 카드 날짜(한국 아침) 전 1 ~ 4일 안의 마지막 장. 안 맞거나 점이 모자라면 None → 홈은 옛 그림.
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import market_calendar as MC  # noqa: E402  그날 장 길이

SESSION_MIN = 390
MIN_POINTS = 20


def _card_day(s):
    try:
        y, m, d = (int(x) for x in str(s).split("."))
        return datetime.date(y, m, d)
    except (ValueError, TypeError):
        return None


def fetch(sym, card_date, us):
    try:
        import yfinance as yf
        t = yf.Ticker(sym)
        bars = t.history(period="5d", interval="5m", auto_adjust=False)
        daily = t.history(period="7d", interval="1d", auto_adjust=False)
    except Exception as e:   # 수집 실패 → 옛 그림
        print(f"[intraday] {sym}: 받기 실패 {type(e).__name__}")
        return None
    if bars is None or bars.empty or daily is None or len(daily) < 2:
        print(f"[intraday] {sym}: 자료 없음")
        return None
    day = bars.index[-1].date()
    want = _card_day(card_date)
    if want is None:
        return None
    if not day_ok(day, want, us):
        print(f"[intraday] {sym}: 장 날짜 {day} ↔ 카드 날짜 {want} 안 맞음 — 쓰지 않는다")
        return None
    dd = [i for i, x in enumerate(daily.index) if x.date() == day]
    if not dd or dd[-1] < 1:
        print(f"[intraday] {sym}: 일봉에 {day} 없음")
        return None
    i = dd[-1]
    row, prev = daily.iloc[i], float(daily["Close"].iloc[i - 1])
    one = bars[[x.date() == day for x in bars.index]]
    one = one[one["Close"].notna()]
    return shape(sym, day, list(one.index), [float(v) for v in one["Close"]], prev,
                 float(row["Close"]), float(row["High"]), float(row["Low"]), us)


def day_ok(day, want, us):
    """5분봉 날짜가 카드 날짜와 맞나 — 한국 = 같은 날, 미국 = 카드 날짜(한국 아침) 전 1 ~ 4일 안."""
    gap = (want - day).days
    ok = 1 <= gap <= 4 if us else gap == 0
    if ok and us and day.isoformat() != MC.prev_session("us", want):
        print(f"[intraday] 장 날짜 {day} ≠ 달력의 카드 전 마지막 장 {MC.prev_session('us', want)} — 그대로 쓰되 확인")
    return ok


def shape(sym, day, times, closes, prev, close, high, low, us):
    """그날 5분봉(times = 시각 · closes = 종가) + 일봉 값 → 카드 JSON 의 intraday. 네트워크 없음 — 시험(tools/test_special_days.py)이 이것을 부른다."""
    if len(times) < MIN_POINTS:
        print(f"[intraday] {sym}: 5분봉 {len(times)}개 — 모자라 쓰지 않는다")
        return None
    market = "us" if us else "kr"
    sess = MC.session(market, day)
    t0 = sess.open if sess else times[0]   # 0분 = 달력의 개장 시각(앞 봉이 빠져도 선이 왼쪽으로 밀리지 않게), 달력이 모르면 첫 봉
    m = [int((x - t0).total_seconds() // 60) for x in times]
    c = [round(float(v), 2) for v in closes]
    m, c = [mm for mm in m if mm >= 0], [cc for mm, cc in zip(m, c) if mm >= 0]   # 개장 전 봉은 뺀다
    close = round(float(close), 2)
    if sess:
        total = sess.minutes
    else:   # 달력은 휴장이라는데 봉이 있다 — 달력 표를 볼 것. 봉으로 짐작
        print(f"[intraday] {sym}: 장 달력에 {day} 장이 없다 — 봉으로 장 길이를 짐작 (market_calendar 표 확인)")
        total = SESSION_MIN if m[-1] >= SESSION_MIN - 40 else m[-1] + 5
    keep = [k for k, mm in enumerate(m) if mm <= total]
    m, c = [m[k] for k in keep], [c[k] for k in keep]
    # 야후 코스피 5분봉은 14:55 에서 끝난다(마지막 35분 없음, 11-13 확인) → 마지막 봉에서 마감 종가까지 곧게 잇는다.
    if m[-1] < total:
        m.append(total); c.append(close)
    if total != SESSION_MIN:   # 단축 장(11-27 210분) — 안 늘리면 선이 카드 왼쪽에만
        m = [round(mm * SESSION_MIN / total) for mm in m]
        print(f"[intraday] {sym}: {(sess.note if sess else '') or '장 길이 다름'} {total}분 → 390분 폭으로 늘림")
    out = {"sym": sym, "day": day.isoformat(), "prev": round(prev, 2), "close": close,
           "h": round(max(float(high), max(c)), 2), "l": round(min(float(low), min(c)), 2), "m": m, "c": c}
    print(f"[intraday] {sym}: {day} 점 {len(c)}개 · 전날 {out['prev']} → 종가 {close} · 최고 {out['h']} · 최저 {out['l']}")
    return out


if __name__ == "__main__":
    import json
    import sys
    sym = sys.argv[1] if len(sys.argv) > 1 else "^GSPC"
    print(json.dumps(fetch(sym, sys.argv[2], us=sym != "^KS11"), ensure_ascii=False)[:400])
