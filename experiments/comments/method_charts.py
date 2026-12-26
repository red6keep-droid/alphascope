"""투자법 글 속 그래프 — 규칙을 보이는 가상의 가격(실제 종목 · 실제 기록 아님)을 사이트 공용 그래프로 그린다.

글(methods_sample/<id>.md)에 `[[그림:이름]]` 이라고 적으면 SCENES[이름] 이 들어간다. 모양은 여기서 만들지 않는다:
제목(※) · 흰 카드 테두리 = render_course(_chart_title · _chart_white) · 가격 선 = dk.trend_card · 세로 막대 = daily-report/cards.col_chart · 가로 막대 = dk.bar_row.
매수 · 손절 · 매도한 날은 가로축 이름으로 적고, 그날 점과 가격은 trend_card 의 marks 가 붙인다.
"""
import html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "course"))
import design_kit as dk  # noqa: E402
import render_course as RC  # noqa: E402

CSS = ".mc-c{display:flex;align-items:flex-start;gap:5px;margin:10px 0 0;padding:0 6px;font-size:15px;line-height:23px;color:#4B5563;word-break:keep-all;}\n.mc-c i{flex:none;display:flex;align-items:center;height:23px;color:#6B7280;}\n"
STOP_LINE = "#93C5FD"   # 하락 기준선 연파랑(가이드라인 9절 기준선 두 개 선)
EMPH = {"매수": dk.UP, "손절": dk.DOWN, "손절 가격": dk.DOWN, "매도": dk.DOWN, "절반 매도": dk.DOWN, "나머지 매도": dk.DOWN,
        "20일 최고가": "#111", "지난 20일 최저가": "#111", "회사의 값어치": "#111", "가치주": "#111", "성장주": "#111"}   # 가로축 · 범례에서 굵게 — 매수 빨강 · 손절과 매도 파랑 · 기준 가격 검정
DENSE = 25   # trend_card 는 점이 24개를 넘어야 촘촘한 선(끝 값 · 고른 점만 숫자)


_MOVE = re.compile(r"(?<![\d.,~])(?<!~ )(\d[\d,]*(?:\.\d+)?%)(?=(?:씩|까지)?(?: 넘게)? (?:(상승|이익)|하락|손실|잃))")


def updown(htm, px=19):
    """문장 속 `15% 상승` · `5% 하락` · `25% 이익` · `5%씩 잃` → 숫자 앞 ▲ · ▼ + 증감 색 + 굵게(가이드라인 5절 — 숫자만, 말은 그대로). 범위(`7 ~ 8% 하락`)는 그대로. px = 그 자리 글자 크기."""
    rep = lambda m: (f'<span style="color:{dk.UP if m.group(2) else dk.DOWN};font-weight:700;white-space:nowrap;">{dk.tri_span(bool(m.group(2)), px)}{m.group(1)}</span>')   # noqa: E731
    return "".join(t if t.startswith("<") else _MOVE.sub(rep, t) for t in re.split(r"(<[^>]+>)", htm))


def note(cap):
    """그래프 아래 설명 — 느낌표 아이콘 + 글."""
    return f'<div class="mc-c"><i>{dk.EXCL_ICON}</i><span>{updown(html.escape(cap), 15)}</span></div>' if cap else ""


def fig(title, inner, cap=""):
    return (f'<div data-course-chart="1" style="margin:24px 0 28px;">{updown(RC._chart_title(title), 16)}{RC._chart_white(inner)}'
            + note(cap) + "</div>")


