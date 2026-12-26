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
        "20일 최고가": "#111", "지난 20일 최저가": "#111", "회사의 값어치": "#111", "1년 최고가": "#111", "30% 하락한 가격": "#111", "매수 기준": dk.UP, "매도 기준": dk.DOWN,
        "60거래일 뒤 매도": dk.DOWN, "가치주": "#111", "성장주": "#111"}   # 가로축 · 범례에서 굵게 — 매수 빨강 · 손절과 매도 파랑 · 기준 가격 검정
DENSE = 25   # trend_card 는 점이 24개를 넘어야 촘촘한 선(끝 값 · 고른 점만 숫자)


_MOVE = re.compile(r"(?<![\d.,~])(?<!~ )(\d[\d,]*(?:\.\d+)?%)(?=(?:씩|까지)?(?: 넘게)? (?:(상승|이익)|하락|손실|잃))")


def updown(htm, px=19):
    """문장 속 `15% 상승` · `5% 하락` · `25% 이익` · `5%씩 잃` → 숫자 앞 ▲ · ▼ + 증감 색 + 굵게(가이드라인 5절 — 숫자만, 말은 그대로). 범위(`7 ~ 8% 하락`)는 그대로. px = 그 자리 글자 크기."""
    rep = lambda m: (f'<span style="color:{dk.UP if m.group(2) else dk.DOWN};font-weight:700;white-space:nowrap;">{dk.tri_span(bool(m.group(2)), px)}{m.group(1)}</span>')   # noqa: E731
    return "".join(t if t.startswith("<") else _MOVE.sub(rep, t) for t in re.split(r"(<[^>]+>)", htm))


def note(cap):
    """그래프 아래 설명 — 느낌표 아이콘 + 글."""
    return f'<div class="mc-c"><i>{dk.EXCL_ICON}</i><span>{updown(html.escape(cap), 15)}</span></div>' if cap else ""


def head(title):
    """그래프 제목 — 아래 느낌표 설명과 같은 자리에서 시작(흰 카드 테두리보다 6 안쪽)."""
    return f'<div style="padding:0 6px;">{updown(RC._chart_title(title), 16)}</div>'


def fig(title, inner, cap=""):
    return (f'<div data-course-chart="1" style="margin:24px 0 28px;">{head(title)}{RC._chart_white(inner)}'
            + note(cap) + "</div>")


def room(*vals):
    """세로축 범위 — 가장 높은 값이 맨 위 눈금에 붙으면(반 칸 안) 눈금을 한 칸 더 둔다."""
    lo, hi = min(vals), max(vals)
    t = dk._trend_ticks(lo, hi)
    step = t[1] - t[0]
    return (lo, t[-1] + step * 0.01) if hi > t[-1] - step / 2 else (lo, hi)


