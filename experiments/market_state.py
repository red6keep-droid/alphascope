"""시장 상태판 — `고점에서 얼마나 내려왔나?` 카드 한 장 (미국 · 한국 증시 리포트 오늘 탭 끝 `큰 흐름` 구획).

화면이 답하는 질문 하나 = 지금 이 하락은 흔한 일인가, 큰 일인가. 선별표(무엇을 싣고 무엇을 빼나) = 비공개 doc/기획/거시-흐름-지도.md 0-7.
  답(고점 대비 %) · 한 문단 · 2년 그래프 · 흔한 범위면 `큰 하락까지 남은 폭` · 큰 하락이면 `지난 큰 하락과 견준 깊이` · `지난 비슷한 하락의 회복`.
기준선 = 시장마다 `거래일 3일 중 2일이 그 안에 있는 선`(LINE) — S&P 500 고점 −10% · 코스피 −20%. 선을 3거래일 이어서 넘어야 범위를 바꾼다.

자료 = 야후 일봉 전체 기간(실행마다 다시 받음 — 다시 모을 수 있는 자료라 보관하지 않는다). 마지막 날은 리포트가 쓰는 그날 종가로 덮어쓴다.
AI 0 · Blogger 쓰기 0. 받지 못하면 카드만 빠진다(리포트는 그대로).

    import market_state as MS
    html = MS.section("us", close=7297.49, day="2026-11-27", tab="오늘")   # 실패하면 ""
    MS.record("us")   # 기록 한 줄(dict) — 같은 실행에서 section 을 부른 뒤
"""
import html as _h
import os
import re
import sys

import numpy as np
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import design_kit as dk  # noqa: E402
if "daily_cards" in sys.modules:   # 질문 카드 · 묶음 = 데일리 cards.py — 경로로 읽는다(daily-report 폴더를 sys.path 앞에 두면 한국 리포트의 같은 이름 모듈을 가린다)
    C = sys.modules["daily_cards"]
else:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("daily_cards", os.path.join(_HERE, "daily-report", "cards.py"))
    C = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(C)
    sys.modules["daily_cards"] = C

SYM = {"us": "^GSPC", "kr": "^KS11"}
NM = {"us": "S&P 500", "kr": "코스피"}
SINCE = {"us": "1990", "kr": "1997"}   # 비교 대상 = 이 해부터의 전체 거래일 (헌법 제1조 6항)
LINE = {"us": 0.10, "kr": 0.20}   # 큰 하락으로 보는 선 — 거래일 셋 중 둘이 그 안에 있는 선(S&P 500 10% 안 = 65% · 코스피 20% 안 = 63%)
CONFIRM = 3   # 선을 3거래일 이어서 넘어야 범위를 바꾼다
ASIA = {"^N225": "일본", "^HSI": "홍콩", "000001.SS": "중국", "^TWII": "대만"}   # 한국 문단 끝 한 문장 — 아시아가 같이 빠지나
SCROLL_PX = 720   # 2년 일별 그래프 그림 폭 — 폰에서 넘겨 보기
VAL_W = 84   # 근거 줄 값 칸 고정 폭
SECTION = "큰 흐름"
BR, NB0, NB1 = " ", "", ""   # 뜻 줄 줄바꿈 · 한 줄로 묶기 — 카드를 다 그린 뒤 HTML 로 바꾼다(esc 를 지나도 남는 글자)

_CACHE = {}


def esc(s):
    return _h.escape(str(s))


def md(d):
    return f"{d.month}월 {d.day}일"


def pct(v, d=1):
    return f"{v * 100:+.{d}f}%".replace("-", "−")


