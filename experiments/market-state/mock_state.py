"""시장 상태판 — 목업. 화면이 답하는 질문 하나 = `지금 이 하락은 흔한 일인가, 큰 일인가?`

    .venv/bin/python experiments/market-state/mock_state.py
→ output/mock_state_detail.html (증시 리포트 안 `큰 흐름` 자리 — 미국 · 한국)

화면에는 질문에 바로 답하는 것만 싣는다(선별표 = 비공개 doc/기획/거시-흐름-지도.md 0-7):
  답(고점 대비 %) · 한 문단 · 2년 그래프 · 흔한 범위면 `큰 하락까지 남은 폭` 한 줄 · 큰 하락이면 `깊이 순위` · `지난 비슷한 하락의 회복 기간` 두 줄.
  신용 · 업종 · 걱정 지수 · 돈의 흐름 · 거리 막대는 싣지 않는다(검증 재료 · 다른 카드와 겹침).
기준선 = 시장마다 `거래일 셋 중 둘이 그 안에 있는 선`(LINE) — S&P 500 고점 −10% · 코스피 −20%.
숫자는 검증 저장소(data/store)에서 바로 계산 — 새 수집 · AI 0.
"""
import html as _h
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "output")
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "issue_store"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "kr-market-report"))
import design_kit as dk  # noqa: E402
from normal_range import load_close  # noqa: E402
from cycle_position_check import positions  # noqa: E402
import main as M  # noqa: E402 — 질문 카드(M.C.question_card) · 묶음(M.C.cards_grid)

SYM = {"us": "^GSPC", "kr": "^KS11"}
NM = {"us": "S&P 500", "kr": "코스피"}
SINCE = {"us": "1990", "kr": "1997"}   # 비교 대상 = 이 해부터의 전체 거래일
LINE = {"us": 0.10, "kr": 0.20}   # 큰 하락으로 보는 선 — 거래일 셋 중 둘이 그 안에 있는 선(S&P 500 10% 안 = 65% · 코스피 20% 안 = 63%)
CONFIRM = 3   # 선을 사흘 이어서 넘어야 범위를 바꾼다
ASIA = {"^N225": "일본", "^HSI": "홍콩", "000001.SS": "중국", "^TWII": "대만"}
SCROLL_PX = 720   # 2년 일별 그래프 그림 폭 — 폰에서 넘겨 보기
VAL_W = 84   # 근거 줄 오른쪽 값 칸 폭 — 왼쪽 글이 값 칸으로 들어오지 않게
BR, NB0, NB1 = " ", "", ""   # 줄바꿈 · 한 줄로 묶기 표시 — 카드를 다 그린 뒤 HTML 로 바꾼다(esc 를 지나도 남는 글자)


def esc(s):
    return _h.escape(str(s))


def md(d):
    return f"{d.month}월 {d.day}일"


def pct(v, d=1):
    return f"{v * 100:+.{d}f}%".replace("-", "−")


def finish(html):
    html = html.replace(BR, "<br>").replace(NB0, '<span style="white-space:nowrap;">').replace(NB1, "</span>")
    i = html.find(dk.SENT_ATTR)   # 첫 문단의 증감 숫자는 굵게 하지 않는다(색만)
    if i >= 0:
        j = html.find("</ul>", i)
        html = html[:i] + html[i:j].replace("font-weight:700;", "") + html[j:]
    # 근거 줄 = 업계상황 탭 글자(가이드라인 7-1): 이름 · 값 18/30 → 15/23 · 뜻 14/20 → 13/19
    html = re.sub(r'(<li style="list-style:none;margin:[^"]*?border-top:[^"]*?)font-size:' + re.escape(dk.EMPH_Q) + ';line-height:' + re.escape(dk.LH_EMPH_Q) + ';',
                  r'\1font-size:15px;line-height:23px;', html)
    html = html.replace(f'<span style="display:block;margin-top:2px;font-size:{dk.TINY};line-height:20px;', '<span style="display:block;margin-top:2px;font-size:13px;line-height:19px;')
    return html.replace('<span style="flex:none;text-align:right;font-weight:', f'<span style="flex:0 0 {VAL_W}px;text-align:right;font-weight:')


def months_between(a, b):
    n = (b.year - a.year) * 12 + b.month - a.month - (1 if b.day < a.day else 0)
    y, mo = divmod(max(n, 1), 12)
    return ((f"{y}년 " if y else "") + (f"{mo}개월" if mo else "")).strip()


