"""투자법 글 속 예시 그래프 — 규칙을 그림으로 보이는 가상의 가격(실제 종목 · 실제 기록 아님, 제목 끝에 `예시`).

글(methods_sample/<id>.md)에 `[[그림:이름]]` 이라고 적으면 SCENES[이름] 이 들어간다. 그리는 틀 셋 = line(가격 선) · cols(세로 막대) · hbars(가로 막대).
색 = 가격 선 회색 · 매수 주황 · 이익 빨강 · 손실 파랑(사이트의 상승 · 하락 색). 치수는 정수 px, 가로 360 고정.
"""
import html
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import design_kit as dk  # noqa: E402

W = 360
INK, SUB, GRID, LINE = "#111", dk.SUB, dk.GRID_LINE, "#64748B"
BUY, WIN, LOSS = dk.CHART_MAIN, dk.UP, dk.DOWN
CSS = """.mc{margin:20px 0 28px;}
.mc-t{margin:0 0 8px;font-size:16px;line-height:24px;font-weight:700;color:#111;word-break:keep-all;}
.mc-t i{margin-left:6px;font-style:normal;font-weight:400;font-size:13px;color:#6B7280;}
.mc svg{display:block;width:360px;max-width:100%;height:auto;margin:0;}
.mc-c{margin:8px 0 0;font-size:15px;line-height:23px;color:#4B5563;word-break:keep-all;}
"""


def text(x, y, t, color=SUB, size=13, anchor="start", bold=False):
    """그림 속 글자 — 흰 테두리를 둘러 선과 겹쳐도 읽힌다."""
    return (f'<text x="{round(x)}" y="{round(y)}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{" font-weight=" + chr(34) + "700" + chr(34) if bold else ""} '
            f'stroke="#fff" stroke-width="4" paint-order="stroke" stroke-linejoin="round">{html.escape(t)}</text>')


def fig(title, svg, h, cap=""):
    return (f'<div class="mc"><div class="mc-t">{html.escape(title)}<i>예시</i></div><svg viewBox="0 0 {W} {h}" role="img" aria-label="{html.escape(title + ". " + cap)}">{svg}</svg>'
            + (f'<p class="mc-c">{html.escape(cap)}</p>' if cap else "") + "</div>")


def line(title, series, lo, hi, h=190, hl=(), band=None, dots=(), step=None, cap="", right=10):
    """가격 선. series = [(값 목록, 색, 끝 이름)] · hl = [(값, 글, 색, 글 자리 x, 글 위아래)] · band = (시작, 끝, 글) · dots = [(순번, 값, 글, 색, dx, dy, anchor)] · step = (값 목록, 글, 글 x, 글 y)."""
    n = max(len(s[0]) for s in series)
    X = lambda i: 8 + i * (W - 8 - right) / (n - 1)   # noqa: E731
    Y = lambda v: 22 + (hi - v) * (h - 34) / (hi - lo)   # noqa: E731
    o = []
    if band:
        a, b, t = band
        o.append(f'<rect x="{round(X(a))}" y="4" width="{round(X(b) - X(a))}" height="{h - 8}" rx="4" fill="#F1F5F9"/>' + text((X(a) + X(b)) / 2, h - 12, t, anchor="middle"))
    o.append(f'<line x1="0" y1="{h - 2}" x2="{W}" y2="{h - 2}" stroke="{GRID}" stroke-width="1"/>')
    for v, t, c, tx, dy in hl:
        o.append(f'<line x1="8" y1="{round(Y(v))}" x2="{W - right}" y2="{round(Y(v))}" stroke="{c}" stroke-width="1" stroke-dasharray="4 4"/>')
    if step:
        o.append('<polyline fill="none" stroke="#94A3B8" stroke-width="1" stroke-dasharray="4 4" points="' + " ".join(f"{X(i):.0f},{Y(v):.0f}" for i, v in enumerate(step[0]) if v is not None) + '"/>')
    for vals, c, name in series:
        o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="' + " ".join(f"{X(i):.0f},{Y(v):.0f}" for i, v in enumerate(vals)) + '"/>')
        if name:
            o.append(text(X(len(vals) - 1) + 8, Y(vals[-1]) + 5, name, INK, 13))
    for v, t, c, tx, dy in hl:
        o.append(text(tx, Y(v) + dy, t, c))
    if step:
        o.append(text(step[2], step[3], step[1]))
    for i, v, t, c, dx, dy, an in dots:
        o.append(f'<circle cx="{round(X(i))}" cy="{round(Y(v))}" r="6" fill="{c}" stroke="#fff" stroke-width="2"/>')
        if t:
            o.append(text(X(i) + dx, Y(v) + dy, t, INK, 14, an, True))
    return fig(title, "".join(o), h, cap)


