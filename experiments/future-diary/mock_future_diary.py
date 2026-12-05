"""칼럼(가칭 미래 일기) — 글 목업. 비공개 문서 저장소의 초안(마크다운)을 강좌 글과 같은 렌더러로 그린다.

    python experiments/future-diary/mock_future_diary.py

- 원본 = ../alphascope-docs/doc/기획/미래-일기/*-초안.md (칼럼 글에 문장 강조 표시만: **굵게** · ==형광펜== · !!강조색!!(밑줄 X), 표 = 강좌 색 칸 표,
  끝에 `## 📌` 자료 및 한계. 캐릭터 줄 · 말풍선 · 대결 같은 강좌 구성은 칼럼에 쓰지 않는다).
- 그리기 = course/render_course.render 그대로(캐릭터 · 소품 아이콘 · 색을 강좌와 한 곳에서 관리). `### 발행 전 확인` 아래는 뺀다.
- 결과 = output/mock_future_*.html (커밋하지 않음 — 발행 전 글). AI 0.
"""
import glob
import re
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(BASE, "..", "..", "..", "alphascope-docs", "doc", "기획", "미래-일기"))
sys.argv = sys.argv[:1]   # render_course 가 첫 인자를 초안 폴더로 읽지 않게
sys.path.insert(0, os.path.join(BASE, ".."))
sys.path.insert(0, os.path.join(BASE, "..", "course"))
import design_kit as dk  # noqa: E402
import render_course as RC  # noqa: E402

OUT = os.path.join(BASE, "output")

# 표 = 강좌의 색 칸 표(첫 칸 흰색 · 나머지 칸 녹색 · 보라 · 주황 차례) — 입문 과정 표와 같은 꼴
_table = RC.table
RC.table = lambda lines, links, top=30, title="", intro=False: _table(lines, links, top, title, True)
NAMES = {"산타-랠리-2026-초안.md": "mock_future_santa.html"}


# 채점 기준 카드 — 칼럼 끝 `자료 및 한계` 바로 앞 구획(채점 기준)의 본문을 회색 면 카드 하나에 담는다.
# 면 = 사이트 카드 바탕 #F8FAFC · 외곽선 없음 · 모서리 10. 글자 = `자료 및 한계`(14 / 22)보다 1 큰 15 / 24, 본문 색 그대로.
CARD_BOX = "margin:36px 0 0;padding:25px 23px 17px;background:#F8FAFC;border:1px solid #ECEEEF;border-radius:10px;"   # 패딩 = 20 · 18 · 12 에 +5 · 외곽선 = 면 색보다 5% 진하게 (12-05)
CARD_CSS = ("<style>[data-col-card] h2,[data-col-card] p,[data-col-card] li,[data-col-card] ol,[data-col-card] span"
            "{font-size:15px!important;line-height:24px!important}"
            "[data-col-card] h2{margin:0 0 8px!important;padding:0!important;font-weight:700!important;color:#111!important;gap:6px!important}"
            "[data-col-card] p,[data-col-card] ol{margin:0 0 12px!important;padding-left:0!important}"
            "[data-col-card] li{padding-left:0!important}"
            # 번호 = 숫자 뒤 띄어쓰기 한 칸만, 줄바꿈된 글은 번호 오른쪽에 맞춤(번호를 침범하지 않음)
            "[data-col-card] li>span:first-child{width:auto!important;margin-right:5px}</style>")


def score_card(body):
    """`자료 및 한계` 바로 앞 구획(채점 기준) = 소제목까지 회색 면 카드 하나에.
    규칙: 회색 면 카드 바로 아래 `자료 및 한계` 는 점선 구분선을 뺀다(면이 이미 영역을 가른다, 12-05 사용자)."""
    dash = "border-top:1px dashed #CBD5E1;"
    pos = body.find(dash)
    if pos < 0:
        return body
    note = body.rfind("<", 0, pos)   # `## 📌 자료 및 한계` 소제목 태그의 시작
    head = body.rfind("<h2", 0, note)   # 그 앞 구획(채점 기준) 소제목
    if head < 0:
        return body
    after = body[note:].replace(dash, "", 1)
    # 카드 ↔ `자료 및 한계` = 20 (점선 자리 위 36 · 안쪽 16 을 뺌)
    after = re.sub(r"margin:36px 0 8px;padding:16px 0 0 ", "margin:20px 0 8px;padding:0 0 0 ", after, count=1)
    return body[:head] + f'<div data-col-card="1" style="{CARD_BOX}">{CARD_CSS}' + body[head:note] + "</div>" + after