# ---------- 계산 ----------
def market(mk):
    c = load_close(SYM[mk])
    ln = LINE[mk]
    pos = positions(c, load_close("^VIX"), CONFIRM, ln)
    peak = c.cummax()
    dd = c / peak - 1
    cur = pos.iloc[-1]
    big = cur != "상승"
    runs, run = [], []   # 지난 큰 하락 = 선 아래 자리가 이어진 한 덩어리
    for d_, p_ in pos.items():
        if p_ != "상승":
            run.append(d_)
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    cur_run = runs[-1] if (big and runs and runs[-1][-1] == c.index[-1]) else None
    recs = []   # (최대 낙폭, 바닥, 앞 고점을 다시 넘은 날)
    for r in runs:
        if r is cur_run:
            continue
        t = dd[r].idxmin()
        hit = c[t:][c[t:] >= c[:t].max()]
        recs.append((float(dd[t]), t, hit.index[0] if len(hit) else None))
    out = dict(mk=mk, c=c, cur=cur, big=big, line_pct=ln, depth=float(dd.iloc[-1]), peak_day=c.idxmax() if dd.iloc[-1] > -1 else None,
               line=float(peak.iloc[-1] * (1 - ln)), recs=recs, since=c.index[0].year + (1 if c.index[0].month == 12 else 0),
               share=float((dd[SINCE[mk]:] > -ln).mean()), n_days=int(len(dd[SINCE[mk]:])))
    out["peak_day"] = c[:c.index[-1]].idxmax()
    if cur_run:
        low_day = dd[cur_run].idxmin()
        out.update(low_day=low_day, low=float(c[low_day]), mdd=float(dd[low_day]),
                   rank=1 + sum(d < float(dd[low_day]) for d, _, _ in recs), n_runs=len(recs) + 1)
    if mk == "kr":   # 아시아 증시가 같이 빠지나 — 한국만 한 문장(해외가 먼저 꺾인 때 한국은 기록상 나빴다, 단서)
        asia = {}
        for s, nm in ASIA.items():
            f = load_close(s)
            f = f[f.index < c.index[-1]]
            asia[nm] = float(f.iloc[-1] / f.iloc[-252:].max() - 1)
        out["asia"] = asia
    return out


# ---------- 카드 ----------
def share_word(x):
    return "셋 중 둘" if 0.6 <= x < 0.72 else "넷 중 셋" if 0.72 <= x < 0.8 else "절반" if 0.45 <= x < 0.55 else f"{x * 100:.0f}%"


def sentences(m):
    mk, L = m["mk"], f"{m['line_pct'] * 100:.0f}%"
    s = f"{NM[mk]}{'은' if mk == 'us' else '는'} 가장 높았던 {md(m['peak_day'])}보다 {pct(m['depth'])}입니다. "
    s += f"{SINCE[mk]}년부터 거래일 {share_word(m['share'])}은 고점에서 −{L} 안쪽에 있었"
    if not m["big"]:
        return s + "고, 지금도 그 흔한 범위입니다."
    s += "는데, 지금은 그 범위를 벗어난 큰 하락입니다."
    if m["cur"] == "하락":
        s += f" {md(m['low_day'])}에 최대 낙폭 {pct(m['mdd'])}를 새로 써, 아직 빠지는 중입니다."
    elif m["cur"] == "안정":
        s += f" {md(m['low_day'])} 최대 낙폭 {pct(m['mdd'])} 뒤 한 달 가까이 더 빠지지 않아, 멈춘 상태입니다."
    else:
        s += f" {md(m['low_day'])} 최대 낙폭 {pct(m['mdd'])}보다 10% 넘게 올라와, 되오르는 중입니다."
    down = [k for k, v in (m.get("asia") or {}).items() if v < -0.10]
    if len(down) >= 3:
        s += f" {' · '.join(down)} 증시도 고점보다 −{int(min(abs(m['asia'][k]) for k in down) * 100 // 5 * 5)}% 넘게 내려와 있습니다."
    return s


def chart(m):
    mk, L = m["mk"], f"{m['line_pct'] * 100:.0f}%"
    c = m["c"].iloc[-504:]
    line = (m["c"].cummax() * (1 - m["line_pct"])).reindex(c.index)
    lab = [f"{d.year % 100:02d}.{d.month:02d}" if (0.08 * len(c) < k < 0.92 * len(c) and d.month != c.index[k - 1].month and d.month % 2 == 1) else ""
           for k, d in enumerate(c.index)]   # 두 달마다 · 양 끝 8% 안 이름은 옆 이름과 겹쳐 뺌
    return dk.trend_card(f"최근 2년 {NM[mk]} · 고점보다 {L} 아래 선", lab,
                         [(NM[mk], list(c.values), dk.CHART_MAIN, "solid"), (f"고점보다 {L} 아래 선", list(line.values), dk.CHART_CMP, "guide")],
                         lambda v: f"{v:,.0f}", scroll_px=SCROLL_PX)


