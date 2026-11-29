"""목업 — 종목 페이지 카드 셋 → 주식 공부 편으로 가는 링크 한 줄 (개선 6-46).

기존 한국 종목 목업(kr-stocks/output/mock_005930.html)의 카드를 그대로 꺼내 `지금` · `A안` · `B안` 을 한 화면에 세로로 놓는다
→ output/mock_course_links.html. 과열 카드는 목업 날에 해당하지 않아 발행 코드(R._state_card)로 예시 값을 넣어 그린다.
읽기만 · 쓰기 · AI 0.
    python experiments/course/mock_course_links.py
"""
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(BASE, "..")
sys.path[:0] = [EXP, os.path.join(EXP, "stock-radar"), os.path.join(EXP, "nvda-report")]
import design_kit as dk  # noqa: E402

PUB = json.load(open(os.path.join(BASE, "published.json"), encoding="utf-8"))
# 카드 → 강좌 편 (독자가 그 카드를 보고 물을 `이거 믿어도 돼?` 의 답인 편)
LINKS = {
    "tech": ("착각-10-마치며.md", "지표는 방향이 아니라 크기를 잰다"),
    "dd": ("착각-02-물림.md", "고점에 물리면 얼마나 오래 가나?"),
    "heat": ("착각-06-과열.md", "과열이면 떨어진다고요?"),
}


def link_row(key, line_color, side=0):
    """카드 안 맨 아래 한 줄 — `주식 공부 · 편 제목` + 나가는 아이콘, 위 구분선 = 카드 안 구분선 색, 줄 전체 링크."""
    f, title = LINKS[key]
    return (f'<a href="{PUB[f]}" data-row-link="1" style="display:flex;align-items:center;margin:12px {side}px 0;padding:12px 0 0;'
            f'border-top:1px solid {line_color};font-size:{dk.RELATED_FS};line-height:{dk.RELATED_LH};font-weight:400;color:#111;text-decoration:none;">'
            f'<span style="flex:1 1 auto;min-width:0;word-break:keep-all;"><span style="color:#6B7280;">주식 공부 · </span>{title}</span>'
            f'<span style="flex:none;display:inline-flex;margin-left:8px;color:{dk.NOTE};">{dk.OUT_ICON}</span></a>')


def balanced(html, i, tag):
    """i 에서 여는 <tag 의 짝 닫는 태그 끝까지."""
    depth = 0
    for t in re.finditer(rf"<(/?){tag}\b[^>]*>", html[i:]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return html[i:i + t.end()]
    raise SystemExit(f"{tag} 짝을 못 찾음")


def card_with(html, text):
    """text 가 든 카드 줄(`data-cards` 감싸개) 전체."""
    p = html.find(text)
    if p < 0:
        raise SystemExit(f"카드를 못 찾음: {text}")
    return balanced(html, html.rfind('<div data-cards="1"', 0, p), "div")


def line_color(card):
    m = re.search(r"border-top:1px solid (#[0-9A-Fa-f]{6})", card)
    return m.group(1) if m else "#E2E8F0"


CARD_RE = re.compile(r'<div style="background:[^"]*border-radius:10px;padding:18px 14px;margin:0 0 8px;line-height:32px;"><details')


def card_titled(html, title):
    """제목 글자로 시작하는 카드(카드 div 하나)를 `data-cards` 감싸개에 넣어."""
    for m in CARD_RE.finditer(html):
        c = balanced(html, m.start(), "div")
        if re.sub(r"<[^>]+>", "", c[:3000]).startswith(title):
            return f'<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{c}</div>'
    raise SystemExit(f"카드를 못 찾음: {title}")


def tech_variants(page):
    now = card_titled(page, "기술지표의 방향은")
    c = line_color(now)
    end = now.rfind("</details>")
    a = now[:end] + link_row("tech", c) + now[end:]                       # 펼친 안쪽 맨 아래
    b = now[:end + len("</details>")] + link_row("tech", c) + now[end + len("</details>"):]   # 카드 겉면(접혀 있어도 보임)
    return now, a, b


def dd_variants(page):
    now = card_with(page, "회복까지 보통")
    p = now.find("회복까지 보통")
    i = now.rfind('<details data-acc="1">', 0, p)
    det = balanced(now, i, "details")
    a_det = det[:-len("</details>")] + link_row("dd", "#E2E8F0", 12) + "</details>"
    b_det = det + f'<span style="display:block;padding:0 0 12px;">{link_row("dd", "#E2E8F0", 12)}</span>'
    return now, now.replace(det, a_det), now.replace(det, b_det)


def heat_variants():
    import render_pages as RP
    R = RP.R
    oh = {"active": ["rsi80", "ret20_25"], "values": {"rsi80": 83.4, "ma200_40": 31.2, "ret20_25": 27.9}, "stats": None}
    card = R._state_card("과열 신호는?", f"{len(oh['active'])}개 조건 해당", "neutral", R.MUTED, R.overheat_lines(oh), "", tip=R.overheat_rule(oh))
    wrap = '<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{}</div>'
    now = wrap.format(card)
    end = card.rfind("</div>")
    with_link = wrap.format(card[:end] + link_row("heat", line_color(card)) + card[end:])
    return now, with_link


def _label(name, what):
    return (f'<div style="margin:26px 0 8px;font-size:16px;line-height:24px;color:#111;"><b style="color:#7C3AED;">{name}</b>'
            f'<span style="color:#6B7280;"> — {what}</span></div>')


def _head(t):
    return f'<div style="margin:40px 0 0;font-size:20px;line-height:28px;font-weight:700;color:#111;">{t}</div>'


def main():
    page = open(os.path.join(EXP, "kr-stocks", "output", "mock_005930.html"), encoding="utf-8").read()
    t_now, t_a, t_b = tech_variants(page)
    d_now, d_a, d_b = dd_variants(page)
    h_now, h_link = heat_variants()
    body = (dk.muted("종목 페이지에서 지표 · 신호를 본 독자가 `이거 믿어도 되나?` 를 물을 때, 답이 있는 주식 공부 편으로 가는 한 줄입니다. "
                     "카드 셋에만 붙이고 카드 하나에 한 줄입니다. 한국 · 미국 종목 페이지 · ETF 페이지가 같은 카드를 써서 모양이 같습니다.")
            + _head("1. 기술지표의 방향은? → 착각 10편")
            + _label("지금", "링크 없음") + t_now
            + _label("A안 (추천)", "펼친 안쪽 맨 아래 — 접힌 겉면은 그대로, 자세히 본 사람에게만") + t_a
            + _label("B안", "카드 겉면 맨 아래 — 접혀 있어도 보임, 카드마다 한 줄 늘어남") + t_b
            + _head("2. 가격 카드 · 고점 회복 → 착각 2편")
            + _label("지금", "링크 없음 (가격 카드 맨 아래 `회복까지 보통 n거래일` 줄)") + d_now
            + _label("A안 (추천)", "가격 카드 펼침 → 회복 그래프를 한 번 더 펼친 안쪽 맨 아래") + d_a
            + _label("B안", "가격 카드를 펼치면 회복 문장 바로 아래에 보임") + d_b
            + _head("3. 과열 신호는? → 착각 6편 (해당하는 날만 나오는 카드 · 예시 값)")
            + _label("지금", "링크 없음") + h_now
            + _label("A안 · B안 같음", "접는 카드가 아니라 카드 맨 아래 한 줄") + h_link)
    out = os.path.join(BASE, "output", "mock_course_links.html")
    print(dk.write_mock(body, out, "종목 카드 → 주식 공부 링크 시안"))


if __name__ == "__main__":
    main()