# 소제목 앞 아이콘 = 기본형(회색 면 원 · 진회색 선 그림, dk.soft_icon — 가이드라인 8절). 모든 소제목에 하나씩.
# 본문 소제목(22) = 원 30, 카드 안 소제목(15) = 원 22(8절 기본 크기)
# 그림은 공용 자산 dk.ICON_GLYPHS 에서만 고른다(그림 자산 대장 `원형 아이콘`). 없는 그림만 design_kit 에 더한다.
H2_ICON = {
    "미국의 하락은 몇 종목에 몰려 있다": ("bars", 30),
    "산타 랠리는 반도체에 먼저 온다": ("t_chip", 30),
    "코스피는 추세가 꺾였다": ("trend_down", 30),
    "코스피에서도 반도체 · 헬스케어에는 온다": ("pie", 30),
    "기대는 높지 않다": ("scale", 30),
    "연말 거래 방향은 특별하지 않다": ("calendar", 30),
    "비슷한 해는 한쪽으로 갔다": ("clock", 30),
    "만약 결론이 다르다면": ("range", 30),
}


# 그래프 = 공용 함수만(가이드라인 9절): 시간 순서 선 = dk.trend_card, 세로 막대 = daily-report cards.chart_card.
# 초안의 `[차트:이름]` 한 줄을 그 그래프로 바꾼다. 값 = 비공개 `산타-랠리-2026-그래프.json`(재료-스크립트/charts.py).
sys.path.insert(0, os.path.join(BASE, "..", "daily-report"))
import cards as C  # noqa: E402

CHART_JSON = {"산타-랠리-2026-초안.md": "산타-랠리-2026-그래프.json"}
pct1 = lambda v: f"{v:+.1f}%".replace("-", "−")   # noqa: E731


