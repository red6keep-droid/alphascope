"""미국 기사 시험 목업 — 한국 Newfact 기사와 같은 틀(news_render.render)로 미국 기사 한 편.

재료:
- 기사 = 수집기 미국 첫 회차(48801380144, 12-11 23:12) facts 사건 [2] · [27](Fortune, 엔비디아 임원 주식 보상) + 같은 회차 [7] · [11](대배심 소환장 · 법무부 기소장).
  본문 문단은 시험이라 손으로 옮겼다 — 수집기 미국 모드는 사실만 보내고 기사 글은 쓰지 않는다.
- 뼈대 = SEC EDGAR(news_material_us): 8-K 5.02 (e) 목표 금액 · Form 4 받은 주식 · 매도 · Timeline(8-K 항목 · NT 10-Q · 10-Q · Form 4).
- 주가 문단 = 한국판 trail_texts 그대로, 비교 = 같은 업종 두 종목(industry_us.SYM_BIZ semi 안 시가총액 큰 둘 = TSMC · 브로드컴) + S&P 500.
- 관련 정보 · 함께 보는 페이지 = news_render.same_day 그대로(미국 종목이면 S&P 500 비교).
AI 0 · 블로그 쓰기 0, 로컬 HTML 만.

    .venv/bin/python experiments/news-posts/mock_news_us.py
"""
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publish_news as PN  # noqa: E402
import news_material_us as NU  # noqa: E402
NR = PN.NR
dk = NR.dk

KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime(2026, 12, 12, 21, 0, tzinfo=KST)   # 미국 11일 종가가 나온 뒤(한국 12일 아침 이후)
PEERS = [("TSM", "TSMC"), ("AVGO", "브로드컴")]   # SYM_BIZ semi 안 시가총액 큰 두 종목(엔비디아 뺌)
NAMES = {"Kress Colette": "콜레트 크레스 CFO", "Parker Nicholas P.": "니컬러스 파커 최고사업책임자",
         "Shoquist Debora": "데보라 쇼퀴스트 운영 부사장", "Teter Timothy S.": "티머시 테터 법무 책임자",
         "GAWEL SCOTT": "스콧 가웰 최고회계책임자", "Dabiri John": "존 다비리 이사", "COXE TENCH": "텐치 콕스 이사"}   # 시험판 — 발행 땐 이름 표가 따로 필요

POST = {
    "date": "2026-12-12", "slug": "nvidia-executive-retention-awards", "id": "us-test-1",
    "title": "엔비디아, 임원 4명에 8,000만 달러 주식 보상 · 복귀한 젠슨 황 연봉은 1달러",
    "summary": "엔비디아 보상위원회는 7일 콜레트 크레스 CFO 등 임원 4명에게 2년에 걸쳐 나눠 받는 주식 8,000만 달러어치를 주기로 했습니다. "
               "사임 뒤 복귀한 젠슨 황 CEO 는 2028 회계연도 말까지 연봉 1달러를 받습니다.",
    "body": "크레스 CFO 는 젠슨 황 CEO 가 물러난 11월 11일부터 복귀한 22일까지 임시 CEO 를 맡았습니다. 이 기간의 책임을 이유로 현금 25만 달러와 주식 2,000만 달러어치를 더 받습니다. "
            "니컬러스 파커 최고사업책임자, 데보라 쇼퀴스트 운영 부사장, 티머시 테터 법무 책임자는 각각 1,500만 달러어치를 받습니다. 주식은 2027년 3월 17일부터 3개월마다 8분의 1씩 받습니다.\n\n"
            "황 CEO 는 회사 행동 강령과 이해 충돌 정책을 어겨 물러나면서 아직 받지 못한 주식 약 1억 8,900만 달러어치를 잃었습니다. "
            "복귀 뒤에는 2028 회계연도 말까지 현금 성과급을 받지 않고, 2027년 3월 정기 보상에서도 새 주식을 받지 않습니다.\n\n"
            "같은 주 Fortune 은 엔비디아가 메가스피드와의 관계와 대만 고객 관련 수출 통제 위반 의혹으로 미국 검찰의 대배심 소환장을 받았다고 보도했습니다. "
            "CNN 은 법무부가 메가스피드 관계자가 엔비디아 AI 칩이 들어간 서버를 중국으로 빼돌리는 데 가담했다는 기소장을 공개했다고 전했습니다.",
    "stocks": [{"name": "엔비디아", "code": "NVDA"}],
    "cat": "CORP_EVENT", "direction": "neutral", "sector": "반도체",
}

