"""전체 메뉴(서랍) 네 묶음 접기 목업 — 지금 테마로 그린 홈. 폰 · 태블릿은 메뉴를 펼친 채 연다.

    python experiments/home-split/mock_menu_tidy.py     # output/mock_menu_tidy.html
"""
import os

import mock_pc_sidebar as P

DST = "mock_menu_tidy.html"
OPEN = ("<script>window.addEventListener('load',function(){if(window.matchMedia('(max-width: 900px)').matches)"
        "document.querySelector('.nav-toggle').click();});</script>")


def build():
    """목업 파일을 쓴다."""
    P.build("us", P.preview(), dst=DST, title="전체 메뉴 정리")
    path = os.path.join(P.OUT, DST)
    with open(path, encoding="utf-8") as f:
        h = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(h.replace("</body>", OPEN + "</body>", 1))


if __name__ == "__main__":
    build()