# ---------- 범위 판정 (검증 issue_store/cycle_position_check.py 도 이것을 쓴다) ----------
def positions(c, vix, confirm=1, line=0.10):
    """날마다 자리 — 상승(선 안) · 하락 · 안정 · 회복(선 아래 큰 하락 안의 단계).
    confirm = 선을 며칠 이어서 넘어야 자리를 바꾸나(들어갈 때 · 나올 때 같게). 1 = 검증 V8 그대로, 3 = 상태판.
    line = 고점에서 얼마나 아래를 선으로 보나(기본 0.10 = 검증 V8). 안정 = 최저 뒤 20거래일 넘게 새로 쓰지 않고 변동성 지수 25 아래 · 회복 = 최저보다 10% 넘게 위."""
    v = c.values
    vx = vix.reindex(c.index).ffill(limit=5).values
    out = np.empty(len(v), dtype=object)
    peak = v[0]
    below, cnt = False, 0
    low = low_i = None
    for i, x in enumerate(v):
        peak = max(peak, x)
        under = x < peak * (1 - line)
        if under != below:
            cnt += 1
            if cnt >= confirm:
                below, cnt = under, 0
                if below:   # 들어간 날까지 이어진 날들 중 최저가
                    j = i - confirm + 1
                    k = j + int(np.argmin(v[j:i + 1]))
                    low, low_i = v[k], k
                else:
                    low = low_i = None
        else:
            cnt = 0
        if not below:
            out[i] = "상승"
            continue
        if x < low:
            low, low_i = x, i
        if x > low * 1.10:
            out[i] = "회복"
        elif i - low_i > 20 and not np.isnan(vx[i]) and vx[i] < 25:
            out[i] = "안정"
        else:
            out[i] = "하락"
    return pd.Series(out, c.index)


# ---------- 계산 ----------
def compute(mk, c, vix, asia=None):
    """일봉(c) · 변동성 지수(vix) → 카드에 쓰는 값. asia = {이름: 일봉} (한국만)."""
    ln = LINE[mk]
    pos = positions(c, vix, CONFIRM, ln)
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
    since = dd[SINCE[mk]:]
    m = dict(mk=mk, c=c, cur=cur, big=big, line_pct=ln, depth=float(dd.iloc[-1]), peak_day=c.idxmax(), peak=float(c.max()),
             line=float(peak.iloc[-1] * (1 - ln)), recs=recs, since=c.index[0].year + (1 if c.index[0].month == 12 else 0),
             share=float((since > -ln).mean()), n_days=int(len(since)), asof=c.index[-1])
    if cur_run:
        low_day = dd[cur_run].idxmin()
        m.update(low_day=low_day, low=float(c[low_day]), mdd=float(dd[low_day]),
                 rank=1 + sum(d < float(dd[low_day]) for d, _, _ in recs), n_runs=len(recs) + 1)
    if asia:
        m["asia"] = {nm: float(f.iloc[-1] / f.iloc[-252:].max() - 1) for nm, f in asia.items() if f is not None and len(f) > 20}
    return m


def _clean(s):
    s = s[s > 0].dropna()
    s.index = pd.to_datetime(s.index).tz_localize(None).normalize() if getattr(s.index, "tz", None) else pd.to_datetime(s.index).normalize()
    return s[~s.index.duplicated(keep="last")].sort_index()


def fetch(sym, period="max"):
    import yfinance as yf
    df = yf.Ticker(sym).history(period=period, interval="1d", auto_adjust=False)
    return _clean(df["Close"]) if df is not None and len(df) else None