NT_PARA = ("회사는 4일 내부 통제에 중대한 약점이 있다고 공시했습니다.",
           "분기 보고서를 기한 안에 내지 못한다는 공시(NT 10-Q)에서 이사회가 11월 8일부터 젠슨 황 CEO 와 메가스피드 전 임원의 관계를 조사하고 있고, 수출 통제 위반 여부도 살핀다고 밝혔습니다. "
           "지난 연차 보고서의 내부 통제 판단은 ==더 이상 믿을 수 없다==고 적었습니다. 분기 보고서는 9일 냈습니다.")   # 시험판 — 공시 영어 서술을 손으로 옮김(발행 땐 옮기는 길이 필요)


def us_trail(ev, basis):
    """한국판 price_trail 과 같은 값 꼴 — 기준(0) = 사건 날 앞 마지막 거래일 종가, 끝 = 미국 기준일. 비교 = 같은 업종 두 종목 + S&P 500."""
    cl = PN.closes_of("NVDA")
    d0 = [d for d, _ in cl if d < ev][-1]
    days = [d for d, _ in cl if d0 <= d <= basis]

    def line(sym):
        c = dict(PN.closes_of(sym) or [])
        return [c[d] for d in days] if all(d in c for d in days) else None
    peers = [(n, line(t), t) for t, n in PEERS if line(t)]
    spx = line("^GSPC")
    return {"ev": ev, "d0": d0, "days": days, "main": ("엔비디아", line("NVDA"), "NVDA"), "peers": peers,
            "base": ("S&P 500", spx) if spx else None, "group": "semi", "own_peer": []}


def main():
    lists, themes = PN.read_lists()
    issues, _ = PN.read_links()
    market = NR.same_day(POST, lists, PN.closes_of, PN.closed_through(NOW), now_kst=NOW, themes=themes)
    ev, basis = NR.event_day(POST), market.get("us_basis")
    print("사건 날", ev, "미국 기준일", basis, "종목", [(x["ticker"], x["chg_pct"], x.get("vs")) for x in market["stocks"]])
    m = NU.material("NVDA", ev, basis, dict(PN.closes_of("NVDA")), NAMES)
    ev = m.get("ev") or ev   # 미국 사건 날 = 보수 8-K 에 적힌 날
    print("공시 사건 날", ev)
    market["trail"] = us_trail(ev, basis)
    market["material"] = m
    paras = NU.paragraphs(m) + [NT_PARA]
    NR.NM.paragraphs = lambda mm: paras if mm is m else []   # 시험판 — render 가 부르는 재료 문단을 미국판으로
    NR.MAT_ICON["보상"] = "bars"
    try:
        import photo_pick as PP
        pick = PP.pick(POST, NR.match_stocks(POST, lists))
        photo = PP.figure(pick, dk.ticker_logo) if pick else ""
    except Exception as e:  # noqa: BLE001
        print("사진 없이:", e)
        photo = ""
    _, html, _ = NR.render(POST, market, lists, issues, [], photo_html=photo)
    svg = re.search(r"<svg class='logo-full'.*?</svg>", open(os.path.join(HERE, "..", "..", "index.html"), encoding="utf-8").read(), re.S)
    if svg:
        html = html.replace(dk.WRAP_OPEN, dk.WRAP_OPEN + f"<template data-nf-logo>{svg.group(0)}</template>", 1)
    out = os.path.join(HERE, "output", "mock_news_us_nvda.html")
    print(dk.write_mock(html, out, "Newfact 주요 기사 : " + POST["title"]))
    for h, b in paras:
        print("■", h, "\n  ", b)
    print("Timeline", m["timeline"])
    print("주가", NR.trail_texts(market["trail"]))


if __name__ == "__main__":
    main()
