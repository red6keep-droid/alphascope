"""목업 — 금융주 `회사는 돈을 더 벌고 있나?` 카드를 매출 대신 순이익 · 영업이익(DART)으로.

은행 · 보험은 `매출액` 계정이 없고 출처마다 매출 기준이 달라, 분기 순이익을 1년 전 같은 분기와 견준다.
A안 = 분기 순이익 막대(1년 전 | 이번) · B안 = 1년 전 대비 선. 지금 카드는 블로그에 나간 페이지에서 그대로 가져온다.
재료 = 상태 브랜치의 dart_fin_all.json · dart_corp.json · dart_prelim.json 을 둔 폴더(인자). 기존 목업 output/mock_105560.html 의 그 카드 자리에 끼운다. AI 0.
    python experiments/kr-stocks/mock_fin_profit.py <재료 폴더>
"""
import datetime
import json
import os
import re
import statistics
import sys
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import render_kr as K  # noqa: E402
import collect_kr_fin as F  # noqa: E402
import report_cards as RC  # noqa: E402
import universe_kr as U  # noqa: E402
import mock_op_summary as MO  # noqa: E402

R, RP, dk = K.R, K.RP, K.RP._dk
TITLE = "회사는 돈을 더 벌고 있나?"
PCT = 5   # 매출 카드와 같은 기준 — 1년 전보다 5% 넘게 늘면 늘고 있음, 5% 넘게 줄면 줄고 있음
OTHERS = "다른 금융주 5곳"
TIP = ("은행 · 보험사가 세금 · 이자까지 다 빼고 남긴 돈(순이익)이 1년 전 같은 3개월보다 늘었는지\n"
       "· 나누는 법 : 1년 전보다 5% 넘게 늘면 늘고 있음, 5% 넘게 줄면 줄고 있음, 그 사이는 비슷함\n"
       "· 순이익 : 모든 비용과 세금을 뺀 최종 이익\n"
       "· 영업이익 : 본업에서 남긴 돈. 은행은 이자 · 수수료, 보험은 보험료 · 투자에서 번 돈에서 비용을 뺀 것\n"
       "· 1년 전 같은 분기와 견주는 이유 : 이 금융주 6곳은 2024년 · 2025년 모두 4분기 순이익이 3분기보다 적었다. 바로 앞 분기와 견주면 이런 계절 차이가 섞인다")


