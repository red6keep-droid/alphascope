"""이어진 사실 목업 — 발행된 Newfact 기사 한 편에 Timeline(이어진 사실) · 같은 기간 주가 선 그래프를 끼워 본다.

화면이 답하는 질문 = "이 일은 어디서 시작해 지금 어디까지 왔고, 그 사이 주가는 어떻게 움직였나".
바탕 = 발행된 기사 본문 그대로(samples/thread_post_lges.html — 블로그 글의 본문 칸을 받아 둔 것, git 제외). 머리 줄 · 제목 · 사진 · 요약 · 본문 · 관련 정보 · 함께 보는 페이지는 손대지 않는다.
더한 것 = ① 맨 위 작은 줄에 재료 종류 라벨 ② 본문 아래 `Timeline`(증시 전망 타임라인과 같은 제목 · 레일 · 마디, 최근 날이 맨 위 — 접힌 채로는 최근 날 하나, 제목 줄 오른쪽 접기 버튼으로 전부)
  ③ 그 아래 선 그래프(dk.trend_card — 종목 · 같은 업종 종목 + 코스피 비교 대상).
값은 손으로 넣은 표본(THREAD) — 틀 확인용. AI 0 · 블로그 쓰기 0, 로컬 HTML 만.

    python experiments/news-posts/mock_news_thread.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "market-commentary"))
import design_kit as dk  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "issue_store"))
import hypo_pages as HP  # noqa: E402  Timeline 제목 · 레일 값 = 증시 전망 타임라인

OUT = os.path.join(HERE, "output")

THREAD = {
    "kind": "사고 · 해킹 · 생산 중단",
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
}

FACT = "color:#333;font-size:16px;line-height:26px;font-weight:400;word-break:normal;overflow-wrap:break-word;"


def tail(by):
    return f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(by)}</span>' if by else ""


def fact_row(text, by, d):
    label = (" " + dk.dir_box(d, dk.DIR_FACT)) if d else ""
    return f'<span style="display:block;{FACT}margin:0 0 4px;">{dk.esc(text)}{tail(by)}{label}</span>'


DOT = f'<span style="display:block;width:{HP.TL_DOT}px;height:{HP.TL_DOT}px;box-sizing:border-box;border:2px solid {HP.TL_LINE};border-radius:50%;background:#fff;"></span>'
LH = int(dk.LH_CARD.rstrip("px"))
TL_CSS = ('<style>.nf-tl>summary{list-style:none;cursor:pointer;display:block;}.nf-tl>summary::-webkit-details-marker{display:none;}'
          '.nf-tl:not([open]) .nf-tl-seg{border-left-color:transparent !important;}</style>')   # 접힌 채 = 최근 날 아래 점선 숨김


def day_block(day, facts, last):
    """타임라인 한 날 = 왼쪽 레일(마디 · 아래 점선) + 오른쪽 날짜 줄 · 사실 줄 — 증시 전망 타임라인(hypo_pages._tl_row)과 같은 레일 폭 · 점 · 점선."""
    rows = "".join(fact_row(*f) for f in facts)
    body = (f'<span style="display:block;font-size:{dk.NAME};line-height:{dk.LH_CARD};color:#111;font-weight:700;">{dk.esc(day)}</span>'
            f'<span style="display:block;padding:4px 0 {0 if last else HP.TL_DAY_GAP + 6}px;">{rows}</span>')
    seg = "width:0;" if last else f"width:0;border-left:1px dashed {HP.TL_LINE};"
    rail = (f'<span aria-hidden="true" style="display:flex;flex-direction:column;align-items:center;flex:none;width:{HP.TL_RAIL}px;">'
            f'<span style="display:flex;align-items:center;justify-content:center;height:{LH}px;flex:none;">{DOT}</span>'
            f'<span class="nf-tl-seg" style="{seg}flex:1;min-height:0;"></span></span>')
    return f'<div style="display:flex;align-items:stretch;gap:8px;">{rail}<div style="flex:1;min-width:0;">{body}</div></div>'


def timeline(t):
    """`Timeline` 제목(오른쪽 접기 버튼) + 최근 날 하나 = 늘 보임, 나머지 날 = 펼치면."""
    days = [(d, fs[::-1]) for d, fs in t["days"][::-1]]   # 최근 날이 맨 위 · 날 안에서도 최근 사실이 위
    title = HP.timeline_title().replace("</h2>", f'<span style="margin-left:auto;display:inline-flex;">{dk.fold_btn()}</span></h2>', 1)
    rows = [day_block(d, fs, i == len(days) - 1) for i, (d, fs) in enumerate(days)]
    return (TL_CSS + f'<details data-acc="1" class="nf-tl" style="margin:20px 0 24px;"><summary>{title}'
            f'<div style="padding:6px {dk.ALIGN_PX}px 0;">{rows[0]}</div></summary>'
            f'<div style="padding:0 {dk.ALIGN_PX}px;">{"".join(rows[1:])}</div></details>')


def pct(xs):
    return [round((x / xs[0] - 1) * 100, 2) for x in xs]


def price_chart(c):
    """같은 기간 선 그래프(dk.trend_card) — 종목 · 같은 업종 종목 = 색 선, 지수 = 비교 대상(회색). 주간 시황 누적 등락 그래프와 같은 꼴."""
    ss = [(n, pct(xs), dk.CHART_SERIES[i], "solid") for i, (n, xs) in enumerate(c["series"])]
    ss.append((c["base"][0], pct(c["base"][1]), dk.CHART_CMP, "dash"))
    return dk.trend_card(c["title"], c["labels"], ss, lambda v: f"{v:+.1f}%".replace("-", "−"), ends_only=True)


POST = os.path.join(HERE, "samples", "thread_post_lges.html")   # 발행된 기사 본문 칸(www.newfact.app/2026/12/lg-energy-solution-resumes-global-plants.html)


def build(t):
    post = open(POST, encoding="utf-8").read()
    mark = '<span style="display:block;font-size:26px;line-height:38px;">'   # 제목 바로 위에 재료 종류 라벨(맨 위 작은 줄은 테마가 머리 줄로 옮겨 가 자리가 없다)
    assert post.count(mark) == 1
    post = post.replace(mark, f'<span style="display:block;margin:0 0 8px;line-height:1;font-weight:400;">{dk.pill(t["kind"], bare=True)}</span>' + mark, 1)
    i = post.index("관련 정보</span>")
    i = post.rindex("<h2", 0, i)   # 본문 끝 ~ `관련 정보` 사이에 끼운다
    chart = f'<div style="margin:0 0 8px;">{price_chart(t["chart"])}</div>'
    return post[:i] + timeline(t) + chart + post[i:]


def main():
    import re
    svg = re.search(r"<svg class='logo-full'.*?</svg>", open(os.path.join(HERE, "..", "..", "index.html"), encoding="utf-8").read(), re.S)
    body = build(THREAD)
    if svg:   # 목업만: 머리 줄 로고가 없어 테마 JS 가 쓸 로고 원본(mock_news_post 와 같음)
        body = body.replace(dk.WRAP_OPEN, dk.WRAP_OPEN + f"<template data-nf-logo>{svg.group(0)}</template>", 1)
    out = os.path.join(OUT, "mock_news_thread.html")
    print(dk.write_mock(body, out, "Newfact 주요 기사 : LG에너지솔루션, 사이버 공격 87시간 만에 글로벌 공장 가동 재개"))


if __name__ == "__main__":
    main()
