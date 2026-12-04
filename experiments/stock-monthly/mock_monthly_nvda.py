"""이 종목을 말한다 — 종목 심층 리포트(월 단위) 글 화면 목업. 1편 = 엔비디아 2026년 11월.

    python experiments/stock-monthly/mock_monthly_nvda.py

- 숫자 = 2026-12-03 종가까지 야후 일봉(배당 조정 없는 종가) · 야후 증권사 의견 변경 이력 · Newfact 기록(비공개 alphascope-state).
  이 목업은 숫자를 파이썬 상수로 들고 있다(운영 코드는 아직 없음 — 기획 9절 3번에서 build.py 로 옮긴다).
- 글 = 비공개 doc/기획/종목-심층/엔비디아-2026-11-초안.md 의 문장. AI 0.
- 모양 = 시황 해설 글(story_render)의 구획 · 카드 · 그래프 부품을 그대로 쓴다. 한 달 하락이라 색 = `down`(파랑).
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, ".."))
sys.path.insert(0, os.path.join(BASE, "..", "market-commentary"))
sys.path.insert(0, os.path.join(BASE, "..", "daily-report"))
import design_kit as dk  # noqa: E402
import story_render as SR  # noqa: E402
import cards as C  # noqa: E402

OUT = os.path.join(BASE, "output")
TH = SR.MOOD_THEME["down"]
INK = TH["ink"]

# ── 재료 (12-03 종가 기준) ──
DAYS = [   # (날짜, 엔비디아 %, 반도체 ETF %, S&P 500 %)  10-30 → 11-30 하루 등락 (야후)
    ("10.30", -4.22, -6.98, -1.77), ("11.02", -1.26, -2.71, -0.48), ("11.03", 2.29, 2.01, 0.30), ("11.04", -3.17, -2.75, 1.65), ("11.05", -9.26, -11.21, -4.41),
    ("11.06", 2.78, 3.62, 0.31), ("11.09", -4.27, 5.05, 2.37), ("11.10", -5.47, -0.78, -0.37), ("11.11", 2.87, 4.82, 1.32), ("11.12", -4.34, -1.03, -0.35),
    ("11.13", -2.01, -2.99, -0.36), ("11.16", -4.12, -5.11, -1.91), ("11.17", -0.44, -0.39, -1.01), ("11.18", -2.89, -0.12, -0.31), ("11.19", -3.30, -2.62, -1.96),
    ("11.20", -14.01, -10.60, -3.64), ("11.23", 31.48, 15.03, 4.71), ("11.24", -5.86, -7.26, -0.49), ("11.25", -3.91, -1.01, -0.29), ("11.27", 0.80, 4.17, 1.62), ("11.30", 1.37, 2.08, 0.63),
]
MONTH = [("엔비디아", -25.5, "10월 −10.4% · 연초 대비 −18.2%"), ("반도체 ETF (SMH)", -14.0, "10월 −14.2% · 연초 대비 +24.7%"), ("S&P 500", -3.0, "10월 −0.9% · 연초 대비 +7.5%"),
         ("AMD", -15.3, ""), ("마이크론", -22.0, ""), ("TSMC (ADR)", -10.0, ""), ("브로드컴", -0.5, "")]
WEEKS = [("10.09", -2.0), ("10.16", -6.6), ("10.23", -1.5), ("10.30", -3.0), ("11.06", -8.8), ("11.13", -12.7), ("11.20", -22.9), ("11.27", 19.9), ("12.04", 0.1)]
EVENTS = [   # (날짜, 엔비디아 %, 반도체 ETF %, 굵은 사건?, 사건, 출처)
    ("10.30", -4.2, -7.0, False, "젠슨 황이 중국 정보기관의 표적이었다는 보도에 회사가 \"조사해 반박했다\"고 답했습니다.", "Yahoo Finance · 회사 답변"),
    ("11.05", -9.3, -11.2, False, "시장 전체 하락일(S&P 500 −4.4%). 종목 고유 사건은 한 곳 보도뿐이라 싣지 않습니다.", "기록된 사건 없음"),
    ("11.09", -4.3, 5.1, True, "**이사회가 젠슨 황 CEO 관련 내부 조사에 착수**했습니다(중국 정보 활동이 의심되는 인물과의 관계). 업종이 오른 날 엔비디아만 내렸습니다.", "Business Insider · CNBC · Investor's Business Daily · WSJ · AP"),
    ("11.10", -5.5, -0.8, False, "투자자 오도 혐의 집단소송이 제기됐고, 뱅크오브아메리카가 추천 종목 명단(US 1)에서 뺐습니다.", "Yahoo Finance · Mercury News · Politico / Investing.com · American Bazaar"),
    ("11.11", 2.9, 4.8, False, "애널리스트 목표가 인하가 시작됐습니다(베어드 500 → 200달러). 로펌 선임은 한 곳 보도.", "야후 증권사 의견 기록 / CNBC"),
    ("11.12", -4.3, -1.0, True, "**이사회가 젠슨 황의 거취를 논의**(해임 추진 보도). 이날 하루 증권사 20곳이 등급 · 목표가를 바꿨습니다.", "Forbes · WSJ · NBC / 야후 증권사 의견 기록"),
    ("11.13", -2.0, -3.0, True, "**젠슨 황 CEO 사임.** 8-K(임원 변경) 공시. CFO 콜레트 크레스가 임시 CEO.", "Reuters · CBS · Barron's · Investor's Business Daily / SEC 8-K"),
    ("11.16", -4.1, -5.1, False, "젠슨 황이 측근들과 복귀를 논의한다는 보도. 머스크가 복귀를 지지했습니다.", "Yahoo Finance(3건) · New York Post"),
    ("11.17", -0.4, -0.4, False, "실적 발표 전날. 에버코어가 목표가를 465 → 186달러로 내렸습니다.", "Yahoo Finance / 야후 증권사 의견 기록"),
    ("11.18", -2.9, -0.1, True, "**3분기 실적: 매출 1,158억 달러 · 다음 분기 가이던스 1,300억 달러**, 예상치 상회(8-K). 같은 날 **회사가 젠슨 황의 복귀 제안을 거절**했습니다.", "NYT · WSJ · CNBC · Investopedia / SEC 8-K / OPB · WSJ"),
    ("11.19", -3.3, -2.6, False, "실적 다음 날. 애널리스트 이번 분기 매출 예상치가 7일 전 대비 +20% 이동(우리 기록).", "엔비디아 파이프라인 estimates"),
    ("11.20", -14.0, -10.6, True, "**SEC 가 회계 처리를 조사 중이라는 보도**(Reuters 단독 → 여러 곳 인용). 52주 신저가, 시가총액이 알파벳 아래로.", "Reuters · Barron's · Yahoo Finance"),
    ("11.23", 31.5, 15.0, True, "**이사회가 젠슨 황을 CEO 로 재선임.** 트럼프가 \"내가 설득했다\"고 발언. 8-K(11-24). 옵션 거래량 단일 종목 기록.", "NBC · BBC · NYT · LA Times · CNN · Fortune / SEC 8-K / CNBC"),
    ("11.24", -5.9, -7.3, False, "트럼프가 정부의 엔비디아 지분 보유 가능성을 언급했습니다.", "Yahoo Finance · Investing.com · Benzinga"),
    ("11.25", -3.9, -1.0, False, "젠슨 황이 직원에게 \"승계 계획은 필요 없다\"고 말함(한 곳). S&P 의 신용등급 하향 가능성 경고(한 곳).", "CNBC / Business Insider"),
    ("12.02", -3.0, -2.5, False, "CFO \"성장 계획은 그대로\"(한 곳).", "Fox Business"),
    ("12.03", -0.8, 3.0, False, "젠슨 황 의회 청문회 출석 · 중국 관련 증언(증언 동의는 11-16 · 11-19 두 곳 보도).", "Yahoo Finance / New York Post · Seeking Alpha"),
]
BROKER = [("평균 목표가 (야후)", "329달러", "242달러"), ("중앙값", "315달러", "240달러"), ("목표가 범위 (그 달 바꾼 곳)", "300 ~ 515", "174 ~ 300"),
          ("등급 (강력매수 · 매수 · 보유 · 매도)", "10 · 49 · 2 · 1", "10 · 39 · 12 · 2"), ("월말 주가의 자리", "범위 아래 밖 (204달러)", "범위 아래 밖 (152달러)")]
EPISODES = [("3개월", "7번", "5번", "+22%", "−22.5% (2018-10)", "+113% (2001-09)"), ("6개월", "9번", "3번", "+46%", "−52% (2008-01)", "+162% (2020-03)"),
            ("12개월", "9번", "3번", "+40%", "−70% (2001-09)", "+171% (2020-03)")]
CARDS = [   # (칸, 11월 초, 11월 말(12-03), 바뀐 날)
    ("시장 국면", "상승 추세", "단기 조정", "11-19 조정장 → 11-20 불안 국면 → 11-24 조정장 → 12-02 단기 조정. 11-21 에는 `충격 국면 중` 표시가 켜졌습니다."),
    ("뉴스 방향", "긍정 많음", "부정 많음", "11-06 에 부정 많음으로 바뀐 뒤 한 달 내내 그대로였습니다."),
    ("평균선 · 기술 신호", "엇갈림 · ▼ 하락", "평균 아래 · ▼ 하락", "11-05 평균 아래, 11-03 ~ 11-30 ▼ 강한 하락. 12-02 하루 중립이었다가 12-03 다시 ▼ 하락."),
    ("증권사", "—", "하향", "11-03 부터 `하향` 으로 켜져 한 달 내내 그대로."),
    ("매출 · 이익 예상", "늘고 있음 · 높아지는 중", "늘고 있음 · 높아지는 중", "숫자 칸은 한 달 동안 바뀌지 않았습니다(이익 예상만 11-10 ~ 18 `그대로`). 숫자가 꺾인 달이 아니라 사람이 바뀐 달이었습니다."),
]
ISSUE = ("Hot Issue `엔비디아 CEO`", "방향미정", "방향미정", "11-16 ~ 23 방향미정(48시간 기사 231 → 49건) → 11-24 재선임 뒤 `수습` → 11-30 `수습 뚜렷`(19건) → 12-03 청문회로 다시 `방향미정`(80건).")
FORECASTS = [   # (제목, 적은 날, 두 갈래, 결과, 판정일, 판정 뒤)
    ("엔비디아 급락, 반등할까 더 빠질까?", "11.10", "반등 / 하락 지속", "하락 지속", "11.12", "판정일 종가 대비 14거래일 −9.4% (같은 기간 S&P 500 −2.5%)"),
    ("엔비디아 실적 뒤 반도체는?", "11.06", "선반영 / …", "맞음", "11.20", "8거래일 +19.0% (S&P 500 +7.2%)"),
    ("엔비디아 급등, 조정 올까 더 오를까?", "11.24", "조정 / 지속", "조정", "12.01", "2거래일 −3.9% (S&P 500 0.0%)"),
]
NEXT = ["젠슨 황 의회 증언(12-03) 뒤 이슈 단계가 `수습` 으로 돌아가나, `방향미정` 에 머무나 — Hot Issue 기록으로 확인",
        "SEC 회계 조사 · 집단소송 · 캘리포니아 소환장 가운데 12월 안에 1차 자료(공시 · 법원 기록)로 확인되는 것이 있나 — 지금까지는 보도뿐",
        "주가가 200일선(202달러)을 다시 넘는가, 11-20 저점(125.53달러)을 다시 보는가 — 숫자로만 확인",
        "증권사 평균 목표가(242달러)가 12월 말에 오르나 내리나 — 11월은 329 → 242 로 내려온 달",
        "12월 반도체 ETF 와의 차이 — 11월은 종목이 업종보다 11%p 뒤졌고, 12월 첫 사흘도 뒤졌음"]


# ── 부품 ──
def caption(text):
    return f'<p style="margin:0 0 6px;padding:0 0 0 {dk.ALIGN_PX}px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#6B7280;">{text}</p>'


def section(title, inner, icon):
    return SR.tinted(SR.iconed(dk.section(title, inner, line=False), dk.solid_icon(icon, TH["solid"])), TH["solid"]).replace(
        f"margin:{SR.H2_TOP}px 0 11px;", f"margin:{SR.BIG_TOP}px 0 11px;", 1)


def rich(text):
    return SR.who(SR.emph(SR.directional(dk.tint(dk.esc(text))), True, INK))


def para(text):
    return SR.para(rich(text))


def chip(text, ink="#4B5563", bg="#F3F4F6", bold=False):
    return (f'<span style="display:inline-block;padding:2px 9px;border-radius:6px;background:{bg};color:{ink};font-size:{dk.TINY};line-height:{dk.LH_TINY};'
            f'font-weight:{700 if bold else 400};white-space:nowrap;">{dk.esc(text)}</span>')


def pct(v):
    return f"{v:+.1f}%".replace("-", "−")


def cum(xs):
    out, p = [0.0], 1.0
    for x in xs:
        p *= 1 + x / 100
        out.append(round((p - 1) * 100, 2))
    return out


def month_chart():
    labels = ["10.29"] + [d for d, *_ in DAYS]
    ss = [("엔비디아", cum([r[1] for r in DAYS]), dk.CHART_MAIN, "solid"), ("반도체 ETF", cum([r[2] for r in DAYS]), "#14B8A6", "solid"),
          ("S&P 500", cum([r[3] for r in DAYS]), dk.CHART_CMP, "dash")]
    return dk.trend_card("한 달 누적 등락 (10.29 종가 = 0)", labels, ss, pct, ends_only=True)


def daily_bars():
    g = [(d, [v]) for d, v, _, _ in DAYS]
    return (C.chart_card("", g, [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.1f}".replace("-", "−"))
            + caption("하루 등락 (%) · 최근 2년 하루 등락의 90% 가 ±4.4% 안 — 그 밖으로 나간 날 5번"))


def weekly_bars():
    return (C.chart_card("", [(d, [v]) for d, v in WEEKS], [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.1f}".replace("-", "−"))
            + caption("주봉 등락 (%) · 금요일 종가 기준, 12.04 주는 12.03 까지"))


def events_card():
    rows = []
    for i, (d, nv, smh, big, text, src) in enumerate(EVENTS):
        head = (f'<span style="display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:{dk.TINY};line-height:{dk.LH_TINY};">'
                f'<b style="color:#111;font-size:16px;">{d}</b><span style="color:#6B7280;white-space:nowrap;">엔비디아 {SR.chg(nv)} · 반도체 ETF {SR.chg(smh)}</span></span>')
        body = f'<span style="display:block;margin-top:6px;font-size:17px;line-height:27px;color:#333;{SR.BODY_WRAP}">{rich(text)}</span>'
        srcs = f'<span style="display:block;margin-top:4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#6B7280;">{dk.esc(src)}</span>'
        bg = "background:#F8FAFC;" if big else ""
        rows.append(f'<span style="display:block;padding:14px 14px;{bg}{"" if i == 0 else "border-top:1px solid #E2E8F0;"}">{head}{body}{srcs}</span>')
    shown, more = "".join(rows[:7]), "".join(rows[7:])
    return dk.fold_card(shown, more, f"사건 {len(rows) - 7}개 더 보기")


def trend_rows(rows):
    out = []
    arrow = '<span style="color:#9CA3AF;font-size:14px;">→</span>'
    for i, (name, was, now, text) in enumerate(rows):
        out.append(f'<span style="display:block;padding:16px 14px;{"" if i == 0 else "border-top:1px solid #E2E8F0;"}">'
                   f'<span style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">'
                   f'<b style="flex:1 1 120px;min-width:0;font-size:17px;line-height:24px;color:#111;word-break:keep-all;">{dk.esc(name)}</b>'
                   f'<span style="flex:none;display:flex;align-items:center;gap:5px;">{chip(was)}{arrow}{chip(now, TH["soft"][1], TH["card"], True)}</span></span>'
                   f'<span style="display:block;margin-top:8px;font-size:16px;line-height:26px;color:#333;{SR.BODY_WRAP}">{SR.directional(dk.tint(dk.esc(text)))}</span></span>')
    return SR.white_card("".join(out))


VERDICT = {"맞음": ("#047857", "#ECFDF5"), "하락 지속": ("#1E40AF", "#EFF6FF"), "조정": ("#1E40AF", "#EFF6FF")}


def forecasts_card():
    out = []
    tag = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
    for title, when, branches, result, vday, after in FORECASTS:
        ink, bg = VERDICT[result]
        out.append('<div data-cards="1" style="margin:0 0 8px;"><span style="display:block;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:18px 16px;">'
                   f'<span style="display:flex;justify-content:space-between;align-items:center;gap:10px;{tag}"><b style="color:#111;font-size:17px;line-height:24px;word-break:keep-all;">{dk.esc(title)}</b>'
                   f'<span style="color:#6B7280;white-space:nowrap;">{when} 적음</span></span>'
                   f'<span style="display:block;margin-top:6px;{tag}color:#6B7280;">두 갈래 : {dk.esc(branches)}</span>'
                   f'<span style="display:flex;align-items:center;gap:8px;margin-top:12px;padding-top:12px;border-top:1px solid #E2E8F0;{tag}">{chip(result, ink, bg, True)}<b style="color:#111;">결과</b><span style="color:#6B7280;">{vday} 판정</span></span>'
                   f'<span style="display:block;margin-top:6px;font-size:16px;line-height:26px;color:#333;{SR.BODY_WRAP}">판정 뒤 : {SR.directional(dk.tint(dk.esc(after)))}</span></span></div>')
    return "".join(out)


def next_card():
    nb, nd = dk.CARD_DIR["neutral"]
    return (f'<div style="background:{nb};border:1px solid {nd};border-radius:10px;padding:{23 - dk.VP}px 19px;margin:{SR.BIG_TOP}px 0 0;">'
            + SR.head_row(dk.soft_icon("target"), "다음 달 볼 것 — 다음 편에서 답을 적습니다", margin="0 0 27px") + SR.points(NEXT, lambda t: t, pad=0) + '</div>')


def soft_card(inner, head):
    bg = TH["card"]
    return (f'<div style="background:{bg};border-radius:10px;padding:{23 - dk.VP}px 19px;margin:8px 0 8px;">'
            f'{head}<p data-seo-lead="1" data-lead="1" style="margin:0;{SR.BODY_WRAP}">{inner}</p></div>')


# ── 화면 ──
def page():
    body = [f'<p data-title-basis="1" style="margin:0 0 14px;font-size:13px;line-height:19px;color:#6B7280;">12.03 미국 종가 기준 · 11월 = 10.30 ~ 11.30 종가</p>']
    body.append(f'<h2 data-headline="1" style="margin:0 0 22px;padding:10px 0 0 {dk.ALIGN_PX}px;font-size:22px;line-height:32px;font-weight:700;color:{INK};word-break:keep-all;">'
                + rich("한 달 −25.5%, 11월 20일 하루 −14% 뒤 다음 거래일 +31%") + "</h2>")
    sb, si = TH["soft"]
    body.append(soft_card(rich("11월의 엔비디아는 **한 달 −25.5%** 로 끝났습니다. 같은 기간 반도체 ETF 는 −14.0%, S&P 500 은 −3.0% 였습니다. 업종이 함께 움직인 달이지만, "
                               "==젠슨 황 CEO 의 조사 · 사임 · 재선임==이 이어진 한 달 동안 엔비디아만의 몫이 따로 있었습니다. 숫자(매출 · 이익 예상)가 꺾인 달이 아니라 사람이 바뀐 달이었습니다."),
                          SR.head_row(dk.soft_icon("pie", bg=sb, ink=si), "한눈에 보기")))

    # ① 한 달 한눈에
    rows = [(f'<b style="color:#111;">{dk.esc(n)}</b>', SR.chg(v), sub) for n, v, sub in MONTH]
    one = caption("10.30 → 11.30 종가") + dk.ccard(rows, fold_at=3, noun="동종") + month_chart() + '<div style="height:12px;"></div>'
    one += para("**이 종목의 평소와 견주면** 2015년 이후 엔비디아의 월 등락 143개월 가운데 아래쪽 10% 선이 −11% 입니다. −25.5% 는 그 선 훨씬 아래이고, 상장 뒤 전체로도 여덟째로 나쁜 달입니다(가장 나빴던 달은 2002년 6월 −48.7%).")
    one += para("**하루 움직임** 최근 2년 엔비디아의 하루 등락 90% 범위는 ±4.4% 입니다. 11월에는 이 범위를 벗어난 날이 다섯 번 있었습니다. 11-05(−9.3%) · 11-10(−5.5%) · 11-20(−14.0%) · 11-23(+31.5%) · 11-24(−5.9%). +31.5% 는 상장 뒤 가장 큰 하루 상승입니다.")
    one += daily_bars() + '<div style="height:12px;"></div>'
    place = [('<b style="color:#111;">52주 고점 대비</b>', SR.chg(-36.2), "11.30 종가 152.55 / 고점 10.06 239.24달러"), ('<b style="color:#111;">11.20 저점은 고점 대비</b>', SR.chg(-47.5), "125.53달러 · 52주 신저가"),
             ('<b style="color:#111;">50일선 · 200일선</b>', '<span style="color:#111;">둘 다 아래</span>', "196 · 202달러 (12.03) · 11.28 50일선이 200일선 아래로"),
             ('<b style="color:#111;">거래량</b>', '<span style="color:#111;">평소의 2.7배</span>', "11월 하루 평균 3억 6천만 주 · 앞 여섯 달 1억 3천만 주")]
    one += caption("지금 자리") + dk.ccard(place)
    body.append(section("한 달 한눈에", one, "pie"))

    # ② 한 달의 사건
    ev = para("11월 엔비디아 뉴스 분류 기록은 1,629줄(관련도 2 이상 366줄)이었습니다. 기록이 10-24 에 시작돼 10월은 한 주치(40줄)뿐이라, 달끼리 비교는 다음 편부터 합니다. 방향은 부정 쪽이 긍정의 약 1.5배였습니다. 아래는 **두 곳 이상이 보도한 사건**만, 날짜순입니다.")
    ev += caption("날짜(미국) · 그날 등락 · 기록된 사건 · 보도한 곳 — 회색 줄 = 큰 사건") + events_card()
    ev += para("한 달의 큰 하루 움직임 다섯 번 가운데 넷(11-10 · 11-20 · 11-23 · 11-24)에는 그날 기록된 사건이 있고, 11-05 만 시장 전체 하락일로 종목 사건 기록이 약합니다. 11-09 는 업종이 +5.1% 오른 날 엔비디아만 −4.3% 였고, 그날 사건이 CEO 조사 착수였습니다.")
    ev += dk.guide("그날 안 것과 나중에 안 것", "11-13 사임 때는 복귀가 열려 있는지 알 수 없었고, 11-18 회사가 복귀를 거절했을 때는 열흘 뒤 재선임이 올지 알 수 없었습니다. 11-20 의 −14% 는 SEC 조사 보도가 있던 날이지, 재선임 전날이라서가 아닙니다.")
    body.append(section("한 달의 사건", ev, "calendar"))

    # ③ 남이 미리 적은 전망
    br = para("11월 한 달 야후가 전한 증권사 의견 변경은 **55건(32곳)**. 목표가 인하 30건 · 인상 3건(웨드부시 · JP모건 · 씨티) · 등급 하향 10건 · 상향 2건(11-23 번스타인, 11-24 스톤X).")
    br += caption("10월 말 → 11월 말") + dk.table(["", "10월 말", "11월 말"], [[dk.esc(n), dk.esc(a), f"<b>{dk.esc(b)}</b>"] for n, a, b in BROKER])
    br += dk.bullets(["가장 큰 폭의 인하: 에버코어 465 → 186(−60%) · 베어드 500 → 200(−60%) · 번스타인 400 → 200 · 트루이스트 346 → 174",
                      "변경이 몰린 날: 11-12 하루 20건(이사회 거취 논의 보도 날), 11-18 실적 날 16건",
                      "11월 말 주가 152달러는 가장 낮은 목표가 174달러보다도 아래였습니다. 10월 말에도 가장 낮은 목표가 300달러 아래였습니다. 한 달 동안 증권사 전망이 주가를 따라 내려왔지, 주가보다 앞서지는 않았습니다"])
    br += dk.guide("주어는 늘 그 회사", "등급 · 목표가는 각 증권사의 의견을 사실로 옮긴 것입니다. Newfact 는 목표가를 내지 않습니다.")
    body.append(section("남이 미리 적은 전망 — 증권사", br, "scale"))

    # ④ 주봉으로 본 자리
    wk = weekly_bars() + '<div style="height:12px;"></div>'
    wk += para("10월 둘째 주부터 11월 셋째 주까지 **7주 연속 하락**, 그 사이 고점 대비 −47.5%. 그다음 주 +19.9%.")
    wk += para("**지난 비슷한 자리에서는** 엔비디아가 52주 고점에서 석 달 안에 35% 넘게 빠진 적이 1999년 이후 이번까지 13번입니다(첫 도달일 기준, 같은 국면은 한 번으로). 지난 12번 뒤 어떻게 갈렸나:")
    wk += dk.table(["뒤", "상승", "하락", "중앙값", "가장 나쁜 때", "가장 좋은 때"], [[dk.esc(x) for x in r] for r in EPISODES],
                   "아무 날이나 고른 때(2010년 이후)는 3개월 뒤 상승 71% · 6개월 뒤 76%. 비슷한 자리 12번은 3개월 뒤 58%(7/12) · 6개월 뒤 75%(9/12)")
    wk += para("**12번은 표본이 작고**, 2008년(−52%) · 2022년(−37%)처럼 더 빠진 때가 셋 있습니다. 이 표는 맞히는 표가 아니라 \"이 자리에서 양쪽 다 있었다\"는 표입니다. 패턴 이름 · 추세 해석은 붙이지 않습니다. "
               "지난 12번은 모두 경기 · 업황 · 시장 전체였고 CEO 교체가 원인인 때는 없었습니다. 그래서 이 표는 참고 범위이지 같은 사건의 분포가 아닙니다.")
    body.append(section("주봉으로 본 자리", wk, "bars"))

    # ⑤ 업종 · 회사 자체
    sec = para("**업종** 반도체 ETF 는 11월 −14.0% 였지만 연초 대비 +24.7% 로 여전히 플러스입니다. 엔비디아는 연초 대비 −18.2%. 같은 업종 안에서 브로드컴은 11월 −0.5%, AMD −15.3%, 마이크론 −22.0%. "
               "11-09(업종 +5.1% · 엔비디아 −4.3%)와 11-13(사임 날 업종 안 순환매 보도, CNBC) 두 날에 업종과 종목이 갈렸습니다. 12월 첫 사흘은 업종 +4.4% · 엔비디아 −1.3% 로 또 갈렸습니다.")
    sec += para("**회사 자체** (11-18 8-K · 실적 보도자료) 3분기 매출 1,158억 달러, 다음 분기 가이던스 1,300억 달러. 야후 분기 손익 기준 직전 분기(7월) 매출 962억 달러 · 1년 전(2025년 10월) 570억 달러로 전년 대비 약 2배. "
               "우리 카드 판정은 한 달 내내 `매출 늘고 있음` · `이익 예상 높아지는 중` 이었습니다.")
    sec += dk.guide("업종 자금 흐름", "우리 돈의 흐름 기록(11-20 부터)에서 반도체 ETF 순자산 값이 야후 추정값이라 이번 편에는 싣지 않습니다(비교 대상 없음).")
    body.append(section("업종 · 회사 자체", sec, "t_chip"))

    # ⑥ Newfact 기록으로 본 한 달
    rec = caption("종목 페이지 카드가 날마다 보여 준 상태 · 11월 초 → 지금") + trend_rows([(n, a, b, t) for n, a, b, t in CARDS] + [ISSUE])
    rec += caption("방송 의견 (유튜브 수집 기록, 엔비디아 언급 933건)")
    rec += dk.ccard([('<b style="color:#111;">부정</b>', '<span style="color:#111;">514건</span>', "가장 많았던 날 11-13 (50건) · 12-04 (47건)"), ('<b style="color:#111;">긍정</b>', '<span style="color:#111;">294건</span>', "긍정이 앞선 날 11-19 · 11-20 · 11-24 셋뿐"),
                     ('<b style="color:#111;">중립</b>', '<span style="color:#111;">125건</span>', "")])
    rec += caption("열려 있던 증시 전망 3건의 결과") + forecasts_card()
    rec += para("세 전망 모두 \"어느 쪽이 맞을지 고르지 않고 어느 쪽이 일어나는지 적는\" 꼴이었고, 셋 다 판정이 났습니다. 맞힌 비율을 세는 자리가 아니라 적어 둔 것이 그대로 남았다는 자리입니다. 지난 편 \"다음 달 볼 것\"은 첫 편이라 없습니다.")
    body.append(section("Newfact 기록으로 본 한 달", rec, "news"))

    # ⑦ 다음 달 볼 것
    body.append(next_card())

    # ⑧ 출처
    body.append('<div style="height:20px;"></div>' + dk.footer(
        "가격 · 거래량 = 야후 파이낸스 일봉(12.03 까지) · 사건 = Newfact 뉴스 분류 기록(11월 1,629줄, 두 곳 이상 보도) · SEC 8-K · 증권사 의견 = 야후 변경 이력 · 카드 판정 · 이슈 단계 · 방송 의견 · 증시 전망 = Newfact 기록",
        "숫자는 파이썬 계산, 문장은 Claude Fable 5.1 초안을 운영자가 확인. 기사 문장 · 해석은 옮기지 않았습니다. 투자 권고가 아니며 보유 여부는 밝히지 않습니다."))
    return dk.fix_colons("".join(body))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    print(dk.write_mock(page(), os.path.join(OUT, "mock_monthly_NVDA.html"), "이 종목을 말한다 — 엔비디아, 2026년 11월") or "index.html 없음")


if __name__ == "__main__":
    main()