def rows(m):
    if not m["big"]:
        need = m["line"] / m["c"].iloc[-1] - 1
        return [("row", "큰 하락까지 남은 폭", pct(need), f"{m['line']:,.0f} 아래로 사흘 마감하면 {NB0}큰 하락{NB1}")]
    out = []
    deeper = sorted({t.year for d, t, _ in m["recs"] if d < m["mdd"]})
    out.append(("row", "지난 큰 하락과 견준 깊이", "가장 깊음" if m["rank"] == 1 else f"{m['n_runs']}번 중{BR}{m['rank']}번째",
                f"{m['since']}년부터의 큰 하락" + (f"{BR}더 깊었던 때 " + " · ".join(str(y) for y in deeper) + "년" if deeper else "")))
    thr = int(m["mdd"] * 10) / 10   # −48.5% → −40% : 비슷하게 깊었던 지난 하락
    done = sorted((h - t, months_between(t, h)) for d, t, h in m["recs"] if d <= thr and h is not None)
    if done:
        val = done[0][1] if len(done) == 1 else f"{done[0][1]} ~{BR}{done[-1][1]}"
        out.append(("row", "지난 비슷한 하락의 회복", val, f"{abs(thr) * 100:.0f}% 넘게 빠진 지난 {len(done)}번{BR}바닥에서 고점 회복까지"))
    return out


def card(m):
    mk, L = m["mk"], f"{m['line_pct'] * 100:.0f}%"
    lines = [(sentences(m), "plain"), (chart(m), "html")] + rows(m)
    lines.append((f'<span style="display:block;font-size:13px;line-height:19px;color:{dk.NOTE};">비교 대상은 {SINCE[mk]}년부터의 전체 거래일({m["n_days"]:,}일)입니다.</span>', "html"))
    tip = ("지금 하락이 흔한 범위인지 큰 하락인지를, 고점에서 얼마나 내려왔는지로 봅니다\n"
           f"· 큰 하락 : 고점보다 {L} 넘게 아래로 사흘 이어서 마감\n"
           "· 기간 : 몇 달에 걸친 큰 흐름이고, 하루 · 한 주 오르내림은 다루지 않습니다")
    col = dk.DOWN if m["big"] else "#111"
    ans = (f'<span style="display:inline-block;text-align:right;">'
           f'<span style="display:block;white-space:nowrap;color:{dk.DOWN if m["depth"] < 0 else col};">{esc(pct(m["depth"]))}</span>'
           f'<span style="display:block;white-space:nowrap;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{col};">{"큰 하락" if m["big"] else "흔한 범위"}</span></span>')
    return finish(M.C.question_card("고점에서 얼마나 내려왔나?", ans, "negative" if m["big"] else "neutral", col, lines, tip=tip, opened=True))


def guide_box(title, html):
    return (f'<div style="margin:0 0 20px;padding:6px 14px 10px;border:1px dashed #94A3B8;border-radius:8px;background:#fff;">'
            f'<div style="padding:6px 0 8px;font-size:14px;line-height:20px;font-weight:700;color:#334155;">목업 안내 — {esc(title)}</div>'
            f'<div style="font-size:14px;line-height:20px;color:{dk.SUB};">{html}</div></div>')


def main():
    os.makedirs(OUT, exist_ok=True)
    us, kr = market("us"), market("kr")
    place = guide_box("놓일 자리", "미국 · 한국 증시 리포트에서 그날 움직임 구획들 <b>뒤</b>, `큰 흐름` 자리. 홈에는 범위가 바뀐 날에만 `오늘 달라진 것` 한 줄.")
    body = ('<div data-head-title="시장 상태판">'
            + dk.muted(f"숫자는 {md(us['c'].index[-1])} 종가로 계산했습니다. 점선 상자는 목업에서만 보입니다.")
            + '<a id="us"></a>' + dk.section("큰 흐름 — 미국 증시", M.C.cards_grid(card(us)), line=False)
            + '<a id="kr"></a>' + dk.section("큰 흐름 — 한국 증시", M.C.cards_grid(card(kr)), line=False)
            + place + '</div>')
    print(dk.write_mock(body, os.path.join(OUT, "mock_state_detail.html"), "시장 상태판 — 고점에서 얼마나 내려왔나?"))


if __name__ == "__main__":
    main()
