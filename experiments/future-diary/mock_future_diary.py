"""칼럼(가칭 미래 일기) — 글 목업. 비공개 문서 저장소의 초안(마크다운)을 강좌 글과 같은 렌더러로 그린다.

    python experiments/future-diary/mock_future_diary.py

- 원본 = ../alphascope-docs/doc/기획/미래-일기/*-초안.md (칼럼 글에 문장 강조 표시만: **굵게** · ==형광펜== · !!강조색!!(밑줄 X), 표 = 강좌 색 칸 표,
  끝에 `## 📌` 자료 및 한계. 캐릭터 줄 · 말풍선 · 대결 같은 강좌 구성은 칼럼에 쓰지 않는다).
- 그리기 = course/render_course.render 그대로(캐릭터 · 소품 아이콘 · 색을 강좌와 한 곳에서 관리). `### 발행 전 확인` 아래는 뺀다.
- 결과 = output/mock_future_*.html (커밋하지 않음 — 발행 전 글). AI 0.
"""
import glob
import json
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
NAMES = {"산타-랠리-2026-초안.md": "mock_future_santa.html", "양자-컴퓨터-2026-초안.md": "mock_future_quantum.html",
         "테슬라-스페이스X-2026-초안.md": "mock_future_tesla_spacex.html",
         "테슬라-스페이스X-시장-2026-초안.md": "mock_future_tesla_spacex_market.html",
         "테슬라-스페이스X-무산-2026-초안.md": "mock_future_tesla_spacex_off.html",
         "증권사-리포트-시범-2026-초안.md": "mock_future_broker_pilot.html"}   # 증권사 리포트를 재료로 쓴 칼럼 시범(12-12 발행)
# 연재 잇기 — 초안 `## 다음 편` · `## 이전 편` 구획(편 제목 한 줄) → 강좌의 회색 다음 편 카드. 주소 = 목업은 그 편 목업, 발행용은 published.json 주소.
# 상대 편이 아직 발행 전이면 구획을 통째로 뺀다(준비 중 카드를 띄우지 않음)
SERIES = {"테슬라-스페이스X-2026-초안.md": {"다음 편": "테슬라-스페이스X-시장-2026-초안.md"},
          "테슬라-스페이스X-시장-2026-초안.md": {"이전 편": "테슬라-스페이스X-2026-초안.md", "다음 편": "테슬라-스페이스X-무산-2026-초안.md"},
          "테슬라-스페이스X-무산-2026-초안.md": {"이전 편": "테슬라-스페이스X-시장-2026-초안.md"}}


SERIES_ART = 56   # 카드 맨 앞 캐릭터 한 변(px) — 그 편의 홈 배너 그림(published.json img · 발행 전은 publish_column.CARD)


def series_links(name, md):
    """→ (md, next_href, prev_href, next_art, prev_art). 갈 곳이 없는 구획은 md 에서 뺀다."""
    pj = os.path.join(BASE, "published.json")
    done = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else {}
    sys.path.insert(0, BASE)
    import publish_column as PCOL
    href, art = {}, {}
    for label in ("다음 편", "이전 편"):
        to = SERIES.get(name, {}).get(label)
        h = (done.get(to, {}).get("url") if PUBLISH else NAMES.get(to)) if to else None
        if h:
            href[label] = h
            img = (done.get(to) or PCOL.CARD.get(to) or {}).get("img", {})
            img = img.get("kr") if isinstance(img, dict) else img
            if img:
                art[label] = (f'<img src="{RC.img_src(RC.CHAR_DIR, os.path.splitext(img)[0])}" alt="" width="{SERIES_ART}" height="{SERIES_ART}" '
                              f'style="flex:none;display:block;width:{SERIES_ART}px;height:{SERIES_ART}px;max-width:none;border-radius:0;">')
        else:
            md = re.sub(rf"^## {label}\n.*?(?=^## |\Z)", "", md, flags=re.S | re.M)
    return md, href.get("다음 편", "#"), href.get("이전 편", "#"), art.get("다음 편", ""), art.get("이전 편", "")