def charts_for(fname):
    import json
    src = CHART_JSON.get(fname)
    if not src or not os.path.exists(os.path.join(DOCS, src)):
        return {}
    d = json.load(open(os.path.join(DOCS, src), encoding="utf-8"))
    us, ks = d["us_ytd"], d["kospi"]
    out = {
        # 비교 대상 = 같은 비중 지수(같은 500종목을 같은 무게로) — 지수 하락이 몇 종목 몫인지 가른다
        "us_ytd": dk.trend_card("연초 대비 수익률 (%)", dk.month_ticks(us["days"], every=3),
                                [("S&P 500", us["sp500"], dk.CHART_MAIN, "solid"),
                                 ("같은 비중 지수", us["rsp"], dk.CHART_SERIES[1], "solid")], pct1),
        # 비교 대상 = 200일 평균선(추세)
        "kospi": dk.trend_card("올해 코스피", dk.month_ticks(ks["days"], every=3),
                               [("코스피", ks["close"], dk.CHART_MAIN, "solid"),
                                ("200일 평균선", ks["ma200"], dk.CHART_CMP, "dash")], lambda v: f"{v:,.0f}"),
        "foreign": C.chart_card("올해 외국인 코스피 순매수 (조 원)",
                                [(("12월 4일까지" if x["month"].endswith("-12") else f'{int(x["month"][5:])}월'), [x["trn"]]) for x in d["foreign_kospi_m"]],
                                [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.1f}".replace("-", "−")),
        "past_sp500": C.chart_card("S&P 500이 200일 평균선 아래였던 해의 산타 랠리 수익률 (%)",
                                   [(str(x["year"]), [x["pct"]]) for x in d["past_sp500_below200"]],
                                   [C.sign_bg], [C.sign_fg], [], fmt=pct1),
        "past_kospi": C.chart_card("코스피가 고점 대비 20% 넘게 하락해 있던 해의 산타 랠리 수익률 (%)",
                                   [(str(x["year"]), [x["pct"]]) for x in d["past_kospi_off20"]],
                                   [C.sign_bg], [C.sign_fg], [], fmt=pct1),
    }
    # 업종별 — S&P 500이 200일 평균선 아래였던 해, 산타 랠리 수익률 − S&P 500 의 가운데 값(%p). 비교 대상 = S&P 500(0 기준선)
    sec = os.path.join(DOCS, "산타-랠리-2026-업종.json")
    if os.path.exists(sec):
        sm = json.load(open(sec, encoding="utf-8"))["summary"]
        rows = sorted((v for k, v in sm.items() if k != "SPY" and v["n"]), key=lambda v: v["med_vs_spy"])   # 작은 값 → 큰 값: 넘겨 보기 첫 화면(오른쪽)에 큰 값
        out["sectors"] = C.chart_card("S&P 500이 200일 평균선 아래였던 해, 업종별 산타 랠리 수익률 − S&P 500 (가운데 값, %p)",
                                      [((v["name"] if v["n"] == 7 else f'{v["name"]}({v["n"]}번)'), [v["med_vs_spy"]]) for v in rows],
                                      [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.1f}".replace("-", "−"))
    # 한국 업종 — 코스피가 200일 평균선 아래였던 해, 산타 랠리 수익률 − KODEX 200(가운데 값, %p). 비교 대상 = 코스피 200 ETF(배당락 차이를 없애려고 지수 대신)
    kr = os.path.join(DOCS, "산타-랠리-2026-한국업종.json")
    if os.path.exists(kr):
        kb = json.load(open(kr, encoding="utf-8"))["kbelow_by_sector"]
        rows = sorted(((k, v) for k, v in kb.items() if v["n"]), key=lambda kv: kv[1]["med_rel"])
        out["kr_sectors"] = C.chart_card("코스피가 200일 평균선 아래였던 해, 업종별 산타 랠리 수익률 − 코스피 200 (가운데 값, %p)",
                                         [((k if v["n"] == 10 else f'{k}({v["n"]}번)'), [v["med_rel"]]) for k, v in rows],
                                         [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.1f}".replace("-", "−"))
    return out


def put_charts(body, fname):
    cs = charts_for(fname)
    return re.sub(r"<p[^>]*>\s*\[차트:(\w+)\]\s*</p>",
                  lambda m: f'<div data-col-chart="{m.group(1)}" style="margin:24px 0;">{cs.get(m.group(1), "")}</div>', body)


def h2_icons(body):
    for text, (name, size) in H2_ICON.items():
        body = body.replace(f"<span>{text}</span></h2>", f"{dk.soft_icon(name, size)}<span>{text}</span></h2>", 1)
    return body


# 맨 위 제목 = 홈 카드 문장 그대로 + 오른쪽 캐릭터 스티커(크게). 제목이 길면 왼쪽 칸 안에서 줄바꿈
TITLE_ART = {"산타-랠리-2026-초안.md": "column_santa.webp"}


def title_with_art(title, fname):
    import html as _h
    series, _, ep = title.partition(" — ")
    art = TITLE_ART.get(fname)
    img = ""
    if art and os.path.exists(os.path.join(BASE, "..", "course", "chars", art)):
        import base64
        with open(os.path.join(BASE, "..", "course", "chars", art), "rb") as f:
            img = (f'<img alt="" src="data:image/webp;base64,{base64.b64encode(f.read()).decode()}" '
                   'style="flex:none;width:96px;height:96px;object-fit:contain;">')
    return (f'<div data-course-title="1" style="padding:24px {dk.ALIGN_PX}px 0;margin:0 0 20px;display:flex;align-items:center;gap:12px;">'
            '<div style="flex:1 1 auto;min-width:0;">'
            f'<div style="font-size:15px;line-height:22px;font-weight:700;color:#0F766E;margin:0 0 6px;">{_h.escape(series)}</div>'
            f'<h1 style="margin:0;font-size:26px;line-height:36px;font-weight:800;color:#111;word-break:keep-all;">{_h.escape(ep or title)}</h1></div>'
            f'{img}</div>')


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(DOCS, "*-초안.md")))
    if not files:
        sys.exit(f"초안이 없다: {DOCS} (alphascope-docs 를 pull 했는지)")
    for f in files:
        RC.CUR_FILE = os.path.basename(f)
        title, body = RC.render(open(f, encoding="utf-8").read(), {}, "#")
        # 칼럼은 소제목 앞 아이콘을 쓰지 않는다 — 렌더러가 아이콘 없는 소제목에 붙이는 기본 아이콘(📖)을 뺀다
        body = re.sub(r'<span aria-hidden="true"[^>]*>📖</span>', "", body)
        body = h2_icons(score_card(put_charts(body, os.path.basename(f))))
        body = ('<span data-head-label="칼럼" hidden></span>' + title_with_art(title, os.path.basename(f)) + body)
        dst = NAMES.get(os.path.basename(f), "mock_future_" + os.path.splitext(os.path.basename(f))[0] + ".html")
        path = dk.write_mock(body, os.path.join(OUT, dst), title)
        if path:
            pg = open(path, encoding="utf-8").read().replace("</body>", RC.MOCK_HEAD_JS + "</body>", 1)
            open(path, "w", encoding="utf-8").write(pg)
        print(f"[칼럼] {title} → {path}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
