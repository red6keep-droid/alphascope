"""증권사 리포트를 재료로 쓴 글 — 시범 2판 글 화면 목업.

    python experiments/broker-reports/mock_broker_post.py

- 글 = 비공개 doc/검증/증권사-리포트-글-시범-2026-12-09.md 의 2판 문장. AI 0.
- 숫자 = 리포트 표(①) · 야후 종가(12-09). 이 목업은 숫자를 파이썬 상수로 들고 있다(운영 코드는 아직 없음).
- 꼴 = 우리 데이터가 앞, 증권사 전망 · 목표가는 묶어서 한 줄 + 출처 줄.
- 모양 = 시황 해설 글(story_render)의 구획 · 카드 부품을 그대로 쓴다. 증시 하락 글이라 색 = `down`(파랑).
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, ".."))
sys.path.insert(0, os.path.join(BASE, "..", "market-commentary"))
import design_kit as dk  # noqa: E402
import story_render as SR  # noqa: E402

OUT = os.path.join(BASE, "output")
TH = SR.MOOD_THEME["down"]
INK = TH["ink"]

# ── 재료 (12-09 종가 기준) ──
MARKET = [("KOSPI", -23.0, "6,835.80 → 5,260.88"), ("원/달러 환율", -3.4, "1,366.62원 → 1,320.28원 · 원화 가치는 그만큼 상승")]
STOCKS = [   # (종목, 목표가, 리포트 날 → 12-09 주가 %, 같은 기간 KOSPI %)
    ("신세계", "낮춤", 3.5, 0.7), ("롯데쇼핑", "낮춤", 6.3, 0.4), ("농심", "낮춤", 3.9, -1.6), ("대한제강", "낮춤", 4.2, -4.7),
]
CHECK = ["백화점 기존 점포 매출 — 4분기 실적 발표(내년 1 ~ 2월)",
         "식품 회사 해외 매출 — 4분기 실적 발표(내년 1 ~ 2월)"]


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


def pct(v):
    return f"{v:+.1f}%".replace("-", "−")


def soft_card(inner, head):
    return (f'<div style="background:{TH["card"]};border-radius:10px;padding:{23 - dk.VP}px 19px;margin:8px 0 8px;">'
            f'{head}<p data-seo-lead="1" data-lead="1" style="margin:0;{SR.BODY_WRAP}">{inner}</p></div>')


def check_card():
    nb, nd = dk.CARD_DIR["neutral"]
    return (f'<div style="background:{nb};border:1px solid {nd};border-radius:10px;padding:{23 - dk.VP}px 19px;margin:{SR.BIG_TOP}px 0 0;">'
            + SR.head_row(dk.soft_icon("target"), "언제 확인되나 — 두 길이 실제로 실적에 닿았는지", margin="0 0 27px") + SR.points(CHECK, lambda t: t, pad=0) + '</div>')


# ── 화면 ──
def page():
    body = [f'<p data-title-basis="1" style="margin:0 0 14px;font-size:13px;line-height:19px;color:#6B7280;">12.09 종가 기준 · 증권사 리포트 = 12월 2 ~ 8일</p>']
    body.append(f'<h2 data-headline="1" style="margin:0 0 22px;padding:10px 0 0 {dk.ALIGN_PX}px;font-size:22px;line-height:32px;font-weight:700;color:{INK};word-break:keep-all;">'
                + rich("증시 23% 하락 · 원화 3.4% 강세, 실적으로 이어지는 두 길") + "</h2>")
    sb, si = TH["soft"]
    body.append(soft_card(rich("KOSPI는 9월 1일 6,835.80에서 12월 9일 5,260.88로 **23.0% 하락**했다. 같은 기간 원/달러 환율은 1,366.62원에서 1,320.28원으로 **3.4% 하락**했다. "
                               "원화 가치가 그만큼 올랐다. 이 두 변화가 기업 실적에 닿는 길은 둘이다."),
                          SR.head_row(dk.soft_icon("pie", bg=sb, ink=si), "한눈에 보기")))

    # ① 지금 자리
    rows = [(f'<b style="color:#111;">{dk.esc(n)}</b>', SR.chg(v), dk.esc(sub)) for n, v, sub in MARKET]
    body.append(section("9월부터 달라진 것", caption("9.01 → 12.09 종가") + dk.ccard(rows), "bars"))

    # ② 두 길
    two = para("**첫째, 주가 하락 → 소비.** 주식을 가진 가계는 주가가 내리면 덜 부유해졌다고 느끼고 비싼 물건부터 덜 산다. 명품 매출 비중이 큰 백화점이 먼저 닿는 곳이다.")
    two += para("**둘째, 원화 강세 → 해외 매출.** 해외에서 같은 달러를 벌어도 원화로 바꾸면 금액이 줄어든다. 해외 매출 비중이 큰 식품 회사가 닿는 곳이다.")
    body.append(section("실적으로 이어지는 두 길", two, "scale"))

    # ③ 증권사 리포트 — 묶어서 한 줄
    br = para("증권사 리포트도 이번 주 같은 길을 짚었다. 12월 2 ~ 8일 나온 국내 종목 리포트 가운데 목표가를 적은 7건 중 4건이 목표가를 낮췄고, "
              "그중 백화점 2곳(신세계 · 롯데쇼핑)과 식품 1곳(농심)이 이 두 길을 까닭으로 들었다.")
    br += para("같은 리포트들은 반대 쪽 요인도 들었다 — 공항 면세점 임차료 감소, 경쟁 할인점의 점포 영업 중단, 공장 가동에 따른 수출 증가.")
    body.append(section("증권사 리포트가 짚은 것", br, "news"))

    # ④ 주가는 반대로
    pr = para("주가는 아직 반대로 움직였다. 목표가를 낮춘 4종목은 리포트가 나온 날부터 12월 9일까지 **3.5 ~ 6.3% 상승**했다. 같은 기간 KOSPI는 −4.7 ~ +0.7%였다.")
    pr += caption("리포트 날 → 12.09 종가") + dk.table(["종목", "목표가", "주가", "같은 기간 KOSPI"],
                                                        [[f"<b>{dk.esc(n)}</b>", dk.esc(t), SR.chg(p), SR.chg(k)] for n, t, p, k in STOCKS])
    body.append(section("주가는 아직 반대로", pr, "calendar"))

    # ⑤ 언제 확인되나
    body.append(check_card())

    # ⑥ 출처
    body.append('<div style="height:20px;"></div>' + dk.footer(
        "주가 · 지수 · 환율 = 야후 파이낸스 종가 · 증권사 리포트 = 키움증권 · 현대차증권(2026년 12월 2 ~ 8일)",
        "목표가 · 전망은 각 증권사의 것이다. 리포트 문장 · 표 · 그림은 옮기지 않았다. 투자 권고가 아니다."))
    return dk.fix_colons("".join(body))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    print(dk.write_mock(page(), os.path.join(OUT, "mock_broker_post.html"), "증시 23% 하락 · 원화 3.4% 강세, 실적으로 이어지는 두 길") or "index.html 없음")


if __name__ == "__main__":
    main()