# 시안 이름표(목업에만) — 확정 전 글
VARIANT = {}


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
    # 2편 양자 컴퓨터
    "경고문이 겨눈 것은 미국 정부의 암호였다": ("news", 30),
    "비트코인은 그 전부터 하락하고 있었다": ("trend_down", 30),
    "급락 90일 뒤에는 6번 중 5번 더 높았다": ("clock", 30),
    "미국에서는 암호를 바꿔 주는 회사가 상승했다": ("building", 30),
    "한국에서는 미국 권고 뒤 작은 종목만 상승했다": ("bars", 30),
    "올해 2번의 급등은 60거래일 뒤 모두 더 낮았다": ("pulse", 30),
    "암호를 바꾸는 회사가 득을 보고 비트코인 회사가 잃는다": ("scale", 30),
    # 3편 테슬라 · 스페이스X 합병
    "웃돈을 받는 쪽은 테슬라 주주다": ("gift", 30),
    # 4편 테슬라 · 스페이스X 합병 — 시장
    "합치면 미국에서 3번째로 큰 회사가 된다": ("building", 30),
    "지수 펀드를 가진 사람은 스페이스X를 갖게 된다": ("pie", 30),
    "경쟁사 주가는 합병보다 자기 사정으로 움직였다": ("bars", 30),
    "한국에서는 스페이스X · 위성 관련 종목 6개 가운데 4개가 상승했다": ("trend", 30),
    "테슬라는 자동차로 벌고 이익은 줄었다": ("t_car", 30),
    "스페이스X는 스타링크로 벌어 AI에 쓴다": ("pie", 30),
    "합치면 스페이스X의 돈 걱정이 줄어든다": ("building", 30),
    "합의는 아직 없고 테슬라 주주의 표는 약해진다": ("news", 30),
    "2016년 솔라시티 합병은 5개월이 걸렸다": ("clock", 30),
    "위성 인터넷과 통신 경쟁사의 주가는 갈렸다": ("t_phone", 30),
    "전기차와 자율주행 경쟁사에는 달라지는 것이 적다": ("bars", 30),
    "한국에서는 스페이스X와 이어진 종목이 상승했다": ("trend", 30),
    "주식을 받는 쪽이 득을 보고 웃돈을 주는 쪽이 잃는다": ("scale", 30),
    "테슬라는 현금이 있고 스페이스X는 쓸 곳이 많다": ("pie", 30),
    "2016년 솔라시티 때는 조건이 깎였다": ("clock", 30),
    "경쟁사 주가는 합병보다 다른 이유로 움직였다": ("bars", 30),
    # 5편 테슬라 · 스페이스X 합병 무산
    "테슬라는 합병으로 상승한 만큼을 하루에 잃었다": ("trend_down", 30),
    "스페이스X 주주는 웃돈을 내지 않게 됐다": ("gift", 30),
    "스페이스X는 테슬라의 현금 없이 돈을 마련해야 한다": ("scale", 30),
    "2021년에도 웃돈을 주기로 했던 쪽이 상승했다": ("clock", 30),
    "테슬라를 많이 담은 펀드는 지수보다 더 하락했다": ("pie", 30),
    "한국 관련 종목은 무산 다음 날 6개 모두 상승했다": ("trend", 30),
    # 증권사 리포트 칼럼 시범
    "백화점 3곳은 지수보다 더 하락했다": ("trend_down", 30),
    "주식 거래는 6월의 절반 아래로 줄었다": ("bars", 30),
    "화장품과 라면은 해외에서 벌었다": ("trend", 30),
    "한국에 오는 외국인은 늘지만 호텔 · 카지노 주가는 하락했다": ("building", 30),
}
RC.CHARS.setdefault("상승이-양자", "column_quantum")
RC.CHARS.setdefault("하락이-양자", "column_quantum_no")
RC.CHARS.setdefault("하락이-합병", "column_merger_look")   # 4편
RC.CHARS.setdefault("상승이-무산", "column_merger_keep")   # 5편
RC.CHARS.setdefault("상승이-합병", "column_merger_gift")   # 3편   # 그림 자산 대장 `칼럼 홈 카드 컷`


# 그래프 = 공용 함수만(가이드라인 9절): 시간 순서 선 = dk.trend_card, 세로 막대 = daily-report cards.chart_card.
# 초안의 `[차트:이름]` 한 줄을 그 그래프로 바꾼다. 값 = 비공개 `산타-랠리-2026-그래프.json`(재료-스크립트/charts.py).
sys.path.insert(0, os.path.join(BASE, "..", "daily-report"))
import cards as C  # noqa: E402

CHART_JSON = {"산타-랠리-2026-초안.md": "산타-랠리-2026-그래프.json", "양자-컴퓨터-2026-초안.md": "양자-컴퓨터-2026-그래프.json",
              "테슬라-스페이스X-2026-초안.md": "테슬라-스페이스X-2026-그래프.json",
              "테슬라-스페이스X-시장-2026-초안.md": "테슬라-스페이스X-2026-그래프.json",
              "테슬라-스페이스X-무산-2026-초안.md": "테슬라-스페이스X-무산-2026-그래프.json",
              "증권사-리포트-시범-2026-초안.md": "증권사-리포트-시범-2026-그래프.json"}
pct1 = lambda v: f"{v:+.1f}%".replace("-", "−")   # noqa: E731


def charts_for(fname):
    import json
    src = CHART_JSON.get(fname)
    if not src or not os.path.exists(os.path.join(DOCS, src)):
        return {}
    d = json.load(open(os.path.join(DOCS, src), encoding="utf-8"))
    if fname.startswith("양자"):
        return quantum_charts(d)
    if fname.startswith("증권사"):
        return broker_pilot_charts(d)
    if "무산" in fname:
        return tesla_off_charts(d)
    if fname.startswith("테슬라"):
        return tesla_charts(d)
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


