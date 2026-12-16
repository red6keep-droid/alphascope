"""미국 리포트가 다룰 장이 끝났는지 확인 (게시 전 맨 앞 검사).

2026-12-16: 예비 GitHub cron 이 17시간 늦게 뉴욕 11:55(장중)에 돌아 12-16 리포트를 장중 값으로 게시했다.
뒤의 정시 실행들은 `이미 게시됨` 으로 건너뛰어, 리포트 · 시황 묶음 · 시황 글이 모두 장중 값(S&P −0.52%, 종가 −1.30%)으로 남았고
전장 일지는 값 대조에 걸려 나가지 않았다. cron 은 늦게도 돌 수 있으니, 시각이 아니라 장 마감을 기준으로 막는다.

리포트(KST 날짜 D)가 다루는 장 = D 앞의 마지막 미국 거래일. 그 장의 마감(단축 장 포함, market_calendar) + 여유 시간이
지나지 않았으면 closed=false — 이후 단계를 모두 건너뛴다. 다음 정시 실행(외부 cron · 22:00 · 23:30 UTC)이 다시 쓴다.

GITHUB_OUTPUT 에 closed=true|false 를 기록한다. 달력 확인이 실패하면 true(그날 리포트가 빠지지 않게 — 예전과 같은 동작).
"""

import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

KST = dt.timezone(dt.timedelta(hours=9))
SETTLE_MIN = 20   # 마감 뒤 종가 · 일봉이 자리 잡을 여유 (12-15: 야후 일봉 종가는 마감 뒤 수 분 안에 들어옴)


def _set_output(closed):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"closed={'true' if closed else 'false'}\n")


def check(now=None):
    """(closed, 설명). now = 시각(시간대 있음) — 시험용."""
    import market_calendar as mc
    now = now or dt.datetime.now(dt.timezone.utc)
    day = now.astimezone(KST).date()
    last = mc.prev_session("us", day.isoformat())
    s = mc.session("us", last)
    ready = s.close + dt.timedelta(minutes=SETTLE_MIN)
    msg = f"다룰 장 {last} · 마감 {s.close:%H:%M} ET · 지금 {now.astimezone(s.close.tzinfo):%m-%d %H:%M} ET"
    return now >= ready, msg


def selftest():
    et = dt.timezone(dt.timedelta(hours=-5))
    cases = [
        (dt.datetime(2026, 12, 15, 11, 55, tzinfo=et), False),   # 12-16 사고: 장중
        (dt.datetime(2026, 12, 15, 16, 10, tzinfo=et), False),   # 마감 직후 여유 안
        (dt.datetime(2026, 12, 15, 17, 0, tzinfo=et), True),     # 외부 cron 정시
        (dt.datetime(2026, 12, 15, 9, 0, tzinfo=et), True),      # KST 23:00 = 12-15 리포트(12-14 장) 늦은 실행
        (dt.datetime(2026, 11, 27, 13, 30, tzinfo=et), True),    # 단축 장(13:00 마감) 뒤
        (dt.datetime(2026, 11, 27, 12, 30, tzinfo=et), False),   # 단축 장 중
    ]
    bad = [(t, want) for t, want in cases if check(t)[0] != want]
    for t, want in bad:
        print(f"틀림: {t} → 기대 {want} · {check(t)[1]}")
    print("selftest", "통과" if not bad else f"{len(bad)}건 틀림")
    return not bad


def main():
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    try:
        closed, msg = check()
    except Exception as e:  # noqa: BLE001
        print(f"::warning::장 마감 확인 실패 ({e}) — 마감된 것으로 보고 진행합니다.")
        _set_output(True)
        return
    if closed:
        print(f"장 마감 확인 — {msg}")
    else:
        print(f"::warning::아직 장 마감 전 — {msg}. 이후 단계를 모두 건너뜁니다(다음 정시 실행이 씀).")
    _set_output(closed)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
