"""홈 칼럼 카드 오른쪽 그림 — 캐릭터 대신 소품 아이콘 시안(외곽선 없는 캐릭터 그림체, 12-12 사용자 요청).

    .venv/bin/python experiments/future-diary/mock_column_icon_trial.py     # output/mock_column_icon_trial.html

- 한국 홈 목업의 칼럼 카드 자리에 64 크기 카드를 위아래로: 견줌 = 갈라진 알약(시안 3) · 시트 1(기술) 아이콘 다섯을 둘째 판 · 첫 판 차례로(제목은 시험용 임의 문장).
- 그림 = icon-trial/bio_3.webp · icon-trial/tech · tech2/col_*.webp(사용자 시트 sheet_tech · sheet_tech2.png 를 column_icons.cut 으로 자름, 확정 전이라 그림 서버 폴더 X). 프롬프트 = 비공개 칼럼-캐릭터-그림-프롬프트.md 끝 절.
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
QS = [("반도체 칩", "<b>반도체</b> 목표가가 한 달 사이 세 번 올랐는데, 주가는 왜 제자리일까?", "chip"),
      ("배터리", "증권사들이 <b>2차전지</b> 목표가를 낮추는 동안, 어느 회사만 올렸을까?", "battery"),
      ("서버", "<b>데이터센터</b> 투자가 늘어난다는데, 한국 서버 부품주는 왜 갈렸을까?", "server"),
      ("AI 두뇌", "<b>AI</b> 소프트웨어 리포트가 쏟아진 한 주, 증권사는 무엇을 봤을까?", "ai_spark"),
      ("로봇 팔", "<b>로봇</b> 관련주가 일주일 만에 오른 까닭, 증권사 리포트는 같은 말을 했을까?", "robot_arm")]
ROWS = [("KOSPI가 하락한 한 달, <b>바이오</b> 주가는 왜 회사마다 갈렸을까?", "col_pill_split.webp")] + [(_q, f"col_{_n}.webp") for _l, _q, _n in QS]
# 12-12 사용자: 둘째 판(두 톤 · 덜 둥글게 · 더 정교하게)으로 확정 · 카드 위 이름표 빼고 실제 홈처럼 여백만 보이게 · 아이콘 10px 아래로
TOP = 20   # 지금 홈 = 10(카드 세로 가운데에 맞춘 값) → 아이콘은 +10
GAP = 18   # 아이콘 ↔ 글 사이 — 지금 12 에 아이콘 64 의 10%(6) 더함 (12-12 사용자: 여백 10% 더)
SIZE = 64   # 12-12 사용자: 시트 1(기술 9개)이 알약보다 너무 납작한지 카드에서 눈으로 견줌 — 제목은 시험용 임의 문장


def _b64(name):
    if not name.endswith(".webp"):
        name = f"col_{name}.webp"
    for d in (TRIAL, os.path.join(BASE, "..", "course", "icons"), H.CHARS):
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
    for q, img in ROWS:
        H.CARDS = [{"q": q, "href": "#", "img": img, "size": SIZE}]
        cards += H.card("kr").replace('id="column-col"', "").replace("right:0;top:10px;", f"right:0;top:{TOP}px;").replace(f"padding-right:{SIZE + 12}px;", f"padding-right:{SIZE + GAP}px;")
    import column_icons as CI   # 81개 전체를 64 크기로 — 카드 하나 안에 9 × 9
    cells = "".join(f'<figure style="margin:0;text-align:center;"><img alt="" src="data:image/webp;base64,{_b64(n)}" style="width:{SIZE}px;height:{SIZE}px;"><figcaption style="font-size:12px;line-height:16px;color:#6B7280;">{w[0]}</figcaption></figure>'
                    for n, _d, w in CI.ICONS)
    cards += (f'<div class="report-col" style="grid-column:1 / -1;"><div class="ib" style="padding:20px 16px;"><p style="margin:0 0 12px;font-size:15px;line-height:22px;font-weight:700;">칼럼 소품 아이콘 {len(CI.ICONS)}개</p>'
              f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px 8px;">{cells}</div></div></div>')
    html = html.replace(mark, cards + mark, 1)
    html = re.sub(r"<title>.*?</title>", "<title>홈 칼럼 카드 소품 아이콘 시안</title>", html, count=1, flags=re.S)
    out = os.path.join(H.OUT, "mock_column_icon_trial.html")
    open(out, "w", encoding="utf-8").write(html)
    print("만듦:", out)


if __name__ == "__main__":
    main()
