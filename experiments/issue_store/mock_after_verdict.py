"""목업 — 증시 전망 판정 뒤 기록 (개선 6-24, 비공개 기획/사이트-개선-방안.md).

판정이 난 실제 전망 페이지(발행본 그대로)에 `판정 뒤` 를 넣는 두 꼴:
  A안 = 타임라인 맨 위에 `판정 뒤 n거래일` 줄 (날마다 이어짐, 20거래일까지)
  B안 = 따로 된 카드 `판정 뒤엔 어떻게 됐나?`
값 = 대상 지수 실제 일봉(yfinance), 비교 대상 = 같은 지수 1990년부터 전체 거래일의 같은 길이(n거래일) 움직임 가운데 절반.
→ output/mock_after_verdict.html. 읽기만 · AI 0.
    python experiments/issue_store/mock_after_verdict.py [--url 전망 페이지] [--sym ^GSPC] [--name "S&P 500"] [--day 2026-11-24]
"""
import argparse
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, os.path.join(EXP, "daily-report")]
import design_kit as dk  # noqa: E402


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
        return r.read().decode("utf-8")


def balanced(t, i, tag):
    d = 0
    for x in re.finditer(rf"<(/?){tag}\b[^>]*>", t[i:]):
        d += -1 if x.group(1) else 1
        if d == 0:
            return i, i + x.end()
    raise SystemExit("짝 없음")


