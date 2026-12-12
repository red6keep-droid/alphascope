"""홈 칼럼 카드 오른쪽 그림 — 캐릭터 대신 소품 아이콘 시안(외곽선 없는 캐릭터 그림체, 12-12 사용자 요청).

    .venv/bin/python experiments/future-diary/mock_column_icon_trial.py     # output/mock_column_icon_trial.html

- 한국 홈 목업의 칼럼 카드 자리에 카드를 위아래로: 지금(하락이 말하기 컷) · 사용자가 고른 시안 3(캐릭터 세 색)을 크기 80 · 72 · 64 · 56 으로.
- 그림 = icon-trial/bio_1 ~ 3.webp(사용자 시트 sheet_bio.png 를 잘라 320 정사각, 투명 바탕). 프롬프트 = 비공개 칼럼-캐릭터-그림-프롬프트.md 끝 절.
- 카드 꼴은 mock_home_column.card 그대로(그림 크기만 줄마다). AI 0.
"""
import base64
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import mock_home_column as H

TRIAL = os.path.join(BASE, "icon-trial")
Q = "KOSPI가 하락한 한 달, <b>바이오</b> 주가는 왜 회사마다 갈렸을까?"
ROWS = [("지금 — 하락이 말하기 컷 80", "column_down_talk.webp", 80),
        ("시안 3 — 80 (캐릭터와 같은 크기)", "bio_3.webp", 80),
        ("시안 3 — 72", "bio_3.webp", 72),
        ("시안 3 — 64", "bio_3.webp", 64),
        ("시안 3 — 56", "bio_3.webp", 56)]   # 12-12 사용자: 시안 3 고름 · 크기 줄이기 — 크기 견줌


def _b64(name):
    for d in (TRIAL, H.CHARS):
        p = os.path.join(d, name)
        if os.path.exists(p):
            with open(p, "rb") as f:
                return base64.b64encode(f.read()).decode()
    raise FileNotFoundError(name)


def main():
    H._b64 = _b64
    src = os.path.join(H.HOME, "mock_menu_home_kr.html")
    html = open(src, encoding="utf-8").read()
    mark = '<div class="report-col" id="radar-col"'
    if html.count(mark) != 1:
        sys.exit("끼울 자리(증시 전망 카드 아래)를 못 찾음")
    cards = ""
    for label, img, size in ROWS:
        H.CARDS = [{"q": Q, "href": "#", "img": img, "size": size}]
        cards += H.card("kr", label=label).replace('id="column-col"', "")
    html = html.replace(mark, cards + mark, 1)
    html = re.sub(r"<title>.*?</title>", "<title>홈 칼럼 카드 소품 아이콘 시안</title>", html, count=1, flags=re.S)
    out = os.path.join(H.OUT, "mock_column_icon_trial.html")
    open(out, "w", encoding="utf-8").write(html)
    print("만듦:", out)


if __name__ == "__main__":
    main()
