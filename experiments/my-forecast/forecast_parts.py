"""가상 투자자 전망 글의 조각 — AI 가 쓴 문장을 묶음(호재 소식 · 악재 소식 · 시장 상황)으로 나누고, 수치는 그래프로 그린다 (기획 4-1a절 `글 묶음`).

    plain(items, way, got)   AI 답 → 서버에 올리는 글(문단만, 제목 · 그래프 없음) — 목록의 세 줄 미리 보기 · 검사가 읽는다
    build(f, got)            전망 줄 + AI 답 → 화면 조각 [{k: p 문단 · h 묶음 제목 · g 그래프(html)}] — 근거 파일(e/번호.json)의 parts
    html(parts)              조각 → 본문 HTML(목업 · 서버 없이 볼 때). 실제 화면은 forecast_page.js 가 같은 꼴로 그린다

AI 답(got) = {open 여는 문단, good [{n 재료 번호, t 문장}] 전망과 같은 쪽, view 판단 · 전망 문장, other [{n, t}] 반대쪽, weigh 반대쪽을 알고도 그 방향인 이유}.
묶음 = 재료 줄의 층과 쪽으로 코드가 나눈다: 대상 자신의 상승 쪽 = 호재 소식 · 대상 자신의 하락 쪽 = 악재 소식 · 업종 · 시장 층 = 시장 상황.
그래프(가이드라인 9절 — 기준이 다른 값 비교라 세로 막대, 강좌 `[그래프]` 와 같은 틀): 조건의 그날 값에 가격이 있으면 종가와 나란히 · 재료 줄이 `앞 값 → 바뀐 값` 이면 앞뒤 막대(같은 이름의 줄은 한 그래프).
"""
import html as _html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "daily-report")]
import design_kit as dk  # noqa: E402

SIDE = {"상승": "up", "하락": "down"}
HEAD = {"up": ("trend", "호재 소식"), "down": ("trend_down", "악재 소식"), "mkt": ("pulse", "시장 상황")}
HEAD_TONE = {"up": {"bg": "#FDE8E8", "ink": "#B91C1C"}, "down": {"bg": "#DCE9FC", "ink": "#1D4ED8"}, "mkt": {}}      # 상승 · 하락 생각 버튼의 아이콘 색과 같게
NUM = r"-?[\d,]+(?:\.\d+)?"
UNIT = r"조 원|억 원|만 원|원|억 달러|만 달러|달러|%포인트|%p|%|건|주|배|명"
MOVE = re.compile(rf"({NUM})\s?({UNIT})?\s*→\s*({NUM})\s?({UNIT})?")
LEVEL = re.compile(rf"^(.+?) ({NUM})(원|달러)보다 ")      # 조건의 그날 값 `200일 평균 1,441,214원보다 10.3% 위`


def _num(s):
    return float(s.replace(",", ""))


def _rows(items, picks):
    by = {g["n"]: g for g in items}
    return [(by[x["n"]], str(x.get("t") or "").strip()) for x in picks or [] if isinstance(x, dict) and x.get("n") in by and str(x.get("t") or "").strip()]


def split(items, way, got):
    """AI 답의 문장을 묶음으로 → [(묶음 up · down · mkt, [(재료 줄, 문장)], 끝에 붙는 문단)] — 전망과 같은 쪽 자기 일 → 반대쪽 자기 일 → 시장 상황 차례.
    판단 · 전망 문장(view)은 같은 쪽 문장이 끝나는 자리, 견줌(weigh)은 맨 마지막 묶음 끝."""
    side, opp = SIDE[way], SIDE["하락" if way == "상승" else "상승"]
    good, other = _rows(items, got.get("good")), _rows(items, got.get("other"))
    own = lambda rs: [r for r in rs if not r[0].get("layer")]  # noqa: E731
    far = lambda rs: [r for r in rs if r[0].get("layer")]  # noqa: E731
    view, weigh = str(got.get("view") or "").strip(), str(got.get("weigh") or "").strip()
    secs = [[side, own(good), []], [opp, own(other), []], ["mkt", far(good) + far(other), []]]
    secs[0 if secs[0][1] or not far(good) else 2][2].append(view)      # 같은 쪽 재료가 모두 시장 층이면 판단 문장도 시장 상황에
    secs = [s for s in secs if s[1] or s[2]]
    if weigh and other:
        secs[-1][2].append(weigh)
    return secs


def plain(items, way, got):      # 공용과 다른 일: 유명 인물 이름 풀기가 아니라 AI 답의 칸을 서버용 글(문단만)로 이음
    """서버에 올리는 글 — 문단만(빈 줄로 나눔). 묶음 제목 · 그래프는 조각에만 있다."""
    ps = [str(got.get("open") or "").strip()]
    for _, rows, tail in split(items, way, got):
        ps += [t for _, t in rows] + [t for t in tail if t]
    return "\n\n".join(p for p in ps if p)


def _fmt(vals):
    dec = 0 if all(float(v).is_integer() for v in vals) else 1 if all(round(v, 1) == v for v in vals) else 2
    return lambda v: f"{v:,.{dec}f}"