def moves(sym, day):
    import yfinance as yf
    c = yf.download(sym, start="1990-01-01", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
    days = [str(d.date()) for d in c.index]
    if day not in days:
        raise SystemExit(f"판정일 {day} 봉 없음")
    i0 = days.index(day)
    after = [(days[i], (c.iloc[i] / c.iloc[i0] - 1) * 100) for i in range(i0 + 1, len(c))][:20]
    n = len(after)
    ref = sorted(((c.iloc[i + n] / c.iloc[i] - 1) * 100) for i in range(len(c) - n)) if n else []
    q = lambda p: ref[int(p * (len(ref) - 1))]  # noqa: E731
    return {"after": after, "n": n, "lo": q(0.25), "hi": q(0.75), "since": days[0][:4], "count": len(ref), "close0": float(c.iloc[i0])}


def sgn(v, px=16, bold=True):
    """증감 = 삼각형(그 자리 글자의 80% · 위로 1 · 2 띄움, dk.tri_span) + 증감 색 + 굵게 (가이드라인 5절)."""
    if round(v, 1) == 0:
        return "0.0%"
    return f'<span style="color:{dk.UP if v > 0 else dk.DOWN};{"font-weight:700;" if bold else "font-weight:400;"}white-space:nowrap;">{dk.tri_span(v > 0, px)}{abs(v):.1f}%</span>'


def rng(lo, hi):
    """범위 = 칠하지 않고 부호만 (가이드라인 5절 `범위는 칠하지 않는다`)."""
    f = lambda v: ("+" if v > 0 else "\u2212" if v < 0 else "") + f"{abs(v):.1f}"  # noqa: E731
    return f'<span data-no-tri="1">{f(lo)} ~ {f(hi)}%</span>'


def md(d):
    return f"{int(d[5:7])}.{int(d[8:10])}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="https://www.newfact.app/p/forecast-2026-009.html")
    ap.add_argument("--sym", default="^GSPC")
    ap.add_argument("--name", default="S&P 500")
    ap.add_argument("--day", default="2026-11-24")
    a = ap.parse_args()
    html = get(a.url)
    i = html.find("class='post-body")
    pa, pb = balanced(html, html.rfind("<div", 0, i), "div")
    body = html[pa:pb]
    body = body[body.find(">") + 1:-len("</div>")]
    m = moves(a.sym, a.day)
    n, last_d, last_v = m["n"], m["after"][-1][0], m["after"][-1][1]
    say = (f"판정한 {md(a.day)} 뒤 {a.name}는 {n}거래일 동안 {sgn(last_v)} 움직였습니다. "
           f"{a.name} 전체 거래일({m['since']}년부터 {m['count']:,}번)의 {n}거래일 움직임 가운데 절반은 {rng(m['lo'], m['hi'])}였습니다.")
    # ---- A안: 타임라인 맨 위 줄 (같은 줄 꼴 — 왼쪽 점 · 오른쪽 굵은 머리 + 문장)
    row = ('<div style="display:flex;align-items:stretch;gap:8px;"><span aria-hidden="true" style="display:flex;flex-direction:column;align-items:center;flex:none;width:20px;">'
           '<span style="display:flex;align-items:center;justify-content:center;height:24px;flex:none;"><span style="display:block;width:8px;height:8px;border-radius:50%;background:#94A3B8;"></span></span>'
           '<span style="width:0;border-left:1px dashed #CBD5E1;flex:1;min-height:0;"></span></span>'
           f'<div style="flex:1;min-width:0;padding:0 0 14px;"><div style="font-size:16px;line-height:24px;font-weight:700;color:#111;">{md(last_d)} 판정 뒤 {n}거래일 {sgn(last_v, bold=False)}</div>'
           f'<div style="font-size:16px;line-height:26px;color:#333;margin-top:2px;word-break:keep-all;">{say}</div></div></div>')
    t0 = body.find("Timeline")
    first = body.find('<div style="display:flex;align-items:stretch;gap:8px;">', t0)
    tl_a = body[:first] + row + body[first:]
    # 타임라인 덩어리(스타일 포함)만 떼어 보여 준다
    k = tl_a.find("Timeline")
    stack = [mm.start() for mm in re.finditer(r"<div\b", tl_a[:k])]
    sect = None
    for st in reversed(stack):
        x, y = balanced(tl_a, st, "div")
        if len(re.sub(r"<[^>]+>", "", tl_a[x:y])) > 3000 and "fc-day" in tl_a[x:y]:
            sect = tl_a[x:y]
            break
    # ---- B안: 따로 된 카드
    import cards as C
    lines = [(say, "plain")] + [("row", f"{md(d)} ({j + 1}거래일)", sgn(v), "") for j, (d, v) in enumerate(m["after"])]
    lines.append((f"{a.name} 판정일 {md(a.day)} 종가 {m['close0']:,.2f} 기준 · 비교 = {m['since']}년부터 전체 거래일 {n}거래일 움직임", "note"))
    card_b = '<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">' + C.question_card("판정 뒤엔 어떻게 됐나?", f"{n}거래일 {'▲' if last_v > 0 else '▼'}{abs(last_v):.1f}%", "neutral", "#111", lines) + "</div>"
    lab = lambda nm, w: (f'<div style="margin:26px 0 8px;font-size:16px;line-height:24px;color:#111;"><b style="color:#7C3AED;">{nm}</b>'  # noqa: E731
                         f'<span style="color:#6B7280;"> — {w}</span></div>')
    page = (dk.muted(f"판정이 나면 전망 기록이 멈춥니다. 판정 뒤 20거래일까지 대상({a.name})이 어떻게 움직였는지를 같은 기준으로 이어 쌓는 안입니다. "
                     f"바탕 = 발행된 전망 페이지({a.url.rsplit('/', 1)[-1]}, {md(a.day)} 맞음) · 값은 실제 일봉, 지금 {n}거래일까지.")
            + lab("A안 (추천)", "타임라인 맨 위에 `판정 뒤 n거래일` 줄 — 날마다 이 줄이 바뀌고 20거래일에 멈춤. 머리 날짜도 함께 움직임") + (sect or "")
            + lab("B안", "따로 된 카드 — 날마다 줄이 하나씩 늘어남(20줄까지)") + card_b)
    out = os.path.join(HERE, "output", "mock_after_verdict.html")
    print(dk.write_mock(page, out, "증시 전망 판정 뒤 기록 시안"), f"· {n}거래일 {last_v:+.2f}% · 비교 {m['lo']:+.2f} ~ {m['hi']:+.2f}")


if __name__ == "__main__":
    main()
