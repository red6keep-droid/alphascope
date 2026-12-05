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
PUBLISH = "--publish" in sys.argv   # 발행용 본문(블로그 HTML 보기에 붙여 넣기) — 그림 = img.newfact.app, 목업 껍데기 없음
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
                                      [((v["name"].replace("(", "\n(") if v["n"] == 7 else f'{v["name"]}\n{v["n"]}번'), [v["med_vs_spy"]]) for v in rows],
                                      [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.1f}".replace("-", "−"))
    # 한국 업종 — 코스피가 200일 평균선 아래였던 해, 산타 랠리 수익률 − KODEX 200(가운데 값, %p). 비교 대상 = 코스피 200 ETF(배당락 차이를 없애려고 지수 대신)
    kr = os.path.join(DOCS, "산타-랠리-2026-한국업종.json")
    if os.path.exists(kr):
        kb = json.load(open(kr, encoding="utf-8"))["kbelow_by_sector"]
        rows = sorted(((k, v) for k, v in kb.items() if v["n"]), key=lambda kv: kv[1]["med_rel"])
        out["kr_sectors"] = C.chart_card("코스피가 200일 평균선 아래였던 해, 업종별 산타 랠리 수익률 − 코스피 200 (가운데 값, %p)",
                                         [((k if v["n"] == 10 else f'{k}\n{v["n"]}번'), [v["med_rel"]]) for k, v in rows],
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
TITLE_ART = {}   # 제목 옆 캐릭터 없음 — 캐릭터는 결론 말풍선([대결])에만 (2026-12-05)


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
    if PUBLISH:
        RC.IMG_BASE = "https://img.newfact.app/study/"   # 그림 서버(Pages newfact-img, img_store.py 로 먼저 올림)
    files = sorted(glob.glob(os.path.join(DOCS, "*-초안.md")))
    if not files:
        sys.exit(f"초안이 없다: {DOCS} (alphascope-docs 를 pull 했는지)")
    for f in files:
        RC.CUR_FILE = os.path.basename(f)
        title, body = RC.render(open(f, encoding="utf-8").read(), {}, "#")
        # 칼럼은 소제목 앞 아이콘을 쓰지 않는다 — 렌더러가 아이콘 없는 소제목에 붙이는 기본 아이콘(📖)을 뺀다
        body = re.sub(r'<span aria-hidden="true"[^>]*>📖</span>', "", body)
        body = h2_icons(put_charts(body, os.path.basename(f)))
        # 결론 말풍선([대결]) 이름 앞 점 빼기 — 강좌에서는 아래 그래프 막대 색을 잇는 표시지만 칼럼 결론에는 이어지는 그래프가 없다 (2026-12-05)
        body = re.sub(r'<span style="flex:none;width:10px;height:10px;border-radius:5px;background:[^"]*;"></span>', "", body)
        body = re.sub(r'<div aria-hidden="true" style="grid-column:2;grid-row:1 / 5;[^"]*">VS</div>', "", body)   # 가운데 VS 빼기 (2026-12-05)   # 본문 채점 카드 없음 — 판정은 기록에만 (2026-12-05)
        body = ('<span data-head-label="칼럼" hidden></span>' + title_with_art(title, os.path.basename(f)) + body)
        if PUBLISH:
            assert "data:image" not in body, "목업 그림(data URI)이 남았다"
            out = os.path.join(OUT, "publish_" + os.path.splitext(os.path.basename(f))[0] + ".html")
            open(out, "w", encoding="utf-8").write(body)   # 공유 그림 = 본문 첫 그림(결론 말풍선 상승이) — 강좌 share_tag 는 주식 공부 배너라 쓰지 않음
            print(f"[칼럼 발행용] {title} → {out} ({len(body) // 1024}KB)")
            continue
        dst = NAMES.get(os.path.basename(f), "mock_future_" + os.path.splitext(os.path.basename(f))[0] + ".html")
        path = dk.write_mock(body, os.path.join(OUT, dst), title)
        if path:
            pg = open(path, encoding="utf-8").read().replace("</body>", RC.MOCK_HEAD_JS + "</body>", 1)
            open(path, "w", encoding="utf-8").write(pg)
        print(f"[칼럼] {title} → {path}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