def chart(title, unit, names, groups):      # 공용과 다른 일: 강좌 것은 글 속 표 줄을 읽고, 이것은 값 목록을 받아 같은 공용 막대(cards.col_chart)를 그림
    """세로 막대 그래프 한 장 — 계열 하나 = 첫 막대(주인공)만 주황 · 나머지 비교 회색 / 계열 둘 = 앞(바뀌기 전) 회색 · 뒤 주황. 제목 ※ · 흰 카드 · 범례 위 오른쪽 · 단위(9절)."""
    import cards as C
    vals = [v for _, vs in groups for v in vs]
    if len(groups[0][1]) == 1:
        v0 = groups[0][1][0]
        body = C.col_chart(groups, [lambda v: C.amber(v) if v == v0 else C.gray(v)], [lambda v: "#111" if v == v0 else C.note_fg(v)], fmt=_fmt(vals))
        legend = C.legend_chips([(names[0], dk.CHART_MAIN), (names[1], dk.CHART_CMP)], keep=True)
    else:
        body = C.col_chart(groups, [C.gray, C.amber], [C.note_fg, lambda v: "#111"], fmt=_fmt(vals))
        legend = C.legend_chips([(names[0], dk.CHART_CMP), (names[1], dk.CHART_MAIN)], keep=True)
    inner = dk.legend_top(body, dk.legend_unit(legend, unit) if unit else legend)
    return (f'<div class="mf-part-g" data-course-chart="1">{dk.CHART_TITLE_M}{dk.paren(_html.escape(title))}</span>'
            f'<div style="{dk.MULTI}margin:0;"><div style="padding:{dk.CHART_CARD_PAD}px 12px 0;">{inner}</div></div></div>')


def level_chart(f):
    """조건의 그날 값에 가격이 있으면(평균 · 최고가 · 최저가) 종가와 나란히 세운 그래프 — 없으면 None. 큰 원 값은 만 원으로."""
    lv = [(m.group(1), _num(m.group(2)), m.group(3)) for m in (LEVEL.match(v) for v in f.get("now") or []) if m]
    close = f.get("close")
    if not lv or not close:
        return None
    unit, big = lv[0][2], lv[0][2] == "원" and close >= 100000
    val = lambda v: round(v / 10000, 1) if big else v  # noqa: E731
    kinds = " · ".join(dict.fromkeys(k for n, _, _ in lv for k in ("평균", "최고가", "최저가") if k in n)) or "기준 가격"
    title = f"{int(f['day'][5:7])}월 {int(f['day'][8:])}일 종가와 {kinds}" + (" 가격" if kinds == "평균" else "")
    return chart(title, "만 원" if big else unit, ["종가", f"비교 대상 : {kinds}"], [("종가", [val(close)])] + [(n, [val(v)]) for n, v, _ in lv])


def move_of(g):
    """재료 줄이 `앞 값 → 바뀐 값` 이면 (이름, 단위, 앞 값, 바뀐 값) — 아니면 None."""
    m = MOVE.search(g["text"])
    if not m:
        return None
    name = g["text"][:m.start()].split(":")[0].strip(" ,:")
    return (name or g["text"][:m.start()].strip(" ,:"), m.group(4) or m.group(2) or "", _num(m.group(1)), _num(m.group(3)))


def _flow(rows):
    """한 묶음의 (재료 줄, 문장)들 → 조각. 값이 바뀐 줄은 문장 뒤에 앞뒤 막대 — 같은 이름 · 단위의 줄이 이어지면 한 그래프에 날짜별로."""
    out, run = [], []

    def flush():
        if run:
            name, unit = run[0][1][0], run[0][1][1]
            names = ["정정 전", "정정 후"] if "정정" in name else ["바뀌기 전", "바뀐 뒤"]
            out.append({"k": "g", "h": chart(name, unit, names, [(f"{int(g['d1'][5:7])}.{g['d1'][8:]}", [mv[2], mv[3]]) for g, mv in sorted(run, key=lambda r: r[0]["d1"])])})      # 최신 = 오른쪽
            run.clear()

    for g, t in rows:
        mv = move_of(g)
        if run and (not mv or mv[:2] != run[0][1][:2]):
            flush()
        out.append({"k": "p", "t": t})
        if mv:
            run.append((g, mv))
    flush()
    return out


def build(f, got):
    """전망 줄(대상 · 그날 값 · 종가 · 재료) + AI 답 → 화면 조각."""
    parts = [{"k": "p", "t": str(got.get("open") or "").strip()}]
    g = level_chart(f)
    if g:
        parts.append({"k": "g", "h": g})
    for key, rows, tail in split(f["mats"]["items"], f["dir"], got):
        parts.append({"k": "h", "i": key, "t": HEAD[key][1]})
        parts += _flow(rows) + [{"k": "p", "t": t} for t in tail if t]
    out = []      # 이어진 문단은 한 조각으로(빈 줄로 나눔)
    for p in parts:
        if p["k"] == "p" and out and out[-1]["k"] == "p":
            out[-1]["t"] += "\n\n" + p["t"]
        elif p["k"] != "p" or p["t"]:
            out.append(p)
    return out


def head(key, text):
    """묶음 제목 — 칼럼 소제목과 같은 크기(기본형 아이콘 원 30 · 글자와 10, 글자 크기 · 여백은 .mf-part-h). 아이콘 색 = 호재 연빨강 · 악재 연파랑 · 시장 상황 회색."""
    return f'<span style="display:flex;align-items:center;gap:10px;">{dk.soft_icon(HEAD[key][0], 30, **HEAD_TONE[key])}<span>{_html.escape(text)}</span></span>'


def html(parts):
    return "".join(f'<div class="mf-why is-full">{_html.escape(p["t"])}</div>' if p["k"] == "p" else f'<div class="mf-part-h">{head(p["i"], p["t"])}</div>' if p["k"] == "h" else p["h"] for p in parts)