def live(mk, close=None, day=None):
    """정기 실행 — 야후 일봉 전체를 받아 계산(한 실행에 한 번, 캐시). close · day = 리포트가 쓰는 그날 종가로 마지막 날을 맞춘다.
    못 받거나 계산이 깨지면 None(카드만 빠짐)."""
    if mk in _CACHE:
        return _CACHE[mk]
    m = None
    try:
        c, vix = fetch(SYM[mk]), fetch("^VIX")
        if c is None or vix is None or len(c) < 2000:
            raise ValueError("일봉이 모자람")
        if close and day:
            d = pd.Timestamp(day)
            c = c[c.index <= d]
            c.loc[d] = float(close)
            c = c.sort_index()
        asia = None
        if mk == "kr":
            asia = {}
            for s, nm in ASIA.items():
                try:
                    f = fetch(s, "2y")
                    asia[nm] = f[f.index < c.index[-1]] if f is not None else None   # 한국 리포트 = 아시아는 전날 종가까지(같은 날 장이 안 끝난 곳이 있다)
                except Exception:  # noqa: BLE001
                    asia[nm] = None
        m = compute(mk, c, vix, asia)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::시장 상태판 {mk} 계산 실패 — 카드 없이 발행: {e!r}")
    _CACHE[mk] = m
    return m


# ---------- 카드 ----------
def _months(a, b):
    n = (b.year - a.year) * 12 + b.month - a.month - (1 if b.day < a.day else 0)
    y, mo = divmod(max(n, 1), 12)
    return ((f"{y}년 " if y else "") + (f"{mo}개월" if mo else "")).strip()


def _share_word(x):
    return "3일 중 2일" if 0.6 <= x < 0.72 else "4일 중 3일" if 0.72 <= x < 0.8 else "절반" if 0.45 <= x < 0.55 else f"{x * 100:.0f}%"


def sentences(m):
    mk, L = m["mk"], f"{m['line_pct'] * 100:.0f}%"
    s = f"{NM[mk]}{'은' if mk == 'us' else '는'} 가장 높았던 {md(m['peak_day'])}보다 {pct(m['depth'])}입니다. "
    s += f"{SINCE[mk]}년부터 거래일 {_share_word(m['share'])}은 고점에서 −{L} 안쪽에 있었"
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
    return dk.trend_card(f"최근 2년 {NM[mk]} · 고점 대비 −{L} 선", lab,
                         [(NM[mk], list(c.values), dk.CHART_MAIN, "solid"), (f"고점 대비 −{L} 선", list(line.values), dk.CHART_CMP, "guide")],
                         lambda v: f"{v:,.0f}", scroll_px=SCROLL_PX)


def rows(m):
    if not m["big"]:
        need = m["line"] / m["c"].iloc[-1] - 1
        return [("row", "큰 하락까지 남은 폭", pct(need), f"{m['line']:,.0f} 아래로 3거래일 마감하면 {NB0}큰 하락{NB1}")]
    out = []
    deeper = sorted({t.year for d, t, _ in m["recs"] if d < m["mdd"]})
    out.append(("row", "지난 큰 하락과 견준 깊이", "가장 깊음" if m["rank"] == 1 else f"{m['n_runs']}번 중{BR}{m['rank']}번째",
                f"{m['since']}년부터의 큰 하락" + (f"{BR}더 깊었던 때 " + " · ".join(str(y) for y in deeper) + "년" if deeper else "")))
    thr = int(m["mdd"] * 10) / 10   # −48.5% → −40% : 비슷하게 깊었던 지난 하락
    done = sorted((h - t, _months(t, h)) for d, t, h in m["recs"] if d <= thr and h is not None)
    if done and thr <= -0.2:
        val = done[0][1] if len(done) == 1 else f"{done[0][1]} ~{BR}{done[-1][1]}"
        out.append(("row", "지난 비슷한 하락의 회복", val, f"{abs(thr) * 100:.0f}% 넘게 빠진 지난 {len(done)}번{BR}바닥에서 고점 회복까지"))
    return out