def quantum_charts(d):
    """2편 양자 컴퓨터 — 값 = 비공개 재료-스크립트/quantum_charts.py."""
    day = lambda x: f"{int(x[5:7])}.{int(x[8:10])}"   # noqa: E731
    days = lambda xs: [day(x) if (len(xs) - 1 - i) % 2 == 0 else "" for i, x in enumerate(xs)]   # noqa: E731 — 가로축 이름은 마지막 날부터 한 칸 건너(겹침 방지)
    b, us, kr = d["btc"], d["us"], d["kr"]
    ym = lambda x: f"{x[:4]}년 {int(x[5:7])}월"   # noqa: E731
    bar = lambda title, rows: C.chart_card(title, [(ym(x["day"]), [x["pct"]]) for x in rows],   # noqa: E731
                                           [C.sign_bg], [C.sign_fg], [], fmt=pct1)
    ul, kl = d["us_ytd"], d["kr_long"]
    return {
        # 하락한 쪽 · 상승한 쪽을 한 줄에. 비교 대상 = S&P 500(지수)
        "moves": C.chart_card("12월 2일 종가 이후 등락 (%)", [(n, [v]) for n, v in d["moves"] if n not in ("스트래티지", "코인베이스", "팰로앨토\n네트웍스")], [C.sign_bg], [C.sign_fg], [], fmt=pct1),
        # 비교 대상 = 200일 평균선(추세)
        "btc": dk.trend_card("올해 비트코인 (달러)", dk.month_ticks(b["days"], every=3),
                             [("비트코인", b["close"], dk.CHART_MAIN, "solid"),
                              ("200일 평균선", b["ma200"], dk.CHART_CMP, "dash")], lambda v: f"{v:,.0f}"),
        # 같은 약점이 알려진 다른 날과 견줌
        "known": C.chart_card("비트코인의 약점이 알려진 날의 하루 등락 (%)", [(n, [v]) for n, v in d["known"]], [C.sign_bg], [C.sign_fg], [], fmt=pct1),
        "btc_recover": C.chart_card("급락 전 값을 되찾기까지 걸린 날 수 (일)", [(ym(x["day"]), [x["days"]]) for x in d["btc_recover"]],
                                    [C.gray], [C.note_fg], [], fmt=lambda v: f"{v:.0f}").replace("text-align:right;font-size:10px;", "text-align:right;white-space:nowrap;font-size:10px;"),   # 세 자리 눈금(400)이 두 줄로 꺾이지 않게
        "btc_past": bar("비트코인이 3일 동안 20% 넘게 하락한 날부터 90일 뒤 등락 (%)", d["btc_past"]),
        # 비교 대상 = S&P 500(지수) · 같은 날 함께 상승했던 양자 컴퓨터 주식
        "us": dk.trend_card("11월 24일 종가 이후 등락 (%)", days(us["days"]),
                            [("보안 상장지수펀드", us["cibr"], dk.CHART_MAIN, "solid"),
                             ("아이온큐", us["ionq"], dk.CHART_SERIES[1], "solid"),
                             ("S&P 500", us["sp500"], dk.CHART_CMP, "dash")], pct1, ends_only=True),
        # 급등 전부터 상승하던 업종인지 — 비교 대상 = S&P 500
        "us_ytd": dk.trend_card("올해 연초 대비 등락 (%)", dk.month_ticks(ul["days"], every=3),
                                [("보안 상장지수펀드", ul["cibr"], dk.CHART_MAIN, "solid"),
                                 ("S&P 500", ul["sp500"], dk.CHART_CMP, "dash")], pct1),
        # 비교 대상 = 코스닥(지수) · 실적 있는 보안 6종목
        "kr": dk.trend_card("11월 24일 종가 이후 등락 (%)", days(kr["days"]),
                            [("양자 보안 10종목", kr["q10"], dk.CHART_MAIN, "solid"),
                             ("실적 있는 보안 6종목", kr["s6"], dk.CHART_SERIES[1], "solid"),
                             ("코스닥", kr["kosdaq"], dk.CHART_CMP, "dash")], pct1, ends_only=True),
        # 급등과 되돌림이 한눈에 — 비교 대상 = 코스닥
        "kr_long": dk.trend_card("양자 보안 10종목 묶음 (2024년 1월 첫 거래일 = 100)", dk.month_ticks(kl["days"], every=6),
                                 [("양자 보안 10종목", kl["q10"], dk.CHART_MAIN, "solid"),
                                  ("코스닥", kl["kosdaq"], dk.CHART_CMP, "dash")], lambda v: f"{v:,.0f}"),
        "kr_past": bar("양자 보안 10종목이 2거래일 동안 15% 넘게 상승한 날부터 60거래일 뒤 등락 (%)", d["kr_past"]),
    }