def cols(title, vals, cap="", h=180):
    """0 기준 위아래 세로 막대 — 거래 한 번에 하나."""
    hi, lo = max(vals), min(vals)
    k = (h - 48) / (hi - lo)
    base = round(24 + hi * k)
    bw, gap = 24, (W - 8 - 24 * len(vals)) / len(vals)
    o = []
    for i, v in enumerate(vals):
        x, hh = round(4 + gap / 2 + i * (bw + gap)), round(abs(v) * k)
        o.append(f'<rect x="{x}" y="{base - hh if v > 0 else base}" width="{bw}" height="{hh}" rx="3" fill="{dk.CHART_UP if v > 0 else dk.CHART_DN}"/>')
        o.append(text(x + 12, base - hh - 7 if v > 0 else base + hh + 17, f"{'+' if v > 0 else '−'}{abs(v)}%", INK, 13, "middle"))
    o.append(f'<line x1="0" y1="{base}" x2="{W}" y2="{base}" stroke="#94A3B8" stroke-width="1"/>')
    return fig(title, "".join(o), h, cap)


def hbars(title, rows, cap=""):
    """가로 막대. rows = [(이름, 값, 값 글, 색)]."""
    top, o = max(r[1] for r in rows), []
    for i, (name, v, t, c) in enumerate(rows):
        y, w = i * 54, round(v / top * 270)
        o.append(text(0, y + 14, name, SUB, 14) + f'<rect x="0" y="{y + 22}" width="{w}" height="20" rx="4" fill="{c}"/>' + text(w + 8, y + 37, t, INK, 14, bold=True))
    return fig(title, "".join(o), len(rows) * 54 - 8, cap)


def _low(p, k):
    return [None if i < k else min(p[i - k:i]) for i in range(len(p))]


def _turtle_win():
    p = [10000, 10200, 10450, 10300, 10800, 11200, 11000, 11730, 12100, 11850, 12500, 13100, 12800, 13500, 14100, 13800, 14300, 13900, 13500, 13300, 13000, 12600]
    low = [None, None] + [min(p[max(0, i - 6):i]) for i in range(2, len(p))]
    out = next(i for i in range(8, len(p)) if p[i] < low[i])
    p, low = p[:out + 1], low[:out + 1]
    return line("맞았을 때 : 상승하는 동안 보유", [(p, LINE, "")], 9600, 14700, h=220, step=(low, "지난 20일 최저가", 196, 196),
                dots=[(1, p[1], "매수", BUY, 8, 20, "start"), (7, p[7], "절반 매도 +15%", WIN, -6, -14, "end"), (out, p[out], "나머지 매도", WIN, 4, 28, "end")],
                cap=f"15% 상승하면 절반을 매도해 이익을 챙깁니다. 나머지는 가격이 지난 20일 최저가 아래로 내려갈 때 매도합니다. 그림에서는 {round((p[out] / 10200 - 1) * 100)}% 상승한 가격입니다.")


def _breakouts():
    p = [9900, 10000, 9750, 9850, 9700, 9900, 10150, 9900, 9640, 9500, 9800, 10050, 10250, 10000, 9735, 9650, 9900, 10150, 10400, 10700, 10550, 11000, 11400, 11250, 11800, 12300, 12100, 12700, 13200]
    return line("큰 상승은 반드시 최고가를 넘습니다", [(p, LINE, "")], 9200, 13500, h=220,
                dots=[(6, 10150, "①", BUY, 0, -12, "middle"), (8, 9640, "손절", LOSS, 0, 24, "middle"), (12, 10250, "②", BUY, 0, -12, "middle"), (14, 9735, "손절", LOSS, 0, 24, "middle"), (18, 10400, "③", BUY, -6, -12, "middle"), (28, 13200, "크게 상승", WIN, -12, 0, "end")],
                cap="①과 ②는 최고가를 넘었다가 되돌아와 작게 잃었습니다. ③도 매수할 때는 앞의 둘과 똑같아 보입니다. 미리 가려낼 수 없어서 넘을 때마다 매수합니다.")


