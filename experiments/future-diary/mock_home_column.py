"""홈 `Newfact 칼럼` 카드 목업 — 홈 목업(home-split/output/mock_menu_home_*.html)의 증시 전망 카드 바로 아래에 칼럼 카드를 끼운다.

    python experiments/future-diary/mock_home_column.py     # output/mock_future_home_kr.html · mock_future_home_us.html

- 카드 꼴 = Hot Issue · 증시 전망과 같은 배너 카드(.ib): 라벨 상자 + 날짜, 질문 한 줄(20 / 28, 두 줄까지), 오른쪽 그림 자리 100 × 56.
- 오른쪽 그림 = 칼럼마다 캐릭터 그림 한 장(정사각 · 바탕 없음, 56 × 56 으로 보임). CARDS 의 img 가 없으면 강좌 그림으로 자리만 잡는다.
- 홈 목업을 먼저 그려 둔다(home-split/mock_menu.py). 테마(index.html)는 건드리지 않는다 — 확정 뒤 옮김. AI 0.
"""
import base64
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.join(BASE, "..", "home-split", "output")
CHARS = os.path.join(BASE, "..", "course", "chars")
OUT = os.path.join(BASE, "output")
COLOR = "#15803D"   # 라벨 상자 — Hot Issue 빨강 · 증시 전망 보라와 겹치지 않는 녹색
# 한 편 = 한 장. q = 홈 카드 문장(강조만 <b>), img = 칼럼 캐릭터 그림(없으면 hold 로 자리만), href = 글
CARDS = [
    {"q": "올 연말 <b>산타 랠리</b>, 정말 올까?", "date": "12.04", "img": "column_santa.webp", "hold": "c_up_cheer.webp",
     "href": "mock_future_santa.html"},
]


def art(c):
    p = os.path.join(CHARS, c["img"])
    if not os.path.exists(p):
        p = os.path.join(CHARS, c["hold"])
    with open(p, "rb") as f:
        b = base64.b64encode(f.read()).decode()
    return (f'<img class="ib-art" alt="" src="data:image/webp;base64,{b}" '
            'style="left:auto;width:56px;height:56px;object-fit:contain;">')


def card():
    slides = "".join(f'<a class="ib-slide" href="{c["href"]}"><p class="ib-q">{c["q"]}</p>{art(c)}</a>' for c in CARDS)
    dots = "".join(f'<i{" class=\'on\'" if k == 0 else ""}></i>' for k in range(len(CARDS))) if len(CARDS) > 1 else ""
    return ('<div class="report-col" id="column-col" style="grid-column:1 / -1;">'
            '<div class="ib" role="region" aria-label="Newfact 칼럼">'
            f'<div class="ib-head"><span class="ib-box" style="background:{COLOR};">Newfact 칼럼</span>'
            f'<span class="ib-dots" aria-hidden="true">{dots}</span><span class="report-card-date">{CARDS[0]["date"]}</span></div>'
            f'<div class="ib-view"><div class="ib-track">{slides}</div></div></div></div>\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    for mkt in ("kr", "us"):
        src = os.path.join(HOME, f"mock_menu_home_{mkt}.html")
        if not os.path.exists(src):
            sys.exit(f"홈 목업이 없다: {src} (home-split/mock_menu.py 먼저)")
        html = open(src, encoding="utf-8").read()
        mark = '<div class="report-col" id="radar-col"'
        if html.count(mark) != 1:
            sys.exit("끼울 자리(증시 전망 카드 아래)를 못 찾음")
        html = html.replace(mark, card() + mark, 1)
        name = "한국" if mkt == "kr" else "미국"
        html = re.sub(r"<title>.*?</title>", f"<title>홈 Newfact 칼럼 카드 — {name} 홈 (증시 전망 아래)</title>", html, count=1, flags=re.S)
        dst = os.path.join(OUT, f"mock_future_home_{mkt}.html")
        open(dst, "w", encoding="utf-8").write(html)
        print("만듦:", dst)


if __name__ == "__main__":
    main()