def card(m):
    mk, L = m["mk"], f"{m['line_pct'] * 100:.0f}%"
    lines = [(sentences(m), "plain"), (chart(m), "html")] + rows(m)
    lines.append((f'<span style="display:block;font-size:13px;line-height:19px;color:{dk.NOTE};">비교 대상은 {SINCE[mk]}년부터의 전체 거래일({m["n_days"]:,}일)입니다.</span>', "html"))
    tip = ("지금 하락이 흔한 범위인지 큰 하락인지를, 고점에서 얼마나 내려왔는지로 봅니다\n"
           f"· 큰 하락 : 고점보다 {L} 넘게 아래로 3거래일 이어서 마감\n"
           "· 기간 : 몇 달에 걸친 큰 흐름이고, 하루 · 한 주 오르내림은 다루지 않습니다")
    col = dk.DOWN if m["big"] else "#111"
    ans = (f'<span style="display:inline-block;text-align:right;">'
           f'<span style="display:block;white-space:nowrap;color:{dk.DOWN if m["depth"] < 0 else col};">{esc(pct(m["depth"]))}</span>'
           f'<span style="display:block;white-space:nowrap;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{col};">{"큰 하락" if m["big"] else "흔한 범위"}</span></span>')
    html = C.question_card("고점에서 얼마나 내려왔나?", ans, "negative" if m["big"] else "neutral", col, lines, tip=tip, opened=True,
                           row_small=True, val_w=VAL_W, sent_bold=False)
    html = html.replace(BR, "<br>").replace(NB0, '<span style="white-space:nowrap;">').replace(NB1, "</span>")
    # 카드 숫자는 증감이 아니라 고점에서의 자리 — 리포트 마지막 손질(증감 숫자 → ▲ · ▼)을 건너뛴다(data-no-tri, 목업과 같은 −6.7%)
    return html.replace("<div ", '<div data-no-tri="1" ', 1)


def merged():
    """증시 리포트 새 꼴(분위기 카드 안 큰 흐름 · 차트 읽기 · 굵은 묶음 제목 · 작은 근거 줄 등)인가 — 기본 켬(확정). MS_MERGED=0 이면 옛 꼴."""
    return os.environ.get("MS_MERGED", "1") != "0"


def mood_sentence(m, above_ma):
    """`미국 · 한국 증시 분위기는?` 첫 문단 — 고점 거리 · 200일 평균 · 흔한 범위인지(카드 답 = 분위기 판정을 이 문단이 설명)."""
    s = sentences(m)
    head, _, rest = s.partition("입니다. ")
    s = f"{head}이고, 200일 평균 가격보다 {'위' if above_ma else '아래'}에 있습니다. {rest}"
    return f'<span data-no-tri="1">{dk.tint(esc(s))}</span>'   # 질문 카드 lines 의 "rich" — 고점에서의 자리 · 기준선이라 ▲ · ▼ 로 바꾸지 않는다


def mood_parts(m):
    """분위기 카드 안에 넣는 큰 흐름 조각 — 2년 그래프 · 근거 줄 · 비교 대상. 줄 안 표시(BR · NB)는 카드를 다 그린 뒤 marks() 로."""
    out = []
    for x in rows(m):   # 값 = 고점에서의 자리 → ▲ · ▼ 로 바꾸지 않는다(카드의 다른 증감 숫자는 그대로)
        v = x[2]
        out.append(x[:2] + (f'<span data-no-tri="1" style="color:{dk.DOWN if v.startswith("−") else "#111"};">{v.replace(BR, "<br>")}</span>' if v[:1] in "−+" else v,) + x[3:])
    return [(f'<span data-no-tri="1" style="display:block;">{chart(m)}</span>', "html")] + out + [(f'<span style="display:block;font-size:13px;line-height:19px;color:{dk.NOTE};">비교 대상은 {SINCE[m["mk"]]}년부터의 전체 거래일({m["n_days"]:,}일)입니다.</span>', "html")]


def mood_head(m):
    """분위기 카드 맨 위 짧은 문단 — 카드 답(상승 추세 · 단기 조정 · 조정장)의 바탕인 고점 거리 · 200일 평균만. 자세한 것은 아래 묶음(오늘 → 최근 → 큰 흐름)."""
    return m["depth"]


