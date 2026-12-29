"""목업 — 금융주 6곳의 `회사는 돈을 더 벌고 있나?` 카드(분기 순이익 막대)를 한 화면에. 카드는 발행 함수(report_cards.profit_state · card_profit)를 그대로 부른다.

재료 = 상태 브랜치의 dart_fin_all.json · dart_corp.json · dart_prelim.json 을 둔 폴더(인자). 기존 목업 output/mock_105560.html 의 그 카드 자리에 끼운다. AI 0.
    python experiments/kr-stocks/mock_fin_profit.py <재료 폴더>
"""
import datetime
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import render_kr as K  # noqa: E402
import collect_kr_fin as F  # noqa: E402
import universe_kr as U  # noqa: E402
import mock_op_summary as MO  # noqa: E402


def div_at(html, start):
    """start 에서 시작하는 <div> 하나를 짝 맞춰 자른다 → 끝 자리."""
    depth = 0
    for m in re.finditer(r"<div\b|</div>", html[start:]):
        depth += 1 if m.group() != "</div>" else -1
        if depth == 0:
            return start + m.end()
    raise ValueError("div 짝이 안 맞음")


def find_card(html):
    """실적 탭 첫 카드(회사는 돈을 더 벌고 있나?)의 (시작, 끝)."""
    grid = html.index('data-grid="cards"', html.index('<h2 data-tab="실적"'))
    a = html.index("<div", grid)
    b = div_at(html, a)
    if "돈을 더 벌고" not in html[a:b]:
        raise ValueError("매출 카드 자리가 아님")
    return a, b


def main(src):
    load = lambda f: json.load(open(os.path.join(src, f), encoding="utf-8"))   # noqa: E731
    corp, fin = load("dart_corp.json")["map"], load("dart_fin_all.json")
    K.PRELIM.update(load("dart_prelim.json"))
    names = {c[0]: c[1] for c in U.CANDIDATES if c[0] in U.PROFIT_BASIS}
    extra = {"capex": {x: F._rows(fin[corp[x[:6]]], datetime.date.today()) for x in names}}
    cards = []
    for sym, name in names.items():
        s = {"sym": sym, "code": sym[:6], "name": name}
        K.build_expect(s, extra, set())
        html = K.RP._dk.formal(K.sec_expect(s))
        a = html.index("<div", html.index('data-grid="cards"'))
        cards.append(f"<div>{MO.tag(name)}{html[a:div_at(html, a)]}</div>")
    html = open(os.path.join(BASE, "output", "mock_105560.html"), encoding="utf-8").read()
    a, b = find_card(html)
    out = os.path.join(BASE, "output", "mock_fin_profit_105560.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html[:a] + "".join(cards) + html[b:])
    print(out, len(cards))


if __name__ == "__main__":
    main(sys.argv[1])
