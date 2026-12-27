"""`왜 이런 움직임일까?` 최종 목업 — 실적으로 움직인 그날의 간단 종목 화면을 발행 코드(full_us.build → cause_card.put) 그대로 다시 그린다.

    python experiments/cause-records/mock_cause_day.py --cache DIR JBL:2026-12-16 LEN:2026-12-17   # → output/mock_cause_day_<종목>.html
DIR = 상태 저장소 quick-state 를 푼 폴더(읽기용 사본). 일봉은 그날까지 잘라 쓴다 — 가격 · 추세 카드는 그날 값, 상세 값(매수의견 · 실적 표)은 저장된 지금 값.
원문 대조 칸(eps)이 생기기 전 판정 줄은 여기서 eps_doc 로 채워 본다(기록부에는 쓰지 않는다). 목업에서만 카드를 펼치고 화면이 카드 자리에서 시작한다.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(EXP, "stock-quick"), EXP]
os.environ["CAUSE_CARD"] = "true"
os.environ.setdefault("CAUSE_MAIN", os.path.dirname(EXP))
import full_us as FU  # noqa: E402
import cause_card as K  # noqa: E402
import cause_day as CDAY  # noqa: E402
import design_kit as dk  # noqa: E402
import market_calendar as MC  # noqa: E402
import state_git  # noqa: E402
from mock_cause_card import OPEN_JS  # noqa: E402


def fill_eps(sym, day):
    """그날 판정 줄에 eps 칸이 없으면 채운 줄로 바꿔 읽게 한다(이 실행의 메모리에서만)."""
    import pandas as pd
    ref = K.BOOK.format(ym=day[:7])
    rows = state_git.jsonl(ref)
    for r in rows:
        if r.get("type") == "verdict" and r["day"] == day and r["sym"] == sym and not r.get("eps"):
            lo, hi = (pd.Timestamp(x) + pd.Timedelta(hours=16) for x in (MC.prev_session("us", day), day))
            r["eps"] = CDAY.eps_check(r, CDAY.sec_candidates(sym, lo, hi)[0])
            print(sym, day, r["eps"])
    state_git._SHOWN[(state_git.ROOT, ref)] = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows).encode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("what", nargs="+")
    a = ap.parse_args()
    ref = json.load(open(os.path.join(EXP, "ref", "quick_ref.json"), encoding="utf-8"))["us"]
    for w in a.what:
        sym, day = w.split(":")
        same = [s for s, e in ref.items() if e.get("sector") == ref[sym].get("sector")][:60]
        bars = {s: [b for b in v if b["day"] <= day] for s, v in FU.bars(list(dict.fromkeys([sym] + same))).items()}
        fill_eps(sym, day)
        load = lambda n: FU._load(os.path.join(a.cache, n), {})   # noqa: E731
        earn = (load("earn_us.json") or {}).get("rows") or {}
        det = FU.details(a.cache, [sym], day, earn)
        html = FU.build(ref, bars, earn, det, FU.sec_tables(a.cache, [sym]), FU.history(a.cache, [sym]), load("fred_us.json"), only={sym})[sym]
        if "data-cause-card" not in html:
            sys.exit(f"{sym} {day} 카드 없음")
        i = html.index("data-cause-card")
        html = html[:i] + html[i:].replace('<details data-acc="1">', '<details data-acc="1" open>', 1)
        path = os.path.join(HERE, "output", f"mock_cause_day_{sym}.html")
        title = re.search(r'data-quick-title="([^"]+)"', html).group(1)
        dk.write_mock(html + FU.CC.SCRIPT + OPEN_JS, path, title)
        print(path, len(html) // 1024, "KB", dt.datetime.now().strftime("%H:%M"))


if __name__ == "__main__":
    main()