def mood_big_sentence(m):
    """분위기 카드 `큰 흐름` 묶음 문장 — 기준선의 이유 · 흔한 범위 / 큰 하락 · (큰 하락이면) 단계 · 아시아. 첫 문장(고점 거리)은 카드 맨 위에 있어 뺀다."""
    s = sentences(m).partition("입니다. ")[2]
    return f'<span data-no-tri="1">{dk.tint(esc(s))}</span>'


def mood_group(m):
    """분위기 카드 `큰 흐름` 묶음 — 2년 그래프 · 머리 줄(흔한 범위 / 큰 하락) · 근거 줄. 비교 대상은 마지막 근거 줄 뜻 끝에 붙인다(따로 떨어진 줄 없이)."""
    L = f"{m['line_pct'] * 100:.0f}%"
    col = dk.DOWN if m["big"] else "#111"
    head = ("row", "큰 흐름", f'<span style="color:{col};">{"큰 하락" if m["big"] else "흔한 범위"}</span>',
            f"{NM[m['mk']]} · 가장 높았던 날 대비", "noline")
    out = []
    for x in rows(m):
        v = x[2]
        out.append(x[:2] + (f'<span data-no-tri="1" style="color:{dk.DOWN if v.startswith("−") else "#111"};">{v.replace(BR, "<br>")}</span>' if v[:1] in "−+" else v,) + x[3:])
    if out:
        last = out[-1]
        out[-1] = last[:3] + (f"{last[3]}{BR}비교 대상 : {SINCE[m['mk']]}년부터 전체 거래일({m['n_days']:,}일)",) + last[4:]
    return [(f'<span data-no-tri="1" style="display:block;">{chart(m)}</span>', "html"), head] + out


def marks(html):
    """줄 안 표시를 HTML 로 · 첫 문단(분위기 카드에 합친 문장) 증감 숫자 굵게 뺌(색만, 시장 상태판 규칙)."""
    html = html.replace(BR, "<br>").replace(NB0, '<span style="white-space:nowrap;">').replace(NB1, "</span>")
    i = html.find(dk.SENT_ATTR)
    if i >= 0 and 'data-no-tri="1"' in html[i:i + 400]:
        j = html.find("</li>", i)
        html = html[:i] + html[i:j].replace("font-weight:700;", "") + html[j:]
    return html


def section(mk, close=None, day=None, tab=None):
    """리포트 `큰 흐름` 구획 — 계산이 안 되면 "". 분위기 카드에 합친 꼴(merged)이면 구획을 따로 두지 않는다."""
    if merged():
        live(mk, close, day)   # 기록(record)용 계산만
        return ""
    m = live(mk, close, day)
    if not m:
        return ""
    try:
        return dk.section(SECTION, C.cards_grid(card(m)), tab=tab)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::시장 상태판 {mk} 카드 실패 — 카드 없이 발행: {e!r}")
        return ""


def record(mk):
    """기록 한 줄 — 그날 알 수 있었던 것만. 범위가 바뀐 날(홈 `오늘 달라진 것`)을 찾는 데 쓴다."""
    m = _CACHE.get(mk)
    if not m:
        return None
    r = {"market": mk, "as_of": m["asof"].strftime("%Y-%m-%d"), "range": "큰 하락" if m["big"] else "흔한 범위",
         "phase": {"상승": None, "하락": "빠지는 중", "안정": "멈춤", "회복": "되오르는 중"}[m["cur"]],
         "from_peak": round(m["depth"] * 100, 2), "peak": round(m["peak"], 2), "peak_day": m["peak_day"].strftime("%Y-%m-%d"),
         "line_pct": m["line_pct"], "line": round(m["line"], 2), "close": round(float(m["c"].iloc[-1]), 2)}
    if m["big"]:
        r.update(mdd=round(m["mdd"] * 100, 2), low_day=m["low_day"].strftime("%Y-%m-%d"), rank=m["rank"], n_runs=m["n_runs"])
    return r