def card(name, rows, others, plan, prelim):
    """금융주 한 곳의 카드 HTML. rows = DART 분기 줄, others = 다른 금융주 줄 목록."""
    last, by = rows[-1], {r["cq"]: r for r in rows}
    ago = lambda r: by.get(f"{int(r['cq'][:4]) - 1}{r['cq'][4:]}")   # noqa: E731
    yoy = last["ni_yoy"]
    state = "늘고 있음" if yoy >= PCT else "줄고 있음" if yoy <= -PCT else "비슷함"

    def med(cq):
        xs = [r["ni_yoy"] for o in others for r in o if r["cq"] == cq and r.get("ni_yoy") is not None]
        return statistics.median(xs) if len(xs) == len(others) else None
    p = med(last["cq"])
    q = dk.q_axis(last["cq"])
    first = f"{q} 순이익은 {K._won(last['ni'])}으로 1년 전보다 {abs(yoy):.0f}% {'늘었다' if yoy >= 0 else '줄었다'}."
    if p is not None:
        first += f" 같은 때 {OTHERS}은 보통 {R._sgn(p, 0)}%였다."
    lines = [(first, "plain")]
    if plan == "A":
        show = [r for r in rows[-6:] if ago(r)]
        big = max(abs(x["ni"]) for r in show for x in (r, ago(r)))
        unit, word = (1e12, "조원") if big >= 1e12 else (1e8, "억원")
        chart = R._chart_card([(dk.q_axis(r["cq"]), [ago(r)["ni"] / unit, r["ni"] / unit]) for r in show], [R._gray, lambda v: R._AMBER], [R._note_fg, R._note_fg],
                              [("1년 전 같은 분기", R._GRAY_BAR), ("그 분기", R._AMBER)], fmt=lambda v: f"{v:,.1f}" if unit == 1e12 else f"{v:,.0f}")
        lines.append((f'{dk.CHART_TITLE_M}분기 순이익 ({word})</span>{chart}', "html"))
    else:
        show = [r for r in rows if r.get("ni_yoy") is not None][-8:]
        chart = R.line_chart([dk.q_axis(r["cq"]) for r in show], [(name, [r["ni_yoy"] for r in show], R.LINE_THIS, False), (OTHERS, [med(r["cq"]) for r in show], R.LINE_GRAY, True)],
                             lambda v: f"{v:+.0f}".replace("-", "−"), "%")
        lines.append((f'{dk.CHART_TITLE_M}분기 순이익, 1년 전 대비</span>{chart}', "html"))
    chg = lambda v: "1년 전과 같음" if round(v) == 0 else f"1년 전보다 {R._sgn(v, 0)}%"   # noqa: E731
    if last.get("opinc") is not None:
        lines.append(("row", "영업이익", K._won(last["opinc"]), "본업에서 남긴 돈" + (f" · {chg(last['opinc_yoy'])}" if last.get("opinc_yoy") is not None else "")))
    y1, y0 = [r["ni"] for r in rows[-4:]], [r["ni"] for r in rows[-8:-4]]
    if len(y0) == 4 and None not in y1 + y0:
        lines.append(("row", "최근 1년 순이익", K._won(sum(y1)), f"4개 분기 합 · 그 전 1년보다 {R._sgn((sum(y1) / sum(y0) - 1) * 100, 0)}%"))
    if p is not None:
        lines.append(("row", f"{OTHERS}과 차이", R._pp(yoy - p), "같은 분기 순이익 증가율 가운데 값과 비교"))
    head, note = RC.prelim_lines(prelim, rows)
    lines = head + lines
    if note:
        R.add_small_note(lines, note)
    theme, col = R.EXPECT_THEME.get(state, ("neutral", R.MUTED))
    print(f"[{plan}] {name} {last['cq']} {state} |", MO.plain(first), "|", [x[1:4] for x in lines if x[0] == "row"])
    return dk.formal(R._state_card(TITLE, state, theme, col, lines, "", tip=dk.with_src(TIP, "금융감독원 전자공시(OpenDART)"), fold=True, opened=True))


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


def live(slug):
    """블로그에 지금 나가 있는 카드 그대로."""
    req = urllib.request.Request(f"https://www.newfact.app/p/{slug}.html", headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=40).read().decode("utf-8")
    a, b = find_card(html)
    return html[a:b]


def main(src):
    load = lambda f: json.load(open(os.path.join(src, f), encoding="utf-8"))   # noqa: E731
    corp, fin, pre = load("dart_corp.json")["map"], load("dart_fin_all.json"), load("dart_prelim.json")
    names = {c[0][:6]: (c[1], c[2]) for c in U.CANDIDATES if c[3] == "금융"}
    rows = {c: F._rows(fin[corp[c]], datetime.date.today()) for c in names}
    make = lambda c, plan: card(names[c][0], rows[c], [rows[x] for x in names if x != c], plan, pre.get(c))   # noqa: E731
    kb, sh = "105560", "055550"
    parts = [("KB금융 — 지금 (블로그에 나간 카드)", live(names[kb][1])), ("KB금융 — A안 (추천) 분기 순이익 막대", make(kb, "A")), ("KB금융 — B안 1년 전 대비 선", make(kb, "B")),
             ("신한지주 — 지금 (블로그에 나간 카드)", live(names[sh][1])), ("신한지주 — A안 (추천)", make(sh, "A"))]
    parts += [(f"{names[c][0]} — A안 (추천)", make(c, "A")) for c in names if c not in (kb, sh)]
    html = open(os.path.join(BASE, "output", "mock_105560.html"), encoding="utf-8").read()
    a, b = find_card(html)
    # 두 칸 격자 안이라 이름표와 카드를 한 덩어리로 묶는다
    html = html[:a] + "".join(f"<div>{MO.tag(t)}{h}</div>" for t, h in parts) + html[b:]
    out = os.path.join(BASE, "output", "mock_fin_profit_105560.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
