"""질문 앞 아이콘 크기 시안 세 장 — MY 페이지(mock_my-page.html)를 그대로 쓰고 질문 앞 아이콘 크기만 바꾼다. 열면 `투자 분석` → `수익` 탭.
아이콘 꼴 = 테두리 · 검정(12-20 확정, mock_invest_report 에 들어감).

  mock_my-page-icon-size-100.html   그대로   네모 20px · 그림 12px
  mock_my-page-icon-size-110.html   10% 크게 네모 22px · 그림 13px
  mock_my-page-icon-size-115.html   15% 크게 네모 23px · 그림 14px

    python3 mock_my_page.py && python3 mock_icon_trial.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
TILE = re.compile(r'(width:)20px;height:20px;margin:2px 6px 0 0;(box-sizing:border-box;background:none;border:1px solid #[0-9A-Fa-f]{6};border-radius:5px;color:#111;">'
                  r'<svg viewBox="0 0 16 16" )width="12" height="12"')
OPEN_TAB = ("<script>window.addEventListener('load',function(){setTimeout(function(){"
            "var b=[].slice.call(document.querySelectorAll('button,a,[role=tab]')).filter(function(e){return e.textContent.trim()=='투자 분석'})[0];if(b)b.click();"
            "var s=document.querySelector('[data-sub=\"ira:0\"]');if(s)s.click();},200);});</script>")


def make(pct, box, glyph, label):
    s = open(os.path.join(OUT, "mock_my-page.html"), encoding="utf-8").read()
    top = (24 - box) // 2   # 질문 첫 줄(24px)과 세로 가운데
    s, n = TILE.subn(lambda m: f'{m.group(1)}{box}px;height:{box}px;margin:{top}px 6px 0 0;{m.group(2)}width="{glyph}" height="{glyph}"', s)
    assert n, "아이콘을 못 찾음 — mock_my_page.py 를 먼저 돌린다"
    s = re.sub(r"<title>[^<]*</title>", f"<title>질문 아이콘 크기 시안 · {label}</title>", s, count=1)
    s = s.replace("</body>", OPEN_TAB + "</body>", 1)
    name = f"mock_my-page-icon-size-{pct}.html"
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(s)
    print(name, n)


make(100, 20, 12, "그대로")
make(110, 22, 13, "10% 크게")
make(115, 23, 14, "15% 크게")