def tesla_charts(d):
    """3편 테슬라 · 스페이스X 합병 — 값 = 비공개 재료-스크립트/tsla_charts.py."""
    day = lambda x: f"{int(x[5:7])}.{int(x[8:10])}"   # noqa: E731
    days = lambda xs, k=5: [day(x) if (len(xs) - 1 - i) % k == 0 else "" for i, x in enumerate(xs)]   # noqa: E731
    m, so = d["moves"], d["solar"]
    num = lambda v: f"{v:,.1f}".replace("-", "−")   # noqa: E731
    S = dk.CHART_SERIES
    col = lambda c: (lambda v: c)   # noqa: E731
    grp = lambda title, rows, names: C.chart_card(title, [(q, vs) for q, vs in rows], [col(S[i]) for i in range(len(names))],   # noqa: E731
                                                  [C.note_fg] * len(names), [(n, S[i]) for i, n in enumerate(names)], fmt=num, keep_legend=True)
    out = {
        # 비교 대상 = S&P 500(지수)
        "moves": dk.trend_card("10월 20일 종가 이후 등락 (%)", days(m["days"]),
                               [("테슬라", m["tsla"], dk.CHART_MAIN, "solid"),
                                ("스페이스X", m["spcx"], S[1], "solid"),
                                ("S&P 500", m["sp500"], dk.CHART_CMP, "dash")], pct1, ends_only=True),
        "tsla_rev": grp("테슬라 분기 매출 (억 달러)", d["tsla_rev"], ["자동차", "에너지 저장", "서비스 · 기타"]),
        "tsla_margin": C.chart_card("테슬라 매출 대비 영업이익 (%)", [(q, [v]) for q, v in d["tsla_margin"]], [C.amber], [C.note_fg], [], fmt=lambda v: f"{v:.1f}%"),
        "spcx_rev": grp("스페이스X 분기 매출 (억 달러)", d["spcx_rev"], ["AI", "스타링크", "발사"]),
        "spcx_op": C.chart_card("스페이스X 분기 영업이익 (억 달러)", [(q, [v]) for q, v in d["spcx_op"]], [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.1f}".replace("-", "−")),
        "capex": grp("올해 분기 설비투자 (억 달러)", d["capex"], ["테슬라", "스페이스X"]),
        "mix": C.chart_card("테슬라와 스페이스X의 3분기 매출을 더했을 때 사업별 비중 (%)", [(n, [v]) for n, v in d["mix"]], [C.amber], [C.note_fg], [], fmt=lambda v: f"{v:.0f}%"),
        # 4편 — 합친 값의 미국 시가총액 순위 · 묶음 여섯(비교 대상 = S&P 500) · 한국 관련 종목(비교 대상 = 코스닥). 막대 6개까지 = 넘겨 보기 없이 한 화면
        "caps": C.chart_card("미국 시가총액 순위 (12월 4일 종가, 조 달러)", [(n.replace("마이크로소프트", "마이크로\n소프트"), [v]) for n, v in d.get("caps", []) if n not in ("테슬라", "스페이스X")],
                             [lambda v, _n=None: dk.CHART_MAIN], [C.note_fg], [], fmt=lambda v: f"{v:.2f}"),
        "kr": C.chart_card("10월 20일 종가 이후 등락 (%) · 비교 대상 : 코스닥",
                           [(n.replace("미래에셋벤처투자", "미래에셋\n벤처투자").replace("인텔리안테크", "인텔리안\n테크").replace("에이치브이엠", "에이치\n브이엠").replace("미래에셋증권", "미래에셋\n증권"), [d["kr"][n][0]])
                            for n in ("쎄트렉아이", "미래에셋벤처투자", "인텔리안테크", "스피어", "에이치브이엠", "코스닥")], [C.sign_bg], [C.sign_fg], [], fmt=pct1),
        "baskets": C.chart_card("10월 20일 종가 이후 등락 (%) · 비교 대상 : S&P 500 " + pct1(d["one"]["^GSPC"]), [(n, [v]) for n, v in d["peers"][3:]], [C.sign_bg], [C.sign_fg], [], fmt=pct1),
        # 비교 대상 = S&P 500
        "peers": C.chart_card("10월 20일 종가 이후 등락 (%)", [(n, [v]) for n, v in d["peers"]], [C.sign_bg], [C.sign_fg], [], fmt=pct1),
        # 비교 대상 = S&P 500
        "solar": dk.trend_card("솔라시티 인수 제안 뒤 12개월 (2016년 6월 21일 종가 이후 등락, %)", dk.month_ticks(so["days"], every=3),
                               [("테슬라", so["tsla"], dk.CHART_MAIN, "solid"),
                                ("S&P 500", so["sp500"], dk.CHART_CMP, "dash")], pct1),
    }
    out = {k: v.replace("text-align:right;font-size:10px;", "text-align:right;white-space:nowrap;font-size:10px;") for k, v in out.items()}   # 두 자리 눈금(60)이 두 줄로 꺾이지 않게
    return out


def tesla_off_charts(d):
    """5편 테슬라 · 스페이스X 합병 무산 — 값 = 비공개 재료-스크립트/tsla_after_charts.py."""
    day = lambda x: f"{int(x[5:7])}.{int(x[8:10])}"   # noqa: E731
    m = d["moves"]
    days = [day(x) if (len(m["days"]) - 1 - i) % 5 == 0 else "" for i, x in enumerate(m["days"])]
    end = f'{int(d["as_of"][5:7])}월 {int(d["as_of"][8:10])}일'
    wrap = lambda n: n.replace("미래에셋벤처투자", "미래에셋\n벤처투자").replace("인텔리안테크", "인텔리안\n테크").replace("에이치브이엠", "에이치\n브이엠").replace("미래에셋증권", "미래에셋\n증권")   # noqa: E731
    bars = lambda title, rows: C.chart_card(title, [(wrap(n), [v]) for n, v in rows], [C.sign_bg], [C.sign_fg], [], fmt=pct1)   # noqa: E731
    out = {
        # 비교 대상 = S&P 500(지수)
        "moves": dk.trend_card("10월 20일 종가 이후 등락 (%)", days,
                               [("테슬라", m["tsla"], dk.CHART_MAIN, "solid"),
                                ("스페이스X", m["spcx"], dk.CHART_SERIES[1], "solid"),
                                ("S&P 500", m["sp500"], dk.CHART_CMP, "dash")], pct1, ends_only=True),
        "since": bars(f"12월 4일 종가 이후 등락 ({end}까지, %) · 비교 대상 : S&P 500", d["since_pre"]),
        "etf": bars("12월 7일 하루 등락 (%) · 비교 대상 : VOO(S&P 500)", sorted(d["etf_day"], key=lambda r: r[1])),
        "kr": bars("12월 8일 하루 등락 (%) · 비교 대상 : 코스닥", [(r[0], r[1]) for r in sorted(d["kr_day"][:6], key=lambda r: -r[1])] + [(d["kr_day"][6][0], d["kr_day"][6][1])]),
    }
    return {k: v.replace("text-align:right;font-size:10px;", "text-align:right;white-space:nowrap;font-size:10px;") for k, v in out.items()}


def broker_pilot_charts(d):
    """증권사 리포트 칼럼 시범 2판 — 값 = 비공개 재료-스크립트/broker_pilot_charts.py."""
    p, dp, tv = d["periods"], d["dept"], d["turnover"]
    mon = lambda xs: [f"{int(x[5:7])}월" for x in xs]   # noqa: E731
    jo = lambda v: f"{v:,.0f}"   # noqa: E731
    pct0 = lambda v: f"{v:+.0f}%".replace("-", "−")   # noqa: E731 — 칼럼은 소수점 없이(칼럼-규칙 2절 11번)
    wrap = lambda n: n.replace("현대백화점", "현대\n백화점")   # noqa: E731
    S = dk.CHART_SERIES
    out = {
        # 비교 대상 = KOSPI
        "moves": C.chart_card("6월 22일 종가 이후 등락 (12월 11일까지, %) · 비교 대상 : KOSPI", [(wrap(n), [v]) for n, v in d["moves"]],
                              [C.sign_bg], [C.sign_fg], [], fmt=pct0),
        # 비교 대상 = KOSPI
        "periods": dk.trend_card("6월 22일 종가 이후 등락 (%)", dk.month_ticks(p["days"], every=1),
                                 [("화장품 ETF", p["화장품 ETF"], dk.CHART_MAIN, "solid"),
                                  ("삼양식품", p["삼양식품"], S[1], "solid"),
                                  ("신세계", p["신세계"], S[2], "solid"),
                                  ("KOSPI", p["KOSPI"], dk.CHART_CMP, "dash")], pct0),
        # 기준선 = 작년 같은 달과 같음(0)
        "dept": dk.trend_card("백화점 판매, 작년 같은 달 대비 (%)", mon(dp["months"]),
                              [("백화점 판매", dp["yoy"], dk.CHART_MAIN, "solid"),
                               ("작년과 같음", [0] * len(dp["months"]), dk.CHART_CMP, "guide")], pct0),
        # 비교 대상 = 작년 같은 달
        "turnover": dk.trend_card("KOSPI 하루 평균 거래대금 (조원)", mon(tv["months"]),
                                  [("올해", tv["y2026"], dk.CHART_MAIN, "solid"),
                                   ("작년 같은 달", tv["y2025"], dk.CHART_CMP, "dash")], jo),
    }
    return {k: v.replace("text-align:right;font-size:10px;", "text-align:right;white-space:nowrap;font-size:10px;") for k, v in out.items()}


def put_folds(body):
    """초안의 `[접기:라벨]` ~ `[/접기]` 사이를 펼침 버튼(dk.fold) 안으로 — 전문 재료는 빼지 않고 접는다 (2026-12-06)."""
    body = re.sub(r"<p[^>]*>\s*\[접기:([^\]]+)\]\s*</p>(.*?)<p[^>]*>\s*\[/접기\]\s*</p>",
                  lambda m: f'<div data-col-fold="1" style="margin:20px {dk.ALIGN_PX}px 28px;">{dk.fold(m.group(1).strip(), m.group(2))}</div>', body, flags=re.S)
    # 접기 버튼이 바로 이어지면 사이 = 20(28 에서 30% 줄임) — 위 여백을 −8 로 해 겹친 여백을 줄인다
    return re.sub(r'(</details></div>\s*<div data-col-fold="1" style="margin:)20px', r"\g<1>-8px", body)


LINK_W = "font-weight:500;"   # 칼럼 문장 속 종목 링크 굵기 — 이름이 여러 번 나와 굵은 글씨(700)가 넘치지 않게, 본문(400)보다 조금만 굵게


def soft_links(body):
    """문장 속 종목 링크의 굵기를 700 → 500. 굵게(**…**) · 형광펜 · 강조색 안의 링크는 둘레 글자 굵기를 물려받는다."""
    soft = dk.STOCK_LINK_STYLE.replace("font-weight:700;", LINK_W)
    keep = dk.STOCK_LINK_STYLE.replace("font-weight:700;", "font-weight:inherit;")
    body = body.replace(dk.STOCK_LINK_STYLE, soft)
    body = re.sub(r"<(b|strong)\b[^>]*>.*?</\1>", lambda m: m.group(0).replace(soft, keep), body, flags=re.S)
    return re.sub(r'<span style="color:#[0-9A-Fa-f]{6};font-weight:700;">.*?</span>', lambda m: m.group(0).replace(soft, keep), body, flags=re.S)   # 강조색 문장


def put_charts(body, fname):
    cs = charts_for(fname)
    return re.sub(r"<p[^>]*>\s*\[차트:(\w+)\]\s*</p>",
                  lambda m: f'<div data-col-chart="{m.group(1)}" style="margin:24px 0;">{cs.get(m.group(1), "")}</div>', body)


import re as _re0
_svg = _re0.search(r"<svg class='logo-full'.*?</svg>", open(os.path.join(BASE, "..", "..", "index.html"), encoding="utf-8").read(), _re0.S)
LOGO_TPL = f"<template data-nf-logo>{_svg.group(0)}</template>" if _svg else ""
# 목업 전용 — 테마의 data-head-logo 동작과 같은 것(목업에는 테마 스크립트가 없다): 머리 줄 = Newfact 로고 | 작은 글씨 `칼럼`
HEAD_LOGO_JS = ("<script>(function(){function go(){var b=document.querySelector('[data-head-logo]');if(!b)return;"
                "var l=document.querySelector('.post-title-label')||document.querySelector('.post-title');var tp=document.querySelector('template[data-nf-logo]');"
                "var logo=document.querySelector('svg.logo-full')||(tp&&tp.content.querySelector('svg'));if(!l||!logo||l.querySelector('.nf-title-logo'))return;"
                "var box=document.createElement('span');box.className='nf-title';var lg=logo.cloneNode(true);lg.setAttribute('class','nf-title-logo');box.appendChild(lg);"
                "var sub=document.createElement('span');sub.className='nf-title-sub';sub.textContent=b.getAttribute('data-head-logo');box.appendChild(sub);"
                "l.textContent='';l.appendChild(box);}go();window.addEventListener('load',function(){go();setTimeout(go,50);});})();</script>")
# 칼럼 화면 규칙 — ① 머리 줄(.pr-sticky) 아래 구분선은 맨 위에선 없고 스크롤하면 나온다
# ② 그래프 흰 카드는 본문 폭 안에(공용 CHART_CARD_X −5 내밈을 칼럼에서만 0 — 칼럼은 강조 카드 없이 글이 바로 이어져 카드가 글 밖으로 보인다)
COL_PAGE = ('<style>body:has([data-head-logo="칼럼"]) .pr-sticky{border-bottom-color:transparent !important;}'
            'body.col-scrolled:has([data-head-logo="칼럼"]) .pr-sticky{border-bottom-color:#E2E8F0 !important;}'
            '[data-col-chart] > span + span{margin-left:0 !important;margin-right:0 !important;}'
            '@media (max-width:680px){.post-body h2[data-h2-loose]{line-height:28px !important;}}</style>'
            "<script>(function(){function f(){document.body.classList.toggle('col-scrolled',(window.scrollY||document.documentElement.scrollTop||0)>0);}"
            "window.addEventListener('scroll',f,{passive:true});f();"
            # ③ 폰에서 두 줄 넘게 감기는 소제목 = 행간 26 → 28(한 줄 소제목 · PC 22/32 는 그대로). 줄 수는 화면에서 잰다 — 글꼴 · 폭이 바뀌면 다시
            "function lo(){var hs=document.querySelectorAll('.post-body h2');for(var i=0;i<hs.length;i++){var h=hs[i],t=h.lastElementChild;if(!t)continue;"
            "var lh=parseFloat(getComputedStyle(t).lineHeight)||26;h.toggleAttribute('data-h2-loose',t.getBoundingClientRect().height>lh*1.5);}}"
            "document.addEventListener('DOMContentLoaded',lo);window.addEventListener('load',lo);window.addEventListener('resize',lo);"
            "if(document.fonts&&document.fonts.ready)document.fonts.ready.then(lo);})();</script>")
KEEP = "word-break:keep-all !important;"   # 테마의 `글자 단위 줄바꿈`(body * word-break:normal !important)을 이 요소만 덮는다 — 맨 위 제목 · 소제목 · 결론 말풍선 = 띄어쓰기에서 줄바꿈


DOWN_TONE = ("#EFF6FF", "#1E3A8A")   # 하락이 결론 말풍선 바탕 · 글자 — 바탕 = 사이트 하락 줄 바탕(design_kit ROW_DOWN)


# 말하는 포즈(작은 캐릭터) — 칼럼 말하기 컷(왼쪽 = 말풍선 쪽을 보고 그림). 발행 전 img_store 로 올려야 한다(지금 발행 주소 없음)
TALK = {"하락이-말하기": "column_down_talk", "상승이-말하기": "column_up_talk", "분석이-말하기": "column_mid_talk"}   # 리포트 칼럼은 셋을 편마다 번갈아(12-12) — 상승이 · 분석이 컷은 받는 중
MID_TONE = ("#F1F5F9", "#334155")   # 분석이 결론 말풍선 — 상승이 주황 · 하락이 파랑과 겹치지 않는 회색(쪽을 정하지 않는 캐릭터)
TALK_DIR = os.path.join(BASE, "..", "course", "chars")
TALK_PX = 72


def solo_verdict(md):
    """`[대결]` 아래 줄이 하나면(`- {캐릭터} | 문장`) 캐릭터 하나 + 말풍선 하나로 그린다. 렌더 전에 자리표로 바꾸고 → (md, {자리표: html}).
    `- {하락이-말하기} | 문장` = 넓은 말풍선 + 같은 줄 오른쪽 끝의 작은 캐릭터(꼬리는 캐릭터 쪽으로)(그 편을 위해 그린 그림이 없는 편 — 리포트를 재료로 쓴 칼럼).
    `- {결론} | 문장` = 캐릭터 없이 결론 상자만."""
    lines, out, slots = md.split("\n"), [], {}
    i = 0
    while i < len(lines):
        if lines[i].strip() == "[대결]" and i + 1 < len(lines) and lines[i + 1].startswith("- ") and not (i + 2 < len(lines) and lines[i + 2].startswith("- ")):
            who, _, rest = lines[i + 1][2:].strip().partition(" ")
            say = rest.partition("|")[2].strip() or rest.strip()
            plain = who.strip('{}') == '결론'
            bg, fg = DOWN_TONE if plain or who.strip('{}').startswith('하락이') else MID_TONE if who.strip('{}').startswith('분석이') else RC.VS_TONES[0]   # 말풍선 색 = 캐릭터 따라(상승이 주황 · 하락이 파랑), 캐릭터 없는 결론 상자 = 파랑
            key = f"칼럼결론자리{len(slots)}"

            def draw(char):   # char = 캐릭터 이름표(`{하락이-담담}`) · None 이면 캐릭터 없이 결론 상자만
                tail = (f'<div style="width:0;height:0;border:10px solid transparent;border-top-color:{bg};border-bottom:0;"></div>'
                        f'<div aria-hidden="true" style="margin:2px 0 0;">{RC.char(char, "vs")}</div>') if char else ""
                return (f'<div data-col-verdict="1" style="margin:44px 0 44px;display:flex;flex-direction:column;align-items:center;">'
                        f'<div style="box-sizing:border-box;max-width:340px;padding:16px 18px;border-radius:16px;background:{bg};text-align:center;font-size:17px;line-height:26px;font-weight:700;color:{fg};{KEEP}">{RC.inline(say, {})}</div>'
                        f'{tail}</div>')

            talk = TALK.get(who.strip('{}'))
            if talk:   # 말풍선과 작은 캐릭터를 한 줄에 — 말풍선이 남는 폭을 다 쓰고, 꼬리는 말풍선 오른쪽 변에서 캐릭터 입 높이로 뻗는다. 그림은 말풍선 쪽(왼쪽)을 보게 뒤집는다
                tail = (f'<span aria-hidden="true" style="position:absolute;right:-11px;bottom:{TALK_PX // 2 - 4}px;width:0;height:0;'
                        f'border-style:solid;border-width:4px 0 12px 12px;border-color:transparent transparent transparent {bg};"></span>')
                slots[key] = (f'<div data-col-verdict="1" style="margin:44px {dk.ALIGN_PX}px 44px;display:flex;flex-wrap:nowrap;align-items:flex-end;gap:12px;">'
                              f'<div style="position:relative;flex:1 1 auto;min-width:0;box-sizing:border-box;padding:16px 18px;border-radius:16px;background:{bg};font-size:17px;line-height:26px;font-weight:700;color:{fg};{KEEP}">{RC.inline(say, {})}{tail}</div>'
                              f'<img aria-hidden="true" alt="" src="{RC.img_src(TALK_DIR, talk)}" width="{TALK_PX}" height="{TALK_PX}" style="flex:none;display:block;width:{TALK_PX}px;height:{TALK_PX}px;object-fit:contain;"></div>')
            else:
                slots[key] = draw(None if plain else who)
            out.append(key)
            i += 2
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out), slots


