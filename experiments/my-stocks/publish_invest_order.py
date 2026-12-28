"""종목 페이지의 모의투자 주문 창 — 스크립트 묶음 하나(invest-order.js)를 만들어 올린다. 줄(매수 · 매도)은 테마의 invest_bar.js.

    python experiments/my-stocks/publish_invest_order.py --mock 페이지.html 시장 코드 이름   # 실제 종목 페이지를 받은 파일에 붙인 목업 → mock-invest/output/mock_invest-stock-<이름>.html
    python experiments/my-stocks/publish_invest_order.py --dry                               # 묶음만 만들기 (output/invest-order.js)
    python experiments/my-stocks/publish_invest_order.py                                     # board.newfact.app/ui/invest-order.js 에 올리기

주문 창의 디자인 값 · 요율은 모의투자 페이지(publish_invest_page.py)의 것을 그대로 쓴다 — 거기를 고치면 이것도 다시 올린다.
"""
import argparse
import json
import os
import re
import sys

import publish_invest_page as P

NAME = "invest-order.js"
KEYS = ("x", "clock", "why", "rate", "cal", "dot", "orderTip")


def bundle(mock=False):
    k, mine = P.kit(False), P.me_kit(False, "/p/invest.html")[0]
    css = re.sub(r"</?style[^>]*>", "", P.MI.BAR_CSS) + P.POP_CSS + P.SHEET_CSS
    data = {**{x: k[x] for x in ("up", "down", "note", "small", "logo", "logoVer", "badge")}, **{x: mine[x] for x in KEYS}, "stk": mine["stk"], "cancelAt": "모의투자의 거래 탭", "css": css}
    js = [open(os.path.join(d, f), encoding="utf-8").read() for f, d in (("page_kit.js", P.EXP), ("settle.js", os.path.join(P.EXP, "mock-invest")), ("invest_me.js", P.HERE), ("invest_order.js", P.HERE))]
    out = "window.NF_ORDER_K=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n" + "\n".join(js)
    if "../" in re.sub(r"/\*.*?\*/", "", out, flags=re.S):
        sys.exit("목업 그림 주소가 남음")
    return out


def mock(src, m, t, name, out):
    pg = open(src, encoding="utf-8").read()
    pg = re.sub(r'((?:href|data-href)=["\'])/(?=(?:p/|\d{4}/|search|$|["\']))', r"\1https://www.newfact.app/", pg)   # 다른 글로 가는 줄은 실제 블로그로
    bar = open(os.path.join(P.HERE, "invest_bar.js"), encoding="utf-8").read()
    add = f'<script>window.NF_STOCK={{m:"{m}",t:"{t}"}};window.NF_IV_PAGE="/my-stocks/output/{P.MOCK}";window.NF_ORDER_SRC="{NAME}?v={os.getpid()}";</script><script>{bar}</script>'
    i = pg.rindex("</body>")
    dst = os.path.join(out, f"mock_invest-stock-{name}.html")
    open(dst, "w", encoding="utf-8").write(pg[:i] + add + pg[i:])
    open(os.path.join(out, NAME), "w", encoding="utf-8").write(bundle(True))
    print("[모의투자] 목업", dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--mock", nargs=4, metavar=("페이지", "시장", "코드", "이름"))
    ap.add_argument("--out", default=os.path.join(P.EXP, "mock-invest", "output"))
    a = ap.parse_args()
    if a.mock:
        return mock(*a.mock, a.out)
    os.makedirs(P.OUT, exist_ok=True)
    f = os.path.join(P.OUT, NAME)
    b = bundle()
    open(f, "w", encoding="utf-8").write(b)
    print(f"[모의투자] 주문 창 묶음 {len(b.encode()) / 1024:.0f}KB")
    if not a.dry:
        import build_board
        build_board.put(f, NAME, "application/javascript; charset=utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