def line(title, p, days, cap="", refs=(), name="가격", unit="원", vrange=None):
    """가격 선 하나 + 기준선. days = {순번: 가로축 이름} · refs = [(이름, 값 또는 값 목록, 색)]. 점 사이를 고르게 채워 촘촘한 선으로 그린다."""
    k = -(-(DENSE - 1) // (len(p) - 1))
    n = (len(p) - 1) * k + 1
    fill = [p[i // k] + (p[min(i // k + 1, len(p) - 1)] - p[i // k]) * (i % k) / k for i in range(n)]
    labels = [days.get(i // k, "") if i % k == 0 else "" for i in range(n)]
    vrange = vrange or room(*p, *(x for _, v, _ in refs for x in (v if isinstance(v, list) else [v]) if x is not None))
    low = [p[i] for i in days if 0 < i < len(p) - 1 and p[i] < p[i - 1]]   # 값을 점 아래에 적는 표시
    t = dk._trend_ticks(*vrange)
    if low and min(low) - t[0] < (t[1] - t[0]) * 0.3:   # 맨 아래 눈금에 붙으면 값이 가로축 이름과 겹치므로 눈금을 한 칸 더 둔다
        vrange = (t[0] - (t[1] - t[0]) * 0.01, vrange[1])
    series = [(name, fill, dk.CHART_MAIN, "solid")]
    for nm, v, c in refs:
        if isinstance(v, list) and nm.endswith("평균"):   # 평균선은 계단이 아니라 이어진 선
            series.append((nm, [v[i // k] + (v[min(i // k + 1, len(v) - 1)] - v[i // k]) * (i % k) / k for i in range(n)], c, "guide"))
            continue
        series.append((nm, [v[i // k] for i in range(n)] if isinstance(v, list) else [v] * n, c, "stepdash" if isinstance(v, list) else "guide"))
    marks = [i * k for i in days if i != len(p) - 1]
    tone = {i * k: EMPH[nm] if EMPH.get(nm, "#111") != "#111" else dk.CHART_MAIN for i, nm in days.items()}   # 점 · 값 = 매수 빨강 · 손절과 매도 파랑
    spans, buy = [], None   # 보유 구간 = 한 색: 매수보다 낮은 가격에 매도하면 파랑, 상승해서 매도하거나 보유 중이면 빨강
    for i, nm in sorted(days.items()):
        if nm == "매수":
            buy = i if buy is None else buy   # 여러 번 나눠 매수하면 첫 매수부터
        elif buy is not None and nm in ("손절", "매도", "나머지 매도", "60거래일 뒤 매도"):
            spans.append((buy * k, i * k, dk.DOWN if p[i] < p[buy] else dk.UP))
            buy = None
    if buy is not None and buy < len(p) - 1:
        spans.append((buy * k, n - 1, dk.UP))
        tone[n - 1] = dk.UP
    return fig(title, dk.trend_card("", labels, series, lambda v: f"{v:,.0f}", legend_note=f"단위 : {unit}", bare=True, legend_plain=True, marks=marks, emph={**EMPH, **{nm: "#111" for nm in [*days.values(), *(x[0] for x in refs)] if nm not in EMPH}}, spans=spans, mark_tone=tone, vrange=vrange,
                                    marks_below=[i * k for i in days if 0 < i < len(p) - 1 and p[i] < p[i - 1]]), cap)


def cols(title, vals, cap="", names=None, unit="%"):
    """세로 막대. 단위가 % 면 거래 한 번에 막대 하나(부호 색), 다른 단위면 크기(주황)."""
    C = RC._cards()
    sign = unit == "%"
    chart = C.col_chart([(names[i] if names else str(i + 1), [v]) for i, v in enumerate(vals)], [C.sign_bg if sign else C.amber], [C.sign_fg if sign else (lambda v: "#111")],
                        fmt=lambda v: (f"{v:+g}" if sign else f"{v:,g}").replace("-", "−"))
    chart = re.sub(r">(−?\d{4,})<", lambda m: f">{int(m.group(1).replace('−', '-')):,}<".replace("-", "−"), chart)   # 세로축 숫자 쉼표
    unit_html = f'<span style="display:block;"><span style="white-space:nowrap;">단위 : {unit}</span></span>'
    return fig(title, dk.legend_top(chart, unit_html), cap)


def vbars(title, rows, cap="", unit="원"):
    """항목 셋을 견주는 세로 막대. rows = [(이름, 값, 주인공인지)] — 주인공 주황 · 나머지 비교 회색."""
    C = RC._cards()
    main = {v for _, v, m in rows if m}
    chart = C.col_chart([(nm, [v]) for nm, v, _ in rows], [lambda v: C.amber(v) if v in main else C.gray(v)], [lambda v: "#111"], fmt=lambda v: f"{v:,.0f}")
    chart = re.sub(r">(\d{4,})<", lambda m: f">{int(m.group(1)):,}<", chart)   # 세로축 숫자 쉼표
    return fig(title, dk.legend_top(chart, f'<span style="display:block;"><span style="white-space:nowrap;">단위 : {unit}</span></span>'), cap)


def pair(title, names, a, b, cap="", ends=("처음", "지금"), unit="", mids=None):
    """두 선 견주기 — 첫 선이 주인공(주황), 둘째는 청록. a · b = 같은 개수의 값, ends = 가로축 양 끝 이름, mids = {순번: 가로축 이름}."""
    assert len(a) == len(b)
    k = -(-(DENSE - 1) // (len(a) - 1))
    fill = lambda p: [p[i // k] + (p[min(i // k + 1, len(p) - 1)] - p[i // k]) * (i % k) / k for i in range((len(p) - 1) * k + 1)]   # noqa: E731
    labels = [""] * ((len(a) - 1) * k + 1)
    for i, nm in {0: ends[0], len(a) - 1: ends[1], **(mids or {})}.items():
        labels[i * k] = nm
    inner = dk.trend_card("", labels, [(names[0], fill(a), dk.CHART_MAIN, "solid"), (names[1], fill(b), dk.CHART_SERIES[1], "solid")], lambda v: f"{v:,.0f}",
                          legend_note=f"단위 : {unit}" if unit else "", bare=True, emph={n: "#111" for n in (*names, *(mids or {}).values())}, vrange=room(*a, *b))
    return fig(title, inner, cap)


def hbars(title, rows, cap=""):
    """가로 막대 줄. rows = [(이름, 보조 글, 값, 값 글, 주인공인지)]."""
    top, widths = max(r[2] for r in rows), dk.bar_widths([r[0] for r in rows], [r[3] for r in rows])
    out = "".join(dk.bar_row(nm, v / top, dk.CHART_MAIN if main else dk.CHART_CMP, t, widths, sub=sub, first=i == 0, side=22, val_gap=20, val_px=16) for i, (nm, sub, v, t, main) in enumerate(rows))
    return (f'<div data-course-chart="1" style="margin:24px 0 28px;">{head(title)}<div style="{dk.MULTI}margin:0;">{out}</div>'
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


DCA_P, DCA_WON = (10000, 8000, 6000, 8000, 10000), 120000   # 정액 분할 매수: 다섯 달 가격 · 달마다 넣는 금액
DCA_N = [DCA_WON // x for x in DCA_P]
DCA_MONTHS = ["첫 달", "둘째 달", "셋째 달", "넷째 달", "다섯째 달"]


def _dca_buy():
    p = [9600, 9800, 10000, 9900, 9500, 8800, 8500, 8000, 8150, 8050, 7400, 6700, 6000, 6050, 5950, 6600, 7300, 8000, 7900, 8200, 8700, 9500, 10000]
    assert tuple(p[2::5]) == DCA_P
    return line("매수 : 매달 첫 거래일, 가격을 보지 않고", p, {i: "매수" for i in range(2, 23, 5)})


def _dca_avg():
    n, paid = sum(DCA_N), DCA_WON * len(DCA_P)
    avg, gain = round(paid / n), round((DCA_P[-1] * n / paid - 1) * 100)
    return hbars("가격은 처음과 같은데 이익이 납니다", [("마지막 주가", "", DCA_P[-1], f"{DCA_P[-1]:,}원", False), ("평균 매수 가격", "", avg, f"{avg:,}원", True)],
                 cap=f"다섯 달 동안 {paid // 10000}만원으로 {n}주를 매수했습니다. 낮은 가격에서 많이 매수해 평균이 낮아졌고, 가격이 처음으로 되돌아왔을 뿐인데 {gain}% 이익입니다.")


def _dca_rise():
    p = (10000, 11000, 12000)
    once, split = p[-1] / p[0] - 1, sum(p[-1] / x for x in p) / len(p) - 1
    return hbars("가격이 상승하기만 했다면", [("한 번에 매수", "", once, f"{once * 100:.0f}%", False), ("나눠서 매수", "", split, f"{split * 100:.0f}%", True)],
                 cap=f"가격이 10,000원에서 11,000원, 12,000원으로 상승한 석 달입니다. 첫 달에 모두 매수하면 {once * 100:.0f}% 이익, 석 달에 나눠 매수하면 {split * 100:.0f}% 이익입니다.")


def _ctr_fail():
    p = [10000, 9700, 9800, 9200, 8600, 8800, 8000, 7300, 7500, 6800, 7000, 6900, 6600, 6700, 6300, 6400, 6000, 6100, 5800, 5600, 5440]
    return line("되돌아오지 않을 때 : 60거래일 뒤 매도", p, {9: "매수", 20: "60거래일 뒤 매도"}, refs=[("30% 하락한 가격", 7000, dk.CHART_CMP)],
                cap=f"매수한 뒤에도 하락이 이어져 {round((1 - p[20] / p[9]) * 100)}% 손실로 끝났습니다. 매수할 때의 모습은 되돌아온 경우와 똑같습니다.")


SCENES = {
    "ctr_price": lambda: line("매수 : 1년 최고가보다 30% 넘게 하락한 날", [9500, 9800, 10000, 9700, 9800, 9300, 8700, 8900, 8200, 7600, 7800, 7200, 6800, 7000, 6900, 7300, 7200, 7600, 7900],
                              {2: "1년 최고가", 12: "매수", 18: "매도"}, refs=[("30% 하락한 가격", 7000, dk.CHART_CMP)],
                              cap="1년 최고가 10,000원에서 30% 하락한 가격은 7,000원입니다. 가격이 6,800원으로 내려온 날 매수했습니다."),
    "ctr_rsi": lambda: line("같은 기간의 상대강도지수", [58, 64, 68, 55, 57, 46, 39, 44, 36, 32, 38, 31, 26, 34, 32, 41, 39, 46, 53], {12: "매수", 18: "매도"},
                            refs=[("매수 기준", 30, "#FCA5A5"), ("매도 기준", 50, STOP_LINE)], unit="점", vrange=(0, 100),
                            cap="30 아래로 내려온 날 매수하고, 50 위로 돌아온 날 매도했습니다."),
    "ctr_gap": lambda: _ctr_gap_line(),
    "ctr_fail": _ctr_fail,
    "dca_buy": _dca_buy,
    "dca_shares": lambda: cols("같은 12만원으로 매수한 주식 수", DCA_N, names=DCA_MONTHS, unit="주",
                               cap="가격이 10,000원인 첫 달에는 12주, 6,000원으로 내려온 셋째 달에는 20주를 매수했습니다."),
    "dca_avg": _dca_avg,
    "dca_lump": lambda: hbars("10년 뒤 더 많이 불어난 쪽", [("한 번에 넣기", "", 67, "67%", False), ("나눠 넣기", "", 33, "33%", True)],
                              cap="1926 ~ 2011년 미국에서 주식 60%, 채권 40%로 담은 결과입니다. 시작한 달을 바꿔 가며 견주면 세 번에 두 번꼴로 한 번에 넣은 쪽이 앞섰습니다."),
    "dca_rise": _dca_rise,
    "turtle_buy": lambda: line("매수 : 지난 20일 최고가를 넘어선 날",
                               [9500, 9620, 9550, 9700, 9820, 9730, 9900, 10000, 9860, 9700, 9780, 9620, 9550, 9680, 9600, 9750, 9870, 9800, 9900, 9850, 9940, 10200],
                               {7: "20일 최고가", 21: "매수"}, refs=[("20일 최고가", 10000, dk.CHART_CMP)]),
    "turtle_stop": lambda: line("틀렸을 때 : 5% 하락하면 모두 매도", [10000, 10200, 10140, 10260, 10180, 10080, 9950, 10020, 9830, 9690, 9760, 9610, 9520], {1: "매수", 9: "손절"},
                                refs=[("손절 가격", 9690, STOP_LINE)], cap="매수할 때 손절 가격을 함께 정합니다. 가격이 내려오면 이유를 따지지 않고 매도합니다."),
    "turtle_win": _turtle_win,
    "turtle_why": _breakouts,
    "turtle_ten": lambda: cols("열 번 매수했다면", [-5, -5, 20, -5, -5, -5, 20, -5, -5, 20], cap="일곱 번을 더하면 35% 손실, 세 번을 더하면 60% 이익입니다. 자주 틀리고도 25% 이익이 남습니다."),
    "turtle_side": _sideways,
    "value_per": lambda: hbars("주가가 똑같이 10,000원일 때, 한 해에 버는 이익", [("A 회사", "주가 = 5년 치 이익 → 5배", 2000, "2,000원", True), ("B 회사", "주가 = 20년 치 이익 → 20배", 500, "500원", False)],
                               cap="한 주가 버는 이익입니다. 이익이 큰 A 회사는 5년이면 주가만큼 벌고, B 회사는 20년이 걸립니다. 주가가 한 해 이익의 몇 배인지 잰 값이 주가수익비율(PER)입니다. 이익이 클수록 배수는 작아지고, 배수가 작을수록 이익에 견줘 주가가 낮습니다."),
    "value_margin": lambda: vbars("값어치를 잘못 계산했더라도", [("계산한 값어치", 10000, False), ("실제 값어치", 8000, False), ("매수 가격", 6000, True)],
                                  cap="계산이 2,000원이나 틀렸는데도, 매수 가격은 실제 값어치보다 2,000원 낮습니다."),
    "value_flow": lambda: line("낮은 가격에 매수해 제자리일 때 매도", [9600, 9900, 9300, 8600, 8800, 7900, 7100, 6400, 6000, 6300, 5700, 5900, 6600, 6400, 7200, 7800, 7600, 8500, 9000, 9500],
                               {8: "매수", 19: "매도"}, refs=[("회사의 값어치", 10000, dk.CHART_CMP)],
                               cap="회사의 값어치가 10,000원일 때입니다. 여섯 달마다 다시 골라, 가격이 상승해 낮은 회사 목록에서 빠지면 매도합니다. 매수한 뒤 더 하락해도 손절하지 않습니다."),
    "value_gap": lambda: _gap(),
}


def _gap():
    return pair("가격 차이가 더 벌어질 때", ("가치주", "성장주"), [100, 103, 101, 105, 102, 104, 98, 103, 101, 104, 102], [100, 106, 112, 110, 122, 131, 128, 145, 160, 172, 190],
                "처음 가격을 100으로 두고 견줬습니다. 가치주가 크게 하락하지 않아도, 성장주가 훨씬 빨리 상승하면 차이는 벌어집니다.", ends=("처음", "10년 뒤"))


GAP_CAP = "나쁜 소식으로 값어치는 1,500원 줄었는데 가격은 3,200원 하락했습니다. 지나치게 하락한 1,700원이 되돌아오기를 기다립니다."


def _ctr_gap_line():
    price = [9900, 10050, 9950, 10000, 10050, 10000, 9200, 8900, 8100, 7600, 7700, 7100, 6900, 6950, 6800]
    worth = [10000] * 6 + [8500] * 9
    k = 2
    fill = lambda p: [p[i // k] + (p[min(i // k + 1, len(p) - 1)] - p[i // k]) * (i % k) / k for i in range((len(p) - 1) * k + 1)]   # noqa: E731
    a = fill(price)
    labels = [""] * len(a)
    labels[5 * k], labels[-1] = "나쁜 소식", "지금"
    inner = dk.trend_card("", labels, [("가격", a, dk.DOWN, "solid"), ("회사의 값어치", fill(worth), dk.CHART_SERIES[1], "solid")], lambda v: f"{v:,.0f}",
                          legend_note="단위 : 원", bare=True, emph={**EMPH, "가격": dk.DOWN, "나쁜 소식": "#111", "지금": dk.DOWN},
                          spans=[(0, 5 * k, dk.CHART_MAIN)], mark_tone={len(a) - 1: dk.DOWN}, vrange=room(*price, *worth))   # 소식 뒤 하락 구간 · 끝 점 · 값 = 파랑
    return fig("소식보다 더 하락한 가격", inner, GAP_CAP)