def take_notice(md):
    """초안의 `[알림] 문장` 한 줄을 본문에서 떼어 낸다 → (md, 문장). 발행 뒤 글의 전제가 바뀐 사실을 알리는 줄 — 본문 · 결론은 그대로 둔다."""
    m = re.search(r"^\[알림\] (.+)\n+", md, flags=re.M)
    return (md[:m.start()] + md[m.end():], m.group(1).strip()) if m else (md, "")


def notice_card(text, name):
    """알림 줄 = 제목 아래 회색 면 카드(외곽선 없음 · 모서리 10 · 15 / 24). 종목 이름 링크는 본문과 같은 규칙."""
    card = (f'<div data-col-notice="1" style="margin:4px {dk.ALIGN_PX}px 28px;padding:14px 16px;border-radius:10px;background:#F8FAFC;'
            f'font-size:15px;line-height:24px;color:#374151;">{RC.inline(text, {})}</div>')
    return soft_links(dk.link_names(card, LINKS.get(name, {})))


# 종목 이름 링크(doc/기획/종목-이름-링크.md) — 그 글에 실제로 나온 종목만. 종목 페이지가 없는 회사는 link_names 가 건너뛴다
LINKS = {
    "증권사-리포트-시범-2026-초안.md": {"004170": ["신세계"], "069960": ["현대백화점"], "023530": ["롯데쇼핑"], "003230": ["삼양식품"], "008770": ["호텔신라"],
                             "032350": ["롯데관광개발"], "034230": ["파라다이스"], "114090": ["GKL"], "001040": ["CJ"]},
    "산타-랠리-2026-초안.md": {"005930": ["삼성전자"], "000660": ["SK하이닉스"], "MU": ["마이크론"]},
    "양자-컴퓨터-2026-초안.md": {"MSTR": ["스트래티지"], "COIN": ["코인베이스"], "PANW": ["팰로앨토 네트웍스"], "FTNT": ["포티넷"],
                            "IONQ": ["아이온큐"], "RGTI": ["리게티 컴퓨팅"], "053800": ["안랩"], "064400": ["LG씨엔에스"]},
    "테슬라-스페이스X-시장-2026-초안.md": {"TSLA": ["테슬라"], "SPCX": ["스페이스X"], "RKLB": ["로켓랩"], "BE": ["블룸에너지"], "ECHO": ["에코스타"], "UBER": ["우버"], "GOOGL": ["알파벳"], "NVDA": ["엔비디아"], "AAPL": ["애플"], "MSFT": ["마이크로소프트"], "100790": ["미래에셋벤처투자"], "347700": ["스피어"], "006800": ["미래에셋증권"], "005930": ["삼성전자"], "373220": ["LG에너지솔루션"]},
    "테슬라-스페이스X-무산-2026-초안.md": {"TSLA": ["테슬라"], "SPCX": ["스페이스X"], "NVDA": ["엔비디아"], "100790": ["미래에셋벤처투자"], "347700": ["스피어"], "006800": ["미래에셋증권"]},
    "테슬라-스페이스X-2026-초안.md": {"TSLA": ["테슬라"], "SPCX": ["스페이스X"], "T": ["AT&T"], "TMUS": ["T모바일"], "VZ": ["버라이즌"], "GOOGL": ["알파벳"], "006800": ["미래에셋증권"],
                              "006400": ["삼성SDI"], "373220": ["LG에너지솔루션"], "005930": ["삼성전자"]},
}