def _sideways():
    p = [10000, 9800, 9950, 9750, 10100, 9850, 9595, 9500, 9800, 10050, 10200, 9950, 9690, 9550, 9850, 10100, 10300, 10000, 9785, 9600, 9800, 9700]
    d = []
    for b, s in ((4, 6), (10, 12), (16, 18)):
        assert abs(p[s] / p[b] - 0.95) < 0.001
        d += [(b, p[b], "매수", BUY, 0, -12, "middle"), (s, p[s], "손절", LOSS, 0, 26, "middle")]
    return line("오르내리기만 할 때 : 손절이 되풀이", [(p, LINE, "")], 9200, 10600, h=190, dots=d,
                cap="세 번 매수해 세 번 모두 5%씩 잃었습니다. 손실을 메워 줄 큰 상승이 없습니다.")


SCENES = {
    "turtle_buy": lambda: line("매수 : 지난 20일 최고가를 넘어선 날", [([9500, 9620, 9550, 9700, 9820, 9730, 9900, 10000, 9860, 9700, 9780, 9620, 9550, 9680, 9600, 9750, 9870, 9800, 9900, 9850, 9940, 10200], LINE, "")],
                               9250, 10400, band=(0, 20, "지난 20거래일"), hl=[(10000, "20일 최고가 10,000원", SUB, 14, -8)],
                               dots=[(21, 10200, "매수 10,200원", BUY, -12, 0, "end")], right=16),
    "turtle_stop": lambda: line("틀렸을 때 : 5% 하락하면 모두 매도", [([10000, 10200, 10330, 10180, 10260, 10080, 9950, 10020, 9830, 9690], LINE, "")], 9450, 10550,
                                hl=[(10200, "", "#CBD5E1", 0, 0), (9690, "손절 가격 9,690원", LOSS, 14, 20)],
                                dots=[(1, 10200, "매수 10,200원", BUY, 6, 24, "start"), (9, 9690, "−5% 손절", LOSS, -14, 22, "end")], right=16,
                                cap="매수할 때 손절 가격을 함께 정합니다. 가격이 내려오면 이유를 따지지 않고 매도합니다."),
    "turtle_win": _turtle_win,
    "turtle_why": _breakouts,
    "turtle_ten": lambda: cols("열 번 매수했다면", [-5, -5, 20, -5, -5, -5, 20, -5, -5, 20], cap="일곱 번 잃은 것을 더하면 35%, 세 번 번 것을 더하면 60%입니다. 자주 틀리고도 25%가 남습니다."),
    "turtle_side": _sideways,
    "value_per": lambda: hbars("주가는 똑같이 10,000원", [("한 해 이익이 한 주에 2,000원인 회사", 5, "5배", BUY), ("한 해 이익이 한 주에 500원인 회사", 20, "20배", dk.CHART_CMP)],
                               cap="주가가 한 해 이익의 몇 배인지 잰 값이 주가수익비율(PER)입니다. 5배인 회사가 이익에 견줘 가격이 낮습니다."),
    "value_margin": lambda: hbars("값어치를 잘못 계산했더라도", [("계산한 값어치", 10000, "10,000원", dk.CHART_CMP), ("나중에 안 실제 값어치", 8000, "8,000원", dk.CHART_CMP), ("매수 가격", 6000, "6,000원", BUY)],
                                  cap="계산이 2,000원이나 틀렸는데도, 매수 가격은 실제 값어치보다 2,000원 낮습니다."),
    "value_flow": lambda: line("매수와 매도", [([9600, 9900, 9300, 8600, 8800, 7900, 7100, 6400, 6000, 6300, 5700, 5900, 6600, 6400, 7200, 7800, 7600, 8500, 9000, 9500], LINE, "")], 5000, 10900, h=210,
                               hl=[(10000, "회사의 값어치", SUB, 14, -8)],
                               dots=[(8, 6000, "낮은 가격에 매수", BUY, -8, 26, "middle"), (19, 9500, "매도", WIN, 0, 28, "middle")], right=16,
                               cap="여섯 달마다 다시 골라, 가격이 상승해 낮은 회사 목록에서 빠지면 매도합니다. 매수한 뒤 더 하락해도 손절하지 않습니다."),
    "value_gap": lambda: line("가격 차이가 더 벌어질 때", [([100, 106, 112, 110, 122, 131, 128, 145, 160, 172, 190], "#94A3B8", "성장주"), ([100, 103, 101, 105, 102, 104, 98, 103, 101, 104, 102], BUY, "가치주")], 85, 200, right=62,
                              cap="가치주가 크게 하락하지 않아도, 성장주가 훨씬 빨리 상승하면 차이는 벌어집니다."),
}
