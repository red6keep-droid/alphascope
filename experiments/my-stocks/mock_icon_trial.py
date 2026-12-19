"""질문 앞 아이콘 시안 두 장 — MY 페이지(mock_my-page.html)를 그대로 쓰고 질문 앞 아이콘만 바꾼다. 열면 `투자 분석` → `수익` 탭.

  mock_my-page-icon-line-black.html   시안 1: 면 없이 테두리(= 그 카드 접기 버튼 테두리 색) · 안 그림 검정
  mock_my-page-icon-line-color.html   시안 2: 같은 테두리 · 안 그림 = 카드 색(빨강 · 파랑 · 보라, 회색 카드 = 검정)

    python3 mock_my_page.py && python3 mock_icon_trial.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import design_kit as dk  # noqa: E402

OUT = os.path.join(HERE, "output")
TILE = re.compile(r'width:20px;height:20px;margin:2px 6px 0 0;background:rgba\((\d+),(\d+),(\d+),\.\d+\);border-radius:5px;color:#fff;')
THEME = {"194,65,12": "positive", "26,115,232": "negative", "109,40,217": "uncertain", "17,17,17": "neutral"}
INK = {"positive": dk.UP, "negative": dk.DOWN, "uncertain": "#7C3AED", "neutral": "#111"}
OPEN_TAB = ("<script>window.addEventListener('load',function(){setTimeout(function(){"
            "var b=[].slice.call(document.querySelectorAll('button,a,[role=tab]')).filter(function(e){return e.textContent.trim()=='투자 분석'})[0];if(b)b.click();"
            "var s=document.querySelector('[data-sub=\"ira:0\"]');if(s)s.click();},200);});</script>")


def make(name, colored, label):
    s = open(os.path.join(OUT, "mock_my-page.html"), encoding="utf-8").read()

    def tile(m):
        th = THEME[",".join(m.group(1, 2, 3))]
        bd = dk.CARD_DIR[th][1]   # 그 카드 접기 버튼 테두리 색
        ink = INK[th] if colored else "#111"
        return f'width:20px;height:20px;box-sizing:border-box;margin:2px 6px 0 0;background:none;border:1px solid {bd};border-radius:5px;color:{ink};'
    s, n = TILE.subn(tile, s)
    s = re.sub(r"<title>[^<]*</title>", f"<title>질문 아이콘 시안 · {label}</title>", s, count=1)
    s = s.replace("</body>", OPEN_TAB + "</body>", 1)
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(s)
    print(name, n)


make("mock_my-page-icon-line-black.html", False, "테두리 · 검정")
make("mock_my-page-icon-line-color.html", True, "테두리 · 카드 색")
