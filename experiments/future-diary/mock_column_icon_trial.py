"""홈 칼럼 카드 오른쪽 그림 — 캐릭터 대신 소품 아이콘 시안(외곽선 없는 캐릭터 그림체, 12-12 사용자 요청).

    .venv/bin/python experiments/future-diary/mock_column_icon_trial.py     # output/mock_column_icon_trial.html

- 한국 홈 목업의 칼럼 카드 자리에 카드 넷을 위아래로: 지금(하락이 말하기 컷) · 시안 1 톤온톤 · 시안 2 파스텔 원 바탕 · 시안 3 캐릭터 세 색.
- 그림 = icon-trial/bio_1 ~ 3.webp(사용자 시트 sheet_bio.png 를 잘라 320 정사각, 투명 바탕). 프롬프트 = 비공개 칼럼-캐릭터-그림-프롬프트.md 끝 절.
- 카드 꼴은 mock_home_column.card 그대로(그림 80 × 80). AI 0.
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
ROWS = [("지금 — 하락이 말하기 컷", "column_down_talk.webp"),
        ("시안 1 — 톤온톤", "bio_1.webp"),
        ("시안 2 — 파스텔 원 바탕", "bio_2.webp"),
        ("시안 3 — 캐릭터 세 색", "bio_3.webp")]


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
    for label, img in ROWS:
        H.CARDS = [{"q": Q, "href": "#", "img": img}]
        cards += H.card("kr", label=label).replace('id="column-col"', "")
    html = html.replace(mark, cards + mark, 1)
    html = re.sub(r"<title>.*?</title>", "<title>홈 칼럼 카드 소품 아이콘 시안</title>", html, count=1, flags=re.S)
    out = os.path.join(H.OUT, "mock_column_icon_trial.html")
    open(out, "w", encoding="utf-8").write(html)
    print("만듦:", out)


if __name__ == "__main__":
    main()
