"""이어진 사실 한 쪽 목업 — 한 종목에 며칠 이어진 일을 날짜순 사실 · 주가 비교로 보여 준다.

화면이 답하는 질문 = "이 일은 어디서 시작해 지금 어디까지 왔고, 그 사이 주가는 어떻게 움직였나".
모양 = Newfact 글(news_render.render)과 같은 머리(작은 날짜 줄 · 제목 26/38 · 보라 요약 상자) + 구획 둘.
  ① 타임라인 — 최근 날이 맨 위, 세로 점선 · 마디(증시 전망 타임라인 꼴) + 날짜 줄 · 사실 줄 16/26, 줄 끝 회색 낸 곳(공시 · 회사) · 방향 라벨은 값이 있는 줄만.
  ② 주가 — 같은 기간 종목 · 같은 업종 종목 선 + 코스피(비교 대상) 선 그래프(dk.trend_card).
값은 손으로 넣은 표본(THREAD) — 틀 확인용. AI 0 · 블로그 쓰기 0 · 받기 0, 로컬 HTML 만.

    python experiments/news-posts/mock_news_thread.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "market-commentary"))
import design_kit as dk  # noqa: E402
import story_render as SR  # noqa: E402  요약 상자 = Newfact 글과 같은 보라 테마

OUT = os.path.join(HERE, "output")

THREAD = {
    "title": "LG에너지솔루션 사이버 공격 생산 중단",
    "span": "12.06 ~ 12.09",
    "side": "종목 자신",
    "kind": "사고 · 해킹 · 생산 중단",
    "lead": "LG에너지솔루션은 12월 6일 새벽 외부 사이버 공격으로 전 세계 생산시설 15곳의 가동을 멈췄고, 87시간 만인 12월 9일 15곳 모두 다시 가동했습니다. "
            "피해 금액은 회사가 확인 중이며 경찰이 수사하고 있습니다.",
    "days": [   # (날짜, [(사실, 낸 곳, 방향)])
        ("12.06", [("새벽 외부 사이버 공격으로 전 세계 생산시설 15곳 가동 중단", "공시", "negative"),
                   ("LG CNS, 일부 계열사 클라우드 PC 침해 의심 접속 차단", "LG CNS", None)]),
        ("12.07", [("15곳 가운데 10곳 가동 재개", "LG에너지솔루션", None),
                   ("경찰 내사 착수", "", None),
                   ("과학기술정보통신부 현장 조사", "", None),
                   ("개인정보 유출 신고", "", None)]),
        ("12.08", [("49시간 만에 13곳 가동, 재개 대부분 완료", "정정 공시", None),
                   ("경찰 정식 수사 전환", "", None)]),
        ("12.09", [("87시간 만에 15곳 모두 정상 가동", "LG에너지솔루션", None)]),
    ],
    "chart": {   # 종가 — 첫 날 = 사건 앞 마지막 거래일(0 기준), 네이버 일봉
        "title": "12월 4일 종가 대비 등락 (12월 4일 종가 = 0)",
        "labels": ["4일", "7일", "8일", "9일", "10일", "11일"],
        "series": [("LG에너지솔루션", [313000, 304500, 324500, 331500, 338000, 335000]),
                   ("삼성SDI", [455000, 444000, 472500, 461000, 473000, 460000]),
                   ("포스코퓨처엠", [180400, 174500, 187500, 184400, 188500, 183900])],
        "base": ("코스피", [5241.55, 5223.94, 5328.41, 5260.88, 5351.09, 5064.32]),
    },
    "react": [("12.09", "S&P, 신용도 불확실성 경고", "S&P")],
}

FACT = "color:#333;font-size:16px;line-height:26px;font-weight:400;word-break:normal;overflow-wrap:break-word;"
DAY_W = 48   # 날짜 칸 폭


def tail(by):
    return f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(by)}</span>' if by else ""


def fact_row(text, by, d):
    label = (" " + dk.dir_box(d, dk.DIR_FACT)) if d else ""
    return f'<span style="display:block;{FACT}margin:0 0 4px;">{dk.esc(text)}{tail(by)}{label}</span>'


TL_LINE, TL_RAIL, TL_DOT = "#CBD5E1", 20, 8   # 세로 점선 · 레일 폭 · 지난 날 점 = 증시 전망 타임라인(hypo_pages._tl_row)과 같은 값
CLOCK = ('<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true" '
         'style="flex:none;color:#111;"><circle cx="8" cy="8" r="6.5"/><path d="M8 4.5V8l2.5 1.5"/></svg>')
DOT = f'<span style="display:block;width:{TL_DOT}px;height:{TL_DOT}px;box-sizing:border-box;border:2px solid {TL_LINE};border-radius:50%;background:#fff;"></span>'


def day_block(day, facts, first, last=False, rail=True):
    """타임라인 한 날 = 왼쪽 레일(위 점선 · 마디 · 아래 점선) + 오른쪽 날짜 줄 · 사실 줄. 맨 위(가장 최근 날) 마디 = 시계, 지난 날 = 점."""
    rows = "".join(fact_row(*f) for f in facts)
    body = (f'<span style="display:block;font-size:16px;line-height:26px;color:#111;font-weight:700;">{dk.esc(day)}</span>'
            f'<span style="display:block;padding:2px 0 {0 if last else 18}px;">{rows}</span>')
    if not rail:
        return f'<div style="padding:14px {dk.ALIGN_PX}px 0;">{body}</div>'
    seg = f"width:0;border-left:1px dashed {TL_LINE};"
    r = (f'<span aria-hidden="true" style="display:flex;flex-direction:column;align-items:center;flex:none;width:{TL_RAIL}px;">'
         f'<span style="display:flex;align-items:center;justify-content:center;height:26px;flex:none;">{CLOCK if first else DOT}</span>'
         f'<span style="{"width:0;" if last else seg}flex:1;min-height:0;"></span></span>')
    return f'<div style="display:flex;align-items:stretch;gap:8px;padding:0 {dk.ALIGN_PX}px;">{r}<div style="flex:1;min-width:0;">{body}</div></div>'


def pct(xs):
    return [round((x / xs[0] - 1) * 100, 2) for x in xs]


def price_chart(c):
    """같은 기간 선 그래프(dk.trend_card) — 종목 · 같은 업종 종목 = 색 선, 지수 = 비교 대상(회색). 주간 시황 누적 등락 그래프와 같은 꼴."""
    ss = [(n, pct(xs), dk.CHART_SERIES[i], "solid") for i, (n, xs) in enumerate(c["series"])]
    ss.append((c["base"][0], pct(c["base"][1]), dk.CHART_CMP, "dash"))
    return dk.trend_card(c["title"], c["labels"], ss, lambda v: f"{v:+.1f}%".replace("-", "−"), ends_only=True)


def build(t):
    th = SR.MOOD_THEME["flat"]
    head = (f'<style>body:has([data-headline]) .pr-sticky{{border-bottom:0;margin-bottom:0;}}</style>'
            f'<p style="margin:0 0 14px;font-size:13px;line-height:19px;color:{dk.SUB};">{dk.esc(t["span"])} '
            f'{dk.pill_row(dk.pill(t["side"], bare=True) + dk.pill(t["kind"], bare=True), outer=4)}</p>'
            f'<h2 data-headline="1" style="margin:0 0 18px;padding:25px 0 0 {dk.ALIGN_PX}px;font-size:26px;line-height:38px;font-weight:700;color:#111;word-break:keep-all;">'
            f'<span style="display:block;font-size:26px;line-height:38px;">{dk.esc(t["title"])}</span></h2>'
            f'<div style="background:{th["card"]};border-radius:10px;padding:{23 - dk.VP}px 19px;margin:0 0 26px;">'
            f'<p data-seo-lead="1" data-lead="1" style="margin:0;{SR.BODY_WRAP}font-weight:700;color:#111;">{dk.esc(t["lead"])}</p></div>')
    days = [(d, fs[::-1]) for d, fs in t["days"][::-1]]   # 최근 날이 맨 위 · 날 안에서도 최근 사실이 위
    flow = '<div style="margin:14px 0 8px;">' + "".join(day_block(d, fs, i == 0, i == len(days) - 1) for i, (d, fs) in enumerate(days)) + "</div>"
    moves = price_chart(t["chart"])
    react = "".join(day_block(d, [(x, by, None)], True, True, rail=False) for d, x, by in t["react"])
    body = (head + dk.section("지금 어디까지 왔나", flow, line=True)
            + dk.section("주가는 어떻게 움직였나", moves + react, line=False))
    return dk.WRAP_OPEN + body + dk.WRAP_CLOSE


def main():
    out = os.path.join(OUT, "mock_news_thread.html")
    print(dk.write_mock(build(THREAD), out, THREAD["title"]))


if __name__ == "__main__":
    main()