def line(title, p, days, cap="", refs=(), name="가격", unit="원"):
    """가격 선 하나 + 기준선. days = {순번: 가로축 이름} · refs = [(이름, 값 또는 값 목록, 색)]. 점 사이를 고르게 채워 촘촘한 선으로 그린다."""
    k = -(-(DENSE - 1) // (len(p) - 1))
    n = (len(p) - 1) * k + 1
    fill = [p[i // k] + (p[min(i // k + 1, len(p) - 1)] - p[i // k]) * (i % k) / k for i in range(n)]
    labels = [days.get(i // k, "") if i % k == 0 else "" for i in range(n)]
    series = [(name, fill, dk.CHART_MAIN, "solid")]
    for nm, v, c in refs:
        series.append((nm, [v[i // k] for i in range(n)] if isinstance(v, list) else [v] * n, c, "stepdash" if isinstance(v, list) else "guide"))
    marks = [i * k for i in days if i != len(p) - 1]
    tone = {i * k: EMPH[nm] if EMPH[nm] != "#111" else dk.CHART_MAIN for i, nm in days.items()}   # 점 · 값 = 매수 빨강 · 손절과 매도 파랑
    spans, buy = [], None   # 보유 구간 = 한 색: 손절로 끝나면 파랑, 상승해서 매도하거나 보유 중이면 빨강
    for i, nm in sorted(days.items()):
        if nm == "매수":
            buy = i
        elif buy is not None and nm in ("손절", "매도", "나머지 매도"):
            spans.append((buy * k, i * k, dk.DOWN if nm == "손절" else dk.UP))
            buy = None
    if buy is not None and buy < len(p) - 1:
        spans.append((buy * k, n - 1, dk.UP))
        tone[n - 1] = dk.UP
    return fig(title, dk.trend_card("", labels, series, lambda v: f"{v:,.0f}", legend_note=f"단위 : {unit}", bare=True, legend_plain=True, marks=marks, emph=EMPH, spans=spans, mark_tone=tone,
                                    marks_below=[i * k for i in days if 0 < i < len(p) - 1 and p[i] < p[i - 1]]), cap)


def cols(title, vals, cap=""):
    """거래 한 번에 막대 하나 — 부호 색."""
    C = RC._cards()
    chart = C.col_chart([(str(i + 1), [v]) for i, v in enumerate(vals)], [C.sign_bg], [C.sign_fg], fmt=lambda v: f"{v:+d}".replace("-", "−"))
    note = '<span style="display:block;"><span style="white-space:nowrap;">단위 : %</span></span>'
    return fig(title, dk.legend_top(chart, note), cap)


def hbars(title, rows, cap=""):
    """가로 막대 줄. rows = [(이름, 보조 글, 값, 값 글, 주인공인지)]."""
    top, widths = max(r[2] for r in rows), dk.bar_widths([r[0] for r in rows], [r[3] for r in rows])
    out = "".join(dk.bar_row(nm, v / top, dk.CHART_MAIN if main else dk.CHART_CMP, t, widths, sub=sub, first=i == 0) for i, (nm, sub, v, t, main) in enumerate(rows))
    return (f'<div data-course-chart="1" style="margin:24px 0 28px;">{updown(RC._chart_title(title), 16)}<div style="{dk.MULTI}margin:0;">{out}</div>'
            + note(cap) + "</div>")


def _turtle_win():
    p = [10000, 10200, 10450, 10300, 10800, 11200, 11000, 11730, 12100, 11850, 12500, 13100, 12800, 13500, 14100, 13800, 14300, 13900, 13500, 13300, 13000, 12600]
    low = [None, None] + [min(p[max(0, i - 6):i]) for i in range(2, len(p))]
    out = next(i for i in range(8, len(p)) if p[i] < low[i])
    p, low = p[:out + 1], low[:out + 1]
    return line("맞았을 때 : 상승하는 동안 보유", p, {1: "매수", 7: "절반 매도", out: "나머지 매도"}, refs=[("지난 20일 최저가", low, dk.CHART_CMP)],
                cap=f"15% 상승하면 절반을 매도해 이익을 챙깁니다. 나머지는 가격이 지난 20일 최저가 아래로 내려갈 때 매도합니다. 그림에서는 {round((p[out] / p[1] - 1) * 100)}% 상승한 가격입니다.")


def _stops(p, buys, stops):
    """매수 · 손절 날 이름표 — 손절 가격이 매수 가격의 5% 아래인지 확인한다."""
    for b, s in zip(buys, stops):
        assert abs(p[s] / p[b] - 0.95) < 0.001, (b, s)
    return {**{b: "매수" for b in buys}, **{s: "손절" for s in stops}}


def _breakouts():
    p = [9900, 9750, 9850, 9700, 10150, 9950, 10020, 9800, 9643, 9720, 9800, 9900, 10250, 10000, 10080, 9850, 9738, 9820, 9900, 10050, 10400, 10330, 10450, 10900, 11400, 11250, 11800, 12300, 12100, 12700, 13200]
    return line("큰 상승은 반드시 최고가를 넘습니다", p, _stops(p, (4, 12, 20), (8, 16)),
                cap="앞의 두 번은 최고가를 넘었다가 되돌아와 작게 잃었습니다. 세 번째도 매수할 때는 앞의 둘과 똑같아 보입니다. 미리 가려낼 수 없어서 넘을 때마다 매수합니다.")


def _sideways():
    p = [9900, 9800, 10100, 9950, 10000, 9750, 9595, 9680, 9800, 9900, 10200, 10000, 10080, 9850, 9690, 9770, 9900, 10000, 10300, 10050, 10120, 9900, 9785]
    return line("오르내리기만 할 때 : 손절이 되풀이", p, _stops(p, (2, 10, 18), (6, 14, 22)),
                cap="세 번 매수해 세 번 모두 5%씩 잃었습니다. 손실을 메워 줄 큰 상승이 없습니다.")


SCENES = {
    "turtle_buy": lambda: line("매수 : 지난 20일 최고가를 넘어선 날",
                               [9500, 9620, 9550, 9700, 9820, 9730, 9900, 10000, 9860, 9700, 9780, 9620, 9550, 9680, 9600, 9750, 9870, 9800, 9900, 9850, 9940, 10200],
                               {7: "20일 최고가", 21: "매수"}, refs=[("20일 최고가", 10000, dk.CHART_CMP)]),
    "turtle_stop": lambda: line("틀렸을 때 : 5% 하락하면 모두 매도", [10000, 10200, 10140, 10260, 10180, 10080, 9950, 10020, 9830, 9690, 9760, 9610, 9520], {1: "매수", 9: "손절"},
                                refs=[("손절 가격", 9690, STOP_LINE)], cap="매수할 때 손절 가격을 함께 정합니다. 가격이 내려오면 이유를 따지지 않고 매도합니다."),
    "turtle_win": _turtle_win,
    "turtle_why": _breakouts,
    "turtle_ten": lambda: cols("열 번 매수했다면", [-5, -5, 20, -5, -5, -5, 20, -5, -5, 20], cap="일곱 번을 더하면 35% 손실, 세 번을 더하면 60% 이익입니다. 자주 틀리고도 25% 이익이 남습니다."),
    "turtle_side": _sideways,
    "value_per": lambda: hbars("주가는 똑같이 10,000원", [("이익 2,000원", "", 5, "5배", True), ("이익 500원", "", 20, "20배", False)],
                               cap="한 주가 한 해에 버는 이익을 견줬습니다. 주가가 한 해 이익의 몇 배인지 잰 값이 주가수익비율(PER)입니다. 5배인 회사가 이익에 견줘 가격이 낮습니다."),
    "value_margin": lambda: hbars("값어치를 잘못 계산했더라도", [("계산한 값어치", "", 10000, "10,000원", False), ("실제 값어치", "나중에 알게 된 값어치", 8000, "8,000원", False), ("매수 가격", "", 6000, "6,000원", True)],
                                  cap="계산이 2,000원이나 틀렸는데도, 매수 가격은 실제 값어치보다 2,000원 낮습니다."),
    "value_flow": lambda: line("낮은 가격에 매수해 제자리에서 매도", [9600, 9900, 9300, 8600, 8800, 7900, 7100, 6400, 6000, 6300, 5700, 5900, 6600, 6400, 7200, 7800, 7600, 8500, 9000, 9500],
                               {8: "매수", 19: "매도"}, refs=[("회사의 값어치", 10000, dk.CHART_CMP)],
                               cap="여섯 달마다 다시 골라, 가격이 상승해 낮은 회사 목록에서 빠지면 매도합니다. 매수한 뒤 더 하락해도 손절하지 않습니다."),
    "value_gap": lambda: _gap(),
}


def _gap():
    grow, val = [100, 106, 112, 110, 122, 131, 128, 145, 160, 172, 190], [100, 103, 101, 105, 102, 104, 98, 103, 101, 104, 102]
    k = 3
    fill = lambda p: [p[i // k] + (p[min(i // k + 1, len(p) - 1)] - p[i // k]) * (i % k) / k for i in range((len(p) - 1) * k + 1)]   # noqa: E731
    a, b = fill(val), fill(grow)
    labels = ["처음"] + [""] * (len(a) - 2) + ["10년 뒤"]
    inner = dk.trend_card("", labels, [("가치주", a, dk.CHART_MAIN, "solid"), ("성장주", b, dk.CHART_SERIES[1], "solid")], lambda v: f"{v:,.0f}", bare=True, emph=EMPH)
    return fig("가격 차이가 더 벌어질 때", inner, "처음 가격을 100으로 두고 견줬습니다. 가치주가 크게 하락하지 않아도, 성장주가 훨씬 빨리 상승하면 차이는 벌어집니다.")