def column_polish(body, slots):
    for key, htm in slots.items():
        body = re.sub(r"<p[^>]*>\s*" + key + r"\s*</p>", lambda m: htm, body)
    body = re.sub(r"(<h2 style=\"[^\"]*?)word-break:keep-all;", lambda m: m.group(1) + KEEP, body)   # 소제목
    body = re.sub(r"<span>([^<]*)</span></h2>", lambda m: f'<span style="{KEEP}">{m.group(1)}</span></h2>', body)   # 소제목 글자 칸(테마 규칙이 자식마다 걸려 물려받지 못한다)
    body = re.sub(r"(<div data-course-vs=\"1\".*?</div></div>)", lambda m: m.group(1).replace("word-break:keep-all;", KEEP), body, flags=re.S)   # 말풍선 두 칸
    # 소제목 아이콘 = 첫째 줄의 가운데(둘째 줄은 아래로 흐른다) — 한 줄 소제목과 같은 자리 (2026-12-05).
    # 아이콘 칸 높이 = 글자 한 줄(1lh — 테마가 소제목 행간을 26px 로 바꾸므로 값을 박지 않는다, 옛 브라우저는 26px). 위아래 2px = 아이콘(30px)이 한 줄보다 큰 만큼
    body = re.sub(r"(<h2 style=\"[^\"]*?)align-items:center;", lambda m: m.group(1) + "align-items:flex-start;", body)
    body = re.sub(r"(<h2 [^>]*>)(.*?)(<span style=\"" + re.escape(KEEP) + r"\">)",
                  lambda m: (m.group(1) + (f'<span style="flex:none;display:flex;align-items:center;height:26px;height:1lh;margin:2px 0;">{m.group(2)}</span>' if m.group(2) else "") + m.group(3).replace(KEEP, KEEP + "margin:2px 0;")), body, flags=re.S)
    # 그래프 제목(※ 제목) — 둘째 줄이 ※ 아래로 들어가지 않게 내어쓰기, 제목도 띄어쓰기 줄바꿈
    body = re.sub(r'(<div data-col-chart="\w+"[^>]*>)<span style="display:block;([^"]*)">(<span [^>]*>※</span>) ([^<]*)</span>',
                  lambda m: f'{m.group(1)}<span style="display:flex;align-items:flex-start;gap:4px;{m.group(2)}">{m.group(3)}<span style="flex:1 1 auto;min-width:0;{KEEP}">{m.group(4)}</span></span>', body)
    return body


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
            f'<h1 style="margin:0;font-size:26px;line-height:36px;font-weight:800;color:#111;{KEEP}">{_h.escape(ep or title)}</h1></div>'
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
        md, nxt, prv, nart, part = series_links(os.path.basename(f), open(f, encoding="utf-8").read())
        md, notice = take_notice(md)
        md, slots = solo_verdict(md)
        title, body = RC.render(md, {}, nxt, prev_href=prv, next_art=nart, prev_art=part)
        # 칼럼은 소제목 앞 아이콘을 쓰지 않는다 — 렌더러가 아이콘 없는 소제목에 붙이는 기본 아이콘(📖)을 뺀다
        body = re.sub(r'<span aria-hidden="true"[^>]*>📖</span>', "", body)
        body = soft_links(dk.link_names(column_polish(h2_icons(put_folds(put_charts(body, os.path.basename(f)))), slots), LINKS.get(os.path.basename(f), {})))
        # 결론 말풍선([대결]) 이름 앞 점 빼기 — 강좌에서는 아래 그래프 막대 색을 잇는 표시지만 칼럼 결론에는 이어지는 그래프가 없다 (2026-12-05)
        body = re.sub(r'<span style="flex:none;width:10px;height:10px;border-radius:5px;background:[^"]*;"></span>', "", body)
        body = re.sub(r'<div aria-hidden="true" style="grid-column:2;grid-row:1 / 5;[^"]*">VS</div>', "", body)   # 가운데 VS 빼기 (2026-12-05)   # 본문 채점 카드 없음 — 판정은 기록에만 (2026-12-05)
        name = os.path.basename(f)
        # 머리 줄 = 로고 | 칼럼(테마가 data-head-logo 를 보고 그린다, 옛 테마에선 글자 `칼럼`)
        body = '<span data-head-label="칼럼" data-head-logo="칼럼" hidden></span>' + COL_PAGE + title_with_art(title, name) + (notice_card(notice, name) if notice else "") + body
        if not PUBLISH:
            body = LOGO_TPL + body   # 목업엔 머리 줄 로고가 없어 본문 template 로
        if name in VARIANT and not PUBLISH:
            body = (f'<div style="margin:12px {dk.ALIGN_PX}px 0;padding:6px 10px;border-radius:8px;background:#FEF3C7;color:#92400E;font-size:13px;line-height:19px;font-weight:700;">시안 — {VARIANT[name]}</div>' + body)
        if PUBLISH:
            assert "data:image" not in body, "목업 그림(data URI)이 남았다"
            out = os.path.join(OUT, "publish_" + os.path.splitext(os.path.basename(f))[0] + ".html")
            open(out, "w", encoding="utf-8").write(body)   # 공유 그림 = 본문 첫 그림(결론 말풍선 상승이) — 강좌 share_tag 는 주식 공부 배너라 쓰지 않음
            print(f"[칼럼 발행용] {title} → {out} ({len(body) // 1024}KB)")
            continue
        dst = NAMES.get(os.path.basename(f), "mock_future_" + os.path.splitext(os.path.basename(f))[0] + ".html")
        path = dk.write_mock(body, os.path.join(OUT, dst), title)
        if path:
            pg = open(path, encoding="utf-8").read().replace("</body>", RC.MOCK_HEAD_JS + HEAD_LOGO_JS + "</body>", 1)
            open(path, "w", encoding="utf-8").write(pg)
        print(f"[칼럼] {title} → {path}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
