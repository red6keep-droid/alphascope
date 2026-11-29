"""홈 증시 카드 재료(cards/report.json · kr-report.json) 를 올리기 전에 검사 — 특별한 날(단축 장 · 늦은 개장 · 휴장 뒤)에도 맞게 나왔나.

    python experiments/daily-report/check_card.py --card deploy-cards/cards/report.json --market us
    python experiments/daily-report/check_card.py --card deploy-home/cards/kr-report.json --market kr

- 하루 그래프(intraday)가 어긋났으면 그 키를 빼고 파일을 다시 쓴다 → 홈은 옛 그림으로(독자는 깨진 그래프를 보지 않음). 끝 코드 1 → 워크플로가 Slack.
- 카드 날짜가 장 달력과 안 맞으면(한국 카드가 휴장일 · 미국 그래프가 카드 전 마지막 장이 아님) 알리기만 한다(끝 코드 1).
- 문제 없으면 조용히 끝 코드 0. 네트워크 없음 · AI 0.
"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import market_calendar as MC  # noqa: E402

S, W = 390, 340   # 테마 fillDayChart: X(m) = min(m, 390) / 390 × 340


def _card_day(s):
    try:
        y, m, d = (int(x) for x in str(s).split("."))
        return dt.date(y, m, d)
    except (ValueError, TypeError):
        return None


def problems(card, market):
    """(그래프 문제 목록, 날짜 문제 목록, 그날 장 설명)."""
    graph, date, note = [], [], ""
    want = _card_day(card.get("date"))
    if want is None:
        return graph, [f"카드 날짜를 못 읽음: {card.get('date')!r}"], note
    if market == "kr":
        expect = want.isoformat()
        if not MC.is_session("kr", want):
            date.append(f"한국 카드 날짜 {expect} 는 장 달력상 휴장")
    else:
        expect = MC.prev_session("us", want)
    s = MC.session(market, expect)
    note = (f"{expect} {s.note} {s.open:%H:%M} ~ {s.close:%H:%M}" if s and s.note else f"{expect} 정규장" if s else f"{expect} 휴장")
    d = card.get("intraday")
    if not d:
        if s:
            graph.append("하루 그래프 없음 — 홈은 옛 그림")
        return graph, date, note
    m, c = d.get("m") or [], d.get("c") or []
    if d.get("day") != expect:
        graph.append(f"그래프 날짜 {d.get('day')} ≠ 달력의 기대 날짜 {expect}")
    if len(m) < 20 or len(m) != len(c):
        graph.append(f"점 수 이상: 분 {len(m)} · 값 {len(c)}")
        return graph, date, note
    if m[0] > 60:   # 앞 봉이 한 시간 넘게 빠짐
        graph.append(f"선이 {m[0]}분에서 시작 — 왼쪽 {m[0] / S * W:.0f}px 빔")
    if m[-1] != S:
        graph.append(f"선이 {m[-1]}분에서 끝남 — 오른쪽 {W - min(m[-1], S) / S * W:.0f}px 빔")
    if any(a >= b for a, b in zip(m, m[1:])):
        graph.append("분이 앞으로만 가지 않음")
    if c[-1] != d.get("close"):
        graph.append(f"마지막 점 {c[-1]} ≠ 종가 {d.get('close')}")
    try:
        if not (min(c) >= float(d["l"]) - 1e-6 and max(c) <= float(d["h"]) + 1e-6):
            graph.append("선이 그날 최고 · 최저 밖으로 나감")
    except (KeyError, TypeError, ValueError):
        graph.append("최고 · 최저 값 없음")
    return graph, date, note


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--card", required=True)
    ap.add_argument("--market", choices=("us", "kr"), required=True)
    a = ap.parse_args()
    if not os.path.exists(a.card):
        print(f"[카드 검사] {a.card} 없음 — 건너뜀")
        return 0
    card = json.load(open(a.card, encoding="utf-8"))
    graph, date, note = problems(card, a.market)
    print(f"[카드 검사] {a.card} · 카드 날짜 {card.get('date')} · 그날 장 {note}")
    if graph and card.get("intraday"):
        card.pop("intraday")
        with open(a.card, "w", encoding="utf-8") as f:
            json.dump(card, f, ensure_ascii=False)   # home_card.py 와 같은 꼴
        print("[카드 검사] 하루 그래프를 빼고 다시 씀 — 홈은 옛 그림")
    for x in graph + date:
        print(f"[카드 검사] 문제 · {x}")
    out = os.environ.get("GITHUB_OUTPUT")
    if out and (graph or date):
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"msg={note} — " + " / ".join(graph + date) + (" (그래프는 빼고 옛 그림으로 올림)" if graph else " (알림만)") + "\n")
    return 1 if (graph or date) else 0


if __name__ == "__main__":
    sys.exit(main())
